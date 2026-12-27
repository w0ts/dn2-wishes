// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Which machines a track can take, in the order the DN2's MACHINE SEL lists them.
//!
//! Stock OS 1.12 [R]: names FM Tone, WaveTone, FM Drum, Swarmer, MIDI; every machine's attribute row allows all 16
//! tracks; MACHINE SEL lists them as 0, 2, 1, 3, 4. dn2-wishes [R, its machine list]: every new type clones WaveTone's
//! row (all 16 tracks) and MACHINE SEL lists the order below; types 7, 14..16 and 21..50 are reserved, never listed.

/// Stock OS 1.12's MACHINE SEL order.
pub const STOCK: [u8; 5] = [0, 2, 1, 3, 4];

/// dn2-wishes' MACHINE SEL order.
pub const WISHES: [u8; 24] = [0, 2, 1, 3, 5, 6, 18, 19, 20, 53, 55, 54, 52, 51, 56, 57, 8, 9, 10, 11, 13, 12, 17, 4];

/// RIFT's machines in dn2-wishes 2.0's test builds (docs/design/dsp-load/rift-lamp.md, read 2026-12-19): known, so a track can
/// be set to one, but not in [`WISHES`]: builds without their lamps do not have them, and their numbers change when they
/// are published.
pub const RIFT: [(u8, &str); 10] = [
    (36, "FASCIA"),
    (37, "ORGAN"),
    (38, "SILT"),
    (39, "LIGATURE"),
    (40, "JUNCTION"),
    (41, "CONTOUR"),
    (42, "SPALL"),
    (43, "CONTACT"),
    (44, "CHORUS"),
    (47, "STRATA"),
];

/// Machinedrum's TRX-SD as a machine of its own, from the MD lamp (wishes' GENIE_TYPES): no other machine takes its number.
pub const TRX_SD: u8 = 58;

/// The MIDI machine (its values live in the kit's MIDI record).
pub const MIDI: u8 = 4;

/// The firmware a kit came from, as far as the kit tells.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Firmware {
    Stock,
    Wishes,
}

/// dn2-wishes when the kit carries its kit link or any track holds one of its types; stock otherwise.
pub fn firmware_of(kit: &crate::Kit) -> Firmware {
    let ours = kit.sounds.iter().any(|s| !STOCK.contains(&s.machine_type));
    // a wishes link in the kit or in a sound record: only dn2-wishes writes them
    let linked = crate::wishes::kit_link(&kit.raw).is_some() || kit.sounds.iter().any(|s| s.wishes_link().is_some());
    if ours || linked {
        Firmware::Wishes
    } else {
        Firmware::Stock
    }
}

/// The machines a track can take on this firmware (all 16 tracks take every machine of the list).
pub fn list(fw: Firmware) -> &'static [u8] {
    match fw {
        Firmware::Stock => &STOCK,
        Firmware::Wishes => &WISHES,
    }
}

/// dn2-wishes 2.0's MACHINE SEL groups (the "lamps", in its order; wishes' coldfire.py MACHINE_LAMPS, read on
/// claude/lamp-syn 2026-12-17): the category, then its machines in the DN2's order. A type of the firmware's list in no
/// group here (a lamp machine added later) goes to [`OTHER`].
pub const CATEGORIES: [(&str, &[u8]); 5] = [
    ("DN2", &[0, 2, 1, 3, 4]),
    ("WISHES", &[53, 55, 54, 52, 51, 56, 57]),
    ("DN2MK2", &[18, 19, 20]),
    ("DT2", &[8, 9, 10, 11, 13, 12, 17]),
    (MD_MNM, &[5, 6]),
];

/// One group for the two, with TRX-SD after them when its lamp is in (the User, 2026-12-19: one category with one entry is a waste).
pub const MD_MNM: &str = "MD+MNM";

/// The group of a listed type no [`CATEGORIES`] entry names.
pub const OTHER: &str = "OTHER";

/// [`categories`], TRX-SD in MD+MNM, and a RIFT group of those of RIFT's machines that the DN2 has: `there` = the types its lamps gave it
/// and the types its tracks hold.
pub fn categories_with(fw: Firmware, there: &[u8]) -> Vec<(&'static str, Vec<u8>)> {
    let rift: Vec<u8> = RIFT.iter().map(|(t, _)| *t).filter(|t| there.contains(t)).collect();
    let mut groups = categories(fw);
    if there.contains(&TRX_SD) {
        groups.iter_mut().filter(|(n, _)| *n == MD_MNM).for_each(|(_, ts)| ts.push(TRX_SD));
    }
    groups.into_iter().chain((!rift.is_empty()).then_some(("RIFT", rift))).collect()
}

/// The firmware's machines grouped as its MACHINE SEL shows them: only non-empty groups, every listed type once.
pub fn categories(fw: Firmware) -> Vec<(&'static str, Vec<u8>)> {
    let listed = list(fw);
    let mut out: Vec<(&'static str, Vec<u8>)> = CATEGORIES
        .iter()
        .map(|(name, ts)| (*name, ts.iter().copied().filter(|t| listed.contains(t)).collect::<Vec<u8>>()))
        .filter(|(_, ts)| !ts.is_empty())
        .collect();
    let rest: Vec<u8> = listed.iter().copied().filter(|t| !CATEGORIES.iter().any(|(_, ts)| ts.contains(t))).collect();
    if !rest.is_empty() {
        out.push((OTHER, rest));
    }
    out
}

/// The name the DN2's own MACHINE SEL shows (wishes' msel.py MACHINE_NAMES / OUR_NAMES), `None` for a type it does not
/// name. Type 17 is the sampler's FLEX (the list's table still says BOUNCE).
pub fn dn2_name(t: u8) -> Option<&'static str> {
    Some(match t {
        0 => "FM TONE",
        1 => "WAVETONE",
        2 => "FM DRUM",
        3 => "SWARMER",
        4 => "MIDI",
        5 => "MACHINEDRUM",
        6 => "MONOMACHINE",
        8 => "ONESHOT",
        9 => "WERP",
        10 => "STRETCH",
        11 => "REPITCH",
        12 => "GRID",
        13 => "SLICE",
        17 => "FLEX",
        18 => "FM+ STAT",
        19 => "FM+ PAR",
        20 => "FM+ DYN",
        51 => "ANALOG",
        52 => "DRONE",
        53 => "SOPHIE",
        54 => "TB-303",
        55 => "PLAITS",
        56 => "DRUM",
        57 => "JUNO",
        TRX_SD => "TRX-SD",
        _ => return RIFT.iter().find(|(r, _)| *r == t).map(|(_, n)| *n),
    })
}

/// The effect lists' price stars, copied from dn2-wishes' own table (tools/sync_costs.py).
const COSTS_JSON: &str = include_str!("../../../design/machine_costs.json");

/// MACHINE SEL's star bytes, from the DN2's voice counts (dn2-wishes scripts/gen_voices.py, src/dnfw/load/voices.csv).
const VOICES_JSON: &str = include_str!("../../../design/machine_voices.json");

/// Every star list of the DN2, read once from [`COSTS_JSON`] (FILTER 1, the inserts) and [`VOICES_JSON`] (the machines,
/// FILTER 2).
#[derive(Default)]
struct Stars {
    /// type -> MACHINE SEL's star byte (msel_mstar): 1..15 the star and "MAX n", 255 the star alone; absent: no star.
    machines: std::collections::HashMap<u8, u8>,
    filter1: Vec<u8>,
    inserts: Vec<u8>,
    filter2: Vec<u8>,
    /// Every lampised wide machine's word -> its star byte (0: no star); a word not here gets the star alone (mgenie.c).
    wide: std::collections::HashMap<u32, u8>,
}

/// The star byte with no count (dnfw.load.voices.UNKNOWN).
const UNKNOWN: u8 = 255;

fn stars() -> &'static Stars {
    static STARS: std::sync::OnceLock<Stars> = std::sync::OnceLock::new();
    STARS.get_or_init(|| {
        let v: serde_json::Value = serde_json::from_str(COSTS_JSON).unwrap_or(serde_json::Value::Null);
        let n: serde_json::Value = serde_json::from_str(VOICES_JSON).unwrap_or(serde_json::Value::Null);
        let types = |a: &serde_json::Value| -> Vec<u8> { a.as_array().map(|a| a.iter().filter_map(|t| t.as_u64()?.try_into().ok()).collect()).unwrap_or_default() };
        fn bytes<K: std::str::FromStr + std::hash::Hash + Eq>(o: &serde_json::Value) -> std::collections::HashMap<K, u8> {
            o.as_object().map(|o| o.iter().filter_map(|(k, b)| Some((k.parse().ok()?, b.as_u64()?.try_into().ok()?))).collect()).unwrap_or_default()
        }
        let k = &v["kinds"];
        Stars {
            machines: bytes(&n["machines"]),
            filter1: types(&k["f"]["stars"]),
            inserts: types(&k["i"]["stars"]),
            filter2: types(&n["filter2"]),
            wide: bytes(&n["wide"]),
        }
    })
}

/// "MAX n" for a star byte (1..15), none for no star or the star alone.
fn max_of(b: u8) -> Option<u8> {
    (1..16).contains(&b).then_some(b)
}

/// A heavy machine, "NAME*" on the DN2: its init sound plays fewer than 16 voices on the DN2 (2.1, the User 2026-12-26:
/// one table of DN2 counts, voices.csv). The wide machines (types 64..95, given at power-on) have their star by their
/// word: [`is_heavy_wide`].
pub fn is_heavy(t: u8) -> bool {
    stars().machines.get(&t).is_some_and(|b| *b != 0)
}

/// The voices a starred machine's init sound plays on the DN2 (MACHINE SEL's "MAX n").
pub fn max_voices(t: u8) -> Option<u8> {
    stars().machines.get(&t).copied().and_then(max_of)
}

/// The other lists the DN2 stars, by the value its list stores.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum StarList {
    /// FILTER 1's type (0..11).
    Filter1,
    /// An INSERT's TYPE.
    Insert,
    /// FILTER 2's TYPE (0 OFF, 1..6 FILTER 1's 0..5, 7..11): starred by the DN2's count (voices.csv 0.F2), every TYPE but
    /// OFF when it is under 16.
    Filter2,
}

/// "NAME*" in that list on the DN2.
pub fn is_heavy_in(list: StarList, t: u8) -> bool {
    let s = stars();
    match list {
        StarList::Filter1 => &s.filter1,
        StarList::Insert => &s.inserts,
        StarList::Filter2 => &s.filter2,
    }
    .contains(&t)
}

/// A wide machine's word as wishes keys its cost (lampdesc.wide_word): the wide bit, the lamp's owner, the machine number.
pub fn wide_word(owner: u16, machine: u16) -> u32 {
    0x8000_0000 | u32::from(owner) << 9 | u32::from(machine & 0x1ff)
}

/// A wide machine's star byte, as mgenie.c sets it at power-on: its word's, and a word nobody listed gets the star alone.
fn wide_byte(owner: u16, machine: u16) -> u8 {
    stars().wide.get(&wide_word(owner, machine)).copied().unwrap_or(UNKNOWN)
}

/// A wide machine's star, as mgenie.c sets it at power-on: its word's, and a word nobody measured has one.
pub fn is_heavy_wide(owner: u16, machine: u16) -> bool {
    wide_byte(owner, machine) != 0
}

/// A starred wide machine's "MAX n" (none: no star, or nobody measured it).
pub fn max_voices_wide(owner: u16, machine: u16) -> Option<u8> {
    max_of(wide_byte(owner, machine))
}

/// A type that appears in some machine list or in [`RIFT`] (a sound header carrying any other type is refused).
pub fn is_known_type(t: u8) -> bool {
    WISHES.contains(&t) || t == TRX_SD || RIFT.iter().any(|(r, _)| *r == t)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lists_hold_each_type_once_and_stock_is_a_subset() {
        for l in [&STOCK[..], &WISHES[..]] {
            let mut v = l.to_vec();
            v.sort();
            v.dedup();
            assert_eq!(v.len(), l.len());
        }
        assert!(STOCK.iter().all(|t| WISHES.contains(t)));
        for reserved in [7u8, 14, 15, 16, 21, 30, 50, 59, 255] {
            assert!(!is_known_type(reserved), "{reserved}");
        }
    }

    #[test]
    fn the_categories_hold_every_listed_machine_once_in_the_dn2_order() {
        for fw in [Firmware::Stock, Firmware::Wishes] {
            let flat: Vec<u8> = categories(fw).into_iter().flat_map(|(_, ts)| ts).collect();
            let mut a = flat.clone();
            a.sort();
            let mut b = list(fw).to_vec();
            b.sort();
            assert_eq!(a, b, "{fw:?}");
        }
        let w = categories(Firmware::Wishes);
        assert_eq!(w.iter().map(|(n, _)| *n).collect::<Vec<_>>(), ["DN2", "WISHES", "DN2MK2", "DT2", "MD+MNM"]);
        assert_eq!(w[0].1, [0, 2, 1, 3, 4], "MIDI is in DN2");
        assert_eq!(categories(Firmware::Stock).len(), 1);
        assert_eq!(categories_with(Firmware::Wishes, &[57, 47, 0]).last().unwrap(), &("RIFT", vec![47]));
        assert_eq!(categories_with(Firmware::Wishes, &[57]), w, "no RIFT machine there: no group");
        assert!(categories_with(Firmware::Wishes, &[58]).contains(&(MD_MNM, vec![5, 6, TRX_SD])));
        assert!(WISHES.iter().all(|t| dn2_name(*t).is_some()));
    }

    #[test]
    fn the_machine_stars_follow_the_dn2s_counts() {
        let v: serde_json::Value = serde_json::from_str(VOICES_JSON).unwrap();
        for (t, b) in v["machines"].as_object().unwrap() {
            let (t, b): (u8, u64) = (t.parse().unwrap(), b.as_u64().unwrap());
            assert!(is_heavy(t) && (1..16).contains(&b) && max_voices(t) == Some(b as u8), "type {t}");
        }
        // voices.csv at 544d41e5: SOPHIE 12, FM+ STAT/PAR/DYN 10/8/10, FASCIA 2, SILT 8, JUNCTION 6
        assert_eq!((max_voices(53), max_voices(18), max_voices(19), max_voices(36)), (Some(12), Some(10), Some(8), Some(2)));
        assert!(!is_heavy(55) && max_voices(55).is_none(), "PLAITS plays 16 at its init sound");
        assert!(!is_heavy(0) && !is_heavy(17), "FM TONE, BOUNCE: 16");
    }

    #[test]
    fn filter2_and_the_wide_machines_have_the_dn2s_stars() {
        // voices.csv 0.F2 (the User, 2026-12-26): 16 FM TONE voices with FILTER 2 at its heaviest play clean: no TYPE starred
        assert!((0..=11).all(|t| !is_heavy_in(StarList::Filter2, t)));
        // the lampised digikit (owner 0x2005: PD, ANALOG, BD, PLUCK) and TERRAIN (0x2006): all 16 on the DN2 (PLUCK since
        // pluckfast, ea413f36), no star
        assert_eq!(wide_word(0x2005, 3), 2_151_680_515);
        assert!([(0x2005, 0), (0x2005, 1), (0x2005, 2), (0x2005, 3), (0x2006, 0)].iter().all(|(o, m)| !is_heavy_wide(*o, *m) && max_voices_wide(*o, *m).is_none()));
        assert!(is_heavy_wide(0x2000, 3) && max_voices_wide(0x2000, 3).is_none(), "a wide machine nobody measured: the star alone (mgenie.c)");
        assert!(!is_heavy_in(StarList::Filter1, 7) && !is_heavy_in(StarList::Insert, 1), "no FILTER 1 or INSERT stars today");
    }

    #[test]
    fn every_listed_machine_has_a_catalog_entry() {
        let c = crate::Catalog::embedded();
        for t in WISHES {
            assert!(c.machine(t).is_some(), "type {t}");
        }
    }

    #[test]
    fn firmware_follows_the_kit() {
        let raw = include_bytes!("../../../testdata/kit_probe.raw").to_vec();
        let kit = crate::Kit::parse(&raw).unwrap();
        assert_eq!(firmware_of(&kit), Firmware::Wishes);
        let mut stock = raw.clone();
        for t in 0..16 {
            let base = crate::kit::SOUND_BASE + crate::kit::SOUND_LEN * t;
            stock[base + crate::kit::TYPE_OFFSET] = 1;
            // stock's zeros where dn2-wishes keeps a sound's link
            for off in crate::wishes::LINK_CELLS {
                stock[base + off] = 0;
                stock[base + off + 1] = 0;
            }
        }
        for b in &mut stock[crate::wishes::KIT_LINK_AT..crate::wishes::KIT_LINK_AT + 14] {
            *b = 0;
        }
        let kit = crate::Kit::parse(&stock).unwrap();
        assert_eq!(firmware_of(&kit), Firmware::Stock);
        // one sound link alone (stock machines, no kit link) still means dn2-wishes, as in capture/live-kit.raw
        let live = crate::Kit::parse(include_bytes!("../../../testdata/live-kit.raw")).unwrap();
        assert!(live.sounds.iter().all(|s| STOCK.contains(&s.machine_type)) && live.sounds.iter().any(|s| s.wishes_link().is_some()));
        assert_eq!(firmware_of(&live), Firmware::Wishes);
        assert_eq!(list(Firmware::Stock), &STOCK);
    }
}
