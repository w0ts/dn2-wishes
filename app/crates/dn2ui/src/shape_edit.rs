// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Click-and-drag editing on the shape pictures: the LFO's wave (horizontal = Speed, vertical = Depth, the dot at the
//! start of the wave = Phase) and the engines' oscillator pictures (a drag moves the one or two knobs the picture is
//! drawn from). Nothing here writes by itself: the LFO picture returns the values it asks for, the engine pictures go
//! through `Cx::set`, the same path as the knobs.

use crate::theme;
use crate::widgets::{polyline, Cx};
use egui::{self, Align2, Color32, FontId, Pos2, Rect, Response, Sense, Stroke, Vec2};

/// How close to the phase dot a press has to start to grab it.
const HANDLE_R: f32 = 10.0;
/// Cycles across the picture at the highest Speed (one at the lowest).
const MAX_CYCLES: f32 = 6.0;
const SAMPLES: usize = 240;

/// The LFO shape `wave` at `t` (0..1 of one cycle), 0..1.
pub fn lfo_at(wave: usize, t: f32) -> f32 {
    match wave {
        0 => 1.0 - (2.0 * t - 1.0).abs(),
        1 => 0.5 + 0.5 * (std::f32::consts::TAU * t).sin(),
        2 => {
            if t < 0.5 {
                1.0
            } else {
                0.0
            }
        }
        3 => 1.0 - t,
        4 => (-4.0 * t).exp(),
        5 => t,
        _ => [0.2, 0.9, 0.4, 0.7, 0.1, 0.8, 0.5, 0.3][((t * 7.99) as usize).min(7)],
    }
}

/// A value with its range: what a drag starts from and where it stops.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Ax {
    pub min: f32,
    pub max: f32,
    pub val: f32,
}

impl Ax {
    /// 0..1 over the range.
    pub fn unit(&self) -> f32 {
        ((self.val - self.min) / (self.max - self.min).max(1.0)).clamp(0.0, 1.0)
    }

    /// -1..1 around the middle of the range (a stored 0..127 with 64 = none).
    pub fn signed(&self) -> f32 {
        let mid = (self.min + self.max + 1.0) / 2.0;
        let side = if self.val < mid { mid - self.min } else { self.max - mid };
        ((self.val - mid) / side.max(1.0)).clamp(-1.0, 1.0)
    }
}

/// The new value after a drag of `delta` points over a picture `extent` points wide (or high): the whole picture is
/// the whole range. Whole steps, held inside the range.
pub fn shift(start: f32, delta: f32, extent: f32, min: f32, max: f32) -> f32 {
    (start + delta / extent.max(1.0) * (max - min)).clamp(min, max).round()
}

/// The LFO wave as the picture draws it: more cycles for a higher `speed` (0..1), the swing from `depth` (-1..1,
/// negative upside down), the start moved on by `phase` (0..1 of a cycle). y is 0..1.
pub fn lfo_points(wave: usize, speed: f32, depth: f32, phase: f32, n: usize) -> Vec<(f32, f32)> {
    let cycles = 1.0 + (MAX_CYCLES - 1.0) * speed.clamp(0.0, 1.0);
    (0..=n)
        .map(|k| {
            let x = k as f32 / n as f32;
            let t = (x * cycles + phase).fract();
            (x, 0.5 + depth * (lfo_at(wave, t) - 0.5))
        })
        .collect()
}

/// What a press on the LFO picture grabs.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Grab {
    /// The wave: sideways is Speed, up and down is Depth.
    Wave,
    /// The dot at its start: sideways is Phase.
    Phase,
}

pub fn grab_at(origin: Pos2, handle: Pos2) -> Grab {
    if origin.distance(handle) <= HANDLE_R {
        Grab::Phase
    } else {
        Grab::Wave
    }
}

/// The three values the LFO picture is drawn from, and whether a drag may change them.
pub struct LfoPic<'a> {
    pub wave: usize,
    pub speed: Ax,
    pub depth: Ax,
    pub phase: Ax,
    pub editable: bool,
    /// The hover text when it cannot be edited.
    pub ro_tip: &'a str,
    /// The LFO's colour (its OUT jack's, its arcs').
    pub color: egui::Color32,
}

/// The values a drag asks for this frame (none when unchanged).
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct LfoEdit {
    pub speed: Option<f32>,
    pub depth: Option<f32>,
    pub phase: Option<f32>,
}

/// The new values for a drag grabbing `grab` that has moved `delta` from where it started (`start`: speed, depth,
/// phase then), on a picture of `size`; only what differs from `now` is asked for.
pub fn lfo_drag(pic: &LfoPic, grab: Grab, start: [f32; 3], delta: Vec2, size: Vec2) -> LfoEdit {
    let ask = |ax: &Ax, from: f32, d: f32, extent: f32| Some(shift(from, d, extent, ax.min, ax.max)).filter(|v| *v != ax.val.round());
    match grab {
        Grab::Wave => LfoEdit { speed: ask(&pic.speed, start[0], delta.x, size.x), depth: ask(&pic.depth, start[1], -delta.y, size.y), phase: None },
        Grab::Phase => LfoEdit { speed: None, depth: None, phase: ask(&pic.phase, start[2], delta.x, size.x) },
    }
}

fn signed_text(ax: &Ax, v: f32) -> String {
    format!("{:+.0}", v - ((ax.min + ax.max + 1.0) / 2.0).floor())
}

/// A small label inside the picture, near the pointer, while a drag runs.
fn drag_label(p: &egui::Painter, rect: Rect, at: Pos2, text: &str) {
    let galley = p.layout_no_wrap(text.to_string(), FontId::proportional(10.5), theme::TEXT);
    let size = galley.size() + Vec2::new(8.0, 4.0);
    let min = Pos2::new((at.x + 10.0).min(rect.max.x - size.x), (at.y - size.y - 4.0).max(rect.min.y)).max(rect.min);
    let r = Rect::from_min_size(min, size);
    p.rect_filled(r, 3.0, Color32::from_black_alpha(200));
    p.galley(r.min + Vec2::new(4.0, 2.0), galley, theme::TEXT);
}

/// The LFO's shape as one picture that can be dragged. Returns its response and the values the drag asks for.
pub fn lfo_picture(ui: &mut egui::Ui, size: Vec2, pic: &LfoPic) -> (Response, LfoEdit) {
    let sense = if pic.editable { Sense::click_and_drag() } else { Sense::hover() };
    let (rect, resp) = ui.allocate_exact_size(size, sense);
    let p = ui.painter_at(rect);
    let active = resp.hovered() || resp.dragged();
    p.rect_filled(rect, 4.0, theme::WELL);
    if active && pic.editable {
        p.rect_stroke(rect, 4.0, Stroke::new(1.0, pic.color), egui::StrokeKind::Inside);
    }
    let plot = rect.shrink2(Vec2::new(4.0, 6.0));
    // the shape at full depth, dim, behind the one the depth makes: a depth of 0 still shows the shape
    let full = lfo_points(pic.wave, pic.speed.unit(), 1.0, pic.phase.unit(), SAMPLES);
    polyline(&p, plot, &full, pic.color.gamma_multiply(0.28), false);
    let pts = lfo_points(pic.wave, pic.speed.unit(), pic.depth.signed(), pic.phase.unit(), SAMPLES);
    polyline(&p, plot, &pts, pic.color, false);
    let inner = plot.shrink(6.0);
    let handle = Pos2::new(inner.min.x, inner.max.y - inner.height() * pts[0].1.clamp(0.0, 1.0));
    if pic.editable {
        p.circle_filled(handle, 3.5, pic.color);
        p.circle_stroke(handle, 5.5, Stroke::new(1.0, pic.color.gamma_multiply(0.6)));
    }
    let name = crate::format::tables::WAVES.get(pic.wave).copied().unwrap_or("?");
    p.text(rect.right_bottom() - Vec2::new(4.0, 3.0), Align2::RIGHT_BOTTOM, name, FontId::proportional(9.5), if active { theme::TEXT } else { theme::DIM });
    let edit = if pic.editable { drag_lfo(ui, &resp, &p, rect, pic, handle) } else { LfoEdit::default() };
    let tip = if pic.editable { format!("Waveform {name}: click to change\ndrag sideways: Speed, up / down: Depth, the dot: Phase") } else { format!("Waveform {name}  {}", pic.ro_tip) };
    (resp.on_hover_text(tip), edit)
}

fn drag_lfo(ui: &egui::Ui, resp: &Response, p: &egui::Painter, rect: Rect, pic: &LfoPic, handle: Pos2) -> LfoEdit {
    let origin = ui.input(|i| i.pointer.press_origin());
    if resp.drag_started() {
        let grab = grab_at(origin.unwrap_or(handle), handle);
        ui.data_mut(|d| d.insert_temp(resp.id, (grab, [pic.speed.val, pic.depth.val, pic.phase.val])));
    }
    let (Some(origin), Some(now)) = (origin, resp.interact_pointer_pos()) else { return LfoEdit::default() };
    let Some((grab, start)) = ui.data(|d| d.get_temp::<(Grab, [f32; 3])>(resp.id)).filter(|_| resp.dragged()) else { return LfoEdit::default() };
    let edit = lfo_drag(pic, grab, start, now - origin, rect.size());
    let text = match grab {
        Grab::Wave => format!("Speed {:.0}  Depth {}", edit.speed.unwrap_or(pic.speed.val), signed_text(&pic.depth, edit.depth.unwrap_or(pic.depth.val))),
        Grab::Phase => format!("Phase {:.0}", edit.phase.unwrap_or(pic.phase.val)),
    };
    drag_label(p, rect, now, &text);
    edit
}

// ------------------------------------------------------------------------------------------------ engine pictures

/// The knobs an engine picture is drawn from: a drag sideways moves `x`, up and down moves `y`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pull {
    pub x: Option<u16>,
    pub y: Option<u16>,
}

/// An engine picture and, when it has a `pull`, its drag. `draw` paints the well as it always did.
pub fn draw_pulled(ui: &mut egui::Ui, cx: &mut Cx, size: Vec2, draw: fn(&mut egui::Ui, &Cx, Vec2), pull: Option<Pull>) {
    let Some(pull) = pull else { return draw(ui, cx, size) };
    let rect = ui.scope(|ui| draw(ui, cx, size)).response.rect;
    pull_on(ui, cx, rect, pull);
}

fn axis(cx: &Cx, id: Option<u16>) -> Option<(u16, crate::widgets::Info)> {
    let id = id?;
    cx.info(id).filter(|i| i.max - i.min >= 1.0).map(|i| (id, i))
}

/// The drag over a picture's `rect`: each axis moves its knob from where the press found it.
fn pull_on(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, pull: Pull) {
    let (x, y) = (axis(cx, pull.x), axis(cx, pull.y));
    if x.is_none() && y.is_none() {
        return;
    }
    let id = ui.scope_id().with(("pull", rect.min.x as i32, rect.min.y as i32));
    let resp = ui.interact(rect, id, Sense::drag());
    let tip = [x.as_ref().map(|(_, i)| format!("sideways: {}", i.name)), y.as_ref().map(|(_, i)| format!("up / down: {}", i.name))];
    let tip: Vec<String> = tip.into_iter().flatten().collect();
    let resp = resp.on_hover_text(format!("Drag to edit  ({})", tip.join(", ")));
    if resp.hovered() || resp.dragged() {
        ui.output_mut(|o| o.cursor_icon = egui::CursorIcon::Grab);
    }
    if resp.drag_started() {
        let start = [x.as_ref().map_or(0.0, |(_, i)| i.value.unwrap_or(i.default)), y.as_ref().map_or(0.0, |(_, i)| i.value.unwrap_or(i.default))];
        ui.data_mut(|d| d.insert_temp(id, start));
    }
    let origin = ui.input(|i| i.pointer.press_origin());
    let (Some(origin), Some(now)) = (origin, resp.interact_pointer_pos()) else { return };
    let Some(start) = ui.data(|d| d.get_temp::<[f32; 2]>(id)).filter(|_| resp.dragged()) else { return };
    let delta = now - origin;
    let mut label = Vec::new();
    for (ax, from, d, extent) in [(&x, start[0], delta.x, rect.width()), (&y, start[1], -delta.y, rect.height())] {
        let Some((cid, info)) = ax else { continue };
        let v = shift(from, d, extent, info.min, info.max);
        if v != info.value.unwrap_or(info.default).round() {
            cx.set(*cid, v);
        }
        label.push(format!("{} {}", info.short, info.text(v)));
    }
    drag_label(&ui.painter_at(rect), rect, now, &label.join("  "));
}

#[cfg(test)]
mod tests {
    use super::*;

    const AX: Ax = Ax { min: 0.0, max: 127.0, val: 64.0 };

    #[test]
    fn a_drag_over_the_whole_picture_is_the_whole_range() {
        assert_eq!(shift(0.0, 100.0, 100.0, 0.0, 127.0), 127.0);
        assert_eq!(shift(10.0, 50.0, 100.0, 0.0, 127.0), 74.0);
    }

    #[test]
    fn a_drag_stops_at_the_ends_of_the_range() {
        assert_eq!(shift(100.0, 500.0, 100.0, 0.0, 127.0), 127.0);
        assert_eq!(shift(20.0, -500.0, 100.0, 0.0, 127.0), 0.0);
        assert_eq!(shift(5.0, 3.0, 0.0, 0.0, 127.0), 127.0);
    }

    #[test]
    fn depth_is_signed_around_64() {
        assert_eq!(Ax { val: 64.0, ..AX }.signed(), 0.0);
        assert_eq!(Ax { val: 127.0, ..AX }.signed(), 1.0);
        assert_eq!(Ax { val: 0.0, ..AX }.signed(), -1.0);
        assert_eq!(signed_text(&AX, 70.0), "+6");
        assert_eq!(signed_text(&AX, 60.0), "-4");
    }

    fn pic(editable: bool) -> LfoPic<'static> {
        LfoPic { wave: 1, speed: Ax { val: 20.0, ..AX }, depth: AX, phase: Ax { val: 0.0, ..AX }, editable, ro_tip: "", color: theme::MODC }
    }

    #[test]
    fn dragging_the_wave_sideways_moves_speed_and_up_moves_depth() {
        let size = Vec2::new(100.0, 40.0);
        let e = lfo_drag(&pic(true), Grab::Wave, [20.0, 64.0, 0.0], Vec2::new(50.0, 0.0), size);
        assert_eq!(e, LfoEdit { speed: Some(84.0), depth: None, phase: None });
        let e = lfo_drag(&pic(true), Grab::Wave, [20.0, 64.0, 0.0], Vec2::new(0.0, -20.0), size);
        assert_eq!(e.depth, Some(127.0));
        assert_eq!(e.speed, None);
        let e = lfo_drag(&pic(true), Grab::Wave, [20.0, 64.0, 0.0], Vec2::new(0.0, 80.0), size);
        assert_eq!(e.depth, Some(0.0));
    }

    #[test]
    fn dragging_the_dot_moves_phase_only() {
        let e = lfo_drag(&pic(true), Grab::Phase, [20.0, 64.0, 0.0], Vec2::new(25.0, 30.0), Vec2::new(100.0, 40.0));
        assert_eq!(e, LfoEdit { speed: None, depth: None, phase: Some(32.0) });
    }

    #[test]
    fn a_press_near_the_start_grabs_the_dot() {
        let h = Pos2::new(10.0, 20.0);
        assert_eq!(grab_at(Pos2::new(14.0, 24.0), h), Grab::Phase);
        assert_eq!(grab_at(Pos2::new(60.0, 20.0), h), Grab::Wave);
    }

    fn crossings(pts: &[(f32, f32)]) -> usize {
        pts.windows(2).filter(|w| (w[0].1 - 0.5) * (w[1].1 - 0.5) < 0.0).count()
    }

    #[test]
    fn the_picture_follows_speed_depth_and_phase() {
        let slow = lfo_points(1, 0.0, 1.0, 0.0, SAMPLES);
        let fast = lfo_points(1, 1.0, 1.0, 0.0, SAMPLES);
        assert!(crossings(&fast) > crossings(&slow) * 3);
        let flat = lfo_points(1, 0.5, 0.0, 0.0, SAMPLES);
        assert!(flat.iter().all(|p| (p.1 - 0.5).abs() < 1e-6));
        let up = lfo_points(1, 0.0, 1.0, 0.0, SAMPLES);
        let down = lfo_points(1, 0.0, -1.0, 0.0, SAMPLES);
        assert!((up[SAMPLES / 4].1 + down[SAMPLES / 4].1 - 1.0).abs() < 1e-4);
        // a quarter cycle of phase starts a sine at its top
        let late = lfo_points(1, 0.0, 1.0, 0.25, SAMPLES);
        assert!((late[0].1 - 1.0).abs() < 1e-4 && (up[0].1 - 0.5).abs() < 1e-4);
    }
}
