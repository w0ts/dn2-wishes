// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2's own name (the one Elektron Transfer shows), READ over stock's file API on the USB MIDI port.
//!
//! Protocol facts (our own implementation; no code taken):
//! - DNX (`third_party/multitone/third_party/DNX`, AGPL-3.0), `packages/core/src/device/api.ts`, read 2026-12-21:
//!   the Device request is code `0x01` with no body; the reply (`0x81`) is `u8 product id, u8 count, count x u8 (the
//!   codes the device implements), name\0` (`readDeviceResponse`). Framing as in `storage.rs`.
//! - Elektron Transfer, recorded on the DN2 (`scripts/flash_cli.py`, the 2026-11-21 capture): Transfer's first
//!   message is this request (13 bytes on the wire), and the reply carried `2b 16`, the 22 codes, then the name the
//!   User gave the unit with its NUL. No handshake comes before it.
//! - Stock 1.12, read in its code (2026-12-21): the reply's builder (in `0x40125f9e`, the file API's request handler)
//!   makes the name from the settings' name field (`0x405ce85c + 0x1c`, 32 bytes, read through the getter
//!   `0x400bb790`) and uses `"Digitone II"` (`0x4021a78a`) only when that field is empty. It reads; it writes
//!   nothing. Wishes 2.0's SysEx hook (`csrc/sampler/link.c` `smp_rx`) only counts a `10 00` message and lets stock
//!   answer it.
//!
//! The name is Windows-1252 text up to 31 characters (the field is 32 bytes with its NUL). Sent only through
//! `StorageWire` (`link.rs`), the one audited send of the file API.

use crate::storage::{cp1252, decode_api, answers, MsgIds, StorageError, StorageRequest, StorageWire, CODE_DEVICE, LIST_TRIES, RETRY_PAUSE};

/// The Device reply's product id of a Digitone II (the file API's numbering, not the dump protocol's).
pub const PRODUCT_DIGITONE_II: u8 = 0x2B;
/// What stock answers when no name was given.
pub const DEFAULT_NAME: &str = "Digitone II";
/// The settings field holds 32 bytes, its NUL included.
pub const NAME_MAX: usize = 31;

/// What the Device reply says.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DeviceInfo {
    pub product_id: u8,
    /// Every request code the device implements.
    pub codes: Vec<u8>,
    /// The unit's name: the one given to it, else `DEFAULT_NAME`.
    pub name: String,
}

impl DeviceInfo {
    pub fn is_digitone_ii(&self) -> bool {
        self.product_id == PRODUCT_DIGITONE_II
    }
}

/// The Device request (code 0x01, no body).
pub fn device_request(msg_id: u16) -> StorageRequest {
    StorageRequest::build(msg_id, CODE_DEVICE, String::new(), &[])
}

/// A Device reply's body: `u8 product, u8 count, count codes, name\0`. A cut reply (no NUL) is `Malformed`.
pub fn parse_device(body: &[u8]) -> Result<DeviceInfo, StorageError> {
    let (&product_id, rest) = body.split_first().ok_or_else(|| StorageError::Malformed("an empty Device reply".into()))?;
    let (&count, rest) = rest.split_first().ok_or_else(|| StorageError::Malformed("a Device reply with no code count".into()))?;
    let count = usize::from(count);
    if rest.len() < count {
        return Err(StorageError::Malformed(format!("a Device reply names {count} codes and carries {}", rest.len())));
    }
    let (codes, rest) = rest.split_at(count);
    let nul = rest.iter().position(|&b| b == 0).ok_or_else(|| StorageError::Malformed("a Device reply whose name has no end (cut short?)".into()))?;
    if nul > NAME_MAX {
        return Err(StorageError::Malformed(format!("a device name of {nul} bytes (at most {NAME_MAX})")));
    }
    Ok(DeviceInfo { product_id, codes: codes.to_vec(), name: cp1252(&rest[..nul]) })
}

/// Ask Device once a try, up to `LIST_TRIES` tries when nothing (or something cut) answers.
pub fn device_info<W: StorageWire>(w: &mut W, ids: &mut MsgIds) -> Result<DeviceInfo, StorageError> {
    let mut last = StorageError::NoAnswer;
    for k in 0..LIST_TRIES {
        if k > 0 {
            w.storage_pause(RETRY_PAUSE);
        }
        let req = device_request(ids.next_id());
        let raw = match w.exchange_storage(&req) {
            Ok(Some(raw)) => raw,
            Ok(None) => {
                last = StorageError::NoAnswer;
                continue;
            }
            Err(e) => return Err(StorageError::Wire(e.to_string())),
        };
        let reply = decode_api(&raw).filter(|r| answers(r, &req));
        let parsed = match reply {
            Some(r) if r.terminated => parse_device(&r.body),
            Some(_) => Err(StorageError::Malformed("a Device reply with no F7 (cut short)".into())),
            None => Err(StorageError::Malformed("not the answer to Device".into())),
        };
        match parsed {
            Ok(info) => return Ok(info),
            Err(e) => last = e,
        }
    }
    Err(last)
}

/// The unit's name, as Elektron Transfer shows it (e.g. "Digitone II", or the name the User gave it).
pub fn device_name<W: StorageWire>(w: &mut W, ids: &mut MsgIds) -> Result<String, StorageError> {
    device_info(w, ids).map(|i| i.name)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::frame;
    use crate::storage::API_HEADER;
    use std::collections::VecDeque;
    use std::time::Duration;

    /// The 22 codes a stock 1.12 DN2 lists (the 2026-11-21 Transfer capture; also `midi-rpc-dispatch.md`).
    const CODES_112: [u8; 22] = [0x01, 0x02, 0x03, 0x04, 0x06, 0x07, 0x09, 0x50, 0x52, 0x51, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5e];

    fn hex(b: &[u8]) -> String {
        b.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" ")
    }

    /// The capture's reply layout with a neutral name: `2b 16 <22 codes> name 00`.
    fn body(name: &[u8]) -> Vec<u8> {
        let mut b = vec![PRODUCT_DIGITONE_II, CODES_112.len() as u8];
        b.extend_from_slice(&CODES_112);
        b.extend_from_slice(name);
        b.push(0);
        b
    }

    /// A reply on the wire: msg id, the request's id as resp id, 0x81, `body`; `eox` false = cut before F7.
    fn reply(msg_id: u16, resp_id: u16, code: u8, body: &[u8], eox: bool) -> Vec<u8> {
        let mut p = msg_id.to_be_bytes().to_vec();
        p.extend_from_slice(&resp_id.to_be_bytes());
        p.push(code);
        p.extend_from_slice(body);
        let mut m = API_HEADER.to_vec();
        m.extend(frame::pack7(&p));
        if eox {
            m.push(frame::EOX);
        }
        m
    }

    /// A simulated unit: each exchange takes the next answer, built for the request it gets.
    type Answer = Box<dyn Fn(&StorageRequest) -> Option<Vec<u8>>>;
    struct Sim {
        answers: VecDeque<Answer>,
        asked: Vec<Vec<u8>>,
    }

    impl Sim {
        fn new(answers: Vec<Answer>) -> Self {
            Sim { answers: answers.into(), asked: Vec::new() }
        }
    }

    impl StorageWire for Sim {
        fn exchange_storage(&mut self, req: &StorageRequest) -> Result<Option<Vec<u8>>, crate::link::Error> {
            self.asked.push(req.bytes().to_vec());
            Ok(self.answers.pop_front().and_then(|a| a(req)))
        }
        fn storage_pause(&mut self, _d: Duration) {}
    }

    fn named(name: &'static [u8]) -> Answer {
        Box::new(move |req: &StorageRequest| Some(reply(0x06de, req.msg_id(), 0x81, &body(name), true)))
    }

    #[test]
    fn the_request_is_byte_exact_and_matches_transfers_13_bytes() {
        // payload 01 0f | 00 00 | 01, one group behind a top-bits byte of 0: what Transfer sent (seq 0x010f, 13 bytes)
        let r = device_request(0x010f);
        assert_eq!(hex(r.bytes()), "f0 00 20 3c 10 00 00 01 0f 00 00 01 f7");
        assert_eq!(r.bytes().len(), 13);
        assert_eq!(r.code(), CODE_DEVICE);
        // our ids stay at 8192 and up: 0x2000 -> 20 00
        assert_eq!(hex(device_request(0x2000).bytes()), "f0 00 20 3c 10 00 00 20 00 00 00 01 f7");
    }

    #[test]
    fn the_captured_layout_parses() {
        let info = parse_device(&body(b"Digitone II test")).unwrap();
        assert_eq!(info.product_id, 0x2B);
        assert!(info.is_digitone_ii());
        assert_eq!(info.codes, CODES_112);
        assert_eq!(info.name, "Digitone II test");
        assert_eq!(parse_device(&body(DEFAULT_NAME.as_bytes())).unwrap().name, DEFAULT_NAME);
    }

    #[test]
    fn the_name_is_windows_1252_and_bounded() {
        assert_eq!(parse_device(&body(&[b'D', b'N', b'2', b' ', 0xE9, 0x80])).unwrap().name, "DN2 é€");
        assert!(parse_device(&body(&[b'a'; NAME_MAX])).is_ok());
        assert!(matches!(parse_device(&body(&[b'a'; NAME_MAX + 1])), Err(StorageError::Malformed(_))));
    }

    #[test]
    fn a_cut_or_short_reply_is_malformed_never_a_name() {
        let full = body(b"Digitone II test");
        let mut no_nul = full.clone();
        no_nul.pop();
        for bad in [&[][..], &[0x2B][..], &[0x2B, 0x16, 0x01][..], &no_nul[..]] {
            assert!(matches!(parse_device(bad), Err(StorageError::Malformed(_))), "{bad:02x?}");
        }
    }

    #[test]
    fn device_name_over_a_wire() {
        let mut sim = Sim::new(vec![named(b"Digitone II test")]);
        let mut ids = MsgIds::new();
        assert_eq!(device_name(&mut sim, &mut ids).unwrap(), "Digitone II test");
        assert_eq!(sim.asked, vec![device_request(8192).bytes().to_vec()]);
    }

    #[test]
    fn silence_or_a_cut_reply_is_asked_again_then_an_error() {
        let silent: Answer = Box::new(|_| None);
        let cut: Answer = Box::new(|req: &StorageRequest| Some(reply(1, req.msg_id(), 0x81, &body(b"Digitone II test"), false)));
        let mut sim = Sim::new(vec![silent, cut, named(b"Digitone II test")]);
        assert_eq!(device_name(&mut sim, &mut MsgIds::new()).unwrap(), "Digitone II test");
        assert_eq!(sim.asked.len(), 3);

        let mut sim = Sim::new(vec![]);
        assert_eq!(device_name(&mut sim, &mut MsgIds::new()), Err(StorageError::NoAnswer));
        assert_eq!(sim.asked.len(), LIST_TRIES as usize);
    }

    #[test]
    fn another_messages_answer_is_not_taken() {
        // a reply to someone else's id, or to another code, is never read as the name
        let other_id: Answer = Box::new(|req: &StorageRequest| Some(reply(1, req.msg_id().wrapping_add(1), 0x81, &body(b"wrong"), true)));
        let other_code: Answer = Box::new(|req: &StorageRequest| Some(reply(1, req.msg_id(), 0x82, &body(b"wrong"), true)));
        let mut sim = Sim::new(vec![other_id, other_code]);
        assert!(matches!(device_name(&mut sim, &mut MsgIds::new()), Err(StorageError::NoAnswer) | Err(StorageError::Malformed(_))));
    }

    #[test]
    fn this_module_builds_only_device_and_sends_nothing() {
        let src = include_str!("devname.rs").split("#[cfg(test)]").next().unwrap();
        let builds: Vec<&str> = src.lines().filter(|l| l.contains("StorageRequest::build(")).collect();
        assert_eq!(builds.len(), 1);
        assert!(builds[0].contains("CODE_DEVICE"));
        assert!(!src.contains(".send("), "no send outside link.rs");
    }
}
