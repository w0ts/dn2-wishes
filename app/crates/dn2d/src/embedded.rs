// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d on a thread inside another program (a host that uses the DN2 too), when no dn2d runs yet. It is the same dn2d
//! as the binary (`daemon::bind` + `Bound::run`, the same backend, the same directory, socket, shared memory and lock),
//! so the Wishes app and plugin started later connect to it as to any dn2d.
//!
//! - [`start`] takes the lock on the caller's thread: `Err(DaemonError::AlreadyRunning)` means another dn2d runs (in
//!   another process or already in this one); the host is then only a client of it and that dn2d's settings hold
//!   (read them with [`crate::Shm::stream_params`] once connected).
//! - [`Handle::stop`] (or dropping the handle) stops it cleanly; [`start`] may be called again afterwards, in the same
//!   process, as often as wanted.
//! - Nothing process-wide is touched: no signal handler (the binary installs its own), no umask, no working directory,
//!   no environment. What stays in the process after a stop: the log's start time (`hub::log`, its timestamps go on
//!   counting from the first start) and the pid file, which holds the host's pid until the next dn2d writes its own.
//! - The log goes to the host's standard error, as the binary's does to its own (`dn2d.log` when a client started it).
//! - **One program per DN2** (every dn2d, `daemon::admit`): an embedded dn2d's host holds the DN2 for as long as it
//!   runs: connections from this process are let in (the peer's pid, `sys::peer_pid`), any other program's client is
//!   answered "<holder> holds the DN2" (`proto::holds_text`; the holder's name is its first client's HELLO name, e.g.
//!   "Fades"). Before starting, a host asks a running dn2d who holds it with [`crate::holders`] ("Wishes (Live plugin)
//!   holds the DN2, quit it").
//!
//! When the host stops its dn2d, the clients it serves (a Wishes app, a plugin) read the end of their connection and
//! reconnect by themselves: each starts its own dn2d binary (`ClientOptions::spawn`), which finds the DN2 and the lock
//! already let go of (`Bound::run`'s order), and asks for the audio again. A host's own clients should not start a dn2d
//! binary (`spawn: None`): the host calls [`start`] again instead when it sees its client disconnected.

use crate::backend::Backend;
use crate::daemon::{self, DaemonError};
use crate::engine::AutoBackend;
use crate::paths::Config;
use crate::usb::UsbBackend;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::thread::JoinHandle;

/// The DN2 as dn2d drives it for the User: direct USB (B) with `cfg.stream`, or Elektron's Engine (A) when its driver
/// holds the DN2, both sending the host's song as `cfg.sync` allows. The binary and [`start`] both use this one.
pub fn user_backend(cfg: &Config) -> Box<dyn Backend> {
    Box::new(user_auto(cfg))
}

fn user_auto(cfg: &Config) -> AutoBackend {
    AutoBackend::new(UsbBackend::new(cfg.stream.audio(), cfg.sync), cfg.sync)
}

/// The settings a host's dn2d runs with: the binary's (`Config::default().for_user()`: the usual directory, so every
/// client finds it), but no idle exit: the host decides when it stops.
pub fn host_config() -> Config {
    Config { idle_exit: None, ..Config::default().for_user() }
}

/// A dn2d running on a thread of this process. Dropping it stops it as [`Handle::stop`] does.
pub struct Handle {
    stop: Arc<AtomicBool>,
    thread: Option<JoinHandle<Result<(), DaemonError>>>,
    cfg: Config,
}

/// Start dn2d on a thread with the User's DN2 ([`user_backend`]).
pub fn start(cfg: Config) -> Result<Handle, DaemonError> {
    let backend = user_backend(&cfg);
    start_with(cfg, backend)
}

/// Start dn2d on a thread with this backend (tests: a fake DN2). The lock, the shared memory and the socket are taken
/// before it returns, so a client may connect at once.
pub fn start_with(cfg: Config, backend: Box<dyn Backend>) -> Result<Handle, DaemonError> {
    let bound = daemon::bind(cfg.clone())?.held_by_this_process();
    let stop = Arc::new(AtomicBool::new(false));
    let s2 = stop.clone();
    let thread = std::thread::Builder::new()
        .name("dn2d".into())
        .spawn(move || bound.run(backend, s2))
        .map_err(|e| DaemonError::Setup(format!("dn2d thread: {e}")))?;
    Ok(Handle { stop, thread: Some(thread), cfg })
}

impl Handle {
    pub fn config(&self) -> &Config {
        &self.cfg
    }

    /// False once it ended by itself (an idle exit, when `cfg.idle_exit` asks for one) or was stopped.
    pub fn is_running(&self) -> bool {
        self.thread.as_ref().is_some_and(|t| !t.is_finished())
    }

    /// Stop it and wait until everything is let go of (audio, USB, socket, shared memory, lock, then the clients'
    /// connections). Takes up to one hub tick (50 ms) plus the time the DN2's interfaces take to close. When its hub
    /// died by a panic (it then ended by itself, its clients' connections ended too) this says so as an error.
    pub fn stop(mut self) -> Result<(), DaemonError> {
        self.finish()
    }

    fn finish(&mut self) -> Result<(), DaemonError> {
        self.stop.store(true, Relaxed);
        match self.thread.take().map(JoinHandle::join) {
            None => Ok(()),
            Some(Ok(r)) => r,
            Some(Err(_)) => Err(DaemonError::Setup("the dn2d thread panicked".into())),
        }
    }
}

impl Drop for Handle {
    fn drop(&mut self) {
        let _ = self.finish();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::paths::StreamOptions;

    /// Builds the backend only: nothing here opens a USB device.
    #[test]
    fn the_stream_options_reach_the_usb_pipe_and_the_default_is_unchanged() {
        let with = |stream| Config { stream, ..Config::in_dir("/x".into()) };
        let d = user_auto(&with(StreamOptions::default())).usb_options();
        let o = obusb::AudioOptions::default();
        assert_eq!((d.blocks_per_transfer, d.jitter_ms, d.in_flight, d.out_in_flight), (o.blocks_per_transfer, o.jitter_ms, o.in_flight, o.out_in_flight));
        let s = user_auto(&with(StreamOptions { transfer_blocks: 12, jitter_ms: 4.0 })).usb_options();
        assert_eq!((s.blocks_per_transfer, s.jitter_ms, s.in_flight), (12, 4.0, 24));
        assert_eq!(user_backend(&with(StreamOptions::default())).kind(), "USB");
    }

    #[test]
    fn a_host_config_never_exits_by_itself_and_uses_the_usual_place() {
        let c = host_config();
        assert_eq!(c.idle_exit, None);
        assert_eq!((c.dir, c.shm_name, c.stream), (Config::default().dir, Config::default().shm_name, StreamOptions::default()));
    }
}
