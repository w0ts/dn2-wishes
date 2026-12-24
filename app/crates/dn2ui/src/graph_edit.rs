// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Click-and-drag handles on the graphs (the User, 2026-12-20: "click on graph to edit"). A graph builds its handles
//! from the numbers it draws with, so each one sits on the curve; `run` hit-tests, highlights and drags them, `apply`
//! writes the values through the same paths the knobs use (`Cx::set`, `WeditUi::set` with `watch` for the drag).
//!
//! A handle stands for one or two knobs: a point's x and y. Dragging solves the pointer's place back into the knob
//! values (`Handle::solve`), in the graph's own units (the value itself, or 0..127 over the knob's range for the
//! engine graphs, which draw `norm * 127`). Double-click gives its knobs their defaults.

use crate::theme;
use crate::wedit_ui::WeditUi;
use crate::widgets::{adsr_points, adsr_segs, op_env_points, op_env_segs, plot_at, plot_norm, time_of_seg, Cx, ADSR_F, OP_ENV_F};
use egui::{self, Color32, Id, Pos2, Rect, Response, Sense, Stroke, Vec2};
use wishmidi::wedit::WeditItem;

/// A knob a handle can move: a stock Overbridge id, or a dn2-wishes item.
#[derive(Debug, Clone, Copy, PartialEq)]
pub enum Knob {
    Stock(u16),
    Wish(WeditItem),
}

/// One knob as a handle's axis.
#[derive(Debug, Clone)]
pub struct Axis {
    pub knob: Knob,
    pub label: String,
    pub min: f32,
    pub max: f32,
    pub default: f32,
    /// The value now, in the knob's units.
    pub cur: f32,
    /// The value as the knob shows it.
    pub shown: String,
    pub writable: bool,
    /// The graph draws 0..127 over min..max (an engine graph) instead of the value itself.
    pub scaled: bool,
}

impl Axis {
    /// A stock knob: `None` when this machine has no such control.
    pub fn stock(cx: &Cx, id: u16, label: &str, scaled: bool) -> Option<Axis> {
        let i = cx.info(id)?;
        let cur = i.value.unwrap_or(i.default);
        Some(Axis { knob: Knob::Stock(id), label: label.to_string(), min: i.min, max: i.max, default: i.default, cur, shown: i.text(cur), writable: true, scaled })
    }

    /// The knob value for a graph value (clamped to the range).
    pub fn native(&self, g: f32) -> f32 {
        let v = if self.scaled { self.min + g / 127.0 * (self.max - self.min) } else { g };
        v.clamp(self.min, self.max)
    }

    /// The graph value of a knob value.
    pub fn graph(&self, v: f32) -> f32 {
        if self.scaled { (v - self.min) / (self.max - self.min).max(1.0) * 127.0 } else { v }
    }

    pub(crate) fn graph_now(&self) -> f32 {
        self.graph(self.cur)
    }
}

/// A point of a graph with the knobs it moves.
pub struct Handle {
    pub pos: Pos2,
    pub axes: [Option<Axis>; 2],
    /// The graph values (x's, y's) for a pointer place.
    solve: Box<dyn Fn(Pos2) -> [f32; 2]>,
    /// The handle sits at a place the graph's own scaling pins (the end of a release is always the right edge): a drag
    /// moves it by the pointer's steps, not to the pointer's place.
    relative: bool,
}

#[cfg(test)]
impl Handle {
    /// The graph values a drag to `p` asks for (before the knobs clamp them).
    pub(crate) fn solve(&self, p: Pos2) -> [f32; 2] {
        (self.solve)(p)
    }
}

/// A knob value the user asked for.
#[derive(Debug, Clone, PartialEq)]
pub struct Edit {
    pub knob: Knob,
    pub value: f32,
}

/// What the handles did this frame: the edits, and the responses of the handles that started, moved or ended a drag
/// (with whether one of its knobs is a dn2-wishes item: those report their drag to `WeditUi::watch`).
#[derive(Default)]
pub struct Outcome {
    pub edits: Vec<Edit>,
    pub drags: Vec<(bool, Response)>,
}

const HIT: f32 = 14.0;

fn tip_of(h: &Handle, usable: bool, ro_tip: &str) -> String {
    let text = h.axes.iter().flatten().map(|a| format!("{} {}", a.label, a.shown)).collect::<Vec<_>>().join(" · ");
    if usable { format!("{text}\ndrag: edit, double-click: default") } else { format!("{text}\n{ro_tip}") }
}

/// Draw, hit-test and drag the handles of the graph in the well `well`; `id` tells the graph apart from the others.
pub fn run(ui: &mut egui::Ui, id: Id, handles: &[Handle], color: Color32, ro_tip: &str) -> Outcome {
    let mut out = Outcome::default();
    let pointer = ui.input(|i| i.pointer.interact_pos());
    for (n, h) in handles.iter().enumerate() {
        let usable = h.axes.iter().flatten().all(|a| a.writable);
        let sense = if usable { Sense::click_and_drag() } else { Sense::hover() };
        let resp = ui.interact(Rect::from_center_size(h.pos, Vec2::splat(HIT)), id.with(n), sense);
        paint(ui, h.pos, color, usable, resp.hovered() || resp.dragged());
        let key = resp.id.with("grab");
        if resp.drag_started() {
            // egui reports the start once the pointer has moved: the grab is where it was pressed
            let off = ui.input(|i| i.pointer.press_origin()).map(|p| p - h.pos).unwrap_or_default();
            ui.data_mut(|d| d.insert_temp(key, off));
        }
        if usable && resp.dragged() {
            let off: Vec2 = ui.data(|d| d.get_temp(key)).unwrap_or_default();
            let target = if h.relative { Some(h.pos + resp.drag_delta()) } else { pointer.map(|p| p - off) };
            if let Some(t) = target {
                out.edits.extend(moved(h, (h.solve)(t)));
            }
        }
        if usable && resp.double_clicked() {
            out.edits.extend(h.axes.iter().flatten().filter(|a| (a.cur - a.default).abs() > 1e-3).map(|a| Edit { knob: a.knob, value: a.default }));
        }
        if resp.drag_started() || resp.dragged() || resp.drag_stopped() {
            out.drags.push((h.axes.iter().flatten().any(|a| matches!(a.knob, Knob::Wish(_))), resp.clone()));
        }
        resp.on_hover_text(tip_of(h, usable, ro_tip));
    }
    out
}

fn paint(ui: &egui::Ui, pos: Pos2, color: Color32, usable: bool, hot: bool) {
    let p = ui.painter();
    let color = if usable { color } else { theme::DIM };
    if hot && usable {
        p.circle_filled(pos, 6.0, color);
        p.circle_stroke(pos, 7.5, Stroke::new(1.5, theme::TEXT));
    } else {
        p.circle_stroke(pos, 4.5, Stroke::new(1.5, color));
    }
}

/// The edits for the graph values `g` a drag asks for: only knobs whose value really changes.
fn moved(h: &Handle, g: [f32; 2]) -> Vec<Edit> {
    h.axes.iter().zip(g).filter_map(|(a, g)| a.as_ref().map(|a| (a, a.native(g)))).filter(|(a, v)| (a.cur - v).abs() > 1.0 / 512.0).map(|(a, v)| Edit { knob: a.knob, value: v }).collect()
}

/// Write what the handles asked for: stock knobs through `Cx::set_late` (the track screen flushes them), dn2-wishes
/// items through `WeditUi::set` and the drags' start and end through `watch`.
pub fn apply(out: Outcome, cx: &Cx, mut w: Option<&mut WeditUi>) {
    if let Some(w) = w.as_deref_mut() {
        out.drags.iter().filter(|d| d.0).for_each(|d| w.watch(&d.1));
    }
    for e in out.edits {
        match (e.knob, w.as_deref_mut()) {
            (Knob::Stock(id), _) => cx.set_late(id, e.value),
            (Knob::Wish(item), Some(w)) => {
                w.set(cx.track, item, e.value);
            }
            (Knob::Wish(_), None) => {}
        }
    }
}

// ------------------------------------------------------------------------------------------------------- the maths

/// The graph's y at `x`, interpolated along its points (sorted by x).
pub fn sample(pts: &[(f32, f32)], x: f32) -> f32 {
    let Some(i) = pts.iter().position(|p| p.0 >= x) else { return pts.last().map_or(0.0, |p| p.1) };
    if i == 0 {
        return pts[0].1;
    }
    let (a, b) = (pts[i - 1], pts[i]);
    if b.0 - a.0 < 1e-6 { b.1 } else { a.1 + (b.1 - a.1) * (x - a.0) / (b.0 - a.0) }
}

/// The time value (0..127) segment `j` needs so that the point at its end stands at x `nx`, the other segments
/// staying as they are: the points are `cumulative segment / total`, so `s = x * after / (1 - x) - before`. The last
/// segment always ends at the right edge: there `nx` is read at the current scale, `s = (nx - start) * total`.
pub fn time_at(segs: &[f32], f: &[f32], j: usize, nx: f32) -> f32 {
    let before: f32 = segs[..j].iter().sum();
    let after: f32 = segs[j + 1..].iter().sum();
    if after <= 1e-6 {
        let total = before + segs[j];
        return time_of_seg(((nx - before / total) * total).max(0.0), f[j]);
    }
    let x = nx.clamp(0.0, 0.98);
    time_of_seg((x * after / (1.0 - x) - before).max(0.0), f[j])
}

fn axis_g(a: &Option<Axis>) -> f32 {
    a.as_ref().map_or(0.0, Axis::graph_now)
}

pub(crate) fn handle(pos: Pos2, axes: [Option<Axis>; 2], solve: impl Fn(Pos2) -> [f32; 2] + 'static) -> Handle {
    Handle { pos, axes, solve: Box::new(solve), relative: false }
}

/// A handle that moves by the pointer's steps (see `Handle::relative`).
fn stepping(mut h: Handle) -> Handle {
    h.relative = true;
    h
}

/// The knobs of an ADSR-shaped envelope graph; a knob the graph does not use is `None` (its value draws as 0).
#[derive(Default)]
pub struct EnvAxes {
    pub delay: Option<Axis>,
    pub atk: Option<Axis>,
    pub hold: Option<Axis>,
    pub dec: Option<Axis>,
    pub sus: Option<Axis>,
    pub rel: Option<Axis>,
}

/// The handles of `adsr_points`' graph in the well `r`: delay, attack, hold, decay (with the sustain level) and
/// release, at the ends of their segments.
pub fn adsr_handles(r: Rect, a: EnvAxes) -> Vec<Handle> {
    let g = [axis_g(&a.delay), axis_g(&a.atk), axis_g(&a.hold), axis_g(&a.dec), axis_g(&a.sus), axis_g(&a.rel)];
    let segs = adsr_segs(g[0], g[1], g[2], g[3], g[5]).to_vec();
    let pts = adsr_points(g[0], g[1], g[2], g[3], g[4], g[5]);
    let EnvAxes { delay, atk, hold, dec, sus, rel } = a;
    let mut out = Vec::new();
    for (k, x, y) in [(1, delay, None), (2, atk, None), (3, hold, None), (4, dec, sus), (6, rel, None)] {
        if x.is_none() {
            continue;
        }
        let j = k - 1;
        let segs = segs.clone();
        let has_y = y.is_some();
        let h = handle(plot_at(r, pts[k].0, pts[k].1), [x, y], move |p| {
            let (nx, ny) = plot_norm(r, p);
            [time_at(&segs, &ADSR_F, j, nx), if has_y { ny * 127.0 } else { 0.0 }]
        });
        out.push(if k == 6 { stepping(h) } else { h });
    }
    out
}

/// The handles of `op_env_points`' graph: delay, attack, and decay with the end level.
pub fn op_env_handles(r: Rect, delay: Option<Axis>, atk: Option<Axis>, dec: Option<Axis>, end: Option<Axis>) -> Vec<Handle> {
    let g = [axis_g(&delay), axis_g(&atk), axis_g(&dec), axis_g(&end)];
    let segs = op_env_segs(g[0], g[1], g[2]).to_vec();
    let pts = op_env_points(g[0], g[1], g[2], g[3]);
    let mut out = Vec::new();
    for (k, x, y) in [(1, delay, None), (2, atk, None), (3, dec, end)] {
        if x.is_none() {
            continue;
        }
        let j = k - 1;
        let segs = segs.clone();
        let has_y = y.is_some();
        out.push(handle(plot_at(r, pts[k].0, pts[k].1), [x, y], move |p| {
            let (nx, ny) = plot_norm(r, p);
            [time_at(&segs, &OP_ENV_F, j, nx), if has_y { ny * 127.0 } else { 0.0 }]
        }));
    }
    out
}

/// The handle of a low-pass response graph (`curve(freq, res)` = its points): the corner moves the cutoff along x and,
/// with a `res` knob, the height there the resonance.
pub fn corner_handle(r: Rect, freq: Axis, res: Option<Axis>, curve: impl Fn(f32, f32) -> Vec<(f32, f32)> + 'static) -> Handle {
    let (fv, rv) = (freq.graph_now(), axis_g(&res));
    let cx = crate::widgets::corner_x(fv);
    let pos = plot_at(r, cx, sample(&curve(fv, rv), cx));
    handle(pos, [Some(freq), res], move |p| {
        let (nx, ny) = plot_norm(r, p);
        let f = crate::widgets::freq_of_corner(nx);
        let at = crate::widgets::corner_x(f);
        let (y0, y1) = (sample(&curve(f, 0.0), at), sample(&curve(f, 127.0), at));
        let res = if (y1 - y0).abs() > 0.02 { ((ny - y0) / (y1 - y0)).clamp(0.0, 1.0) * 127.0 } else { rv };
        [f, res]
    })
}

/// The handles of a band graph (`pts` = `trapezoid_points`, possibly lifted): its left top corner moves BASE, its right
/// one the band's upper edge (WIDTH = edge - BASE).
pub fn band_handles(r: Rect, pts: &[(f32, f32)], base: Axis, width: Axis) -> Vec<Handle> {
    let (b, w) = (base.graph_now(), width.graph_now());
    let lo = (b / 127.0).clamp(0.0, 1.0);
    let hi = ((b + w.max(0.0)) / 127.0).clamp(lo, 1.0);
    let (left, right) = (pts[2], pts[3]);
    let (off_lo, off_hi) = (left.0 - lo, right.0 - hi);
    vec![
        handle(plot_at(r, left.0, left.1), [Some(base), None], move |p| [(plot_norm(r, p).0 - off_lo) * 127.0, 0.0]),
        handle(plot_at(r, right.0, right.1), [Some(width), None], move |p| [((plot_norm(r, p).0 - off_hi) * 127.0 - b).max(0.0), 0.0]),
    ]
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::widgets::{filter_points, trapezoid_points};

    fn axis(min: f32, max: f32, scaled: bool, cur: f32) -> Axis {
        Axis { knob: Knob::Stock(1), label: "X".into(), min, max, default: 0.0, cur, shown: String::new(), writable: true, scaled }
    }

    const R: Rect = Rect { min: Pos2::new(10.0, 20.0), max: Pos2::new(210.0, 80.0) };

    #[test]
    fn a_screen_point_and_its_graph_point_round_trip() {
        for (x, y) in [(0.0, 0.0), (0.3, 0.8), (1.0, 1.0)] {
            let (nx, ny) = plot_norm(R, plot_at(R, x, y));
            assert!((nx - x).abs() < 1e-4 && (ny - y).abs() < 1e-4);
        }
    }

    #[test]
    fn an_envelope_handle_dragged_to_where_it_stands_keeps_its_value_and_a_far_drag_clamps() {
        let a = EnvAxes { atk: Some(axis(0.0, 127.0, false, 30.0)), dec: Some(axis(0.0, 127.0, false, 50.0)), sus: Some(axis(0.0, 127.0, false, 80.0)), rel: Some(axis(0.0, 127.0, false, 20.0)), ..Default::default() };
        let hs = adsr_handles(R, a);
        assert_eq!(hs.len(), 3);
        let atk = (hs[0].solve)(hs[0].pos);
        assert!((atk[0] - 30.0).abs() < 0.5, "attack {}", atk[0]);
        let dec = (hs[1].solve)(hs[1].pos);
        assert!((dec[0] - 50.0).abs() < 0.5 && (dec[1] - 80.0).abs() < 0.5, "decay {dec:?}");
        let rel = (hs[2].solve)(hs[2].pos);
        assert!((rel[0] - 20.0).abs() < 0.5, "release {}", rel[0]);
        // far right: the longest time; far left: 0
        assert_eq!((hs[0].solve)(Pos2::new(900.0, 50.0))[0], 127.0);
        assert_eq!((hs[0].solve)(Pos2::new(-900.0, 50.0))[0], 0.0);
    }

    #[test]
    fn the_decay_point_moves_two_knobs_and_the_sustain_follows_the_height() {
        let a = EnvAxes { dec: Some(axis(0.0, 127.0, false, 50.0)), sus: Some(axis(0.0, 127.0, false, 80.0)), ..Default::default() };
        let hs = adsr_handles(R, a);
        let h = &hs[0];
        assert!(h.axes[0].is_some() && h.axes[1].is_some());
        let top = plot_at(R, 0.5, 1.0);
        let bottom = plot_at(R, 0.5, 0.0);
        assert!(((h.solve)(top)[1] - 127.0).abs() < 0.01 && (h.solve)(bottom)[1].abs() < 0.01);
        // a drag to a new place asks for both knobs
        let edits = moved(h, (h.solve)(plot_at(R, 0.6, 0.25)));
        assert_eq!(edits.len(), 2);
    }

    #[test]
    fn engine_graphs_scale_0_127_over_the_knobs_range() {
        let a = axis(10.0, 74.0, true, 42.0);
        assert!((a.graph_now() - 63.5).abs() < 0.01);
        assert_eq!(a.native(0.0), 10.0);
        assert_eq!(a.native(127.0), 74.0);
        assert_eq!(a.native(500.0), 74.0);
        assert!((a.native(a.graph_now()) - 42.0).abs() < 0.01);
    }

    #[test]
    fn the_filter_handle_sits_on_the_curve_and_solves_back_to_cutoff_and_resonance() {
        let curve = |f: f32, r: f32| filter_points(f, r);
        let h = corner_handle(R, axis(0.0, 127.0, false, 70.0), Some(axis(0.0, 127.0, false, 60.0)), curve);
        let pts = filter_points(70.0, 60.0);
        let (nx, ny) = plot_norm(R, h.pos);
        assert!((ny - sample(&pts, nx)).abs() < 1e-3, "on the curve");
        let g = (h.solve)(h.pos);
        assert!((g[0] - 70.0).abs() < 0.5 && (g[1] - 60.0).abs() < 2.0, "{g:?}");
        // higher up = more resonance, to the right = higher cutoff
        assert!((h.solve)(plot_at(R, nx, 1.0))[1] > g[1]);
        assert!((h.solve)(plot_at(R, nx + 0.1, ny))[0] > g[0]);
    }

    #[test]
    fn the_band_handles_move_base_and_the_upper_edge() {
        let pts = trapezoid_points(40.0, 30.0);
        let hs = band_handles(R, &pts, axis(0.0, 127.0, false, 40.0), axis(0.0, 127.0, false, 30.0));
        assert!(((hs[0].solve)(hs[0].pos)[0] - 40.0).abs() < 0.5);
        assert!(((hs[1].solve)(hs[1].pos)[0] - 30.0).abs() < 0.5);
        // the open band (width to the top): the right handle at the edge still reads the width
        let open = trapezoid_points(40.0, 127.0);
        let hs = band_handles(R, &open, axis(0.0, 127.0, false, 40.0), axis(0.0, 127.0, false, 127.0));
        assert!(((hs[1].solve)(plot_at(R, 0.5, 0.8))[0] - (0.5 * 127.0 - 40.0)).abs() < 0.5);
    }

    #[test]
    fn a_two_point_graph_samples_between_its_points() {
        let pts = [(0.0, 0.0), (1.0, 1.0)];
        assert!((sample(&pts, 0.25) - 0.25).abs() < 1e-6 && sample(&pts, 2.0) == 1.0);
    }
}
