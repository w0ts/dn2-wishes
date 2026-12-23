// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Undo and redo of the edits made in this window (the User, 2026-12-19: "implement undo/redo in the app/plugin"; it took
//! the place of the question before a machine change). Pure: what was changed, in which order, what it was before. `undo`
//! carries a step out.
//!
//! - One gesture is one step: a whole drag (also of two values at once), a click, a run of wheel steps on one knob.
//! - A step belongs to the sound it was made on. When the DN2 gets another sound, kit or pattern, the steps of before are
//!   forgotten ([`moved`]): their values would land in something else.
//! - Not in it: mutes, solos, cue, the MASTER level (played live), loading a preset (it has Keep and Discard).

use crate::model::Model;
use crate::restore::{self, LFO_DEP};
use obclient::kit::{NAME_LEN, NAME_OFFSET, SLOT_BASE, TYPE_OFFSET};
use obclient::Kit;
use std::time::{Duration, Instant};
use wishmidi::wedit::{Area, EnvItem, F2Item, InsertField, KitItem, WeditItem, WeditState};

const KEEP: usize = 200;
/// Edits of one value without a press between them are one step while they follow each other this closely (the wheel).
const WHEEL: Duration = Duration::from_millis(700);

/// One value: an Overbridge id (`track` as in `Model::key`) or an item of command 90 (`track` 255 for the kit's).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Key {
    Param { track: u8, id: u16 },
    Wishes { track: u8, item: WeditItem },
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Change {
    pub key: Key,
    pub before: u16,
    pub after: u16,
}

/// A value of a track's sound as the kit holds it, and what to send for it (`None`: only compared).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Stored {
    pub id: u16,
    pub cell: usize,
    pub word: u16,
    pub send: Option<u16>,
}

impl Change {
    /// The DN2 holds what it held: its parameters get whole steps, the app shows the same number.
    fn idle(&self) -> bool {
        match self.key {
            Key::Param { .. } => self.before >> 8 == self.after >> 8,
            Key::Wishes { .. } => self.before == self.after,
        }
    }
}

/// The values a change may move with it on the DN2 (a new effect type brings its own), as they were before.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Follow {
    pub params: Vec<Stored>,
    pub wishes: Vec<(u8, WeditItem, u16)>,
}

/// A track's sound before its machine changed.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Image {
    pub machine: u8,
    pub header: Vec<u8>,
    pub params: Vec<Stored>,
    pub wishes: Vec<(u8, WeditItem, u16)>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum What {
    Values { changes: Vec<Change>, follow: Follow },
    Machine { before: Image, to: u8 },
    /// Route edits by command 88: `done` in order; `back` takes them back, in order.
    Routes { done: Vec<crate::matrix_ui::MatrixEdit>, back: Vec<crate::matrix_ui::MatrixEdit> },
    /// FILTER 1's machine.
    Filter { from: u8, to: u8 },
}

/// The machine and the name of the sound a step was made on; `None` for the kit's values.
pub type Who = Option<(u8, String)>;

pub fn who(m: &Model, track: u8) -> Who {
    Some((m.machine_type(track)?, m.sound_name(track).to_string()))
}

/// What outlives the plugin's window: the history and the kit it belongs to.
#[derive(Debug, Default)]
pub struct Past {
    pub history: History,
    kit: Option<Kit>,
    /// When this window last changed a track.
    ours: [Option<Instant>; 16],
}

/// A change of ours shows in the kit reads this long after it.
const OURS: Duration = Duration::from_secs(5);
/// So many tracks changed at once by somebody else: another pattern or project.
const MANY: u32 = 3;

impl Past {
    pub fn touched(&mut self, track: u8, now: Instant) {
        if let Some(t) = self.ours.get_mut(track as usize) {
            *t = Some(now);
        }
    }

    /// A kit read. The DN2 does not say which pattern plays: another kit name, or many sounds changed at once, is another
    /// one, and the steps would land in it.
    pub fn kit_read(&mut self, kit: &Kit, now: Instant) {
        if let Some(old) = &self.kit {
            let others = (0..16).filter(|t| self.ours[*t].is_none_or(|at| now.saturating_duration_since(at) > OURS)).fold(0u16, |m, t| m | 1 << t);
            if old.name != kit.name || (moved(old, kit) & others).count_ones() >= MANY {
                self.history.clear();
            }
        }
        self.kit = Some(kit.clone());
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Step {
    /// The track it shows on, `None` for the kit's values.
    pub track: Option<u8>,
    pub who: Who,
    pub label: String,
    pub what: What,
    press: u64,
    at: Instant,
}

impl Step {
    pub fn values(track: Option<u8>, who: Who, label: String, change: Change, follow: Follow, now: Instant) -> Step {
        Step { track, who, label, what: What::Values { changes: vec![change], follow }, press: 0, at: now }
    }

    /// `who`: the sound before.
    pub fn machine(track: u8, who: Who, label: String, before: Image, to: u8, now: Instant) -> Step {
        Step { track: Some(track), who, label, what: What::Machine { before, to }, press: 0, at: now }
    }

    pub fn other(track: u8, who: Who, label: String, what: What, now: Instant) -> Step {
        Step { track: Some(track), who, label, what, press: 0, at: now }
    }

    /// Done here, not by [`crate::undo::Restore`]: route edits and FILTER 1's machine.
    pub fn direct(&self) -> bool {
        matches!(self.what, What::Routes { .. } | What::Filter { .. })
    }

    /// Does the track still hold the sound this step was made on (`undo`: the sound it left behind)?
    pub fn fits(&self, m: &Model, undo: bool) -> bool {
        let (Some(t), Some((ty, name))) = (self.track, &self.who) else { return true };
        let ty = match &self.what {
            What::Machine { to, .. } if undo => to,
            _ => ty,
        };
        m.machine_type(t) == Some(*ty) && m.sound_name(t) == name
    }

    /// It ended where it began: nothing to undo.
    fn idle(&self) -> bool {
        matches!(&self.what, What::Values { changes, .. } if changes.iter().all(Change::idle))
    }

    /// Takes a later edit of the same gesture in; gives it back when it is another step.
    fn join(&mut self, new: Step, held: bool) -> Option<Step> {
        let same = self.track == new.track && self.who == new.who;
        let near = new.at.saturating_duration_since(self.at) < WHEEL;
        let press = self.press == new.press;
        let (What::Values { changes, follow }, What::Values { changes: more, .. }) = (&mut self.what, &new.what) else { return Some(new) };
        let known = more.iter().all(|m| changes.iter().any(|c| c.key == m.key));
        if !(same && press && (held || near && known)) {
            return Some(new);
        }
        let What::Values { changes: more, follow: also } = new.what else { return None };
        for m in more {
            match changes.iter_mut().find(|c| c.key == m.key) {
                Some(c) => c.after = m.after,
                None => changes.push(m),
            }
        }
        // the first of a gesture knows how it was before all of it
        for w in also.params {
            if !follow.params.iter().any(|f| f.id == w.id) {
                follow.params.push(w);
            }
        }
        for w in also.wishes {
            if !follow.wishes.iter().any(|f| (f.0, f.1) == (w.0, w.1)) {
                follow.wishes.push(w);
            }
        }
        self.at = new.at;
        None
    }
}

#[derive(Debug, Default)]
pub struct History {
    undo: Vec<Step>,
    redo: Vec<Step>,
    press: u64,
}

impl History {
    /// The pointer was pressed: what follows is another gesture.
    pub fn pressed(&mut self) {
        self.press += 1;
    }

    /// An edit made now; `held`: the pointer is down, or was let go in this frame.
    pub fn add(&mut self, step: Step, held: bool) {
        let step = Step { press: self.press, ..step };
        self.redo.clear();
        let rest = match self.undo.last_mut() {
            Some(last) => last.join(step, held),
            None => Some(step),
        };
        self.undo.extend(rest);
        if self.undo.len() > KEEP {
            self.undo.remove(0);
        }
    }

    pub fn next_undo(&self) -> Option<&Step> {
        self.undo.iter().rev().find(|s| !s.idle())
    }

    pub fn next_redo(&self) -> Option<&Step> {
        self.redo.last()
    }

    /// The step to undo; it can be redone from now on.
    pub fn undo(&mut self) -> Option<Step> {
        while let Some(mut s) = self.undo.pop() {
            if !s.idle() {
                s.press = u64::MAX; // no later edit joins it
                self.redo.push(s.clone());
                return Some(s);
            }
        }
        None
    }

    pub fn redo(&mut self) -> Option<Step> {
        let s = self.redo.pop()?;
        self.undo.push(s.clone());
        Some(s)
    }

    pub fn clear(&mut self) {
        self.undo.clear();
        self.redo.clear();
    }

    /// The track (`None`: the kit) holds something else now.
    pub fn forget(&mut self, track: Option<u8>) {
        self.undo.retain(|s| s.track != track);
        self.redo.retain(|s| s.track != track);
    }
}

/// The items that a change of `item` may move with it, `item` a type or a mode.
fn followers(item: WeditItem) -> Vec<WeditItem> {
    match item {
        WeditItem::Filter2(F2Item::Type) => F2Item::ALL.into_iter().map(WeditItem::Filter2).collect(),
        WeditItem::EnvLfo(EnvItem::Rset) => EnvItem::ALL.into_iter().map(WeditItem::EnvLfo).collect(),
        WeditItem::Insert(InsertField::Type) => InsertField::ALL.into_iter().map(WeditItem::Insert).collect(),
        WeditItem::FxSwap(s) => vec![item, WeditItem::FxAmount(s)],
        WeditItem::Kit(KitItem::Delay) => (1..=4).map(|p| WeditItem::Kit(KitItem::DelayP2(p))).chain([item]).collect(),
        WeditItem::Kit(KitItem::Reverb) => (0..=2).map(|p| WeditItem::Kit(KitItem::ReverbP2(p))).chain([item]).collect(),
        _ => Vec::new(),
    }
}

/// A type or a mode: it goes before the values that hang on it.
pub fn leads(item: WeditItem) -> bool {
    !followers(item).is_empty()
}

fn read(st: &WeditState, track: u8, items: impl IntoIterator<Item = WeditItem>) -> Vec<(u8, WeditItem, u16)> {
    // a value the DN2 would not take (an unused field) is none to put back
    items.into_iter().filter_map(|i| Some((track, i, crate::wedit_ui::state_value(st, i)?))).filter(|(_, i, v)| i.check_for(*v, st).is_ok()).collect()
}

/// What to put back beside `item` itself when its change is undone.
pub fn follow_of(st: &WeditState, track: u8, item: WeditItem) -> Follow {
    Follow { params: Vec::new(), wishes: read(st, track, followers(item).into_iter().filter(|i| *i != item)) }
}

/// Every item of a track's own.
pub fn all_wishes(st: &WeditState, track: u8) -> Vec<(u8, WeditItem, u16)> {
    let items = (0..=4u8).flat_map(|a| (0..=18u8).filter_map(move |c| WeditItem::from_codes(a, c)));
    read(st, track, items.filter(|i| i.area() != Area::KitFx))
}

/// A track's sound as it is now: what brings it back after a machine change. `st`: its last READ, with Wishes.
pub fn image(m: &Model, track: u8, st: Option<&WeditState>) -> Result<Image, String> {
    let plan = restore::plan(&m.kit, track, false)?;
    let mut params: Vec<Stored> = plan.writes.iter().filter(|w| w.id != obclient::send::ID_TRACK_LEVEL).map(|w| Stored { id: w.id, cell: w.cell, word: w.word, send: Some(w.value) }).collect();
    if plan.machine_type != obclient::machines::MIDI {
        // an LFO's depth: the kit holds its stored form, the knob is what can be sent
        params.extend(LFO_DEP.iter().filter_map(|id| {
            let cell = obclient::layout::common_cell(*id)?;
            Some(Stored { id: *id, cell, word: m.kit.cell_word(track as usize, cell)?, send: m.current(track, *id) })
        }));
    }
    Ok(Image { machine: plan.machine_type, header: plan.header, params, wishes: st.map(|s| all_wishes(s, track)).unwrap_or_default() })
}

/// The machine's other values, when `id` is the selector that decides what they are (a drum's TYPE).
pub fn follow_of_param(m: &Model, track: u8, id: u16) -> Follow {
    let Some(ty) = m.machine_type(track) else { return Follow::default() };
    if m.catalog().machine(ty).and_then(|i| i.selector.as_ref()).map(|s| s.id) != Some(id) {
        return Follow::default();
    }
    let cells = restore::machine_cells(m.catalog(), ty).into_iter().filter(|(i, _)| *i != id);
    let params = cells.filter_map(|(id, cell)| m.value_at(track, id, Some(cell)).map(|(v, _)| Stored { id, cell, word: v, send: Some(v) })).collect();
    Follow { params, wishes: Vec::new() }
}

/// The tracks whose sound differs between two reads of the kit. Left out is what moves by itself on Wishes: the link lane and
/// the LFO depths' stored form.
pub fn moved(a: &Kit, b: &Kit) -> u16 {
    let own = |at: usize| obclient::wishes::LINK_CELLS.contains(&at) || LFO_DEP.iter().any(|id| obclient::layout::common_cell(*id) == Some(at));
    let differs = |t: usize| {
        let (Some(x), Some(y)) = (a.sounds.get(t), b.sounds.get(t)) else { return true };
        let (p, q) = (x.raw(), y.raw());
        let name = NAME_OFFSET..NAME_OFFSET + NAME_LEN;
        let cells = (SLOT_BASE..TYPE_OFFSET).step_by(2).any(|at| !own(at) && p[at..at + 2] != q[at..at + 2]);
        p[name.clone()] != q[name] || p[TYPE_OFFSET] != q[TYPE_OFFSET] || cells
    };
    (0..16).filter(|t| differs(*t)).fold(0u16, |m, t| m | 1 << t)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn edit(track: u8, id: u16, before: u16, after: u16, now: Instant) -> Step {
        let c = Change { key: Key::Param { track, id }, before: before << 8, after: after << 8 };
        Step::values(Some(track), Some((0, "A".into())), format!("{id}"), c, Follow::default(), now)
    }

    fn changes(s: &Step) -> Vec<(u16, u16)> {
        let What::Values { changes, .. } = &s.what else { panic!("{s:?}") };
        changes.iter().map(|c| (c.before >> 8, c.after >> 8)).collect()
    }

    fn ms(n: u64) -> Duration {
        Duration::from_millis(n)
    }

    #[test]
    fn a_drag_is_one_step_and_the_next_press_another() {
        let (mut h, t) = (History::default(), Instant::now());
        h.pressed();
        h.add(edit(1, 7, 10, 20, t), true);
        h.add(edit(1, 8, 50, 40, t + ms(20)), true); // two values at once (an envelope's point)
        h.add(edit(1, 7, 20, 30, t + ms(5000)), true); // held still for a while
        h.pressed();
        h.add(edit(1, 7, 30, 31, t + ms(5100)), true);
        assert_eq!(changes(&h.undo().unwrap()), [(30, 31)]);
        assert_eq!(changes(&h.undo().unwrap()), [(10, 30), (50, 40)]);
        assert!(h.undo().is_none());
        assert_eq!(changes(&h.redo().unwrap()), [(10, 30), (50, 40)]);
        assert_eq!(changes(&h.redo().unwrap()), [(30, 31)]);
        assert!(h.redo().is_none());
    }

    #[test]
    fn wheel_steps_join_while_they_follow_each_other() {
        let (mut h, t) = (History::default(), Instant::now());
        h.add(edit(1, 7, 10, 11, t), false);
        h.add(edit(1, 7, 11, 12, t + ms(300)), false);
        h.add(edit(1, 8, 1, 2, t + ms(400)), false); // another knob
        h.add(edit(1, 8, 2, 3, t + ms(2000)), false); // a pause
        assert_eq!((0..4).map_while(|_| h.undo()).map(|s| changes(&s)).collect::<Vec<_>>(), [vec![(2, 3)], vec![(1, 2)], vec![(10, 12)]]);
    }

    #[test]
    fn a_new_edit_ends_redo_and_an_undone_step_takes_nothing_in() {
        let (mut h, t) = (History::default(), Instant::now());
        h.add(edit(1, 7, 10, 11, t), false);
        h.undo();
        h.redo();
        h.add(edit(1, 7, 11, 12, t + ms(10)), false);
        assert_eq!(changes(h.next_undo().unwrap()), [(11, 12)], "a step undone once takes nothing in");
        h.undo();
        assert!(h.next_redo().is_some());
        h.add(edit(2, 7, 1, 2, t + ms(20)), false);
        assert!(h.next_redo().is_none());
    }

    #[test]
    fn a_step_that_ended_where_it_began_is_passed_over() {
        let (mut h, t) = (History::default(), Instant::now());
        h.add(edit(1, 7, 10, 11, t), false);
        h.pressed();
        h.add(edit(1, 9, 5, 6, t), true);
        h.add(edit(1, 9, 6, 5, t), true);
        assert_eq!(h.next_undo().unwrap().label, "7");
        assert_eq!(h.undo().unwrap().label, "7");
        assert!(h.undo().is_none());
    }

    #[test]
    fn another_sound_on_a_track_forgets_its_steps_only() {
        let (mut h, t) = (History::default(), Instant::now());
        h.add(edit(1, 7, 10, 11, t), false);
        h.add(edit(2, 7, 10, 11, t), false);
        h.forget(Some(2));
        assert_eq!(h.undo().unwrap().track, Some(1));
        h.forget(Some(1));
        assert!(h.next_redo().is_none());
    }

    const RAW: &[u8] = include_bytes!("../../../testdata/kit_probe.raw");

    /// The test kit with one byte changed at each place.
    fn with(places: &[usize]) -> Kit {
        let mut r = RAW.to_vec();
        places.iter().for_each(|at| r[*at] ^= 1);
        Kit::parse(&r).unwrap()
    }

    fn rec(t: usize) -> usize {
        obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * t
    }

    #[test]
    fn moved_sees_a_value_and_a_name_but_not_what_wishes_moves_itself() {
        let m = |at: usize| moved(&with(&[]), &with(&[at]));
        assert_eq!(moved(&with(&[]), &with(&[])), 0);
        assert_eq!(m(rec(3) + SLOT_BASE + 2 * 30), 1 << 3);
        assert_eq!(m(rec(5) + NAME_OFFSET), 1 << 5);
        assert_eq!(m(rec(4) + obclient::wishes::LINK_CELLS[0]), 0);
        assert_eq!(m(rec(4) + obclient::layout::common_cell(LFO_DEP[0]).unwrap()), 0);
    }

    #[test]
    fn another_pattern_empties_the_history_and_our_own_edits_do_not() {
        let t = Instant::now();
        let places = [2, 3, 4].map(|k| rec(k) + SLOT_BASE + 60);
        let past = |ours: &[u8]| {
            let mut p = Past::default();
            p.kit_read(&with(&[]), t);
            p.history.add(edit(1, 7, 10, 11, t), false);
            ours.iter().for_each(|k| p.touched(*k, t));
            p.kit_read(&with(&places), t + ms(2000));
            p.history.next_undo().is_some()
        };
        assert!(!past(&[]), "three sounds moved at once: another pattern");
        assert!(past(&[3]), "one of the three was ours: two knobs turned on the DN2");
    }

    #[test]
    fn a_step_fits_only_the_sound_it_was_made_on() {
        let m = Model::new(with(&[]));
        let own = who(&m, 2);
        let ty = m.machine_type(2).unwrap();
        let c = Change { key: Key::Param { track: 2, id: 7 }, before: 0, after: 256 };
        let on = |who: Who| Step::values(Some(2), who, String::new(), c.clone(), Follow::default(), Instant::now());
        assert!(on(own.clone()).fits(&m, true) && !on(Some((ty, "ELSE".into()))).fits(&m, true) && !on(Some((ty ^ 1, m.sound_name(2).into()))).fits(&m, true));
        // a machine change: undone from the new machine, redone from the old one
        let s = Step::machine(2, own, String::new(), image(&m, 2, None).unwrap(), 0x20, Instant::now());
        assert!(!s.fits(&m, true) && s.fits(&m, false));
    }

    #[test]
    fn a_type_takes_its_values_along() {
        let st = crate::wedit_ui::demo_state(0);
        let f = follow_of(&st, 0, WeditItem::Insert(InsertField::Type));
        assert!(f.wishes.iter().any(|w| w.1 == WeditItem::Insert(InsertField::Mix)) && !f.wishes.iter().any(|w| w.1 == WeditItem::Insert(InsertField::Type)));
        assert!(follow_of(&st, 0, WeditItem::Insert(InsertField::Mix)).wishes.is_empty());
        let all = all_wishes(&st, 0);
        assert!(all.iter().all(|w| w.1.area() != Area::KitFx) && all.iter().any(|w| w.1 == WeditItem::Filter2(F2Item::Freq)));
    }
}
