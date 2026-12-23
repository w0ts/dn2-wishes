// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d on a thread of a host program (`dn2d::embedded`): start, stop and start again in one process, clients, the
//! stream options, and what the host's clients do when it stops. A fake DN2 only; the handover starts the binary with
//! `--fake`.

mod common;

use common::{wait_for, Dir, Running};
use dn2d::backend::{Backend, Deliver};
use dn2d::daemon::{acquire_lock, DaemonError};
use dn2d::firmware::Firmware;
use dn2d::embedded::{self, Handle};
use dn2d::fake::{FakeBackend, FakeControl, FAKE_NAME};
use dn2d::{Client, ClientEvent, Config, Holders, RingWriter, Shm, SpawnSpec, StreamOptions, StreamParams};
use std::time::{Duration, Instant};

const BIN: &str = env!("CARGO_BIN_EXE_dn2d");

fn start(cfg: Config) -> (Handle, FakeControl) {
    let (backend, fake) = FakeBackend::new();
    (embedded::start_with(cfg, Box::new(backend)).expect("embedded dn2d"), fake)
}

/// SIGINT's and SIGTERM's handlers as they are now (unchanged by the query).
#[cfg(unix)]
fn signal_handlers() -> [libc::sighandler_t; 2] {
    [libc::SIGINT, libc::SIGTERM].map(|sig| {
        // SAFETY: a query only (no new action); `old` is a valid sigaction to fill.
        unsafe {
            let mut old: libc::sigaction = std::mem::zeroed();
            libc::sigaction(sig, std::ptr::null(), &mut old);
            old.sa_sigaction
        }
    })
}

#[test]
fn started_stopped_and_started_again_in_one_process() {
    #[cfg(unix)]
    let handlers = signal_handlers();
    let dir = Dir::new("embedded-again");
    for round in 0..3 {
        let (h, fake) = start(dir.config());
        assert!(h.is_running());
        // a client connects at once: the socket was bound before `start` returned
        let c = Client::connect(dir.client(&format!("round {round}"))).unwrap();
        assert_eq!(c.daemon_pid(), std::process::id(), "dn2d runs in this process");
        assert_eq!(c.device().as_deref(), Some(FAKE_NAME));
        c.set_audio(true).unwrap();
        assert!(wait_for(Duration::from_secs(3), || fake.audio_starts() == 1), "audio for its client");
        // a second one, in this process or any other, refuses while it runs
        let (backend, _) = FakeBackend::new();
        let second = embedded::start_with(dir.config(), Box::new(backend));
        assert_eq!(second.err(), Some(DaemonError::AlreadyRunning(Some(std::process::id()))));
        h.stop().unwrap();
        assert!(wait_for(Duration::from_secs(3), || !c.is_connected()), "its client sees it go");
        assert!(!dir.0.join("dn2d.sock").exists(), "the socket is gone");
        drop(acquire_lock(&dir.0.join("dn2d.lock")).expect("the lock is free after a stop"));
        assert!(Shm::open(&dir.config().shm_name).is_err() || cfg!(windows), "the region is unnamed (macOS)");
    }
    #[cfg(unix)]
    assert_eq!(signal_handlers(), handlers, "no signal handler was installed");
}

/// A dn2d already runs (here as the plain `daemon::run`, as the binary does): the host is only its client.
#[test]
fn a_host_finds_a_running_dn2d_and_is_only_its_client() {
    let dir = Dir::new("embedded-client");
    let mut d = Running::start(dir.config());
    assert!(matches!(embedded::start_with(dir.config(), Box::new(FakeBackend::new().0)), Err(DaemonError::AlreadyRunning(_))));
    let c = Client::connect(dir.client("host")).unwrap();
    assert_eq!(c.device().as_deref(), Some(FAKE_NAME));
    c.set_audio(true).unwrap();
    assert!(wait_for(Duration::from_secs(3), || d.fake.audio_starts() == 1), "the running dn2d streams for it");
    d.stop().unwrap();
    assert!(wait_for(Duration::from_secs(3), || !c.is_connected()));
    // the host then starts its own (its client, without a binary to start, finds it)
    let (_h, _) = start(dir.config());
    assert!(wait_for(Duration::from_secs(5), || c.is_connected()), "its client is served by the host's dn2d");
    assert_eq!(c.daemon_pid(), std::process::id());
}

#[test]
fn dropping_the_handle_stops_it() {
    let dir = Dir::new("embedded-drop");
    let (h, _) = start(dir.config());
    drop(h);
    assert!(!dir.0.join("dn2d.sock").exists());
    drop(acquire_lock(&dir.0.join("dn2d.lock")).expect("the lock is free"));
}

#[test]
fn bad_stream_options_take_nothing() {
    let dir = Dir::new("embedded-bad");
    let mut cfg = dir.config();
    cfg.stream.transfer_blocks = 20;
    let r = embedded::start_with(cfg, Box::new(FakeBackend::new().0));
    assert!(matches!(&r, Err(DaemonError::Setup(e)) if e.contains("blocks per transfer")), "{:?}", r.err());
    assert!(!dir.0.join("dn2d.sock").exists());
}

/// The fake DN2, with what a test needs on top: the burst it reports (the Engine's 128, say), or a panic in the hub's
/// thread when a client asks for audio.
struct Odd {
    fake: FakeBackend,
    burst: Option<u32>,
    panic_on_audio: bool,
}

impl Backend for Odd {
    fn kind(&self) -> &'static str {
        self.fake.kind()
    }
    fn firmware(&self) -> Box<dyn Firmware> {
        self.fake.firmware()
    }
    fn open(&mut self, deliver: Deliver) -> Result<Option<String>, String> {
        self.fake.open(deliver)
    }
    fn send(&mut self, body: &[u8]) -> Result<(), String> {
        self.fake.send(body)
    }
    fn close(&mut self) {
        self.fake.close()
    }
    fn start_audio(&mut self, writer: RingWriter, log: &mut dyn FnMut(String)) -> Result<(), String> {
        assert!(!self.panic_on_audio, "a hub that panics (test)");
        self.fake.start_audio(writer, log)
    }
    fn stop_audio(&mut self) -> Option<String> {
        self.fake.stop_audio()
    }
    fn audio_alive(&self) -> bool {
        self.fake.audio_alive()
    }
    fn audio_status(&self) -> Option<String> {
        self.fake.audio_status()
    }
    fn transfer_frames(&self) -> u32 {
        match self.burst {
            Some(b) if self.fake.audio_alive() => b,
            _ => self.fake.transfer_frames(),
        }
    }
}

fn odd(burst: Option<u32>, panic_on_audio: bool) -> Box<dyn Backend> {
    Box::new(Odd { fake: FakeBackend::new().0, burst, panic_on_audio })
}

#[test]
fn clients_read_the_running_dn2ds_stream_settings() {
    let dir = Dir::new("embedded-params");
    let shm_of = |c: &Client| Shm::open(&c.shm_name()).unwrap().stream_params();
    let streaming = |c: &Client| {
        c.set_audio(true).unwrap();
        assert!(wait_for(Duration::from_secs(3), || c.audio().0), "streaming");
    };
    {
        let (_h, _) = start(dir.config());
        let c = Client::connect(dir.client("default")).unwrap();
        assert_eq!(shm_of(&c), StreamParams { transfer_frames: 0, jitter_frames: 480 }, "no stream yet: the burst is not known");
        streaming(&c);
        assert_eq!(shm_of(&c), StreamParams { transfer_frames: 168, jitter_frames: 480 }, "the fake's 24-block transfers");
    }
    // a stream that is not B's (the Engine, A): the header says what runs, not the configured 12 blocks (84 frames)
    let mut cfg = dir.config();
    cfg.stream = StreamOptions { transfer_blocks: 12, jitter_ms: 4.0 };
    let _h = embedded::start_with(cfg, odd(Some(128), false)).unwrap();
    let c = Client::connect(dir.client("host")).unwrap();
    assert_eq!(shm_of(&c), StreamParams { transfer_frames: 0, jitter_frames: 192 });
    streaming(&c);
    assert_eq!(shm_of(&c), StreamParams { transfer_frames: 128, jitter_frames: 192 });
    // a host that wanted other settings finds this dn2d running: it keeps its settings, and the host reads them
    let mut other = dir.config();
    other.stream = StreamOptions::default();
    assert!(matches!(embedded::start_with(other, Box::new(FakeBackend::new().0)), Err(DaemonError::AlreadyRunning(_))));
    assert_eq!(shm_of(&c), StreamParams { transfer_frames: 128, jitter_frames: 192 });
}

/// The hub's thread panics: dn2d still ends its clients' connections and lets go of everything, and the host's stop
/// (and drop) return.
#[test]
fn a_panicking_hub_still_ends_its_clients_connections() {
    let dir = Dir::new("embedded-panic");
    let h = embedded::start_with(dir.config(), odd(None, true)).unwrap();
    let c = Client::connect(dir.client("plugin")).unwrap();
    let ev = c.take_events().unwrap();
    c.set_audio(true).unwrap(); // the hub panics on it
    assert!(wait_for(Duration::from_secs(3), || !c.is_connected()), "the client reads the end of its connection");
    assert!(wait_for(Duration::from_secs(3), || !h.is_running()), "dn2d ended by itself");
    let r = h.stop();
    assert!(matches!(&r, Err(DaemonError::Setup(e)) if e.contains("panicked")), "{r:?}");
    assert!(!dir.0.join("dn2d.sock").exists());
    drop(acquire_lock(&dir.0.join("dn2d.lock")).expect("the lock is free"));
    drop(c);
    assert!(ev.try_iter().all(|e| !matches!(e, ClientEvent::Lost(_))), "it would reconnect, never lost for good");
    // dropping a handle whose hub panicked returns as well
    let h = embedded::start_with(dir.config(), odd(None, true)).unwrap();
    let c = Client::connect(dir.client("again")).unwrap();
    c.set_audio(true).unwrap();
    assert!(wait_for(Duration::from_secs(3), || !c.is_connected()));
    drop(h);
    drop(acquire_lock(&dir.0.join("dn2d.lock")).expect("the lock is free after the drop"));
}

/// The host quits while another program's client (the Wishes app, a plugin) uses its dn2d: that client starts its own
/// dn2d binary and is served again, audio included, within a bound.
#[test]
fn a_client_of_a_stopping_host_goes_on_with_its_own_dn2d() {
    let dir = Dir::new("embedded-handover");
    let (h, fake) = start(dir.config());
    let mut o = dir.client("plugin");
    o.spawn = Some(SpawnSpec { exe: BIN.into(), args: vec!["--fake".into(), "--idle-exit".into(), "1".into()] });
    let c = Client::connect(o).unwrap();
    let ev = c.take_events().unwrap();
    c.subscribe(true).unwrap();
    c.set_audio(true).unwrap();
    assert!(wait_for(Duration::from_secs(3), || fake.audio_starts() == 1 && c.audio().0));
    assert_eq!(c.daemon_pid(), std::process::id());
    let t = Instant::now();
    h.stop().unwrap();
    let stopped = t.elapsed();
    assert!(wait_for(Duration::from_secs(5), || c.is_connected() && c.daemon_pid() != std::process::id()), "served by its own dn2d");
    let back = t.elapsed();
    assert!(wait_for(Duration::from_secs(5), || c.audio().0), "audio streams again");
    let audio = t.elapsed();
    eprintln!("host stop {stopped:?}, client connected again after {back:?}, streaming after {audio:?} (fake DN2)");
    assert!(back < Duration::from_secs(3), "reconnected in {back:?}: a first try lost to the lock would cost the 1 s respawn wait");
    assert_eq!(c.generation(), 1);
    assert!(ev.try_iter().any(|e| e == ClientEvent::Reconnected));
    c.send_body(&[0xff, 0x10]).unwrap();
    drop(c);
    // the binary exits 1 s after its last client; the test leaves nothing running
    assert!(wait_for(Duration::from_secs(5), || acquire_lock(&dir.0.join("dn2d.lock")).is_ok()), "the started dn2d exits");
}

/// Run by `a_client_of_another_process`, in a child process of this test binary: a client of the dn2d in
/// `DN2D_FOREIGN_DIR`, as another program would be. Does nothing in a plain test run.
#[test]
fn foreign_client() {
    let Some(dir) = std::env::var_os("DN2D_FOREIGN_DIR").map(std::path::PathBuf::from) else { return };
    println!("holders: {:?}", dn2d::holders(&dir, "Wishes (Live plugin)", Duration::from_secs(3)));
    let o = dn2d::ClientOptions { dir, name: "Wishes (Live plugin)".into(), spawn: None, connect_timeout: Duration::from_secs(3), reconnect: true };
    match Client::connect(o) {
        Ok(c) => println!("connected to pid {}", c.daemon_pid()),
        Err(e) => println!("connect: {e}"),
    }
}

/// What a client in another process prints (`foreign_client`).
fn a_client_of_another_process(dir: &Dir) -> String {
    let out = std::process::Command::new(std::env::current_exe().unwrap())
        .args(["foreign_client", "--exact", "--nocapture", "--test-threads=1"])
        .env("DN2D_FOREIGN_DIR", &dir.0)
        .output()
        .unwrap();
    assert!(out.status.success(), "{}", String::from_utf8_lossy(&out.stderr));
    String::from_utf8_lossy(&out.stdout).into_owned()
}

/// One program per DN2: a host's dn2d lets in the host's own clients only, from the start, and names the host.
#[test]
fn a_host_holds_the_dn2_and_refuses_other_programs() {
    let dir = Dir::new("embedded-held");
    let (_h, _) = start(dir.config());
    let out = a_client_of_another_process(&dir);
    assert!(out.contains("connect: dn2d refused: another program holds the DN2"), "before the host's first client: {out}");
    let fades = Client::connect(dir.client("Fades")).unwrap();
    let editor = Client::connect(dir.client("Fades editor")).unwrap();
    assert!(fades.is_connected() && editor.is_connected(), "the host's own clients");
    let out = a_client_of_another_process(&dir);
    assert!(out.contains("holders: Ok(Held(\"Fades\"))"), "{out}");
    assert!(out.contains("connect: dn2d refused: Fades holds the DN2"), "{out}");
    // the host itself asks: the others are its own clients
    assert_eq!(dn2d::holders(&dir.0, "Fades check", Duration::from_secs(2)), Ok(Holders::Clients(vec!["Fades".into(), "Fades editor".into()])));
    let st = editor.status(Duration::from_secs(2)).unwrap();
    assert!(st.contains("sharing: one program at a time") && st.lines().any(|l| l == "holder: Fades"), "{st}");
    assert!(fades.is_connected() && editor.is_connected(), "nobody of the host's was dropped");
}

/// The same rule in the binary's dn2d: the first program to connect holds the DN2 until its last connection closes.
#[test]
fn the_first_program_holds_the_dn2_until_its_last_client_leaves() {
    let dir = Dir::new("embedded-first");
    assert_eq!(dn2d::holders(&dir.0, "Fades", Duration::from_secs(1)), Ok(Holders::NoDn2d));
    let _d = Running::start(dir.config());
    let out = a_client_of_another_process(&dir);
    assert!(out.contains("holders: Ok(Clients([]))") && out.contains("connected to pid"), "free: another program gets in: {out}");
    let app = Client::connect(dir.client("Wishes app\nsecond line")).unwrap();
    let monitor = Client::connect(dir.client("Wishes app monitor")).unwrap();
    let out = a_client_of_another_process(&dir);
    assert!(out.contains("holders: Ok(Held(\"Wishes app second line\"))"), "names on one line: {out}");
    assert!(out.contains("connect: dn2d refused: Wishes app second line holds the DN2"), "{out}");
    assert_eq!(dn2d::holders(&dir.0, "Wishes plugin", Duration::from_secs(2)), Ok(Holders::Clients(vec!["Wishes app second line".into(), "Wishes app monitor".into()])));
    drop(app);
    let out = a_client_of_another_process(&dir);
    assert!(out.contains("Held(\"Wishes app monitor\")"), "held while the program has a connection: {out}");
    drop(monitor);
    assert!(wait_for(Duration::from_secs(3), || a_client_of_another_process(&dir).contains("connected to pid")), "free once its last client left");
}
