// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The sound header message (class `06`, 125-byte payload): the only Overbridge message that commits a machine.
//!
//! Measured on stock OS 1.12 in the dn2-wishes emulator (2026-12-17): `10 06` with type 1 for T2 (FM Tone) ran the
//! machine commit (the machine's parameter block went to its defaults, rec+94..+142) and wrote every other field into
//! the 359-byte record as below; nothing else in the kit changed. The firmware's parser reads the fields in this
//! order (read from the 1.12 code): a field it does not read (payload 37..53) is sent as zeros.
//!
//! | payload | record | what |
//! |---|---|---|
//! | 0..2 | | track `00 TT` |
//! | 2..6 | 8..12 | a 32-bit field (stored as is) |
//! | 6..22 | 12..28 | the sound name |
//! | 22 | 244 | machine type: a different type commits the machine (defaults) |
//! | 23 | 245 | filter type |
//! | 24..30 | 246..252 | six settings (24: 0..4, 25: 0..3, 26: 0..100, 27: on/off, 28: 0..60, 29: a multiple of 12) |
//! | 30..37 | 324..331 | seven settings (0..3, 0..2, 0..100, 0..2, three on/off) |
//! | 53..125 | 252..324 | 6 groups x 4 entries x (u16 id, i8 amount) |
//!
//! [`build`] copies every field from the CURRENT record, so the header changes the machine type and nothing else.

use crate::error::{Error, Result};
use crate::kit::{SOUND_LEN, TYPE_OFFSET};

pub const HEADER_LEN: usize = 125;
/// Payload offset of the machine type.
pub const TYPE_AT: usize = 22;
/// Payload offset of FILTER 1's machine (record +245): 0..5 = MULTI-MODE, LOWPASS 4, EQUALIZER, COMB -, LEGACY LP/HP,
/// COMB + (the ColdFire's order, as csrc/filter2/f2.h reads it).
pub const FILTER_AT: usize = 23;
pub const FILTER_OFFSET: usize = 245;
/// FILTER 1's machines by their value: stock's 0..5, then (Wishes) the ANALOG ones at 7..11; 6 is no machine
/// (csrc/filter2/f2.h, csrc/inserts/ovw_draw.c FILTER3).
pub const FILTERS: [&str; 12] = ["MULTI-MODE", "LOWPASS 4", "EQUALIZER", "COMB -", "LEGACY LP/HP", "COMB +", "", "SVF", "LADR", "OTA", "DIOD", "MS20"];
/// Stock 1.12's FILTER 1 machines are 0..5.
pub const STOCK_FILTERS: u8 = 6;

/// `v` is one of FILTER 1's machines (stock's or Wishes' ANALOG ones).
pub fn is_filter(v: u8) -> bool {
    FILTERS.get(v as usize).is_some_and(|n| !n.is_empty())
}

/// (payload offset, record offset, length): every copied field.
pub const FIELDS: [(usize, usize, usize); 7] = [
    (2, 8, 4),
    (6, 12, 16),
    (22, TYPE_OFFSET, 1),
    (23, 245, 1),
    (24, 246, 6),
    (30, 324, 7),
    (53, 252, 72),
];

/// The header for `track` built from its current 359-byte sound record, with the machine type set to `machine_type`.
pub fn build(track: u8, record: &[u8], machine_type: u8) -> Result<Vec<u8>> {
    if track > 15 {
        return Err(Error::Protocol(format!("sound header for track {track}")));
    }
    if record.len() != SOUND_LEN || record[..4] != crate::kit::MAGIC {
        return Err(Error::Protocol(format!("sound record of {} bytes or without its header", record.len())));
    }
    let mut p = vec![0u8; HEADER_LEN];
    p[1] = track;
    for (at, from, n) in FIELDS {
        p[at..at + n].copy_from_slice(&record[from..from + n]);
    }
    p[TYPE_AT] = machine_type;
    Ok(p)
}

/// The header for `track` from its current record with FILTER 1's machine set to `filter` (the machine type kept, so
/// the machine is not committed again).
pub fn build_filter(track: u8, record: &[u8], filter: u8) -> Result<Vec<u8>> {
    if !is_filter(filter) {
        return Err(Error::Protocol(format!("filter type {filter}")));
    }
    let mut p = build(track, record, record.get(crate::kit::TYPE_OFFSET).copied().unwrap_or(0))?;
    p[FILTER_AT] = filter;
    Ok(p)
}

/// What the firmware stores from a header, as measured (for tests and for `--usb-set-machine`'s expectation):
/// the record with every header field written. The machine's own parameter block is not modelled.
pub fn apply(record: &[u8], header: &[u8]) -> Vec<u8> {
    let mut r = record.to_vec();
    for (at, to, n) in FIELDS {
        r[to..to + n].copy_from_slice(&header[at..at + n]);
    }
    r
}

/// The record bytes a header writes (every field's range), for diffs.
pub fn written_offsets() -> impl Iterator<Item = usize> {
    FIELDS.into_iter().flat_map(|(_, to, n)| to..to + n)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_filter_header_changes_the_filter_byte_only() {
        let mut r = record();
        r[TYPE_OFFSET] = 1;
        let h = build_filter(3, &r, 4).unwrap();
        assert_eq!((h[1], h[TYPE_AT], h[FILTER_AT]), (3, 1, 4));
        let after = apply(&r, &h);
        let changed: Vec<usize> = (0..SOUND_LEN).filter(|&i| after[i] != r[i]).collect();
        assert_eq!(changed, vec![FILTER_OFFSET]);
        assert!(build_filter(3, &r, 6).is_err());
    }

    fn record() -> Vec<u8> {
        let mut r: Vec<u8> = (0..SOUND_LEN).map(|i| (i * 7 + 3) as u8).collect();
        r[..4].copy_from_slice(&crate::kit::MAGIC);
        r[TYPE_OFFSET] = 0;
        r
    }

    #[test]
    fn round_trip_changes_only_the_type() {
        let r = record();
        let h = build(1, &r, 1).unwrap();
        assert_eq!(h.len(), HEADER_LEN);
        assert_eq!(&h[..2], &[0, 1]);
        assert!(h[37..53].iter().all(|b| *b == 0), "fields the firmware does not read stay zero");
        let after = apply(&r, &h);
        let diff: Vec<usize> = (0..SOUND_LEN).filter(|o| after[*o] != r[*o]).collect();
        assert_eq!(diff, vec![TYPE_OFFSET]);
        assert_eq!(apply(&r, &build(1, &r, 0).unwrap()), r, "same type: identical record");
    }

    #[test]
    fn fields_cover_distinct_record_bytes() {
        let mut seen = std::collections::HashSet::new();
        for o in written_offsets() {
            assert!(seen.insert(o), "record byte {o} written twice");
            assert!(o < SOUND_LEN);
        }
        assert_eq!(seen.len(), 4 + 16 + 1 + 1 + 6 + 7 + 72);
    }

    // The emulator run (2026-12-17): a header with marker values into T2; the record bytes that came back.
    #[test]
    fn matches_the_emulator_measurement() {
        let mut h = vec![0u8, 1, 0x11, 0x22, 0x33, 0x44];
        h.extend_from_slice(b"PROBE\0\0\0\0\0\0\0\0\0\0\0");
        h.extend_from_slice(&[1, 1, 3, 2, 77, 1, 33, 0, 2, 1, 55, 1, 1, 0, 1]);
        h.extend_from_slice(&[0; 16]);
        for g in 0..6u8 {
            for e in 0..4u8 {
                let depth = if e == 0 { 0 } else { 0x10 + g * 4 + e };
                h.extend_from_slice(&[0, 1 + g * 4 + e, depth]);
            }
        }
        assert_eq!(h.len(), HEADER_LEN);
        let r = apply(&record(), &h);
        assert_eq!(&r[8..12], &[0x11, 0x22, 0x33, 0x44]);
        assert_eq!(&r[12..17], b"PROBE");
        assert_eq!(&r[244..252], &[1, 1, 3, 2, 77, 1, 33, 0]);
        assert_eq!(&r[252..258], &[0, 1, 0, 0, 2, 0x11]);
        assert_eq!(&r[321..331], &[0, 0x18, 0x27, 2, 1, 55, 1, 1, 0, 1]);
        assert_eq!(build(1, &r, 1).unwrap(), h);
    }

    #[test]
    fn refuses_bad_input() {
        assert!(build(16, &record(), 1).is_err());
        assert!(build(0, &record()[..300], 1).is_err());
        let mut r = record();
        r[0] = 0;
        assert!(build(0, &r, 1).is_err());
    }
}
