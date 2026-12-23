// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The audio rings in shared memory (design/dn2d.md, IPC b): one writer (dn2d's USB pipe thread), any number
//! of readers in other processes, each with its own read position. The writer never waits.
//!
//! Layout (version 1): a 4 KiB header (`write` and `stamps` on their own cache lines), 256 transfer stamps, then 42
//! planar rings of `CAPACITY` f32. Every shared word is accessed through atomics (relaxed for the data, one
//! release / acquire pair per published block): no lock, no allocation, no syscall on the audio path.

use crate::hostsync::SyncShm;
use crate::sys::SharedMemory;
pub use crate::sys::{host_ticks, timebase};
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering::{Acquire, Relaxed, Release}};
use std::sync::Arc;

pub const MAGIC: u64 = u64::from_le_bytes(*b"DN2DSHM1");
pub const VERSION: u32 = 1;
pub const CHANNELS: usize = obusb::audio::IN_CHANNELS;
/// Frames per channel ring: 341 ms at 48 kHz.
pub const CAPACITY: usize = 16_384;
pub const RATE: u32 = 48_000;
/// Transfer stamps kept (256 x 3.5 ms = 0.9 s).
pub const STAMPS: usize = 256;
/// Frames the writer may be storing beyond the published index: a reader never trusts a frame this close to being
/// overwritten (a block is 7 frames; 512 leaves room for a whole transfer of 168).
pub const MARGIN: u64 = 512;

const OFF_MAGIC: usize = 0;
const OFF_VERSION: usize = 8;
const OFF_CHANNELS: usize = 12;
const OFF_CAPACITY: usize = 16;
const OFF_RATE: usize = 20;
const OFF_STAMPS: usize = 24;
const OFF_TB_NUMER: usize = 28;
const OFF_TB_DENOM: usize = 32;
const OFF_PID: usize = 36;
/// 1 once dn2d wrote the stream's settings below (a dn2d before them leaves 0: the defaults apply).
const OFF_PARAMS: usize = 40;
const OFF_TRANSFER_FRAMES: usize = 44;
const OFF_JITTER_FRAMES: usize = 48;
const OFF_WRITE: usize = 64;
const OFF_STAMPS_WRITTEN: usize = 128;
const OFF_STREAMING: usize = 192;
const OFF_STARTS: usize = 196;
const STAMP_BASE: usize = 4096;
const DATA_BASE: usize = 8192;
pub const SHM_LEN: usize = DATA_BASE + CHANNELS * CAPACITY * 4;
const _: () = assert!(STAMP_BASE + STAMPS * 16 <= DATA_BASE && CAPACITY.is_power_of_two());

/// One USB transfer: the index just past its last frame, and when it completed (Mach absolute-time ticks).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Stamp {
    pub frame_end: u64,
    pub host_ticks: u64,
}

/// How dn2d's stream is set up, for a reader that sizes its own ring from it (`Shm::stream_params`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct StreamParams {
    /// Frames the running stream delivers at once (the burst a reader must hold): on direct USB (B) blocks per transfer
    /// x 7, through Elektron's Engine (A) the Engine's block (128 frames on Windows). 0 = not known (yet): no stream since
    /// dn2d started, or the Engine has not sent its first block. Read it again once `streaming()` is on.
    pub transfer_frames: u32,
    /// The allowance (frames) dn2d was started with for a delivery later than one transfer.
    pub jitter_frames: u32,
}

impl Default for StreamParams {
    /// What every dn2d before these settings ran: 24 blocks (168 frames), 10 ms.
    fn default() -> StreamParams {
        let o = obusb::AudioOptions::default();
        StreamParams { transfer_frames: o.frames_per_transfer() as u32, jitter_frames: o.jitter_frames() }
    }
}

/// A mapping of the shared region. The owner (dn2d) created it and unlinks the name on drop.
pub struct Shm {
    ptr: *mut u8,
    /// Unmapped when this is dropped.
    _mem: SharedMemory,
    name: String,
    owner: bool,
    writer_taken: AtomicBool,
    /// The host's song (dn2d's side only).
    sync: Option<SyncShm>,
}

// SAFETY: every access to the mapped memory goes through atomics; the pointer itself is never changed.
unsafe impl Send for Shm {}
unsafe impl Sync for Shm {}

impl Shm {
    /// Create the region (dn2d). What a crashed dn2d left under the same name does not matter.
    pub fn create(name: &str) -> Result<Arc<Shm>, String> {
        let mut shm = Shm::of(SharedMemory::create(name, SHM_LEN)?, name, true);
        shm.sync = Some(SyncShm::create(name)?);
        shm.init();
        Ok(Arc::new(shm))
    }

    /// Map an existing region read-only (a client) and check its layout: only loads are ever done through it.
    pub fn open(name: &str) -> Result<Arc<Shm>, String> {
        let shm = Shm::of(SharedMemory::open(name, SHM_LEN)?, name, false);
        shm.check()?;
        Ok(Arc::new(shm))
    }

    fn of(mem: SharedMemory, name: &str, owner: bool) -> Shm {
        Shm { ptr: mem.ptr, _mem: mem, name: name.to_string(), owner, writer_taken: AtomicBool::new(!owner), sync: None }
    }

    fn u32_at(&self, off: usize) -> &AtomicU32 {
        debug_assert!(off.is_multiple_of(4) && off + 4 <= SHM_LEN);
        // SAFETY: in bounds, aligned (the mapping is page-aligned), lives as long as `self`.
        unsafe { &*(self.ptr.add(off) as *const AtomicU32) }
    }

    fn u64_at(&self, off: usize) -> &AtomicU64 {
        debug_assert!(off.is_multiple_of(8) && off + 8 <= SHM_LEN);
        // SAFETY: as `u32_at`.
        unsafe { &*(self.ptr.add(off) as *const AtomicU64) }
    }

    fn sample(&self, ch: usize, slot: usize) -> &AtomicU32 {
        self.u32_at(DATA_BASE + (ch * CAPACITY + slot) * 4)
    }

    fn init(&self) {
        let (numer, denom) = timebase();
        for (off, v) in [
            (OFF_VERSION, VERSION),
            (OFF_CHANNELS, CHANNELS as u32),
            (OFF_CAPACITY, CAPACITY as u32),
            (OFF_RATE, RATE),
            (OFF_STAMPS, STAMPS as u32),
            (OFF_TB_NUMER, numer),
            (OFF_TB_DENOM, denom),
            (OFF_PID, std::process::id()),
        ] {
            self.u32_at(off).store(v, Relaxed);
        }
        self.u64_at(OFF_MAGIC).store(MAGIC, Release);
    }

    fn check(&self) -> Result<(), String> {
        if self.u64_at(OFF_MAGIC).load(Acquire) != MAGIC {
            return Err("shared memory: not a dn2d region (magic)".into());
        }
        let got = [OFF_VERSION, OFF_CHANNELS, OFF_CAPACITY, OFF_STAMPS].map(|o| self.u32_at(o).load(Relaxed));
        let want = [VERSION, CHANNELS as u32, CAPACITY as u32, STAMPS as u32];
        if got != want {
            return Err(format!("shared memory layout {got:?} (version, channels, capacity, stamps), this build reads {want:?}"));
        }
        Ok(())
    }

    pub fn name(&self) -> String {
        self.name.clone()
    }

    /// Frames published since dn2d started.
    pub fn written(&self) -> u64 {
        self.u64_at(OFF_WRITE).load(Acquire)
    }

    pub fn rate(&self) -> u32 {
        self.u32_at(OFF_RATE).load(Relaxed)
    }

    /// (numer, denom): ticks x numer / denom = ns.
    pub fn timebase(&self) -> (u32, u32) {
        (self.u32_at(OFF_TB_NUMER).load(Relaxed), self.u32_at(OFF_TB_DENOM).load(Relaxed))
    }

    pub fn pid(&self) -> u32 {
        self.u32_at(OFF_PID).load(Relaxed)
    }

    pub fn streaming(&self) -> bool {
        self.u32_at(OFF_STREAMING).load(Relaxed) != 0
    }

    pub fn starts(&self) -> u32 {
        self.u32_at(OFF_STARTS).load(Relaxed)
    }

    /// dn2d only: the stream's settings for the readers (written before the first client is let in).
    pub fn set_stream_params(&self, p: StreamParams) {
        assert!(self.owner, "only dn2d writes the header");
        self.u32_at(OFF_TRANSFER_FRAMES).store(p.transfer_frames, Relaxed);
        self.u32_at(OFF_JITTER_FRAMES).store(p.jitter_frames, Relaxed);
        self.u32_at(OFF_PARAMS).store(1, Release);
    }

    /// dn2d only: what the stream that runs now delivers at once (`StreamParams::transfer_frames`).
    pub fn set_transfer_frames(&self, frames: u32) {
        assert!(self.owner, "only dn2d writes the header");
        self.u32_at(OFF_TRANSFER_FRAMES).store(frames, Release);
    }

    /// The running dn2d's stream settings; the defaults for a dn2d that does not write them.
    pub fn stream_params(&self) -> StreamParams {
        if self.u32_at(OFF_PARAMS).load(Acquire) != 1 {
            return StreamParams::default();
        }
        StreamParams { transfer_frames: self.u32_at(OFF_TRANSFER_FRAMES).load(Acquire), jitter_frames: self.u32_at(OFF_JITTER_FRAMES).load(Relaxed) }
    }

    /// dn2d only: the stream state for the readers.
    pub fn set_streaming(&self, on: bool) {
        assert!(self.owner, "only dn2d writes the header");
        if on {
            self.u32_at(OFF_STARTS).fetch_add(1, Relaxed);
        }
        self.u32_at(OFF_STREAMING).store(on as u32, Release);
    }

    /// The newest transfer stamp, if any.
    pub fn latest_stamp(&self) -> Option<Stamp> {
        for _ in 0..4 {
            let n = self.u64_at(OFF_STAMPS_WRITTEN).load(Acquire);
            if n == 0 {
                return None;
            }
            let base = STAMP_BASE + ((n - 1) as usize % STAMPS) * 16;
            let s = Stamp { frame_end: self.u64_at(base).load(Relaxed), host_ticks: self.u64_at(base + 8).load(Relaxed) };
            // the entry is rewritten only STAMPS stamps later; anything less means it is intact
            if self.u64_at(OFF_STAMPS_WRITTEN).load(Acquire) - n < STAMPS as u64 - 1 {
                return Some(s);
            }
        }
        None
    }
}

/// The one writer of a region (dn2d's pipe thread). Holding it keeps other writers out.
pub struct RingWriter {
    shm: Arc<Shm>,
    pos: u64,
}

impl RingWriter {
    /// `None` if the region is not ours to write or another writer is alive.
    pub fn new(shm: Arc<Shm>) -> Option<RingWriter> {
        if !shm.owner || shm.writer_taken.swap(true, Relaxed) {
            return None;
        }
        let pos = shm.u64_at(OFF_WRITE).load(Relaxed);
        Some(RingWriter { shm, pos })
    }

    /// `frames` frames of 42 interleaved channels. Real-time safe: stores, then one release.
    #[inline]
    pub fn write_interleaved(&mut self, samples: &[f32], frames: usize) {
        let frames = frames.min(samples.len() / CHANNELS);
        for k in 0..frames {
            let slot = (self.pos + k as u64) as usize & (CAPACITY - 1);
            let row = &samples[k * CHANNELS..(k + 1) * CHANNELS];
            for (ch, v) in row.iter().enumerate() {
                self.shm.sample(ch, slot).store(v.to_bits(), Relaxed);
            }
        }
        self.pos += frames as u64;
        self.shm.u64_at(OFF_WRITE).store(self.pos, Release);
    }

    /// Note the end of one USB transfer (all of its frames written), completed at `host_ticks`.
    #[inline]
    pub fn note_transfer(&mut self, host_ticks: u64) {
        let written = self.shm.u64_at(OFF_STAMPS_WRITTEN);
        let n = written.load(Relaxed);
        let base = STAMP_BASE + (n as usize % STAMPS) * 16;
        self.shm.u64_at(base).store(self.pos, Relaxed);
        self.shm.u64_at(base + 8).store(host_ticks, Relaxed);
        written.store(n + 1, Release);
    }

    pub fn position(&self) -> u64 {
        self.pos
    }

    /// What the host's song does.
    pub fn sync(&self) -> &SyncShm {
        self.shm.sync.as_ref().expect("only dn2d's own region has a writer")
    }
}

impl Drop for RingWriter {
    fn drop(&mut self) {
        self.shm.writer_taken.store(false, Relaxed);
    }
}

/// One reader: its own position; never blocks the writer. Starts at the newest frame.
pub struct RingReader {
    shm: Arc<Shm>,
    pos: u64,
    /// Times this reader fell (or was overtaken) more than `CAPACITY - MARGIN` behind.
    pub overruns: u64,
    /// Frames skipped by those overruns.
    pub lost_frames: u64,
}

impl RingReader {
    pub fn new(shm: Arc<Shm>) -> RingReader {
        let pos = shm.written();
        RingReader { shm, pos, overruns: 0, lost_frames: 0 }
    }

    pub fn shm(&self) -> &Arc<Shm> {
        &self.shm
    }

    /// The frame index this reader reads next.
    pub fn position(&self) -> u64 {
        self.pos
    }

    /// Frames ready to read.
    pub fn available(&self) -> u64 {
        self.shm.written().saturating_sub(self.pos)
    }

    /// Move ahead by up to `frames` without copying them (a reader dropping a backlog). Returns the frames skipped.
    /// Real-time safe: one atomic load.
    pub fn skip(&mut self, frames: u64) -> u64 {
        let n = frames.min(self.available());
        self.pos += n;
        n
    }

    fn overrun(&mut self, w: u64) {
        self.overruns += 1;
        self.lost_frames += w - self.pos;
        self.pos = w;
    }

    /// Copy up to `max_frames` frames of `channels` (indexes 0..42), interleaved, into `out`. Returns the frames
    /// read; 0 when nothing is new or after an overrun (counted; the reader then continues at the newest frame).
    pub fn read(&mut self, channels: &[usize], out: &mut [f32], max_frames: usize) -> usize {
        let width = channels.len();
        if width == 0 || channels.iter().any(|&c| c >= CHANNELS) {
            return 0;
        }
        let w = self.shm.written();
        if w < self.pos {
            self.pos = w; // a new region behind the same mapping: cannot happen while mapped; stay safe
            return 0;
        }
        if w - self.pos > CAPACITY as u64 - MARGIN {
            self.overrun(w);
            return 0;
        }
        let n = ((w - self.pos) as usize).min(max_frames).min(out.len() / width);
        for k in 0..n {
            let slot = (self.pos + k as u64) as usize & (CAPACITY - 1);
            for (j, &ch) in channels.iter().enumerate() {
                out[k * width + j] = f32::from_bits(self.shm.sample(ch, slot).load(Relaxed));
            }
        }
        // overtaken while copying? then the oldest frames may be torn: drop them all
        let w2 = self.shm.written();
        if w2 - self.pos > CAPACITY as u64 - MARGIN {
            self.overrun(w2);
            return 0;
        }
        self.pos += n as u64;
        n
    }

    /// All 42 channels, interleaved (the layout the USB pipe's sink gets).
    pub fn read_all(&mut self, out: &mut [f32], max_frames: usize) -> usize {
        const ALL: [usize; CHANNELS] = {
            let mut a = [0usize; CHANNELS];
            let mut i = 0;
            while i < CHANNELS {
                a[i] = i;
                i += 1;
            }
            a
        };
        self.read(&ALL, out, max_frames)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::AtomicUsize;

    static N: AtomicUsize = AtomicUsize::new(0);

    fn name() -> String {
        format!("/dn2d.u{}.{}", std::process::id(), N.fetch_add(1, Relaxed))
    }

    /// Channel c of frame n: a value no other (c, n) in a test has.
    fn v(c: usize, n: u64) -> f32 {
        (n % 100_000) as f32 + c as f32 / 64.0
    }

    fn frames(from: u64, n: usize) -> Vec<f32> {
        (0..n).flat_map(|k| (0..CHANNELS).map(move |c| v(c, from + k as u64))).collect()
    }

    #[test]
    fn layout_fits_and_names_are_checked() {
        assert_eq!(SHM_LEN, 8192 + 42 * 16_384 * 4);
        assert!(Shm::create("no-slash").is_err());
        #[cfg(target_os = "macos")]
        assert!(Shm::create("/a-name-that-is-far-too-long-for-macos").is_err());
        assert!(Shm::open("/dn2d.nothing.here").is_err());
    }

    #[test]
    fn one_writer_only_and_readers_see_the_header() {
        let shm = Shm::create(&name()).unwrap();
        let w = RingWriter::new(shm.clone()).unwrap();
        assert!(RingWriter::new(shm.clone()).is_none(), "a second writer");
        drop(w);
        assert!(RingWriter::new(shm.clone()).is_some());
        let r = Shm::open(&shm.name()).unwrap();
        assert!(RingWriter::new(r.clone()).is_none(), "a reader mapping cannot write");
        assert_eq!((r.rate(), r.pid(), r.streaming()), (RATE, std::process::id(), false));
        shm.set_streaming(true);
        assert!(r.streaming() && r.starts() == 1);
        let (n, d) = r.timebase();
        assert!(n > 0 && d > 0);
    }

    #[test]
    fn wraparound_keeps_every_frame_in_order() {
        let shm = Shm::create(&name()).unwrap();
        let mut w = RingWriter::new(shm.clone()).unwrap();
        let mut r = RingReader::new(Shm::open(&shm.name()).unwrap());
        let mut out = vec![0.0f32; 1000 * 2];
        let mut next = 0u64;
        // 5 x the capacity, in odd-sized writes, read in between: crosses the end of the ring many times
        while next < 5 * CAPACITY as u64 {
            let n = 997;
            w.write_interleaved(&frames(w.position(), n), n);
            loop {
                let got = r.read(&[3, 40], &mut out, 1000);
                if got == 0 {
                    break;
                }
                for k in 0..got {
                    assert_eq!([out[2 * k], out[2 * k + 1]], [v(3, next), v(40, next)], "frame {next}");
                    next += 1;
                }
            }
        }
        assert_eq!(r.overruns, 0);
        assert_eq!(next, w.position());
    }

    #[test]
    fn stamps_mark_transfer_ends() {
        let shm = Shm::create(&name()).unwrap();
        assert_eq!(shm.latest_stamp(), None);
        let mut w = RingWriter::new(shm.clone()).unwrap();
        for t in 0..300u64 {
            w.write_interleaved(&frames(w.position(), 168), 168);
            w.note_transfer(1000 + t);
        }
        let r = Shm::open(&shm.name()).unwrap();
        assert_eq!(r.latest_stamp(), Some(Stamp { frame_end: 300 * 168, host_ticks: 1299 }));
        assert!(host_ticks() > 0);
    }

    #[test]
    fn readers_in_parallel_each_get_everything() {
        let shm = Shm::create(&name()).unwrap();
        let total = 20 * CAPACITY as u64;
        let readers: Vec<_> = (0..3)
            .map(|i| {
                let mut r = RingReader::new(Shm::open(&shm.name()).unwrap());
                std::thread::spawn(move || {
                    let mut out = vec![0.0f32; 256 * CHANNELS];
                    let mut next = 0u64;
                    while next < total {
                        let got = r.read_all(&mut out, 256);
                        for k in 0..got {
                            assert_eq!(out[k * CHANNELS + i * 7], v(i * 7, next));
                            next += 1;
                        }
                        if got == 0 {
                            std::thread::yield_now();
                        }
                    }
                    r.overruns
                })
            })
            .collect();
        let mut w = RingWriter::new(shm.clone()).unwrap();
        // paced so that a reader keeps up: about 4 transfers ahead at most
        while w.position() < total {
            w.write_interleaved(&frames(w.position(), 168), 168);
            std::thread::sleep(std::time::Duration::from_micros(50));
        }
        for t in readers {
            assert_eq!(t.join().unwrap(), 0);
        }
    }

    #[test]
    fn a_slow_reader_overruns_and_the_writer_goes_on() {
        let shm = Shm::create(&name()).unwrap();
        let mut w = RingWriter::new(shm.clone()).unwrap();
        let mut slow = RingReader::new(Shm::open(&shm.name()).unwrap());
        let mut fast = RingReader::new(Shm::open(&shm.name()).unwrap());
        let mut out = vec![0.0f32; CAPACITY * 2];
        // the writer runs 2 capacities ahead of `slow`; the fast reader keeps up
        let t0 = std::time::Instant::now();
        for _ in 0..(2 * CAPACITY / 168 + 1) {
            w.write_interleaved(&frames(w.position(), 168), 168);
            assert_eq!(fast.read(&[0, 1], &mut out, CAPACITY), 168);
        }
        assert!(t0.elapsed() < std::time::Duration::from_secs(1), "the writer never waits");
        let behind = slow.available();
        assert!(behind > CAPACITY as u64);
        assert_eq!(slow.read(&[0, 1], &mut out, CAPACITY), 0, "an overrun returns nothing");
        assert_eq!((slow.overruns, slow.lost_frames), (1, behind));
        assert_eq!(slow.position(), w.position(), "it continues at the newest frame");
        // and reads correctly again from there
        let p = w.position();
        w.write_interleaved(&frames(p, 10), 10);
        assert_eq!(slow.read(&[5], &mut out, 100), 10);
        assert_eq!(out[9], v(5, p + 9));
        assert_eq!(fast.overruns, 0);
        // just inside the limit is still read; one frame more is an overrun
        let mut edge = RingReader::new(Shm::open(&shm.name()).unwrap());
        let n = (CAPACITY as u64 - MARGIN) as usize;
        w.write_interleaved(&frames(w.position(), n), n);
        assert_eq!(edge.read(&[0], &mut out, CAPACITY), n);
        let mut edge2 = RingReader::new(Shm::open(&shm.name()).unwrap());
        w.write_interleaved(&frames(w.position(), n + 1), n + 1);
        assert_eq!(edge2.read(&[0], &mut out, CAPACITY), 0);
        assert_eq!(edge2.overruns, 1);
    }

    #[test]
    fn a_reader_starts_at_the_newest_frame() {
        let shm = Shm::create(&name()).unwrap();
        let mut w = RingWriter::new(shm.clone()).unwrap();
        w.write_interleaved(&frames(0, 500), 500);
        let mut r = RingReader::new(Shm::open(&shm.name()).unwrap());
        assert_eq!((r.position(), r.available()), (500, 0));
        let mut out = [0.0f32; 4];
        assert_eq!(r.read(&[], &mut out, 4), 0);
        assert_eq!(r.read(&[42], &mut out, 4), 0, "channel out of range");
    }

    #[test]
    fn skip_moves_ahead_but_never_past_the_newest_frame() {
        let shm = Shm::create(&name()).unwrap();
        let mut w = RingWriter::new(shm.clone()).unwrap();
        let mut r = RingReader::new(Shm::open(&shm.name()).unwrap());
        w.write_interleaved(&frames(0, 300), 300);
        assert_eq!(r.skip(100), 100);
        let mut out = [0.0f32; 1];
        assert_eq!(r.read(&[2], &mut out, 1), 1);
        assert_eq!(out[0], v(2, 100), "the next frame after the skip");
        assert_eq!(r.skip(10_000), 199, "only what is there");
        assert_eq!((r.position(), r.available()), (300, 0));
    }

    #[test]
    fn readers_see_the_stream_settings_and_the_defaults_without_them() {
        let w = Shm::create(&name()).unwrap();
        let r = Shm::open(&w.name()).unwrap();
        assert_eq!(r.stream_params(), StreamParams { transfer_frames: 168, jitter_frames: 480 }, "an older dn2d writes none");
        w.set_stream_params(StreamParams { transfer_frames: 84, jitter_frames: 192 });
        assert_eq!(r.stream_params(), StreamParams { transfer_frames: 84, jitter_frames: 192 });
        w.set_transfer_frames(128);
        assert_eq!(r.stream_params(), StreamParams { transfer_frames: 128, jitter_frames: 192 }, "what runs now");
    }
}
