// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2's +Drive preset library, LISTED (read only), over stock's own file API on the same USB MIDI port.
//!
//! Protocol facts (our own implementation; no code taken): DNX, the Multitone manager's library
//! (`dn2-wishes/third_party/multitone/third_party/DNX`, AGPL-3.0), read 2026-12-17:
//! - framing, `packages/core/src/device/api.ts`: `F0 00 20 3C 10 00 <8-in-7( u16 msgId, u16 respId, u8 code, body )> F7`,
//!   big-endian; a request has respId 0; a reply carries the request's msgId as its respId and the code + 0x80. The 8-in-7
//!   layout is the same as `frame::pack7` (one top-bits byte, bit 6 for the first byte, before each group of up to 7;
//!   `packages/core/src/sysex/codec.ts`).
//! - the List request, `packages/core/src/device/storage.ts` `StorageCode.List` / `listRequest`: code `0x53`, body
//!   `path\0` (Windows-1252); a bare path answers the whole directory (no paging).
//! - the listing, `storage.ts` `parseListing`: body `u8 1 (ok), u32 first, u32 next, u32 count`, then per entry
//!   `name\0, u8 directory (1/0), u8 layout`; layout 1 = `u32 children`; layout 2 = `u32 index, u32 size, u16 permissions,
//!   u8, u8` where the last two bytes `01 01` = occupied and `00 00` = empty (never the size, never the name). A refusal
//!   is status 0 and the device's own words (`Invalid path`).
//! - paths, `packages/core/src/device/library.ts`: presets at `/soundbanks/<A..H>`, 256 slots a bank, the index is
//!   1-based (the slot a path addresses, `/soundbanks/A/1`).
//! - message ids, `packages/core/src/device/messageids.ts`: Elektron Transfer numbers from the low hundreds, so ids
//!   stay at 8192 and up.
//! - another program on the port, `storage.ts` `wholeListing`, `docs/KNOWN-ISSUES.md` ("A partial +Drive listing was
//!   shown as the whole drive"): replies cut at exactly 885 bytes (Overbridge), a bank listed as 35 of 256 (Transfer),
//!   a reply with no F7. Never shown as the bank: asked again (bounded), then an error naming the likely cause.
//!
//! Only the List request is built here (`ALLOWED_STORAGE`), and only for a preset bank; `storage_read.rs` opens, reads
//! and closes one preset file (read only); `devname.rs` asks Device (0x01) for the unit's name. Nothing writes, moves or deletes a file. It is sent only through `StorageWire` (`link.rs`).

use crate::frame;
use std::time::Duration;

/// `F0`, Elektron `00 20 3C`, `10` the file API, `00` (always zero).
pub const API_HEADER: [u8; 6] = [0xF0, 0x00, 0x20, 0x3C, 0x10, 0x00];
pub const CODE_LIST: u8 = 0x53;
pub const RESPONSE_BIT: u8 = 0x80;
/// Every code a `StorageRequest` can carry: List only.
/// Open, read and close one preset file (storage_read.rs builds them, for preset paths only).
pub const CODE_OPEN: u8 = 0x54;
pub const CODE_READ: u8 = 0x55;
pub const CODE_CLOSE: u8 = 0x56;

/// Device (Ping): the product id, the codes the device implements and its name, nothing asked (`devname.rs`).
pub const CODE_DEVICE: u8 = 0x01;
pub const ALLOWED_STORAGE: [u8; 5] = [CODE_DEVICE, CODE_LIST, CODE_OPEN, CODE_READ, CODE_CLOSE];
pub const PRESET_ROOT: &str = "/soundbanks";
pub const BANKS: u8 = 8;
pub const BANK_SLOTS: u16 = 256;
/// Our message ids start here (Transfer's are below).
pub const FIRST_MSG_ID: u16 = 8192;
/// A reply of exactly this many bytes was cut by another program on the port.
pub const CUT_LEN: usize = 885;
/// One listing reply must come within this.
pub const LIST_TIMEOUT: Duration = Duration::from_millis(3000);
/// Asks of one bank at most, and the pause between two.
pub const LIST_TRIES: u32 = 3;
pub const RETRY_PAUSE: Duration = Duration::from_millis(500);
/// The listing's head: status, first, next, count.
const HEAD: usize = 13;
const LAYOUT_SHORT: u8 = 1;
const LAYOUT_LONG: u8 = 2;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum StorageError {
    /// A bank outside A..H.
    BadBank(u8),
    /// The device refused, in its own words (status 0).
    Device(String),
    /// Not a listing (a layout byte unknown, a name not ended, a slot index outside 1..256).
    Malformed(String),
    /// Fewer entries than the device declared, or not the 256 slots of a bank.
    Short { carried: usize, declared: u32 },
    /// A reply of exactly 885 bytes (raw or decoded).
    Cut(usize),
    /// A reply without its F7.
    Unterminated,
    /// Nothing answered within `LIST_TIMEOUT`.
    NoAnswer,
    /// The port itself (no port, MIDI error).
    Wire(String),
}

impl StorageError {
    /// Another program on the port can cause this: ask again.
    pub fn retryable(&self) -> bool {
        matches!(self, StorageError::Short { .. } | StorageError::Cut(_) | StorageError::Unterminated | StorageError::NoAnswer | StorageError::Malformed(_))
    }
}

impl std::fmt::Display for StorageError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            StorageError::BadBank(b) => write!(f, "bank {b}: A..H are 0..7"),
            StorageError::Device(m) => write!(f, "the DN2 refused the listing: {m}"),
            StorageError::Malformed(m) => write!(f, "not a listing: {m}"),
            StorageError::Short { carried, declared } => write!(f, "a partial listing ({carried} of {declared} entries)"),
            StorageError::Cut(n) => write!(f, "a reply cut at {n} bytes"),
            StorageError::Unterminated => write!(f, "a reply without its end (F7)"),
            StorageError::NoAnswer => write!(f, "no answer to the listing"),
            StorageError::Wire(m) => write!(f, "{m}"),
        }
    }
}

impl std::error::Error for StorageError {}

/// The message id counter: 8192..=0xFFFF, then back to 8192.
pub struct MsgIds(u16);

impl MsgIds {
    pub fn new() -> Self {
        MsgIds(FIRST_MSG_ID - 1)
    }
    pub fn next_id(&mut self) -> u16 {
        self.0 = if self.0 == u16::MAX || self.0 < FIRST_MSG_ID { FIRST_MSG_ID } else { self.0 + 1 };
        self.0
    }
}

impl Default for MsgIds {
    fn default() -> Self {
        Self::new()
    }
}

/// The letter of bank `b` (0 = A).
pub fn bank_letter(b: u8) -> char {
    (b'A' + b.min(BANKS - 1)) as char
}

/// One allow-listed file-API request: List of one preset bank.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct StorageRequest {
    msg_id: u16,
    code: u8,
    path: String,
    msg: Vec<u8>,
}

impl StorageRequest {
    /// List `/soundbanks/<A..H>` (bank 0..7), the whole directory in one reply.
    pub fn list_preset_bank(msg_id: u16, bank: u8) -> Result<Self, StorageError> {
        if bank >= BANKS {
            return Err(StorageError::BadBank(bank));
        }
        let path = format!("{PRESET_ROOT}/{}", bank_letter(bank));
        let mut body = path.as_bytes().to_vec();
        body.push(0);
        Ok(Self::build(msg_id, CODE_LIST, path, &body))
    }

    pub(crate) fn build(msg_id: u16, code: u8, path: String, body: &[u8]) -> Self {
        debug_assert!(ALLOWED_STORAGE.contains(&code));
        let mut payload = Vec::with_capacity(5 + body.len());
        payload.extend_from_slice(&msg_id.to_be_bytes());
        payload.extend_from_slice(&[0, 0, code]);
        payload.extend_from_slice(body);
        let mut msg = API_HEADER.to_vec();
        msg.extend(frame::pack7(&payload));
        msg.push(frame::EOX);
        Self { msg_id, code, path, msg }
    }

    pub fn msg_id(&self) -> u16 {
        self.msg_id
    }
    pub fn code(&self) -> u8 {
        self.code
    }
    pub fn path(&self) -> &str {
        &self.path
    }
    /// The whole message, `F0 .. F7`.
    pub fn bytes(&self) -> &[u8] {
        &self.msg
    }
}

/// One file-API message as received.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ApiReply {
    pub msg_id: u16,
    /// The request's msg id (0 in a request).
    pub resp_id: u16,
    pub code: u8,
    pub body: Vec<u8>,
    pub terminated: bool,
    /// The message's length on the wire, F0 and F7 included.
    pub raw_len: usize,
    /// The decoded payload's length (ids, code, body).
    pub payload_len: usize,
}

/// Decodes `F0 00 20 3C 10 00 ... [F7]`. `None`: not a file-API message (a wishes reply, another product's dump).
pub fn decode_api(msg: &[u8]) -> Option<ApiReply> {
    let rest = msg.strip_prefix(&API_HEADER[..])?;
    let terminated = rest.last() == Some(&frame::EOX);
    let enc = if terminated { &rest[..rest.len() - 1] } else { rest };
    if enc.iter().any(|b| b & 0x80 != 0) {
        return None;
    }
    let p = frame::unpack7(enc);
    if p.len() < 5 {
        return None;
    }
    Some(ApiReply {
        msg_id: u16::from_be_bytes([p[0], p[1]]),
        resp_id: u16::from_be_bytes([p[2], p[3]]),
        code: p[4],
        body: p[5..].to_vec(),
        terminated,
        raw_len: msg.len(),
        payload_len: p.len(),
    })
}

/// Does `r` answer `req` (its id and its code + 0x80)?
pub fn answers(r: &ApiReply, req: &StorageRequest) -> bool {
    r.resp_id == req.msg_id() && r.code == req.code() | RESPONSE_BIT
}

/// One listing entry.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ListEntry {
    pub name: String,
    pub directory: bool,
    /// The slot (layout 2) or the position in the reply (layout 1).
    pub index: u32,
    /// Layout 2 only: the slot's allocation (never the occupancy), the permission mask, occupied.
    pub size: Option<u32>,
    pub permissions: Option<u16>,
    pub occupied: bool,
    /// Layout 1 only.
    pub children: Option<u32>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Listing {
    pub first: u32,
    pub next: u32,
    /// The entries the device says the directory holds.
    pub declared: u32,
    pub entries: Vec<ListEntry>,
}

/// Windows-1252's 0x80..0x9F (the rest is Latin-1); `\u{FFFD}` where the code page leaves a hole.
const CP1252_HIGH: [char; 32] = [
    '€', '\u{FFFD}', '‚', 'ƒ', '„', '…', '†', '‡', 'ˆ', '‰', 'Š', '‹', 'Œ', '\u{FFFD}', 'Ž', '\u{FFFD}', '\u{FFFD}', '‘', '’', '“', '”', '•', '–', '—', '˜', '™', 'š', '›', 'œ', '\u{FFFD}', 'ž', 'Ÿ',
];

pub(crate) fn cp1252(b: &[u8]) -> String {
    b.iter().map(|&c| if (0x80..0xA0).contains(&c) { CP1252_HIGH[(c - 0x80) as usize] } else { c as char }).collect()
}

fn u32_at(b: &[u8], at: usize) -> u32 {
    u32::from_be_bytes([b[at], b[at + 1], b[at + 2], b[at + 3]])
}

/// A listing reply's body. A refusal is `Device`; anything not laid out as a listing is `Malformed`.
pub fn parse_listing(body: &[u8]) -> Result<Listing, StorageError> {
    if body.first() == Some(&0) {
        let text = cp1252(&body[1..]).trim_end_matches('\0').trim().to_string();
        return Err(StorageError::Device(if text.is_empty() { "status 0".into() } else { text }));
    }
    if body.len() < HEAD || body[0] != 1 {
        return Err(StorageError::Malformed(format!("{} bytes, status {:?}", body.len(), body.first())));
    }
    let (first, next, declared) = (u32_at(body, 1), u32_at(body, 5), u32_at(body, 9));
    let mut entries = Vec::new();
    let mut at = HEAD;
    while at < body.len() && (entries.len() as u32) < declared {
        let Some(nul) = body[at..].iter().position(|&b| b == 0) else {
            return Err(StorageError::Malformed(format!("entry {} has no end to its name", entries.len())));
        };
        let name = cp1252(&body[at..at + nul]);
        at += nul + 1;
        // a reply cut inside an entry: what was read is a partial listing, judged by the caller
        let Some(&[dir, layout]) = body.get(at..at + 2) else { break };
        at += 2;
        match layout {
            LAYOUT_SHORT => {
                let Some(b) = body.get(at..at + 4) else { break };
                entries.push(ListEntry { name, directory: true, index: first + entries.len() as u32, size: None, permissions: None, occupied: false, children: Some(u32_at(b, 0)) });
                at += 4;
            }
            LAYOUT_LONG => {
                let Some(b) = body.get(at..at + 12) else { break };
                entries.push(ListEntry {
                    name,
                    directory: dir == 1,
                    index: u32_at(b, 0),
                    size: Some(u32_at(b, 4)),
                    permissions: Some(u16::from_be_bytes([b[8], b[9]])),
                    occupied: b[10] == 1 && b[11] == 1,
                    children: None,
                });
                at += 12;
            }
            other => return Err(StorageError::Malformed(format!("entry {:?}: layout {other:#04x}", name))),
        }
    }
    Ok(Listing { first, next, declared, entries })
}

/// One preset slot.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PresetEntry {
    /// 1..=256, the slot LOAD takes.
    pub slot: u16,
    pub name: String,
    pub occupied: bool,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PresetBank {
    /// 0..7 = A..H.
    pub bank: u8,
    /// The 256 slots, in slot order.
    pub entries: Vec<PresetEntry>,
}

impl PresetBank {
    pub fn used(&self) -> usize {
        self.entries.iter().filter(|e| e.occupied).count()
    }
}

/// A whole bank from a reply, or why it is not one. Never a partial bank.
pub fn bank_from_reply(bank: u8, r: &ApiReply) -> Result<PresetBank, StorageError> {
    if !r.terminated {
        return Err(StorageError::Unterminated);
    }
    if [r.raw_len, r.payload_len, r.body.len()].contains(&CUT_LEN) {
        return Err(StorageError::Cut(CUT_LEN));
    }
    let l = parse_listing(&r.body)?;
    let files: Vec<&ListEntry> = l.entries.iter().filter(|e| !e.directory).collect();
    if (l.entries.len() as u32) < l.declared || files.len() != BANK_SLOTS as usize {
        return Err(StorageError::Short { carried: files.len(), declared: l.declared });
    }
    let mut seen = [false; BANK_SLOTS as usize + 1];
    let mut entries = Vec::with_capacity(files.len());
    for e in files {
        let slot = u16::try_from(e.index).ok().filter(|s| (1..=BANK_SLOTS).contains(s));
        let Some(slot) = slot.filter(|s| !seen[*s as usize]) else {
            return Err(StorageError::Malformed(format!("slot index {} (1..256, once each)", e.index)));
        };
        seen[slot as usize] = true;
        entries.push(PresetEntry { slot, name: e.name.trim_end().to_string(), occupied: e.occupied });
    }
    entries.sort_by_key(|e| e.slot);
    Ok(PresetBank { bank, entries })
}

/// The send path of the file API's List: a fourth trait (`link.rs` has the one implementation), so code given only a
/// `Wire`, `UsbModeWire` or `LiveWire` cannot list, and nothing given this can write.
pub trait StorageWire {
    /// The raw message that answers `req` (`answers`), or `None` within `LIST_TIMEOUT`.
    fn exchange_storage(&mut self, req: &StorageRequest) -> Result<Option<Vec<u8>>, crate::link::Error>;
    fn storage_pause(&mut self, d: Duration) {
        std::thread::sleep(d);
    }
}

/// List preset bank `bank` (0..7): one request in flight; a reply that looks like another program on the port is
/// asked again up to `LIST_TRIES` times in all, then an error, never a partial bank.
pub fn list_bank<W: StorageWire>(w: &mut W, ids: &mut MsgIds, bank: u8) -> Result<PresetBank, StorageError> {
    let mut last = StorageError::NoAnswer;
    for k in 0..LIST_TRIES {
        if k > 0 {
            w.storage_pause(RETRY_PAUSE);
        }
        let req = StorageRequest::list_preset_bank(ids.next_id(), bank)?;
        let raw = match w.exchange_storage(&req) {
            Ok(Some(raw)) => raw,
            Ok(None) => {
                last = StorageError::NoAnswer;
                continue;
            }
            Err(e) => return Err(StorageError::Wire(e.to_string())),
        };
        let r = decode_api(&raw).filter(|r| answers(r, &req)).ok_or_else(|| StorageError::Malformed("not the answer to this listing".into()));
        match r.and_then(|r| bank_from_reply(bank, &r)) {
            Ok(b) => return Ok(b),
            Err(e) if e.retryable() => last = e,
            Err(e) => return Err(e),
        }
    }
    Err(last)
}

/// The error in words for the user, with the likely cause when another program may hold the port.
pub fn explain(bank: u8, e: &StorageError) -> String {
    let b = bank_letter(bank);
    if e.retryable() {
        format!("bank {b}: {e} ({LIST_TRIES} tries). Another program on the DN2's MIDI port (Elektron Transfer, Overbridge, the Multitone manager) can cause this: close it and refresh")
    } else {
        format!("bank {b}: {e}")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(b: &[u8]) -> String {
        b.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" ")
    }

    #[test]
    fn list_requests_are_byte_exact() {
        // payload 20 00 | 00 00 | 53 | "/soundbanks/A" 00, in groups of 7 behind a top-bits byte (all 0 here)
        let r = StorageRequest::list_preset_bank(0x2000, 0).unwrap();
        assert_eq!(r.path(), "/soundbanks/A");
        assert_eq!(
            hex(r.bytes()),
            "f0 00 20 3c 10 00 00 20 00 00 00 53 2f 73 00 6f 75 6e 64 62 61 6e 00 6b 73 2f 41 00 f7"
        );
        // msg id 0xa081: its two bytes have bit 7 set -> top bits 0x60, then 20 01
        let r = StorageRequest::list_preset_bank(0xA081, 7).unwrap();
        assert_eq!(
            hex(r.bytes()),
            "f0 00 20 3c 10 00 60 20 01 00 00 53 2f 73 00 6f 75 6e 64 62 61 6e 00 6b 73 2f 48 00 f7"
        );
        assert_eq!(StorageRequest::list_preset_bank(1, 8), Err(StorageError::BadBank(8)));
    }

    #[test]
    fn only_list_can_be_built() {
        assert_eq!(ALLOWED_STORAGE, [0x01, 0x53, 0x54, 0x55, 0x56]);
        let src = include_str!("storage.rs").split("#[cfg(test)]").next().unwrap();
        let builds: Vec<&str> = src.lines().filter(|l| l.contains("Self::build(")).collect();
        assert_eq!(builds.len(), 1);
        assert!(builds[0].contains("CODE_LIST"));
        assert!(!src.contains(".send("), "no send outside link.rs");
    }

    #[test]
    fn msg_ids_stay_above_transfers_range() {
        let mut ids = MsgIds::new();
        assert_eq!(ids.next_id(), 8192);
        assert_eq!(ids.next_id(), 8193);
        let mut ids = MsgIds(0xFFFF);
        assert_eq!(ids.next_id(), 8192);
        let mut ids = MsgIds::new();
        assert!((0..200_000).all(|_| ids.next_id() >= FIRST_MSG_ID));
    }

    /// One preset entry as the layout says: name, NUL, 00 (file) 02 (long), u32 slot, u32 size, u16 permissions, 01 01 / 00 00.
    fn entry(name: &str, slot: u32, occupied: bool) -> Vec<u8> {
        let mut e = name.as_bytes().to_vec();
        e.extend_from_slice(&[0, 0x00, 0x02]);
        e.extend_from_slice(&slot.to_be_bytes());
        e.extend_from_slice(&359u32.to_be_bytes());
        e.extend_from_slice(&[0x00, 0x7E]);
        e.extend_from_slice(if occupied { &[1, 1] } else { &[0, 0] });
        e
    }

    fn listing_body(first: u32, next: u32, count: u32, entries: &[Vec<u8>]) -> Vec<u8> {
        let mut b = vec![1];
        for v in [first, next, count] {
            b.extend_from_slice(&v.to_be_bytes());
        }
        for e in entries {
            b.extend_from_slice(e);
        }
        b
    }

    /// A reply message: header, 8-in-7 of (device id, our id, code | 0x80, body), F7.
    fn reply(resp_id: u16, body: &[u8], f7: bool) -> Vec<u8> {
        let mut p = vec![0x00, 0x05];
        p.extend_from_slice(&resp_id.to_be_bytes());
        p.push(CODE_LIST | RESPONSE_BIT);
        p.extend_from_slice(body);
        let mut m = API_HEADER.to_vec();
        m.extend(frame::pack7(&p));
        if f7 {
            m.push(0xF7);
        }
        m
    }

    fn full_bank(used: &[u32]) -> Vec<u8> {
        let es: Vec<Vec<u8>> = (1..=256u32).map(|s| if used.contains(&s) { entry(&format!("PRESET {s}"), s, true) } else { entry("", s, false) }).collect();
        listing_body(0, 257, 256, &es)
    }

    #[test]
    fn a_small_listing_decodes_byte_by_byte() {
        // one entry "BD 1": status 01, first 0, next 2, count 1, "BD 1" 00, 00 02, slot 1, size 359 (0x167), 00 7e, 01 01
        let body = [
            0x01, 0, 0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 1, b'B', b'D', b' ', b'1', 0, 0x00, 0x02, 0, 0, 0, 1, 0, 0, 0x01, 0x67, 0x00, 0x7e, 0x01, 0x01,
        ];
        let l = parse_listing(&body).unwrap();
        assert_eq!((l.first, l.next, l.declared), (0, 2, 1));
        assert_eq!(l.entries, vec![ListEntry { name: "BD 1".into(), directory: false, index: 1, size: Some(359), permissions: Some(0x7e), occupied: true, children: None }]);
        // a root listing: a directory with a child count (layout 1)
        let root = [0x01, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, b'A', 0, 0x01, 0x01, 0, 0, 1, 0];
        let l = parse_listing(&root).unwrap();
        assert_eq!((l.entries[0].directory, l.entries[0].children), (true, Some(256)));
        // the device's refusal in its own words
        let mut bad = vec![0u8];
        bad.extend_from_slice(b"Invalid path\0");
        assert_eq!(parse_listing(&bad), Err(StorageError::Device("Invalid path".into())));
        // a layout neither short nor long
        let mut odd = body.to_vec();
        odd[19] = 0x07;
        assert!(matches!(parse_listing(&odd), Err(StorageError::Malformed(_))));
    }

    #[test]
    fn a_whole_bank_decodes_through_the_frame() {
        let req = StorageRequest::list_preset_bank(0x2001, 2).unwrap();
        let msg = reply(0x2001, &full_bank(&[1, 2, 256]), true);
        let r = decode_api(&msg).unwrap();
        assert!(answers(&r, &req));
        let b = bank_from_reply(2, &r).unwrap();
        assert_eq!(b.entries.len(), 256);
        assert_eq!(b.used(), 3);
        assert_eq!(b.entries[0], PresetEntry { slot: 1, name: "PRESET 1".into(), occupied: true });
        assert_eq!(b.entries[2], PresetEntry { slot: 3, name: "".into(), occupied: false });
        assert_eq!(b.entries[255].name, "PRESET 256");
        // another request's answer (another id), a wishes reply, a request echo
        assert!(!answers(&decode_api(&reply(0x2000, &full_bank(&[]), true)).unwrap(), &req));
        assert_eq!(decode_api(&[0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01, 0x00, 0xF7]), None);
        assert!(!answers(&decode_api(req.bytes()).unwrap(), &req));
    }

    #[test]
    fn signs_of_another_program_are_never_a_bank() {
        // 35 of 256 entries (Transfer on the port)
        let es: Vec<Vec<u8>> = (1..=35u32).map(|s| entry("X", s, true)).collect();
        let r = decode_api(&reply(0x2002, &listing_body(0, 257, 256, &es), true)).unwrap();
        assert_eq!(bank_from_reply(0, &r), Err(StorageError::Short { carried: 35, declared: 256 }));
        // no F7
        let r = decode_api(&reply(0x2002, &full_bank(&[1]), false)).unwrap();
        assert_eq!(bank_from_reply(0, &r), Err(StorageError::Unterminated));
        // a decoded payload of exactly 885 bytes
        let mut body = listing_body(0, 257, 256, &[]);
        body.resize(CUT_LEN - 5, 0);
        let r = decode_api(&reply(0x2002, &body, true)).unwrap();
        assert_eq!(r.payload_len, CUT_LEN);
        assert_eq!(bank_from_reply(0, &r), Err(StorageError::Cut(CUT_LEN)));
        // a slot index 0 or twice: refused, never a wrong slot
        let mut es: Vec<Vec<u8>> = (1..=256u32).map(|s| entry("", s, false)).collect();
        es[5] = entry("", 0, false);
        let r = decode_api(&reply(0x2002, &listing_body(0, 257, 256, &es), true)).unwrap();
        assert!(matches!(bank_from_reply(0, &r), Err(StorageError::Malformed(_))));
    }

    /// A simulated DN2 port: answers each listing from a script, records what was sent.
    struct Sim {
        script: Vec<Option<Vec<u8>>>,
        sent: Vec<StorageRequest>,
        paused: u32,
    }

    impl StorageWire for Sim {
        fn exchange_storage(&mut self, req: &StorageRequest) -> Result<Option<Vec<u8>>, crate::link::Error> {
            self.sent.push(req.clone());
            let k = self.sent.len() - 1;
            // each scripted body is answered with this request's id
            Ok(self.script.get(k).cloned().flatten().map(|body| reply(req.msg_id(), &body, true)))
        }
        fn storage_pause(&mut self, _: Duration) {
            self.paused += 1;
        }
    }

    #[test]
    fn a_partial_listing_is_asked_again_and_the_whole_one_kept() {
        let short: Vec<Vec<u8>> = (1..=35u32).map(|s| entry("X", s, true)).collect();
        let mut w = Sim { script: vec![Some(listing_body(0, 257, 256, &short)), None, Some(full_bank(&[7]))], sent: vec![], paused: 0 };
        let b = list_bank(&mut w, &mut MsgIds::new(), 4).unwrap();
        assert_eq!((b.bank, b.used()), (4, 1));
        assert_eq!((w.sent.len(), w.paused), (3, 2));
        assert!(w.sent.iter().all(|r| r.path() == "/soundbanks/E"));
        let ids: Vec<u16> = w.sent.iter().map(|r| r.msg_id()).collect();
        assert_eq!(ids, [8192, 8193, 8194], "a fresh id for each ask");
    }

    #[test]
    fn retries_are_bounded_and_end_in_an_error_naming_the_cause() {
        let short: Vec<Vec<u8>> = (1..=35u32).map(|s| entry("X", s, true)).collect();
        let mut w = Sim { script: vec![Some(listing_body(0, 257, 256, &short)); 10], sent: vec![], paused: 0 };
        let e = list_bank(&mut w, &mut MsgIds::new(), 0).unwrap_err();
        assert_eq!(w.sent.len(), LIST_TRIES as usize);
        assert!(explain(0, &e).contains("Transfer"), "{}", explain(0, &e));
        // the device's own refusal is not asked again
        let mut bad = vec![0u8];
        bad.extend_from_slice(b"Invalid path\0");
        let mut w = Sim { script: vec![Some(bad)], sent: vec![], paused: 0 };
        assert_eq!(list_bank(&mut w, &mut MsgIds::new(), 0), Err(StorageError::Device("Invalid path".into())));
        assert_eq!(w.sent.len(), 1);
        // silence
        let mut w = Sim { script: vec![], sent: vec![], paused: 0 };
        assert_eq!(list_bank(&mut w, &mut MsgIds::new(), 0), Err(StorageError::NoAnswer));
    }

    #[test]
    fn names_are_windows_1252() {
        assert_eq!(cp1252(&[b'A', 0x80, 0xE9, 0x81]), "A€é\u{FFFD}");
        assert_eq!(bank_letter(0), 'A');
        assert_eq!(bank_letter(7), 'H');
    }
}
