//! How tightly the DN2 follows a host, without a host: plays a song through the plugin and compares the hits that come
//! back with the song's grid.
//!
//! sync_check [--track N] [--bpm B] [--minutes M] [--every Q] [--loop L] [--gap G]
//! `--loop`: the song jumps back to its start after every L quarter notes (the DN2's pattern starts again); `--gap`: it
//! stands still for G quarter notes before that. `$SYNC_LIST` = a file for every hit (start, beat in it, samples off).
//! The DN2 needs one short, dry sound on track N, on every Q-th quarter note (1 = four to the floor), and nothing else
//! on that track. dn2d: `$DN2D_DIR`, `$DN2D_EXE`. It starts and stops the DN2's sequencer; it saves nothing.

use dn2plug::clock::HostTime;
use dn2plug::link::LinkConfig;
use dn2plug::routing::OUTPUTS;
use dn2plug::status::LinkState;
use dn2plug::Dn2Plug;
use std::sync::atomic::Ordering::Relaxed;
use std::time::{Duration, Instant};

const RATE: f64 = 48_000.0;
const BLOCK: usize = 256;
/// Silence that must come before a hit.
const QUIET: usize = 2_400;
/// A start with a hit this far off is a wrong one. The tail of the note before can hide the exact beginning of a hit.
const WRONG: f64 = 96.0;

fn number(name: &str, or: f64) -> Result<f64, String> {
    let args: Vec<String> = std::env::args().collect();
    match args.iter().position(|a| a == name) {
        None => Ok(or),
        Some(k) => args.get(k + 1).and_then(|v| v.parse().ok()).ok_or(format!("{name} needs a number")),
    }
}

/// The first sample of every hit: above a tenth of the loudest one, after silence.
fn hits(level: &[f32]) -> Vec<usize> {
    let floor = level.iter().fold(0.0f32, |m, v| m.max(*v)) / 10.0;
    let mut out = Vec::new();
    let mut last = None::<usize>;
    for (k, v) in level.iter().enumerate().filter(|(_, v)| **v > floor.max(1e-4)) {
        if last.is_none_or(|l| k - l > QUIET) {
            // back to where it began
            let from = k.saturating_sub(240);
            let began = level[from..=k].iter().rposition(|x| *x < v.min(floor) / 10.0).map_or(k, |p| from + p + 1);
            out.push(began);
        }
        last = Some(k);
    }
    out
}

/// Every start by itself: do all hits of it come in time? `round` = samples from start to start, `each` = hits in it.
fn starts(hits: &[usize], first: f64, round: f64, each: f64, step: f64) -> Result<(), String> {
    let off: Vec<(f64, f64, f64)> = hits
        .iter()
        .map(|h| {
            let at = *h as f64 - first + step / 2.0;
            let n = (at / round).floor();
            let beat = ((at - n * round) / step).floor();
            (n, beat, at - step / 2.0 - n * round - beat * step)
        })
        // the host's last block may reach over the loop's end: that is no hit of this start
        .filter(|(_, beat, _)| *beat < each)
        .collect();
    if let Some(f) = std::env::var_os("SYNC_LIST") {
        let rows: String = off.iter().map(|(n, b, o)| format!("{n} {b} {o:.1}\n")).collect();
        std::fs::write(&f, rows).map_err(|e| format!("{}: {e}", f.to_string_lossy()))?;
    }
    let total = off.iter().map(|o| o.0).fold(0.0, f64::max) + 1.0;
    let wrong: Vec<_> = off.iter().filter(|o| o.2.abs() > WRONG).collect();
    let mut bad: Vec<f64> = wrong.iter().map(|o| o.0).collect();
    bad.dedup();
    let good: Vec<f64> = off.iter().filter(|o| o.2.abs() <= WRONG).map(|o| o.2 * 1000.0 / RATE).collect();
    let (lo, hi) = good.iter().fold((f64::MAX, f64::MIN), |(a, b), o| (a.min(*o), b.max(*o)));
    println!("{total:.0} starts, {} hits of {:.0}; {} starts with a hit more than 2 ms off", off.len(), total * each, bad.len());
    println!("the other hits {:+.3} ms on average, {lo:+.3} .. {hi:+.3}", good.iter().sum::<f64>() / good.len().max(1) as f64);
    for (n, b, o) in wrong.iter().take(6) {
        println!("  start {n}, hit {b}: {:+.2} ms", o * 1000.0 / RATE);
    }
    Ok(())
}

fn main() -> Result<(), String> {
    let (track, bpm) = (number("--track", 5.0)? as usize, number("--bpm", 120.0)?);
    let (minutes, every) = (number("--minutes", 1.0)?, number("--every", 1.0)?);
    let (again, gap) = (number("--loop", 0.0)?, number("--gap", 0.0)?);
    if !(1..=15).contains(&track) || !(30.0..=300.0).contains(&bpm) || minutes <= 0.0 || every <= 0.0 || again < 0.0 || gap < 0.0 || again.fract() != 0.0 {
        return Err("track 1..15, bpm 30..300, minutes and every above 0, loop and gap not below, loop in whole quarters".into());
    }
    let mut p = Dn2Plug::with_link_config(LinkConfig { follow: true, ..LinkConfig::from_env() });
    let latency = p.prepare(RATE as f32, BLOCK as u32) as f64;
    let st = p.status();
    let end = Instant::now() + Duration::from_secs(5);
    while st.state() != LinkState::Connected {
        if Instant::now() > end {
            return Err(format!("no dn2d: {}", st.error()));
        }
        std::thread::sleep(Duration::from_millis(20));
    }
    let per_sample = bpm / 60.0 / RATE;
    let mut out = vec![vec![vec![0.0f32; BLOCK]; 2]; OUTPUTS];
    let lead = (4.0 * RATE) as usize / BLOCK;
    let blocks = lead + (minutes * 60.0 * RATE) as usize / BLOCK;
    let mut level = Vec::with_capacity(blocks * BLOCK);
    let t0 = Instant::now();
    for k in 0..blocks + lead / 4 {
        let gone = k.saturating_sub(lead) as f64 * BLOCK as f64 * per_sample;
        let beats = if again > 0.0 { gone % (again + gap) } else { gone };
        let playing = (lead..blocks).contains(&k) && (again == 0.0 || beats < again);
        let signature = if again > 0.0 { (again as i32, 4) } else { (4, 4) };
        p.at(Some(HostTime { playing, bpm, beats, bar_start: None, signature, loop_beats: None }));
        p.render(&mut out, BLOCK);
        // by default T1..T15 are on Out 2..16
        let (l, r) = (&out[track][0], &out[track][1]);
        if k < blocks {
            level.extend(l.iter().zip(r).map(|(a, b)| a.abs().max(b.abs())));
        }
        let due = t0 + Duration::from_secs_f64((k + 1) as f64 * BLOCK as f64 / RATE);
        std::thread::sleep(due.saturating_duration_since(Instant::now()));
    }
    println!(
        "DN2 \"{}\", round trip {:.2} ms ({}), late starts {}, underruns {}, lost frames {}",
        st.device(),
        st.trip.load(Relaxed) as f64 / 48.0,
        if st.trip_measured.load(Relaxed) { "measured" } else { "ESTIMATED" },
        st.late_starts.load(Relaxed),
        st.underruns.load(Relaxed),
        st.lost_frames.load(Relaxed)
    );
    if !st.may_follow.load(Relaxed) {
        return Err("dn2d may not send the song: it is switched off (DN2_SYNC, or the file DN2/sync)".into());
    }
    let first = (lead * BLOCK) as f64 + latency;
    let step = every / per_sample;
    if again > 0.0 {
        return starts(&hits(&level), first, (again + gap) / per_sample, (again / every).round(), step);
    }
    // (beat number, samples off the grid)
    let off: Vec<(f64, f64)> = hits(&level)
        .iter()
        .map(|h| {
            let n = ((*h as f64 - first) / step).round();
            (n, *h as f64 - first - n * step)
        })
        .collect();
    if let Some(f) = std::env::var_os("SYNC_LIST") {
        let rows: String = off.iter().map(|(n, o)| format!("{n} {o:.1}\n")).collect();
        std::fs::write(&f, rows).map_err(|e| format!("{}: {e}", f.to_string_lossy()))?;
    }
    let wanted = ((blocks * BLOCK) as f64 - first) / step;
    if off.len() < 2 {
        return Err(format!("{} hits heard on track {track}, {wanted:.0} expected", off.len()));
    }
    let n = off.len() as f64;
    let (mx, my) = (off.iter().map(|o| o.0).sum::<f64>() / n, off.iter().map(|o| o.1).sum::<f64>() / n);
    let slope = off.iter().map(|o| (o.0 - mx) * (o.1 - my)).sum::<f64>() / off.iter().map(|o| (o.0 - mx).powi(2)).sum::<f64>();
    let spread = (off.iter().map(|o| (o.1 - my).powi(2)).sum::<f64>() / n).sqrt();
    let (lo, hi) = off.iter().fold((f64::MAX, f64::MIN), |(a, b), o| (a.min(o.1), b.max(o.1)));
    let ms = |s: f64| s * 1000.0 / RATE;
    println!("{} hits of {wanted:.0}, the first on beat {}", off.len(), off[0].0 * every);
    println!("offset  {:+.3} ms (+ = the DN2 is late)", ms(my));
    println!("jitter  {:.3} ms rms, {:+.3} .. {:+.3} ms", ms(spread), ms(lo - my), ms(hi - my));
    println!("drift   {:+.3} ms over the whole run", ms(slope * (off[off.len() - 1].0 - off[0].0)));
    Ok(())
}
