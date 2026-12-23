// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The UI's side of dn2-wishes' command 90 WISHES EDIT: what the cells of the track page and the send FX pages show
//! (the latest READ of the track, or the user's own value while a SET is pending), what they ask for (SETs, the start
//! and the end of a drag) and the refusal notice. Pure of threads and of the port: the app feeds it the client's view
//! each frame ([`WeditUi::begin`]) and carries out the acts it collects ([`apply`]).
//!
//! - A cell is editable only while the DN2 has command 90 (`view.supported == Some(true)`) and a READ of its track is
//!   in hand; otherwise it is the read-only cell it was (from the wishes record), and nothing is sent.
//! - The value shown is the user's from the SET until the DN2 reports on its ticket (the pending list), then the READ's:
//!   a refusal snaps back to the old value and shows the reason for a few seconds.
//! - FILTER 2's FREQ is the stored word 0..0x7F00 (the knob shows its high byte), the H / DEP knob is 64 = 0.

use crate::inserts::{effect, effects};
use obclient::machines::{is_heavy_in, StarList};
use crate::pixicons;
use crate::wedit_io::{SetResult, WeditClient, WeditSink, WeditView};
use crate::widgets::{self, Cell, Info};
use egui::{self, RichText, Vec2};
use std::time::{Duration, Instant};
use wishmidi::wedit::{Area, EnvItem, F2Item, FxSlot, InsertField, KitItem, WeditError, WeditItem, WeditState, ACTIVE_TRACK, SWAP_FX};

/// A SET's value is shown this long even before the worker has queued its ticket.
pub const OPT_GRACE: Duration = Duration::from_millis(400);
/// The longest the user's value is held with no READ to settle it.
pub const OPT_MAX: Duration = Duration::from_secs(6);
/// A refusal is shown this long.
pub const NOTE_SHOW: Duration = Duration::from_secs(5);
/// A READ that did not arrive is asked for again after this.
pub const READ_RETRY: Duration = Duration::from_secs(5);

/// What the cells ask the app to do with the client.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Act {
    Set { track: u8, item: WeditItem, value: u16 },
    DragStart,
    DragEnd,
}

/// One value the user changed: the knob's track (255: the kit's), the item, before and after.
pub type Edit = (u8, WeditItem, u16, u16);

/// The user's value of one item, held until the DN2 has reported on its SET.
#[derive(Debug, Clone, Copy)]
struct Opt {
    track: u8,
    item: WeditItem,
    native: f32,
    wire: u16,
    at: Instant,
}

/// READ's track for a kit page: the DN2 names the track (the kit's values come with any).
pub const KIT: u8 = ACTIVE_TRACK;

/// The track a SET of `item` is queued under: the kit's items have none.
fn key_track(track: u8, item: WeditItem) -> u8 {
    if item.area() == Area::KitFx { ACTIVE_TRACK } else { track }
}

/// The knob value of an item's wire value: FREQ is the stored word over 256 (the knob shows its high byte).
pub fn native_of(item: WeditItem, wire: u16) -> f32 {
    if item == WeditItem::Filter2(F2Item::Freq) { f32::from(wire) / 256.0 } else { f32::from(wire) }
}

/// The wire value of a knob value, inside the item's static range. Whole steps are floored, as the DN2 shows them.
pub fn wire_of(item: WeditItem, native: f32) -> u16 {
    if item == WeditItem::Filter2(F2Item::Freq) {
        return ((native * 256.0).round().clamp(0.0, f32::from(F2Item::Freq.max()))) as u16;
    }
    let top = match item {
        WeditItem::Insert(InsertField::PGain) => 95.0,
        WeditItem::Filter2(i) => f32::from(i.max()),
        WeditItem::EnvLfo(i) => f32::from(i.max()),
        WeditItem::Kit(k) => f32::from(k.max()),
        _ => 127.0,
    };
    (native + 0.001).floor().clamp(0.0, top) as u16
}

/// The item of a wishes-page knob (`page` = the page's name: FILTER 2, ENV2, LFO4), `None` for what has no SET (DEST).
pub fn item_for(page: &str, short: &str) -> Option<WeditItem> {
    match page {
        "FILTER 2" => F2Item::ALL.into_iter().find(|i| i.name() == short).map(WeditItem::Filter2),
        "ENV2" | "LFO4" => {
            let lfo4 = page == "LFO4";
            let short = if short == "DEP" && !lfo4 { "H" } else { short };
            EnvItem::ALL.into_iter().find(|i| i.name(lfo4) == short).map(WeditItem::EnvLfo)
        }
        _ => None,
    }
}

/// The value READ shows for `item`, in SET's own terms.
pub fn state_value(st: &WeditState, item: WeditItem) -> Option<u16> {
    Some(match item {
        WeditItem::Filter2(i) => st.filter2.get(i),
        WeditItem::EnvLfo(i) => st.env.get(i),
        WeditItem::FxSwap(s) => st.swap[s as usize].into(),
        WeditItem::FxAmount(s) => st.amount[s as usize].into(),
        WeditItem::Insert(f) => match f {
            InsertField::Type => st.insert.ty.into(),
            InsertField::Mix => st.insert.mix.into(),
            InsertField::Auto => st.insert.auto.into(),
            InsertField::PGain => st.insert.pgain.into(),
            k => st.insert.k[k as usize - 1].into(),
        },
        WeditItem::Kit(k) => match k {
            KitItem::Chorus => st.kit.chorus.into(),
            KitItem::Delay => st.kit.delay.into(),
            KitItem::Reverb => st.kit.reverb.into(),
            KitItem::DelayP2(p) => (*st.kit.delay_p2.get(p as usize)?).into(),
            KitItem::ReverbP2(p) => (*st.kit.reverb_p2.get(p as usize)?).into(),
        },
    })
}

/// A knob cell of one item.
#[derive(Debug, Clone)]
pub struct KnobSpec {
    pub label: String,
    pub name: String,
    pub item: WeditItem,
    pub cell: Cell,
    pub min: f32,
    pub max: f32,
    pub default: f32,
    pub names: Option<Vec<String>>,
    /// What the cell shows while it is not live (the wishes record's value).
    pub fallback: Option<f32>,
    /// False: shown from the READ but not editable now (TAPE's PGAIN on another type).
    pub enabled: bool,
    pub ro_tip: String,
}

/// A cell that picks one value of a list.
#[derive(Debug, Clone)]
pub struct ChoiceSpec {
    pub label: String,
    pub item: WeditItem,
    pub cell: Cell,
    /// (wire value, name in the list).
    pub options: Vec<(u16, String)>,
    /// (wire value, short name in the cell), where the list's names do not fit.
    pub short: Option<Vec<(u16, String)>>,
    pub fallback: Option<u16>,
    pub ro_tip: String,
    /// The options are effects: shown with their icons, in columns.
    pub effects: bool,
}

/// A grid popup's cell: the FX cell, wider where a name (and its icon's room) needs it.
pub(crate) fn list_cell<'a>(ui: &egui::Ui, names: impl Iterator<Item = &'a str>) -> Vec2 {
    let font = egui::FontId::proportional(15.0); // pixicons::cell's text in a 30-high cell
    let widest = names.map(|n| ui.painter().layout_no_wrap(n.to_string(), font.clone(), crate::theme::TEXT).size().x).fold(0.0, f32::max);
    Vec2::new(FX_CELL.x.max(widest + 26.0 + crate::pixicons::size(3.0).x), FX_CELL.y) // the text starts past the icon's box either way
}

/// The FX 1/3 swap list in the DN2's order, the slot's own stock effect first, by its name (`stock`: BR, OVER or SRR;
/// the User, 2026-12-20: "\"stock\" should be replaced by the actual stock FX name").
pub fn swap_options(stock: &str) -> Vec<(u16, String)> {
    let offered = effects().iter().filter(|e| SWAP_FX.iter().any(|(v, _)| *v == u16::from(e.ty)));
    offered.map(|e| (e.ty.into(), if e.ty == 0 { stock.to_string() } else { e.name.clone() })).collect()
}

/// The INSERT's list in the DN2's order, OFF first: every effect.
pub fn insert_options() -> Vec<(u16, String)> {
    // "NAME*" for a heavy effect, as INSERT SEL shows it (msel.py stars, design/machine_costs.json)
    let shown = |e: &crate::inserts::Effect| if is_heavy_in(StarList::Insert, e.ty) { format!("{}*", e.name) } else { e.name.clone() };
    effects().iter().map(|e| (e.ty.into(), shown(e))).collect()
}

/// The effect list's columns and cells.
const FX_COLS: usize = 3;
const FX_CELL: Vec2 = Vec2::new(96.0, 30.0);

#[derive(Default)]
pub struct WeditUi {
    view: WeditView,
    now: Option<Instant>,
    opt: Vec<Opt>,
    acts: Vec<Act>,
    edits: Vec<(Edit, crate::history::Follow)>,
    dragging: bool,
    note: Option<(String, Instant)>,
    seen_problem: Option<Option<SetResult>>,
    seen_msg: String,
    read_target: Option<u8>,
    read_at: Option<Instant>,
    /// Effect types in use that the DN2 has no room for (`wishmidi::lamps`): they pass the sound unchanged.
    pub full: Vec<u8>,
}

impl WeditUi {
    pub fn new() -> Self {
        Self::default()
    }

    /// A DN2 that did not answer Wishes (stock 1.12), for pictures and tests.
    pub fn stock_dn2() -> Self {
        let mut w = Self::default();
        w.view.wishes = Some(false);
        w
    }

    /// A DN2 that answered Wishes' LIVE STATUS (nothing read yet), for pictures and tests.
    pub fn wishes_dn2() -> Self {
        let mut w = Self::default();
        w.view.wishes = Some(true);
        w
    }

    fn now(&self) -> Instant {
        self.now.unwrap_or_else(Instant::now)
    }

    /// Each frame, first: the client's latest view. Settles the user's values, raises a new refusal's notice.
    pub fn begin(&mut self, view: WeditView, now: Instant) {
        self.view = view;
        self.now = Some(now);
        let pending = |v: &WeditView, o: &Opt| v.pending.iter().any(|p| p.item == o.item && p.track == key_track(o.track, o.item));
        let v = &self.view;
        self.opt.retain(|o| {
            let age = now.saturating_duration_since(o.at);
            age < OPT_MAX && (age < OPT_GRACE || pending(v, o))
        });
        let first = self.seen_problem.is_none();
        if self.seen_problem.as_ref().is_some_and(|s| *s == self.view.last_problem) || first {
            self.seen_problem = Some(self.view.last_problem.clone());
        } else {
            if let Some(p) = &self.view.last_problem {
                self.note = Some((p.text(), now));
            }
            self.seen_problem = Some(self.view.last_problem.clone());
        }
        if self.view.msg != self.seen_msg {
            self.seen_msg = self.view.msg.clone();
            if !self.seen_msg.is_empty() {
                self.note = Some((self.seen_msg.clone(), now));
            }
        }
        if self.note.as_ref().is_some_and(|(_, at)| now.saturating_duration_since(*at) >= NOTE_SHOW) {
            self.note = None;
        }
    }

    /// The track's READ (`ACTIVE_TRACK`: any one: the kit's values come with every track's).
    pub fn state(&self, track: u8) -> Option<&WeditState> {
        if track == ACTIVE_TRACK { self.view.tracks.iter().flatten().next() } else { self.view.track(track) }
    }

    /// The DN2 has command 90, and the track has been read and takes edits.
    /// Wishes 2.0 answers WISHES EDIT (protocol 19), so MATRIX EDIT too.
    pub fn supported(&self) -> bool {
        self.view.supported == Some(true)
    }

    /// Only stock's parts are shown (the User, 2026-12-20: "our app should work with stock 1.12 and just remove stuff
    /// that is not there"; 2026-12-21: "it should be in stock mode"): the DN2 runs stock firmware (it did not answer
    /// Wishes' live control, or refused it), and also while that is not known yet, so Wishes' panels never flash on and
    /// off before the answer. They show once Wishes answers LIVE STATUS.
    pub fn stock(&self) -> bool {
        shows_stock_only(self.view.wishes)
    }

    /// What the DN2 said: `Some(true)` Wishes, `Some(false)` stock firmware, `None` not asked or no answer yet.
    pub fn firmware(&self) -> Option<bool> {
        self.view.wishes
    }

    /// The track's live routes (MATRIX EDIT LIST), when read.
    pub fn mx(&self, track: u8) -> Option<&wishmidi::mxedit::MxList> {
        self.view.mx.get(track as usize).and_then(Option::as_ref)
    }

    /// Route edits can be sent for the track: Wishes 2.0 answers, its LIST is in and says editable.
    pub fn mx_editable(&self, track: u8) -> bool {
        self.view.supported == Some(true) && self.mx(track).is_some_and(|l| l.editable())
    }

    /// The last route edit's outcome when it was refused or failed; empty otherwise.
    pub fn mx_msg(&self) -> &str {
        &self.view.mx_msg
    }

    pub fn editable(&self, track: u8) -> bool {
        self.view.supported == Some(true) && self.state(track).is_some_and(|s| !s.flags.not_editable)
    }

    fn opt_for(&self, track: u8, item: WeditItem) -> Option<&Opt> {
        let key = key_track(track, item);
        self.opt.iter().find(|o| o.item == item && key_track(o.track, o.item) == key)
    }

    /// The item's wire value: the user's while its SET is pending, else the READ's. `None` without a READ.
    pub fn value(&self, track: u8, item: WeditItem) -> Option<u16> {
        let st = self.state(track)?;
        self.opt_for(track, item).map(|o| o.wire).or_else(|| state_value(st, item))
    }

    /// The same as the knob shows it (the user's own float while a drag runs).
    pub fn native(&self, track: u8, item: WeditItem) -> Option<f32> {
        let st = self.state(track)?;
        self.opt_for(track, item).map(|o| o.native).or_else(|| state_value(st, item).map(|v| native_of(item, v)))
    }

    /// ENV2's panel is LFO 4's (RSET 2), by the user's value or the READ's; `None` without a READ.
    pub fn lfo4(&self, track: u8) -> Option<bool> {
        self.value(track, WeditItem::EnvLfo(EnvItem::Rset)).map(|v| v == 2)
    }

    /// The FX 1/3 swap picks A, B, C as the READ shows them (the user's while pending).
    pub fn swaps(&self, track: u8) -> Option<[u8; 3]> {
        let v = |s: FxSlot| self.value(track, WeditItem::FxSwap(s)).map(|v| v as u8);
        Some([v(FxSlot::A)?, v(FxSlot::B)?, v(FxSlot::C)?])
    }

    /// The INSERT slot as the READ shows it, with the user's TYPE.
    pub fn insert(&self, track: u8) -> Option<crate::inserts::InsertState> {
        let st = self.state(track)?;
        let mut s = crate::inserts::InsertState::from_view(&st.insert);
        s.ty = self.value(track, WeditItem::Insert(InsertField::Type)).unwrap_or(st.insert.ty.into()) as u8;
        if s.state == crate::inserts::RUNS && self.full.contains(&s.ty) {
            s.state = crate::inserts::FULL; // the first 2.0 test builds' READ says "runs" then
        }
        Some(s)
    }

    /// The user asks for `native` on `item`. Returns true when a SET is going out. A value the DN2 would refuse is
    /// never sent: the notice says why.
    pub fn set(&mut self, track: u8, item: WeditItem, native: f32) -> bool {
        let wire = wire_of(item, native);
        let Some(st) = self.state(track).filter(|_| self.editable(track)) else { return false };
        if let Err(e) = item.check_for(wire, st) {
            self.note_error(&e);
            return false;
        }
        let (now, key) = (self.now(), key_track(track, item));
        let current = self.value(track, item);
        // a second pick before the first one is there: the READ's values are not this one's
        let follow = if self.opt_for(track, item).is_some() { Default::default() } else { crate::history::follow_of(st, key, item) };
        if current == Some(wire) {
            // a drag between two whole steps: the knob's float moves, nothing is sent
            if let Some(o) = self.opt.iter_mut().find(|o| o.item == item && key_track(o.track, o.item) == key) {
                o.native = native;
            }
            return false;
        }
        if let Some(before) = current {
            self.edits.push(((key, item, before, wire), follow));
        }
        self.opt.retain(|o| !(o.item == item && key_track(o.track, o.item) == key));
        self.opt.push(Opt { track, item, native, wire, at: now });
        self.acts.push(Act::Set { track: key, item, value: wire });
        if !self.dragging {
            // a click, a wheel step or a typed value: the DN2 is READ once when it is applied
            self.acts.push(Act::DragEnd);
        }
        true
    }

    pub fn set_wire(&mut self, track: u8, item: WeditItem, wire: u16) -> bool {
        self.set(track, item, native_of(item, wire))
    }

    pub fn note_error(&mut self, e: &WeditError) {
        self.note = Some((e.to_string(), self.now()));
    }

    /// The notice to show now (a refusal's reason, or the worker's failure), if any.
    pub fn note(&self) -> Option<&str> {
        self.note.as_ref().map(|(s, _)| s.as_str())
    }

    /// The user's changes since the last call, for the history.
    pub fn take_edits(&mut self) -> Vec<(Edit, crate::history::Follow)> {
        std::mem::take(&mut self.edits)
    }

    /// Edits of ours are on their way: the READ may still show the values before them.
    pub fn busy(&self) -> bool {
        !self.opt.is_empty()
    }

    /// Counts every change of what the DN2 told.
    pub fn rev(&self) -> u64 {
        self.view.rev
    }

    /// Take the acts the cells collected this frame.
    pub fn take_acts(&mut self) -> Vec<Act> {
        std::mem::take(&mut self.acts)
    }

    /// A cell's response after it drew: the start and the end of a drag.
    pub fn watch(&mut self, resp: &egui::Response) {
        if resp.drag_started() {
            self.dragging = true;
            self.acts.push(Act::DragStart);
        }
        if resp.drag_stopped() {
            self.dragging = false;
            self.acts.push(Act::DragEnd);
        }
    }

    /// Which track to READ now: a track page that has just opened (255 = a kit page), or one whose READ has not come in
    /// [`READ_RETRY`]. Never when editing is off, or the DN2 has no command 90.
    pub fn read_wanted(&mut self, target: Option<u8>, enabled: bool, now: Instant) -> Option<u8> {
        let t = target.filter(|_| enabled && self.view.supported != Some(false))?;
        let opened = self.read_target != Some(t);
        let missing = self.state(t).is_none() && self.read_at.is_none_or(|a| now.saturating_duration_since(a) >= READ_RETRY);
        if !(opened || missing) {
            return None;
        }
        self.read_target = Some(t);
        self.read_at = Some(now);
        Some(t)
    }

    // ------------------------------------------------------------------------------------------------ the cells

    /// The cell's info (the READ's or the user's value when live, else the record's) and whether it is editable.
    pub fn knob_info(&self, track: u8, k: &KnobSpec) -> (Info, bool) {
        let live = if self.editable(track) { self.native(track, k.item) } else { None };
        let mut info = Info::plain(k.label.clone(), k.name.clone(), k.min, k.max, k.default, live.or(k.fallback), live.is_some());
        info.names = k.names.clone();
        (info, live.is_some() && k.enabled)
    }

    /// The hover text of an editable cell.
    pub fn edit_tip(info: &Info) -> String {
        format!("{} ({} .. {}, default {})\ndrag, shift: fine, double-click: default, right-click: type a value", info.name, info.text(info.min), info.text(info.max), info.text(info.default))
    }

    /// After a knob cell drew: its drag, and the value it asks for.
    pub fn finish(&mut self, track: u8, item: WeditItem, new: Option<f32>, resp: &egui::Response) {
        self.watch(resp);
        if let Some(v) = new {
            self.set(track, item, v);
        }
    }

    /// A knob cell with no route hook (the INSERT's, the send FX's).
    pub fn knob(&mut self, ui: &mut egui::Ui, track: u8, k: &KnobSpec) {
        let (info, writable) = self.knob_info(track, k);
        let tip = if writable { Self::edit_tip(&info) } else { k.ro_tip.clone() };
        let (new, resp) = widgets::field_cell_r(ui, &k.label, Some(&info), writable, &tip, k.cell, None);
        if writable {
            self.finish(track, k.item, new, &resp);
        }
    }

    /// A pick list cell.
    pub fn choice(&mut self, ui: &mut egui::Ui, track: u8, c: &ChoiceSpec) {
        self.choice_in(ui, track, c, false);
    }

    /// The same as a small chip in a panel's title bar.
    pub fn head_choice(&mut self, ui: &mut egui::Ui, track: u8, c: &ChoiceSpec) {
        self.choice_in(ui, track, c, true);
    }

    fn choice_in(&mut self, ui: &mut egui::Ui, track: u8, c: &ChoiceSpec, head: bool) {
        let editable = self.editable(track);
        let cur = if editable { self.value(track, c.item) } else { c.fallback };
        let name = |list: &[(u16, String)], v: u16| list.iter().find(|o| o.0 == v).map(|o| o.1.clone());
        let text = cur.map(|v| name(c.short.as_deref().unwrap_or(&c.options), v).or_else(|| name(&c.options, v)).unwrap_or_else(|| format!("#{v}")));
        if c.options.len() == 2 {
            // two values: a click switches to the other one, no list
            let tip = if editable { format!("{}: click to switch", c.label) } else { c.ro_tip.clone() };
            let resp = if head { widgets::flip_chip(ui, text.as_deref(), editable, &tip) } else { widgets::choice_cell(ui, &c.label, text.as_deref(), editable, &tip, c.cell) };
            if editable && resp.clicked() {
                let other = c.options.iter().find(|o| Some(o.0) != cur).map_or(c.options[0].0, |o| o.0);
                self.set_wire(track, c.item, other);
            }
            return;
        }
        let tip = if editable { format!("{}: click to pick from the list", c.label) } else { c.ro_tip.clone() };
        let resp = if head { widgets::head_chip(ui, text.as_deref(), true, editable, &tip) } else { widgets::choice_cell(ui, &c.label, text.as_deref(), editable, &tip, c.cell) };
        if !editable {
            return;
        }
        let mut picked = None;
        egui::Popup::menu(&resp).show(|ui| {
            // the styled grid (the FX swaps' look) for the effects and every title-bar list (the User, 2026-12-20)
            if c.effects || head {
                ui.spacing_mut().item_spacing = Vec2::splat(2.0);
                let size = list_cell(ui, c.options.iter().map(|o| o.1.as_str()));
                for row in c.options.chunks(FX_COLS) {
                    ui.horizontal(|ui| {
                        for (v, n) in row {
                            let icon = if c.effects { effect(*v as u8).and_then(|e| e.icon) } else { pixicons::named(n).or_else(|| (n == "OFF").then(|| effect(0).and_then(|e| e.icon)).flatten()) };
                            if pixicons::cell(ui, size, icon, n, cur == Some(*v), crate::theme::DIM) {
                                picked = Some(*v);
                                ui.close();
                            }
                        }
                    });
                }
                return;
            }
            for (v, n) in &c.options {
                if ui.selectable_label(cur == Some(*v), n).clicked() {
                    picked = Some(*v);
                }
            }
        });
        if let Some(v) = picked {
            self.set_wire(track, c.item, v);
        }
    }

    /// A switch cell whose wire values are 0 and 127, with the DN2's words for them (OFF / ON, HAAS / AP).
    pub fn toggle_named(&mut self, ui: &mut egui::Ui, track: u8, item: WeditItem, label: &str, words: [&str; 2], ro_tip: &str) {
        let editable = self.editable(track);
        let on = self.value(track, item).is_some_and(|v| v >= 64);
        let tip = if editable { format!("{label}: {} / {}, click to switch", words[0], words[1]) } else { ro_tip.to_string() };
        let size = Vec2::new(widgets::CELL_W, Cell::COMPACT.h);
        let resp = widgets::switch_cell(ui, label, on && editable, editable, size, 30.0, &tip);
        let font = egui::FontId::monospace(Cell::COMPACT.value_pt);
        ui.painter().text(resp.rect.center_bottom() - Vec2::new(0.0, Cell::COMPACT.box_h / 2.0 + 1.0), egui::Align2::CENTER_CENTER, words[usize::from(on)], font, if editable { crate::theme::TEXT } else { crate::theme::DIM });
        if resp.clicked() && editable {
            self.set_wire(track, item, if on { 0 } else { 127 });
        }
    }

    /// The notice, in the warning colour, while there is one.
    pub fn show_note(&self, ui: &mut egui::Ui) {
        if let Some(n) = self.note() {
            ui.label(RichText::new(n).size(13.0).strong().color(crate::theme::WARN));
            ui.ctx().request_repaint_after(Duration::from_millis(250));
        }
    }
}

/// The visibility rule: Wishes' panels and controls show only once the DN2 answered Wishes (`Some(true)`); stock
/// firmware (`Some(false)`) and a DN2 not asked yet (`None`) get stock's parts only.
pub fn shows_stock_only(wishes: Option<bool>) -> bool {
    wishes != Some(true)
}

/// Carry the acts out through the client; a SET it refuses is told back as the notice.
pub fn apply(w: &mut WeditUi, client: &WeditClient, sink: &impl WeditSink) {
    for a in w.take_acts() {
        match a {
            Act::Set { track, item, value } => {
                if let Err(e) = client.set(sink, track, item, value) {
                    w.note_error(&e);
                }
            }
            Act::DragStart => client.set_dragging(true),
            Act::DragEnd => client.end_drag(sink),
        }
    }
}

/// A made-up READ of one track and the kit, for `--render-pages --demo-wishes` (no DN2, no MIDI): the sound of
/// `render::demo_record`, FILTER 2 SVF, an INSERT on TAPE, two FX swaps, the kit's FX types and page-2 places.
pub fn demo_state(track: u8) -> WeditState {
    WeditState::decode(&demo_bytes(track)).expect("the demo READ has the right length")
}

/// The 88 bytes of [`demo_state`].
fn demo_bytes(track: u8) -> Vec<u8> {
    let mut d = vec![0u8; 88];
    d[0] = 1;
    d[2] = track;
    d[3] = 3;
    d[4] = 5;
    d[5] = 0b111;
    d[23..43].copy_from_slice(&[7, 13, 0, 0, 64, 127, 0, 20, 0x5a, 0x80, 0, 64, 0, 64, 0, 0, 0, 127, 0, 2]);
    d[43..51].copy_from_slice(&[10, 127, 30, 90, 20, 1, 1, 0]);
    if std::env::var_os("DN2_RENDER_LFO4").is_some() {
        d[49] = 2; // ENV2 OFF: LFO 4 (render only)
    }
    d[51..54].copy_from_slice(&[16, 0, 1]);
    d[54..57].copy_from_slice(&[64, 40, 90]);
    // TAPE on the first track, the next effects on the others
    d[57..68].copy_from_slice(&[(2 + track) % 17, 2, 90, 10, 20, 30, 40, 50, 60, 127, 64]);
    d[68..71].copy_from_slice(&[1, 0, 2]);
    d[71..79].copy_from_slice(&[0, 40, 80, 100, 20, 0, 0, 0]);
    d[79..87].copy_from_slice(&[64, 90, 10, 0, 0, 0, 0, 0]);
    d[87] = 1;
    d
}

impl WeditUi {
    /// The offline picture: a made-up READ of every track and one refusal's notice.
    pub fn demo(now: Instant) -> WeditUi {
        let mut view = WeditView { supported: Some(true), wishes: Some(true), ..WeditView::default() };
        for t in 0..16u8 {
            view.tracks[t as usize] = Some(demo_state(t));
        }
        let mut w = WeditUi::new();
        w.begin(view, now);
        // DN2_RENDER_NO_NOTE: the site's pictures, without the made-up refusal
        if std::env::var_os("DN2_RENDER_NO_NOTE").is_none() {
            w.note = Some(("FILTER 2 FREQ: a list is open on the DN2 for this track (close it there)".to_string(), now));
        }
        w
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::wedit_io::PendingSet;
    use std::cell::RefCell;
    use wishmidi::wedit::{Reason, INSERT_TAPE};

    const FREQ: WeditItem = WeditItem::Filter2(F2Item::Freq);
    const HKNOB: WeditItem = WeditItem::EnvLfo(EnvItem::HKnob);

    fn ms(n: u64) -> Duration {
        Duration::from_millis(n)
    }

    /// A view of the unit speaking protocol 19 with track 0 read from `bytes`.
    fn view_of(bytes: &[u8]) -> WeditView {
        let mut v = WeditView { supported: Some(true), ..WeditView::default() };
        v.tracks[0] = WeditState::decode(bytes);
        v
    }

    fn live(now: Instant) -> WeditUi {
        let mut w = WeditUi::new();
        w.begin(view_of(&demo_bytes(0)), now);
        w
    }

    fn problem(item: WeditItem, reason: Reason) -> SetResult {
        SetResult { ticket: 9, track: 0, item, value: 1, reason }
    }

    #[test]
    fn the_freq_knob_is_the_stored_word_and_shows_its_high_byte() {
        assert_eq!(wire_of(FREQ, 127.0), 0x7F00);
        assert_eq!(wire_of(FREQ, 90.5), 0x5A80);
        assert_eq!((wire_of(FREQ, 400.0), wire_of(FREQ, -3.0)), (0x7F00, 0));
        assert_eq!(native_of(FREQ, 0x5A80), 90.5);
        let info = Info::plain("FREQ".into(), "Frequency".into(), 0.0, 127.0, 127.0, Some(native_of(FREQ, 0x5A80)), false);
        assert_eq!(info.text(native_of(FREQ, 0x5A80)), "90", "as the wishes page shows it today (the word's high byte)");
        // every knob position makes a word the DN2 takes
        for v in [0.0f32, 0.01, 63.99, 127.0] {
            assert!(FREQ.check(wire_of(FREQ, v)).is_ok(), "{v}");
        }
        // the other items are whole steps, floored as the DN2 shows them
        let res = WeditItem::Filter2(F2Item::Res);
        assert_eq!((wire_of(res, 5.0), wire_of(res, 5.9), wire_of(res, 999.0)), (5, 5, 127));
        assert_eq!(wire_of(WeditItem::Filter2(F2Item::KeyT), 150.0), 100);
        assert_eq!(wire_of(WeditItem::Insert(InsertField::PGain), 150.0), 95);
    }

    #[test]
    fn the_h_knob_is_64_equals_0_in_knob_terms() {
        let mut d = demo_bytes(0);
        d[50] = 63; // stored 127 - 64
        let mut w = WeditUi::new();
        let now = Instant::now();
        w.begin(view_of(&d), now);
        assert_eq!(w.value(0, HKNOB), Some(64));
        assert_eq!(w.native(0, HKNOB), Some(64.0));
        assert!(w.set(0, HKNOB, 70.0));
        assert_eq!(w.take_acts()[0], Act::Set { track: 0, item: HKNOB, value: 70 }, "the knob value goes, not the stored byte");
        assert_eq!(item_for("ENV2", "DEP"), Some(HKNOB));
        assert_eq!(item_for("LFO4", "DEP"), Some(HKNOB));
    }

    #[test]
    fn every_wishes_knob_has_its_item_but_dest() {
        for p in obclient::wishes::FILTER2 {
            let item = item_for("FILTER 2", p.short).unwrap_or_else(|| panic!("{}", p.short));
            assert_eq!(item.name(), format!("FILTER 2 {}", p.short));
            assert!(f32::from(item.code().unwrap()) >= 0.0);
        }
        for (page, set, lfo4) in [("ENV2", obclient::wishes::ENV2, false), ("LFO4", obclient::wishes::LFO4, true)] {
            for p in set {
                match (p.short, item_for(page, p.short)) {
                    ("DEST", item) => assert_eq!(item, None, "a route, not an item"),
                    ("DEP", Some(i)) => assert_eq!(i, HKNOB),
                    (s, Some(WeditItem::EnvLfo(i))) => assert_eq!(i.name(lfo4), s),
                    (s, other) => panic!("{page} {s}: {other:?}"),
                }
            }
        }
        // the byte numbers LFO 4 shares with ENV2: SPH is byte 4, WAVE byte 3
        assert_eq!(item_for("LFO4", "SPH").and_then(WeditItem::code), Some(4));
        assert_eq!(item_for("LFO4", "WAVE").and_then(WeditItem::code), Some(3));
    }

    #[test]
    fn choice_lists_use_the_numbering_of_the_wire() {
        let swap = swap_options("OVER");
        let names: Vec<&str> = swap.iter().map(|o| o.1.as_str()).collect();
        assert_eq!(names, ["OVER", "DIST", "FILT", "FLNG", "FOLD", "FUZZ", "GATR", "HARM", "RECT", "RING", "SUB", "TAPE"], "the DN2's order");
        let insert = insert_options();
        assert_eq!((insert.len(), insert[0].1.as_str()), (17, "OFF"));
        assert!(swap.iter().skip(1).all(|o| insert.contains(o)), "one numbering for both");
        // every listed value is one the DN2 takes
        for (v, n) in &swap {
            assert!(WeditItem::FxSwap(FxSlot::A).check(*v).is_ok(), "{n}");
            assert!(*v == 0 || wishmidi::wedit::swap_fx_name(*v) == Some(n.as_str()), "{n}");
        }
        assert!(insert.iter().all(|(v, _)| WeditItem::Insert(InsertField::Type).check(*v).is_ok()));
        assert!(WeditItem::FxSwap(FxSlot::A).check(4).is_err() && WeditItem::Insert(InsertField::Type).check(17).is_err());
        assert_eq!(INSERT_TAPE, 2);
        assert_eq!(FILTER2_TYPES_LEN, 12);
    }

    const FILTER2_TYPES_LEN: usize = obclient::wishes::FILTER2_TYPES.len();

    #[test]
    fn nothing_is_editable_or_sent_without_command_90_or_a_read() {
        let now = Instant::now();
        let knob = KnobSpec { label: "FREQ".into(), name: "Frequency".into(), item: FREQ, cell: Cell::compact(1.0), min: 0.0, max: 127.0, default: 127.0, names: None, fallback: Some(90.0), enabled: true, ro_tip: "ro".into() };
        for (supported, read) in [(Some(false), true), (None, true), (Some(true), false), (None, false)] {
            let mut v = view_of(&demo_bytes(0));
            v.supported = supported;
            if !read {
                v.tracks[0] = None;
            }
            let mut w = WeditUi::new();
            w.begin(v, now);
            assert!(!w.editable(0), "{supported:?} {read}");
            let (info, writable) = w.knob_info(0, &knob);
            assert!(!writable && !info.live, "{supported:?} {read}");
            assert_eq!(info.value, Some(90.0), "the record's value stays");
            assert!(!w.set(0, FREQ, 10.0));
            assert!(w.take_acts().is_empty(), "nothing is sent");
            assert_eq!(w.read_wanted(Some(0), true, now).is_some(), supported != Some(false), "no READ asked of an old Wishes");
        }
        // a READ that says the track takes no edits (a MIDI track)
        let mut d = demo_bytes(0);
        d[5] |= 0b1000;
        let mut w = WeditUi::new();
        w.begin(view_of(&d), now);
        assert!(!w.editable(0));
        // editing off (the app's MIDI reads switched off) = no READ either
        let mut w = live(now);
        assert_eq!(w.read_wanted(Some(0), false, now), None);
    }

    #[test]
    fn the_users_value_is_shown_while_pending_then_the_read_takes_over_and_a_refusal_snaps_back() {
        let t0 = Instant::now();
        let mut w = live(t0);
        let (old, want) = (w.value(0, FREQ).unwrap(), wire_of(FREQ, 50.0));
        assert_eq!(old, 0x5A80);
        assert!(w.set(0, FREQ, 50.0));
        assert_eq!(w.take_acts(), vec![Act::Set { track: 0, item: FREQ, value: want }, Act::DragEnd]);
        assert_eq!((w.value(0, FREQ), w.native(0, FREQ)), (Some(want), Some(50.0)), "the user's value at once");
        // the SET is queued on the DN2: still the user's value a second later
        let mut v = view_of(&demo_bytes(0));
        v.pending.push(PendingSet { ticket: 4, track: 0, item: FREQ, value: want, sent: t0 });
        w.begin(v, t0 + ms(1000));
        assert_eq!(w.value(0, FREQ), Some(want));
        // a READ ends the ticket as refused (a list is open): the old value is back, the reason is shown
        let mut v = view_of(&demo_bytes(0));
        v.last_problem = Some(problem(FREQ, Reason::ListOpen));
        w.begin(v, t0 + ms(1100));
        assert_eq!(w.value(0, FREQ), Some(old));
        assert!(w.note().is_some_and(|n| n.contains("FILTER 2 FREQ") && n.contains("list is open")), "{:?}", w.note());
        // the notice goes after a few seconds
        w.begin(view_of(&demo_bytes(0)), t0 + ms(1100) + NOTE_SHOW);
        assert_eq!(w.note(), None);
    }

    #[test]
    fn a_done_set_shows_the_new_read_and_an_old_refusal_is_not_replayed() {
        let t0 = Instant::now();
        let mut v = view_of(&demo_bytes(0));
        v.last_problem = Some(problem(FREQ, Reason::Locked));
        let mut w = WeditUi::new();
        w.begin(v.clone(), t0);
        assert_eq!(w.note(), None, "a refusal from before the app looked is not shown");
        assert!(w.set(0, FREQ, 50.0));
        let mut d = demo_bytes(0);
        d[31..33].copy_from_slice(&0x3200u16.to_be_bytes());
        let mut v2 = view_of(&d);
        v2.last_problem = v.last_problem;
        w.begin(v2, t0 + ms(2000));
        assert_eq!((w.value(0, FREQ), w.note()), (Some(0x3200), None));
        // a SET that never reached the DN2's list is let go after the longest hold
        assert!(w.set(0, WeditItem::Filter2(F2Item::Res), 9.0));
        let mut v3 = view_of(&d);
        v3.pending.push(PendingSet { ticket: 1, track: 0, item: WeditItem::Filter2(F2Item::Res), value: 9, sent: t0 });
        w.begin(v3.clone(), t0 + ms(2000) + OPT_MAX - ms(1));
        assert_eq!(w.value(0, WeditItem::Filter2(F2Item::Res)), Some(9));
        w.begin(v3, t0 + ms(2000) + OPT_MAX + ms(1));
        assert_eq!(w.value(0, WeditItem::Filter2(F2Item::Res)), Some(20));
    }

    #[test]
    fn a_value_the_dn2_would_refuse_is_not_sent_and_says_why() {
        let mut w = live(Instant::now());
        // TAPE's PGAIN on an insert that is not TAPE
        let mut d = demo_bytes(0);
        d[57] = 10;
        w.begin(view_of(&d), Instant::now());
        assert!(!w.set(0, WeditItem::Insert(InsertField::PGain), 50.0));
        assert!(w.take_acts().is_empty() && w.note().is_some_and(|n| n.contains("TAPE")));
        // ENV2's MODE is 0..1 while ENV2 runs
        assert!(!w.set(0, WeditItem::EnvLfo(EnvItem::Mode), 3.0));
        assert!(w.take_acts().is_empty());
    }

    #[test]
    fn a_step_inside_the_same_whole_value_sends_nothing_and_a_drag_has_no_read_after_each_set() {
        let mut w = live(Instant::now());
        let res = WeditItem::Filter2(F2Item::Res);
        assert!(!w.set(0, res, 20.4), "the READ shows 20 already");
        assert!(w.take_acts().is_empty());
        w.dragging = true;
        assert!(w.set(0, res, 21.2) && w.set(0, res, 22.7));
        let acts = w.take_acts();
        assert_eq!(acts, vec![Act::Set { track: 0, item: res, value: 21 }, Act::Set { track: 0, item: res, value: 22 }], "no end-of-drag READ during the drag");
        assert_eq!(w.native(0, res), Some(22.7), "the knob keeps the float it is dragged at");
        assert!(!w.set(0, res, 22.9) && w.native(0, res) == Some(22.9));
    }

    #[test]
    fn a_kit_item_is_set_on_track_255_from_any_tracks_read() {
        let mut w = live(Instant::now());
        let delay = WeditItem::Kit(KitItem::Delay);
        assert_eq!(w.value(ACTIVE_TRACK, delay), Some(0));
        assert!(w.set(ACTIVE_TRACK, delay, 1.0));
        assert_eq!(w.take_acts()[0], Act::Set { track: ACTIVE_TRACK, item: delay, value: 1 });
        assert_eq!(w.value(ACTIVE_TRACK, WeditItem::Kit(KitItem::DelayP2(2))), Some(80), "page 2 place C");
        assert_eq!(w.value(ACTIVE_TRACK, WeditItem::Kit(KitItem::ReverbP2(1))), Some(90));
        assert_eq!(w.swaps(0), Some([16, 0, 1]));
        assert_eq!(w.insert(0).map(|s| (s.ty, s.mix, s.auto, s.pgain)), Some((2, 90, true, 64)));
    }

    #[test]
    fn the_env2_panel_turns_into_lfo4_by_the_users_rset_at_once() {
        let mut w = live(Instant::now());
        assert_eq!(w.lfo4(0), Some(false));
        let rset = WeditItem::EnvLfo(EnvItem::Rset);
        assert!(w.set(0, rset, 2.0));
        assert_eq!(w.lfo4(0), Some(true));
        assert!(w.set(0, rset, 1.0));
        assert_eq!(w.lfo4(0), Some(false));
    }

    #[test]
    fn a_track_page_asks_for_its_read_once_and_again_when_it_is_missing() {
        let t0 = Instant::now();
        let mut w = WeditUi::new();
        w.begin(WeditView { supported: Some(true), ..WeditView::default() }, t0);
        assert_eq!(w.read_wanted(Some(3), true, t0), Some(3));
        assert_eq!(w.read_wanted(Some(3), true, t0 + ms(100)), None);
        assert_eq!(w.read_wanted(Some(3), true, t0 + READ_RETRY), Some(3), "no READ came in");
        assert_eq!(w.read_wanted(Some(4), true, t0 + READ_RETRY + ms(1)), Some(4), "another track opened");
        assert_eq!(w.read_wanted(None, true, t0 + READ_RETRY * 3), None);
        // a track whose READ is in hand is not asked again
        w.begin(view_of(&demo_bytes(0)), t0);
        assert_eq!(w.read_wanted(Some(0), true, t0), Some(0));
        assert_eq!(w.read_wanted(Some(0), true, t0 + READ_RETRY * 4), None);
        assert_eq!(w.read_wanted(Some(KIT), true, t0), Some(KIT));
    }

    #[derive(Default)]
    struct Rec(RefCell<Vec<crate::wedit_io::WeditJob>>);

    impl WeditSink for Rec {
        fn send_wedit(&self, job: crate::wedit_io::WeditJob) {
            self.0.borrow_mut().push(job);
        }
    }

    #[test]
    fn the_acts_reach_the_client_and_the_kit_poller_waits_during_a_drag() {
        use crate::wedit_io::WeditJob;
        let (client, rec) = (WeditClient::new(), Rec::default());
        let mut w = live(Instant::now());
        w.acts.push(Act::DragStart);
        w.dragging = true;
        assert!(w.set(0, FREQ, 10.0));
        apply(&mut w, &client, &rec);
        assert!(client.kit_poll_should_skip());
        assert_eq!(rec.0.borrow()[0], WeditJob::Set { track: 0, item: FREQ, value: 0x0A00 });
        w.acts.push(Act::DragEnd);
        apply(&mut w, &client, &rec);
        assert!(!client.kit_poll_should_skip());
        assert_eq!(rec.0.borrow().last(), Some(&WeditJob::EndDrag));
    }

    #[test]
    fn the_cells_draw_editable_and_read_only() {
        let now = Instant::now();
        for editable in [true, false] {
            let mut w = if editable { WeditUi::demo(now) } else { WeditUi::new() };
            let k = KnobSpec { label: "MIX".into(), name: "Insert mix".into(), item: WeditItem::Insert(InsertField::Mix), cell: Cell::compact(1.0), min: 0.0, max: 127.0, default: 0.0, names: None, fallback: None, enabled: true, ro_tip: "ro".into() };
            let c = ChoiceSpec { label: "TYPE".into(), item: WeditItem::Insert(InsertField::Type), cell: Cell::compact(1.0), options: insert_options(), short: None, fallback: None, ro_tip: "ro".into(), effects: true };
            let mut h = egui_kittest::Harness::builder().with_size(Vec2::new(400.0, 120.0)).build_ui(|ui| {
                ui.horizontal(|ui| {
                    w.knob(ui, 0, &k);
                    w.choice(ui, 0, &c);
                    w.toggle_named(ui, 0, WeditItem::Insert(InsertField::Auto), "AUTO", ["OFF", "ON"], "ro");
                });
                w.show_note(ui);
            });
            h.run();
        }
    }
}
