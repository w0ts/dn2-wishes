// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Shared helpers: a dn2d with a fake DN2 in this process, in its own directory under target/tmp.

use dn2d::daemon::{self, DaemonError};
use dn2d::fake::{FakeBackend, FakeControl};
use dn2d::{ClientOptions, Config};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

/// A fresh directory for one test (removed by `Dir`'s drop).
pub struct Dir(pub PathBuf);

impl Dir {
    pub fn new(tag: &str) -> Dir {
        let d = std::env::temp_dir().join(format!("dn2d-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        Dir(d)
    }

    pub fn config(&self) -> Config {
        let mut c = Config::in_dir(self.0.clone());
        c.retry = Duration::from_millis(100);
        c.audio_linger = Duration::from_millis(200);
        c.idle_exit = None;
        c
    }

    pub fn client(&self, name: &str) -> ClientOptions {
        ClientOptions { dir: self.0.clone(), name: name.into(), spawn: None, connect_timeout: Duration::from_secs(3), reconnect: true }
    }
}

impl Drop for Dir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

pub struct Running {
    pub stop: Arc<AtomicBool>,
    pub thread: Option<JoinHandle<Result<(), DaemonError>>>,
    pub fake: FakeControl,
}

impl Running {
    pub fn start(cfg: Config) -> Running {
        let (backend, fake) = FakeBackend::new();
        let stop = Arc::new(AtomicBool::new(false));
        let s2 = stop.clone();
        let sock = cfg.socket();
        let thread = std::thread::spawn(move || daemon::run(cfg, Box::new(backend), s2));
        assert!(wait_for(Duration::from_secs(3), || sock.exists()), "dn2d did not come up");
        Running { stop, thread: Some(thread), fake }
    }

    pub fn stop(&mut self) -> Result<(), DaemonError> {
        self.stop.store(true, Relaxed);
        self.thread.take().map(|t| t.join().unwrap()).unwrap_or(Ok(()))
    }
}

impl Drop for Running {
    fn drop(&mut self) {
        let _ = self.stop();
    }
}

pub fn wait_for(limit: Duration, mut ok: impl FnMut() -> bool) -> bool {
    let end = Instant::now() + limit;
    while Instant::now() < end {
        if ok() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(10));
    }
    ok()
}
