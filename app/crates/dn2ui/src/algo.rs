// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! FM algorithm diagrams: which operator modulates which, the feedback operator, and the outputs.
//!
//! FM Tone (8 algorithms): read from the DN2 manual's algorithm pictures (OS 1.10D, appendix B.3) [R]. Modulation
//! flows top to bottom; a dotted output is direct, a solid one goes through the operator's envelope. Algorithm 5
//! draws a plain line between B1 and B2 whose direction the manual does not say: drawn without an arrow.
//! FM Drum (7 algorithms): read from the DN2's own ALGO picture, stock OS 1.12's FM Drum page 1 drawn in the
//! dn2-wishes emulator for every ALGO value (2026-12-17) [M]. In the picture A sits top left, B top right, C below;
//! a line leaves an operator at its bottom (its output) and enters at its top or side; a second square behind a
//! box's upper right corner marks feedback. Algorithms 2 and 7 mark both A and B (one FDBK knob: whether it feeds
//! both back is not measured). B's own line to the output in 5-7 matches the manual's voice diagram.

use crate::theme;
use crate::widgets::well;
use egui::{self, Align2, Color32, FontId, Pos2, Rect, Shape, Stroke, Vec2};

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Out {
    X,
    Y,
    Main,
}

/// How an output line leaves its operator.
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Route {
    /// Down from the bottom, then across to the output.
    Down,
    /// Across from the right side, then down to the output.
    Across,
    /// Down beside the operator's right side (past the operator below it), then across.
    Side,
}

pub struct Algo {
    /// Operator name, column, row.
    pub ops: &'static [(&'static str, f32, f32)],
    /// Modulator, carrier.
    pub mods: &'static [(&'static str, &'static str)],
    /// Lines whose direction is not known.
    pub links: &'static [(&'static str, &'static str)],
    /// The feedback operators; `true` = the loop on the right (FM Drum's picture), else on the left.
    pub feedback: &'static [(&'static str, bool)],
    /// Operator, output, route, through the envelope (solid) or direct (dotted).
    pub outs: &'static [(&'static str, Out, Route, bool)],
    /// Output columns.
    pub out_cols: &'static [(Out, f32)],
    /// What is not known about this algorithm, shown under it.
    pub note: Option<&'static str>,
}

const XY: &[(Out, f32)] = &[(Out::X, 0.0), (Out::Y, 1.0)];
const XY2: &[(Out, f32)] = &[(Out::X, 0.0), (Out::Y, 2.0)];
use Out::*;
use Route::*;

pub const FM_TONE: [Algo; 8] = [
    Algo {
        ops: &[("B2", 1.0, 0.0), ("A", 0.0, 1.0), ("B1", 1.0, 1.0), ("C", 0.0, 2.0)],
        mods: &[("A", "C"), ("B1", "C"), ("B2", "B1")],
        links: &[],
        feedback: &[("A", false)],
        outs: &[("C", X, Down, false), ("B1", Y, Down, false)],
        out_cols: XY,
        note: None,
    },
    Algo {
        ops: &[("A", 0.0, 1.0), ("B2", 1.0, 1.0), ("C", 0.0, 2.0), ("B1", 1.0, 2.0)],
        mods: &[("A", "C"), ("B2", "B1")],
        links: &[],
        feedback: &[("B2", false)],
        outs: &[("C", X, Down, false), ("B1", Y, Down, false)],
        out_cols: XY,
        note: None,
    },
    Algo {
        ops: &[("A", 1.0, 1.0), ("C", 0.0, 2.0), ("B2", 1.0, 2.0), ("B1", 2.0, 2.0)],
        mods: &[("A", "C"), ("A", "B2"), ("A", "B1")],
        links: &[],
        feedback: &[("A", false)],
        outs: &[("C", X, Down, false), ("B2", X, Down, false), ("B1", Y, Down, false)],
        out_cols: XY2,
        note: None,
    },
    Algo {
        ops: &[("B2", 0.0, 0.0), ("B1", 0.0, 1.0), ("A", 0.0, 2.0), ("C", 0.0, 3.0)],
        mods: &[("B2", "B1"), ("B1", "A"), ("A", "C")],
        links: &[],
        feedback: &[("B2", false)],
        outs: &[("C", X, Down, false), ("B1", Y, Across, false)],
        out_cols: XY,
        note: None,
    },
    Algo {
        ops: &[("B1", 0.0, 0.0), ("B2", 1.0, 0.0), ("A", 0.0, 1.0), ("C", 0.0, 2.0)],
        mods: &[("B1", "A"), ("B2", "A"), ("A", "C")],
        links: &[("B1", "B2")],
        feedback: &[("B1", false)],
        outs: &[("C", X, Down, false), ("A", Y, Across, false)],
        out_cols: XY,
        note: Some("B1-B2: direction unknown"),
    },
    Algo {
        ops: &[("A", 0.0, 1.0), ("B2", 1.0, 1.0), ("C", 0.0, 2.0), ("B1", 1.0, 2.0)],
        mods: &[("A", "C"), ("A", "B1"), ("B2", "C"), ("B2", "B1")],
        links: &[],
        feedback: &[("A", false)],
        outs: &[("C", X, Down, false), ("B1", Y, Down, false)],
        out_cols: XY,
        note: None,
    },
    Algo {
        ops: &[("A", 0.0, 1.0), ("B2", 1.0, 1.0), ("C", 0.0, 2.0), ("B1", 1.0, 2.0)],
        mods: &[("A", "C"), ("B2", "B1")],
        links: &[],
        feedback: &[("A", false)],
        outs: &[("C", X, Down, false), ("A", X, Side, true), ("B1", Y, Down, true), ("B2", Y, Side, true)],
        out_cols: XY,
        note: None,
    },
    Algo {
        ops: &[("A", 0.0, 1.0), ("C", 0.0, 2.0), ("B2", 1.0, 2.0), ("B1", 2.0, 2.0)],
        mods: &[("A", "C")],
        links: &[],
        feedback: &[("B1", false)],
        outs: &[("C", X, Down, false), ("B2", X, Down, true), ("B1", Y, Down, true)],
        out_cols: XY2,
        note: None,
    },
];

const DRUM_OPS: &[(&str, f32, f32)] = &[("A", 0.0, 0.0), ("B", 1.0, 0.0), ("C", 0.5, 1.0)];
const DRUM_OUT: &[(Out, f32)] = &[(Main, 0.5)];
/// A and B into C, C to the output (algorithms 1-3 add their own links and feedback).
const DRUM_AB_C: Algo = Algo {
    ops: DRUM_OPS,
    mods: &[("A", "C"), ("B", "C")],
    links: &[],
    feedback: &[("B", true)],
    outs: &[("C", Main, Down, true)],
    out_cols: DRUM_OUT,
    note: None,
};
/// Algorithms 5-7: A into C, B beside it straight to the output.
const DRUM_B_OUT: Algo = Algo {
    ops: &[("A", 0.0, 0.0), ("B", 1.0, 0.0), ("C", 0.0, 1.0)],
    mods: &[("A", "C")],
    outs: &[("C", Main, Down, true), ("B", Main, Down, true)],
    ..DRUM_AB_C
};

pub const FM_DRUM: [Algo; 7] = [
    DRUM_AB_C,
    Algo { feedback: &[("A", true), ("B", true)], ..DRUM_AB_C },
    Algo { mods: &[("B", "A"), ("A", "C"), ("B", "C")], ..DRUM_AB_C },
    // B above A, A beside C: a chain
    Algo {
        ops: &[("B", 0.0, 0.0), ("A", 0.0, 1.0), ("C", 1.0, 1.0)],
        mods: &[("B", "A"), ("A", "C")],
        out_cols: &[(Main, 1.0)],
        ..DRUM_AB_C
    },
    DRUM_B_OUT,
    Algo { feedback: &[("A", true)], ..DRUM_B_OUT },
    Algo { feedback: &[("A", true), ("B", true)], ..DRUM_B_OUT },
];

const BOX: Vec2 = Vec2::new(28.0, 19.0);

/// Where things sit in `r`: the operator boxes and the output row.
struct Layout {
    origin: Pos2,
    gx: f32,
    gy: f32,
    out_y: f32,
}

impl Layout {
    fn new(r: Rect, a: &Algo, note: bool) -> Layout {
        let cols = a.ops.iter().map(|o| o.1).chain(a.out_cols.iter().map(|o| o.1)).fold(0.0, f32::max);
        let top = a.ops.iter().map(|o| o.2).fold(f32::INFINITY, f32::min);
        let rows = a.ops.iter().map(|o| o.2).fold(0.0, f32::max) - top + 1.0;
        let note_h = if note { 12.0 } else { 0.0 };
        let room = r.height() - 22.0 - note_h;
        let gy = (room / (rows + 0.2)).min(30.0);
        let gx = ((r.width() - 30.0 - BOX.x) / cols.max(1.0)).min(44.0);
        // the drawing (feedback loop above, operators, the output row below) centred in the space above the note
        let height = 7.0 + (rows - 1.0) * gy + BOX.y / 2.0 + gy - 8.0 + 14.0;
        let y0 = r.min.y + ((r.height() - note_h - height) / 2.0).max(2.0) + 7.0 + BOX.y / 2.0;
        let origin = Pos2::new(r.center().x - cols * gx / 2.0, y0 - top * gy);
        Layout { origin, gx, gy, out_y: y0 + (rows - 1.0) * gy + gy - 8.0 }
    }

    fn op(&self, a: &Algo, name: &str) -> Option<Rect> {
        let (_, c, r) = a.ops.iter().find(|o| o.0 == name)?;
        Some(Rect::from_center_size(self.origin + Vec2::new(c * self.gx, r * self.gy), BOX))
    }

    fn out_x(&self, a: &Algo, o: Out) -> f32 {
        self.origin.x + a.out_cols.iter().find(|x| x.0 == o).map(|x| x.1).unwrap_or(0.0) * self.gx
    }
}

/// The points where the line between two boxes leaves the first and enters the second.
fn between(s: Rect, t: Rect) -> (Pos2, Pos2) {
    let d = t.center() - s.center();
    let (hw, hh) = (BOX.x / 2.0 + 1.0, BOX.y / 2.0 + 1.0);
    let f = (if d.x.abs() > 1e-3 { hw / d.x.abs() } else { f32::INFINITY }).min(if d.y.abs() > 1e-3 { hh / d.y.abs() } else { f32::INFINITY });
    (s.center() + d * f, t.center() - d * f)
}

fn arrow(p: &egui::Painter, from: Pos2, tip: Pos2, color: Color32) {
    let dir = (tip - from).normalized();
    let side = Vec2::new(-dir.y, dir.x) * 3.5;
    let base = tip - dir * 6.0;
    p.add(Shape::convex_polygon(vec![tip, base + side, base - side], color, Stroke::NONE));
}

fn feedback_loop(p: &egui::Painter, b: Rect, right: bool, stroke: Stroke) {
    let (edge, s) = if right { (b.max.x, -1.0) } else { (b.min.x, 1.0) };
    let pts = vec![
        Pos2::new(edge + 7.0 * s, b.min.y),
        Pos2::new(edge + 7.0 * s, b.min.y - 6.0),
        Pos2::new(edge - 6.0 * s, b.min.y - 6.0),
        Pos2::new(edge - 6.0 * s, b.min.y + 7.0),
        Pos2::new(edge, b.min.y + 7.0),
    ];
    p.add(Shape::line(pts, stroke));
}

fn out_line(p: &egui::Painter, pts: Vec<Pos2>, env: bool, color: Color32) {
    let stroke = Stroke::new(1.4, color);
    if env {
        p.add(Shape::line(pts, stroke));
    } else {
        p.extend(Shape::dashed_line(&pts, stroke, 2.5, 2.0));
    }
}

fn output(p: &egui::Painter, l: &Layout, a: &Algo, (op, o, route, env): (&str, Out, Route, bool), color: Color32) {
    let Some(b) = l.op(a, op) else { return };
    let x = l.out_x(a, o);
    let pts = match route {
        Down => vec![Pos2::new(b.center().x, b.max.y), Pos2::new(b.center().x, l.out_y), Pos2::new(x, l.out_y)],
        Across => vec![Pos2::new(b.max.x, b.center().y), Pos2::new(x, b.center().y), Pos2::new(x, l.out_y)],
        Side => {
            let sx = b.max.x + (l.gx - BOX.x) / 2.0;
            vec![Pos2::new(b.max.x, b.center().y), Pos2::new(sx, b.center().y), Pos2::new(sx, l.out_y), Pos2::new(x, l.out_y)]
        }
    };
    out_line(p, pts, env, color);
}

/// Draw algorithm `a` into the rectangle `r` of painter `p`.
pub fn draw(p: &egui::Painter, r: Rect, a: &Algo) {
    let l = Layout::new(r, a, a.note.is_some());
    let line = Stroke::new(1.4, theme::ACCENT);
    for (m, c) in a.mods {
        if let (Some(s), Some(t)) = (l.op(a, m), l.op(a, c)) {
            let (from, to) = between(s, t);
            p.line_segment([from, to], line);
            arrow(p, from, to, theme::ACCENT);
        }
    }
    for (x, y) in a.links {
        if let (Some(s), Some(t)) = (l.op(a, x), l.op(a, y)) {
            let (from, to) = between(s, t);
            p.line_segment([from, to], line);
        }
    }
    for o in a.outs {
        output(p, &l, a, *o, theme::ACCENT);
    }
    for (o, _) in a.out_cols {
        let label = match o {
            X => "X",
            Y => "Y",
            Main => "OUT",
        };
        p.text(Pos2::new(l.out_x(a, *o), l.out_y + 8.0), Align2::CENTER_CENTER, label, FontId::proportional(11.0), theme::DIM);
    }
    for (name, _, _) in a.ops {
        let Some(b) = l.op(a, name) else { continue };
        p.rect_filled(b, 3.0, theme::PANEL);
        p.rect_stroke(b, 3.0, Stroke::new(1.2, theme::ACCENT), egui::StrokeKind::Inside);
        p.text(b.center(), Align2::CENTER_CENTER, *name, FontId::proportional(12.0), theme::TEXT);
    }
    for (op, right) in a.feedback {
        if let Some(b) = l.op(a, op) {
            feedback_loop(p, b, *right, line);
        }
    }
    if let Some(n) = a.note {
        p.text(r.center_bottom() - Vec2::new(0.0, 7.0), Align2::CENTER_CENTER, n, FontId::proportional(10.0), theme::DIM);
    }
}

/// A well of `size` with algorithm `n` (0-based) of `table` drawn in it; out of range: the number only.
pub fn diagram(ui: &mut egui::Ui, size: Vec2, table: &[Algo], n: usize) {
    let (p, r) = well(ui, size);
    match table.get(n) {
        Some(a) => draw(&p, r, a),
        None => {
            p.text(r.center(), Align2::CENTER_CENTER, format!("algorithm {}", n + 1), FontId::proportional(11.0), theme::DIM);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn names(a: &Algo) -> Vec<&str> {
        a.ops.iter().map(|o| o.0).collect()
    }

    #[test]
    fn every_line_names_operators_of_its_algorithm() {
        for a in FM_TONE.iter().chain(FM_DRUM.iter()) {
            let ops = names(a);
            for (m, c) in a.mods.iter().chain(a.links.iter()) {
                assert!(ops.contains(m) && ops.contains(c), "{m} {c}");
            }
            for (o, out, _, _) in a.outs {
                assert!(ops.contains(o));
                assert!(a.out_cols.iter().any(|x| x.0 == *out));
            }
            for (f, _) in a.feedback {
                assert!(ops.contains(f));
            }
        }
    }

    #[test]
    fn fm_tone_algorithms_match_the_manual() {
        // every algorithm: four operators, A modulates C, C goes to X directly
        for a in &FM_TONE {
            assert_eq!(names(a).len(), 4);
            assert!(a.mods.contains(&("A", "C")));
            assert!(a.outs.contains(&("C", X, Down, false)));
        }
        assert_eq!(FM_TONE[3].mods, &[("B2", "B1"), ("B1", "A"), ("A", "C")]);
        let fb: Vec<&str> = FM_TONE.iter().map(|a| a.feedback[0].0).collect();
        assert_eq!(fb, ["A", "B2", "A", "B2", "B1", "A", "A", "B1"]);
        // algorithms 7 and 8 send operators through their envelopes (solid lines)
        assert!(FM_TONE[6].outs.iter().filter(|o| o.3).count() == 3);
        assert!(FM_TONE[7].outs.iter().filter(|o| o.3).count() == 2);
    }

    #[test]
    fn fm_drum_algorithms_match_the_dn2_pictures() {
        // stock 1.12's ALGO picture for each value (emulator, 2026-12-17)
        let mods: Vec<&[(&str, &str)]> = FM_DRUM.iter().map(|a| a.mods).collect();
        assert_eq!(mods[0], &[("A", "C"), ("B", "C")]);
        assert_eq!(mods[1], mods[0]);
        assert_eq!(mods[2], &[("B", "A"), ("A", "C"), ("B", "C")]);
        assert_eq!(mods[3], &[("B", "A"), ("A", "C")]);
        assert!(mods[4..].iter().all(|m| *m == [("A", "C")]));
        let fb: Vec<Vec<&str>> = FM_DRUM.iter().map(|a| a.feedback.iter().map(|f| f.0).collect()).collect();
        assert_eq!(fb, [vec!["B"], vec!["A", "B"], vec!["B"], vec!["B"], vec!["B"], vec!["A"], vec!["A", "B"]]);
        // C always reaches the output; B too in 5-7 (the manual's voice diagram says the same)
        for (i, a) in FM_DRUM.iter().enumerate() {
            assert!(a.outs.iter().any(|o| o.0 == "C"));
            assert_eq!(a.outs.iter().any(|o| o.0 == "B"), i >= 4, "{i}");
            assert!(a.note.is_none() && a.feedback.iter().all(|f| f.1));
        }
    }

    #[test]
    fn the_layout_keeps_every_box_inside_the_well() {
        let tone = Rect::from_min_size(Pos2::ZERO, Vec2::new(188.0, 160.0));
        let drum = Rect::from_min_size(Pos2::ZERO, Vec2::new(112.0, 100.0));
        for (r, a) in FM_TONE.iter().map(|a| (tone, a)).chain(FM_DRUM.iter().map(|a| (drum, a))) {
            let l = Layout::new(r, a, a.note.is_some());
            for (n, _, _) in a.ops {
                let b = l.op(a, n).unwrap();
                assert!(r.contains_rect(b), "{n} {b:?}");
            }
            assert!(l.out_y + 12.0 <= r.max.y);
        }
    }
}
