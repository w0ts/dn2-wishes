// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The ONE allow-list of message classes the app may send to the DN2 (protocol.md, "Message classes").
//!
//! Every message goes out as `10 cc | 00 01 | u32 BE payload length | u16 BE payload length | checksum | payload`
//! inside an `e0` async body on the plugin's async channel (Engine port 46010, or USB EP 0x02). Never on 46000.
//!
//! Measured on stock OS 1.12 in the dn2-wishes emulator (2026-12-17):
//! - `05` a sound parameter: payload `00 TT | id | value`. **Kit FX ids sent here write the TRACK's sound record**
//!   at `44 + 2*slot` (THR changed T1 rec+164): never allowed ([`kit_fx_cell`] ids are refused).
//! - `06` a sound header (125 B, [`crate::header`]): the only Overbridge message that commits a machine.
//! - `09` a kit FX / master value: payload `00 10 | id | value` (track field 0x10). Not the `09` control message.
//! - `0f` a track level: payload `00 TT | 00 0a | value`; stored in the kit header at `28 + 2*TT`.
//! - `0a` the master compressor's routing: payload = the whole mask, u32 BE ([`crate::comproute`]; read from the 1.12
//!   code 2026-12-21, not yet measured on a DN2 or in the emulator).
//!
//! [`Checked`] can only be made here, after the checks; transports send nothing else through `send_checked`.

use crate::error::{Error, Result};
use crate::message::{payload_checksum, KIND_TO_DEVICE};
use crate::transport::MAX_PARAM_ID;

pub const CLASS_PARAM: u8 = 0x05;
pub const CLASS_SOUND_HEADER: u8 = 0x06;
pub const CLASS_KIT_FX: u8 = 0x09;
pub const CLASS_TRACK_LEVEL: u8 = 0x0f;
pub const CLASS_COMP_ROUTE: u8 = 0x0a;
/// The track field of a kit FX message.
pub const KIT_TRACK: u8 = 0x10;
pub const ID_TRACK_LEVEL: u16 = 0x000a;
/// Kit offset of the track levels (16 x u16 BE, default 100).
pub const TRACK_LEVEL_BASE: usize = 28;
/// Kit offset of kit FX cell 0: cell `c` sits at `KIT_FX_BASE + 2*c` (u16 BE, as a sound cell).
pub const KIT_FX_BASE: usize = 5760;

/// Kit FX / master ids and their kit cells (measured: 0x6e 25, 0x77 32, 0x83 42, 0x8c 49, 0x9e 60, 0xa0 61, 0xa5 and
/// 0xa6 66, 0xa9 69; the others follow their neighbours [I], each default checked against capture/live-kit.raw).
/// Ids that share a cell are views of one stored value (two names in the firmware's table).
const KIT_FX: &[(u16, u8)] = &[
    // chorus: DPTH SPD HPF WDTH DEL REV CHR/VOL
    (0x6e, 25), (0x6f, 26), (0x70, 27), (0x71, 28), (0x72, 29), (0x73, 30), (0x74, 31), (0x75, 31),
    // delay: TIME X WID FDBK HPF LPF REV DEL/VOL ROUTING
    (0x77, 32), (0x78, 33), (0x79, 34), (0x7a, 35), (0x7b, 36), (0x7c, 37), (0x7d, 38), (0x7e, 39), (0x7f, 39),
    (0x80, 40),
    // reverb: PRE DEC FREQ GAIN HPF LPF REV/VOL ROUTING
    (0x82, 41), (0x83, 42), (0x84, 43), (0x85, 44), (0x86, 45), (0x87, 46), (0x88, 47), (0x89, 47), (0x8a, 48),
    // ext in
    (0x8c, 49), (0x8d, 49), (0x8e, 49), (0x8f, 50), (0x90, 51), (0x91, 51), (0x92, 52), (0x93, 53), (0x94, 53),
    (0x95, 54), (0x96, 55), (0x97, 55), (0x98, 56), (0x99, 57), (0x9a, 57), (0x9b, 58), (0x9c, 59),
    // master: overdrive, compressor THR ATK REL MUP RAT SCS SCF MIX, pattern volume
    (0x9e, 60), (0xa0, 61), (0xa1, 62), (0xa2, 63), (0xa3, 64), (0xa4, 65), (0xa5, 66), (0xa6, 66), (0xa7, 67),
    (0xa8, 68), (0xa9, 69),
];

/// The id range of the kit FX block: no id in it ever goes through class 05.
pub const KIT_FX_IDS: std::ops::RangeInclusive<u16> = 0x6e..=0xa9;

/// The kit offset of a kit FX / master id's cell, `None` for any other id.
pub fn kit_fx_cell(id: u16) -> Option<usize> {
    KIT_FX.iter().find(|(i, _)| *i == id).map(|(_, c)| KIT_FX_BASE + 2 * *c as usize)
}

/// Every kit FX id, in table order.
pub fn kit_fx_ids() -> impl Iterator<Item = u16> {
    KIT_FX.iter().map(|(i, _)| *i)
}

/// The kit offset of a track's level.
pub fn track_level_cell(track: u8) -> Option<usize> {
    (track < 16).then(|| TRACK_LEVEL_BASE + 2 * track as usize)
}

/// Ids with no proven write: Solo, Mute, Pattern Mute, Active Track, Global Mix Mode. `10 05` with 7, 8 or 10 changed
/// no kit byte in the emulator [M]; the app shows them, never writes them.
pub const NO_WRITE_IDS: [u16; 5] = [0x0007, 0x0008, 0x0009, 0x000f, 0x0010];

/// A message that passed the allow-list: the 14-byte message header + payload, ready for an `e0` async body.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Checked {
    class: u8,
    bytes: Vec<u8>,
}

impl Checked {
    pub fn class(&self) -> u8 {
        self.class
    }
    pub fn bytes(&self) -> &[u8] {
        &self.bytes
    }
}

fn refuse(why: String) -> Error {
    Error::Protocol(format!("refused: {why}"))
}

fn short_payload(class: u8, track: u8, id: u16, value: u16) -> Result<Checked> {
    let mut p = vec![0u8, track];
    p.extend_from_slice(&id.to_be_bytes());
    p.extend_from_slice(&value.to_be_bytes());
    check(class, &p)
}

/// The message for a parameter write, routed by id: kit FX -> 09, track level -> 0f, anything else -> 05.
pub fn param(track: u8, id: u16, value: u16) -> Result<Checked> {
    if kit_fx_cell(id).is_some() {
        return short_payload(CLASS_KIT_FX, KIT_TRACK, id, value);
    }
    if id == ID_TRACK_LEVEL {
        return short_payload(CLASS_TRACK_LEVEL, track, id, value);
    }
    short_payload(CLASS_PARAM, track, id, value)
}

/// Write one parameter through a transport, routed by id ([`param`]); every app write goes through here.
pub fn write(t: &dyn crate::Transport, track: u8, id: u16, value: u16) -> Result<()> {
    let m = param(track, id, value)?;
    if m.class() == CLASS_PARAM {
        // byte-identical to the checked message (test `class_05_is_byte_identical_to_encode_set`)
        t.set_parameter(track, id, value)
    } else {
        t.send_checked(&m)
    }
}

/// Commit `machine_type` on `track` through a sound header built from the track's CURRENT record. The DN2 gives the machine
/// its defaults (measured for every machine on Wishes 2.0's build 72cb238b, 2026-12-19: as MACHINE SEL does); values sent
/// after the header stay.
pub fn set_machine(t: &dyn crate::Transport, track: u8, record: &[u8], machine_type: u8) -> Result<()> {
    let h = crate::header::build(track, record, machine_type)?;
    t.send_checked(&check(CLASS_SOUND_HEADER, &h)?)
}

/// Set FILTER 1's machine on `track` through a sound header built from the track's CURRENT record (its machine kept).
pub fn set_filter(t: &dyn crate::Transport, track: u8, record: &[u8], filter: u8) -> Result<()> {
    let h = crate::header::build_filter(track, record, filter)?;
    t.send_checked(&check(CLASS_SOUND_HEADER, &h)?)
}

/// The message that sets the master compressor's routing to `mask` (every bit at once, [`crate::comproute`]).
pub fn comp_route(mask: u32) -> Result<Checked> {
    check(CLASS_COMP_ROUTE, &mask.to_be_bytes())
}

/// Send the master compressor's routing through a transport.
pub fn write_comp_route(t: &dyn crate::Transport, mask: u32) -> Result<()> {
    t.send_checked(&comp_route(mask)?)
}

/// Check a class + payload against the allow-list and build the message.
pub fn check(class: u8, payload: &[u8]) -> Result<Checked> {
    match class {
        CLASS_PARAM | CLASS_KIT_FX | CLASS_TRACK_LEVEL => check_short(class, payload)?,
        CLASS_SOUND_HEADER => check_header(payload)?,
        CLASS_COMP_ROUTE => check_comp_route(payload)?,
        _ => return Err(refuse(format!("message class {class:02x} is not on the allow-list (05, 06, 09, 0a, 0f)"))),
    }
    let n = payload.len();
    let mut b = vec![KIND_TO_DEVICE, class, 0x00, 0x01];
    b.extend_from_slice(&(n as u32).to_be_bytes());
    b.extend_from_slice(&(n as u16).to_be_bytes());
    b.extend_from_slice(&[0, 0]);
    b.extend_from_slice(&payload_checksum(payload).to_be_bytes());
    b.extend_from_slice(payload);
    Ok(Checked { class, bytes: b })
}

fn check_short(class: u8, p: &[u8]) -> Result<()> {
    if p.len() != 6 || p[0] != 0 {
        return Err(refuse(format!("class {class:02x} payload of {} bytes", p.len())));
    }
    let (track, id) = (p[1], u16::from_be_bytes([p[2], p[3]]));
    if id > MAX_PARAM_ID || NO_WRITE_IDS.contains(&id) {
        return Err(refuse(format!("id {id:#06x} has no proven write")));
    }
    match class {
        CLASS_KIT_FX if track != KIT_TRACK || kit_fx_cell(id).is_none() => {
            Err(refuse(format!("class 09 takes kit FX ids with track 0x10 (got {track:#04x} {id:#06x})")))
        }
        CLASS_TRACK_LEVEL if track > 15 || id != ID_TRACK_LEVEL => {
            Err(refuse(format!("class 0f takes id 0x000a on tracks 0..15 (got {track} {id:#06x})")))
        }
        CLASS_PARAM if track > 15 => Err(refuse(format!("class 05 on track {track}"))),
        // the whole kit FX block (0x6e..=0xa9), its unnamed gaps (0x76, 0x81, 0x8b, 0x9d, 0x9f) included
        CLASS_PARAM if kit_fx_cell(id).is_some() || KIT_FX_IDS.contains(&id) => {
            Err(refuse(format!("kit FX id {id:#06x} through class 05 would write the track's sound record")))
        }
        CLASS_PARAM if id == ID_TRACK_LEVEL => Err(refuse("the track level goes through class 0f".into())),
        _ => Ok(()),
    }
}

fn check_comp_route(p: &[u8]) -> Result<()> {
    let [a, b, c, d] = p else { return Err(refuse(format!("class 0a payload of {} bytes (the mask is 4)", p.len()))) };
    let mask = u32::from_be_bytes([*a, *b, *c, *d]);
    if mask & !crate::comproute::VALID != 0 {
        return Err(refuse(format!("compressor routing {mask:#010x} sets bits the DN2 does not use (19 and up)")));
    }
    Ok(())
}

fn check_header(p: &[u8]) -> Result<()> {
    if p.len() != crate::header::HEADER_LEN {
        return Err(refuse(format!("sound header of {} bytes", p.len())));
    }
    if p[0] != 0 || p[1] > 15 {
        return Err(refuse(format!("sound header for track {:02x}{:02x}", p[0], p[1])));
    }
    if !crate::header::is_filter(p[crate::header::FILTER_AT]) {
        return Err(refuse(format!("filter type {} is not one of FILTER 1's machines", p[crate::header::FILTER_AT])));
    }
    if !crate::machines::is_known_type(p[crate::header::TYPE_AT]) {
        return Err(refuse(format!("machine type {} is not in any machine list", p[crate::header::TYPE_AT])));
    }
    Ok(())
}

/// The `e0` async body that carries a checked message (direction app -> DN2).
pub fn async_body(seq: u8, m: &Checked) -> Vec<u8> {
    let mut b = vec![0xe0, 0x02, 0x00, 0x00, 0x02, seq, 0xff, 0xff, 0xff, 0xff, 0, 0, 0, 0];
    b.extend_from_slice(m.bytes());
    b
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::message::encode_set;

    #[test]
    fn class_05_is_byte_identical_to_encode_set() {
        let m = param(1, 0x013c, 0x3f00).unwrap();
        assert_eq!(m.class(), CLASS_PARAM);
        assert_eq!(m.bytes(), &encode_set(1, 0x013c, 0x3f00)[..]);
        assert_eq!(async_body(0x96, &m), crate::message::async_body(0x96, &encode_set(1, 0x013c, 0x3f00)));
    }

    #[test]
    fn fx_ids_route_to_class_09_with_track_0x10_never_05() {
        for id in kit_fx_ids() {
            let m = param(3, id, 0x2a00).unwrap();
            assert_eq!((m.class(), m.bytes()[15]), (CLASS_KIT_FX, KIT_TRACK), "{id:#06x}");
            let p = [0, 3, (id >> 8) as u8, id as u8, 0x2a, 0];
            assert!(check(CLASS_PARAM, &p).is_err(), "{id:#06x} must never go through class 05");
        }
        for id in KIT_FX_IDS {
            assert!(param(3, id, 0x2a00).map_or(true, |m| m.class() != CLASS_PARAM), "{id:#06x}: no class 05 in the kit FX block");
        }
        assert_eq!(param(3, 0x6d, 0x2a00).unwrap().class(), CLASS_PARAM);
    }

    #[test]
    fn track_level_routes_to_class_0f() {
        let m = param(5, ID_TRACK_LEVEL, 0x5500).unwrap();
        assert_eq!(m.bytes()[..16], [0x10, 0x0f, 0, 1, 0, 0, 0, 6, 0, 6, 0, 0, 0, 0x64, 0, 5]);
        assert!(check(CLASS_PARAM, &[0, 5, 0, 0x0a, 0x55, 0]).is_err());
        assert!(check(CLASS_TRACK_LEVEL, &[0, 5, 0, 0x0b, 0x55, 0]).is_err());
    }

    #[test]
    fn other_classes_and_unproven_ids_are_refused() {
        for class in [0x00u8, 0x04, 0x10, 0x11, 0x13, 0x1b, 0x2d, 0x2e] {
            assert!(check(class, &[0, 0, 0, 6, 1, 0]).is_err(), "{class:02x}");
        }
        for id in NO_WRITE_IDS {
            assert!(param(0, id, 0x0100).is_err(), "{id:#06x}");
        }
        assert!(check(CLASS_KIT_FX, &[0, 0, 0, 0xa0, 0x2a, 0]).is_err(), "09 needs track 0x10");
        assert!(check(CLASS_KIT_FX, &[0, 0x10, 0, 0x27, 0x2a, 0]).is_err(), "09 takes only kit FX ids");
        assert!(param(16, 0x0027, 0).is_err());
        assert!(param(0, 0x0184, 0).is_err());
    }

    #[test]
    fn compressor_routing_is_class_0a_with_the_whole_mask() {
        let m = comp_route(0x0003_fffb).unwrap();
        assert_eq!(m.class(), CLASS_COMP_ROUTE);
        // 10 0a 00 01 | length 4 (u32, u16) | 00 00 | byte sum | mask BE
        assert_eq!(m.bytes(), &[0x10, 0x0a, 0, 1, 0, 0, 0, 4, 0, 4, 0, 0, 0x01, 0xfd, 0x00, 0x03, 0xff, 0xfb][..]);
        assert_eq!(comp_route(crate::comproute::VALID).unwrap().bytes()[14..], [0, 0x07, 0xff, 0xff]);
        assert!(comp_route(1 << 19).is_err(), "no bit above the send FX");
        assert!(check(CLASS_COMP_ROUTE, &[0, 0, 0xff]).is_err());
        assert!(check(CLASS_COMP_ROUTE, &[0, 0x10, 0, 0, 0, 0]).is_err(), "not the 6-byte form of 09");
    }

    #[test]
    fn measured_fx_cells() {
        // the emulator's class-09 writes (2026-12-17)
        for (id, off) in [(0xa0, 5882), (0x9e, 5880), (0xa9, 5898), (0x83, 5844), (0x8c, 5858), (0x6e, 5810), (0x77, 5824), (0xa5, 5892), (0xa6, 5892)] {
            assert_eq!(kit_fx_cell(id), Some(off), "{id:#06x}");
        }
        assert_eq!(track_level_cell(5), Some(38));
        assert_eq!(track_level_cell(16), None);
    }
}
