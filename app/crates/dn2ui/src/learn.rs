// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Parameter ids learned live for engines the app does not know (the generic view), kept per machine type.
//!
//! The pairing rule (`Model`): a `30 05` message for a track of an unknown engine names an id the tables do not
//! know; if exactly one machine slot (25..64) of that track differs between the kit read before and the kit read
//! after, the id belongs to that slot. Pairs are saved in a small JSON file next to the app's settings, never in
//! `design/params.json`: `{"99": {"0x0123": 40}}` = machine type 99, id 0x0123 = slot 40.

use serde_json::{Map, Value};
use std::collections::BTreeMap;
use std::path::{Path, PathBuf};

#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Learned {
    /// machine type -> (id -> slot)
    map: BTreeMap<u8, BTreeMap<u16, i32>>,
    dirty: bool,
}

impl Learned {
    pub fn slot_for_id(&self, machine_type: u8, id: u16) -> Option<i32> {
        self.map.get(&machine_type)?.get(&id).copied()
    }

    pub fn id_for_slot(&self, machine_type: u8, slot: i32) -> Option<u16> {
        self.map.get(&machine_type)?.iter().find(|(_, s)| **s == slot).map(|(id, _)| *id)
    }

    /// Learn one pair; refused (false) when the slot already has another id or the id another slot.
    pub fn insert(&mut self, machine_type: u8, id: u16, slot: i32) -> bool {
        if self.id_for_slot(machine_type, slot).is_some_and(|i| i != id) || self.slot_for_id(machine_type, id).is_some_and(|s| s != slot) {
            return false;
        }
        if self.slot_for_id(machine_type, id).is_none() {
            self.map.entry(machine_type).or_default().insert(id, slot);
            self.dirty = true;
        }
        true
    }

    pub fn len(&self) -> usize {
        self.map.values().map(BTreeMap::len).sum()
    }

    /// True once after a new pair: the caller saves.
    pub fn take_dirty(&mut self) -> bool {
        std::mem::take(&mut self.dirty)
    }

    pub fn to_json(&self) -> String {
        let mut root = Map::new();
        for (t, ids) in &self.map {
            let inner: Map<String, Value> = ids.iter().map(|(id, s)| (format!("{id:#06x}"), Value::from(*s))).collect();
            root.insert(t.to_string(), Value::Object(inner));
        }
        serde_json::to_string_pretty(&Value::Object(root)).unwrap_or_else(|_| "{}".to_string())
    }

    pub fn from_json(s: &str) -> Result<Learned, String> {
        let v: Value = serde_json::from_str(s).map_err(|e| e.to_string())?;
        let obj = v.as_object().ok_or("learned ids: not an object")?;
        let mut out = Learned::default();
        for (t, ids) in obj {
            let t: u8 = t.parse().map_err(|_| format!("machine type {t}"))?;
            for (id, slot) in ids.as_object().ok_or("learned ids: a type is not an object")? {
                let id = u16::from_str_radix(id.trim_start_matches("0x"), 16).map_err(|_| format!("id {id}"))?;
                let slot = slot.as_i64().filter(|s| (25..=64).contains(s)).ok_or_else(|| format!("slot of id {id:#06x}"))? as i32;
                out.insert(t, id, slot);
            }
        }
        out.dirty = false;
        Ok(out)
    }

    /// Missing file = nothing learned yet; a damaged file is reported and ignored (never overwritten silently: the
    /// caller saves only after a new pair).
    pub fn load(path: &Path) -> Learned {
        match std::fs::read_to_string(path) {
            Ok(s) => Learned::from_json(&s).unwrap_or_else(|e| {
                eprintln!("{}: {e}; starting with no learned ids", path.display());
                Learned::default()
            }),
            Err(_) => Learned::default(),
        }
    }

    pub fn save(&self, path: &Path) -> Result<(), String> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir).map_err(|e| format!("{}: {e}", dir.display()))?;
        }
        std::fs::write(path, self.to_json()).map_err(|e| format!("{}: {e}", path.display()))
    }
}

/// Next to the app's settings: `~/Library/Application Support/Wishes/learned-ids.json` (macOS).
pub fn default_path() -> Option<PathBuf> {
    Some(dn2d::sys::user_data().join(dn2d::paths::DATA).join("learned-ids.json"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pairs_are_one_to_one() {
        let mut l = Learned::default();
        assert!(l.insert(99, 0x123, 40));
        assert!(l.insert(99, 0x123, 40), "the same pair again is fine");
        assert!(!l.insert(99, 0x124, 40), "slot taken");
        assert!(!l.insert(99, 0x123, 41), "id taken");
        assert!(l.insert(98, 0x124, 40), "another machine type is another table");
        assert_eq!((l.slot_for_id(99, 0x123), l.id_for_slot(99, 40), l.len()), (Some(40), Some(0x123), 2));
    }

    #[test]
    fn json_round_trip_through_a_file() {
        let mut l = Learned::default();
        l.insert(99, 0x123, 40);
        l.insert(99, 0x0fe, 25);
        l.insert(7, 0x200, 64);
        assert!(l.take_dirty() && !l.take_dirty());
        let dir = std::env::temp_dir().join(format!("dn2app-learn-test-{}", std::process::id()));
        let path = dir.join("nested/learned-ids.json");
        l.save(&path).unwrap();
        let back = Learned::load(&path);
        assert_eq!(back, l);
        assert!(std::fs::read_to_string(&path).unwrap().contains("\"0x0123\": 40"));
        std::fs::remove_dir_all(&dir).unwrap();
        // no file: nothing learned
        assert_eq!(Learned::load(&path).len(), 0);
    }

    #[test]
    fn a_damaged_file_gives_an_error_not_pairs() {
        assert!(Learned::from_json("[1,2]").is_err());
        assert!(Learned::from_json(r#"{"99": {"0x0123": 3}}"#).is_err(), "slot outside 25..64");
        assert!(Learned::from_json(r#"{"x": {}}"#).is_err());
    }
}
