// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d's process: the single-instance lock, the shared memory, the socket, one thread per client connection.

use crate::backend::Backend;
use crate::hub::{self, log, Hub, HubCmd, CLIENT_QUEUE};
use crate::paths::{Config, PID_FILE};
use crate::proto::{holds_text, read_msg, write_msg, Msg, VERSION};
use crate::shm::{Shm, StreamParams};
use crate::sys::{self, no_sigpipe, UnixListener, UnixStream};
use std::fmt;
use std::fs::{File, OpenOptions, TryLockError};
use std::io::{ErrorKind, Write};
use std::path::Path;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::mpsc::{channel, sync_channel, Sender};
use std::collections::BTreeMap;
use std::net::Shutdown;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum DaemonError {
    /// Another dn2d holds the lock (its pid, if it wrote one).
    AlreadyRunning(Option<u32>),
    Setup(String),
}

impl fmt::Display for DaemonError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            DaemonError::AlreadyRunning(Some(p)) => write!(f, "another dn2d runs (pid {p})"),
            DaemonError::AlreadyRunning(None) => write!(f, "another dn2d runs"),
            DaemonError::Setup(e) => write!(f, "{e}"),
        }
    }
}

/// Exit status of the binary when another dn2d runs.
pub const EXIT_ALREADY_RUNNING: i32 = 3;

fn setup(what: &str, e: impl fmt::Display) -> DaemonError {
    DaemonError::Setup(format!("{what}: {e}"))
}

/// How long a lock this process let go of may still look held. A program another thread of this process starts gets a
/// copy of every open file until it runs its own image; the lock belongs to the open file, so it stays taken until that
/// copy closes (measured 2026-12-21 on macOS: up to 5.7 ms on a quiet Mac, while a thread started programs in a loop;
/// 1 lock in 18 looked held). A host that stops and starts its dn2d again while it starts programs meets that.
const OWN_LOCK_SETTLE: Duration = Duration::from_millis(200);

/// The exclusive, non-blocking lock, held as long as the `File` lives. The pid goes into `PID_FILE` beside it: Windows
/// lets nobody read a locked file. When the pid file names this process, a lock it just let go of may still be held by
/// a program it starts (`OWN_LOCK_SETTLE`): it is tried again for that long before the answer is "already running".
pub fn acquire_lock(path: &Path) -> Result<File, DaemonError> {
    let pid = path.with_file_name(PID_FILE);
    let f = sys::private(OpenOptions::new().read(true).write(true).create(true).truncate(false)).open(path).map_err(|e| setup("lock file", e))?;
    let read_pid = || std::fs::read_to_string(&pid).ok().and_then(|s| s.trim().parse::<u32>().ok());
    let settle_until = Instant::now() + OWN_LOCK_SETTLE;
    loop {
        match f.try_lock() {
            Ok(()) => break,
            Err(TryLockError::WouldBlock) => {
                let holder = read_pid();
                if holder != Some(std::process::id()) || Instant::now() >= settle_until {
                    return Err(DaemonError::AlreadyRunning(holder));
                }
                std::thread::sleep(Duration::from_millis(1));
            }
            Err(TryLockError::Error(e)) => return Err(setup("lock file", e)),
        }
    }
    std::fs::write(&pid, std::process::id().to_string()).map_err(|e| setup("pid file", e))?;
    Ok(f)
}

/// Every open client connection, kept by dn2d itself (not the hub), so they are ended on the way out even when the hub's
/// thread died by a panic; and who holds the DN2.
#[derive(Clone, Default)]
struct Conns {
    map: Arc<Mutex<BTreeMap<u64, Conn>>>,
    /// The program that holds the DN2 for as long as this dn2d runs: the host of an embedded dn2d (its own process).
    host: Option<u32>,
}

struct Conn {
    sock: UnixStream,
    /// The process at the other end (`sys::peer_pid`; `None` = not known).
    pid: Option<u32>,
    /// Its HELLO's name, once it was let in.
    name: Option<String>,
}

/// One program holds the DN2 at a time (the User, 2026-12-21: "one program per box, everywhere"). The holder is `host`
/// (an embedded dn2d's own process), else the process of the clients let in and still connected (the first one's,
/// since every later one is of the same process). A client of the holder's process is let in; one of another process,
/// or of a process not known, is refused with the holder's name (its first client's HELLO name). Nobody connected:
/// the box is free, and this client's process becomes the holder.
fn admit(host: Option<u32>, admitted: &[(Option<u32>, &str)], pid: Option<u32>) -> Result<(), String> {
    let name = || admitted.first().map(|(_, n)| n.to_string()).unwrap_or_else(|| "another program".into());
    match (host, admitted.first()) {
        (Some(h), _) if pid == Some(h) => Ok(()),
        (Some(_), _) => Err(admitted.iter().find(|(p, _)| *p == host).map(|(_, n)| n.to_string()).unwrap_or_else(|| "another program".into())),
        (None, None) => Ok(()),
        (None, Some((holder, _))) if holder.is_some() && *holder == pid => Ok(()),
        (None, Some(_)) => Err(name()),
    }
}

impl Conns {
    fn map(&self) -> std::sync::MutexGuard<'_, BTreeMap<u64, Conn>> {
        self.map.lock().unwrap_or_else(|p| p.into_inner())
    }

    /// False when the connection cannot be kept (it is then refused: it could not be ended later).
    fn add(&self, id: u64, s: &UnixStream) -> bool {
        match s.try_clone() {
            Ok(sock) => self.map().insert(id, Conn { sock, pid: sys::peer_pid(s), name: None }).is_none(),
            Err(_) => false,
        }
    }

    /// Let the client in under this name, or refuse it with the name of the program that holds the DN2 (`admit`);
    /// decided under the lock, so two programs connecting at once never both get in.
    fn admit(&self, id: u64, name: &str) -> Result<(), String> {
        let mut map = self.map();
        let pid = map.get(&id).and_then(|c| c.pid);
        let admitted: Vec<(Option<u32>, &str)> = map.values().filter_map(|c| c.name.as_deref().map(|n| (c.pid, n))).collect();
        admit(self.host, &admitted, pid)?;
        if let Some(c) = map.get_mut(&id) {
            c.name = Some(name.to_string());
        }
        Ok(())
    }

    fn remove(&self, id: u64) {
        self.map().remove(&id);
    }

    /// Each client reads the end of its connection.
    fn end_all(&self) {
        for (_, c) in std::mem::take(&mut *self.map()) {
            let _ = c.sock.shutdown(Shutdown::Both);
        }
    }
}

/// A client's name as dn2d shows it: one line, never empty.
fn clean_name(name: &str) -> String {
    let n: String = name.chars().map(|c| if c.is_control() { ' ' } else { c }).collect();
    match n.trim() {
        "" => "a client".into(),
        t => t.to_string(),
    }
}

/// One client connection: HELLO first, then its messages go to the hub; a writer thread drains its queue. A client of
/// another program than the one that holds the DN2 is answered "<holder> holds the DN2" after its HELLO (`admit`).
fn serve(mut s: UnixStream, id: u64, hub: Sender<HubCmd>, conns: &Conns) {
    // accepted sockets inherit the listener's O_NONBLOCK on macOS
    if s.set_nonblocking(false).is_err() || s.set_read_timeout(Some(Duration::from_secs(2))).is_err() {
        return;
    }
    no_sigpipe(&s);
    let name = match read_msg(&mut s) {
        Ok(Some(Msg::Hello { version, name })) if version == VERSION => clean_name(&name),
        Ok(Some(Msg::Hello { version, .. })) => {
            let _ = write_msg(&mut s, &Msg::Refused(format!("protocol {version}, this dn2d speaks {VERSION}")));
            return;
        }
        _ => {
            let _ = write_msg(&mut s, &Msg::Refused("say HELLO first".into()));
            return;
        }
    };
    let (Ok(mut w), Ok(sock)) = (s.try_clone(), s.try_clone()) else { return };
    if s.set_read_timeout(None).is_err() {
        return;
    }
    let (out, rx) = sync_channel::<Vec<u8>>(CLIENT_QUEUE);
    let writer = std::thread::Builder::new().name(format!("dn2d-client-{id}-w")).spawn(move || {
        for f in rx {
            if w.write_all(&f).is_err() {
                let _ = w.shutdown(std::net::Shutdown::Both);
                break;
            }
        }
    });
    if let Err(holder) = conns.admit(id, &name) {
        log(&format!("client {id} \"{name}\" of another program refused: {holder} holds the DN2"));
        let _ = write_msg(&mut s, &Msg::Refused(holds_text(&holder)));
        return;
    }
    if writer.is_err() || hub.send(HubCmd::Join { id, name, out, sock }).is_err() {
        return;
    }
    while let Ok(Some(m)) = read_msg(&mut s) {
        if hub.send(HubCmd::Msg(id, m)).is_err() {
            break;
        }
    }
    let _ = hub.send(HubCmd::Leave(id));
}

/// dn2d's places, taken: the lock, the shared memory, the socket. What `run` serves from; dropping it lets go of all three.
pub struct Bound {
    /// The program that holds the DN2 whoever connects: an embedded dn2d's host (`held_by_this_process`).
    host: Option<u32>,
    cfg: Config,
    lock: File,
    shm: Arc<Shm>,
    listener: UnixListener,
}

/// Take the lock, make the shared memory and the socket (`AlreadyRunning` when another dn2d, in any process, holds the
/// lock). Nothing here touches the DN2 or anything process-wide (no signal handler, no umask, no working directory).
pub fn bind(cfg: Config) -> Result<Bound, DaemonError> {
    cfg.stream.checked().map_err(DaemonError::Setup)?;
    std::fs::create_dir_all(&cfg.dir).map_err(|e| setup("directory", e))?;
    sys::make_private(&cfg.dir, true);
    let lock = acquire_lock(&cfg.lock())?;
    let shm = Shm::create(&cfg.shm_name).map_err(DaemonError::Setup)?;
    // the burst is written when a stream runs (`Hub`): what B would use is not what the Engine (A) runs
    shm.set_stream_params(StreamParams { transfer_frames: 0, ..cfg.stream.params() });
    let sock_path = cfg.socket();
    let _ = std::fs::remove_file(&sock_path); // a crashed dn2d's socket: we hold the lock, so it is stale
    let listener = UnixListener::bind(&sock_path).map_err(|e| setup(&format!("socket {}", sock_path.display()), e))?;
    sys::make_private(&sock_path, false);
    listener.set_nonblocking(true).map_err(|e| setup("socket", e))?;
    Ok(Bound { host: None, cfg, lock, shm, listener })
}

/// Run dn2d until `stop` is set, a signal, or the idle time without clients. Releases everything on the way out:
/// audio and USB (the hub), the socket file, the shared memory, then the lock.
pub fn run(cfg: Config, backend: Box<dyn Backend>, stop: Arc<AtomicBool>) -> Result<(), DaemonError> {
    bind(cfg)?.run(backend, stop)
}

impl Bound {
    pub fn config(&self) -> &Config {
        &self.cfg
    }

    /// This process holds the DN2 for as long as this dn2d runs (a host running dn2d on a thread, `embedded`): its own
    /// clients are let in, every other program's refused, also before the host's first client connects.
    pub fn held_by_this_process(self) -> Bound {
        Bound { host: Some(std::process::id()), ..self }
    }

    /// Serve until `stop` is set or the hub ends (idle). On the way out, in this order: no new client (the socket goes),
    /// the DN2 let go of (audio, then its interfaces), the shared memory and the lock let go of, and only then every
    /// client's connection ended. A client that starts its own dn2d as soon as it reads the end (`Client`'s reconnect)
    /// finds the USB and the lock free, and its new region is never unnamed by this one's.
    pub fn run(self, backend: Box<dyn Backend>, stop: Arc<AtomicBool>) -> Result<(), DaemonError> {
        let Bound { host, cfg, lock, shm, listener } = self;
        let sock_path = cfg.socket();
        log(&format!(
            "ready: pid {}, {} link, socket {}, shared memory {}, idle exit {}, USB transfers of {} blocks, jitter {} ms",
            std::process::id(),
            backend.kind(),
            sock_path.display(),
            shm.name(),
            cfg.idle_exit.map(|d| format!("{} s", d.as_secs_f64())).unwrap_or_else(|| "never".into()),
            cfg.stream.transfer_blocks,
            cfg.stream.jitter_ms
        ));
        let (tx, rx) = channel();
        let mut hub = Hub::new(cfg.clone(), backend, shm.clone(), tx.clone());
        // look for the DN2 before the first client is let in: its WELCOME then says whether there is one
        hub.housekeeping(std::time::Instant::now());
        let hub_stop = stop.clone();
        let hub_thread = std::thread::Builder::new().name("dn2d-hub".into()).spawn(move || hub::run(hub, rx, &hub_stop)).map_err(|e| setup("hub thread", e))?;
        let mut next_id = 1u64;
        let conns = Conns { host, ..Conns::default() };
        while !stop.load(Relaxed) && !hub_thread.is_finished() {
            match listener.accept() {
                Ok((s, _)) => {
                    let (id, tx, c2) = (next_id, tx.clone(), conns.clone());
                    next_id += 1;
                    if !conns.add(id, &s) {
                        log(&format!("client {id}: its connection cannot be kept: refused"));
                        continue;
                    }
                    let served = std::thread::Builder::new().name(format!("dn2d-client-{id}")).spawn(move || {
                        serve(s, id, tx, &c2);
                        c2.remove(id);
                    });
                    if let Err(e) = served {
                        conns.remove(id);
                        log(&format!("cannot serve a client: {e}"));
                    }
                }
                Err(e) if e.kind() == ErrorKind::WouldBlock => std::thread::sleep(Duration::from_millis(20)),
                Err(e) => {
                    log(&format!("accept: {e}"));
                    std::thread::sleep(Duration::from_millis(100));
                }
            }
        }
        stop.store(true, Relaxed);
        drop(listener);
        let _ = std::fs::remove_file(&sock_path);
        // the hub (its backend, its share of the region) goes here; a panicked one went with its thread
        let hub_panicked = hub_thread.join().is_err();
        drop(shm);
        drop(lock);
        conns.end_all();
        if hub_panicked {
            log("stopped: the hub's thread panicked");
            return Err(DaemonError::Setup("dn2d's hub thread panicked".into()));
        }
        log("stopped");
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A program started by another thread holds a copy of the lock for a moment; this process takes its lock again.
    #[cfg(unix)]
    #[test]
    fn a_lock_let_go_of_is_taken_again_while_programs_start() {
        let dir = std::env::temp_dir().join(format!("dn2d-relock-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let lock = dir.join("dn2d.lock");
        let stop = Arc::new(std::sync::atomic::AtomicBool::new(false));
        let s2 = stop.clone();
        let starter = std::thread::spawn(move || {
            while !s2.load(std::sync::atomic::Ordering::Relaxed) {
                let _ = std::process::Command::new("/usr/bin/true").spawn().map(|mut c| c.wait());
            }
        });
        let taken = (0..3000).filter(|_| acquire_lock(&lock).is_ok()).count();
        stop.store(true, std::sync::atomic::Ordering::Relaxed);
        starter.join().unwrap();
        let _ = std::fs::remove_dir_all(&dir);
        assert_eq!(taken, 3000, "every lock taken again");
    }

    #[test]
    fn one_program_holds_the_dn2() {
        let (a, b) = (Some(10), Some(20));
        assert_eq!(admit(None, &[], b), Ok(()), "free: the first program gets it");
        assert_eq!(admit(None, &[(a, "Wishes app"), (a, "monitor")], a), Ok(()), "the holder's own parts");
        assert_eq!(admit(None, &[(a, "Wishes app"), (a, "monitor")], b), Err("Wishes app".into()));
        assert_eq!(admit(None, &[(a, "Wishes app")], None), Err("Wishes app".into()), "a process not known is another one");
        assert_eq!(admit(None, &[(None, "?")], None), Err("?".into()), "nor does an unknown holder let unknowns in");
        assert_eq!(admit(a, &[], a), Ok(()), "a host holds it before its first client");
        assert_eq!(admit(a, &[], b), Err("another program".into()));
        assert_eq!(admit(a, &[(a, "Fades")], b), Err("Fades".into()));
        assert_eq!(clean_name("x\ny"), "x y");
        assert_eq!(clean_name(" \t"), "a client");
    }
}
