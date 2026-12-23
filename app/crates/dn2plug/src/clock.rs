//! The host's song as `Segment`s for dn2d (`dn2d::hostsync`): which frame of the DN2's audio the host plays at which
//! place of the song. Real-time safe.

use dn2d::hostsync::Segment;

/// How far ahead of the newest audio the DN2 is told what to play (36 ms): the round trip over USB (about 21 ms), one
/// transfer, and room for a late callback. Only with "tight starts": then it is part of the latency reported, so the host
/// shifts everything else by it and nothing has to be guessed ahead, not even the first beat after a start. Without it
/// (the default, the User 2026-12-20) the DN2 runs on the tempo and beat it is given, a start comes in on the next bar,
/// and a loop's jump is announced ahead from the host's loop range (`Clock::loop_ahead`).
pub const AHEAD_FRAMES: f64 = 1_728.0;
/// How far ahead (ring frames, 200 ms) a loop's jump is announced: well over the round trip and dn2d's look-ahead.
pub const LOOP_AHEAD_FRAMES: f64 = 9_600.0;
/// Two places this near (quarter notes) are the same: hosts round.
const SAME: f64 = 1e-3;
const BAR_SAME: f64 = 1e-6;

/// The host's transport at the first sample of a block.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct HostTime {
    pub playing: bool,
    pub bpm: f64,
    /// Quarter notes from the song's start.
    pub beats: f64,
    pub bar_start: Option<f64>,
    /// Numerator, denominator.
    pub signature: (i32, i32),
    /// The host's active loop (start, end), quarter notes.
    pub loop_beats: Option<(f64, f64)>,
}

/// A loop's jump announced before it happens.
#[derive(Debug, Clone, Copy, PartialEq)]
struct Predicted {
    loop_start: f64,
    run: u64,
}

#[derive(Debug, Default)]
pub struct Clock {
    run: u64,
    /// Where the next block should begin if nothing jumps.
    next: Option<f64>,
    start_beat: f64,
    predicted: Option<Predicted>,
}

impl Clock {
    /// Runs are numbered from `first` (a time stamp), so that a new instance never repeats an old one's number.
    pub fn new(first: u64) -> Clock {
        Clock { run: first, ..Clock::default() }
    }

    /// The block of `samples` at `t`, whose first sample plays ring frame `frame`; `ratio` = ring frames per sample.
    pub fn block(&mut self, t: &HostTime, samples: usize, frame: f64, ratio: f64, host_rate: f64) -> Segment {
        // a tempo of 0 or nonsense: nothing plays
        let sane = t.bpm.is_finite() && t.bpm > 0.0 && t.beats.is_finite();
        let t = &if sane { *t } else { HostTime { playing: false, bpm: 120.0, beats: 0.0, ..*t } };
        let per_sample = t.bpm / 60.0 / host_rate;
        let bar = (t.signature.0.max(1) as f64 * 4.0 / t.signature.1.max(1) as f64).max(0.25);
        let long = samples as f64 * per_sample;
        if !t.playing {
            self.next = None;
            self.drop_prediction();
        } else {
            if self.next.is_none_or(|n| (n - t.beats).abs() > SAME) {
                match self.predicted.take() {
                    // the loop's jump, as announced: the same run, so dn2d does not start it twice
                    Some(p) if self.next.is_some() && (t.beats - p.loop_start).abs() <= long + SAME => {
                        (self.run, self.start_beat) = (p.run, p.loop_start);
                    }
                    p => {
                        self.run = p.map_or(self.run, |p| p.run) + 1;
                        let zero = t.bar_start.unwrap_or(0.0);
                        let last = zero + ((t.beats + BAR_SAME - zero) / bar).floor() * bar;
                        // a jump inside the block before this one: its bar line is just behind us, and still to be heard
                        self.start_beat = if t.beats - last <= long + SAME { last } else { last + bar };
                    }
                }
            }
            self.next = Some(t.beats + long);
        }
        Segment {
            frame,
            beats: t.beats,
            beats_per_frame: per_sample / ratio,
            tempo120: (t.bpm * 120.0).round().clamp(3_600.0, 36_000.0) as u16,
            run: if t.playing { self.run } else { 0 },
            start_beat: self.start_beat,
            bar_beats: bar,
        }
    }
}

impl Clock {
    /// A prediction no longer wanted: its run number is never used again.
    fn drop_prediction(&mut self) {
        if let Some(p) = self.predicted.take() {
            self.run = self.run.max(p.run);
        }
    }

    /// The segment of the host's loop jump, when it comes within `LOOP_AHEAD_FRAMES` of this block (`block`'s arguments,
    /// after `block`). It is pushed after the block's own segment, every block until the jump, so it stays the newest one
    /// that covers its frames. Only for a loop that starts on a bar line (the DN2's pattern starts there); any other jump
    /// comes in on the next bar.
    pub fn loop_ahead(&mut self, t: &HostTime, frame: f64, ratio: f64, host_rate: f64) -> Option<Segment> {
        let sane = t.playing && t.bpm.is_finite() && t.bpm > 0.0 && t.beats.is_finite();
        let per_sample = t.bpm / 60.0 / host_rate;
        let bar = (t.signature.0.max(1) as f64 * 4.0 / t.signature.1.max(1) as f64).max(0.25);
        let zero = t.bar_start.unwrap_or(0.0);
        let wanted = t.loop_beats.filter(|(s, e)| {
            let on_bar = ((s - zero) / bar - ((s - zero) / bar).round()).abs() * bar <= SAME;
            sane && e - s > SAME && on_bar && *e > t.beats && (e - t.beats) / per_sample * ratio <= LOOP_AHEAD_FRAMES
        });
        let Some((s, e)) = wanted else {
            if !t.playing || t.loop_beats.is_none() {
                self.drop_prediction();
            }
            return None;
        };
        if self.predicted.is_some_and(|p| (p.loop_start - s).abs() > SAME) {
            self.drop_prediction();
        }
        let run = self.predicted.get_or_insert(Predicted { loop_start: s, run: self.run + 1 }).run;
        Some(Segment {
            frame: frame + (e - t.beats) / per_sample * ratio,
            beats: s,
            beats_per_frame: per_sample / ratio,
            tempo120: (t.bpm * 120.0).round().clamp(3_600.0, 36_000.0) as u16,
            run,
            start_beat: s,
            bar_beats: bar,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn at(beats: f64) -> HostTime {
        HostTime { playing: true, bpm: 120.0, beats, bar_start: None, signature: (4, 4), loop_beats: None }
    }

    #[test]
    fn a_loop_jump_is_announced_ahead_and_keeps_its_run() {
        let mut c = Clock::new(0);
        let lp = |b: f64| HostTime { loop_beats: Some((4.0, 8.0)), ..at(b) };
        let a = give(&mut c, lp(7.0));
        assert_eq!(c.loop_ahead(&lp(7.0), 1_000.0, 1.0, 48_000.0), None, "a whole beat away: not yet");
        // 7.82: 0.18 quarter notes = 4_320 frames before the loop's end
        let s = c.loop_ahead(&lp(7.82), 1_000.0, 1.0, 48_000.0).unwrap();
        assert_eq!((s.frame.round(), s.beats, s.start_beat, s.run), (5_320.0, 4.0, 4.0, a.run + 1));
        assert_eq!(c.loop_ahead(&lp(7.84), 1_480.0, 1.0, 48_000.0).unwrap().run, a.run + 1, "the same run each block");
        c.next = Some(7.86);
        let j = give(&mut c, lp(4.0));
        assert_eq!((j.run, j.start_beat), (a.run + 1, 4.0), "the jump itself: the run announced");
        let other = give(&mut c, lp(1.0));
        assert_eq!((other.run, other.start_beat), (a.run + 2, 4.0), "an unannounced jump: a new run, the next bar");
    }

    #[test]
    fn an_unused_prediction_never_lends_its_run() {
        let mut c = Clock::new(0);
        let lp = |b: f64, s: f64| HostTime { loop_beats: Some((s, 8.0)), ..at(b) };
        give(&mut c, lp(7.9, 4.0));
        let p = c.loop_ahead(&lp(7.9, 4.0), 0.0, 1.0, 48_000.0).unwrap().run;
        assert_eq!(c.loop_ahead(&lp(7.92, 4.5), 0.0, 1.0, 48_000.0), None, "a loop off the bar line: none");
        assert_eq!(c.loop_ahead(&lp(7.94, 0.0), 0.0, 1.0, 48_000.0).unwrap().run, p + 1, "a new loop start: a new run");
        assert_eq!(give(&mut c, HostTime { playing: false, ..lp(8.0, 0.0) }).run, 0);
        assert!(give(&mut c, lp(0.0, 0.0)).run > p + 1, "after a stop: never a run a prediction had");
    }

    /// 480 samples at 120 BPM and 48 kHz = 0.02 quarter notes.
    fn give(c: &mut Clock, t: HostTime) -> Segment {
        c.block(&t, 480, 1_000.5, 1.0, 48_000.0)
    }

    #[test]
    fn one_run_as_long_as_nothing_jumps() {
        let mut c = Clock::new(10);
        assert_eq!(give(&mut c, HostTime { playing: false, ..at(3.0) }).run, 0);
        let a = give(&mut c, at(4.0));
        assert_eq!((a.run, a.start_beat, a.tempo120, a.frame), (11, 4.0, 14_400, 1_000.5));
        assert_eq!(give(&mut c, at(4.02)).run, 11);
        assert_eq!(give(&mut c, at(4.040_000_1)).run, 11, "rounding is no jump");
        let j = give(&mut c, at(8.01));
        assert_eq!((j.run, j.start_beat), (12, 8.0), "jumped within the last block: the bar line just passed");
        assert_eq!(give(&mut c, HostTime { playing: false, ..at(8.03) }).run, 0);
        assert_eq!(give(&mut c, at(8.03)).run, 13, "started again");
    }

    #[test]
    fn a_host_without_a_tempo_does_not_play() {
        for t in [HostTime { bpm: 0.0, ..at(4.0) }, HostTime { bpm: -3.0, ..at(4.0) }, HostTime { bpm: f64::NAN, ..at(4.0) }, at(f64::NAN)] {
            let s = give(&mut Clock::new(0), t);
            assert!(s.run == 0 && s.tempo120 == 14_400 && s.beats_per_frame > 0.0, "{s:?}");
        }
    }

    #[test]
    fn a_pattern_starts_on_a_bar_line() {
        let start = |t: HostTime| give(&mut Clock::new(0), t).start_beat;
        assert_eq!(start(at(0.0)), 0.0);
        assert_eq!(start(at(3.999_999_9)), 4.0);
        assert_eq!(start(at(2.5)), 4.0);
        assert_eq!(start(at(-0.5)), 0.0, "a count-in");
        assert_eq!(start(HostTime { signature: (3, 4), bar_start: Some(6.0), ..at(7.0) }), 9.0);
        assert_eq!(start(HostTime { signature: (7, 8), bar_start: Some(3.5), ..at(3.5) }), 3.5);
    }
}
