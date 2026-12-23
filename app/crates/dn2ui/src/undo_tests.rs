// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The part by command 90, against a simulated READ: types first, then what differs under them.

use super::*;
use crate::history::{all_wishes, follow_of, Follow};
use crate::wedit_io::WeditView;
use crate::wedit_ui::{demo_state, Act};
use obclient::Kit;
use wishmidi::wedit::{InsertField, WeditState};

const TYPE: WeditItem = WeditItem::Insert(InsertField::Type);
const MIX: WeditItem = WeditItem::Insert(InsertField::Mix);

/// A DN2 that holds the INSERT of one track: a TYPE pick sets MIX 0 and its own K1-6.
struct Sim {
    st: WeditState,
    w: WeditUi,
    rev: u64,
    sets: Vec<(WeditItem, u16)>,
    /// Refuses this item.
    refuse: Option<WeditItem>,
}

impl Sim {
    fn new() -> Sim {
        Sim { st: demo_state(0), w: WeditUi::new(), rev: 1, sets: Vec::new(), refuse: None }
    }

    fn set(&mut self, item: WeditItem, v: u16) {
        self.sets.push((item, v));
        if self.refuse == Some(item) {
            return;
        }
        let i = &mut self.st.insert;
        match item {
            WeditItem::Insert(InsertField::Type) => (i.ty, i.mix, i.k) = (v as u8, 0, [9; 6]),
            WeditItem::Insert(InsertField::Mix) => i.mix = v as u8,
            WeditItem::Insert(InsertField::Auto) => i.auto = v as u8,
            WeditItem::Insert(InsertField::PGain) => i.pgain = v as u8,
            WeditItem::Insert(k) => i.k[k as usize - 1] = v as u8,
            _ => panic!("{item:?}"),
        }
    }

    fn begin(&mut self, now: Instant) {
        let mut v = WeditView { supported: Some(true), rev: self.rev, ..WeditView::default() };
        v.tracks[0] = Some(self.st.clone());
        self.w.begin(v, now);
    }

    /// Runs `r` to its end, 20 ms a frame.
    fn run(&mut self, mut r: Restore) -> String {
        let m = Model::new(Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap());
        let mut now = Instant::now();
        for _ in 0..1000 {
            now += Duration::from_millis(20);
            self.begin(now);
            let d = r.tick(now, &m, &mut self.w, false);
            for a in self.w.take_acts() {
                if let Act::Set { item, value, .. } = a {
                    self.set(item, value);
                }
            }
            self.rev += u64::from(d.read.is_some());
            if let Some(t) = d.done {
                return t;
            }
        }
        panic!("it never ended")
    }
}

fn pick(st: &WeditState, to: u16) -> Step {
    let c = Change { key: Key::Wishes { track: 0, item: TYPE }, before: st.insert.ty.into(), after: to };
    Step::values(Some(0), None, "T1 INSERT TYPE".into(), c, follow_of(st, 0, TYPE), Instant::now())
}

#[test]
fn an_undone_type_brings_its_values_back_after_it() {
    let mut s = Sim::new();
    let old = s.st.clone();
    let step = pick(&old, 12);
    s.set(TYPE, 12);
    s.sets.clear();
    assert_ne!(s.st, old);
    assert_eq!(s.run(Restore::undo(&step)), "Undo: T1 INSERT TYPE");
    assert_eq!(s.st.insert, old.insert);
    assert_eq!(s.sets[0], (TYPE, old.insert.ty.into()));
    assert!(s.sets[1..].iter().all(|(i, _)| *i != TYPE));
    s.sets.clear();
    s.run(Restore::redo(&step, None).unwrap());
    assert_eq!((s.st.insert.ty, s.sets.len()), (12, 1));
}

#[test]
fn a_refused_value_is_named() {
    let mut s = Sim::new();
    let step = pick(&s.st.clone(), 12);
    s.set(TYPE, 12);
    s.refuse = Some(MIX);
    assert_eq!(s.run(Restore::undo(&step)), format!("Undo: T1 INSERT TYPE, but not: {}", MIX.name()));
}

#[test]
fn a_plain_knob_goes_back_at_once() {
    let mut s = Sim::new();
    let c = Change { key: Key::Wishes { track: 0, item: MIX }, before: 33, after: s.st.insert.mix.into() };
    let step = Step::values(Some(0), None, "T1 INSERT MIX".into(), c, Follow::default(), Instant::now());
    s.run(Restore::undo(&step));
    assert_eq!((s.st.insert.mix, s.sets.len()), (33, 1));
}

#[test]
fn every_item_of_a_track_can_be_put_back() {
    let st = demo_state(0);
    assert!(all_wishes(&st, 0).iter().all(|(_, i, v)| i.check_for(*v, &st).is_ok()));
}
