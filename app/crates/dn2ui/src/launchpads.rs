// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A Launchpad in the app: the `launchpad` crate's thread on the MIDI worker's own port (`wishmidi::tap`). It runs by
//! itself while the DN2 runs Wishes and Ableton Live is not open (Live may use the Launchpad: the User, 2026-12-24), has no setting and shows nothing on screen; its start and stop are the DN2's own.

use launchpad::host::Facts;
use launchpad::run::{Launchpads, Line, Listener};
use std::sync::Arc;
use wishmidi::tap::Tap;

#[derive(Debug)]
struct Port(Arc<Tap>);

impl Line for Port {
    fn send(&self, bytes: &[u8]) -> bool {
        self.0.send(bytes)
    }
    fn listen(&self, to: Option<Listener>) {
        self.0.listen(to);
    }
}

pub struct Pads {
    pads: Launchpads,
    line: Arc<dyn Line>,
}

impl Pads {
    /// `saved`: the pages' settings as [`Pads::saved`] gave them.
    pub fn new(tap: &Arc<Tap>, saved: &[u8]) -> Self {
        tap.want();
        Self::with(Launchpads::default().leave_while(live_runs), tap, saved)
    }

    /// Never looks for a Launchpad.
    pub fn off() -> Self {
        Self::with(Launchpads::detached(), &Arc::default(), &[])
    }

    fn with(pads: Launchpads, tap: &Arc<Tap>, saved: &[u8]) -> Self {
        let mut pads = pads.dn2_leads();
        pads.load_prefs(saved);
        Self { pads, line: Arc::new(Port(Arc::clone(tap))) }
    }

    /// Once a frame: the DN2 is there and answers live control.
    pub fn tick(&mut self, wishes: bool) {
        let line = wishes.then(|| Arc::clone(&self.line));
        // no session ever comes: the DN2 leads
        self.pads.tick(line, Facts::default(), &[]);
    }

    pub fn saved(&self) -> Vec<u8> {
        self.pads.prefs_bytes()
    }
}

/// Is this program Ableton Live (any version and edition)? A path on macOS, a file name on Windows.
fn is_live(program: &str) -> bool {
    if cfg!(windows) {
        let p = program.to_lowercase();
        p.starts_with("ableton live") && p.ends_with(".exe")
    } else {
        program.contains("/Ableton Live") && program.ends_with(".app/Contents/MacOS/Live")
    }
}

#[cfg(target_os = "macos")]
fn live_runs() -> bool {
    // room for processes started between the two calls
    const SPARE: usize = 64;
    // SAFETY: a null buffer asks only for the number of processes
    let n = unsafe { libc::proc_listallpids(std::ptr::null_mut(), 0) };
    let mut pids = vec![0 as libc::pid_t; usize::try_from(n).unwrap_or(0) + SPARE];
    // SAFETY: the buffer and its size in bytes belong together
    let n = unsafe { libc::proc_listallpids(pids.as_mut_ptr().cast(), std::mem::size_of_val(&pids[..]) as libc::c_int) };
    pids.truncate(usize::try_from(n).unwrap_or(0));
    let mut path = vec![0u8; libc::PROC_PIDPATHINFO_MAXSIZE as usize];
    pids.iter().any(|&pid| {
        // SAFETY: as above; another user's process gives 0
        let len = unsafe { libc::proc_pidpath(pid, path.as_mut_ptr().cast(), path.len() as u32) };
        usize::try_from(len).is_ok_and(|len| is_live(&String::from_utf8_lossy(&path[..len])))
    })
}

#[cfg(windows)]
fn live_runs() -> bool {
    match obclient::winproc::process_names() {
        Ok(names) => names.iter().any(|n| is_live(n)),
        Err(e) => {
            eprintln!("is Ableton Live open? {e}");
            false
        }
    }
}

#[cfg(not(any(target_os = "macos", windows)))]
fn live_runs() -> bool {
    false
}

impl Drop for Pads {
    /// The Launchpad is given back while the MIDI port is still open (`App` drops this before `Midi`).
    fn drop(&mut self) {
        self.pads.quit();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[cfg(target_os = "macos")]
    #[test]
    fn live_is_known_by_its_program_and_its_helpers_are_not_it() {
        assert!(is_live("/Applications/Ableton Live 12 Suite.app/Contents/MacOS/Live"));
        assert!(is_live("/Applications/Ableton Live 13 Beta.app/Contents/MacOS/Live"));
        assert!(!is_live("/Applications/Ableton Live 12 Suite.app/Contents/MacOS/XCrashpadHandler"));
        assert!(!is_live("/Applications/Wishes.app/Contents/MacOS/Wishes"));
    }

    #[test]
    fn the_running_programs_can_be_asked() {
        let t = std::time::Instant::now();
        let _ = live_runs();
        assert!(t.elapsed() < std::time::Duration::from_millis(500));
    }
}
