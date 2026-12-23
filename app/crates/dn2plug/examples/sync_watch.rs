//! How tightly the DN2 follows a real host: watches the plugin at work, from outside, and changes nothing.
//!
//! sync_watch [--track N] [--seconds S] [--every Q]
//! Prints where the host's song starts, jumps and changes its tempo, and every hit on track N with its distance from the
//! nearest Q-th quarter note. A hit is placed with what the plugin told dn2d: the song's place at each frame of audio.

use dn2d::hostsync::{Segment, SyncShm};
use dn2d::shm::{RingReader, Shm, CHANNELS};
use obaudio::mix::TRACKS;
use std::time::{Duration, Instant};

const RATE: f64 = 48_000.0;
/// Silence that must come before a hit.
const QUIET: u64 = 960;
const LOUD: f32 = 0.03;

fn number(name: &str, or: f64) -> Result<f64, String> {
    let args: Vec<String> = std::env::args().collect();
    match args.iter().position(|a| a == name) {
        None => Ok(or),
        Some(k) => args.get(k + 1).and_then(|v| v.parse().ok()).ok_or(format!("{name} needs a number")),
    }
}

/// What changed between two blocks, if it is more than time going on.
fn news(a: &Segment, b: &Segment) -> Option<String> {
    let should = a.beats + (b.frame - a.frame) * a.beats_per_frame;
    let slip = (b.beats - should) / b.beats_per_frame * 1000.0 / RATE;
    let what = match (a.run, b.run) {
        (0, 0) => return None,
        (0, _) => "start".to_string(),
        (_, 0) => "stop".to_string(),
        (x, y) if x != y => format!("jump from beat {should:.4}"),
        _ if a.tempo120 != b.tempo120 => "tempo".to_string(),
        _ if slip.abs() > 0.05 => format!("SLIP of {slip:+.3} ms"),
        _ => return None,
    };
    Some(format!("{what}: beat {:.4} at frame {:.1}, {:.2} BPM, pattern from beat {}", b.beats, b.frame, b.tempo120 as f64 / 120.0, b.start_beat))
}

fn main() -> Result<(), String> {
    let (track, seconds, every) = (number("--track", 5.0)? as usize, number("--seconds", 30.0)?, number("--every", 1.0)?);
    if !(1..=TRACKS).contains(&track) || seconds <= 0.0 || every <= 0.0 {
        return Err("track 1..16, seconds and every above 0".into());
    }
    let name = dn2d::paths::shm_name_for(&dn2d::paths::default_dir());
    let shm = Shm::open(&name)?;
    let sync = SyncShm::open(&name)?;
    let mut ring = RingReader::new(shm);
    let left = dn2plug::routing::SOURCE_LEFT[track - 1];
    let mut segs: Vec<Segment> = Vec::new();
    let mut taken = sync.written();
    let (mut last, mut before) = (None::<u64>, 0.0f32);
    let mut buf = vec![0.0f32; 1_024 * CHANNELS];
    let mut offs = Vec::new();
    let mut late = sync.report().late_starts;
    let end = Instant::now() + Duration::from_secs_f64(seconds);
    while Instant::now() < end {
        let n = sync.written();
        while taken < n {
            if let Some(s) = sync.segment(taken) {
                if let Some(t) = segs.last().and_then(|a| news(a, &s)) {
                    println!("{t}");
                }
                segs.push(s);
            } else {
                println!("missed a block");
            }
            taken += 1;
        }
        loop {
            let at = ring.position();
            let got = ring.read_all(&mut buf, 1_024);
            for k in 0..got {
                let v = buf[k * CHANNELS + left].abs();
                if v > LOUD {
                    let f = at + k as u64;
                    if last.is_none_or(|l| f - l > QUIET) {
                        // the block that plays it: the newest one that begins before it
                        if let Some(s) = segs.iter().rev().find(|s| s.frame <= f as f64).filter(|s| s.run != 0) {
                            let beat = s.beats + (f as f64 - s.frame) * s.beats_per_frame;
                            let off = (beat - (beat / every).round() * every) / s.beats_per_frame * 1000.0 / RATE;
                            println!("hit {beat:9.4} {off:+.3} ms  (frame {f}, {v:.3} after {before:.4})");
                            offs.push(off);
                        } else {
                            println!("hit while nothing plays (frame {f})");
                        }
                    }
                    last = Some(f);
                }
                before = v;
            }
            if got == 0 {
                break;
            }
        }
        let r = sync.report();
        if r.late_starts != late {
            late = r.late_starts;
            println!("a start came too late ({late})");
        }
        std::thread::sleep(Duration::from_millis(5));
    }
    let n = offs.len().max(1) as f64;
    let (lo, hi) = offs.iter().fold((f64::MAX, f64::MIN), |(a, b), o| (a.min(*o), b.max(*o)));
    println!("{} hits, mean {:+.3} ms, {lo:+.3} .. {hi:+.3}; late starts {late}", offs.len(), offs.iter().sum::<f64>() / n);
    Ok(())
}
