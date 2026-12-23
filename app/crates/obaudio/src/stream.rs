// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What the audio callbacks do, and their state (the callbacks themselves: `hal`). Nothing in here allocates or locks.

use crate::resample::{FillController, Frame, Resampler};
use std::sync::atomic::{AtomicU32, AtomicU64, Ordering::Relaxed};
use std::sync::Arc;

/// Counters shared between the callbacks and the monitor thread (all relaxed atomics).
#[derive(Default)]
pub struct Stats {
    in_peak_bits: AtomicU32,
    out_peak_bits: AtomicU32,
    pub in_frames: AtomicU64,
    pub out_frames: AtomicU64,
    pub fill_frames: AtomicU32,
    /// Lowest fill seen by the output callback since the last take, stored as u32::MAX - fill (0 = none).
    low_fill_inv: AtomicU32,
    pub underruns: AtomicU32,
    pub overruns: AtomicU32,
    ratio_bits: AtomicU32,
}

impl Stats {
    pub fn take_in_peak(&self) -> f32 {
        f32::from_bits(self.in_peak_bits.swap(0, Relaxed))
    }
    pub fn take_out_peak(&self) -> f32 {
        f32::from_bits(self.out_peak_bits.swap(0, Relaxed))
    }
    /// Lowest ring fill (frames, before the output's pull) since the last call.
    pub fn take_low_fill(&self) -> Option<u32> {
        match self.low_fill_inv.swap(0, Relaxed) {
            0 => None,
            v => Some(u32::MAX - v),
        }
    }
    pub fn ratio(&self) -> f32 {
        f32::from_bits(self.ratio_bits.load(Relaxed))
    }
}

/// Peaks are non-negative floats, whose bit patterns order like the values.
#[inline]
fn note_peak(slot: &AtomicU32, peak: f32) {
    slot.fetch_max(peak.to_bits(), Relaxed);
}

pub struct InputState {
    pub producer: rtrb::Producer<Frame>,
    /// Zero-based channel indexes (across all buffers) of left and right.
    pub channels: [usize; 2],
    pub stats: Arc<Stats>,
    /// Test signal instead of the device's audio: (amplitude, phase, phase increment).
    pub tone: Option<(f32, f32, f32)>,
    /// Per-channel peaks of the DN2's 42 channels for the UI's meters.
    pub meters: Option<Arc<crate::meters::Meters>>,
    /// The app's own mix (MUTE / SOLO / MASTER, `crate::mix`); `None` plays `channels` as they are.
    pub mix: Option<Arc<crate::mix::MixGains>>,
}

impl InputState {
    /// Push stereo frames into the ring (the test tone replaces them if set); counts peak, frames and overruns.
    /// Called from the CoreAudio input callback and from the USB pipe's thread: no allocation, no lock.
    #[inline]
    pub fn feed<I: Iterator<Item = Frame>>(&mut self, frames: I) {
        let mut peak = 0.0f32;
        let mut n = 0u64;
        for mut f in frames {
            if let Some((amp, phase, inc)) = self.tone.as_mut() {
                let s = phase.sin() * *amp;
                *phase += *inc;
                if *phase > std::f32::consts::TAU {
                    *phase -= std::f32::consts::TAU;
                }
                f = [s, s];
            }
            peak = peak.max(f[0].abs()).max(f[1].abs());
            if self.producer.push(f).is_err() {
                self.stats.overruns.fetch_add(1, Relaxed);
            }
            n += 1;
        }
        note_peak(&self.stats.in_peak_bits, peak);
        self.stats.in_frames.fetch_add(n, Relaxed);
    }
}

pub struct OutputState {
    pub consumer: rtrb::Consumer<Frame>,
    pub resampler: Resampler,
    pub controller: FillController,
    pub primed: bool,
    pub gain: f32,
    pub stats: Arc<Stats>,
}

impl OutputState {
    /// Fill one block of `frames` frames: `put(k, frame)` writes frame k. Frames without audio (not yet primed, or
    /// after an underrun) are not put: the caller has silenced the block. Called from the sound system's callback.
    #[inline]
    pub fn render(&mut self, frames: usize, mut put: impl FnMut(usize, Frame)) {
        let st = self;
        let fill = st.consumer.slots();
        st.stats.fill_frames.store(fill as u32, Relaxed);
        if st.primed {
            st.stats.low_fill_inv.fetch_max(u32::MAX - fill as u32, Relaxed);
        }
        if !st.primed {
            if (fill as f64) < st.controller.target() {
                return;
            }
            // an output that starts late (Bluetooth takes ~250 ms) finds a full ring: keep
            // only the newest `target` frames, so the latency does not stay at the backlog
            while st.consumer.slots() as f64 > st.controller.target() {
                let _ = st.consumer.pop();
            }
            st.primed = true;
            st.resampler.reset();
        }
        // a stalled output callback (device busy) can leave a big backlog: drop it
        if fill as f64 > st.controller.target() * 6.0 {
            while st.consumer.slots() as f64 > st.controller.target() {
                let _ = st.consumer.pop();
            }
            st.stats.overruns.fetch_add(1, Relaxed);
        }
        let ratio = st.controller.update(st.consumer.slots() as f64);
        st.stats.ratio_bits.store((ratio as f32).to_bits(), Relaxed);
        let gain = st.gain;
        let consumer = &mut st.consumer;
        let mut pull = || consumer.pop().ok();
        let mut peak = 0.0f32;
        for k in 0..frames {
            let f = match st.resampler.next(ratio, &mut pull) {
                Some(f) => f,
                None => {
                    st.primed = false;
                    st.stats.underruns.fetch_add(1, Relaxed);
                    break;
                }
            };
            let (a, b) = (f[0] * gain, f[1] * gain);
            peak = peak.max(a.abs()).max(b.abs());
            put(k, [a, b]);
        }
        note_peak(&st.stats.out_peak_bits, peak);
        st.stats.out_frames.fetch_add(frames as u64, Relaxed);
    }
}
