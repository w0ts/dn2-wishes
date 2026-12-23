// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The app's own mix of the DN2's audio: per-track MUTE / SOLO and the MASTER level, all on the Mac (the DN2 is not
//! touched). Real-time safe: the UI thread stores gains in relaxed atomics; the audio callback takes one `Snapshot` per
//! block and builds each output frame from it (no lock, no allocation).
//!
//! With no track muted or soloed the output is the DN2's own Main L/R (channels 0, 1), exactly as before. With any
//! MUTE or SOLO on, the output is built from the stems: the 16 track pairs (2 + 2t, 3 + 2t), each times its gain, plus
//! the three FX returns (Delay 34/35, Reverb 36/37, Chorus 38/39) at unity. The returns carry every track's sends, the
//! muted tracks' too: a muted track's delay / reverb / chorus still sounds. The DN2's Input L/R (40, 41) is not added.
//!
//! The stems are summed times the STEM GAIN (`stem_gain`): measured 2026-12-17 on the DN2 (10 s, 7 tracks playing,
//! pattern volume 100, no FX returns sounding): Main = 0.6199 x (sum of the track stems), every track's own gain
//! within 0.611..0.642, residual -35.7 dB under Main; Main is 8 samples (0.17 ms) LATER than the stems. 0.6199 equals
//! (100 / 127)^2 = 0.6200, so the gain is taken as (pattern volume / 127)^2 [inferred from one volume: verify at
//! another]. The returns get the same gain [not measured: they were silent].
//!
//! Whether the stem sum equals Main is measured live, not assumed: every frame the callback also takes the peak of
//! `Main - (tracks + returns)` (all at unity) and of Main; the monitor prints both once a second.

use crate::resample::Frame;
use std::sync::atomic::{AtomicBool, AtomicU32, Ordering::Relaxed};

pub const TRACKS: usize = 16;
/// Left channels of the three FX returns (right = +1).
pub const RETURNS_L: [usize; 3] = [34, 36, 38];
/// The DN2's main pair.
pub const MAIN: [usize; 2] = [0, 1];
/// Channels a frame must have for the stem mix.
pub const NEEDS: usize = 40;

/// One track's gain from the strips' MUTE and SOLO: MUTE wins; any SOLO on silences every track not soloed.
pub fn track_gains(mute: &[bool; TRACKS], solo: &[bool; TRACKS]) -> [f32; TRACKS] {
    let any_solo = solo.iter().any(|s| *s);
    std::array::from_fn(|t| if mute[t] || (any_solo && !solo[t]) { 0.0 } else { 1.0 })
}

/// The stems' gain to Main from the DN2's pattern volume (0..127): (v / 127)^2 (see the module note: measured at 100).
pub fn stem_gain(pattern_volume: f32) -> f32 {
    let v = (pattern_volume / 127.0).clamp(0.0, 2.0);
    v * v
}

/// The MASTER fader: position 0..1 to a gain. 0 is silence; above, -48 dB .. +6 dB in dB steps (0 dB at 8/9).
pub fn master_gain(pos: f32) -> f32 {
    if pos <= 0.0 {
        0.0
    } else {
        10f32.powf(master_db(pos) / 20.0)
    }
}

/// The MASTER fader's position in dB (the bottom, position 0, is silence: see `master_gain`).
pub fn master_db(pos: f32) -> f32 {
    -48.0 + 54.0 * pos.clamp(0.0, 1.0)
}

/// The position of 0 dB.
pub const MASTER_UNITY: f32 = 48.0 / 54.0;

/// Shared between the UI (writer) and the audio callback (reader).
pub struct MixGains {
    track: [AtomicU32; TRACKS],
    active: AtomicBool,
    master: AtomicU32,
    stem: AtomicU32,
    main_peak: AtomicU32,
    resid_peak: AtomicU32,
}

impl Default for MixGains {
    fn default() -> Self {
        MixGains {
            track: std::array::from_fn(|_| AtomicU32::new(1f32.to_bits())),
            active: AtomicBool::new(false),
            master: AtomicU32::new(1f32.to_bits()),
            stem: AtomicU32::new(stem_gain(100.0).to_bits()),
            main_peak: AtomicU32::new(0),
            resid_peak: AtomicU32::new(0),
        }
    }
}

impl MixGains {
    /// UI: the 16 track gains; the stem mix is on while any is not 1.
    pub fn set_tracks(&self, g: [f32; TRACKS]) {
        for (slot, v) in self.track.iter().zip(g) {
            slot.store(v.to_bits(), Relaxed);
        }
        self.active.store(g.iter().any(|v| *v != 1.0), Relaxed);
    }

    /// UI: the MASTER gain (linear).
    pub fn set_master(&self, g: f32) {
        self.master.store(g.max(0.0).to_bits(), Relaxed);
    }

    /// UI: the stems' gain to Main (`stem_gain` of the pattern volume).
    pub fn set_stem(&self, g: f32) {
        self.stem.store(g.max(0.0).to_bits(), Relaxed);
    }

    pub fn master(&self) -> f32 {
        f32::from_bits(self.master.load(Relaxed))
    }

    /// Audio thread: the gains for one block.
    #[inline]
    pub fn snapshot(&self) -> Snapshot {
        Snapshot {
            active: self.active.load(Relaxed),
            track: std::array::from_fn(|t| f32::from_bits(self.track[t].load(Relaxed))),
            master: f32::from_bits(self.master.load(Relaxed)),
            stem: f32::from_bits(self.stem.load(Relaxed)),
        }
    }

    /// Audio thread: one block's check peaks (see [`Check`]).
    #[inline]
    pub fn note_check(&self, c: &Check) {
        self.main_peak.fetch_max(c.main.to_bits(), Relaxed);
        self.resid_peak.fetch_max(c.resid.to_bits(), Relaxed);
    }

    /// Monitor: (Main's peak, the peak of Main minus the stems at unity) since the last take.
    pub fn take_check(&self) -> (f32, f32) {
        (f32::from_bits(self.main_peak.swap(0, Relaxed)), f32::from_bits(self.resid_peak.swap(0, Relaxed)))
    }
}

/// Per block: peaks of |Main| and of |Main - (tracks + returns)| at unity gains.
#[derive(Debug, Default, Clone, Copy)]
pub struct Check {
    pub main: f32,
    pub resid: f32,
}

#[derive(Debug, Clone, Copy)]
pub struct Snapshot {
    pub active: bool,
    pub track: [f32; TRACKS],
    pub master: f32,
    pub stem: f32,
}

impl Snapshot {
    /// One output frame from a frame of `n` channels (`ch(c)` = channel c). `pick`: the pair played when the stem
    /// mix is off (Main for the app). With fewer than [`NEEDS`] channels there is no stem mix and no check.
    #[inline]
    pub fn frame(&self, n: usize, ch: impl Fn(usize) -> f32, pick: [usize; 2], check: &mut Check) -> Frame {
        if n < NEEDS {
            return [ch(pick[0]) * self.master, ch(pick[1]) * self.master];
        }
        let (mut unity, mut mixed) = ([0.0f32; 2], [0.0f32; 2]);
        for t in 0..TRACKS {
            let (l, r) = (ch(2 + 2 * t), ch(3 + 2 * t));
            unity[0] += l;
            unity[1] += r;
            mixed[0] += l * self.track[t];
            mixed[1] += r * self.track[t];
        }
        for c in RETURNS_L {
            let (l, r) = (ch(c), ch(c + 1));
            unity[0] += l;
            unity[1] += r;
            mixed[0] += l;
            mixed[1] += r;
        }
        let (ml, mr) = (ch(MAIN[0]), ch(MAIN[1]));
        let g = self.stem;
        check.main = check.main.max(ml.abs()).max(mr.abs());
        check.resid = check.resid.max((ml - g * unity[0]).abs()).max((mr - g * unity[1]).abs());
        let out = if self.active { [mixed[0] * g, mixed[1] * g] } else { [ch(pick[0]), ch(pick[1])] };
        [out[0] * self.master, out[1] * self.master]
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_stem_gain_follows_the_measured_law() {
        // measured 2026-12-17: pattern volume 100 -> Main = 0.6199 x stems
        assert!((stem_gain(100.0) - 0.6199).abs() < 0.001);
        assert_eq!(stem_gain(127.0), 1.0);
        assert_eq!(stem_gain(0.0), 0.0);
        // with a track muted, the stem mix is scaled by the stem gain; with nothing muted Main plays unchanged
        let g = MixGains::default();
        g.set_stem(0.5);
        let mut f = vec![0.0f32; 42];
        f[0] = 0.3;
        f[1] = 0.3;
        f[2] = 0.4; // T1 L
        f[3] = 0.4;
        f[4] = 0.2; // T2 L
        f[5] = 0.2;
        let mut c = Check::default();
        assert_eq!(g.snapshot().frame(42, |k| f[k], MAIN, &mut c), [0.3, 0.3]);
        let mut m = [false; 16];
        m[1] = true;
        g.set_tracks(track_gains(&m, &[false; 16]));
        assert_eq!(g.snapshot().frame(42, |k| f[k], MAIN, &mut c), [0.2, 0.2], "T1 only, x 0.5");
        assert!((c.resid - 0.0).abs() < 1e-6, "Main 0.3 = 0.5 x (0.4 + 0.2): no residual");
    }

    #[test]
    fn mute_wins_and_any_solo_silences_the_rest() {
        let (mut m, mut s) = ([false; 16], [false; 16]);
        assert_eq!(track_gains(&m, &s), [1.0; 16]);
        m[2] = true;
        let g = track_gains(&m, &s);
        assert_eq!((g[2], g[0], g[15]), (0.0, 1.0, 1.0));
        s[0] = true;
        s[2] = true;
        let g = track_gains(&m, &s);
        assert_eq!(g[0], 1.0, "soloed");
        assert_eq!(g[2], 0.0, "muted and soloed: mute wins");
        assert_eq!(g[1], 0.0, "not soloed while a solo is on");
        assert_eq!(g.iter().filter(|v| **v == 1.0).count(), 1);
    }

    fn frame42(main: [f32; 2], tracks: [f32; 16], returns: [f32; 3]) -> Vec<f32> {
        let mut f = vec![0.0; 42];
        f[0] = main[0];
        f[1] = main[1];
        for t in 0..16 {
            f[2 + 2 * t] = tracks[t];
            f[3 + 2 * t] = -tracks[t];
        }
        for (k, c) in RETURNS_L.iter().enumerate() {
            f[*c] = returns[k];
            f[c + 1] = returns[k];
        }
        f[40] = 0.9; // Input L/R: never mixed
        f[41] = 0.9;
        f
    }

    #[test]
    fn nothing_muted_plays_main_exactly_and_the_check_measures_the_difference() {
        let g = MixGains::default();
        g.set_stem(1.0); // routing at unity; the gain law has its own test
        let s = g.snapshot();
        assert!(!s.active);
        let mut tr = [0.0; 16];
        tr[0] = 0.1;
        tr[3] = 0.2;
        let f = frame42([0.37, -0.31], tr, [0.05, 0.0, 0.0]);
        let mut c = Check::default();
        let out = s.frame(42, |k| f[k], MAIN, &mut c);
        assert_eq!(out, [0.37, -0.31], "Main, bit for bit");
        // stems at unity: L 0.1 + 0.2 + 0.05 = 0.35, R -0.3 + 0.05 = -0.25: Main differs by 0.02 / 0.06
        assert!((c.resid - 0.06).abs() < 1e-6, "{}", c.resid);
        assert!((c.main - 0.37).abs() < 1e-6);
    }

    #[test]
    fn a_mute_builds_the_mix_from_the_stems_and_the_returns_stay() {
        let g = MixGains::default();
        g.set_stem(1.0); // routing at unity; the gain law has its own test
        let (mut m, s) = ([false; 16], [false; 16]);
        m[3] = true;
        g.set_tracks(track_gains(&m, &s));
        let snap = g.snapshot();
        assert!(snap.active);
        let mut tr = [0.0; 16];
        tr[0] = 0.1;
        tr[3] = 0.2;
        let f = frame42([0.35, -0.25], tr, [0.05, 0.0, 0.0]);
        let out = snap.frame(42, |k| f[k], MAIN, &mut Check::default());
        assert!((out[0] - 0.15).abs() < 1e-6 && (out[1] + 0.05).abs() < 1e-6, "{out:?}: T1 and the delay return, T4 gone");
        // all back on: Main again
        g.set_tracks([1.0; 16]);
        assert!(!g.snapshot().active);
    }

    #[test]
    fn master_scales_both_paths_and_a_short_frame_skips_the_stems() {
        let g = MixGains::default();
        g.set_master(0.5);
        let f = frame42([0.4, 0.2], [0.0; 16], [0.0; 3]);
        assert_eq!(g.snapshot().frame(42, |k| f[k], MAIN, &mut Check::default()), [0.2, 0.1]);
        g.set_tracks(track_gains(&[true; 16], &[false; 16]));
        assert_eq!(g.snapshot().frame(42, |k| f[k], MAIN, &mut Check::default()), [0.0, 0.0]);
        // a 2-channel source (another pick, the test tone path): the pair only, master applied
        let two = [0.4f32, 0.2];
        let mut c = Check::default();
        assert_eq!(g.snapshot().frame(2, |k| two[k], [0, 1], &mut c), [0.2, 0.1]);
        assert_eq!((c.main, c.resid), (0.0, 0.0));
    }

    #[test]
    fn the_master_law() {
        assert_eq!(master_gain(0.0), 0.0);
        assert!((master_gain(MASTER_UNITY) - 1.0).abs() < 1e-5);
        assert!((master_db(1.0) - 6.0).abs() < 1e-5);
        assert!((master_gain(1.0) - 1.9953).abs() < 1e-3);
        assert!(master_gain(0.5) < 1.0 && master_gain(0.5) > 0.0);
    }

    #[test]
    fn the_check_peaks_are_taken_once() {
        let g = MixGains::default();
        g.note_check(&Check { main: 0.5, resid: 0.01 });
        g.note_check(&Check { main: 0.25, resid: 0.02 });
        assert_eq!(g.take_check(), (0.5, 0.02));
        assert_eq!(g.take_check(), (0.0, 0.0));
    }
}
