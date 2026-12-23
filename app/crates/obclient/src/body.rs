// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Async bodies, transport-free: the same bytes travel bare over USB (interface 3, option B) and inside the
//! Engine's `79 a3 71 36` + length frames on port 46010 (option A). protocol.md, option-b-direct-usb.md.

use crate::kit::{lz4_decompress, Kit, Reassembler};
use crate::message::{self, CLASS_ACTIVE_TRACK, ID_ACTIVE_TRACK, ID_SEQ_MUTE};
use crate::transport::{Event, ParamChange};

/// Object type of the active kit (`20 0e` request, `21 0e` answer).
pub const OBJ_KIT: u8 = 0x0e;

/// A 36-byte request for object `tt`, index `idx` (`20 TT 00 II 00 00 00 08 00 08` + zeros), as probe.py sends it.
/// Sent unchanged on both transports (measured over USB 2026-12-17: answered in 17-25 ms).
pub fn request_body(seq: u8, tt: u8, idx: u8) -> Vec<u8> {
    let mut r = vec![0xe1, 0x02, 0x00, 0x00, 0x00, seq, 0xff, 0xff, 0xff, 0xff, 0, 0, 0, 0];
    r.extend_from_slice(&[0x20, tt, 0x00, idx, 0x00, 0x00, 0x00, 0x08, 0x00, 0x08]);
    r.extend_from_slice(&[0u8; 12]);
    r
}

/// True for an `e1` answer piece of object `tt` (`21 TT` after the 14-byte async header).
pub fn is_answer_of(body: &[u8], tt: u8) -> bool {
    body.len() > 15 && body[0] == 0xe1 && body[14] == 0x21 && body[15] == tt
}

/// True for an `e1` body that is not a piece of the kit (another object's answer): skip it while reading the kit.
pub fn is_other_answer(body: &[u8]) -> bool {
    body.len() > 15 && body[0] == 0xe1 && !is_answer_of(body, OBJ_KIT)
}

/// Decode an unsolicited `e0` body from the DN2 into an event (knob change, active track). Heartbeats and anything
/// else give `None`. The direction byte is not checked (Engine 04/05, USB unknown yet).
pub fn dispatch(body: &[u8]) -> Option<Event> {
    let ev = dispatch_known(body);
    if ev.is_none() {
        trace_unknown(body);
    }
    ev
}

/// With `DN2APP_RAW=1` in the environment, every body `dispatch` does not decode goes to stderr in hex, repeated
/// identical bodies (heartbeats) once. A research aid for finding new message classes; off by default.
fn trace_unknown(body: &[u8]) {
    use std::sync::{Mutex, OnceLock};
    static ON: OnceLock<bool> = OnceLock::new();
    static LAST: Mutex<Vec<u8>> = Mutex::new(Vec::new());
    if !*ON.get_or_init(|| std::env::var_os("DN2APP_RAW").is_some()) {
        return;
    }
    let Ok(mut last) = LAST.lock() else { return };
    if last.as_slice() == body {
        return;
    }
    *last = body.to_vec();
    let hex: Vec<String> = body.iter().map(|b| format!("{b:02x}")).collect();
    eprintln!("raw {} B: {}", body.len(), hex.join(" "));
}

fn dispatch_known(body: &[u8]) -> Option<Event> {
    let m = message::unsolicited_message(body)?;
    let msg = message::decode_from_device(m).ok()?;
    match msg.class {
        CLASS_ACTIVE_TRACK if msg.id == ID_ACTIVE_TRACK => Some(Event::ActiveTrack(msg.track)),
        CLASS_ACTIVE_TRACK if msg.id == ID_SEQ_MUTE && msg.track < 16 => match msg.value_hi() {
            0 => Some(Event::SeqMute { track: msg.track, muted: false }),
            1 => Some(Event::SeqMute { track: msg.track, muted: true }),
            _ => None,
        },
        message::CLASS_PARAM => Some(Event::Param(ParamChange { track: msg.track, id: msg.id, value: msg.value })),
        // a track's level (LEVEL / DATA on its pages, the mixer's fader) comes as class 0f, the way it is written
        // (measured 2026-12-20: `... 30 0f ... 00 05 00 0a 55 00` = T6 Track Level 0x55)
        crate::send::CLASS_TRACK_LEVEL if msg.id == crate::send::ID_TRACK_LEVEL && msg.track < 16 => {
            Some(Event::Param(ParamChange { track: msg.track, id: msg.id, value: msg.value }))
        }
        _ => None,
    }
}

/// One `e1` answer body of a kit request: feed the reassembler, return the kit once it is complete.
pub fn kit_answer(asm: &mut Reassembler, body: &[u8]) -> Option<Event> {
    if !is_answer_of(body, OBJ_KIT) {
        return None;
    }
    let packed = asm.add_answer(body).ok().flatten()?;
    *asm = Reassembler::default();
    let kit = Kit::parse(&lz4_decompress(&packed).ok()?).ok()?;
    Some(Event::Kit(Box::new(kit)))
}

/// What a DN2 sends, for fakes: a kit's answer in pieces (`raw`: the whole kit object, as `--save-kit` keeps it).
pub fn kit_bodies(raw: &[u8]) -> std::io::Result<Vec<Vec<u8>>> {
    use std::io::Write;
    const PIECE: usize = 960;
    let mut w = lz4_flex::frame::FrameEncoder::new(Vec::new());
    w.write_all(raw)?;
    let packed = w.finish().map_err(std::io::Error::other)?;
    let total = u16::try_from(packed.len()).map_err(std::io::Error::other)?.to_be_bytes();
    let piece = |(i, c): (usize, &[u8])| {
        let mut b = vec![0xe1, 0x02, 0, 0, 0, 1, 0, 0, 0, 1];
        b.extend_from_slice(&((i * PIECE) as u32).to_be_bytes());
        b.extend_from_slice(&[0x21, OBJ_KIT, 0, 0, 0x80, 0, total[0], total[1], 0, 0, 0, 0, 0, 0]);
        b.extend_from_slice(c);
        b
    };
    Ok(packed.chunks(PIECE).enumerate().map(piece).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(s: &str) -> Vec<u8> {
        s.split_whitespace().map(|b| u8::from_str_radix(b, 16).unwrap()).collect()
    }

    #[test]
    fn request_is_36_bytes_like_probe_py() {
        // probe.py: e1020000 + 00 64 + ff*4 + 00*4 + 200e0000000000080008 + 12 zeros
        let r = request_body(0x64, 0x0e, 0);
        assert_eq!(r.len(), 36);
        assert_eq!(
            r,
            hex("e1 02 00 00 00 64 ff ff ff ff 00 00 00 00 20 0e 00 00 00 00 00 08 00 08 00 00 00 00 00 00 00 00 00 00 00 00")
        );
    }

    #[test]
    fn dispatch_turns_messages_into_events() {
        let knob = hex("e0 02 00 00 04 f3 ff ff ff ff 00 00 00 00 30 05 00 00 00 00 00 06 00 06 00 76 00 00 00 02 01 02 67 0a");
        assert_eq!(dispatch(&knob), Some(Event::Param(ParamChange { track: 2, id: 0x0102, value: 0x670a })));
        let trk = hex("e0 02 00 00 04 f1 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 13 00 00 00 02 00 0f 00 02");
        assert_eq!(dispatch(&trk), Some(Event::ActiveTrack(2)));
        let beat = hex("e0 02 00 00 05 04 ff ff ff ff 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00");
        assert_eq!(dispatch(&beat), None);
    }

    #[test]
    fn a_track_level_turned_on_the_dn2_is_a_param_change() {
        // measured 2026-12-20: LEVEL / DATA on T6, Track Level 0x55
        let lev = hex("e0 02 00 00 04 3f ff ff ff ff 00 00 00 00 30 0f 00 00 00 00 00 06 00 06 00 64 00 00 00 05 00 0a 55 00");
        assert_eq!(dispatch(&lev), Some(Event::Param(ParamChange { track: 5, id: 0x000a, value: 0x5500 })));
    }

    #[test]
    fn seq_mute_bodies_from_the_captures_decode() {
        // capture/mute-t2t16b.log: T2 unmuted, T2 muted, T16 unmuted, T16 muted (byte 25 is the payload's checksum)
        let cases = [
            ("e0 02 00 00 01 e1 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 09 00 00 00 01 00 08 00 00", 1, false),
            ("e0 02 00 00 01 e2 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 0a 00 00 00 01 00 08 01 00", 1, true),
            ("e0 02 00 00 01 e3 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 17 00 00 00 0f 00 08 00 00", 15, false),
            ("e0 02 00 00 01 e4 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 18 00 00 00 0f 00 08 01 00", 15, true),
            // capture/mutesolo-listen.log: T1 muted, then unmuted
            ("e0 02 00 00 01 db ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 09 00 00 00 00 00 08 01 00", 0, true),
            ("e0 02 00 00 01 dc ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 08 00 00 00 00 00 08 00 00", 0, false),
        ];
        for (h, track, muted) in cases {
            assert_eq!(dispatch(&hex(h)), Some(Event::SeqMute { track, muted }), "{h}");
        }
        // a value other than 00 / 01 is not taken for a mute
        let odd = hex("e0 02 00 00 01 e4 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 19 00 00 00 0f 00 08 02 00");
        assert_eq!(dispatch(&odd), None);
        // the active-track message of the same class still decodes as before
        let trk = hex("e0 02 00 00 04 f1 ff ff ff ff 00 00 00 00 30 1b 00 00 00 00 00 06 00 06 00 13 00 00 00 02 00 0f 00 02");
        assert_eq!(dispatch(&trk), Some(Event::ActiveTrack(2)));
    }

    #[test]
    fn dispatch_ignores_the_direction_byte() {
        // over USB the DN2 may mark its bodies 00 (its e1 answers do, 2026-12-17)
        let knob = hex("e0 02 00 00 00 07 00 00 00 01 00 00 00 00 30 05 00 00 00 00 00 06 00 06 00 76 00 00 00 02 01 02 67 0a");
        assert_eq!(dispatch(&knob), Some(Event::Param(ParamChange { track: 2, id: 0x0102, value: 0x670a })));
    }

    #[test]
    fn a_fakes_kit_answer_is_read_back() {
        let raw = include_bytes!("../../../testdata/kit_probe.raw");
        let mut asm = Reassembler::default();
        let got: Vec<Event> = kit_bodies(raw).unwrap().iter().filter_map(|b| kit_answer(&mut asm, b)).collect();
        assert!(matches!(&got[..], [Event::Kit(k)] if k.raw[..] == raw[..]), "{} events", got.len());
    }

    #[test]
    fn answers_are_told_apart() {
        let kit = hex("e1 02 00 00 00 01 00 00 00 01 00 00 00 00 21 0e 00 00 80 00");
        let other = hex("e1 02 00 00 00 01 00 00 00 01 00 00 00 00 21 28 00 00 80 00");
        assert!(is_answer_of(&kit, OBJ_KIT) && !is_other_answer(&kit));
        assert!(is_other_answer(&other));
        assert!(!is_answer_of(&request_body(1, OBJ_KIT, 0), OBJ_KIT));
    }
}
