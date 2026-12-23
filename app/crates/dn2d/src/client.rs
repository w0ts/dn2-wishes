// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The client side (the app, later each plugin instance): connect to dn2d, start it if it is not running, and
//! reconnect by itself when it restarts (design/dn2d.md).

use crate::sys::{self, no_sigpipe, UnixStream};
use crate::paths::{default_dir, LOG_FILE, SOCKET_FILE};
use crate::proto::{read_msg, write_msg, Msg, VERSION};
use crate::recall::News;
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};
use std::sync::mpsc::{channel, sync_channel, Receiver, Sender, SyncSender};
use std::sync::{Arc, Condvar, Mutex, MutexGuard};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

/// How long `send_body` waits for dn2d's SENT.
pub const SEND_TIMEOUT: Duration = Duration::from_millis(1500);
/// Between two starts of dn2d while it does not answer.
const RESPAWN_EVERY: Duration = Duration::from_secs(1);
/// How long a closing client waits for dn2d to close its side (it does at once; 0.1-1 ms locally).
const CLOSE_WAIT: Duration = Duration::from_millis(500);

/// How to start dn2d when it is not running.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SpawnSpec {
    pub exe: PathBuf,
    pub args: Vec<String>,
}

/// `$DN2D_EXE`, else `dn2d` next to the running program (target/release, the .app's Contents/MacOS). It leaves 1 s after
/// its last client (not dn2d's default 10 s): a dn2d of the app's bundle still running once the app has quit makes macOS
/// ask whether the app may run in the background, and keeps a host waiting for the DN2 (2026-12-22, Fades).
pub fn default_spawn() -> Option<SpawnSpec> {
    let exe = match std::env::var_os("DN2D_EXE").filter(|e| !e.is_empty()) {
        Some(e) => PathBuf::from(e),
        None => std::env::current_exe().ok()?.parent()?.join(format!("dn2d{}", std::env::consts::EXE_SUFFIX)),
    };
    exe.is_file().then_some(SpawnSpec { exe, args: vec!["--idle-exit".into(), "1".into()] })
}

#[derive(Debug, Clone)]
pub struct ClientOptions {
    pub dir: PathBuf,
    /// Shown in dn2d's log and status.
    pub name: String,
    /// `None` = never start dn2d (it must be running).
    pub spawn: Option<SpawnSpec>,
    pub connect_timeout: Duration,
    /// Reconnect by itself when dn2d goes away.
    pub reconnect: bool,
}

impl ClientOptions {
    pub fn new(name: &str) -> ClientOptions {
        ClientOptions { dir: default_dir(), name: name.to_string(), spawn: default_spawn(), connect_timeout: Duration::from_secs(5), reconnect: true }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum ClientEvent {
    /// One body the DN2 sent (only while subscribed).
    Body(Vec<u8>),
    /// The DN2 arrived (its name) or left.
    Device(Option<String>),
    Audio { streaming: bool, error: Option<String> },
    /// dn2d restarted and this client is connected again (new shared memory: map it again).
    Reconnected,
    /// How a copy or recall goes on; `mine` = this client asked for it (dn2d does one at a time).
    Recall { mine: bool, news: News },
    /// The connection ended for good (no reconnect wanted, or dn2d refused us).
    Lost(String),
}

#[derive(Default)]
struct State {
    connected: bool,
    pid: u32,
    shm: String,
    device: Option<String>,
    streaming: bool,
    audio_error: Option<String>,
    status: Option<String>,
    generation: u64,
}

struct Inner {
    opts: ClientOptions,
    writer: Mutex<Option<UnixStream>>,
    state: Mutex<State>,
    status_cv: Condvar,
    want_subscribe: AtomicBool,
    want_audio: AtomicBool,
    acks: Mutex<HashMap<u32, SyncSender<Option<String>>>>,
    next_id: AtomicU32,
    closed: AtomicBool,
    events: Mutex<Sender<ClientEvent>>,
}

fn lock<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|p| p.into_inner())
}

pub struct Client {
    inner: Arc<Inner>,
    events: Mutex<Option<Receiver<ClientEvent>>>,
    reader: Option<JoinHandle<()>>,
}

fn spawn_daemon(spec: &SpawnSpec, dir: &std::path::Path) -> Result<(), String> {
    std::fs::create_dir_all(dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    let log = std::fs::OpenOptions::new().create(true).append(true).open(dir.join(LOG_FILE)).map_err(|e| format!("dn2d log: {e}"))?;
    let err = log.try_clone().map_err(|e| e.to_string())?;
    let mut cmd = Command::new(&spec.exe);
    cmd.args(&spec.args).arg("--dir").arg(dir).stdin(Stdio::null()).stdout(log).stderr(err);
    let mut child = sys::detached(&mut cmd)
        .spawn()
        .map_err(|e| format!("cannot start {}: {e}", spec.exe.display()))?;
    // reap it when it exits (no zombie while the app runs on)
    std::thread::spawn(move || child.wait());
    Ok(())
}

/// Connect + HELLO + WELCOME. Starts dn2d (at most once a second) while nothing answers.
fn establish(opts: &ClientOptions, abort: &AtomicBool) -> Result<(UnixStream, Msg), String> {
    let sock = opts.dir.join(SOCKET_FILE);
    let end = Instant::now() + opts.connect_timeout;
    let mut spawned: Option<Instant> = None;
    let mut last = String::new();
    while !abort.load(Relaxed) {
        match UnixStream::connect(&sock) {
            Ok(mut s) => {
                no_sigpipe(&s);
                s.set_read_timeout(Some(Duration::from_secs(2))).map_err(|e| e.to_string())?;
                write_msg(&mut s, &Msg::Hello { version: VERSION, name: opts.name.clone() }).map_err(|e| e.to_string())?;
                match read_msg(&mut s) {
                    Ok(Some(w @ Msg::Welcome { .. })) => {
                        s.set_read_timeout(None).map_err(|e| e.to_string())?;
                        return Ok((s, w));
                    }
                    Ok(Some(Msg::Refused(why))) => return Err(format!("dn2d refused: {why}")),
                    Ok(other) => last = format!("dn2d answered {other:?}"),
                    Err(e) => last = format!("dn2d handshake: {e}"),
                }
            }
            Err(e) => {
                last = format!("no dn2d at {}: {e}", sock.display());
                if let Some(spec) = &opts.spawn {
                    if spawned.is_none_or(|t| t.elapsed() >= RESPAWN_EVERY) {
                        spawned = Some(Instant::now());
                        spawn_daemon(spec, &opts.dir)?;
                    }
                }
            }
        }
        if Instant::now() >= end {
            break;
        }
        std::thread::sleep(Duration::from_millis(50));
    }
    Err(if opts.spawn.is_none() && spawned.is_none() { format!("{last} (and no dn2d binary to start: set DN2D_EXE)") } else { last })
}

/// Who holds the DN2 through the dn2d in a directory (`holders`).
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Holders {
    /// No dn2d answers there.
    NoDn2d,
    /// A dn2d let the question in (it is of the holder's process, or nobody held the DN2); these are its clients other
    /// than the question, in the order they came (empty: none).
    Clients(Vec<String>),
    /// The dn2d refused the question: this program holds the DN2.
    Held(String),
}

/// The names in a status: its `holder:` lines; a dn2d before them lists its clients only on the `clients` line.
fn holder_names(status: &str, asker: &str) -> Vec<String> {
    let lines: Vec<String> = status.lines().filter_map(|l| l.strip_prefix(crate::hub::HOLDER_LINE)).map(str::to_string).collect();
    if !lines.is_empty() || status.lines().any(|l| l.starts_with("sharing: ")) {
        return lines;
    }
    let clients = status.lines().find_map(|l| l.strip_prefix("clients (")).and_then(|l| l.split_once("): ")).map_or("", |(_, c)| c);
    clients.split('"').skip(1).step_by(2).filter(|n| *n != asker).map(str::to_string).collect()
}

/// Ask the dn2d in `dir` who holds the DN2, as a client named `name` for a moment; never starts a dn2d. A host asks it
/// before it starts its own (`embedded`) to tell the User which program to quit. While nobody holds the DN2 the question
/// itself holds it for that moment (a program connecting just then is refused once and tries again).
pub fn holders(dir: &Path, name: &str, timeout: Duration) -> Result<Holders, String> {
    let Ok(mut s) = UnixStream::connect(dir.join(SOCKET_FILE)) else { return Ok(Holders::NoDn2d) };
    no_sigpipe(&s);
    s.set_read_timeout(Some(timeout)).map_err(|e| e.to_string())?;
    write_msg(&mut s, &Msg::Hello { version: VERSION, name: name.to_string() }).map_err(|e| format!("dn2d: {e}"))?;
    let end = Instant::now() + timeout;
    let mut asked = false;
    let answer = loop {
        if Instant::now() >= end {
            break Err("dn2d did not answer STATUS".to_string());
        }
        match read_msg(&mut s) {
            Ok(Some(Msg::Welcome { .. })) if !asked => {
                write_msg(&mut s, &Msg::Status).map_err(|e| format!("dn2d: {e}"))?;
                asked = true;
            }
            Ok(Some(Msg::StatusText(t))) => break Ok(Holders::Clients(holder_names(&t, name))),
            Ok(Some(Msg::Refused(why))) => break crate::proto::holder_in(&why).map(|h| Holders::Held(h.to_string())).ok_or(format!("dn2d refused: {why}")),
            Ok(Some(_)) => {}
            Ok(None) => break Err("dn2d closed the connection".into()),
            Err(e) => break Err(format!("dn2d: {e}")),
        }
    };
    let _ = s.shutdown(std::net::Shutdown::Both);
    answer
}

/// The program that holds the DN2 through the dn2d in `dir`, when it is another one than this process (a command-line
/// tool checks it first and stops with "<holder> holds the DN2"). `None`: no dn2d, nobody else holds it, or no answer.
pub fn holder_elsewhere(dir: &Path, name: &str) -> Option<String> {
    match holders(dir, name, Duration::from_secs(2)) {
        Ok(Holders::Held(h)) => Some(h),
        _ => None,
    }
}

impl Inner {
    fn emit(&self, e: ClientEvent) {
        let _ = lock(&self.events).send(e);
    }

    fn install(&self, s: &UnixStream, welcome: Msg) -> Result<(), String> {
        let Msg::Welcome { pid, shm, device, .. } = welcome else { return Err("no WELCOME".into()) };
        let clone = s.try_clone().map_err(|e| e.to_string())?;
        // under the writer's lock: a client being dropped (closed, writer taken) never gets a new socket
        let mut w = lock(&self.writer);
        if self.closed.load(Relaxed) {
            return Err("client closed".into());
        }
        *w = Some(clone);
        let mut st = lock(&self.state);
        st.connected = true;
        st.pid = pid;
        st.shm = shm;
        st.device = device;
        Ok(())
    }

    fn write(&self, m: &Msg) -> Result<(), String> {
        let mut w = lock(&self.writer);
        let s = w.as_mut().ok_or("dn2d not connected (reconnecting)")?;
        write_msg(s, m).map_err(|e| format!("dn2d: {e}"))
    }

    fn on_msg(&self, m: Msg) {
        match m {
            Msg::Body(b) => self.emit(ClientEvent::Body(b)),
            Msg::Device(d) => {
                lock(&self.state).device = d.clone();
                self.emit(ClientEvent::Device(d));
            }
            Msg::Sent { id, error } => {
                if let Some(tx) = lock(&self.acks).remove(&id) {
                    let _ = tx.try_send(error);
                }
            }
            Msg::AudioState { streaming, error } => {
                {
                    let mut st = lock(&self.state);
                    st.streaming = streaming;
                    st.audio_error = error.clone();
                }
                self.emit(ClientEvent::Audio { streaming, error });
            }
            Msg::StatusText(t) => {
                lock(&self.state).status = Some(t);
                self.status_cv.notify_all();
            }
            Msg::Recall { mine, news } => self.emit(ClientEvent::Recall { mine, news }),
            Msg::Refused(why) => self.emit(ClientEvent::Lost(format!("dn2d refused: {why}"))),
            _ => {}
        }
    }

    fn mark_down(&self) {
        *lock(&self.writer) = None;
        {
            let mut st = lock(&self.state);
            st.connected = false;
            st.streaming = false;
            st.device = None; // until a dn2d says again
        }
        for (_, tx) in lock(&self.acks).drain() {
            let _ = tx.try_send(Some("dn2d connection lost".into()));
        }
    }

    /// After a reconnect: say again what this client wants.
    fn restore_wishes(&self) -> Result<(), String> {
        if self.want_subscribe.load(Relaxed) {
            self.write(&Msg::Subscribe(true))?;
        }
        if self.want_audio.load(Relaxed) {
            self.write(&Msg::Audio(true))?;
        }
        Ok(())
    }
}

fn reader_loop(inner: Arc<Inner>, mut s: UnixStream) {
    loop {
        while let Ok(Some(m)) = read_msg(&mut s) {
            inner.on_msg(m);
        }
        inner.mark_down();
        if inner.closed.load(Relaxed) {
            return;
        }
        if !inner.opts.reconnect {
            inner.emit(ClientEvent::Lost("dn2d closed the connection".into()));
            return;
        }
        loop {
            if inner.closed.load(Relaxed) {
                return;
            }
            match establish(&inner.opts, &inner.closed).and_then(|(s2, w)| inner.install(&s2, w).map(|()| s2)) {
                Ok(s2) => {
                    s = s2;
                    let dev = {
                        let mut st = lock(&inner.state);
                        st.generation += 1;
                        st.device.clone()
                    };
                    let _ = inner.restore_wishes();
                    inner.emit(ClientEvent::Reconnected);
                    inner.emit(ClientEvent::Device(dev));
                    break;
                }
                Err(e) if e.starts_with("dn2d refused") => {
                    inner.emit(ClientEvent::Lost(e));
                    return;
                }
                Err(_) => std::thread::sleep(Duration::from_millis(200)),
            }
        }
    }
}

impl Client {
    /// Connect (starting dn2d if `opts.spawn` says how), and keep the connection.
    pub fn connect(opts: ClientOptions) -> Result<Client, String> {
        let closed = AtomicBool::new(false);
        let (s, welcome) = establish(&opts, &closed)?;
        let (tx, rx) = channel();
        let inner = Arc::new(Inner {
            opts,
            writer: Mutex::new(None),
            state: Mutex::new(State::default()),
            status_cv: Condvar::new(),
            want_subscribe: AtomicBool::new(false),
            want_audio: AtomicBool::new(false),
            acks: Mutex::new(HashMap::new()),
            next_id: AtomicU32::new(1),
            closed,
            events: Mutex::new(tx),
        });
        inner.install(&s, welcome)?;
        let i2 = inner.clone();
        let reader = std::thread::Builder::new().name("dn2d-client-reader".into()).spawn(move || reader_loop(i2, s)).map_err(|e| e.to_string())?;
        Ok(Client { inner, events: Mutex::new(Some(rx)), reader: Some(reader) })
    }

    /// The events (bodies, DN2 and audio changes, reconnects). Once.
    pub fn take_events(&self) -> Option<Receiver<ClientEvent>> {
        lock(&self.events).take()
    }

    /// Receive every body the DN2 sends (`ClientEvent::Body`).
    pub fn subscribe(&self, on: bool) -> Result<(), String> {
        self.inner.want_subscribe.store(on, Relaxed);
        self.inner.write(&Msg::Subscribe(on))
    }

    /// Ask for the audio stream (dn2d streams while at least one client asks).
    pub fn set_audio(&self, on: bool) -> Result<(), String> {
        self.inner.want_audio.store(on, Relaxed);
        self.inner.write(&Msg::Audio(on))
    }

    /// One body to the DN2 (EP 0x02); returns once dn2d says how the USB write ended.
    pub fn send_body(&self, body: &[u8]) -> Result<(), String> {
        if body.is_empty() || body.len() >= 512 {
            return Err(format!("refused: a {}-byte body (USB writes are 1..511 B)", body.len()));
        }
        let id = self.inner.next_id.fetch_add(1, Relaxed);
        let (tx, rx) = sync_channel(1);
        lock(&self.inner.acks).insert(id, tx);
        if let Err(e) = self.inner.write(&Msg::Send { id, body: body.to_vec() }) {
            lock(&self.inner.acks).remove(&id);
            return Err(e);
        }
        match rx.recv_timeout(SEND_TIMEOUT) {
            Ok(None) => Ok(()),
            Ok(Some(e)) => Err(e),
            Err(_) => {
                lock(&self.inner.acks).remove(&id);
                Err("dn2d did not confirm the write".into())
            }
        }
    }

    /// Copy the DN2's project (`ClientEvent::Recall` tells how it goes).
    pub fn recall_copy(&self) -> Result<(), String> {
        self.recall_copy_for(None, false)
    }

    /// `into`: dn2d files the copy there too, also when this client has left by then. `after_load`: this client loaded a
    /// project before; if the DN2 went back to another one since, the end is `News::AnotherProject` and nothing is filed.
    pub fn recall_copy_for(&self, into: Option<&Path>, after_load: bool) -> Result<(), String> {
        self.inner.write(&Msg::RecallCopy { after_load, into: into.map(|p| p.display().to_string()) })
    }

    /// Load the project in `file` into the DN2, after a snapshot of what it holds. `cut_ok`: after `News::WouldCut`,
    /// with the person's yes.
    pub fn recall_load(&self, file: &Path, cut_ok: bool) -> Result<(), String> {
        self.recall_load_for(file, cut_ok, false)
    }

    /// `host_tempo`: this client's host drives the DN2's tempo, so a project that differs only there is already loaded.
    pub fn recall_load_for(&self, file: &Path, cut_ok: bool, host_tempo: bool) -> Result<(), String> {
        let file = file.to_str().ok_or("the file's path is not UTF-8")?.to_string();
        self.inner.write(&Msg::RecallLoad { cut_ok, host_tempo, file })
    }

    pub fn recall_cancel(&self) -> Result<(), String> {
        self.inner.write(&Msg::RecallCancel)
    }

    /// dn2d's status lines.
    pub fn status(&self, timeout: Duration) -> Result<String, String> {
        lock(&self.inner.state).status = None;
        self.inner.write(&Msg::Status)?;
        let st = lock(&self.inner.state);
        let (mut st, _) = self.inner.status_cv.wait_timeout_while(st, timeout, |s| s.status.is_none()).unwrap_or_else(|p| p.into_inner());
        st.status.take().ok_or_else(|| "dn2d did not answer STATUS".into())
    }

    pub fn device(&self) -> Option<String> {
        lock(&self.inner.state).device.clone()
    }

    pub fn shm_name(&self) -> String {
        lock(&self.inner.state).shm.clone()
    }

    pub fn daemon_pid(&self) -> u32 {
        lock(&self.inner.state).pid
    }

    /// Bumped at every reconnect (a new dn2d: a new shared memory).
    pub fn generation(&self) -> u64 {
        lock(&self.inner.state).generation
    }

    pub fn is_connected(&self) -> bool {
        lock(&self.inner.state).connected
    }

    /// (streaming, last error) as dn2d last said.
    pub fn audio(&self) -> (bool, Option<String>) {
        let st = lock(&self.inner.state);
        (st.streaming, st.audio_error.clone())
    }
}

impl Drop for Client {
    fn drop(&mut self) {
        self.inner.closed.store(true, Relaxed);
        // Write side first, so dn2d reads every message sent before the end (a copy filed for a plugin that is closing):
        // on Windows closing both sides while dn2d's news is unread resets the socket, and dn2d loses what it had not
        // read yet (measured on WOTS 2026-12-21: the RecallCopy of `a_copy_is_filed_for_a_client_that_has_left`). dn2d
        // answers the end by closing, which ends the reader; it gets a short time for that.
        let writer = lock(&self.inner.writer).take();
        if let Some(s) = &writer {
            let _ = s.shutdown(std::net::Shutdown::Write);
        }
        if let Some(r) = self.reader.take() {
            let until = Instant::now() + CLOSE_WAIT;
            while !r.is_finished() && Instant::now() < until {
                std::thread::sleep(Duration::from_millis(2));
            }
            if let Some(s) = &writer {
                let _ = s.shutdown(std::net::Shutdown::Both);
            }
            let _ = r.join();
        }
    }
}
