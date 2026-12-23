// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The active kit object (`20 0e`), LZ4-decompressed (protocol.md, "Requests").
//!
//! Layout (measured): header `be ef ba ce`, version, kit name at +8; 16 sound records of 359 B from offset 60,
//! each: name at +12 (16 B), machine type at +244 (the firmware's stored-sound layout).
//! Parameter values: the firmware's sound-value slot `s` (design/params.json, 25..64 = machine window) sits at
//! record offset `44 + 2*s` as a big-endian u16 whose high byte is the 0..127 value (the low byte is fine).
//! Checked: FM Drum init sound (29 of 30 defaults match) and T3 DRUM's DCAY (slot 31) = 0x66fc against 0x670a on
//! the wire. The other cells (LFO, filter, amp, FX): `layout.rs`.

use crate::error::{Error, Result};

pub const MAGIC: [u8; 4] = [0xbe, 0xef, 0xba, 0xce];
pub const SOUND_COUNT: usize = 16;
pub const SOUND_BASE: usize = 60;
pub const SOUND_LEN: usize = 359;
pub const NAME_OFFSET: usize = 12;
pub const NAME_LEN: usize = 16;
pub const TYPE_OFFSET: usize = 244;
pub const KIT_NAME_OFFSET: usize = 8;
/// Record offset of the value slot 0; slot `s` is at `SLOT_BASE + 2*s`.
pub const SLOT_BASE: usize = 44;
pub const SLOT_FIRST: i32 = 25;
pub const SLOT_LAST: i32 = 64;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Sound {
    pub name: String,
    pub machine_type: u8,
    raw: Vec<u8>,
}

impl Sound {
    pub fn from_record(raw: &[u8]) -> Result<Sound> {
        if raw.len() != SOUND_LEN || raw[..4] != MAGIC {
            return Err(Error::Protocol("sound record has no be ef ba ce header".into()));
        }
        Ok(Sound { name: cstr(&raw[NAME_OFFSET..NAME_OFFSET + NAME_LEN]), machine_type: raw[TYPE_OFFSET], raw: raw.to_vec() })
    }

    /// The stored 0..127 value of a machine-window slot, `None` for a slot outside 25..64.
    pub fn slot_value(&self, slot: i32) -> Option<u8> {
        if !(SLOT_FIRST..=SLOT_LAST).contains(&slot) {
            return None;
        }
        self.raw.get(SLOT_BASE + 2 * slot as usize).copied()
    }

    /// The 0..127 value at a record offset (see `layout`), `None` outside the record.
    pub fn cell_value(&self, offset: usize) -> Option<u8> {
        self.raw.get(offset).copied()
    }

    /// The whole record, for diffs (write-readback checks).
    pub fn raw(&self) -> &[u8] {
        &self.raw
    }

    /// dn2-wishes' link to this sound's wishes record (FILTER 2, ENV2, LFO 4, routes), if the lane holds one.
    pub fn wishes_link(&self) -> Option<crate::wishes::Link> {
        crate::wishes::sound_link(&self.raw)
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Kit {
    pub name: String,
    pub sounds: Vec<Sound>,
    /// The 16 MIDI track records (268 B each, same value layout as a sound record), empty if the object is short.
    pub midi: Vec<Vec<u8>>,
    /// The decompressed object as read (for diffs).
    pub raw: Vec<u8>,
}

/// MIDI track records follow the sounds after a 160-byte block: `be ef ba ce`, name "MIDI n" at +12.
pub const MIDI_BASE: usize = SOUND_BASE + SOUND_COUNT * SOUND_LEN + 160;
pub const MIDI_LEN: usize = 268;

impl Kit {
    pub fn parse(data: &[u8]) -> Result<Kit> {
        let need = SOUND_BASE + SOUND_COUNT * SOUND_LEN;
        if data.len() < need || data[..4] != MAGIC {
            return Err(Error::Protocol(format!("kit object of {} bytes (need {need}) or wrong header", data.len())));
        }
        let name = cstr(&data[KIT_NAME_OFFSET..KIT_NAME_OFFSET + NAME_LEN]);
        let sounds = (0..SOUND_COUNT)
            .map(|t| Sound::from_record(&data[SOUND_BASE + SOUND_LEN * t..SOUND_BASE + SOUND_LEN * (t + 1)]))
            .collect::<Result<Vec<_>>>()?;
        let midi = (0..SOUND_COUNT)
            .map(|t| data.get(MIDI_BASE + MIDI_LEN * t..MIDI_BASE + MIDI_LEN * (t + 1)))
            .map(|r| r.filter(|r| r[..4] == MAGIC).map(<[u8]>::to_vec))
            .collect::<Option<Vec<_>>>()
            .unwrap_or_default();
        Ok(Kit { name, sounds, midi, raw: data.to_vec() })
    }

    /// The record that holds a track's parameter cells: the MIDI record for a MIDI track (type 4), else its sound.
    pub fn cell_value(&self, track: usize, offset: usize) -> Option<u8> {
        let sound = self.sounds.get(track)?;
        if sound.machine_type == 4 {
            if let Some(m) = self.midi.get(track) {
                return m.get(offset).copied();
            }
            return None;
        }
        sound.cell_value(offset)
    }

    /// The whole cell as the wire u16 (high byte = value, low byte = fine). A sound record's cells are big-endian
    /// u16; a MIDI track's record is read a byte per cell, so its fine byte is 0.
    pub fn cell_word(&self, track: usize, offset: usize) -> Option<u16> {
        let sound = self.sounds.get(track)?;
        if sound.machine_type == 4 {
            return self.cell_value(track, offset).map(|hi| (hi as u16) << 8);
        }
        let hi = *sound.raw.get(offset)?;
        let lo = sound.raw.get(offset + 1).copied().unwrap_or(0);
        Some(u16::from_be_bytes([hi, lo]))
    }
}

fn cstr(b: &[u8]) -> String {
    let end = b.iter().position(|c| *c == 0).unwrap_or(b.len());
    String::from_utf8_lossy(&b[..end]).trim_end().to_string()
}

/// Joins the pieces of one answer and decompresses it.
///
/// Each answer body is `e1 02 00 00 | dir | seq | u32 BE request | u32 BE offset | piece`, a piece being a 14-byte
/// header `21 TT 00 II 80 00 | u16 BE total | u16 BE piece length | u16 checksum | 00 00` and its data.
#[derive(Default)]
pub struct Reassembler {
    pieces: std::collections::BTreeMap<u32, Vec<u8>>,
    total: Option<usize>,
}

pub const PIECE_HEADER_LEN: usize = 14;

impl Reassembler {
    /// Feed one `e1` answer body; returns the joined (still compressed) data when complete.
    /// Byte 4 is NOT checked: it is DN2 state, not a direction. Measured 2026-12-17: `00` (1.1.1, Engine and USB),
    /// `02` (2.0 in the morning), `01` (2.0 from 13:10:40, after route edits on the DN2: the strict check then
    /// refused every kit). Answers are told from requests by byte 14 (`21` answer piece, `20` request).
    pub fn add_answer(&mut self, body: &[u8]) -> Result<Option<Vec<u8>>> {
        if body.len() < 14 + PIECE_HEADER_LEN || body[..4] != [0xe1, 0x02, 0x00, 0x00] || body[14] != 0x21 {
            return Ok(None);
        }
        let off = u32::from_be_bytes([body[10], body[11], body[12], body[13]]);
        let piece = &body[14..];
        let total = u16::from_be_bytes([piece[6], piece[7]]) as usize;
        self.total = Some(total);
        self.pieces.insert(off, piece[PIECE_HEADER_LEN..].to_vec());
        if self.pieces.values().map(Vec::len).sum::<usize>() >= total {
            let mut out = Vec::with_capacity(total);
            for p in self.pieces.values() {
                out.extend_from_slice(p);
            }
            out.truncate(total);
            return Ok(Some(out));
        }
        Ok(None)
    }
}

pub fn lz4_decompress(data: &[u8]) -> Result<Vec<u8>> {
    use std::io::Read;
    let mut out = Vec::new();
    lz4_flex::frame::FrameDecoder::new(data)
        .read_to_end(&mut out)
        .map_err(|e| Error::Protocol(format!("LZ4 frame: {e}")))?;
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    // The decompressed kit read from the real Engine on 2026-12-17 (capture/kit_probe.raw).
    const KIT: &[u8] = include_bytes!("../../../testdata/kit_probe.raw");

    #[test]
    fn parses_the_captured_kit() {
        let k = Kit::parse(KIT).unwrap();
        assert_eq!(k.name, "KIT 1");
        assert_eq!(k.sounds.len(), 16);
        assert_eq!((k.sounds[0].name.as_str(), k.sounds[0].machine_type), ("H_KICK", 4));
        assert_eq!((k.sounds[1].name.as_str(), k.sounds[1].machine_type), ("AN2 HOOVER SAW", 2));
        assert_eq!((k.sounds[2].name.as_str(), k.sounds[2].machine_type), ("DRM BD DUB", 56));
        assert_eq!((k.sounds[5].name.as_str(), k.sounds[5].machine_type), ("PRESET 6", 52));
        assert_eq!(k.sounds[15].name, "PRESET 16");
    }

    #[test]
    fn slot_values_match_the_wire_and_the_defaults() {
        let k = Kit::parse(KIT).unwrap();
        // T3 DRUM, DCAY (slot 31): 0x66 in the kit, 0x67 on the wire a moment later
        assert_eq!(k.sounds[2].slot_value(31), Some(0x66));
        // the whole cell keeps its fine byte
        assert_eq!(k.cell_word(2, SLOT_BASE + 2 * 31), Some(0x66fc));
        // a MIDI track's record: a byte per cell, fine 0
        assert_eq!(k.cell_word(0, 44 + 2 * 29), Some(32 << 8));
        // T2 FM Drum: END slot 34 default 64, RATIO slot 35 default 2, TUNE slot 25 is set (76)
        assert_eq!(k.sounds[1].slot_value(25), Some(76)); // TUNE, the sound's own value
        assert_eq!(k.sounds[1].slot_value(34), Some(64));
        assert_eq!(k.sounds[1].slot_value(35), Some(2));
        assert_eq!(k.sounds[1].slot_value(24), None);
        assert_eq!(k.sounds[1].slot_value(65), None);
    }

    #[test]
    fn midi_records_are_found() {
        let k = Kit::parse(KIT).unwrap();
        assert_eq!(k.midi.len(), 16);
        assert!(k.midi.iter().all(|m| m.len() == MIDI_LEN && m[12..18] == *b"MIDI 1" || m[12..18].starts_with(b"MIDI")));
        // PB (slot 29) default 32, CC1 select (slot 49) default 70
        assert_eq!(k.cell_value(0, 44 + 2 * 29), Some(32));
        assert_eq!(k.cell_value(0, 44 + 2 * 49), Some(70));
        // a short object has sounds but no MIDI records
        assert!(Kit::parse(&KIT[..SOUND_BASE + SOUND_COUNT * SOUND_LEN]).unwrap().midi.is_empty());
    }

    #[test]
    fn rejects_short_or_wrong_data() {
        assert!(Kit::parse(&KIT[..1000]).is_err());
        let mut bad = KIT.to_vec();
        bad[0] = 0;
        assert!(Kit::parse(&bad).is_err());
    }

    fn answer(off: u32, total: u16, data: &[u8]) -> Vec<u8> {
        let mut b = vec![0xe1, 0x02, 0x00, 0x00, 0x02, 0x64, 0xff, 0xff, 0xff, 0xff];
        b.extend_from_slice(&off.to_be_bytes());
        b.extend_from_slice(&[0x21, 0x0e, 0x00, 0x00, 0x80, 0x00]);
        b.extend_from_slice(&total.to_be_bytes());
        b.extend_from_slice(&(data.len() as u16).to_be_bytes());
        b.extend_from_slice(&[0, 0, 0, 0]);
        b.extend_from_slice(data);
        b
    }

    #[test]
    fn pieces_join_in_offset_order_and_lz4_decodes() {
        use std::io::Write;
        let mut enc = lz4_flex::frame::FrameEncoder::new(Vec::new());
        enc.write_all(KIT).unwrap();
        let packed = enc.finish().unwrap();
        let mut r = Reassembler::default();
        let chunks: Vec<(usize, &[u8])> = packed.chunks(300).scan(0usize, |o, c| { let r = (*o, c); *o += c.len(); Some(r) }).collect();
        let mut done = None;
        // out of order on purpose
        for (o, c) in chunks.iter().rev() {
            if let Some(d) = r.add_answer(&answer(*o as u32, packed.len() as u16, c)).unwrap() {
                done = Some(d);
            }
        }
        let joined = done.expect("complete");
        assert_eq!(joined, packed);
        assert_eq!(lz4_decompress(&joined).unwrap(), KIT);
    }

    #[test]
    fn requests_and_unrelated_bodies_are_ignored() {
        let mut r = Reassembler::default();
        assert!(r.add_answer(&[0xe0, 0x02, 0, 0, 4, 1, 0xff, 0xff, 0xff, 0xff, 0, 0, 0, 0, 0, 0]).unwrap().is_none());
        // our own request (dir 00, `20 0e`) padded to a piece's length is not an answer
        let mut req = crate::body::request_body(1, 0x0e, 0);
        req.resize(64, 0);
        assert!(r.add_answer(&req).unwrap().is_none());
    }

    #[test]
    fn usb_answers_with_direction_00_join_too() {
        // measured over USB 2026-12-17: `e1 02 00 00 | 00 | seq | 00 00 00 01 | 00 00 00 00 | 21 0e ...`, one piece
        use std::io::Write;
        let mut enc = lz4_flex::frame::FrameEncoder::new(Vec::new());
        enc.write_all(KIT).unwrap();
        let packed = enc.finish().unwrap();
        let mut b = answer(0, packed.len() as u16, &packed);
        b[4] = 0x00;
        b[6..10].copy_from_slice(&[0, 0, 0, 1]);
        let joined = Reassembler::default().add_answer(&b).unwrap().expect("one piece is the whole answer");
        assert_eq!(lz4_decompress(&joined).unwrap(), KIT);
        // byte 4 is DN2 state: 01 measured over USB from 13:10:40, any other value joins too
        for v in [0x01, 0x02, 0x04] {
            b[4] = v;
            let joined = Reassembler::default().add_answer(&b).unwrap().expect("byte 4 is not checked");
            assert_eq!(lz4_decompress(&joined).unwrap(), KIT);
        }
        // a request (20 at byte 14) is never an answer
        b[14] = 0x20;
        assert!(Reassembler::default().add_answer(&b).unwrap().is_none());
    }

    #[test]
    fn engine_answers_with_direction_00_join_too() {
        // measured through the Engine (46010) 2026-12-17, Wishes 1.1.1 TEST: dir 00, bytes 6..10 = the request's seq
        // (0x64), 10..14 = the piece offset; total 0x0434 = 1,076 B in a 1,020-B body (992 B) + a 112-B body (84 B).
        let first_hdr = hex("e1 02 00 00 00 19 00 00 00 64 00 00 00 00 21 0e 00 00 80 00 04 34 03 e0");
        let second_hdr = hex("e1 02 00 00 00 19 00 00 00 64 00 00 03 e0 21 0e 00 00 80 00 04 34 00 54");
        let data: Vec<u8> = (0..1076u32).map(|i| (i * 7 % 251) as u8).collect();
        let body = |hdr: &[u8], d: &[u8]| {
            let mut b = hdr.to_vec();
            b.extend_from_slice(&[0, 0, 0, 0]);
            b.extend_from_slice(d);
            b
        };
        let first = body(&first_hdr, &data[..992]);
        let second = body(&second_hdr, &data[992..]);
        assert_eq!((first.len(), second.len()), (1020, 112));
        let mut r = Reassembler::default();
        assert!(r.add_answer(&first).unwrap().is_none());
        assert_eq!(r.add_answer(&second).unwrap(), Some(data.clone()));
        // either order
        let mut r = Reassembler::default();
        assert!(r.add_answer(&second).unwrap().is_none());
        assert_eq!(r.add_answer(&first).unwrap(), Some(data));
    }

    fn hex(s: &str) -> Vec<u8> {
        s.split_whitespace().map(|b| u8::from_str_radix(b, 16).unwrap()).collect()
    }
}
