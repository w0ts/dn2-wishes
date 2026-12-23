// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The 20-byte parameter messages and their 14-byte async-frame header (protocol.md, "Parameter messages").
//!
//! `KK cc | 2 B | 2 B | 00 06 | 00 06 | 4 B checksum | 00 TT | PP PP | VV VV`
//! `KK` 0x30 from the DN2, 0x10 to it. `cc` 05 = a parameter, 1b = the active track (id 0x000f).
//! Checksum = byte sum of the 6 payload bytes: first half of the 4-byte field from the DN2, second half from the app.

use crate::error::{Error, Result};

pub const MESSAGE_LEN: usize = 20;
/// `e0 02 00 00 | dir | seq | ff ff ff ff | 00 00 00 00`
pub const ASYNC_HEADER_LEN: usize = 14;
const ASYNC_UNSOLICITED: [u8; 4] = [0xe0, 0x02, 0x00, 0x00];

pub const KIND_FROM_DEVICE: u8 = 0x30;
pub const KIND_TO_DEVICE: u8 = 0x10;
pub const CLASS_PARAM: u8 = 0x05;
pub const CLASS_ACTIVE_TRACK: u8 = 0x1b;
pub const ID_ACTIVE_TRACK: u16 = 0x000f;
/// Class 1b, id 0x0008: a track's sequencer mute (value high byte 01 muted, 00 unmuted; capture/mute-t2t16b.log).
pub const ID_SEQ_MUTE: u16 = 0x0008;

/// One decoded parameter message.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ParamMsg {
    pub class: u8,
    pub track: u8,
    pub id: u16,
    /// High byte = the 0..127 value, low byte = fine.
    pub value: u16,
}

impl ParamMsg {
    pub fn value_hi(&self) -> u8 {
        (self.value >> 8) as u8
    }
}

/// The checksum field's value: the byte sum of the payload.
pub fn payload_checksum(p: &[u8]) -> u16 {
    payload_sum(p)
}

fn payload_sum(p: &[u8]) -> u16 {
    p.iter().map(|b| *b as u16).sum()
}

/// Decode a message sent by the DN2 (`30 05` / `30 1b`).
pub fn decode_from_device(m: &[u8]) -> Result<ParamMsg> {
    decode(m, KIND_FROM_DEVICE)
}

/// Decode a message sent by the app (`10 05`), used in tests and for echoes.
pub fn decode_from_app(m: &[u8]) -> Result<ParamMsg> {
    decode(m, KIND_TO_DEVICE)
}

fn decode(m: &[u8], kind: u8) -> Result<ParamMsg> {
    if m.len() < MESSAGE_LEN {
        return Err(Error::Protocol(format!("parameter message of {} bytes", m.len())));
    }
    if m[0] != kind {
        return Err(Error::Protocol(format!("message kind {:02x}, wanted {kind:02x}", m[0])));
    }
    if m[6..10] != [0x00, 0x06, 0x00, 0x06] {
        return Err(Error::Protocol("message length fields are not 6/6".into()));
    }
    let sum = payload_sum(&m[14..20]);
    let field = if kind == KIND_FROM_DEVICE { u16::from_be_bytes([m[10], m[11]]) } else { u16::from_be_bytes([m[12], m[13]]) };
    if field != sum {
        return Err(Error::Protocol(format!("checksum {field:#06x}, payload sums to {sum:#06x}")));
    }
    if m[14] != 0 || m[15] > 31 {
        return Err(Error::Protocol(format!("track field {:02x}{:02x}", m[14], m[15])));
    }
    Ok(ParamMsg { class: m[1], track: m[15], id: u16::from_be_bytes([m[16], m[17]]), value: u16::from_be_bytes([m[18], m[19]]) })
}

/// Encode `10 05` for the DN2 exactly as Elektron's app writes it.
pub fn encode_set(track: u8, id: u16, value: u16) -> [u8; MESSAGE_LEN] {
    let mut m = [0u8; MESSAGE_LEN];
    m[0] = KIND_TO_DEVICE;
    m[1] = CLASS_PARAM;
    m[3] = 0x01; // constant in every captured app message (ob1.pcap)
    m[7] = 0x06;
    m[9] = 0x06;
    m[15] = track;
    m[16..18].copy_from_slice(&id.to_be_bytes());
    m[18..20].copy_from_slice(&value.to_be_bytes());
    let sum = payload_sum(&m[14..20]);
    m[12..14].copy_from_slice(&sum.to_be_bytes());
    m
}

/// The unsolicited async body that carries `msg`, direction app -> Engine (`e0 02 00 00 02 seq ff*4 00*4`).
pub fn async_body(seq: u8, msg: &[u8; MESSAGE_LEN]) -> Vec<u8> {
    let mut b = Vec::with_capacity(ASYNC_HEADER_LEN + MESSAGE_LEN);
    b.extend_from_slice(&ASYNC_UNSOLICITED);
    b.extend_from_slice(&[0x02, seq, 0xff, 0xff, 0xff, 0xff, 0, 0, 0, 0]);
    b.extend_from_slice(msg);
    b
}

/// The message inside an unsolicited async body coming from the Engine, if it is one with a payload.
/// Heartbeats (all-zero message) and everything else give `None`.
pub fn unsolicited_message(body: &[u8]) -> Option<&[u8]> {
    if body.len() < ASYNC_HEADER_LEN + MESSAGE_LEN || body[..4] != ASYNC_UNSOLICITED {
        return None;
    }
    let m = &body[ASYNC_HEADER_LEN..];
    if m.iter().all(|b| *b == 0) {
        None
    } else {
        Some(m)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(s: &str) -> Vec<u8> {
        s.split_whitespace().map(|b| u8::from_str_radix(b, 16).unwrap()).collect()
    }

    // capture/knobs2.txt (DN2 -> app, T3 DRUM knob)
    #[test]
    fn decodes_dn2_messages_from_knobs2() {
        let m = decode_from_device(&hex("30 05 00 00 00 00 00 06 00 06 00 76 00 00 00 02 01 02 67 0a")).unwrap();
        assert_eq!(m, ParamMsg { class: 5, track: 2, id: 0x0102, value: 0x670a });
        assert_eq!(m.value_hi(), 0x67);
        let m = decode_from_device(&hex("30 05 00 00 00 00 00 06 00 06 01 67 00 00 00 02 01 02 68 fa")).unwrap();
        assert_eq!((m.track, m.id, m.value), (2, 0x0102, 0x68fa));
        let m = decode_from_device(&hex("30 05 00 00 00 00 00 06 00 06 01 2a 00 00 00 02 01 02 6b ba")).unwrap();
        assert_eq!(m.value, 0x6bba);
    }

    // capture/ob2.txt / knobs2.txt: the active track changed
    #[test]
    fn decodes_active_track() {
        let m = decode_from_device(&hex("30 1b 00 00 00 00 00 06 00 06 00 13 00 00 00 02 00 0f 00 02")).unwrap();
        assert_eq!((m.class, m.track, m.id, m.value), (CLASS_ACTIVE_TRACK, 2, ID_ACTIVE_TRACK, 2));
        let m = decode_from_device(&hex("30 1b 00 00 00 00 00 06 00 06 00 11 00 00 00 01 00 0f 00 01")).unwrap();
        assert_eq!(m.track, 1);
    }

    #[test]
    fn rejects_bad_checksum_and_wrong_direction() {
        assert!(decode_from_device(&hex("30 05 00 00 00 00 00 06 00 06 00 77 00 00 00 02 01 02 67 0a")).is_err());
        assert!(decode_from_app(&hex("30 05 00 00 00 00 00 06 00 06 00 76 00 00 00 02 01 02 67 0a")).is_err());
        assert!(decode_from_device(&hex("30 05 00 00")).is_err());
    }

    // capture/ob1.pcap, app -> Engine (python3 capture/dump.py capture/ob1.pcap): the app's own `10 05` messages
    const APP_SETS: [(&str, u8, u16, u16); 4] = [
        ("10 05 00 01 00 00 00 06 00 06 00 00 00 7d 00 01 01 3c 3f 00", 1, 0x013c, 0x3f00),
        ("10 05 00 01 00 00 00 06 00 06 00 00 00 7c 00 01 01 3c 3e 00", 1, 0x013c, 0x3e00),
        ("10 05 00 01 00 00 00 06 00 06 00 00 00 78 00 01 01 3c 3a 00", 1, 0x013c, 0x3a00),
        ("10 05 00 01 00 00 00 06 00 06 00 00 00 6a 00 01 01 3c 2c 00", 1, 0x013c, 0x2c00),
    ];

    #[test]
    fn encode_reproduces_the_apps_set_messages_byte_for_byte() {
        for (h, track, id, value) in APP_SETS {
            assert_eq!(encode_set(track, id, value).to_vec(), hex(h), "{h}");
            let d = decode_from_app(&hex(h)).unwrap();
            assert_eq!((d.track, d.id, d.value), (track, id, value));
        }
    }

    #[test]
    fn async_body_matches_the_captured_frame() {
        // e0 02 00 00 02 96 ff ff ff ff 00 00 00 00 | 10 05 ... (ob1.pcap, 27.145 s)
        let want = hex("e0 02 00 00 02 96 ff ff ff ff 00 00 00 00 10 05 00 01 00 00 00 06 00 06 00 00 00 7d 00 01 01 3c 3f 00");
        assert_eq!(async_body(0x96, &encode_set(1, 0x013c, 0x3f00)), want);
        assert_eq!(want.len(), 34);
    }

    #[test]
    fn unsolicited_message_skips_heartbeats() {
        let beat = hex("e0 02 00 00 04 f1 ff ff ff ff 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00");
        assert!(unsolicited_message(&beat).is_none());
        let real = hex("e0 02 00 00 04 f3 ff ff ff ff 00 00 00 00 30 05 00 00 00 00 00 06 00 06 00 76 00 00 00 02 01 02 67 0a");
        let m = unsolicited_message(&real).unwrap();
        assert_eq!(decode_from_device(m).unwrap().id, 0x0102);
        assert!(unsolicited_message(&hex("e1 02 00 00 00 64")).is_none());
    }
}
