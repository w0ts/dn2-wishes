// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d's one decision thread: the clients, the DN2's message link, the audio stream on demand.
//! Socket threads and the device's reader only pass `HubCmd`s in; only this thread touches the backend.

use crate::backend::{Backend, FromDevice};
use crate::paths::Config;
use crate::proto::{Msg, VERSION};
use crate::recall::{Desk, News, Out};
use crate::shm::{RingWriter, Shm};
use std::collections::BTreeMap;
use std::net::Shutdown;
use crate::sys::UnixStream;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, SyncSender, TrySendError};
use std::sync::Arc;
use std::time::{Duration, Instant};

/// Starts each line of the status that names another client (`client::holders` reads them).
pub const HOLDER_LINE: &str = "holder: ";

/// Frames queued for one client before it counts as stuck and is dropped.
pub const CLIENT_QUEUE: usize = 1024;

pub enum HubCmd {
    Join { id: u64, name: String, out: SyncSender<Vec<u8>>, sock: UnixStream },
    Leave(u64),
    Msg(u64, Msg),
    /// From the device's reader; the number is the link it belongs to (older links are ignored).
    Device(u64, FromDevice),
}

struct Slot {
    name: String,
    out: SyncSender<Vec<u8>>,
    sock: UnixStream,
    subscribed: bool,
    audio: bool,
    /// Some(true): its first message was STATUS and it asked nothing else (a host's "who holds the DN2?",
    /// `client::holders`). Such a client does not keep dn2d from its idle exit, so a host that polls every few seconds
    /// while it waits for the DN2 is not kept out forever. Some(false) counts as a client; None (nothing asked yet) only
    /// once it has stayed PROBE_GRACE (a question arrives within a few ms of the connection).
    probe: Option<bool>,
    joined: Instant,
}

/// How long a new client may stay silent before it counts as a client for the idle exit (see `Slot::probe`).
const PROBE_GRACE: Duration = Duration::from_secs(1);

pub struct Hub {
    cfg: Config,
    backend: Box<dyn Backend>,
    shm: Arc<Shm>,
    tx: Sender<HubCmd>,
    clients: BTreeMap<u64, Slot>,
    device: Option<String>,
    link: u64,
    next_open: Instant,
    open_error: Option<String>,
    streaming: bool,
    audio_error: Option<String>,
    next_audio_try: Instant,
    unwanted_since: Option<Instant>,
    /// The burst last written into the shared memory's header.
    told_transfer: u32,
    idle_since: Option<Instant>,
    started: Instant,
    recall: Desk,
    /// The client whose job runs (or ran last).
    recall_for: Option<u64>,
    /// Where the running copy is filed too.
    copy_into: Option<std::path::PathBuf>,
}

pub fn log(msg: &str) {
    use std::sync::OnceLock;
    static T0: OnceLock<Instant> = OnceLock::new();
    let t = T0.get_or_init(Instant::now).elapsed().as_secs_f64();
    eprintln!("dn2d [{t:8.3}] {msg}");
}

impl Hub {
    pub fn new(cfg: Config, backend: Box<dyn Backend>, shm: Arc<Shm>, tx: Sender<HubCmd>) -> Hub {
        let now = Instant::now();
        let recall = Desk::new(cfg.recall, cfg.exchange(), cfg.snapshots.clone(), backend.firmware());
        Hub {
            recall,
            recall_for: None,
            copy_into: None,
            cfg,
            backend,
            shm,
            tx,
            clients: BTreeMap::new(),
            device: None,
            link: 0,
            next_open: now,
            open_error: None,
            streaming: false,
            audio_error: None,
            next_audio_try: now,
            unwanted_since: None,
            told_transfer: 0,
            idle_since: Some(now),
            started: now,
        }
    }

    /// Send one message to one client; a stuck or gone client is dropped.
    fn send_to(&mut self, id: u64, m: &Msg) {
        let Some(c) = self.clients.get(&id) else { return };
        match c.out.try_send(m.encode()) {
            Ok(()) => {}
            Err(TrySendError::Full(_)) => {
                log(&format!("client {id} ({}) does not read: dropped", c.name));
                self.drop_client(id);
            }
            Err(TrySendError::Disconnected(_)) => self.drop_client(id),
        }
    }

    fn broadcast(&mut self, m: &Msg, only_subscribed: bool) {
        let ids: Vec<u64> = self.clients.iter().filter(|(_, c)| !only_subscribed || c.subscribed).map(|(id, _)| *id).collect();
        for id in ids {
            self.send_to(id, m);
        }
    }

    fn drop_client(&mut self, id: u64) {
        if let Some(c) = self.clients.remove(&id) {
            let _ = c.sock.shutdown(Shutdown::Both);
        }
    }

    fn audio_state(&self) -> Msg {
        Msg::AudioState { streaming: self.streaming, error: self.audio_error.clone() }
    }

    pub fn handle(&mut self, cmd: HubCmd) {
        match cmd {
            HubCmd::Join { id, name, out, sock } => {
                log(&format!("client {id} \"{name}\" connected ({} now)", self.clients.len() + 1));
                self.clients.insert(id, Slot { name, out, sock, subscribed: false, audio: false, probe: None, joined: Instant::now() });
                let welcome = Msg::Welcome { version: VERSION, pid: std::process::id(), shm: self.shm.name(), device: self.device.clone() };
                self.send_to(id, &welcome);
                let st = self.audio_state();
                self.send_to(id, &st);
            }
            HubCmd::Leave(id) => {
                if let Some(c) = self.clients.get(&id) {
                    log(&format!("client {id} \"{}\" left ({} now)", c.name, self.clients.len() - 1));
                }
                self.drop_client(id);
            }
            HubCmd::Msg(id, m) => self.on_msg(id, m),
            HubCmd::Device(link, _) if link != self.link => {}
            HubCmd::Device(_, FromDevice::Body(b)) => {
                let out = self.recall.on_body(&b, Instant::now());
                // a project's pieces (up to 2 MB) are for the recall only
                if b.get(14..16) != Some(&[0x21, obclient::recall_wire::OBJ_PROJECT]) {
                    self.broadcast(&Msg::Body(b), true);
                }
                self.recall_out(out);
            }
            HubCmd::Device(_, FromDevice::Failed(why)) => self.device_lost(&why),
        }
    }

    fn on_msg(&mut self, id: u64, m: Msg) {
        let Some(c) = self.clients.get_mut(&id) else { return };
        c.probe = Some(matches!(m, Msg::Status) && c.probe != Some(false));
        match m {
            Msg::Subscribe(on) => c.subscribed = on,
            Msg::Audio(on) => c.audio = on,
            Msg::Send { id: req, body } => {
                let error = match self.device {
                    None => Some("no DN2 on USB".to_string()),
                    Some(_) => self.backend.send(&body).err(),
                };
                self.send_to(id, &Msg::Sent { id: req, error });
            }
            Msg::Status => {
                let t = self.status_text(id);
                self.send_to(id, &Msg::StatusText(t));
            }
            Msg::RecallCopy { .. } | Msg::RecallLoad { .. } if self.device.is_none() => {
                self.send_to(id, &Msg::Recall { mine: true, news: News::Failed("no DN2 on USB".into()) });
            }
            Msg::RecallCopy { after_load, into } => {
                let out = self.recall.copy(after_load, Instant::now());
                if out.news.first() == Some(&News::Copying) {
                    self.copy_into = into.map(Into::into);
                }
                self.recall_out_for(id, out);
            }
            Msg::RecallLoad { cut_ok, host_tempo, file } => {
                let host_tempo = host_tempo && self.cfg.sync != crate::follow::Allow::Off;
                let out = self.recall.load(std::path::Path::new(&file), cut_ok, host_tempo, Instant::now());
                self.recall_out_for(id, out);
            }
            // its own job only, or one whose client is gone
            Msg::RecallCancel if self.recall_for.is_some_and(|o| o != id && self.clients.contains_key(&o)) => {}
            Msg::RecallCancel => {
                let out = self.recall.cancel();
                self.recall_out(out);
            }
            other => {
                log(&format!("client {id}: unexpected {other:?}: dropped"));
                self.send_to(id, &Msg::Refused("unexpected message".into()));
                self.drop_client(id);
            }
        }
    }

    /// A request that started nothing is answered to its client only.
    fn recall_out_for(&mut self, id: u64, out: Out) {
        match out.news.first() {
            Some(n) if *n != News::Copying => self.send_to(id, &Msg::Recall { mine: true, news: n.clone() }),
            _ => {
                self.recall_for = Some(id);
                self.recall_out(out);
            }
        }
    }

    /// Send a recall step's bodies, with nothing from a client between them, then tell every client.
    fn recall_out(&mut self, out: Out) {
        for b in &out.send {
            if let Err(e) = self.backend.send(b) {
                let stop = self.recall.cancel();
                for b in &stop.send {
                    let _ = self.backend.send(b); // best effort: the link just failed
                }
                return self.recall_news(News::Failed(format!("sending to the DN2: {e}")));
            }
        }
        out.news.into_iter().for_each(|n| self.recall_news(n));
    }

    fn recall_news(&mut self, n: News) {
        log(&format!("recall: {n:?}"));
        let n = match (n, &self.copy_into) {
            (News::Copied { file }, Some(into)) => match file_copy(&file, into) {
                Ok(()) => News::Copied { file },
                Err(e) => News::Failed(e),
            },
            (n, _) => n,
        };
        if n != News::Copying {
            self.copy_into = None;
        }
        let ids: Vec<u64> = self.clients.keys().copied().collect();
        for id in ids {
            self.send_to(id, &Msg::Recall { mine: self.recall_for == Some(id), news: n.clone() });
        }
    }

    fn device_lost(&mut self, why: &str) {
        let out = self.recall.lost();
        out.news.into_iter().for_each(|n| self.recall_news(n));
        log(&format!("DN2 link lost: {why}"));
        self.backend.close();
        self.link += 1;
        self.device = None;
        self.set_streaming(false, Some(format!("DN2 gone: {why}")));
        self.next_open = Instant::now() + self.cfg.retry;
        self.broadcast(&Msg::Device(None), false);
    }

    fn set_streaming(&mut self, on: bool, error: Option<String>) {
        let changed = on != self.streaming || error != self.audio_error;
        if on != self.streaming {
            self.shm.set_streaming(on);
        }
        self.streaming = on;
        self.audio_error = error;
        if changed {
            let st = self.audio_state();
            self.broadcast(&st, false);
        }
    }

    fn try_open(&mut self, now: Instant) {
        if self.device.is_some() || now < self.next_open {
            return;
        }
        self.next_open = now + self.cfg.retry;
        self.link += 1;
        let (tx, link) = (self.tx.clone(), self.link);
        match self.backend.open(Box::new(move |m| {
            let _ = tx.send(HubCmd::Device(link, m));
        })) {
            Ok(Some(name)) => {
                log(&format!("DN2 \"{name}\" claimed ({} link)", self.backend.kind()));
                self.open_error = None;
                self.device = Some(name.clone());
                self.broadcast(&Msg::Device(Some(name)), false);
                let out = self.recall.found();
                self.recall_out(out);
            }
            Ok(None) => self.open_error = None,
            Err(e) => {
                if self.open_error.as_deref() != Some(e.as_str()) {
                    log(&format!("DN2 there but not usable: {e}"));
                }
                self.open_error = Some(e);
            }
        }
    }

    fn manage_audio(&mut self, now: Instant) {
        let wanted = self.device.is_some() && self.clients.values().any(|c| c.audio);
        if self.streaming {
            if !self.backend.audio_alive() {
                let why = self.backend.stop_audio().unwrap_or_else(|| "the stream stopped".into());
                log(&format!("audio stopped: {why}"));
                self.next_audio_try = now + self.cfg.retry;
                self.set_streaming(false, Some(why));
            } else if wanted {
                self.unwanted_since = None;
            } else {
                let since = *self.unwanted_since.get_or_insert(now);
                if now.duration_since(since) >= self.cfg.audio_linger {
                    self.unwanted_since = None;
                    self.backend.stop_audio();
                    log("audio off (no client wants it): interfaces 1-2 released");
                    self.set_streaming(false, None);
                }
            }
        } else if wanted && now >= self.next_audio_try {
            let Some(w) = RingWriter::new(self.shm.clone()) else {
                self.set_streaming(false, Some("the ring has a writer already".into()));
                return;
            };
            let r = self.backend.start_audio(w, &mut |l| log(&l));
            match r {
                Ok(()) => {
                    log("audio on");
                    self.unwanted_since = None;
                    self.tell_transfer();
                    self.set_streaming(true, None);
                }
                Err(e) => {
                    log(&format!("audio start failed: {e}"));
                    self.next_audio_try = now + self.cfg.retry;
                    self.set_streaming(false, Some(e));
                }
            }
        }
    }

    /// The running stream's burst into the header, as the backend knows it (the Engine's after its first block).
    fn tell_transfer(&mut self) {
        let frames = self.backend.transfer_frames();
        if frames != self.told_transfer {
            self.shm.set_transfer_frames(frames);
            self.told_transfer = frames;
        }
    }

    /// Periodic work; returns false when dn2d should exit for lack of clients.
    pub fn housekeeping(&mut self, now: Instant) -> bool {
        self.try_open(now);
        self.manage_audio(now);
        if self.streaming {
            self.tell_transfer();
        }
        let out = self.recall.tick(now);
        self.recall_out(out);
        // a recall is never left half done because its client went away
        if self.clients.values().any(|c| c.probe == Some(false) || (c.probe.is_none() && now.duration_since(c.joined) >= PROBE_GRACE)) || self.recall.busy() {
            self.idle_since = None;
            return true;
        }
        let since = *self.idle_since.get_or_insert(now);
        !self.cfg.idle_exit.is_some_and(|d| now.duration_since(since) >= d)
    }

    /// dn2d's status for client `asker`; it ends with one `holder: NAME` line (`HOLDER_LINE`) for every other client.
    fn status_text(&self, asker: u64) -> String {
        let holders: String = self.clients.iter().filter(|(id, _)| **id != asker).map(|(_, c)| format!("\n{HOLDER_LINE}{}", c.name)).collect();
        let clients: Vec<String> = self
            .clients
            .iter()
            .map(|(id, c)| format!("{id} \"{}\"{}{}", c.name, if c.subscribed { " messages" } else { "" }, if c.audio { " audio" } else { "" }))
            .collect();
        let stamp = self.shm.latest_stamp().map(|s| format!(", last transfer ends at frame {}", s.frame_end)).unwrap_or_default();
        format!(
            "dn2d pid {}, up {:.0} s, {} link, socket {}, shared memory {}\nDN2: {}\naudio: {}, {} frames written{}\nclients ({}): {}\n{}\nsharing: {}{}",
            std::process::id(),
            self.started.elapsed().as_secs_f64(),
            self.backend.kind(),
            self.cfg.socket().display(),
            self.shm.name(),
            match (&self.device, &self.open_error) {
                (Some(n), _) => format!("\"{n}\""),
                (None, Some(e)) => format!("none ({e})"),
                (None, None) => "none".into(),
            },
            match (self.streaming, &self.audio_error) {
                (true, _) => "streaming".to_string(),
                (false, Some(e)) => format!("off ({e})"),
                (false, None) => "off".to_string(),
            },
            self.shm.written(),
            stamp,
            clients.len(),
            clients.join(", "),
            self.backend.audio_status().unwrap_or_default(),
            "one program at a time (its clients: the holder lines)",
            holders,
        )
    }

    /// Stop the audio and let go of the DN2 (its USB interfaces or the Engine's port).
    pub fn release_device(&mut self) {
        self.backend.close();
        if self.streaming {
            self.shm.set_streaming(false);
            self.streaming = false;
        }
    }
}

/// The hub's loop. Ends on `stop`, or when idle for `idle_exit` (it then sets `stop` itself). The DN2 is let go of on the
/// way out; the hub, with its clients still connected, goes back to the caller.
pub fn run(mut hub: Hub, rx: Receiver<HubCmd>, stop: &AtomicBool) -> Hub {
    while !stop.load(Relaxed) {
        match rx.recv_timeout(Duration::from_millis(50)) {
            Ok(c) => hub.handle(c),
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => break,
        }
        while let Ok(c) = rx.try_recv() {
            hub.handle(c);
        }
        if !hub.housekeeping(Instant::now()) {
            log("no client for the idle time: exiting");
            break;
        }
    }
    stop.store(true, Relaxed);
    hub.release_device();
    hub
}
/// A finished copy also goes to the file its client named.
fn file_copy(from: &std::path::Path, to: &std::path::Path) -> Result<(), String> {
    let (Some(dir), Some(name)) = (to.parent(), to.file_name().and_then(|n| n.to_str())) else {
        return Err(format!("{}: not a file name", to.display()));
    };
    let data = std::fs::read(from).map_err(|e| format!("{}: {e}", from.display()))?;
    crate::recall::write_file(dir, name, &data).map(|_| ())
}
