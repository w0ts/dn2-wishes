// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! When the app asks the DN2 what its lamps hold and what of it does not fit (`wishmidi::lamps`, ~0.1 s of reading): when
//! the link comes up, a moment after a machine or an effect changed (the DN2 copies it in first), and now and then.

use crate::model::Model;
use crate::wedit_ui::WeditUi;
use std::time::{Duration, Instant};
use wishmidi::wedit::{InsertField, KitItem, ACTIVE_TRACK};
use wishmidi::WeditItem;

/// The DN2 has copied a newly picked machine or effect in, or refused it.
const SETTLE: Duration = Duration::from_millis(900);
/// Picks made on the DN2 itself on tracks the app does not read.
const EVERY: Duration = Duration::from_secs(10);
/// No answer at all (the port went away): asked again.
const LOST: Duration = Duration::from_secs(20);

/// The machines of all tracks and the effects the app knows of.
pub fn uses(m: &Model, w: &WeditUi) -> Vec<u16> {
    let machines = m.kit.sounds.iter().map(|s| s.machine_type.into());
    let kit = [KitItem::Chorus, KitItem::Delay, KitItem::Reverb].map(|k| w.value(ACTIVE_TRACK, WeditItem::Kit(k)).unwrap_or(0));
    let tracks = (0..16u8).flat_map(|t| {
        let insert = w.value(t, WeditItem::Insert(InsertField::Type)).unwrap_or(0);
        std::iter::once(insert).chain(w.swaps(t).unwrap_or_default().map(u16::from))
    });
    machines.chain(kit).chain(tracks).collect()
}

#[derive(Default)]
pub struct LampsPoll {
    uses: Vec<u16>,
    at: Option<Instant>,
    asked: Option<Instant>,
    none: bool,
}

impl LampsPoll {
    /// Once a frame: is it time to ask?
    pub fn due(&mut self, uses: Vec<u16>, now: Instant) -> bool {
        if uses != self.uses {
            let first = self.uses.is_empty();
            self.uses = uses;
            self.at = Some(if first { now } else { now + SETTLE });
        }
        let waiting = self.asked.is_some_and(|t| now < t + LOST);
        if self.none || waiting || !self.at.is_some_and(|t| now >= t) {
            return false;
        }
        (self.asked, self.at) = (Some(now), Some(now + EVERY));
        true
    }

    /// The answer came; `lamps`: this firmware has them.
    pub fn answered(&mut self, lamps: bool) {
        (self.asked, self.none) = (None, !lamps);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn it_asks_at_once_then_after_a_change_and_now_and_then() {
        let (mut p, t) = (LampsPoll::default(), Instant::now());
        let s = Duration::from_secs_f32;
        assert!(p.due(vec![1], t));
        assert!(!p.due(vec![2], t + s(1.0)), "one question at a time");
        p.answered(true);
        assert!(!p.due(vec![2], t + s(1.5)), "the DN2 copies it in first");
        assert!(p.due(vec![2], t + s(2.0)));
        p.answered(true);
        assert!(!p.due(vec![2], t + s(11.0)));
        assert!(p.due(vec![2], t + s(12.1)));
        assert!(!p.due(vec![2], t + s(30.0)));
        assert!(p.due(vec![2], t + s(33.0)), "no answer came");
    }

    #[test]
    fn a_firmware_without_lamps_is_asked_once() {
        let (mut p, t) = (LampsPoll::default(), Instant::now());
        assert!(p.due(vec![1], t));
        p.answered(false);
        assert!(!p.due(vec![2], t + Duration::from_secs(60)));
    }
}
