// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2's audio through Elektron's Overbridge Engine, without ASIO or CoreAudio: the shared block Elektron's own plugin
//! uses, on Windows and on macOS (design/windows.md, "The Engine's audio").
//!
//! Read from engine.exe and the Digitone II VST3 (Overbridge 2.26.10), then measured on WOTS on 2026-12-21:
//! - the file `<folder>/<stream id>` (the `08` answer's id, `OB0x3`), 114,717 B, mapped; the folder is
//!   `%TEMP%\Overbridge_Engine` on Windows, `/tmp/boost_interprocess` on macOS (read from the Mac plugin: boost's file
//!   emulation of shared memory there, not measured yet);
//! - one block per Engine callback (128 frames on Windows, the Mac Engine's log says `BufferSize=64`), no ring. Header:
//!   f64 time (ms), u32 counter, u16 (1525 there, not decoded), u16 frames, u16 channels in (42), u16 channels out (8);
//!   float planes of 512 frames: in at 0x14, out at 0x15014; 2 KB of extra bytes each way, length first: from the DN2 at
//!   0x1B014, to the DN2 at 0x1B818 (the Engine sets that length before it posts; read in the Mac Engine 0x100053827 and
//!   0x10005425d); "client attached" at 0x1C01C. The same offsets in both plugins and the Mac Engine;
//! - two semaphores, `_IA` (the Engine: a block is there) and `_OA` (the client: answered). With the attached byte at 1 the
//!   Engine posts `_IA`, then waits for `_OA` WITHOUT a time limit. So once attached, every `_IA` gets its `_OA`, and the
//!   detach answers the ones already posted (`Attached`'s drop). Windows: boost's emulation, `Global\bipc.sem.` + the first
//!   8 bytes of the 16-byte files `<id>_IA` / `<id>_OA` in hex. macOS: POSIX named semaphores `/<id>_IA`, `/<id>_OA` (the
//!   Mac plugin's `sem_open`, name = "/" + id + suffix; not measured yet);
//! - the audio only flows while the session's audio port got its token in a frame (`obclient::overbridge::audio_hello`).
//!
//! The extra bytes to the DN2 carry the host's song: one 4-byte word per frame, like the USB blocks' private bytes, which
//! Elektron's driver packs into the USB blocks (`follow.rs`, `ENGINE_SLOT`).
//!
//! Measured on Windows: 5 s attached, 1,877 blocks, 48,051 frames/s, no wait timed out, the longest gap 3.3 ms, detached cleanly.

use std::path::PathBuf;
use std::time::Instant;

pub const FILE_LEN: usize = 0x1C01D;
pub const MAX_FRAMES: usize = 512;
const PLANE: usize = 0x800;
const IN_PLANES: usize = 0x14;
const OUT_PLANES: usize = 0x15014;
const OUT_PLANE_COUNT: usize = 12;
const IN_EXTRA_LEN: usize = 0x1B014;
const IN_EXTRA: usize = 0x1B018;
const OUT_EXTRA_LEN: usize = 0x1B818;
const OUT_EXTRA: usize = 0x1B81C;
/// The "client attached" byte: 1 makes the Engine wait for our answer to every block.
pub const ATTACHED: usize = 0x1C01C;
const COUNTER: usize = 0x08;
const FRAMES: usize = 0x0E;
const CHANNELS_IN: usize = 0x10;

/// The Engine's folder for its shared blocks.
pub fn folder() -> PathBuf {
    if cfg!(windows) {
        // as Elektron's code makes it: GetTempPath without its last `\`
        std::env::temp_dir().join("Overbridge_Engine")
    } else {
        PathBuf::from("/tmp/boost_interprocess")
    }
}

/// The header of the block now in the file.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Head {
    pub counter: u32,
    pub frames: usize,
    pub channels_in: usize,
}

fn u16_at(b: &[u8], at: usize) -> usize {
    u16::from_le_bytes([b[at], b[at + 1]]) as usize
}

fn u32_at(b: &[u8], at: usize) -> usize {
    u32::from_le_bytes([b[at], b[at + 1], b[at + 2], b[at + 3]]) as usize
}

pub fn head(block: &[u8]) -> Head {
    Head { counter: u32_at(block, COUNTER) as u32, frames: u16_at(block, FRAMES).min(MAX_FRAMES), channels_in: u16_at(block, CHANNELS_IN) }
}

/// The extra bytes as they are now: (to the DN2, from the DN2), each as long as its length word says (at most 2 KB).
pub fn peek_extra(block: &[u8]) -> (&[u8], &[u8]) {
    let to = u32_at(block, OUT_EXTRA_LEN).min(PLANE);
    let from = u32_at(block, IN_EXTRA_LEN).min(PLANE);
    (&block[OUT_EXTRA..OUT_EXTRA + to], &block[IN_EXTRA..IN_EXTRA + from])
}

/// The block's input planes as frames of `channels` interleaved samples (channels the Engine does not send are zero).
/// Returns the frame count.
pub fn interleave(block: &[u8], channels: usize, out: &mut [f32]) -> usize {
    let h = head(block);
    let frames = h.frames.min(out.len() / channels.max(1));
    let have = h.channels_in.min(channels).min((OUT_PLANES - IN_PLANES) / PLANE);
    for ch in 0..channels {
        for k in 0..frames {
            out[k * channels + ch] = if ch < have {
                let at = IN_PLANES + ch * PLANE + 4 * k;
                f32::from_le_bytes([block[at], block[at + 1], block[at + 2], block[at + 3]])
            } else {
                0.0
            };
        }
    }
    frames
}

/// What goes back for one block: silence on every output plane (nothing of ours plays into the DN2: the User,
/// 2026-12-21, "maybe, later"), no extra bytes (as the Engine itself sends with no client).
pub fn answer_silence(block: &mut [u8]) {
    block[OUT_PLANES..OUT_PLANES + OUT_PLANE_COUNT * PLANE].fill(0);
    let n = u32_at(block, OUT_EXTRA_LEN);
    block[OUT_EXTRA..OUT_EXTRA + n.min(PLANE)].fill(0);
}

/// The answer's extra bytes to the DN2, as many as the Engine asked for (its length word, at most 2 KB).
pub fn out_extra(block: &mut [u8]) -> &mut [u8] {
    let n = u32_at(block, OUT_EXTRA_LEN).min(PLANE);
    &mut block[OUT_EXTRA..OUT_EXTRA + n]
}

/// The kernel name of a Windows boost semaphore from its 16-byte file.
pub fn semaphore_name(file: &[u8]) -> Result<String, String> {
    if file.len() != 16 {
        return Err(format!("semaphore file of {} bytes (16 expected)", file.len()));
    }
    Ok(format!("Global\\bipc.sem.{}", file[..8].iter().map(|b| format!("{b:02X}")).collect::<String>()))
}

/// The name of a macOS semaphore of stream `id` (`IA` or `OA`), as the Mac plugin opens it.
pub fn posix_semaphore_name(id: &str, suffix: &str) -> String {
    format!("/{id}_{suffix}")
}

/// What the Engine's blocks feed: the DN2's audio in, the host's song out (`stream::Stream`).
pub trait EngineSink: Send + 'static {
    fn frames(&mut self, samples: &[f32], frames: usize);
    /// After a block's frames, which the Engine posted at `at`.
    fn transfer_end(&mut self, _at: Instant) {}
    /// The to-DN2 extra bytes of the answer (zeroed, one 4-byte word a frame).
    fn extra(&mut self, _out: &mut [u8]) {}
    /// The stream is to stop. True = the DN2 must still hear something: it goes on for `LEAVE`.
    fn leaving(&mut self) -> bool {
        false
    }
}

impl<F: FnMut(&[f32], usize) + Send + 'static> EngineSink for F {
    fn frames(&mut self, samples: &[f32], frames: usize) {
        self(samples, frames)
    }
}

/// After the stop, the DN2 still hears this long when the sink says it must be let go of (as `obusb::pipe`'s).
pub const LEAVE: std::time::Duration = std::time::Duration::from_millis(60);

/// Counters, one line for dn2d's status.
#[derive(Default)]
pub struct Stats {
    pub blocks: std::sync::atomic::AtomicU64,
    pub frames: std::sync::atomic::AtomicU64,
    pub skipped: std::sync::atomic::AtomicU64,
    pub longest_us: std::sync::atomic::AtomicU64,
    /// Frames of the newest block (0 before the first).
    pub block_frames: std::sync::atomic::AtomicU64,
}

impl Stats {
    pub fn line(&self) -> String {
        use std::sync::atomic::Ordering::Relaxed;
        format!(
            "Engine audio: {} blocks, {} frames, {} blocks skipped by the counter, longest gap {:.2} ms",
            self.blocks.load(Relaxed),
            self.frames.load(Relaxed),
            self.skipped.load(Relaxed),
            self.longest_us.load(Relaxed) as f64 / 1000.0
        )
    }

    /// One block taken at `now`; `last` = the previous block's counter and time.
    pub fn note(&self, h: Head, now: Instant, last: &mut Option<(u32, Instant)>) {
        use std::sync::atomic::Ordering::Relaxed;
        if let Some((c, t)) = *last {
            let gap = h.counter.wrapping_sub(c);
            if gap > 1 {
                self.skipped.fetch_add(u64::from(gap - 1), Relaxed);
            }
            self.longest_us.fetch_max(now.duration_since(t).as_micros() as u64, Relaxed);
        }
        *last = Some((h.counter, now));
        self.blocks.fetch_add(1, Relaxed);
        self.frames.fetch_add(h.frames as u64, Relaxed);
        self.block_frames.store(h.frames as u64, Relaxed);
    }
}

#[cfg(any(windows, target_os = "macos"))]
pub use attach::EngineAudio;

#[cfg(any(windows, target_os = "macos"))]
mod attach {
    use super::*;
    #[cfg(target_os = "macos")]
    use crate::engine_mac as os;
    #[cfg(windows)]
    use crate::engine_win as os;
    use os::{Semaphore, View};
    use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
    use std::sync::Arc;
    use std::thread::JoinHandle;
    use std::time::Duration;

    /// No block for this long while attached: the Engine stopped (the DN2 left, the session ended). Windows only: the Mac's
    /// POSIX semaphores have no timed wait, and there the message link's end stops the stream.
    const DEAD_AFTER: Duration = Duration::from_secs(2);
    /// After the attached byte is cleared, `_IA`s posted before the Engine saw it are still answered for this long.
    const DRAIN: Duration = Duration::from_millis(300);

    /// Attached to the Engine while it lives; its drop detaches and answers what the Engine posted meanwhile, on every
    /// path (a panic in the sink included), so the Engine's audio thread never waits for us.
    struct Attached {
        view: View,
        ia: Semaphore,
        oa: Semaphore,
        /// Our own posts of `_IA` that woke the thread for the stop: not the Engine's, never answered.
        wakes: Arc<std::sync::atomic::AtomicU32>,
    }

    impl Attached {
        fn new(mut view: View, ia: Semaphore, oa: Semaphore, wakes: Arc<std::sync::atomic::AtomicU32>) -> Attached {
            view.bytes()[ATTACHED] = 1;
            Attached { view, ia, oa, wakes }
        }

        /// One `_IA` taken (or a wake): answer it unless it was ours.
        fn answer_unless_wake(&mut self) {
            let ours = self.wakes.try_update(Relaxed, Relaxed, |n| n.checked_sub(1)).is_ok();
            if !ours {
                answer_silence(self.view.bytes());
                self.oa.post();
            }
        }
    }

    impl Drop for Attached {
        fn drop(&mut self) {
            self.view.bytes()[ATTACHED] = 0;
            let until = Instant::now() + DRAIN;
            while Instant::now() < until {
                if self.ia.try_take() {
                    self.answer_unless_wake();
                } else {
                    std::thread::sleep(Duration::from_millis(1));
                }
            }
        }
    }

    pub struct EngineAudio {
        stop: Arc<AtomicBool>,
        wake: Option<(Semaphore, Arc<std::sync::atomic::AtomicU32>)>,
        thread: Option<JoinHandle<Option<String>>>,
        name: String,
    }

    impl EngineAudio {
        /// Attach to the stream `id` and feed every block to `sink` from a real-time thread.
        pub fn start<S: EngineSink>(id: &str, mut sink: S, stats: Arc<Stats>) -> Result<EngineAudio, String> {
            let dir = folder();
            // the file name joins with `/`, as Elektron's plugin does; Windows takes either
            let view = View::open(&dir.join(id))?;
            let (ia, oa) = (Semaphore::open(&dir, id, "IA")?, Semaphore::open(&dir, id, "OA")?);
            let waker = Semaphore::open(&dir, id, "IA")?;
            let wakes = Arc::new(std::sync::atomic::AtomicU32::new(0));
            let stop = Arc::new(AtomicBool::new(false));
            let (st, w) = (stop.clone(), wakes.clone());
            let thread = std::thread::Builder::new()
                .name("dn2d-engine-audio".into())
                .spawn(move || {
                    obusb::raise_thread_priority();
                    let mut a = Attached::new(view, ia, oa, w);
                    let mut buf = vec![0f32; MAX_FRAMES * crate::shm::CHANNELS];
                    let (mut last, mut alive, mut leave_until) = (None, Instant::now(), None::<Instant>);
                    loop {
                        if st.load(Relaxed) {
                            let until = *leave_until.get_or_insert_with(|| Instant::now() + if sink.leaving() { LEAVE } else { Duration::ZERO });
                            if Instant::now() >= until {
                                return None;
                            }
                        }
                        if !a.ia.wait_ms(200) {
                            if cfg!(windows) && alive.elapsed() > DEAD_AFTER {
                                return Some("the Overbridge Engine stopped sending audio".to_string());
                            }
                            continue;
                        }
                        if a.wakes.try_update(Relaxed, Relaxed, |n| n.checked_sub(1)).is_ok() {
                            // our own wake for the stop: no block to answer
                            continue;
                        }
                        let now = Instant::now();
                        alive = now;
                        let block = a.view.bytes();
                        let h = head(block);
                        let n = interleave(block, crate::shm::CHANNELS, &mut buf);
                        sink.frames(&buf[..n * crate::shm::CHANNELS], n);
                        sink.transfer_end(now);
                        answer_silence(block);
                        sink.extra(out_extra(block));
                        a.oa.post();
                        stats.note(h, now, &mut last);
                    }
                })
                .map_err(|e| e.to_string())?;
            Ok(EngineAudio { stop, wake: Some((waker, wakes)), thread: Some(thread), name: format!("Overbridge Engine {id}") })
        }

        pub fn name(&self) -> &str {
            &self.name
        }

        pub fn is_running(&self) -> bool {
            self.thread.as_ref().is_some_and(|t| !t.is_finished())
        }

        /// Stop and detach; the failure that ended it, if one did.
        pub fn stop(&mut self) -> Option<String> {
            self.stop.store(true, Relaxed);
            let Some(t) = self.thread.take() else { return None };
            // a thread blocked in an untimed wait (macOS) is woken by a post of our own, counted so it is not answered
            if let Some((ia, wakes)) = &self.wake {
                if os::UNTIMED {
                    while !t.is_finished() {
                        wakes.fetch_add(1, Relaxed);
                        ia.post();
                        std::thread::sleep(Duration::from_millis(20));
                    }
                }
            }
            let r = t.join().unwrap_or_else(|_| Some("the Engine audio thread panicked".into()));
            // a wake nobody took would pass for the Engine's next block; the Engine posts nothing once detached
            if let Some((ia, wakes)) = &self.wake {
                for _ in 0..wakes.swap(0, Relaxed) {
                    ia.try_take();
                }
            }
            self.wake = None;
            r
        }
    }

    impl Drop for EngineAudio {
        fn drop(&mut self) {
            self.stop();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn block(frames: u16, channels: u16, counter: u32) -> Vec<u8> {
        let mut b = vec![0u8; FILE_LEN];
        b[COUNTER..COUNTER + 4].copy_from_slice(&counter.to_le_bytes());
        b[FRAMES..FRAMES + 2].copy_from_slice(&frames.to_le_bytes());
        b[CHANNELS_IN..CHANNELS_IN + 2].copy_from_slice(&channels.to_le_bytes());
        for ch in 0..channels as usize {
            for k in 0..frames as usize {
                let v = ch as f32 + k as f32 / 1000.0;
                let at = IN_PLANES + ch * PLANE + 4 * k;
                b[at..at + 4].copy_from_slice(&v.to_le_bytes());
            }
        }
        b
    }

    #[test]
    fn planes_become_interleaved_frames() {
        let b = block(128, 42, 7);
        assert_eq!(head(&b), Head { counter: 7, frames: 128, channels_in: 42 });
        let mut out = vec![0f32; MAX_FRAMES * 42];
        assert_eq!(interleave(&b, 42, &mut out), 128);
        assert_eq!(out[0], 0.0);
        assert_eq!(out[41], 41.0);
        assert_eq!(out[5 * 42 + 3], 3.005);
        assert_eq!(out[127 * 42 + 40], 40.127);
    }

    #[test]
    fn missing_channels_are_silent_and_frames_are_bounded() {
        let b = block(64, 2, 1);
        let mut out = vec![9f32; MAX_FRAMES * 42];
        assert_eq!(interleave(&b, 42, &mut out), 64);
        assert_eq!(out[1], 1.0);
        assert!(out[2..42].iter().all(|&x| x == 0.0));
        let mut big = block(0, 1, 1);
        big[FRAMES..FRAMES + 2].copy_from_slice(&9000u16.to_le_bytes());
        assert_eq!(head(&big).frames, MAX_FRAMES);
        let mut small = vec![0f32; 10 * 42];
        assert_eq!(interleave(&big, 42, &mut small), 10);
    }

    #[test]
    fn the_answer_is_silence_and_no_extra_bytes() {
        let mut b = vec![0x55u8; FILE_LEN];
        b[OUT_EXTRA_LEN..OUT_EXTRA_LEN + 4].copy_from_slice(&512u32.to_le_bytes());
        answer_silence(&mut b);
        assert!(b[OUT_PLANES..OUT_PLANES + OUT_PLANE_COUNT * PLANE].iter().all(|&x| x == 0));
        assert!(b[OUT_EXTRA..OUT_EXTRA + 512].iter().all(|&x| x == 0));
        assert_eq!(b[OUT_EXTRA + 512], 0x55);
        assert_eq!(b[ATTACHED], 0x55, "the attached byte is not the answer's business");
    }

    #[test]
    fn the_extra_bytes_are_as_long_as_the_engine_says() {
        let mut b = vec![0u8; FILE_LEN];
        b[OUT_EXTRA_LEN..OUT_EXTRA_LEN + 4].copy_from_slice(&256u32.to_le_bytes());
        b[IN_EXTRA_LEN..IN_EXTRA_LEN + 4].copy_from_slice(&9999u32.to_le_bytes());
        assert_eq!(out_extra(&mut b).len(), 256);
        out_extra(&mut b)[0] = 0xec;
        let (to, from) = peek_extra(&b);
        assert_eq!((to.len(), to[0], from.len()), (256, 0xec, PLANE), "a wild length is bounded by the 2 KB room");
    }

    #[test]
    fn semaphore_names_as_measured_on_wots_and_read_for_the_mac() {
        let ia = [0xef, 0x8d, 0x5d, 0x29, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];
        assert_eq!(semaphore_name(&ia).unwrap(), "Global\\bipc.sem.EF8D5D2905000000");
        assert!(semaphore_name(&ia[..15]).is_err());
        assert_eq!(posix_semaphore_name("OB0x3", "IA"), "/OB0x3_IA");
    }

    #[test]
    fn stats_count_gaps() {
        let s = Stats::default();
        let t = Instant::now();
        let mut last = None;
        s.note(Head { counter: 10, frames: 128, channels_in: 42 }, t, &mut last);
        s.note(Head { counter: 13, frames: 128, channels_in: 42 }, t + std::time::Duration::from_millis(8), &mut last);
        assert!(s.line().contains("2 blocks, 256 frames, 2 blocks skipped"), "{}", s.line());
    }
}
