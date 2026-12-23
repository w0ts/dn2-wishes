// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The only requests this crate can make: an allow-list of command bytes, enforced by the type.
//!
//! `Request` has a private field and no public constructor but `hello` and `get`; the port's `send` takes a
//! `&Request` and nothing else, so no other command (PUT 12, the sample link's writes, ERASE, the library, the test
//! channel's keys and switches, live control's sets) can be sent through this crate: it does not compile.
//!
//! Both are read-only on the DN2's storage and settings:
//! - HELLO (1) copies the link protocol number and a few counters into the reply (`link.c`, `cmd == 1`).
//! - GET (13) answers a record from RAM, or asks the UI loop to read the record's +Drive cell (a read of up to 64
//!   sectors; `csrc/wishes/store.c` `get_rx`, `travel_poll`). It only fills a one-record RAM mailbox.

use crate::frame;
use obclient::wishes::Link;

pub const CMD_HELLO: u8 = 1;
pub const CMD_GET: u8 = 13;
/// Every command byte this crate can encode. PUT is 12: not here, on purpose. PUT is also no route write: it only
/// files a record on the +Drive and fills sounds already waiting for that hash; it never changes a live sound's record
/// or link (dn2-wishes `csrc/wishes/store.c` put_rx, travel_poll, fill). The matrix has no remote write command.
pub const ALLOWED: [u8; 2] = [CMD_HELLO, CMD_GET];
/// Bytes of record a GET reply carries at most (`store.c` GET_CHUNK).
pub const GET_CHUNK: usize = 128;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Request {
    seq: u16,
    cmd: u8,
    msg: Vec<u8>,
}

impl Request {
    /// HELLO: is a dn2-wishes build there (any answer), and its link protocol.
    pub fn hello(seq: u16) -> Self {
        Self::build(seq, CMD_HELLO, &[])
    }

    /// GET the record `link` names, from `offset` (the reply holds up to 128 bytes of it).
    pub fn get(seq: u16, link: &Link, offset: u16) -> Self {
        Self::get_hash(seq, link.h0, link.h1, offset)
    }

    /// GET by the two hash words (`wish_hash`: xxHash32 of the record, seeds 'WISH' and 'N2MX').
    pub fn get_hash(seq: u16, h0: u32, h1: u32, offset: u16) -> Self {
        let mut args = Vec::with_capacity(10);
        args.extend_from_slice(&h0.to_be_bytes());
        args.extend_from_slice(&h1.to_be_bytes());
        args.extend_from_slice(&offset.to_be_bytes());
        Self::build(seq, CMD_GET, &args)
    }

    fn build(seq: u16, cmd: u8, args: &[u8]) -> Self {
        debug_assert!(ALLOWED.contains(&cmd));
        Self { seq, cmd, msg: frame::encode(seq, cmd, args) }
    }

    pub fn seq(&self) -> u16 {
        self.seq
    }

    pub fn cmd(&self) -> u8 {
        self.cmd
    }

    /// The whole message, `F0 .. F7`.
    pub fn bytes(&self) -> &[u8] {
        &self.msg
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn get_has_the_python_clients_bytes() {
        // travel.request(0x701, 13, struct.pack(">IIH", h0, h1, 0)) and the same at offset 128
        let l = Link { version: 1, h0: 0x7087_26e7, h1: 0xea37_4603, len: 68 };
        assert_eq!(hex(Request::get(0x701, &l, 0).bytes()), "f000203c7d010507010d70072667406a3746030000f7");
        assert_eq!(hex(Request::get(0x703, &l, 128).bytes()), "f000203c7d010507030d70072667426a3746030000f7");
        assert_eq!(hex(Request::hello(0x702).bytes()), "f000203c7d0100070201f7");
    }

    #[test]
    fn only_the_allow_listed_commands_exist() {
        assert_eq!(ALLOWED, [1, 13]);
        assert!(!ALLOWED.contains(&12), "PUT must never be sendable");
        let l = Link { version: 1, h0: 1, h1: 2, len: 3 };
        for r in [Request::hello(1), Request::get(2, &l, 0), Request::get_hash(3, 4, 5, 6)] {
            assert!(ALLOWED.contains(&r.cmd()));
        }
    }

    fn hex(b: &[u8]) -> String {
        b.iter().map(|x| format!("{x:02x}")).collect()
    }
}
