// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `UsbTransport`: obclient's `Transport` straight over USB interface 3 (option B, S2/S3).
//!
//! - connect: find 1935:0b34, claim interface 3 (no set_configuration, no hello: measured 2026-12-17).
//! - A reader thread keeps `READS_PENDING` (>= 2) reads on EP 0x82 at all times: the DN2 sends nothing until the host
//!   reads, and drops its messages when no read has been pending for 50 ms (firmware watchdog `0x40004b74`). Each
//!   completion is resubmitted BEFORE its data is processed. Transfers are cut into messages by `split::Splitter`.
//! - Bodies are the Engine's port-46010 bodies, sent bare on EP 0x02 (`obclient::body`, `obclient::message`).
//! - close: stop the reader (its reads are cancelled), release the interface.

use crate::split::Splitter;
use crate::wait::thread_waker;
use crate::{find_dn2, raise_thread_priority, DEXT_HINT, MSG_EP_IN, MSG_EP_OUT, MSG_INTERFACE};
use nusb::transfer::{Bulk, In, Interrupt, Out, TransferError};
use nusb::{Endpoint, MaybeFuture};
use obclient::body::{dispatch, is_other_answer, kit_answer, request_body, OBJ_KIT};
use obclient::kit::{lz4_decompress, Reassembler};
use obclient::transport::MAX_PARAM_ID;
use obclient::{message, Error, Event, Kit, Result, Transport};
use std::collections::VecDeque;
use std::sync::atomic::{AtomicBool, AtomicU64, AtomicU8, Ordering::Relaxed};
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError, Sender};
use std::sync::{Arc, Mutex};
use std::task::{Context, Poll};
use std::thread::{JoinHandle, Thread};
use std::time::{Duration, Instant};

/// Reads kept pending on EP 0x82 (the firmware needs at least one at every moment).
pub const READS_PENDING: usize = 3;
/// One IN transfer: the firmware's stream buffer is 1,024 B (flushed at 1,020).
pub const READ_LEN: usize = 1024;
const KIT_TIMEOUT: Duration = Duration::from_secs(8);
const SEND_TIMEOUT: Duration = Duration::from_millis(500);
/// The reader looks at its stop flag at least this often.
const READER_TICK: Duration = Duration::from_millis(20);

/// What the reader hands over (`UsbTransport::take_raw` gives them as they come: dn2d forwards them unparsed).
pub enum Inbound {
    Body(Vec<u8>),
    Failed(String),
}

/// Counters of the message channel (for the headless reports).
#[derive(Default)]
pub struct LinkStats {
    pub transfers: AtomicU64,
    pub bytes: AtomicU64,
    pub messages: AtomicU64,
    pub skipped: AtomicU64,
}

struct Reader {
    stop: Arc<AtomicBool>,
    thread: JoinHandle<()>,
    wake: Thread,
}

pub struct UsbTransport {
    device: Option<nusb::Device>,
    /// EP 0x02, one writer at a time. It and the reader's endpoint hold the interface.
    out: Option<Mutex<Endpoint<Bulk, Out>>>,
    reader: Option<Reader>,
    bodies: Option<Receiver<Inbound>>,
    dispatcher: Option<JoinHandle<()>>,
    pending: VecDeque<Event>,
    seq: AtomicU8,
    stats: Arc<LinkStats>,
    name: String,
}

/// Lengths that end a transfer by themselves (a short last packet).
pub fn write_len_ok(len: usize) -> bool {
    len <= 1023 && !len.is_multiple_of(512)
}

impl Default for UsbTransport {
    fn default() -> Self {
        Self::new()
    }
}

fn usb_err(what: &str, e: impl std::fmt::Display) -> Error {
    Error::Io(std::io::Error::other(format!("USB {what}: {e}")))
}

fn reader_loop(mut q: Endpoint<Interrupt, In>, tx: Sender<Inbound>, stop: Arc<AtomicBool>, stats: Arc<LinkStats>) {
    raise_thread_priority();
    for _ in 0..READS_PENDING {
        q.submit(q.allocate(READ_LEN));
    }
    let waker = thread_waker();
    let mut cx = Context::from_waker(&waker);
    let mut split = Splitter::default();
    while !stop.load(Relaxed) {
        let c = match q.poll_next_complete(&mut cx) {
            Poll::Ready(c) => c,
            Poll::Pending => {
                std::thread::park_timeout(READER_TICK);
                continue;
            }
        };
        if let Err(e) = c.status {
            if !stop.load(Relaxed) {
                let _ = tx.send(Inbound::Failed(e.to_string()));
            }
            break;
        }
        // keep the reads pending first, then look at the data
        q.submit(q.allocate(READ_LEN));
        stats.transfers.fetch_add(1, Relaxed);
        stats.bytes.fetch_add(c.buffer.len() as u64, Relaxed);
        // a closed receiver (nobody listens) is no reason to stop reading: the DN2 needs reads pending
        split.push(&c.buffer, &mut |m| {
            let _ = tx.send(Inbound::Body(m));
        });
        stats.messages.store(split.messages, Relaxed);
        stats.skipped.store(split.skipped, Relaxed);
    }
    q.cancel_all();
    let end = Instant::now() + Duration::from_millis(500);
    while q.pending() > 0 && Instant::now() < end {
        if q.poll_next_complete(&mut cx).is_pending() {
            std::thread::park_timeout(Duration::from_millis(10));
        }
    }
}

impl UsbTransport {
    pub fn new() -> Self {
        UsbTransport {
            device: None,
            out: None,
            reader: None,
            bodies: None,
            dispatcher: None,
            pending: VecDeque::new(),
            seq: AtomicU8::new(0),
            stats: Arc::new(LinkStats::default()),
            name: String::new(),
        }
    }

    pub fn stats(&self) -> Arc<LinkStats> {
        self.stats.clone()
    }

    fn next_seq(&self) -> u8 {
        self.seq.fetch_add(1, Relaxed)
    }

    /// After `connect`, instead of `read_kit` / `subscribe`: every body the DN2 sends, unparsed (dn2d forwards them
    /// to its clients). `None` if already taken or not connected.
    pub fn take_raw(&mut self) -> Option<Receiver<Inbound>> {
        self.bodies.take()
    }

    /// One body as one bulk transfer on EP 0x02, with `send`'s length rule.
    pub fn send_body(&self, body: &[u8]) -> Result<()> {
        self.send(body)
    }

    /// One body as one bulk transfer on EP 0x02, 1..1,023 B (Elektron's longest) and no multiple of the packet size:
    /// that needs a zero-length packet to end the transfer (firmware completion `0x40004c4a`), which nusb does not send by itself.
    fn send(&self, body: &[u8]) -> Result<()> {
        if !write_len_ok(body.len()) {
            return Err(Error::Protocol(format!("refused: a {}-byte body (USB writes are 1..1023 B, not 512)", body.len())));
        }
        let out = self.out.as_ref().ok_or(Error::State("not connected"))?;
        let mut out = out.lock().unwrap_or_else(|e| e.into_inner());
        // at the deadline the transfer is cancelled, and is over when this returns
        match out.transfer_blocking(body.to_vec().into(), SEND_TIMEOUT).status {
            Ok(()) => Ok(()),
            Err(TransferError::Cancelled) => Err(Error::Timeout("writing on USB EP 0x02")),
            Err(e) => Err(usb_err("write on EP 0x02", e)),
        }
    }

    fn try_connect(&mut self) -> Result<()> {
        let info = find_dn2().map_err(Error::Busy)?;
        let dev = info.open().wait().map_err(|e| usb_err("open", e))?;
        let intf = dev
            .claim_interface(MSG_INTERFACE)
            .wait()
            .map_err(|e| Error::Busy(format!("cannot claim USB interface {MSG_INTERFACE}: {e} ({DEXT_HINT})")))?;
        let reads = intf.endpoint::<Interrupt, In>(MSG_EP_IN).map_err(|e| usb_err("endpoint 0x82", e))?;
        let out = intf.endpoint::<Bulk, Out>(MSG_EP_OUT).map_err(|e| usb_err("endpoint 0x02", e))?;
        let (tx, rx) = channel();
        let stop = Arc::new(AtomicBool::new(false));
        let (r_stop, r_stats) = (stop.clone(), self.stats.clone());
        let thread = std::thread::Builder::new()
            .name("obusb-msg-reader".into())
            .spawn(move || reader_loop(reads, tx, r_stop, r_stats))
            .map_err(Error::Io)?;
        let wake = thread.thread().clone();
        self.reader = Some(Reader { stop, thread, wake });
        self.bodies = Some(rx);
        self.name = format!("{} (USB direct, interface {MSG_INTERFACE})", info.product_string().unwrap_or("Digitone II"));
        self.out = Some(Mutex::new(out));
        self.device = Some(dev);
        Ok(())
    }
}

impl Transport for UsbTransport {
    fn connect(&mut self) -> Result<()> {
        if self.out.is_some() {
            return Err(Error::State("already connected"));
        }
        let r = self.try_connect();
        if r.is_err() {
            self.close();
        }
        r
    }

    fn read_kit(&mut self) -> Result<Kit> {
        self.send(&request_body(self.next_seq(), OBJ_KIT, 0))?;
        let rx = self.bodies.as_ref().ok_or(Error::State("not connected or already subscribed"))?;
        let mut asm = Reassembler::default();
        let end = Instant::now() + KIT_TIMEOUT;
        while let Some(left) = end.checked_duration_since(Instant::now()) {
            match rx.recv_timeout(left.min(Duration::from_millis(100))) {
                Ok(Inbound::Body(b)) => {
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
                Ok(Inbound::Failed(e)) => return Err(usb_err("read on EP 0x82", e)),
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Closed),
            }
        }
        Err(Error::Timeout("reading the kit over USB"))
    }

    fn request_kit(&self) -> Result<()> {
        self.send(&request_body(self.next_seq(), OBJ_KIT, 0))
    }

    fn subscribe(&mut self) -> Result<Receiver<Event>> {
        let rx = self.bodies.take().ok_or(Error::State("not connected or already subscribed"))?;
        let (tx, events) = channel();
        for ev in self.pending.drain(..) {
            let _ = tx.send(ev);
        }
        self.dispatcher = Some(std::thread::spawn(move || {
            let mut asm = Reassembler::default();
            loop {
                let ev = match rx.recv() {
                    Ok(Inbound::Body(b)) => dispatch(&b).or_else(|| kit_answer(&mut asm, &b)),
                    Ok(Inbound::Failed(e)) => Some(Event::Closed(format!("USB read failed: {e}"))),
                    Err(_) => break, // the reader stopped (close)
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

    /// Only messages that passed obclient's allow-list (`obclient::send`); `send` keeps the <512 B check.
    fn send_checked(&self, msg: &obclient::send::Checked) -> Result<()> {
        self.send(&obclient::send::async_body(self.next_seq(), msg))
    }

    fn close(&mut self) {
        if let Some(r) = self.reader.take() {
            r.stop.store(true, Relaxed);
            r.wake.unpark();
            let _ = r.thread.join();
        }
        self.bodies = None;
        if let Some(d) = self.dispatcher.take() {
            let _ = d.join();
        }
        // the last endpoint let go = the interface is released
        self.out = None;
        self.device = None;
    }

    fn describe(&self) -> String {
        self.name.clone()
    }
}

impl Drop for UsbTransport {
    fn drop(&mut self) {
        self.close();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn writes_are_bounded_and_need_a_connection() {
        let t = UsbTransport::new();
        assert!(matches!(t.send(&[0u8; 512]), Err(Error::Protocol(_))));
        assert!(matches!(t.send(&[]), Err(Error::Protocol(_))));
        assert!(matches!(t.send(&[0xe0; 34]), Err(Error::State(_))));
        assert!(matches!(t.set_parameter(16, 1, 0), Err(Error::Protocol(_))));
        assert!(matches!(t.set_parameter(0, MAX_PARAM_ID + 1, 0), Err(Error::Protocol(_))));
    }

    #[test]
    fn the_bodies_we_send_fit_one_short_transfer() {
        // a kit request (36 B) and a parameter set (34 B): never a multiple of 64 (no ZLP question)
        for len in [request_body(1, OBJ_KIT, 0).len(), message::async_body(1, &message::encode_set(0, 1, 0)).len()] {
            assert!(len < 512 && len % 64 != 0, "{len}");
        }
    }

    #[test]
    fn close_without_connect_is_safe() {
        let mut t = UsbTransport::new();
        t.close();
        t.close();
        assert!(matches!(t.read_kit(), Err(Error::State(_))));
    }
}
