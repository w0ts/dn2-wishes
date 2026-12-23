// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Where a parameter's stored value sits in a 359-byte sound record (and in a 268-byte MIDI record).
//!
//! Three regions (proved static against the stage-1 kit capture; live write-readback results are in the stage 2a report):
//! - **Machine window** (slots 25..64): `44 + 2*slot`. Measured live on 2026-12-17 (stage 1) and static.
//! - **LFO region** (offsets 28..92): the firmware stores it transposed, four cells per parameter:
//!   `[lane, LFO1, LFO2, LFO3]`, parameter order SPD, MULT, FADE, DEST, WAVE, SPH/SLEW, MODE, DEP.
//!   Cell = `30 + 8*(param-1) + 2*(lfo)`. The `lane` cells are not LFO 4: rec+28 holds stock's slot 65 and
//!   rec+36..84 are dn2-wishes' 14-byte link to the sound's wishes record (`crate::wishes`, dn2-wishes `wish.h`).
//!   The DEP cells hold the stored form on dn2-wishes: depth x the LFO's attenuverter (matrix.md "DEP"), not the knob.
//! - **Filter / Amp / FX / Portamento** (offsets 176..240): one cell per parameter in a fixed order (`COMMON_CELLS`).
//!
//! A cell is a big-endian u16: high byte = the 0..127 value, low byte = fine. The one exception is LFO DEST: by Overbridge it
//! is the destination's slot (the catalog's), in the record the number of the destination's own cell ([`slot_of_cell_number`];
//! measured on a DN2 on 2026-12-19, every slot sent and the kit read back).

/// Record offset of the machine-window slot 0 (slot `s` is at `MACHINE_BASE + 2*s`).
pub const MACHINE_BASE: usize = 44;
pub const MACHINE_SLOT_FIRST: i32 = 25;
pub const MACHINE_SLOT_LAST: i32 = 64;

/// Offset of a machine-window (or MIDI-record) value slot.
pub fn machine_cell(slot: i32) -> Option<usize> {
    if (MACHINE_SLOT_FIRST..=MACHINE_SLOT_LAST).contains(&slot) {
        Some(MACHINE_BASE + 2 * slot as usize)
    } else {
        None
    }
}

/// The LFO parameters in the order of the stored groups.
const LFO_ORDER: [u16; 8] = [0x4f, 0x50, 0x51, 0x52, 0x53, 0x55, 0x56, 0x57];
/// First cell of the LFO region (the spare cell of the first group).
const LFO_BASE: usize = 28;

/// Filter, Amp, FX and Portamento cells, in record order from offset 176.
const COMMON_CELLS: &[(u16, usize)] = &[
    // filter (type 0, Multi-Mode ids): FREQ RESO ENV DEL ATK DEC SUS REL RSET BASE WDTH RSET, with KEY.T
    (0x0027, 176),
    (0x0028, 178),
    (0x0034, 180),
    (0x002f, 182),
    (0x0030, 184),
    (0x0031, 186),
    (0x0032, 188),
    (0x0033, 190),
    (0x0036, 192),
    (0x0037, 194),
    (0x0038, 196),
    (0x0035, 198),
    // amp: DEL ATK HOLD DEC SUS REL
    (0x0040, 200),
    (0x0041, 202),
    (0x0042, 204),
    (0x0043, 206),
    (0x0044, 208),
    (0x0045, 210),
    // sends in id order: chorus, delay, reverb (live: a write to 0x0048 changed rec+216 only, 2026-12-17)
    (0x0046, 212),
    (0x0047, 214),
    (0x0048, 216),
    // pan, volume, mode, env reset
    (0x004a, 218),
    (0x004b, 220),
    (0x004c, 222),
    (0x004d, 224),
    // portamento: the cells hold [enabled 63, time 39] as defaults (stored order measured live)
    (0x0025, 226),
    (0x0024, 228),
    // bit reduction, sample-rate reduction + routing, overdrive + routing
    (0x0127, 230),
    (0x0128, 232),
    (0x0129, 234),
    (0x012a, 236),
];
/// BW.RT and OD.RT are the record's last two (both measured on 2026-12-19, through LFO DEST's numbers).
const LAST_CELLS: [(u16, usize); 2] = [(0x003f, 238), (0x012b, 240)];

/// Offset of a non-machine parameter (LFO, filter, amp, FX, portamento) by its Overbridge id.
pub fn common_cell(id: u16) -> Option<usize> {
    for lfo in 0..3u16 {
        for (g, base) in LFO_ORDER.iter().enumerate() {
            if *base + 10 * lfo == id {
                return Some(LFO_BASE + 8 * g + 2 * (lfo as usize + 1));
            }
        }
    }
    // SLEW shares the SPH cell (same firmware slot)
    for lfo in 0..3u16 {
        if 0x54 + 10 * lfo == id {
            return common_cell(0x55 + 10 * lfo);
        }
    }
    // FILTER 1's machines each have their own Freq and second knob, on the same slots (67, 68) as MULTI-MODE's: the
    // record holds the active machine's in MULTI-MODE's cells
    let id = match id {
        0x2a | 0x2c | 0x39 | 0x3c | 0x15c => 0x27,
        0x2b | 0x2d | 0x3a | 0x3d | 0x15d => 0x28,
        _ => id,
    };
    COMMON_CELLS.iter().chain(&LAST_CELLS).find(|(i, _)| *i == id).map(|(_, o)| *o)
}

/// The Overbridge ids of LFO 1..3's DEST.
pub const LFO_DEST: [u16; 3] = [0x52, 0x5c, 0x66];
/// The slots 66..=99 and their cell numbers (the filter's three first knobs have no cell of their own in `COMMON_CELLS`).
const DEST_CELLS: [u8; 34] = [73, 74, 75, 76, 77, 78, 79, 80, 81, 85, 83, 84, 105, 82, 86, 87, 88, 89, 90, 91, 93, 94, 92, 95, 96, 97, 98, 100, 99, 101, 102, 103, 104, 106];

/// The number a sound's record holds for a destination's slot (LFO DEST): cell number n is at `LFO_BASE + 2 * n`.
pub fn cell_number_of_slot(slot: u8) -> u8 {
    match slot {
        1..=24 => 4 * ((slot - 1) % 8) + (slot - 1) / 8 + 1,
        25..=64 => slot + 8,
        66..=99 => DEST_CELLS[slot as usize - 66],
        s => s,
    }
}

/// The slot of the number a sound's record holds (LFO DEST); an unknown number stays as it is.
pub fn slot_of_cell_number(number: u8) -> u8 {
    (1..=99u8).find(|s| *s != 65 && cell_number_of_slot(*s) == number).unwrap_or(number)
}

/// The value as Overbridge has it, of what the record holds for `id`.
pub fn value_of_cell(id: u16, word: u16) -> u16 {
    if LFO_DEST.contains(&id) { u16::from(slot_of_cell_number((word >> 8) as u8)) << 8 } else { word }
}

const LFO_NAMES: [&str; 8] = ["SPD", "MULT", "FADE", "DEST", "WAVE", "SPH", "MODE", "DEP"];

/// What a sound record's 2-byte cell at `offset` holds, as far as the maps know (for diffs).
pub fn describe_cell(offset: usize) -> String {
    let cell = offset & !1;
    if crate::wishes::LINK_CELLS.contains(&cell) {
        return "dn2-wishes link lane".into();
    }
    if (LFO_BASE..LFO_BASE + 64).contains(&cell) {
        let (g, l) = ((cell - LFO_BASE) / 8, (cell - LFO_BASE) % 8 / 2);
        return if l == 0 { "lane (stock slot 65)".into() } else { format!("LFO{l} {}", LFO_NAMES[g]) };
    }
    if let Some((id, _)) = COMMON_CELLS.iter().chain(&LAST_CELLS).find(|(_, o)| *o == cell) {
        return format!("common id {id:#06x}");
    }
    if (MACHINE_BASE + 2 * MACHINE_SLOT_FIRST as usize..=MACHINE_BASE + 2 * MACHINE_SLOT_LAST as usize).contains(&cell) {
        return format!("machine slot {}", (cell - MACHINE_BASE) / 2);
    }
    match cell {
        0..=11 => "header".into(),
        12..=27 => "name".into(),
        244 => "machine type".into(),
        _ => "unmapped".into(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn machine_window_is_44_plus_2_slot() {
        assert_eq!(machine_cell(25), Some(94));
        assert_eq!(machine_cell(31), Some(106));
        assert_eq!(machine_cell(64), Some(172));
        assert_eq!(machine_cell(24), None);
        assert_eq!(machine_cell(65), None);
    }

    #[test]
    fn lfo_cells_are_transposed() {
        // SPD of LFO1..3, MULT of LFO1, DEP of LFO3
        assert_eq!(common_cell(0x4f), Some(30));
        assert_eq!(common_cell(0x59), Some(32));
        assert_eq!(common_cell(0x63), Some(34));
        assert_eq!(common_cell(0x50), Some(38));
        assert_eq!(common_cell(0x6b), Some(90));
        // SLEW and SPH are one cell
        assert_eq!(common_cell(0x54), common_cell(0x55));
        assert_eq!(common_cell(0x55), Some(70));
    }

    #[test]
    fn filter_amp_fx_cells() {
        assert_eq!(common_cell(0x27), Some(176));
        assert_eq!((common_cell(0x36), common_cell(0x35), common_cell(0x3f)), (Some(192), Some(198), Some(238)));
        assert_eq!(common_cell(0x40), Some(200));
        assert_eq!(common_cell(0x4b), Some(220));
        assert_eq!(common_cell(0x12b), Some(240));
        // sends: chorus, delay, reverb (reverb proved live)
        assert_eq!((common_cell(0x46), common_cell(0x47), common_cell(0x48)), (Some(212), Some(214), Some(216)));
        assert_eq!(common_cell(0x7777), None);
        assert_eq!(common_cell(0x29), None, "the filter's type is in the header");
        // every FILTER 1 machine's Freq and second knob read MULTI-MODE's cells (same slots 67, 68)
        for (f, r) in [(0x2a, 0x2b), (0x2c, 0x2d), (0x39, 0x3a), (0x3c, 0x3d), (0x15c, 0x15d)] {
            assert_eq!((common_cell(f), common_cell(r)), (Some(176), Some(178)));
        }
    }

    #[test]
    fn a_destination_is_numbered_by_its_own_cell() {
        let c = crate::Catalog::embedded();
        for id in 0u16..0x200 {
            let (Some(cell), Some(p)) = (common_cell(id), c.common(id)) else { continue };
            if (1..=99).contains(&p.slot) && p.slot != 65 {
                assert_eq!(LFO_BASE + 2 * cell_number_of_slot(p.slot as u8) as usize, cell, "id {id:#x} slot {}", p.slot);
            }
        }
        for slot in 25..=64u8 {
            assert_eq!(machine_cell(slot.into()), Some(LFO_BASE + 2 * cell_number_of_slot(slot) as usize));
        }
        // measured: the filter's frequency is sent as 67 and stored as 74
        assert_eq!((value_of_cell(0x52, 74 << 8), value_of_cell(0x4f, 74 << 8)), (67 << 8, 74 << 8));
        for s in (0..=99u8).filter(|s| *s != 65) {
            assert_eq!(slot_of_cell_number(cell_number_of_slot(s)), s);
        }
    }

    #[test]
    fn no_parameter_maps_into_the_link_lane_and_cells_are_named() {
        for id in 0u16..0x200 {
            if let Some(o) = common_cell(id) {
                assert!(!crate::wishes::LINK_CELLS.contains(&o), "id {id:#x} in the link lane");
            }
        }
        assert_eq!(describe_cell(44), "dn2-wishes link lane");
        assert_eq!(describe_cell(85), "dn2-wishes link lane");
        assert_eq!(describe_cell(28), "lane (stock slot 65)");
        assert_eq!(describe_cell(30), "LFO1 SPD");
        assert_eq!(describe_cell(90), "LFO3 DEP");
        assert_eq!(describe_cell(216), "common id 0x0048");
        assert_eq!(describe_cell(106), "machine slot 31");
        assert_eq!(describe_cell(244), "machine type");
        assert_eq!(describe_cell(300), "unmapped");
    }

    #[test]
    fn every_cell_is_unique_and_inside_the_record() {
        let mut seen = std::collections::HashSet::new();
        for id in 0u16..0x200 {
            if let Some(o) = common_cell(id) {
                assert!(o + 2 <= 359 && o % 2 == 0, "id {id:#x} at {o}");
                let is_slew = [0x54, 0x5e, 0x68].contains(&id); // SLEW shares SPH's cell
                // FILTER 1's other machines share MULTI-MODE's Freq and Res cells
                let is_filter = [0x2a, 0x2b, 0x2c, 0x2d, 0x39, 0x3a, 0x3c, 0x3d, 0x15c, 0x15d].contains(&id);
                if !is_slew && !is_filter {
                    assert!(seen.insert(o), "cell {o} used twice (id {id:#x})");
                }
            }
        }
    }
}
