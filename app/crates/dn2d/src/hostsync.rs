// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Where the host's song is, from the plugin's audio thread to dn2d's USB thread: a second small shared region the
//! client writes and dn2d reads. No lock, no allocation, no syscall after opening it.
//!
//! There is no clock time in it. A `Segment` ties a frame of the DN2's audio (the index in dn2d's ring) to a place in the
//! song: the DN2 frame that the host will play exactly there. dn2d then makes the DN2's sequencer hit that frame
//! (`follow.rs`). So neither the callback's jitter nor the drift between the two clocks gets into the result.

use crate::sys::SharedMemory;
use std::sync::atomic::{AtomicU64, Ordering::{Acquire, Relaxed, Release}};

const MAGIC: u64 = u64::from_le_bytes(*b"DN2DSYN1");
pub const SEGMENTS: usize = 128;
const WORDS: usize = 8;
const OFF_WRITTEN: usize = 64;
const OFF_REPORT: usize = 128;
/// Ring frames a start may come late and still keep its bar line (tight starts), the host's word; 0 = dn2d's own
/// allowance (`follow::REACH`). The same place as in Fades' own sync region, so both write one layout.
const OFF_REACH: usize = 192;
const _: () = assert!(OFF_REPORT + 16 <= OFF_REACH && OFF_REACH + 8 <= OFF_ENTRIES);
const OFF_ENTRIES: usize = 256;
const LEN: usize = OFF_ENTRIES + SEGMENTS * WORDS * 8;

/// From `frame` on the song runs like this, until the next segment's frame.
#[derive(Debug, Clone, Copy, PartialEq, Default)]
pub struct Segment {
    /// Ring frame (with its fraction).
    pub frame: f64,
    /// Quarter notes from the song's start at `frame`.
    pub beats: f64,
    pub beats_per_frame: f64,
    /// BPM x 120. 0 = the DN2 shall not follow (any more).
    pub tempo120: u16,
    /// 0 = stopped. Every start and every jump gets a number of its own.
    pub run: u64,
    /// Where the DN2's pattern begins in this run: a bar line, in quarter notes.
    pub start_beat: f64,
    pub bar_beats: f64,
}

/// What dn2d says back, for the window.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Report {
    /// dn2d may send the song at all (`follow::Allow`).
    pub allowed: bool,
    /// Frames from a USB frame sent to the DN2 to the same moment in the audio that comes back; 0 = not known yet.
    pub round_trip: u32,
    /// Measured with the DN2's own pulse (else estimated from the queues).
    pub measured: bool,
    pub playing: bool,
    /// Starts that came too late and waited for the next bar.
    pub late_starts: u32,
}

pub struct SyncShm {
    mem: SharedMemory,
}

// SAFETY: every access goes through atomics; the pointer itself never changes.
unsafe impl Send for SyncShm {}
unsafe impl Sync for SyncShm {}

/// The region that belongs to the ring `shm_name`.
fn region(shm_name: &str) -> String {
    format!("{shm_name}.s")
}

impl SyncShm {
    pub fn create(shm_name: &str) -> Result<SyncShm, String> {
        let s = SyncShm { mem: SharedMemory::create(&region(shm_name), LEN)? };
        s.word(0).store(MAGIC, Release);
        Ok(s)
    }

    /// A client's mapping, writable.
    pub fn open(shm_name: &str) -> Result<SyncShm, String> {
        let s = SyncShm { mem: SharedMemory::open_writable(&region(shm_name), LEN)? };
        if s.word(0).load(Acquire) != MAGIC {
            return Err("the sync memory is not this version's".into());
        }
        Ok(s)
    }

    fn word(&self, off: usize) -> &AtomicU64 {
        debug_assert!(off.is_multiple_of(8) && off + 8 <= LEN);
        // SAFETY: in bounds and aligned (the mapping is page-aligned), lives as long as `self`.
        unsafe { &*(self.mem.ptr.add(off) as *const AtomicU64) }
    }

    /// The client's audio thread; one writer at a time (the plugin's instance lock).
    pub fn push(&self, s: &Segment) {
        let n = self.word(OFF_WRITTEN).load(Relaxed);
        let at = OFF_ENTRIES + (n as usize % SEGMENTS) * WORDS * 8;
        let words = [s.frame.to_bits(), s.beats.to_bits(), s.beats_per_frame.to_bits(), s.tempo120 as u64, s.run, s.start_beat.to_bits(), s.bar_beats.to_bits()];
        // a reader that sees any of these words also sees the count before them, and so that its entry is gone
        std::sync::atomic::fence(Release);
        for (k, w) in words.iter().enumerate() {
            self.word(at + 8 * k).store(*w, Relaxed);
        }
        self.word(OFF_WRITTEN).store(n + 1, Release);
    }

    pub fn written(&self) -> u64 {
        self.word(OFF_WRITTEN).load(Acquire)
    }

    /// Segment `n`, unless it was overwritten or is being.
    pub fn segment(&self, n: u64) -> Option<Segment> {
        let at = OFF_ENTRIES + (n as usize % SEGMENTS) * WORDS * 8;
        let w: [u64; 7] = std::array::from_fn(|k| self.word(at + 8 * k).load(Relaxed));
        std::sync::atomic::fence(Acquire);
        let s = Segment {
            frame: f64::from_bits(w[0]),
            beats: f64::from_bits(w[1]),
            beats_per_frame: f64::from_bits(w[2]),
            tempo120: w[3] as u16,
            run: w[4],
            start_beat: f64::from_bits(w[5]),
            bar_beats: f64::from_bits(w[6]),
        };
        (self.written() - n < SEGMENTS as u64).then_some(s)
    }

    /// Tight starts (the host): a start may come up to `frames` ring frames late and keep its bar line; the DN2 catches up
    /// with the next phase. 0 = dn2d's own 128 frames. dn2d reads it before every transfer and takes at most
    /// `follow::MAX_REACH`. The word outlives the client: write it after every `open` (a host that does not use tight
    /// starts writes 0), and again after a reconnect (a new dn2d's region starts at 0).
    pub fn set_reach(&self, frames: u32) {
        self.word(OFF_REACH).store(u64::from(frames), Relaxed);
    }

    /// What the host set with `set_reach` (dn2d's side).
    pub fn reach(&self) -> u32 {
        u32::try_from(self.word(OFF_REACH).load(Relaxed)).unwrap_or(u32::MAX)
    }

    pub fn set_report(&self, r: &Report) {
        let w = r.round_trip as u64 | (r.measured as u64) << 32 | (r.playing as u64) << 33 | (r.allowed as u64) << 34;
        self.word(OFF_REPORT).store(w, Relaxed);
        self.word(OFF_REPORT + 8).store(r.late_starts as u64, Relaxed);
    }

    pub fn report(&self) -> Report {
        let w = self.word(OFF_REPORT).load(Relaxed);
        Report { allowed: w >> 34 & 1 != 0, round_trip: w as u32, measured: w >> 32 & 1 != 0, playing: w >> 33 & 1 != 0, late_starts: self.word(OFF_REPORT + 8).load(Relaxed) as u32 }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn segments_and_the_report_cross_the_memory() {
        let name = format!("/dn2d.y{}", std::process::id());
        let a = SyncShm::create(&name).unwrap();
        let b = SyncShm::open(&name).unwrap();
        let s = |k: u64| Segment { frame: k as f64 + 0.25, beats: 4.5, beats_per_frame: 1e-5, tempo120: 14_400, run: k, start_beat: 8.0, bar_beats: 4.0 };
        (0..200).for_each(|k| b.push(&s(k)));
        assert_eq!(a.written(), 200);
        assert_eq!(a.segment(199), Some(s(199)));
        assert_eq!(a.segment(10), None, "overwritten");
        let r = Report { allowed: true, round_trip: 1_016, measured: true, playing: true, late_starts: 2 };
        a.set_report(&r);
        assert_eq!(b.report(), r);
        assert_eq!(a.reach(), 0, "a new region: dn2d's own allowance");
        b.set_reach(1_728);
        assert_eq!((a.reach(), a.report(), a.segment(199)), (1_728, r, Some(s(199))), "its own word, nothing else moves");
        assert!(SyncShm::open("/dn2d.none").is_err());
    }
}
