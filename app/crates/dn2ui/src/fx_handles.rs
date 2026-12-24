// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The handles of the send FX pictures (`sendfx`): where each sits on what its picture draws, and the values a drag
//! asks for. All these knobs are 0..127 and the pictures draw the value itself.

use crate::graph_edit::{handle, sample, Axis, Handle};
use crate::widgets::{plot_at, plot_norm};
use egui::{Pos2, Rect};

/// The screen point of an echo tap (time 0..1, height 0..1, above the middle line = left).
pub(crate) fn tap_pos(r: Rect, x: f32, h: f32, left: bool) -> Pos2 {
    let dy = h * (r.height() / 2.0 - 8.0);
    Pos2::new(r.min.x + 6.0 + x * (r.width() - 12.0), if left { r.center().y - dy } else { r.center().y + dy })
}

/// The first echo: along x the delay time, its height the feedback.
pub(crate) fn echo(r: Rect, time: Axis, feedback: Axis, pingpong: bool) -> Handle {
    let taps = crate::sendfx::echo_taps(time.cur, feedback.cur, pingpong);
    // the dry tap is at 0.02, the first echo one step later (`echo_taps`: 0.04 + time * 0.3)
    let (x, h, left) = taps.get(1).copied().unwrap_or((0.06, 0.05, true));
    let pos = tap_pos(r, x, h, left);
    let (fb, sign) = (feedback.cur, if left { 1.0 } else { -1.0 });
    handle(pos, [Some(time), Some(feedback)], move |p| {
        let nx = (p.x - r.min.x - 6.0) / (r.width() - 12.0).max(1.0);
        let up = sign * (r.center().y - p.y) / (r.height() / 2.0 - 8.0).max(1.0);
        // the tap's height stops at 0.05 and 0.99: a sideways drag leaves the feedback alone
        let fb = if (p.y - pos.y).abs() < 0.5 { fb } else { up * 127.0 };
        [(nx - 0.06) / 0.3 * 127.0, fb]
    })
}

/// The HP / LP band (`pts` = `band_points`): its left top corner is the high-pass, the right one the low-pass.
pub(crate) fn band(r: Rect, pts: &[(f32, f32)], hp: Axis, lp: Axis) -> Vec<Handle> {
    let (left, right) = (pts[2], pts[3]);
    let a = hp.cur / 127.0 * 0.85;
    let b = (0.15 + lp.cur / 127.0 * 0.85).max(a + 0.02);
    let (off_lo, off_hi) = (left.0 - a, right.0 - b);
    vec![
        handle(plot_at(r, left.0, left.1), [Some(hp), None], move |p| [(plot_norm(r, p).0 - off_lo) / 0.85 * 127.0, 0.0]),
        handle(plot_at(r, right.0, right.1), [Some(lp), None], move |p| [(plot_norm(r, p).0 - off_hi - 0.15) / 0.85 * 127.0, 0.0]),
    ]
}

/// The reverb tail: the peak moves the pre-delay along x; a point of the tail moves the decay, higher = longer.
pub(crate) fn decay(r: Rect, pre: Axis, dec: Axis) -> Vec<Handle> {
    const PEAK: f32 = 0.95;
    /// Where on the tail the decay's point is, as a share of what follows the pre-delay.
    const AT: f32 = 0.25;
    let p0 = pre.cur / 127.0 * 0.3;
    let tail = p0 + (1.0 - p0) * AT;
    let curve = crate::sendfx::decay_points(pre.cur, dec.cur);
    let peak = handle(plot_at(r, p0, PEAK), [Some(pre), None], move |p| [plot_norm(r, p).0 / 0.3 * 127.0, 0.0]);
    let tail = handle(plot_at(r, tail, sample(&curve, tail)), [Some(dec), None], move |p| {
        let y = (plot_norm(r, p).1 / PEAK).clamp(1e-4, 1.0);
        let k = -y.ln() / ((1.0 - p0) * AT);
        [(1.0 - (k - 1.5) / 12.0) * 127.0, 0.0]
    });
    vec![peak, tail]
}

/// The shelf's lower corner: along x the frequency, its height the gain.
pub(crate) fn shelf(r: Rect, freq: Axis, gain: Axis) -> Handle {
    let pts = crate::sendfx::shelf_points(freq.cur, gain.cur);
    let (x, y) = pts[2];
    let now = freq.cur;
    handle(plot_at(r, x, y), [Some(freq), Some(gain)], move |p| {
        let (nx, ny) = plot_norm(r, p);
        // the corner stops short of both ends: an up / down drag leaves the frequency alone
        let f = if (nx - x).abs() < 0.002 { now } else { (nx - 0.05) * 127.0 };
        [f, (ny - 0.15) / 0.7 * 127.0]
    })
}

/// The sine's cycles across the chorus picture at speed `speed`.
pub(crate) fn sweep_cycles(speed: f32) -> f32 {
    1.0 + speed / 127.0 * 6.0
}

/// The sweep's first crest: its height is the depth; further right = a longer cycle = slower.
pub(crate) fn sweep(r: Rect, depth: Axis, speed: Axis) -> Handle {
    let pos = plot_at(r, 0.25 / sweep_cycles(speed.cur), 0.5 + 0.42 * depth.cur / 127.0);
    handle(pos, [Some(depth), Some(speed)], move |p| {
        let (nx, ny) = plot_norm(r, p);
        let cycles = 0.25 / nx.max(0.25 / sweep_cycles(127.0));
        [(ny - 0.5) / 0.42 * 127.0, (cycles - 1.0) / 6.0 * 127.0]
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::graph_edit::Knob;

    const R: Rect = Rect { min: Pos2::new(10.0, 20.0), max: Pos2::new(610.0, 120.0) };

    fn axis(cur: f32) -> Axis {
        Axis { knob: Knob::Stock(1), label: "X".into(), min: 0.0, max: 127.0, default: 0.0, cur, shown: String::new(), writable: true, scaled: false }
    }

    /// What the handle asks for when dragged to `p`, clamped as the knobs are.
    fn at(h: &Handle, p: Pos2) -> [f32; 2] {
        let g = h.solve(p);
        std::array::from_fn(|i| h.axes[i].as_ref().map_or(0.0, |a| a.native(g[i])))
    }

    fn near(got: [f32; 2], want: [f32; 2]) {
        assert!((got[0] - want[0]).abs() < 0.5 && (got[1] - want[1]).abs() < 0.5, "{got:?} != {want:?}");
    }

    #[test]
    fn the_echo_handle_keeps_where_it_stands_and_follows_both_ways() {
        for pingpong in [false, true] {
            let h = echo(R, axis(40.0), axis(80.0), pingpong);
            near(at(&h, h.pos), [40.0, 80.0]);
            let further = at(&h, Pos2::new(h.pos.x + 20.0, h.pos.y));
            assert!(further[0] > 40.0 && further[1] == 80.0);
            // away from the middle line = more feedback, on either side of it
            let away = if pingpong { 5.0 } else { -5.0 };
            assert!(at(&h, Pos2::new(h.pos.x, h.pos.y + away))[1] > 80.0);
        }
        // at no feedback the tap has a least height: a sideways drag does not raise it
        let h = echo(R, axis(40.0), axis(0.0), false);
        assert_eq!(at(&h, Pos2::new(h.pos.x + 20.0, h.pos.y))[1], 0.0);
    }

    #[test]
    fn the_band_handles_solve_to_high_pass_and_low_pass() {
        for (hp, lp) in [(32.0, 96.0), (0.0, 127.0), (64.0, 66.0)] {
            let hs = band(R, &crate::sendfx::band_points(hp, lp), axis(hp), axis(lp));
            near(at(&hs[0], hs[0].pos), [hp, 0.0]);
            near(at(&hs[1], hs[1].pos), [lp, 0.0]);
        }
    }

    #[test]
    fn the_decay_handles_solve_to_pre_delay_and_decay() {
        for (pre, dec) in [(16.0, 31.0), (0.0, 0.0), (127.0, 127.0)] {
            let hs = decay(R, axis(pre), axis(dec));
            near(at(&hs[0], hs[0].pos), [pre, 0.0]);
            near(at(&hs[1], hs[1].pos), [dec, 0.0]);
            assert!(at(&hs[1], Pos2::new(hs[1].pos.x, R.min.y))[0] == 127.0);
            assert!(at(&hs[1], Pos2::new(hs[1].pos.x, R.max.y))[0] == 0.0);
        }
    }

    #[test]
    fn the_shelf_handle_solves_to_frequency_and_gain() {
        for (f, g) in [(64.0, 50.0), (0.0, 0.0), (127.0, 127.0)] {
            let h = shelf(R, axis(f), axis(g));
            near(at(&h, h.pos), [f, g]);
        }
    }

    #[test]
    fn the_sweep_handle_solves_to_depth_and_speed() {
        for (d, s) in [(127.0, 32.0), (0.0, 0.0), (64.0, 127.0)] {
            let h = sweep(R, axis(d), axis(s));
            near(at(&h, h.pos), [d, s]);
            assert!(at(&h, Pos2::new(h.pos.x + 40.0, h.pos.y))[1] <= s);
        }
    }
}
