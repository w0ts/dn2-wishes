// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What the FX area shows besides stock's own knobs: the track's INSERT slot and the FX 1/3 swap picks.
//!
//! The swap picks are in the sound's wishes record (`WT_FX1`, decoded with the rest of it) and in command 90's READ.
//! The INSERT slot is per project in dn2-wishes' `ins.c`: no record the app reads holds it, only the READ's bytes
//! 57..67 (`InsertState::from_view`, shown by `WeditUi::insert`); without a READ the panel says "not readable yet".

use crate::model::Model;
use crate::wpoll::View;
use crate::pixicons::{self, Icon};
use serde_json::Value;
use std::sync::OnceLock;
use wishmidi::wedit::{InsertField, InsertState as ReadState, InsertView};

/// The panel's note while there is nothing to read.
pub const NOT_READABLE: &str = "needs Wishes 2.0 on the DN2";

/// [`InsertState::state`]: it runs; it does not fit in the DSP's memory.
pub const RUNS: u8 = 2;
pub const FULL: u8 = 3;
/// What a refused effect does, in words.
pub const NO_ROOM: &str = "no room on the DN2, bypassed";

/// dn2-wishes' effects and icons (`tools/sync_inserts.py`).
pub fn table() -> &'static Value {
    static JSON: OnceLock<Value> = OnceLock::new();
    JSON.get_or_init(|| serde_json::from_str(include_str!("../../../design/inserts.json")).expect("design/inserts.json is valid"))
}

/// One knob or switch of an effect's page on the DN2.
#[derive(Debug, Clone, PartialEq)]
pub struct Place {
    pub label: String,
    pub field: InsertField,
    pub default: u8,
    /// It knows only 0 and 127.
    pub switch: bool,
    /// What the DN2 writes for each value 0..=127.
    pub texts: Vec<String>,
}

/// One effect: the INSERT's and the FX swaps' lists share the numbers.
#[derive(Debug, Clone, PartialEq)]
pub struct Effect {
    pub ty: u8,
    pub name: String,
    pub icon: Option<Icon>,
    pub places: Vec<Place>,
}

fn place(v: &Value) -> Option<Place> {
    let field = match v["field"].as_str()? {
        "AUTO" => InsertField::Auto,
        "PGAIN" => InsertField::PGain,
        k => InsertField::k(k.strip_prefix('K')?.parse().ok()?)?,
    };
    Some(Place {
        label: v["label"].as_str()?.to_string(),
        field,
        default: v["default"].as_u64()?.try_into().ok()?,
        switch: v["switch"].as_bool().unwrap_or(false),
        texts: v["texts"].as_str()?.split('|').map(str::to_string).collect(),
    })
}

/// Every effect, in the order of the DN2's own list (OFF first, then by name).
pub fn effects() -> &'static [Effect] {
    static ALL: OnceLock<Vec<Effect>> = OnceLock::new();
    ALL.get_or_init(|| {
        let one = |ty: &Value| {
            let ty: u8 = ty.as_u64()?.try_into().ok()?;
            let e = &table()["types"][ty.to_string()];
            let places = e["places"].as_array()?.iter().map(place).collect::<Option<_>>()?;
            Some(Effect { ty, name: e["name"].as_str()?.to_string(), icon: pixicons::from_json(&e["icon"]), places })
        };
        table()["order"].as_array().into_iter().flatten().map(|t| one(t).expect("design/inserts.json has every effect")).collect()
    })
}

pub fn effect(ty: u8) -> Option<&'static Effect> {
    effects().iter().find(|e| e.ty == ty)
}

/// A type number as a name.
pub fn type_name(n: u8) -> String {
    effect(n).map(|e| e.name.clone()).unwrap_or_else(|| format!("#{n}"))
}

/// One track's INSERT slot 0, as the WISHES EDIT READ gives it (bytes 57..67).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct InsertState {
    pub ty: u8,
    /// 0 OFF, 1 MIX 0 sent as OFF, 2 runs, 3 FULL (`ins_slot_state`).
    pub state: u8,
    pub mix: u8,
    pub k: [u8; 6],
    pub auto: bool,
    pub pgain: u8,
}

impl InsertState {
    /// The slot as the track's last READ shows it.
    pub fn from_view(v: &InsertView) -> InsertState {
        let state = match v.state {
            ReadState::Off => 0,
            ReadState::MixZeroAsOff => 1,
            ReadState::Runs => 2,
            ReadState::Full => 3,
            ReadState::Other(b) => b,
        };
        InsertState { ty: v.ty, state, mix: v.mix, k: v.k, auto: v.auto != 0, pgain: v.pgain }
    }

    /// The slot's state in words.
    pub fn state_text(&self) -> &'static str {
        match self.state {
            0 => "off",
            1 => "turn MIX up to hear it",
            RUNS => "runs",
            FULL => NO_ROOM,
            _ => "?",
        }
    }
}

/// The track's FX 1/3 swap picks (A BR, B OVER, C SRR; 0 = stock): known once the record is read, or when the sound
/// has none (all stock); `None` while it is being read or the read failed.
pub fn fx_swaps(m: &Model, track: u8) -> Option<[u8; 3]> {
    match m.wishes_view(track) {
        View::Got(d) => Some(d.fx1),
        View::NoLink => Some([0; 3]),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_read_makes_the_slot() {
        let v = InsertView { ty: 15, state: ReadState::Runs, mix: 80, k: [1, 2, 3, 4, 5, 6], auto: 127, pgain: 60 };
        let s = InsertState::from_view(&v);
        assert_eq!((type_name(s.ty).as_str(), s.state_text(), s.mix, s.k[5], s.auto, s.pgain), ("FLNG", "runs", 80, 6, true, 60));
        assert!(!InsertState::from_view(&InsertView { auto: 0, ..v }).auto);
        assert_eq!(InsertState::from_view(&InsertView { state: ReadState::Other(9), ..v }).state_text(), "?");
    }

    #[test]
    fn every_effect_has_its_name_icon_and_the_dn2s_texts() {
        let all = effects();
        assert_eq!(all.len(), 17);
        assert!((0..17).all(|t| effect(t).is_some()));
        assert_eq!(all.iter().map(|e| e.name.as_str()).take(4).collect::<Vec<_>>(), ["OFF", "CHOR", "DIST", "FDN8"], "the DN2's order");
        for e in all {
            assert!(e.icon.is_some(), "{}", e.name);
            assert_eq!(e.places.is_empty(), e.ty == 0, "{}", e.name);
            assert!(e.places.len() <= 8, "{}: the panel has room for eight", e.name);
            for p in &e.places {
                assert_eq!(p.texts.len(), 128, "{} {}", e.name, p.label);
                assert!(p.default <= 127 && (!p.switch || p.default == 0), "{} {}", e.name, p.label);
            }
        }
    }

    #[test]
    fn a_place_is_the_field_the_dn2_stores_it_in() {
        let fields = |t: u8| effect(t).unwrap().places.iter().map(|p| (p.label.as_str(), p.field)).collect::<Vec<_>>();
        use InsertField::*;
        assert_eq!(fields(1), [("DRIV", K1), ("TONE", K2), ("BIAS", K3), ("PRE", K4), ("PGAIN", K6), ("AUTO", Auto), ("GATE", K5)], "FUZZ");
        assert_eq!(fields(15), [("DLY", K2), ("DPTH", K1), ("RATE", K3), ("FDBK", K4)], "FLNG shows DLY first");
        assert_eq!(fields(9), [("BAND", K2), ("TONE", K3), ("OCT", K4)], "SUB's first field is not on its page");
        let tape = effect(2).unwrap();
        assert_eq!(tape.places.iter().find(|p| p.field == PGain).map(|p| (p.default, p.texts[64].as_str(), p.texts[32].as_str())), Some((64, "0dB", "-32")));
    }

}
