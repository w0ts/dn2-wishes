// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `Dn2dTransport`: obclient's `Transport` through dn2d (the app's interface-3 link on B). The bodies are the
//! same as `obusb::UsbTransport`'s; dn2d only carries them.

use crate::client::{Client, ClientEvent, ClientOptions};
use obclient::body::{dispatch, is_other_answer, kit_answer, request_body, OBJ_KIT};
use obclient::kit::{lz4_decompress, Reassembler};
use obclient::transport::MAX_PARAM_ID;
use obclient::{message, Error, Event, Kit, Result, Transport};
use std::collections::VecDeque;
use std::sync::atomic::{AtomicU8, Ordering::Relaxed};
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError};
use std::sync::{Arc, Weak};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

const KIT_TIMEOUT: Duration = Duration::from_secs(8);

pub struct Dn2dTransport {
    opts: ClientOptions,
    client: Option<Arc<Client>>,
    events: Option<Receiver<ClientEvent>>,
    dispatcher: Option<JoinHandle<()>>,
    pending: VecDeque<Event>,
    seq: AtomicU8,
    name: String,
}

fn err(e: String) -> Error {
    Error::Io(std::io::Error::other(e))
}

impl Dn2dTransport {
    pub fn new(opts: ClientOptions) -> Dn2dTransport {
        Dn2dTransport { opts, client: None, events: None, dispatcher: None, pending: VecDeque::new(), seq: AtomicU8::new(0), name: String::new() }
    }

    fn next_seq(&self) -> u8 {
        self.seq.fetch_add(1, Relaxed)
    }

    fn send(&self, body: &[u8]) -> Result<()> {
        if body.is_empty() || body.len() >= 512 {
            return Err(Error::Protocol(format!("refused: a {}-byte body (USB writes are 1..511 B)", body.len())));
        }
        let c = self.client.as_ref().ok_or(Error::State("not connected"))?;
        c.send_body(body).map_err(err)
    }

    /// dn2d's status lines (for the headless reports).
    pub fn daemon_status(&self) -> Option<String> {
        self.client.as_ref()?.status(Duration::from_secs(1)).ok()
    }
}

impl Transport for Dn2dTransport {
    fn connect(&mut self) -> Result<()> {
        if self.client.is_some() {
            return Err(Error::State("already connected"));
        }
        let c = Client::connect(self.opts.clone()).map_err(|e| Error::Busy(format!("dn2d: {e}")))?;
        let Some(dev) = c.device() else {
            // dn2d's own line says why (not on USB, or there but its interfaces held by someone else)
            let why = c.status(Duration::from_secs(1)).ok().and_then(|s| s.lines().find(|l| l.starts_with("DN2:")).map(str::to_string));
            return Err(Error::Busy(format!("dn2d runs but has no DN2 ({}): is it on USB in OVERBRIDGE mode, with Elektron's driver extension off (Mac) or Elektron's app closed (Windows)?", why.unwrap_or_else(|| "DN2: none".into()))));
        };
        c.subscribe(true).map_err(err)?;
        self.events = c.take_events();
        self.name = format!("{dev} (via dn2d, pid {})", c.daemon_pid());
        self.client = Some(Arc::new(c));
        Ok(())
    }

    fn read_kit(&mut self) -> Result<Kit> {
        self.send(&request_body(self.next_seq(), OBJ_KIT, 0))?;
        let rx = self.events.as_ref().ok_or(Error::State("not connected or already subscribed"))?;
        let mut asm = Reassembler::default();
        let end = Instant::now() + KIT_TIMEOUT;
        while let Some(left) = end.checked_duration_since(Instant::now()) {
            match rx.recv_timeout(left.min(Duration::from_millis(100))) {
                Ok(ClientEvent::Body(b)) => {
                    if let Some(ev) = dispatch(&b) {
                        self.pending.push_back(ev);
                        continue;
                    }
                    if is_other_answer(&b) {
                        continue;
                    }
                    if let Some(packed) = asm.add_answer(&b)? {
                        return Kit::parse(&lz4_decompress(&packed)?);
                    }
                }
                Ok(ClientEvent::Device(None)) => return Err(Error::Busy("the DN2 left USB".into())),
                Ok(ClientEvent::Lost(why)) => return Err(err(why)),
                Ok(_) => {}
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Closed),
            }
        }
        Err(Error::Timeout("reading the kit through dn2d"))
    }

    fn request_kit(&self) -> Result<()> {
        self.send(&request_body(self.next_seq(), OBJ_KIT, 0))
    }

    fn subscribe(&mut self) -> Result<Receiver<Event>> {
        let rx = self.events.take().ok_or(Error::State("not connected or already subscribed"))?;
        // weak: closing the transport drops the client, which ends this thread's receiver
        let client: Weak<Client> = Arc::downgrade(self.client.as_ref().ok_or(Error::State("not connected"))?);
        let (tx, events) = channel();
        for ev in self.pending.drain(..) {
            let _ = tx.send(ev);
        }
        self.dispatcher = Some(std::thread::spawn(move || {
            let mut asm = Reassembler::default();
            let mut seq = 0x80u8;
            loop {
                let ev = match rx.recv() {
                    Ok(ClientEvent::Body(b)) => dispatch(&b).or_else(|| kit_answer(&mut asm, &b)),
                    Ok(ClientEvent::Device(None)) => Some(Event::Closed("the DN2 left USB".into())),
                    Ok(ClientEvent::Lost(why)) => Some(Event::Closed(why)),
                    // a new dn2d: what the DN2 did meanwhile is unknown, read the kit again
                    Ok(ClientEvent::Reconnected) => {
                        seq = seq.wrapping_add(1);
                        if let Some(c) = client.upgrade() {
                            let _ = c.send_body(&request_body(seq, OBJ_KIT, 0));
                        }
                        None
                    }
                    Ok(_) => None,
                    Err(_) => break, // the client was dropped (close)
                };
                if let Some(ev) = ev {
                    let closed = matches!(ev, Event::Closed(_));
                    if tx.send(ev).is_err() || closed {
                        break;
                    }
                }
            }
        }));
        Ok(events)
    }

    fn set_parameter(&self, track: u8, id: u16, value: u16) -> Result<()> {
        if id > MAX_PARAM_ID || track > 15 {
            return Err(Error::Protocol(format!("refused: track {track} id {id:#06x} is no Overbridge parameter")));
        }
        self.send(&message::async_body(self.next_seq(), &message::encode_set(track, id, value)))
    }

    fn send_checked(&self, msg: &obclient::send::Checked) -> Result<()> {
        self.send(&obclient::send::async_body(self.next_seq(), msg))
    }

    fn close(&mut self) {
        self.events = None;
        // the only strong handle: the client disconnects, its event channel closes, the dispatcher ends
        self.client = None;
        if let Some(d) = self.dispatcher.take() {
            let _ = d.join();
        }
    }

    fn describe(&self) -> String {
        self.name.clone()
    }
}

impl Drop for Dn2dTransport {
    fn drop(&mut self) {
        self.close();
    }
}
