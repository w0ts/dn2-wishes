// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Where dn2d keeps its lock, socket and log, and the name of its shared memory.

use crate::recall::Allow;
use crate::sys::{user_cache, user_data, user_tag};
use std::path::{Path, PathBuf};
use std::time::Duration;

pub const LOCK_FILE: &str = "dn2d.lock";
/// The pid of the dn2d that holds the lock.
pub const PID_FILE: &str = "dn2d.pid";
pub const SOCKET_FILE: &str = "dn2d.sock";
pub const LOG_FILE: &str = "dn2d.log";
/// dn2d exits after this long without a client.
pub const DEFAULT_IDLE_EXIT: Duration = Duration::from_secs(10);
/// The stream keeps running this long after its last audio client left.
pub const DEFAULT_AUDIO_LINGER: Duration = Duration::from_secs(2);

/// `$DN2D_DIR`, else `~/Library/Caches/dn2d`.
pub fn default_dir() -> PathBuf {
    if let Some(d) = std::env::var_os("DN2D_DIR").filter(|d| !d.is_empty()) {
        return PathBuf::from(d);
    }
    user_cache().join("dn2d")
}

/// The folder of the app's and the plugin's own files in the user's data folder ("DN2" and "dn2app" until 2026-12-19).
pub const DATA: &str = "Wishes";

/// `$DN2_SNAPSHOTS`, else `~/Library/Application Support/Wishes/snapshots`: the User's data, never in Caches.
pub fn default_snapshots() -> PathBuf {
    if let Some(d) = std::env::var_os("DN2_SNAPSHOTS").filter(|d| !d.is_empty()) {
        return PathBuf::from(d);
    }
    user_data().join(DATA).join("snapshots")
}

/// FNV-1a, for a short stable tag of a directory.
fn fnv32(b: &[u8]) -> u32 {
    b.iter().fold(0x811c_9dc5u32, |h, &x| (h ^ x as u32).wrapping_mul(0x0100_0193))
}

/// `/dn2d.<uid>` for the default directory, `/dn2d.<uid>.<hash>` for any other (tests, a second instance).
pub fn shm_name_for(dir: &Path) -> String {
    if user_cache().join("dn2d") == dir {
        format!("/dn2d.{}", user_tag())
    } else {
        format!("/dn2d.{}.{:08x}", user_tag(), fnv32(dir.as_os_str().as_encoded_bytes()))
    }
}

/// Blocks per USB transfer a dn2d may be started with (direct USB, B). Fewer blocks = smaller bursts = a lower fill target
/// for the readers, at more transfers a second. Under 10 can hang a device (`obusb::pipe::MIN_BLOCKS`).
pub const TRANSFER_BLOCKS: [usize; 4] = [10, 12, 16, 24];

/// How dn2d streams the DN2's audio over direct USB (B). Set when dn2d starts, the same for every client; the readers find
/// them in the shared memory (`Shm::stream_params`). Through Elektron's Engine (A) the Engine sets its own transfers.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct StreamOptions {
    /// One of [`TRANSFER_BLOCKS`].
    pub transfer_blocks: usize,
    /// How late (ms beyond one transfer) a delivery may be: counted as "late" above it, and handed to the readers as
    /// the allowance their fill target needs (`obusb::AudioOptions::jitter_ms`).
    pub jitter_ms: f64,
}

impl Default for StreamOptions {
    /// Exactly what dn2d always ran with: `obusb::AudioOptions::default()` (24 blocks, 10 ms).
    fn default() -> StreamOptions {
        let o = obusb::AudioOptions::default();
        StreamOptions { transfer_blocks: o.blocks_per_transfer, jitter_ms: o.jitter_ms }
    }
}

impl StreamOptions {
    pub fn checked(self) -> Result<StreamOptions, String> {
        if !TRANSFER_BLOCKS.contains(&self.transfer_blocks) {
            return Err(format!("blocks per transfer: {} (allowed: {TRANSFER_BLOCKS:?})", self.transfer_blocks));
        }
        self.audio().checked().map(|_| self)
    }

    /// The USB pipe's options: these two, and as many IN transfers in flight as keep the same ~42 ms queue
    /// (`obusb::pipe::in_flight_for`; 12 at 24 blocks, as always), on top of the defaults.
    pub fn audio(&self) -> obusb::AudioOptions {
        obusb::AudioOptions {
            blocks_per_transfer: self.transfer_blocks,
            in_flight: obusb::pipe::in_flight_for(self.transfer_blocks),
            jitter_ms: self.jitter_ms,
            ..obusb::AudioOptions::default()
        }
    }

    /// What the readers are told (`Shm::set_stream_params`).
    pub fn params(&self) -> crate::shm::StreamParams {
        let a = self.audio();
        crate::shm::StreamParams { transfer_frames: a.frames_per_transfer() as u32, jitter_frames: a.jitter_frames() }
    }
}

/// dn2d's settings.
#[derive(Debug, Clone)]
pub struct Config {
    pub dir: PathBuf,
    pub shm_name: String,
    /// `None` = never exit for lack of clients.
    pub idle_exit: Option<Duration>,
    pub audio_linger: Duration,
    /// How often to look for the DN2 (and retry a failed audio start).
    pub retry: Duration,
    /// Total Recall: what is allowed, and where snapshots are kept.
    pub recall: Allow,
    pub snapshots: PathBuf,
    /// The USB stream (B).
    pub stream: StreamOptions,
    /// What may go to the DN2 of a host's song (`follow.rs`); `follow::Allow::current()` unless set.
    pub sync: crate::follow::Allow,
}

impl Config {
    pub fn in_dir(dir: PathBuf) -> Config {
        Config {
            shm_name: shm_name_for(&dir),
            recall: Allow::Off,
            snapshots: dir.join("snapshots"),
            dir,
            idle_exit: Some(DEFAULT_IDLE_EXIT),
            audio_linger: DEFAULT_AUDIO_LINGER,
            retry: Duration::from_secs(2),
            stream: StreamOptions::default(),
            sync: crate::follow::Allow::current(),
        }
    }

    /// The settings dn2d runs with for the User (the binary, and a host that runs it on a thread): Total Recall as the
    /// User allowed it, snapshots in the User's data folder.
    pub fn for_user(self) -> Config {
        Config { recall: Allow::current(), snapshots: default_snapshots(), ..self }
    }

    pub fn socket(&self) -> PathBuf {
        self.dir.join(SOCKET_FILE)
    }

    /// Where copies are handed to clients.
    pub fn exchange(&self) -> PathBuf {
        self.dir.join("recall")
    }

    pub fn lock(&self) -> PathBuf {
        self.dir.join(LOCK_FILE)
    }
}

impl Default for Config {
    fn default() -> Config {
        Config::in_dir(default_dir())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shm_names_fit_macos_and_differ_per_directory() {
        let a = shm_name_for(Path::new("/somewhere/app/target/tmp/dn2d-test-1"));
        let b = shm_name_for(Path::new("/somewhere/app/target/tmp/dn2d-test-2"));
        assert_ne!(a, b);
        assert!(a.len() <= 31 && a.starts_with("/dn2d."), "{a}");
        let c = Config::in_dir(PathBuf::from("/x"));
        assert_eq!(c.socket(), PathBuf::from("/x/dn2d.sock"));
        assert_eq!(c.lock(), PathBuf::from("/x/dn2d.lock"));
    }

    #[test]
    fn stream_options_default_to_what_dn2d_always_ran_and_take_only_the_allowed_sizes() {
        let d = StreamOptions::default();
        assert_eq!((d.transfer_blocks, d.jitter_ms), (24, 10.0));
        let a = d.audio();
        let o = obusb::AudioOptions::default();
        assert_eq!((a.blocks_per_transfer, a.in_flight, a.out_in_flight, a.run_out, a.vendor_requests, a.realtime, a.jitter_ms), (o.blocks_per_transfer, o.in_flight, o.out_in_flight, o.run_out, o.vendor_requests, o.realtime, o.jitter_ms));
        assert_eq!(d.params(), crate::shm::StreamParams::default());
        for b in TRANSFER_BLOCKS {
            assert!(StreamOptions { transfer_blocks: b, ..d }.checked().is_ok(), "{b}");
        }
        for b in [6, 11, 20, 25] {
            assert!(StreamOptions { transfer_blocks: b, ..d }.checked().is_err(), "{b}");
        }
        assert!(StreamOptions { jitter_ms: -1.0, ..d }.checked().is_err());
        let small = StreamOptions { transfer_blocks: 12, jitter_ms: 4.0 };
        assert_eq!((small.audio().blocks_per_transfer, small.audio().in_flight), (12, 24), "the same ~42 ms IN queue");
        assert_eq!(small.params(), crate::shm::StreamParams { transfer_frames: 84, jitter_frames: 192 });
        assert_eq!(Config::in_dir(PathBuf::from("/x")).stream, d);
    }
}
