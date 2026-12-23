// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Engine's shared block and semaphores on macOS (`engine_audio.rs`), as read from Elektron's Mac plugin (Overbridge
//! 2.26.10, 2026-12-21; not measured yet): boost.interprocess emulates shared memory there with a file,
//! `/tmp/boost_interprocess/<id>` (open + `mmap`), and its named semaphores are POSIX ones, `sem_open("/" + id + "_IA")`.
//! POSIX semaphores on macOS have no timed wait: `wait_ms` blocks until a post, and the stop wakes the thread with a post
//! of its own (`engine_audio::EngineAudio::stop`).

use crate::engine_audio::{posix_semaphore_name, FILE_LEN};
use std::ffi::CString;
use std::os::fd::AsRawFd;
use std::path::Path;

/// `wait_ms` ignores its time and waits for a post.
pub const UNTIMED: bool = true;

fn errno() -> std::io::Error {
    std::io::Error::last_os_error()
}

/// The mapped file.
pub struct View {
    at: *mut u8,
    _file: std::fs::File,
}
// SAFETY: the view is shared memory; only the audio thread touches it
unsafe impl Send for View {}

impl View {
    pub fn open(path: &Path) -> Result<View, String> {
        let file = std::fs::OpenOptions::new().read(true).write(true).open(path).map_err(|e| format!("{}: {e}", path.display()))?;
        let len = file.metadata().map_err(|e| format!("{}: {e}", path.display()))?.len() as usize;
        if len < FILE_LEN {
            return Err(format!("{}: {len} B, shorter than {FILE_LEN} B", path.display()));
        }
        // SAFETY: a valid descriptor of a file at least FILE_LEN long; a shared read/write mapping of its start
        let at = unsafe { libc::mmap(std::ptr::null_mut(), FILE_LEN, libc::PROT_READ | libc::PROT_WRITE, libc::MAP_SHARED, file.as_raw_fd(), 0) };
        if at == libc::MAP_FAILED {
            return Err(format!("{}: cannot map ({})", path.display(), errno()));
        }
        Ok(View { at: at as *mut u8, _file: file })
    }

    pub fn bytes(&mut self) -> &mut [u8] {
        // SAFETY: the mapping is FILE_LEN bytes long and lives as long as self
        unsafe { std::slice::from_raw_parts_mut(self.at, FILE_LEN) }
    }
}

impl Drop for View {
    fn drop(&mut self) {
        // SAFETY: mapped once by mmap with this length
        unsafe { libc::munmap(self.at as *mut libc::c_void, FILE_LEN) };
    }
}

pub struct Semaphore(*mut libc::sem_t);
// SAFETY: a named semaphore may be used from any thread
unsafe impl Send for Semaphore {}

impl Semaphore {
    /// Opens the Engine's semaphore; never creates one (an Engine that made none would never post it).
    pub fn open(_dir: &Path, id: &str, suffix: &str) -> Result<Semaphore, String> {
        let name = posix_semaphore_name(id, suffix);
        let c = CString::new(name.clone()).map_err(|e| e.to_string())?;
        // SAFETY: a NUL-terminated name; oflag 0 = open only
        let s = unsafe { libc::sem_open(c.as_ptr(), 0) };
        if s == libc::SEM_FAILED {
            return Err(format!("{name}: cannot open ({})", errno()));
        }
        Ok(Semaphore(s))
    }

    /// Take one post, waiting for it (the time is ignored: no timed wait on macOS). False only when interrupted.
    pub fn wait_ms(&self, _ms: u32) -> bool {
        // SAFETY: an open semaphore
        unsafe { libc::sem_wait(self.0) == 0 }
    }

    /// Take one post if there is one.
    pub fn try_take(&self) -> bool {
        // SAFETY: an open semaphore
        unsafe { libc::sem_trywait(self.0) == 0 }
    }

    pub fn post(&self) {
        // SAFETY: an open semaphore
        unsafe { libc::sem_post(self.0) };
    }
}

impl Drop for Semaphore {
    fn drop(&mut self) {
        // SAFETY: opened once by sem_open
        unsafe { libc::sem_close(self.0) };
    }
}
