// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Reading ONE preset file off the DN2's +Drive (`/soundbanks/<A..H>/<1..256>`): open, numbered chunks, close.
//!
//! Protocol facts (our own implementation; no code taken), from DNX (`third_party/multitone/third_party/DNX`,
//! `packages/core/src/device/storage.ts` and `storagesession.ts`, AGPL-3.0), read 2026-12-20:
//! - open `0x54`: `path\0, u32 chunk size` (2048, as Transfer asks; no trailing form byte = the raw file). Every body
//!   that froze a Digitone 1 (three times, 2026-07-30) was a raw integer with NO terminator; the only body it ever
//!   answered was a NUL-terminated path. Here the path is always built from a bank and a slot and always ends in 0.
//!   The reply: `u8 ok, u32 handle, 5 bytes` (a refusal: `00` and the device's own words).
//! - read `0x55`: `u32 handle, u32 sequence`; sequence 0 answers with no data, data from 1 on. The reply: `u8 ok,
//!   u32 handle, u32 index, u32 ?, u8 last, u32 checksum, u32 length, data`.
//! - close `0x56`: `u32 handle`, always sent once the open answered (a leaked handle is what DNX guards against);
//!   its reply carries the file's length.
//!
//! The User's go, 2026-12-20 ("Claude tests one file first"): ONE file read on the DN2 before any bank is.

use crate::storage::{bank_letter, decode_api, ApiReply, MsgIds, StorageError, StorageRequest, StorageWire, BANKS, BANK_SLOTS, CODE_CLOSE, CODE_OPEN, CODE_READ, PRESET_ROOT, RESPONSE_BIT};

/// The chunk size asked for in the open.
pub const CHUNK: u32 = 2048;
/// A preset is a few hundred bytes: more chunks than this is not a preset file.
pub const MAX_CHUNKS: u32 = 64;
/// Empty answers in a row before giving up (one is normal: sequence 0).
pub const MAX_EMPTY: u32 = 3;
const READ_HEAD: usize = 22;

/// The path of preset `slot` (1..=256) in bank `bank` (0..7).
pub fn preset_path(bank: u8, slot: u16) -> Result<String, StorageError> {
    if bank >= BANKS {
        return Err(StorageError::BadBank(bank));
    }
    if !(1..=BANK_SLOTS).contains(&slot) {
        return Err(StorageError::Malformed(format!("slot {slot}: 1..=256")));
    }
    Ok(format!("{PRESET_ROOT}/{}/{slot}", bank_letter(bank)))
}

pub fn open_request(msg_id: u16, bank: u8, slot: u16) -> Result<StorageRequest, StorageError> {
    let path = preset_path(bank, slot)?;
    let mut body = path.as_bytes().to_vec();
    body.push(0); // the terminator: its absence is what froze a Digitone 1
    body.extend_from_slice(&CHUNK.to_be_bytes());
    Ok(StorageRequest::build(msg_id, CODE_OPEN, path, &body))
}

pub fn read_request(msg_id: u16, handle: u32, sequence: u32) -> StorageRequest {
    let mut body = handle.to_be_bytes().to_vec();
    body.extend_from_slice(&sequence.to_be_bytes());
    StorageRequest::build(msg_id, CODE_READ, String::new(), &body)
}

pub fn close_request(msg_id: u16, handle: u32) -> StorageRequest {
    StorageRequest::build(msg_id, CODE_CLOSE, String::new(), &handle.to_be_bytes())
}

fn u32_at(b: &[u8], at: usize) -> u32 {
    u32::from_be_bytes([b[at], b[at + 1], b[at + 2], b[at + 3]])
}

/// A refusal (status 0) in the device's words, else `Ok`.
fn ok(body: &[u8], what: &str) -> Result<(), StorageError> {
    match body.first() {
        Some(1) => Ok(()),
        Some(_) => Err(StorageError::Device(format!("{what}: {}", String::from_utf8_lossy(&body[1..]).trim_end_matches('\0')))),
        None => Err(StorageError::Malformed(format!("an empty {what} reply"))),
    }
}

/// The handle an open reply gives.
pub fn parse_open(body: &[u8]) -> Result<u32, StorageError> {
    ok(body, "open")?;
    if body.len() < 5 {
        return Err(StorageError::Malformed(format!("open reply of {} bytes", body.len())));
    }
    Ok(u32_at(body, 1))
}

/// One read reply: (handle, last, data).
pub fn parse_read(body: &[u8]) -> Result<(u32, bool, Vec<u8>), StorageError> {
    ok(body, "read")?;
    if body.len() < READ_HEAD {
        return Err(StorageError::Malformed(format!("read reply of {} bytes", body.len())));
    }
    let declared = u32_at(body, 18) as usize;
    let data = &body[READ_HEAD..];
    if declared != data.len() {
        return Err(StorageError::Malformed(format!("a chunk claims {declared} bytes and carries {}", data.len())));
    }
    Ok((u32_at(body, 1), body[13] == 1, data.to_vec()))
}

fn ask<W: StorageWire>(w: &mut W, req: &StorageRequest, code: u8) -> Result<ApiReply, StorageError> {
    let raw = w.exchange_storage(req).map_err(|e| StorageError::Wire(e.to_string()))?.ok_or(StorageError::NoAnswer)?;
    let r = decode_api(&raw).ok_or_else(|| StorageError::Malformed("not a file-API reply".into()))?;
    if !r.terminated {
        return Err(StorageError::Unterminated);
    }
    if r.code != code | RESPONSE_BIT {
        return Err(StorageError::Malformed(format!("reply code {:02x}", r.code)));
    }
    Ok(r)
}

/// The whole file of preset `slot` in bank `bank`. The close is sent whatever happens after the open answered.
pub fn read_preset<W: StorageWire>(w: &mut W, ids: &mut MsgIds, bank: u8, slot: u16) -> Result<Vec<u8>, StorageError> {
    read_preset_upto(w, ids, bank, slot, usize::MAX)
}

/// The first `need` bytes of a preset (or the whole file when shorter): the reads stop once they are in, then the
/// file is closed. A preset's machine sits in its first chunk: reading the rest made the DN2 work for nothing (the
/// User, 2026-12-20: "when it gets the icons for the presets 100 cpu on dn2").
pub fn read_preset_upto<W: StorageWire>(w: &mut W, ids: &mut MsgIds, bank: u8, slot: u16, need: usize) -> Result<Vec<u8>, StorageError> {
    let open = open_request(ids.next_id(), bank, slot)?;
    let handle = parse_open(&ask(w, &open, CODE_OPEN)?.body)?;
    let got = read_chunks(w, ids, handle, need);
    let closed = ask(w, &close_request(ids.next_id(), handle), CODE_CLOSE).and_then(|r| ok(&r.body, "close"));
    let data = got?;
    closed?;
    Ok(data)
}

fn read_chunks<W: StorageWire>(w: &mut W, ids: &mut MsgIds, handle: u32, need: usize) -> Result<Vec<u8>, StorageError> {
    let (mut data, mut seq, mut empty) = (Vec::new(), 0u32, 0u32);
    for _ in 0..MAX_CHUNKS {
        let (h, last, chunk) = parse_read(&ask(w, &read_request(ids.next_id(), handle, seq), CODE_READ)?.body)?;
        if h != handle {
            return Err(StorageError::Malformed(format!("a chunk of handle {h}, not {handle}")));
        }
        if chunk.is_empty() {
            empty += 1;
            if empty >= MAX_EMPTY {
                return Err(StorageError::Malformed(format!("{empty} empty chunks in a row")));
            }
        } else {
            empty = 0;
            data.extend_from_slice(&chunk);
        }
        if last || data.len() >= need {
            return Ok(data);
        }
        seq += 1;
    }
    Err(StorageError::Malformed(format!("no end after {MAX_CHUNKS} chunks")))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::frame;

    #[test]
    fn the_open_always_ends_its_path_with_zero_then_the_chunk_size() {
        let r = open_request(0x2000, 0, 1).unwrap();
        assert_eq!(r.path(), "/soundbanks/A/1");
        let reply = decode_api(r.bytes()).unwrap();
        let mut want = b"/soundbanks/A/1\0".to_vec();
        want.extend_from_slice(&2048u32.to_be_bytes());
        assert_eq!((reply.code, reply.body), (0x54, want));
        assert!(open_request(1, 8, 1).is_err() && open_request(1, 0, 0).is_err() && open_request(1, 0, 257).is_err());
    }

    /// A DN2 that answers with `file` in chunks of 3 bytes (after an empty sequence 0).
    struct Fake {
        file: Vec<u8>,
        sent: Vec<u8>,
    }

    fn reply(req: &StorageRequest, body: Vec<u8>) -> Vec<u8> {
        let mut p = vec![0x00, 0x05];
        p.extend_from_slice(&req.msg_id().to_be_bytes());
        p.push(req.code() | RESPONSE_BIT);
        p.extend(body);
        let mut m = crate::storage::API_HEADER.to_vec();
        m.extend(frame::pack7(&p));
        m.push(frame::EOX);
        m
    }

    impl StorageWire for Fake {
        fn exchange_storage(&mut self, req: &StorageRequest) -> Result<Option<Vec<u8>>, crate::link::Error> {
            self.sent.push(req.code());
            let body = decode_api(req.bytes()).unwrap().body;
            let out = match req.code() {
                CODE_OPEN => [vec![1], 7u32.to_be_bytes().to_vec(), vec![0; 5]].concat(),
                CODE_READ => {
                    let seq = u32_at(&body, 4) as usize;
                    let part: Vec<u8> = if seq == 0 { vec![] } else { self.file.chunks(3).nth(seq - 1).unwrap_or_default().to_vec() };
                    let last = seq > 0 && seq * 3 >= self.file.len();
                    [vec![1], 7u32.to_be_bytes().to_vec(), (seq as u32).to_be_bytes().to_vec(), vec![0; 4], vec![last as u8], vec![0; 4], (part.len() as u32).to_be_bytes().to_vec(), part].concat()
                }
                _ => [vec![1], 7u32.to_be_bytes().to_vec(), (self.file.len() as u32).to_be_bytes().to_vec()].concat(),
            };
            Ok(Some(reply(req, out)))
        }
    }

    #[test]
    fn a_head_read_stops_once_it_has_enough_and_still_closes() {
        let mut f = Fake { file: (0..30).collect(), sent: Vec::new() };
        let got = read_preset_upto(&mut f, &mut MsgIds::new(), 2, 29, 5).unwrap();
        assert_eq!(got, (0..6).collect::<Vec<u8>>(), "two 3-byte chunks hold the 5 bytes");
        let reads = f.sent.iter().filter(|c| **c == CODE_READ).count();
        assert_eq!(reads, 3, "the empty sequence 0, then two chunks: not the ten the file has");
        assert_eq!(f.sent.last(), Some(&CODE_CLOSE));
    }

    #[test]
    fn a_file_is_read_in_numbered_chunks_and_closed() {
        let mut f = Fake { file: (0..10).collect(), sent: Vec::new() };
        let got = read_preset(&mut f, &mut MsgIds::new(), 2, 29).unwrap();
        assert_eq!(got, (0..10).collect::<Vec<u8>>());
        assert_eq!(f.sent.first(), Some(&CODE_OPEN));
        assert_eq!(f.sent.last(), Some(&CODE_CLOSE));
    }
}
