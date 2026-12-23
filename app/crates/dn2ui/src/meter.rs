// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Peak meters: the math (peak, hold, fall, clip) and the bank that reads the audio thread's peaks.
//! No drawing here (`strips`), so the numbers can be tested.

use obaudio::meters::Meters;
use obusb::audio::IN_CHANNELS;
use std::time::{Duration, Instant};

/// A peak is held this long, then it drops to the level.
pub const HOLD_S: f32 = 1.0;
/// The level falls this fast when the signal drops.
pub const FALL_DB_PER_S: f32 = 24.0;
/// A peak at or above this is full scale: the clip mark lights.
pub const CLIP_AT: f32 = 0.999;
/// The clip mark stays this long after the last clipped block.
pub const CLIP_S: f32 = 3.0;
/// The bottom of the scale.
pub const FLOOR_DB: f32 = -60.0;
/// No new frames for this long: the audio is not running and the meters go dark.
pub const STALE: Duration = Duration::from_millis(500);

/// Where an amplitude sits on the bar, 0 (at or under the floor) to 1 (full scale).
pub fn pos(amp: f32) -> f32 {
    if amp <= 0.0 {
        return 0.0;
    }
    ((20.0 * amp.log10() - FLOOR_DB) / -FLOOR_DB).clamp(0.0, 1.0)
}

/// One channel's meter.
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct PeakMeter {
    pub level: f32,
    pub hold: f32,
    hold_age: f32,
    clip_age: Option<f32>,
}

impl PeakMeter {
    /// `peak`: the highest absolute sample since the last update; `dt`: seconds since then.
    pub fn update(&mut self, peak: f32, dt: f32) {
        let fall = 10f32.powf(-FALL_DB_PER_S * dt / 20.0);
        self.level = peak.max(self.level * fall);
        if peak >= self.hold {
            self.hold = peak;
            self.hold_age = 0.0;
        } else {
            self.hold_age += dt;
            if self.hold_age > HOLD_S {
                self.hold = self.level;
            }
        }
        self.clip_age = if peak >= CLIP_AT { Some(0.0) } else { self.clip_age.map(|a| a + dt).filter(|a| *a < CLIP_S) };
    }

    pub fn clipped(&self) -> bool {
        self.clip_age.is_some()
    }
}

/// The 42 channels' meters, fed from the audio thread's peaks at the UI's pace.
#[derive(Debug, Clone)]
pub struct MeterBank {
    pub ch: [PeakMeter; IN_CHANNELS],
    seen_frames: u64,
    last_flow: Option<Instant>,
    last_poll: Option<Instant>,
    alive: bool,
}

impl Default for MeterBank {
    fn default() -> Self {
        MeterBank { ch: [PeakMeter::default(); IN_CHANNELS], seen_frames: 0, last_flow: None, last_poll: None, alive: false }
    }
}

impl MeterBank {
    /// Audio is flowing (frames arrived within `STALE`): otherwise the meters are dark.
    pub fn alive(&self) -> bool {
        self.alive
    }

    /// Take the audio thread's peaks (max-and-reset) and advance every meter.
    pub fn poll(&mut self, src: &Meters, now: Instant) {
        self.feed(src.frames(), |c| src.take(c), now);
    }

    /// `poll` with the reads given as values (tests, demo).
    pub fn feed(&mut self, frames: u64, peak_of: impl Fn(usize) -> f32, now: Instant) {
        let dt = self.last_poll.map_or(0.0, |t| now.saturating_duration_since(t).as_secs_f32()).min(1.0);
        self.last_poll = Some(now);
        if frames != self.seen_frames {
            self.seen_frames = frames;
            self.last_flow = Some(now);
        }
        self.alive = self.last_flow.is_some_and(|t| now.saturating_duration_since(t) < STALE);
        if !self.alive {
            // dark, not pinned at zero: forget the old levels too
            self.ch = [PeakMeter::default(); IN_CHANNELS];
            return;
        }
        for (c, m) in self.ch.iter_mut().enumerate() {
            m.update(peak_of(c), dt);
        }
    }

    /// Made-up levels for `--render-pages --demo-meters`: a few tracks playing, one clipping.
    pub fn demo() -> MeterBank {
        let mut b = MeterBank::default();
        let t0 = Instant::now();
        let level = |c: usize| -> f32 {
            let db = match c {
                0 | 1 => -4.0 - (c as f32),
                34..=35 => -22.0,
                36..=37 => -30.0 + (c as f32 - 36.0) * 2.0,
                38..=39 => -45.0,
                2..=33 => (match (c - 2) / 2 {
                    0 => -6.0,
                    1 => -14.0,
                    3 => 0.0,
                    5 => -9.0,
                    7 => -20.0,
                    8 => -3.0,
                    11 => -33.0,
                    14 => -12.0,
                    _ => -80.0,
                }) - (c % 2) as f32 * 1.5,
                _ => -80.0,
            };
            10f32.powf(db / 20.0)
        };
        b.feed(1, level, t0);
        // a second block 0.3 s later: levels fall a little, the held peaks stay
        b.feed(2, |c| level(c) * 0.5, t0 + Duration::from_millis(300));
        b
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn scale_maps_full_scale_to_one_and_the_floor_to_zero() {
        assert_eq!(pos(1.0), 1.0);
        assert_eq!(pos(0.0), 0.0);
        assert_eq!(pos(10f32.powf(-60.0 / 20.0)), 0.0);
        assert!((pos(10f32.powf(-30.0 / 20.0)) - 0.5).abs() < 1e-4);
        assert_eq!(pos(2.0), 1.0);
    }

    #[test]
    fn level_jumps_up_and_falls_24_db_a_second() {
        let mut m = PeakMeter::default();
        m.update(0.5, 0.03);
        assert_eq!(m.level, 0.5);
        m.update(0.0, 1.0);
        let want = 0.5 * 10f32.powf(-24.0 / 20.0);
        assert!((m.level - want).abs() < 1e-5, "{} vs {want}", m.level);
    }

    #[test]
    fn peak_is_held_one_second_then_drops_to_the_level() {
        let mut m = PeakMeter::default();
        m.update(0.8, 0.03);
        for _ in 0..30 {
            m.update(0.0, 0.03);
        }
        assert_eq!(m.hold, 0.8, "0.9 s: still held");
        for _ in 0..5 {
            m.update(0.0, 0.03);
        }
        assert!(m.hold < 0.8 && m.hold == m.level, "past 1 s the hold follows the level");
        m.update(0.9, 0.03);
        assert_eq!(m.hold, 0.9, "a new peak is held at once");
    }

    #[test]
    fn full_scale_lights_the_clip_mark_for_three_seconds() {
        let mut m = PeakMeter::default();
        m.update(0.99, 0.03);
        assert!(!m.clipped());
        m.update(1.0, 0.03);
        assert!(m.clipped());
        for _ in 0..90 {
            m.update(0.0, 0.03);
        }
        assert!(m.clipped(), "2.7 s later");
        for _ in 0..15 {
            m.update(0.0, 0.03);
        }
        assert!(!m.clipped(), "past 3 s it is off");
    }

    #[test]
    fn bank_is_dark_until_frames_arrive_and_again_when_they_stop() {
        let mut b = MeterBank::default();
        let t0 = Instant::now();
        b.feed(0, |_| 0.5, t0);
        assert!(!b.alive() && b.ch[2].level == 0.0, "no frames yet: dark, not a reading");
        b.feed(7, |c| if c == 2 { 0.5 } else { 0.0 }, t0 + Duration::from_millis(30));
        assert!(b.alive());
        assert_eq!(b.ch[2].level, 0.5);
        b.feed(7, |_| 0.0, t0 + Duration::from_millis(300));
        assert!(b.alive(), "300 ms without frames is still inside the allowance");
        b.feed(7, |_| 0.0, t0 + Duration::from_millis(700));
        assert!(!b.alive());
        assert_eq!(b.ch[2], PeakMeter::default(), "the old level is gone");
    }
}
