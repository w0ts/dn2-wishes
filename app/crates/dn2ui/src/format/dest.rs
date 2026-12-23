// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! LFO destination names. The DEST value's high byte is the destination's sound-value slot (dn2-wishes
//! modulation-display.md, measured: 0x1a00 = POS): 0 none, 1..24 the three LFOs' own parameters, 25..64 the
//! machine's, 65..99 filter / amp / sends / portamento / FX. The DN2's own DEST rule prints only a number, so the
//! name is composed here from the parameter tables, the way Elektron's app shows it ("FM Drum End B"; the
//! composition is inferred from that screenshot).

use obclient::{Catalog, Param};

/// The group a common slot belongs to, as a prefix ("" = the long name says it).
fn group(slot: u8) -> &'static str {
    match slot {
        66..=79 => "Filter",
        80..=85 | 89..=91 => "Amp",
        _ => "",
    }
}

/// The track parameter a common slot names: the lowest stock record with that slot among the track's own
/// sections (portamento 34-35, filter / amp / sends 36-74, track FX 301-305; the master FX share slot numbers).
fn common_param(c: &Catalog, slot: u8) -> Option<&Param> {
    let track_record = |r: i32| (34..=74).contains(&r) || (301..=305).contains(&r);
    (0..=0x0200u16).filter_map(|id| c.common(id)).filter(|p| p.slot == slot as i32 && track_record(p.record)).min_by_key(|p| p.record)
}

fn lfo_param(c: &Catalog, slot: u8) -> Option<String> {
    let lfo = (slot - 1) / 8;
    let base = 75 + 10 * lfo as i32;
    let mut names: Vec<String> = (0x004fu16..=0x006c)
        .filter_map(|id| c.common(id))
        .filter(|p| p.slot == slot as i32 && (base..base + 9).contains(&p.record))
        .map(|p| p.name.clone())
        .collect();
    names.dedup();
    (!names.is_empty()).then(|| format!("LFO{} {}", lfo + 1, names.join("/")))
}

/// The destination's name for a DEST value on a track of `machine` with these machine parameters.
pub fn dest_text(raw: u16, machine: &str, params: &[Param], c: &Catalog) -> String {
    let slot = (raw >> 8) as u8;
    let named = match slot {
        0 => Some("None".to_string()),
        1..=24 => lfo_param(c, slot),
        25..=64 => params.iter().find(|p| p.slot == slot as i32).map(|p| format!("{machine} {}", p.name)),
        _ => common_param(c, slot).map(|p| {
            let g = group(slot);
            if g.is_empty() || p.name.starts_with(g) { p.name.clone() } else { format!("{g} {}", p.name) }
        }),
    };
    named.unwrap_or_else(|| format!("slot {slot}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn destinations_are_named_by_slot() {
        let c = Catalog::embedded();
        let drum = c.track_params(2, None).params;
        assert_eq!(dest_text(0, "FM Drum", drum, c), "None");
        // Elektron's app: "FM Drum End B" (END B is FM Drum's slot 38)
        assert_eq!(dest_text(38 << 8, "FM Drum", drum, c), "FM Drum End B");
        assert_eq!(dest_text(1 << 8, "FM Drum", drum, c), "LFO1 Speed");
        assert_eq!(dest_text(14 << 8, "FM Drum", drum, c), "LFO2 Slew/Start Phase");
        assert_eq!(dest_text(67 << 8, "FM Drum", drum, c), "Filter Frequency");
        assert_eq!(dest_text(66 << 8, "FM Drum", drum, c), "Filter Type");
        assert_eq!(dest_text(83 << 8, "FM Drum", drum, c), "Amp Decay Time");
        assert_eq!(dest_text(86 << 8, "FM Drum", drum, c), "Delay Send");
        assert_eq!(dest_text(89 << 8, "FM Drum", drum, c), "Amp Balance");
        assert_eq!(dest_text(95 << 8, "FM Drum", drum, c), "Bit Reduction");
        assert_eq!(dest_text(120 << 8, "FM Drum", drum, c), "slot 120");
    }
}
