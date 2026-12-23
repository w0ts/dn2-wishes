// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--usb-restore-track`'s plan, from a saved kit alone: the sound header first (machine type, filter type, the
//! header's settings and modulation entries, name), then every cell of the track that has a known id, then the
//! track level. Pure: the tests check it without a DN2.

use obclient::send::{kit_fx_cell, track_level_cell, ID_TRACK_LEVEL, NO_WRITE_IDS};
use obclient::{layout, Catalog, Kit};
use std::collections::BTreeSet;

/// LFO DEP: the cell holds the stored form (depth x attenuverter on Wishes), not the knob: never written back.
pub const LFO_DEP: [u16; 3] = [0x57, 0x61, 0x6b];

/// One value to write.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Write {
    pub id: u16,
    /// What is sent (high byte = value, low byte = fine).
    pub value: u16,
    /// What the record holds: the same, but for LFO DEST ([`layout::value_of_cell`]).
    pub word: u16,
    /// Record offset (or kit offset for the track level), for the report.
    pub cell: usize,
}

/// A machine slot the current machine has no id for, and the id another machine's table gives that slot
/// (`--usb-restore-track ... --hidden-slots`). Not known to be accepted by the DN2 on this track.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Hidden {
    pub slot: i32,
    /// The record offset of the slot.
    pub cell: usize,
    /// The saved u16 there.
    pub value: u16,
    /// The id the write would use: the first candidate (lowest machine type, then id).
    pub id: u16,
    /// Every candidate as (machine type, id, short name), the chosen one first.
    pub candidates: Vec<(u8, u16, String)>,
}

impl Hidden {
    /// One report line: the slot, the saved value, the id that would be written and who else offers the slot.
    pub fn line(&self, c: &Catalog) -> String {
        let ids: Vec<String> = self.candidates.iter().map(|(t, id, short)| format!("{id:#06x} {short} ({})", c.machine_name(*t))).collect();
        format!("slot {} (rec+{}): saved {:#06x} -> write id {:#06x}; candidates: {}", self.slot, self.cell, self.value, self.id, ids.join(", "))
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Plan {
    pub track: u8,
    pub machine_type: u8,
    /// The 125-byte sound header built from the saved record.
    pub header: Vec<u8>,
    pub writes: Vec<Write>,
    /// What is not restored, and why.
    pub skipped: Vec<String>,
    /// The hidden slots with a candidate id; their writes are in `writes` only when the plan was made with them.
    pub hidden: Vec<Hidden>,
}

/// The machine parameters' (id, record cell), the selector first (its value picks the other ids' meaning).
pub fn machine_cells(c: &Catalog, machine_type: u8) -> Vec<(u16, usize)> {
    let Some(m) = c.machine(machine_type) else { return Vec::new() };
    let mut seen = BTreeSet::new();
    let mut out = Vec::new();
    let sel = m.selector.as_ref().map(|s| s.id);
    let all = m.params.iter().chain(m.variants.iter().flat_map(|(_, l)| l.iter()));
    let mut list: Vec<_> = all.filter_map(|p| layout::machine_cell(p.slot).map(|cell| (p.id, cell))).collect();
    // the selector first, then by cell; one id per cell (ids of other variants name the same slot)
    list.sort_by_key(|(id, cell)| (Some(*id) != sel, *cell));
    for (id, cell) in list {
        if seen.insert(cell) {
            out.push((id, cell));
        }
    }
    out
}

/// Filter, amp, FX sends, LFO cells: every common id with a record cell, one id per cell.
fn common_cells(c: &Catalog) -> Vec<(u16, usize)> {
    let mut seen = BTreeSet::new();
    let mut out = Vec::new();
    for id in 0..=obclient::transport::MAX_PARAM_ID {
        if c.common(id).is_none() || LFO_DEP.contains(&id) || kit_fx_cell(id).is_some() || NO_WRITE_IDS.contains(&id) || id == ID_TRACK_LEVEL {
            continue;
        }
        if let Some(cell) = layout::common_cell(id) {
            if seen.insert(cell) {
                out.push((id, cell));
            }
        }
    }
    out
}

/// The machine slots (25..64) the machine of `machine_type` has no id for, each with the ids any machine's table (or
/// a common parameter) gives it, and the saved value in the record. A slot nobody names is not listed.
pub fn hidden_slots(c: &Catalog, saved: &Kit, track: u8, machine_type: u8) -> Vec<Hidden> {
    let have: BTreeSet<usize> = machine_cells(c, machine_type).into_iter().map(|(_, cell)| cell).collect();
    let mut out = Vec::new();
    for slot in layout::MACHINE_SLOT_FIRST..=layout::MACHINE_SLOT_LAST {
        let Some(cell) = layout::machine_cell(slot) else { continue };
        if have.contains(&cell) {
            continue;
        }
        let mut cands: Vec<(u8, u16, String)> = Vec::new();
        for m in c.machines() {
            for p in m.params.iter().chain(m.variants.iter().flat_map(|(_, l)| l.iter())) {
                if p.slot == slot && !cands.iter().any(|(_, id, _)| *id == p.id) {
                    cands.push((m.type_id, p.id, p.short.clone()));
                }
            }
        }
        if cands.is_empty() {
            continue;
        }
        let Some(value) = saved.cell_word(track as usize, cell) else { continue };
        out.push(Hidden { slot, cell, value, id: cands[0].1, candidates: cands });
    }
    out
}

/// The plan to put `track` (0-based) back as the saved kit holds it. With `hidden_slots_too` the writes also hold
/// one per hidden slot (see [`Hidden`]), after the machine's own; without it they do not (the default).
pub fn plan(saved: &Kit, track: u8, hidden_slots_too: bool) -> Result<Plan, String> {
    let sound = saved.sounds.get(track as usize).ok_or(format!("no track {}", track as u32 + 1))?;
    let c = Catalog::embedded();
    let header = obclient::header::build(track, sound.raw(), sound.machine_type).map_err(|e| e.to_string())?;
    let mut writes = Vec::new();
    let mut skipped = Vec::new();
    if c.machine(sound.machine_type).is_none() {
        skipped.push(format!("machine type {} has no parameter table: only its header is restored", sound.machine_type));
    }
    let mut cells = machine_cells(c, sound.machine_type);
    if sound.machine_type == obclient::machines::MIDI {
        skipped.push("MIDI track: only its MIDI record's slots (the common cells are a sound's)".into());
    } else {
        cells.extend(common_cells(c));
    }
    let hidden = if sound.machine_type == obclient::machines::MIDI { Vec::new() } else { hidden_slots(c, saved, track, sound.machine_type) };
    if hidden_slots_too {
        cells.extend(hidden.iter().map(|h| (h.id, h.cell)));
    }
    for (id, cell) in cells {
        match saved.cell_word(track as usize, cell) {
            Some(word) => writes.push(Write { id, value: layout::value_of_cell(id, word), word, cell }),
            None => skipped.push(format!("id {id:#06x}: no saved cell {cell}")),
        }
    }
    skipped.push("LFO DEP (0x0057, 0x0061, 0x006b): the cell is the stored form, not the knob".into());
    skipped.push("dn2-wishes' FILTER 2 / ENV2 / LFO 4 / routes: no Overbridge id".into());
    if let Some(at) = track_level_cell(track) {
        let level = saved.raw.get(at..at + 2).map(|b| u16::from_be_bytes([b[0], b[1]]));
        match level {
            Some(value) => writes.push(Write { id: ID_TRACK_LEVEL, value, word: value, cell: at }),
            None => skipped.push("track level: kit too short".into()),
        }
    }
    Ok(Plan { track, machine_type: sound.machine_type, header, writes, skipped, hidden })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn kit() -> Kit {
        Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap()
    }

    #[test]
    fn header_first_then_every_cell_once_then_the_level() {
        let k = kit();
        for t in 0..16u8 {
            let p = plan(&k, t, false).unwrap();
            assert_eq!(p.header.len(), obclient::header::HEADER_LEN);
            assert_eq!(p.header[obclient::header::TYPE_AT], k.sounds[t as usize].machine_type);
            let cells: Vec<usize> = p.writes.iter().filter(|w| w.id != ID_TRACK_LEVEL).map(|w| w.cell).collect();
            let set: BTreeSet<_> = cells.iter().collect();
            assert_eq!(set.len(), cells.len(), "T{} a cell twice", t + 1);
            assert_eq!(p.writes.last().map(|w| w.id), Some(ID_TRACK_LEVEL));
            for w in &p.writes {
                assert!(obclient::send::param(t, w.id, w.value).is_ok(), "T{} {:#06x} must pass the allow-list", t + 1, w.id);
                assert!(!LFO_DEP.contains(&w.id) && kit_fx_cell(w.id).is_none());
                if w.id != ID_TRACK_LEVEL {
                    assert_eq!(Some(w.word), k.cell_word(t as usize, w.cell));
                }
            }
        }
    }

    #[test]
    fn a_sound_track_restores_its_machine_and_common_cells() {
        let k = kit();
        let c = Catalog::embedded();
        let t = (0..16u8).find(|t| k.sounds[*t as usize].machine_type == 0).expect("an FM Tone track");
        let p = plan(&k, t, false).unwrap();
        let ids: Vec<u16> = p.writes.iter().map(|w| w.id).collect();
        // every machine value of FM Tone with a record cell, and the common ones (pan, sends, filter)
        let fm: Vec<u16> = c.machine(0).unwrap().params.iter().filter(|q| layout::machine_cell(q.slot).is_some()).map(|q| q.id).collect();
        assert!(!fm.is_empty());
        for id in fm.iter().chain(&[0x004a, 0x0047, 0x0048, 0x0046]) {
            assert!(ids.contains(id), "{id:#06x}");
        }
    }

    #[test]
    fn hidden_slots_are_found_for_fm_tone_and_only_written_when_asked() {
        let k = kit();
        let c = Catalog::embedded();
        let t = (0..16u8).find(|t| k.sounds[*t as usize].machine_type == 0).expect("an FM Tone track");
        let plain = plan(&k, t, false).unwrap();
        let with = plan(&k, t, true).unwrap();
        assert_eq!(plain.hidden, with.hidden);
        assert!(plain.hidden.iter().any(|h| h.slot == 34) && plain.hidden.iter().any(|h| h.slot == 49), "{:?}", plain.hidden.iter().map(|h| h.slot).collect::<Vec<_>>());
        for h in &plain.hidden {
            println!("{}", h.line(c));
            assert_eq!(Some(h.cell), layout::machine_cell(h.slot));
            assert!(!plain.writes.iter().any(|w| w.cell == h.cell), "default plan must not write slot {}", h.slot);
            assert!(with.writes.iter().any(|w| w.cell == h.cell && w.id == h.id && w.value == h.value), "slot {}", h.slot);
            assert!(obclient::send::param(t, h.id, h.value).is_ok());
        }
        assert_eq!(with.writes.len(), plain.writes.len() + plain.hidden.len());
        assert_eq!(with.writes.last().map(|w| w.id), Some(ID_TRACK_LEVEL));
    }

    #[test]
    fn the_selector_goes_before_the_other_machine_values() {
        let c = Catalog::embedded();
        for t in obclient::machines::WISHES {
            let Some(sel) = c.machine(t).and_then(|m| m.selector.as_ref()) else { continue };
            let cells = machine_cells(c, t);
            assert_eq!(cells.first().map(|x| x.0), Some(sel.id), "type {t}");
        }
    }
}
