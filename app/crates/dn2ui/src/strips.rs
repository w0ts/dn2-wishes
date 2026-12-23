// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The channel strips under the top bar: the 16 tracks, the three FX returns and MASTER.
//! Each strip: name (a click selects the track), a stereo peak meter, the level fader and its value.
//! - Tracks: four buttons. On the DN2 (live control, `livectl`): SEQ, the sequencer's own track mute; CUE, the
//!   DN2's cue (one track at a time). In the app's mix only (`obaudio::mix`, this Mac): M (mute) and S (solo).
//! - Track and return levels go through `widgets::vbar`, the MIXER tab's own write path (track level: class 0f;
//!   returns: class 09).
//! - MASTER: the app's own output level (the Mac only; the pattern volume stays in the MIXER tab), and the DN2's
//!   CUE VOL and CUE MIX (76 CUE SET with the cued track kept).

use crate::knob::fit;
use crate::meter::{self, MeterBank};
use crate::model::Model;
use crate::strip_ctl::{self, CUE};
use crate::theme;
use crate::view::{FxKind, Sel};
use crate::widgets::{vbar, Cx};
use egui::{self, Align2, Color32, FontId, Pos2, Rect, Sense, Stroke, Vec2};
use obclient::send::ID_TRACK_LEVEL;

/// One track strip's height. The tracks sit in two rows, 1-8 over 9-16 (the User, 2026-12-17); the returns and
/// MASTER span both rows.
pub const STRIP_H: f32 = 150.0;
/// The whole strip area: two rows and the gap between them.
pub const ROWS_H: f32 = 2.0 * STRIP_H + GAP;
/// A track strip in compact mode: its head only (the User, 2026-12-20: "remove the vu meters/faders and
/// mute/solo/seq for the 16 track buttons. and the send and master shrink in height").
pub const COMPACT_H: f32 = HEAD_H + 4.0;
pub const COMPACT_ROWS_H: f32 = 2.0 * COMPACT_H + GAP;

/// The strips' height, both rows.
pub fn rows_h(compact: bool) -> f32 {
    if compact { COMPACT_ROWS_H } else { ROWS_H }
}
const GAP: f32 = 4.0;
const GROUP_GAP: f32 = 8.0;
const PAD: f32 = 5.0;
const HEAD_H: f32 = 36.0;
const BTN_H: f32 = 16.0;
const ROW_GAP: f32 = 2.0;
const VAL_H: f32 = 12.0;
const FADER_W: f32 = 16.0;
const MIN_W: f32 = 34.0;
const MAX_W: f32 = 110.0;
/// Under this inner half-width the DN2 buttons say SQ / CU.
const LONG_LABELS: f32 = 19.0;
/// Columns across: 8 tracks, the input, 3 returns, MASTER.
const COLS: usize = 13;
/// Columns that are narrow (the User, 2026-12-17: "return track buttons can be narrower"): the input and the 3 returns.
const NARROW_COLS: usize = 4;
/// A narrow column's width as a share of a track strip's.
const NARROW_FRAC: f32 = 0.65;

/// Return levels (kit-wide, class 09), as the MIXER tab writes them.
const ID_DELAY: u16 = 0x7f;
const ID_REVERB: u16 = 0x89;
const ID_CHORUS: u16 = 0x75;

const TIP_SEQ: &str = "SEQ: the DN2's own sequencer mute of this track ([FUNC] + [TRIG]), over live control (REMOTE CONTROL ON)";
const TIP_CUE: &str = "CUE on the DN2 (one track at a time): the track off the main bus, to the USB cue pair. The DN2 keeps it only while its USB mode is USB CUE";
const TIP_M: &str = "M: mute in the app's mix (this Mac only; the DN2 untouched)";
const TIP_S: &str = "S: solo in the app's mix (this Mac only): only soloed tracks heard, M wins over S";
const TIP_VOL: &str = "CUE VOL on the DN2 (0..127): the USB out volume, knob B of its cue screen.";
const TIP_MIX: &str = "CUE MIX on the DN2: MAIN (left) .. CUE (right); 0 main alone, 127 the cue alone, both full at the centre.";

/// The app-only mute / solo of the 16 tracks (the app's mix).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct MuteSolo {
    pub mute: [bool; 16],
    pub solo: [bool; 16],
}

/// The DN2's side as the strips show it (`livectl::LiveView`, plus a cue knob being dragged).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Dn2Side {
    /// Sequencer mute mask; `None` = not read yet.
    pub seq_mute: Option<u16>,
    pub cue_track: Option<u8>,
    pub cue_vol: Option<u8>,
    pub cue_mix: Option<u8>,
}

/// What the strips need besides the model.
pub struct StripState<'a> {
    /// `None` while the monitor (the audio) is off.
    pub bank: Option<&'a MeterBank>,
    pub ms: &'a MuteSolo,
    pub dn2: Dn2Side,
    /// MASTER's fader position, 0..1 (`obaudio::mix::master_gain`).
    pub master: f32,
    /// Track strips as heads only, the tall strips as tall as both.
    pub compact: bool,
}

/// What the strips did this frame.
#[derive(Debug, Default)]
pub struct StripOut {
    pub select: Option<Sel>,
    /// Level edits (track, id, wire value), like the MIXER tab's.
    pub edits: Vec<(u8, u16, u16)>,
    /// An M / S click: (track, mute, solo) as they are after the click (the app's mix).
    pub toggle: Option<(u8, bool, bool)>,
    /// A SEQ click: (track, sequencer-muted as wanted).
    pub seq: Option<(u8, bool)>,
    /// A CUE click: the track to cue, or `None` to end the cue.
    pub cue: Option<Option<u8>>,
    /// MASTER's new position.
    pub master: Option<f32>,
    /// CUE VOL or CUE MIX moved: (vol, mix) as wanted now.
    pub cue_levels: Option<(u8, u8)>,
}

/// A track strip's width for the room there is: 13 columns (8 tracks, the input, 3 returns, MASTER) and the gaps; the
/// input and the returns take `NARROW_FRAC` of a track's width (never under `MIN_W`, see `narrow_w`), MASTER a full one.
pub fn strip_w(avail: f32) -> f32 {
    let gaps = (COLS as f32 + 1.0) * GAP + 2.0 * GROUP_GAP;
    let full = (COLS - NARROW_COLS) as f32;
    let share = full + NARROW_COLS as f32 * NARROW_FRAC;
    let w = (avail - gaps) / share;
    // the narrow columns would fall under the minimum: they keep it and the tracks take what is left
    let w = if w * NARROW_FRAC < MIN_W { (avail - gaps - NARROW_COLS as f32 * MIN_W) / full } else { w };
    w.clamp(MIN_W, MAX_W)
}

/// Width of the input and return strips for a track strip of width `w`.
pub fn narrow_w(w: f32) -> f32 {
    (w * NARROW_FRAC).max(MIN_W).min(w)
}

/// Where the parts of one strip sit inside its cell. Tracks: `rows[0]` = SEQ | CUE, `rows[1]` = M | S. MASTER:
/// `rows[0]` whole = CUE VOL, `rows[1]` whole = CUE MIX.
#[derive(Debug, Clone, Copy)]
pub struct Layout {
    pub bars: [Rect; 2],
    pub clips: [Rect; 2],
    pub fader: Rect,
    pub value: Rect,
    pub rows: [Rect; 2],
    pub seq: Rect,
    pub cue: Rect,
    pub mute: Rect,
    pub solo: Rect,
}

pub fn layout(cell: Rect) -> Layout {
    let inner_l = cell.left() + PAD;
    let inner_r = cell.right() - PAD;
    let row1_y = cell.bottom() - PAD - BTN_H;
    let row0_y = row1_y - ROW_GAP - BTN_H;
    let val_y = row0_y - 3.0 - VAL_H;
    let body_top = cell.top() + HEAD_H + 6.0;
    let body_bot = val_y - 4.0;
    let fader = Rect::from_min_max(Pos2::new(inner_r - FADER_W, body_top), Pos2::new(inner_r, body_bot));
    let meter_room = (fader.left() - 4.0 - inner_l).max(8.0);
    let bar_w = ((meter_room - 2.0) / 2.0).clamp(3.0, 12.0);
    let x0 = inner_l + (meter_room - (2.0 * bar_w + 2.0)).max(0.0) / 2.0;
    let bar = |i: usize| {
        let x = x0 + i as f32 * (bar_w + 2.0);
        Rect::from_min_max(Pos2::new(x, body_top), Pos2::new(x + bar_w, body_bot))
    };
    let clip = |b: Rect| Rect::from_min_max(Pos2::new(b.left(), b.top() - 5.0), Pos2::new(b.right(), b.top() - 2.0));
    let bars = [bar(0), bar(1)];
    let row = |y: f32| Rect::from_min_size(Pos2::new(inner_l, y), Vec2::new(inner_r - inner_l, BTN_H));
    let rows = [row(row0_y), row(row1_y)];
    let half = (inner_r - inner_l - 2.0) / 2.0;
    let left = |r: Rect| Rect::from_min_size(r.min, Vec2::new(half, BTN_H));
    let right = |r: Rect| Rect::from_min_size(Pos2::new(r.left() + half + 2.0, r.top()), Vec2::new(half, BTN_H));
    Layout {
        bars,
        clips: [clip(bars[0]), clip(bars[1])],
        fader,
        value: Rect::from_min_max(Pos2::new(inner_l, val_y), Pos2::new(inner_r, val_y + VAL_H)),
        rows,
        seq: left(rows[0]),
        cue: right(rows[0]),
        mute: left(rows[1]),
        solo: right(rows[1]),
    }
}

/// An input / return / MASTER strip in compact mode: the meters and the fader from under the head to the value line at
/// the bottom (no CUE rows: `rows` are empty, at the bottom).
const COMPACT_TOP: f32 = 22.0;

pub fn compact_layout(cell: Rect) -> Layout {
    let l = layout(cell);
    let val_y = cell.bottom() - PAD - VAL_H;
    // under the title line only: compact strips have no sub line
    let (top, bot) = (cell.top() + COMPACT_TOP, val_y - 3.0);
    let tall = |r: Rect| Rect::from_min_max(Pos2::new(r.left(), top), Pos2::new(r.right(), bot.max(top + 8.0)));
    let bars = [tall(l.bars[0]), tall(l.bars[1])];
    // the clip mark beside the head's sub line would hide it: on the bar's top edge instead
    let clip = |b: Rect| Rect::from_min_max(b.left_top(), Pos2::new(b.right(), b.top() + 2.0));
    let none = Rect::from_min_size(Pos2::new(cell.left(), cell.bottom()), Vec2::ZERO);
    Layout { bars, clips: [clip(bars[0]), clip(bars[1])], fader: tall(l.fader), value: Rect::from_min_max(Pos2::new(l.value.left(), val_y), Pos2::new(l.value.right(), val_y + VAL_H)), rows: [none, none], seq: none, cue: none, mute: none, solo: none }
}

/// A track strip's parts: the buttons in one column on the right (SEQ, M, S, then CUE when shown), so the meter and
/// the fader run the strip's whole height down to the value (the User, 2026-12-17: "put the mute/solo/seq in one
/// column. it will allow to make the meter and fader taller"). `rows` = the SEQ and M cells (unused on tracks).
pub fn track_layout(cell: Rect) -> Layout {
    let inner_l = cell.left() + PAD;
    let inner_r = cell.right() - PAD;
    let inner = inner_r - inner_l;
    let btn_w = (inner * 0.33).clamp(14.0, 28.0);
    let fader_w = (inner * 0.2).clamp(8.0, FADER_W);
    let col_l = inner_r - btn_w;
    let body_top = cell.top() + HEAD_H + 6.0;
    let val_y = cell.bottom() - PAD - VAL_H;
    let body_bot = val_y - 4.0;
    let fader = Rect::from_min_max(Pos2::new(col_l - 4.0 - fader_w, body_top), Pos2::new(col_l - 4.0, body_bot));
    let meter_room = (fader.left() - 3.0 - inner_l).max(8.0);
    let bar_w = ((meter_room - 2.0) / 2.0).clamp(3.0, 12.0);
    let x0 = inner_l + (meter_room - (2.0 * bar_w + 2.0)).max(0.0) / 2.0;
    let bar = |i: usize| {
        let x = x0 + i as f32 * (bar_w + 2.0);
        Rect::from_min_max(Pos2::new(x, body_top), Pos2::new(x + bar_w, body_bot))
    };
    let clip = |b: Rect| Rect::from_min_max(Pos2::new(b.left(), b.top() - 5.0), Pos2::new(b.right(), b.top() - 2.0));
    let bars = [bar(0), bar(1)];
    let btn = |k: usize| Rect::from_min_size(Pos2::new(col_l, body_top - 5.0 + k as f32 * (BTN_H + ROW_GAP + 2.0)), Vec2::new(btn_w, BTN_H));
    Layout {
        bars,
        clips: [clip(bars[0]), clip(bars[1])],
        fader,
        value: Rect::from_min_max(Pos2::new(inner_l, val_y), Pos2::new(fader.right(), val_y + VAL_H)),
        rows: [btn(0), btn(1)],
        seq: btn(0),
        mute: btn(1),
        solo: btn(2),
        cue: btn(3),
    }
}

/// What one strip is: its names, its meter channels and where its level is written.
struct Spec {
    title: String,
    /// The track's preset (sound) name, drawn after the number on the head's first line.
    preset: Option<String>,
    sub: String,
    /// The DN2 has no room for this track's machine: its name in the warning colour.
    silent: bool,
    color: Color32,
    /// Left and right channel in the 42 the DN2 sends.
    ch: (usize, usize),
    /// (track the Cx reads, id) of the level; `None` = MASTER (the app's own level).
    level: Option<(u8, u16)>,
    track: Option<u8>,
    /// The view a click on the strip's head or empty area opens.
    view: Sel,
    tip: String,
    /// One meter bar (a single channel, `ch.0`) instead of a stereo pair: the input's split mono strips.
    mono: bool,
}

/// The input column (the DN2's external input, OB audio channels 40 / 41): ganged stereo = one tall strip "IN";
/// split mono (Dual on) = "IN L" over "IN R", one meter bar each. Each is (spec, strip height). The level ids are the
/// MIXER's ext-in ones (class 09): stereo 0x8d, dual mono 0x8e / 0x8f. No SEQ / CUE (the sequencer has no input
/// track) and no M / S yet (the app's mix does not add the input: its gain into Main is unmeasured).
fn input_specs(dual: bool, compact: bool) -> Vec<(Spec, f32)> {
    let (one, both) = if compact { (COMPACT_H, COMPACT_ROWS_H) } else { (STRIP_H, ROWS_H) };
    let tip = |what: &str| format!("{what}: the DN2's external input. Click the name for its panel. No SEQ / CUE (no input track in the sequencer); M / S after the mix check (the app's mix does not add the input yet)");
    let mk = |title: &str, sub: &str, ch: (usize, usize), id: u16, mono: bool| Spec { title: title.into(), preset: None, sub: sub.into(), silent: false, color: theme::FILT, ch, level: Some((0, id)), track: None, view: Sel::Input, tip: tip(title), mono };
    if dual {
        vec![(mk("IN L", "mono", (40, 40), 0x8e, true), one), (mk("IN R", "mono", (41, 41), 0x8f, true), one)]
    } else {
        vec![(mk("IN", "stereo", (40, 41), 0x8d, false), both)]
    }
}

fn specs(m: &Model) -> Vec<Spec> {
    let mut v: Vec<Spec> = (0..16u8)
        .map(|t| Spec {
            title: format!("{}", t + 1),
            preset: Some(m.sound_name(t).to_string()),
            sub: m.machine_name(t),
            silent: m.no_room(t),
            color: if m.active_track == Some(t) { theme::ACCENT } else { theme::DIM },
            ch: (2 + 2 * t as usize, 3 + 2 * t as usize),
            level: Some((t, ID_TRACK_LEVEL)),
            track: Some(t),
            view: Sel::Track(t),
            tip: format!("T{}  {}  {}  (key {}{}){}", t + 1, m.sound_name(t), m.machine_name(t), "", if t < 8 { (b'1' + t) as char } else { b"QWERTYUI"[t as usize - 8] as char }, if m.no_room(t) { "\nno room on the DN2: this track is silent" } else { "" }),
            mono: false,
        })
        .collect();
    for (name, ch, id, color, kind) in [("DELAY", 34, ID_DELAY, theme::FILT, FxKind::Delay), ("REVERB", 36, ID_REVERB, theme::MODC, FxKind::Reverb), ("CHORUS", 38, ID_CHORUS, theme::AMPC, FxKind::Chorus)] {
        v.push(Spec { title: name.into(), preset: None, sub: "return".into(), silent: false, color, ch: (ch, ch + 1), level: Some((0, id)), track: None, view: Sel::Fx(kind), tip: format!("{name} return: meter and level; click the name for its panel (key 0)"), mono: false });
    }
    v.push(Spec {
        title: "MASTER".into(),
        preset: None,
        sub: "app out".into(), silent: false,
        color: theme::TEXT,
        ch: (0, 1),
        level: None,
        track: None,
        view: Sel::Master,
        tip: "The DN2's main out meter. The fader is the app's own output level on this Mac; click the name for the mixer and the compressor (the pattern volume is there; key -)".into(),
        mono: false,
    });
    v
}

/// Colour of a bar segment by level: ACCENT up to -18 dB, WARN to -6 dB, red above.
fn seg_color(at: f32) -> Color32 {
    let db = at * -meter::FLOOR_DB + meter::FLOOR_DB;
    if db > -6.0 { theme::AMPC } else if db > -18.0 { theme::WARN } else { theme::ACCENT }
}

fn draw_bar(p: &egui::Painter, bar: Rect, clip: Rect, m: Option<&meter::PeakMeter>) {
    p.rect_filled(bar, 2.0, theme::WELL);
    p.rect_stroke(bar, 2.0, Stroke::new(1.0, theme::LINE), egui::StrokeKind::Inside);
    let Some(m) = m else { return };
    let inner = bar.shrink(1.0);
    let y_at = |pos: f32| inner.bottom() - inner.height() * pos;
    let top = meter::pos(m.level);
    // three flat segments instead of a gradient: easier to read at a glance
    let mut from = 0.0;
    for to in [meter::pos(10f32.powf(-18.0 / 20.0)), meter::pos(10f32.powf(-6.0 / 20.0)), 1.0] {
        let hi = top.min(to);
        if hi > from {
            p.rect_filled(Rect::from_min_max(Pos2::new(inner.left(), y_at(hi)), Pos2::new(inner.right(), y_at(from))), 0.0, seg_color((from + hi) / 2.0));
        }
        from = to;
    }
    let hold = meter::pos(m.hold);
    if hold > 0.0 {
        let y = y_at(hold).clamp(inner.top(), inner.bottom() - 1.0);
        p.rect_filled(Rect::from_min_max(Pos2::new(inner.left(), y), Pos2::new(inner.right(), y + 1.5)), 0.0, theme::TEXT);
    }
    if m.clipped() {
        p.rect_filled(clip, 1.0, theme::AMPC);
    }
}

/// CUE is off for now (the User, 2026-12-17: "skip cue for now"): the DN2 keeps a cue only in USB CUE mode, and the app
/// runs in Overbridge. The code stays; with this false the CUE button and MASTER's CUE VOL / CUE MIX are not drawn, so
/// nothing can send 76 CUE SET. SEQ then takes the whole top row.
pub const CUE_ENABLED: bool = false;

/// The track buttons: SEQ (and CUE when enabled), M, S.
fn track_buttons(ui: &mut egui::Ui, base: egui::Id, l: &Layout, t: u8, st: &StripState, out: &mut StripOut) {
    let long = l.seq.width() >= LONG_LABELS;
    let (seq_l, cue_l) = if long { ("SEQ", "CUE") } else { ("SQ", "CU") };
    let seq_on = st.dn2.seq_mute.is_some_and(|m| m >> t & 1 == 1);
    let seq_rect = l.seq;
    if strip_ctl::button(ui, base.with("seq"), seq_rect, seq_l, seq_on, st.dn2.seq_mute.is_some(), theme::WARN, TIP_SEQ) {
        out.seq = Some((t, !seq_on));
    }
    let cue_on = st.dn2.cue_track == Some(t);
    if CUE_ENABLED && strip_ctl::button(ui, base.with("cue"), l.cue, cue_l, cue_on, true, CUE, TIP_CUE) {
        out.cue = Some(if cue_on { None } else { Some(t) });
    }
    let (mute, solo) = (st.ms.mute[t as usize], st.ms.solo[t as usize]);
    let mc = strip_ctl::button(ui, base.with("m"), l.mute, "M", mute, true, theme::AMPC, TIP_M);
    let sc = strip_ctl::button(ui, base.with("s"), l.solo, "S", solo, true, theme::ACCENT, TIP_S);
    if mc || sc {
        out.toggle = Some((t, mute ^ mc, solo ^ sc));
    }
}

/// MASTER: the app's fader and value, the DN2's CUE VOL and CUE MIX.
fn master_parts(ui: &mut egui::Ui, p: &egui::Painter, base: egui::Id, l: &Layout, room: f32, st: &StripState, out: &mut StripOut) {
    let new = strip_ctl::master_fader(ui, base.with("master"), l.fader, st.master);
    let vf = FontId::proportional(10.5);
    p.text(l.value.center(), Align2::CENTER_CENTER, fit(p, &strip_ctl::db_text(new.unwrap_or(st.master)), vf.clone(), room), vf, theme::DIM);
    out.master = new;
    if !CUE_ENABLED {
        return;
    }
    let vol = strip_ctl::cue_control(ui, base.with("cvol"), l.rows[0], st.dn2.cue_vol, false, TIP_VOL);
    let mix = strip_ctl::cue_control(ui, base.with("cmix"), l.rows[1], st.dn2.cue_mix, true, TIP_MIX);
    if vol.is_some() || mix.is_some() {
        out.cue_levels = Some((vol.or(st.dn2.cue_vol).unwrap_or(127), mix.or(st.dn2.cue_mix).unwrap_or(127)));
    }
}

fn strip(ui: &mut egui::Ui, m: &Model, w: f32, h: f32, i: usize, spec: &Spec, selected: Sel, st: &StripState, out: &mut StripOut) {
    let (cell, resp) = ui.allocate_exact_size(Vec2::new(w, h), Sense::click());
    let sel = selected == spec.view;
    let p = crate::view::cell_frame(ui, cell, resp.hovered(), sel);
    let l = if spec.track.is_some() { track_layout(cell) } else if st.compact { compact_layout(cell) } else { layout(cell) };
    // the fader and the buttons are drawn after this cell and take their own clicks: only the head and the empty
    // area select
    if resp.clicked() {
        out.select = Some(spec.view);
    }
    let room = w - 2.0 * PAD;
    let (tf, sf) = (FontId::proportional(if spec.track.is_some() { 12.0 } else { 10.5 }), FontId::proportional(10.0));
    let mut used = 0.0;
    if let Some(name) = &spec.preset {
        // the track number, then its preset name in the rest of the line (dot of the active track kept clear)
        used = p.layout_no_wrap(spec.title.clone(), tf.clone(), spec.color).size().x + 5.0;
        let pf = FontId::proportional(10.5);
        p.text(cell.left_top() + Vec2::new(PAD + used, 11.0), Align2::LEFT_CENTER, fit(&p, name, pf.clone(), (room - used - 8.0).max(8.0)), pf, theme::TEXT);
    }
    p.text(cell.left_top() + Vec2::new(PAD, 11.0), Align2::LEFT_CENTER, fit(&p, &spec.title, tf.clone(), room - used.min(room)), tf, spec.color);
    // a track's machine: its icon, then its name in what is left
    const PX: f32 = 1.5;
    let icon = spec.track.and_then(|t| m.machine_type(t)).and_then(|ty| crate::pixicons::machine_in(m.catalog(), ty));
    let icon_w = if icon.is_some() { crate::pixicons::size(PX).x + 5.0 } else { 0.0 };
    if let Some(i) = &icon {
        crate::pixicons::paint(&p, cell.left_top() + Vec2::new(PAD + crate::pixicons::size(PX).x / 2.0, 27.0), PX, i, spec.color);
    }
    // compact: the input, returns and MASTER drop their "stereo" / "return" / "app out" line (the User, 2026-12-20)
    if spec.track.is_some() || !st.compact {
        p.text(cell.left_top() + Vec2::new(PAD + icon_w, 27.0), Align2::LEFT_CENTER, fit(&p, &spec.sub, sf.clone(), (room - icon_w).max(8.0)), sf, if spec.silent { theme::WARN } else { theme::DIM });
    }
    if spec.track.is_some_and(|t| m.active_track == Some(t)) {
        p.circle_filled(cell.right_top() + Vec2::new(-8.0, 11.0), 3.0, theme::ACCENT);
    }
    if spec.track.is_some() && st.compact {
        resp.on_hover_text(&spec.tip);
        return;
    }
    let live = st.bank.filter(|b| b.alive());
    if spec.mono {
        // one bar, centred where the pair would be
        let dx = (l.bars[1].left() - l.bars[0].left()) / 2.0;
        draw_bar(&p, l.bars[0].translate(Vec2::new(dx, 0.0)), l.clips[0].translate(Vec2::new(dx, 0.0)), live.map(|b| &b.ch[spec.ch.0]));
    } else {
        for (k, ch) in [spec.ch.0, spec.ch.1].into_iter().enumerate() {
            draw_bar(&p, l.bars[k], l.clips[k], live.map(|b| &b.ch[ch]));
        }
    }
    let base = ui.scope_id().with(("strip", i));
    match spec.level {
        Some((track, id)) => {
            // the level fader and its number: the MIXER tab's own write path
            let mut cx = Cx::new(m, track);
            // a child that takes no room in the row (a scope would move the row on to the fader's right edge, under the buttons)
            vbar(&mut ui.new_child(egui::UiBuilder::new().max_rect(l.fader)), &mut cx, id, l.fader.height());
            let value = cx.info(id).and_then(|inf| inf.value.map(|v| inf.text(v))).unwrap_or_else(|| "-".to_string());
            let vf = FontId::proportional(10.5);
            p.text(l.value.center(), Align2::CENTER_CENTER, fit(&p, &value, vf.clone(), room), vf, theme::DIM);
            let edits = std::mem::take(&mut cx.edits);
            out.edits.extend(edits.into_iter().map(|(id, v)| (track, id, v)));
        }
        None => master_parts(ui, &p, base, &l, room, st, out),
    }
    if let Some(t) = spec.track {
        track_buttons(ui, base, &l, t, st, out);
    }
    resp.on_hover_text(&spec.tip);
}

/// Is the external input split into two mono inputs (kit-wide Dual, id 0x9c)?
pub fn dual_input(m: &Model) -> bool {
    Cx::new(m, 0).val(0x9c) >= 0.5
}

/// KIT, the 16 tracks, the INPUT, DELAY / REVERB / CHORUS and MASTER; what was clicked or dragged.
pub fn strip_row(ui: &mut egui::Ui, m: &Model, selected: Sel, st: &StripState) -> StripOut {
    let w = strip_w(ui.available_width());
    let mut out = StripOut::default();
    let specs = specs(m);
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing = Vec2::new(GAP, GAP);
        // the tracks: 1-8 over 9-16
        ui.vertical(|ui| {
            ui.spacing_mut().item_spacing = Vec2::new(GAP, GAP);
            for row in [0..8usize, 8..16] {
                ui.horizontal(|ui| {
                    for i in row {
                        strip(ui, m, w, if st.compact { COMPACT_H } else { STRIP_H }, i, &specs[i], selected, st, &mut out);
                    }
                });
            }
        });
        // INPUT: one stereo strip as tall as both rows, or IN L over IN R (Dual on)
        // (placed in a rectangle of its own: two strips stacked by the cursor overlapped)
        let nw = narrow_w(w);
        let rows = rows_h(st.compact);
        let (col, _) = ui.allocate_exact_size(Vec2::new(nw, rows), Sense::hover());
        let mut y = col.top();
        for (k, (spec, h)) in input_specs(dual_input(m), st.compact).iter().enumerate() {
            let cell = Rect::from_min_size(Pos2::new(col.left(), y), Vec2::new(nw, *h));
            ui.scope_builder(egui::UiBuilder::new().max_rect(cell), |ui| strip(ui, m, nw, *h, 100 + k, spec, selected, st, &mut out));
            y += *h + GAP;
        }
        // DELAY / REVERB / CHORUS (narrow), then MASTER (track width), each as tall as both rows
        for (i, spec) in specs.iter().enumerate().skip(16) {
            if i == 16 || i == 19 {
                ui.add_space(GROUP_GAP - GAP);
            }
            strip(ui, m, if i == 19 { w } else { nw }, rows, i, spec, selected, st, &mut out);
        }
    });
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn contains(outer: Rect, r: Rect) -> bool {
        r.left() >= outer.left() - 0.01 && r.right() <= outer.right() + 0.01 && r.top() >= outer.top() - 0.01 && r.bottom() <= outer.bottom() + 0.01
    }

    fn apart(a: Rect, b: Rect) -> bool {
        a.right() <= b.left() || b.right() <= a.left() || a.bottom() <= b.top() || b.bottom() <= a.top()
    }

    #[test]
    fn two_track_rows_and_the_tall_strips_fit_the_window_and_the_minimum() {
        for win in [1280.0, 960.0] {
            let avail = win - 28.0;
            let w = strip_w(avail);
            let nw = narrow_w(w);
            let full = (COLS - NARROW_COLS) as f32;
            let total = full * w + NARROW_COLS as f32 * nw + (COLS as f32 + 1.0) * GAP + 2.0 * (GROUP_GAP - GAP);
            assert!(total <= avail + 0.01, "{win}: row {total} > {avail}");
            assert!(w >= MIN_W && w <= MAX_W);
            assert!(w >= 54.0, "{win}: strip width {w}: long labels and a wide meter fit");
            assert!(nw >= MIN_W && nw < w, "{win}: narrow {nw} vs track {w}");
        }
        // the returns give their room to the tracks: wider tracks than 13 equal columns would have
        let equal = (1252.0 - (COLS as f32 + 1.0) * GAP - 2.0 * GROUP_GAP) / COLS as f32;
        assert!(strip_w(1252.0) > equal.min(MAX_W) - 0.01 || strip_w(1252.0) == MAX_W);
        assert!(strip_w(932.0) > (932.0 - (COLS as f32 + 1.0) * GAP - 2.0 * GROUP_GAP) / COLS as f32);
        // very narrow room: the narrow columns keep the minimum
        assert_eq!(narrow_w(MIN_W), MIN_W);
        assert_eq!(narrow_w(40.0), MIN_W);
        assert!((narrow_w(100.0) - 65.0).abs() < 0.01);
        assert_eq!(ROWS_H, 2.0 * STRIP_H + GAP);
    }

    #[test]
    fn every_part_sits_inside_its_cell_and_the_meter_stays_visible() {
        for w in [MIN_W, 39.0, narrow_w(75.0), narrow_w(MAX_W), 50.0, MAX_W] {
            let cell = Rect::from_min_size(Pos2::new(10.0, 20.0), Vec2::new(w, STRIP_H));
            let l = layout(cell);
            for r in [l.bars[0], l.bars[1], l.fader, l.value, l.seq, l.cue, l.mute, l.solo, l.rows[0], l.rows[1]] {
                assert!(contains(cell, r), "w {w}: {r:?} outside {cell:?}");
            }
            assert!(l.bars[0].width() >= 3.0 && l.bars[1].width() >= 3.0, "w {w}: meter too thin");
            assert!(l.bars[1].left() >= l.bars[0].right() && l.bars[1].right() <= l.fader.left(), "w {w}: bars overlap the fader");
            let buttons = [l.seq, l.cue, l.mute, l.solo];
            for (a, x) in buttons.iter().enumerate() {
                assert!(x.width() >= 10.0, "w {w}: button {a} {}", x.width());
                for y in &buttons[a + 1..] {
                    assert!(apart(*x, *y), "w {w}: buttons overlap");
                }
                assert!(x.top() >= l.value.bottom(), "w {w}: buttons under the value");
            }
            assert!(l.bars[0].height() >= 50.0, "w {w}: bar height {}", l.bars[0].height());
            assert!(l.clips[0].top() >= cell.top() + HEAD_H, "w {w}: clip mark under the head");
        }
    }

    #[test]
    fn a_compact_tall_strip_keeps_its_meter_fader_and_value_inside() {
        for w in [MIN_W, 50.0, MAX_W] {
            let cell = Rect::from_min_size(Pos2::new(10.0, 20.0), Vec2::new(w, COMPACT_ROWS_H));
            let l = compact_layout(cell);
            for r in [l.bars[0], l.bars[1], l.fader, l.value] {
                assert!(contains(cell, r), "w {w}: {r:?} outside");
            }
            assert!(l.bars[0].top() >= cell.top() + COMPACT_TOP && l.bars[0].bottom() <= l.value.top(), "w {w}");
            assert!(l.bars[0].height() >= 25.0, "w {w}: bar {}", l.bars[0].height());
        }
    }

    #[test]
    fn a_track_strip_has_its_buttons_in_one_column_and_a_taller_meter() {
        for w in [54.0, 70.0, 93.0, MAX_W] {
            let cell = Rect::from_min_size(Pos2::new(10.0, 20.0), Vec2::new(w, STRIP_H));
            let t = track_layout(cell);
            let old = layout(cell);
            let buttons = [t.seq, t.mute, t.solo];
            for (a, x) in buttons.iter().enumerate() {
                assert!(contains(cell, *x), "w {w}: button {a} outside");
                assert!(x.left() >= t.fader.right(), "w {w}: button {a} over the fader");
                assert_eq!(x.left(), t.seq.left(), "w {w}: one column");
                for y in &buttons[a + 1..] {
                    assert!(apart(*x, *y), "w {w}: buttons overlap");
                }
            }
            for r in [t.bars[0], t.bars[1], t.fader, t.value] {
                assert!(contains(cell, r), "w {w}: {r:?} outside");
            }
            assert!(t.bars[1].right() <= t.fader.left() && t.bars[0].width() >= 3.0, "w {w}: meter");
            assert!(t.fader.height() > old.fader.height() + 30.0, "w {w}: fader {} vs {}", t.fader.height(), old.fader.height());
            assert!(w < 64.0 || t.seq.width() >= LONG_LABELS, "w {w}: SEQ spelled out on a normal strip");
        }
    }

    #[test]
    fn the_labels_shorten_only_on_narrow_strips() {
        let narrow = layout(Rect::from_min_size(Pos2::ZERO, Vec2::new(MIN_W, STRIP_H)));
        let wide = layout(Rect::from_min_size(Pos2::ZERO, Vec2::new(54.0, STRIP_H)));
        assert!(narrow.seq.width() < LONG_LABELS && wide.seq.width() >= LONG_LABELS);
    }

    #[test]
    fn the_input_is_one_tall_stereo_strip_or_two_mono_strips_on_channels_40_41() {
        let stereo = input_specs(false, false);
        assert_eq!(stereo.len(), 1);
        assert_eq!((stereo[0].1, stereo[0].0.ch, stereo[0].0.level, stereo[0].0.mono), (ROWS_H, (40, 41), Some((0, 0x8d)), false));
        let split = input_specs(true, false);
        assert_eq!(split.iter().map(|(s, h)| (s.title.as_str(), *h, s.ch.0, s.level, s.mono)).collect::<Vec<_>>(), vec![("IN L", STRIP_H, 40, Some((0, 0x8e)), true), ("IN R", STRIP_H, 41, Some((0, 0x8f)), true)]);
        assert_eq!(split.iter().map(|(_, h)| h).sum::<f32>() + GAP, ROWS_H);
        assert!(stereo.iter().chain(split.iter()).all(|(s, _)| s.view == Sel::Input && s.track.is_none()));
    }

    #[test]
    fn mute_solo_state_defaults_off() {
        assert_eq!(MuteSolo::default().mute, [false; 16]);
        assert_eq!(Dn2Side::default().seq_mute, None);
    }
}
