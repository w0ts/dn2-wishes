//! What the editor shows: written by the link worker (strings, under a mutex the audio thread never touches) and the
//! audio thread (atomics only).

use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, AtomicU8, Ordering::Relaxed};
use std::sync::Mutex;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
pub enum LinkState {
    /// The host has not activated the plugin.
    Idle = 0,
    /// Another Wishes plugin owns the routing: this one is silent.
    OtherInstance = 1,
    /// Reaching dn2d (starting it if needed).
    Connecting = 2,
    /// dn2d could not be reached (`Status::error` says why); retried every 2 s.
    NoDn2d = 3,
    /// Connected to dn2d, reading its ring.
    Connected = 4,
}

impl LinkState {
    fn from_u8(v: u8) -> LinkState {
        match v {
            1 => LinkState::OtherInstance,
            2 => LinkState::Connecting,
            3 => LinkState::NoDn2d,
            4 => LinkState::Connected,
            _ => LinkState::Idle,
        }
    }
}

#[derive(Default)]
pub struct Status {
    state: AtomicU8,
    /// The host activated the plugin (initialize .. deactivate).
    pub active: AtomicBool,
    pub dn2d_pid: AtomicU32,
    pub streaming: AtomicBool,
    pub overruns: AtomicU64,
    pub lost_frames: AtomicU64,
    pub underruns: AtomicU64,
    pub backlogs: AtomicU64,
    pub latency_samples: AtomicU32,
    pub host_rate: AtomicU32,
    pub max_block: AtomicU32,
    /// dn2d's round trip in frames (0 = not known), was it measured, is the DN2 started, starts that came too late.
    pub trip: AtomicU32,
    pub may_follow: AtomicBool,
    pub trip_measured: AtomicBool,
    pub following: AtomicBool,
    pub late_starts: AtomicU32,
    /// The ring holds the target and the outputs play.
    pub running: AtomicBool,
    device: Mutex<String>,
    error: Mutex<String>,
}

fn lock<T>(m: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    m.lock().unwrap_or_else(|p| p.into_inner())
}

impl Status {
    pub fn state(&self) -> LinkState {
        LinkState::from_u8(self.state.load(Relaxed))
    }

    pub fn set_state(&self, s: LinkState) {
        self.state.store(s as u8, Relaxed);
    }

    /// Not from the audio thread.
    pub fn device(&self) -> String {
        lock(&self.device).clone()
    }

    pub fn set_device(&self, d: &str) {
        let mut g = lock(&self.device);
        if *g != d {
            *g = d.to_string();
        }
    }

    pub fn error(&self) -> String {
        lock(&self.error).clone()
    }

    pub fn set_error(&self, e: &str) {
        let mut g = lock(&self.error);
        if *g != e {
            *g = e.to_string();
        }
    }
}

/// The status line while the plugin has no dn2d: "<holder> holds the DN2" when another program holds it (one program
/// per DN2; the plugin attaches by itself once that one quits), else why dn2d cannot be reached.
pub fn no_dn2d_line(error: &str) -> String {
    match dn2d::proto::holder_in(error) {
        Some(h) => format!("{} (the plugin connects by itself once it quits)", dn2d::proto::holds_text(h)),
        None => format!("dn2d not reachable: {error} (retrying)"),
    }
}
