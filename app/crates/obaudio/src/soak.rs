// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The USB soak (`dn2-monitor --usb-soak SECONDS`): counter snapshots, per-window deltas and the final verdict.
//! Pure logic, no USB: unit-tested here.

use obusb::audio::{FRAMES_PER_BLOCK, SAMPLE_RATE};
use obusb::{rt, AudioOptions, AudioStats};
use std::sync::atomic::Ordering::Relaxed;

/// Nominal blocks per second (48,000 / 7).
pub const NOMINAL_BLOCK_RATE: f64 = SAMPLE_RATE / FRAMES_PER_BLOCK as f64;
/// The DN2's measured block rate may differ from nominal by this much (its crystal; 0.5 % = 5,000 ppm, far above
/// any real clock error, far below a lost or doubled stream).
pub const RATE_TOLERANCE: f64 = 0.005;

/// One reading of the pipe's counters plus the output's underruns.
#[derive(Debug, Clone, Copy, Default, PartialEq)]
pub struct Snapshot {
    pub starts: u64,
    pub transfers: u64,
    pub blocks: u64,
    pub lost: u64,
    pub jumps: u64,
    pub bad_headers: u64,
    pub short: u64,
    pub in_errors: u64,
    pub out_errors: u64,
    pub late: u64,
    pub over_headroom: u64,
    pub max_gap_us: u64,
    pub max_work_us: u64,
    pub underruns: u64,
    pub block_rate: Option<f64>,
    pub rt_pipe: i64,
    pub rt_event: i64,
}

impl Snapshot {
    pub fn read(s: &AudioStats, underruns: u64) -> Snapshot {
        Snapshot {
            starts: s.starts.load(Relaxed),
            transfers: s.in_transfers.load(Relaxed),
            blocks: s.blocks.load(Relaxed),
            lost: s.lost_blocks.load(Relaxed),
            jumps: s.counter_jumps.load(Relaxed),
            bad_headers: s.bad_headers.load(Relaxed),
            short: s.short_transfers.load(Relaxed),
            in_errors: s.in_errors.load(Relaxed),
            out_errors: s.out_errors.load(Relaxed),
            late: s.late_transfers.load(Relaxed),
            over_headroom: s.over_headroom.load(Relaxed),
            max_gap_us: s.max_gap_us.load(Relaxed),
            max_work_us: s.max_work_us.load(Relaxed),
            underruns,
            block_rate: s.block_rate(),
            rt_pipe: s.rt_pipe.load(Relaxed),
            rt_event: s.rt_event.load(Relaxed),
        }
    }
}

/// The engine resets its underrun counter whenever the output (re)starts: keep a running total across resets.
#[derive(Debug, Default, Clone, Copy)]
pub struct UnderrunTotal {
    last: u64,
    pub total: u64,
}

impl UnderrunTotal {
    pub fn note(&mut self, now: u64) -> u64 {
        self.total += if now >= self.last { now - self.last } else { now };
        self.last = now;
        self.total
    }
}

/// One soak line for the window between `prev` and `now` (`secs` long).
pub fn window_line(t: f64, secs: f64, prev: &Snapshot, now: &Snapshot, window_gap_us: u64, low_fill: Option<u32>, target: Option<f64>) -> String {
    let d = |f: fn(&Snapshot) -> u64| f(now).saturating_sub(f(prev));
    let blocks = d(|s| s.blocks);
    format!(
        "[{t:5.0}s] soak: blocks +{blocks} ({:.1}/s), lost +{}, jumps +{}, late +{}, max gap {:.1} ms, underruns +{}, low fill {} (target {}), errors in +{} out +{}, bad +{}",
        blocks as f64 / secs.max(1e-9),
        d(|s| s.lost),
        d(|s| s.jumps),
        d(|s| s.late),
        window_gap_us as f64 / 1000.0,
        d(|s| s.underruns),
        low_fill.map_or("-".into(), |f| format!("{f} fr")),
        target.map_or("-".into(), |t| format!("{t:.0} fr")),
        d(|s| s.in_errors),
        d(|s| s.out_errors),
        d(|s| s.bad_headers) + d(|s| s.short),
    )
}

/// The checks of a soak: (passed, text). All must pass for PASS.
pub fn verdict(s: &Snapshot, opts: &AudioOptions) -> Vec<(bool, String)> {
    let late_ms = opts.late_after().as_secs_f64() * 1000.0;
    let rate_ok = s.block_rate.is_some_and(|r| ((r - NOMINAL_BLOCK_RATE) / NOMINAL_BLOCK_RATE).abs() <= RATE_TOLERANCE);
    let rate = s.block_rate.map_or("unknown (under 1 s of stream)".into(), |r| {
        format!("{r:.2} blocks/s = {:.1} Hz (nominal {NOMINAL_BLOCK_RATE:.2} = 48000 Hz)", r * FRAMES_PER_BLOCK as f64)
    });
    let mut v = vec![
        (s.starts == 1, format!("usb audio started once ({} start(s))", s.starts)),
        (s.blocks > 0 && rate_ok, format!("blocks received: {}, rate {rate}", s.blocks)),
        (s.lost == 0, format!("lost blocks (frame counter): {}", s.lost)),
        (s.jumps == 0, format!("frame counter jumps (not +7): {}", s.jumps)),
        (s.bad_headers == 0 && s.short == 0, format!("bad blocks: {} without header 0x0700, {} short", s.bad_headers, s.short)),
        (s.in_errors == 0, format!("IN transfer errors: {}", s.in_errors)),
        (s.late == 0, format!("late deliveries (gap > {late_ms:.1} ms = one transfer + {:.1} ms jitter allowance): {} (max gap {:.1} ms)", opts.jitter_ms, s.late, s.max_gap_us as f64 / 1000.0)),
        (s.underruns == 0, format!("output underruns: {}", s.underruns)),
    ];
    if opts.run_out {
        v.push((s.out_errors == 0, format!("OUT transfer errors: {}", s.out_errors)));
    }
    v
}

/// INFO / WARN lines that do not decide the verdict.
pub fn notes(s: &Snapshot, opts: &AudioOptions) -> Vec<String> {
    let headroom_ms = opts.queue_headroom().as_secs_f64() * 1000.0;
    let rt_ok = s.rt_pipe == rt::RT_OK && s.rt_event == rt::RT_OK;
    vec![
        format!(
            "{} threads: pipe {}, nusb event {}{}",
            if !opts.realtime || rt_ok { "INFO" } else { "WARN" },
            rt::describe(s.rt_pipe),
            rt::describe(s.rt_event),
            if opts.realtime { "" } else { " (--usb-no-rt)" }
        ),
        format!(
            "{} gaps over the IN queue's headroom ({} in flight = {headroom_ms:.1} ms): {}",
            if s.over_headroom == 0 { "INFO" } else { "WARN" },
            opts.in_flight,
            s.over_headroom
        ),
        format!(
            "INFO the worst gap seen ({:.1} ms) needs --usb-jitter-ms {:.0} or more (now {:.0})",
            s.max_gap_us as f64 / 1000.0,
            needed_jitter_ms(s.max_gap_us, opts).ceil(),
            opts.jitter_ms
        ),
        format!(
            "{} pipe work per IN transfer: max {} us (time-constraint computation budget {} us)",
            if s.max_work_us as u128 * 1000 <= opts.rt_policy().computation_ns as u128 { "INFO" } else { "WARN" },
            s.max_work_us,
            opts.rt_policy().computation_ns / 1000
        ),
    ]
}

/// The jitter allowance a gap of `gap_us` needs: the gap minus the one transfer the ring always holds.
pub fn needed_jitter_ms(gap_us: u64, opts: &AudioOptions) -> f64 {
    (gap_us as f64 / 1000.0 - opts.transfer_period().as_secs_f64() * 1000.0).max(0.0)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn clean() -> Snapshot {
        Snapshot {
            starts: 1,
            transfers: 34_286,
            blocks: 822_857,
            block_rate: Some(6857.2),
            max_gap_us: 4_100,
            rt_pipe: rt::RT_OK,
            rt_event: rt::RT_OK,
            ..Default::default()
        }
    }

    #[test]
    fn a_clean_soak_passes() {
        let o = AudioOptions::default();
        assert!(verdict(&clean(), &o).iter().all(|(ok, _)| *ok));
        assert!(notes(&clean(), &o)[0].starts_with("INFO"));
    }

    #[test]
    fn each_fault_fails_its_check() {
        let o = AudioOptions::default();
        let faults: [fn(&mut Snapshot); 10] = [
            |s| s.starts = 2,
            |s| s.lost = 1,
            |s| s.jumps = 1,
            |s| s.bad_headers = 1,
            |s| s.short = 1,
            |s| s.in_errors = 1,
            |s| s.out_errors = 1,
            |s| s.late = 1,
            |s| s.underruns = 1,
            |s| s.block_rate = Some(6857.14 * 1.056), // the 5.6 % "excess" of the old formula, if it were real
        ];
        for (i, f) in faults.iter().enumerate() {
            let mut s = clean();
            f(&mut s);
            let failed = verdict(&s, &o).iter().filter(|(ok, _)| !ok).count();
            assert_eq!(failed, 1, "fault {i}");
        }
        let mut none = clean();
        none.block_rate = None;
        assert!(verdict(&none, &o).iter().any(|(ok, _)| !ok));
    }

    #[test]
    fn underrun_total_survives_resets() {
        let mut u = UnderrunTotal::default();
        assert_eq!(u.note(0), 0);
        assert_eq!(u.note(2), 2);
        assert_eq!(u.note(0), 2); // output restarted: counter reset
        assert_eq!(u.note(1), 3);
        assert_eq!(u.note(1), 3);
    }

    #[test]
    fn window_line_shows_deltas() {
        let a = clean();
        let mut b = a;
        b.blocks += 68_571;
        b.lost += 3;
        b.underruns += 1;
        let l = window_line(20.0, 10.0, &a, &b, 7_700, Some(712), Some(2325.3));
        assert!(l.contains("blocks +68571 (6857.1/s)"), "{l}");
        assert!(l.contains("lost +3") && l.contains("underruns +1") && l.contains("max gap 7.7 ms"));
        assert!(l.contains("low fill 712 fr (target 2325 fr)"));
    }

    #[test]
    fn needed_jitter_from_the_measured_gaps() {
        let o = AudioOptions::default();
        assert!((needed_jitter_ms(33_300, &o) - 29.8).abs() < 1e-9);
        assert_eq!(needed_jitter_ms(2_000, &o), 0.0);
    }

    #[test]
    fn rt_refusal_is_a_warning_not_a_failure() {
        let mut s = clean();
        s.rt_event = 5;
        let o = AudioOptions::default();
        assert!(verdict(&s, &o).iter().all(|(ok, _)| *ok));
        assert!(notes(&s, &o)[0].starts_with("WARN"));
    }
}
