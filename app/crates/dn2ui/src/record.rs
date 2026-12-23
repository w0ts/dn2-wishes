// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Writes the edits of one frame into the history (`history`), with what each value was before. Called before the model takes
//! the new value.

use crate::history::{follow_of_param, who, Change, Follow, Key, Past, Step};
use crate::model::{Model, KIT_TRACK};
use crate::wedit_ui::{Edit, KIT};
use std::sync::{Arc, Mutex};
use std::time::Instant;

pub struct Rec<'a> {
    past: &'a Arc<Mutex<Past>>,
    held: bool,
    now: Instant,
}

impl<'a> Rec<'a> {
    /// Once per frame and place; a press in this frame begins another gesture.
    pub fn new(ctx: &egui::Context, past: &'a Arc<Mutex<Past>>, now: Instant) -> Rec<'a> {
        Rec { past, held: ctx.input(|i| i.pointer.any_down() || i.pointer.any_released()), now }
    }

    fn add(&self, m: &Model, track: Option<u8>, label: String, change: Change, follow: Follow) {
        let mut p = self.past.lock().unwrap_or_else(|p| p.into_inner());
        if let Some(t) = track {
            p.touched(t, self.now);
        }
        let label = track.map_or(label.clone(), |t| format!("T{} {label}", t + 1));
        p.history.add(Step::values(track, track.and_then(|t| who(m, t)), label, change, follow, self.now), self.held);
    }

    /// An Overbridge value about to change. A value that is not known (an LFO's depth nobody sent yet) cannot be put back.
    pub fn param(&self, m: &Model, track: u8, id: u16, after: u16) {
        let key = Model::key(track, id);
        let Some(before) = m.current(track, id) else { return };
        let change = Change { key: Key::Param { track: key.0, id }, before, after: u16::from(crate::sent::step(after)) << 8 };
        let own = (key.0 != KIT_TRACK).then_some(track);
        let follow = own.map(|t| follow_of_param(m, t, id)).unwrap_or_default();
        self.add(m, own, m.param_label(track, id), change, follow);
    }

    pub fn wishes(&self, m: &Model, edits: Vec<(Edit, Follow)>) {
        for ((track, item, before, after), follow) in edits {
            let change = Change { key: Key::Wishes { track, item }, before, after };
            self.add(m, (track != KIT).then_some(track), item.name(), change, follow);
        }
    }
}
