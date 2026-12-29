// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Wishes' USB TRANSFER mode (dn2-wishes `csrc/usbfs/usbxfer.c`, `docs/design/system/usb-transfer-mode.md`): its USB ID,
//! the 32-byte block header and the status the DN2 answers on the control pipe. Pure: no USB, no MIDI, no clock.
//!
//! The same format as the web manager's (Multitone `site/manager/fastlink.js`): byte for byte, the tests below hold
//! vectors both sides agree on.

/// The mode's USB ID, written once on this side. A PROTOTYPE's (0x1935 is Elektron's vendor ID); the released one is a
/// pid.codes ID (the User, 2026-12-25), requested as 0x1209:0x5758: then only `FAST_VID` changes, with `usbxfer.c`'s
/// `XF_VID` and `fastlink.js`'s `DEVICE` (dn2-wishes `test/test_usb_id.py` compares the three).
pub const FAST_VID: u16 = 0x1935;
pub const FAST_PID: u16 = 0x5758;
/// The vendor interface (class 0xFF) and its bulk pair.
pub const FAST_INTERFACE: u8 = 2;
pub const FAST_EP_OUT: u8 = 0x02;
pub const FAST_EP_IN: u8 = 0x82;
/// The control request that answers [`XferStatus`] (vendor, interface, IN, 32 bytes): it answers even when the bulk pipe is
/// stuck.
pub const STATUS_REQUEST: u8 = 0x21;
/// USB MODE's code for the transfer mode (command 87).
pub const TRANSFER_MODE: u8 = 18;
/// The link command that starts and stops the blocks (op 0 STATUS, 1 START flags, 2 STOP).
pub const CMD_XFER: u8 = 101;
/// A block's data at most; only a sample's last block is shorter.
pub const BLOCK: usize = 65_536;
pub const HEADER_LEN: usize = 32;
const MAGIC: [u8; 4] = *b"WX01";
const KIND_DATA: u32 = 1;

/// The header of block `seq` (0-based) at byte `at`: magic, kind, sequence, offset, length, then two running sums over the
/// block's big-endian words (a short last word filled with zeros), then a zero word. All little-endian.
pub fn block_header(data: &[u8], seq: u32, at: u32) -> [u8; HEADER_LEN] {
    let (mut a, mut b) = (0u32, 0u32);
    for w in data.chunks(4) {
        let mut q = [0u8; 4];
        q[..w.len()].copy_from_slice(w);
        a = a.wrapping_add(u32::from_be_bytes(q));
        b = b.wrapping_add(a);
    }
    let mut h = [0u8; HEADER_LEN];
    h[..4].copy_from_slice(&MAGIC);
    for (k, v) in [KIND_DATA, seq, at, data.len() as u32, a, b, 0].into_iter().enumerate() {
        h[4 + 4 * k..8 + 4 * k].copy_from_slice(&v.to_le_bytes());
    }
    h
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum XferState {
    Idle,
    Running,
    Done,
    Error,
    Other(u8),
}

/// The 32 bytes of the STATUS request (and of command 101's answer).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct XferStatus {
    pub version: u8,
    pub state: XferState,
    /// 0 none; [`error_text`] names the others.
    pub error: u8,
    pub mode_on: bool,
    pub dry: bool,
    pub total: u32,
    pub asked: u32,
    pub done: u32,
    pub worst_ticks: u32,
}

impl XferStatus {
    pub fn decode(b: &[u8]) -> Option<Self> {
        if b.len() < 32 {
            return None;
        }
        let w = |at: usize| u32::from_le_bytes([b[at], b[at + 1], b[at + 2], b[at + 3]]);
        Some(Self {
            version: b[0],
            state: match b[1] {
                0 => XferState::Idle,
                1 => XferState::Running,
                2 => XferState::Done,
                3 => XferState::Error,
                n => XferState::Other(n),
            },
            error: b[2],
            mode_on: b[3] & 1 != 0,
            dry: b[3] & 2 != 0,
            total: w(4),
            asked: w(8),
            done: w(12),
            worst_ticks: w(20),
        })
    }
}

/// The DN2's reason for a send that ended in error (`usbxfer.c`'s E_*), in the web manager's words.
pub fn error_text(err: u8) -> &'static str {
    match err {
        1 => "a bad block header",
        2 => "a block out of order",
        3 => "a short block",
        4 => "a block arrived damaged",
        5 => "the +Drive refused the write",
        6 => "no USB descriptor left",
        7 => "the transfer was ended",
        8 => "nothing arrived for 10 seconds",
        9 => "the DN2 was connected again",
        10 => "the +Drive refused a read",
        _ => "an unknown error",
    }
}

/// When a send that broke off is tried again (the User, 2026-12-25: never on to MIDI by itself; 2026-12-28 "reconnect
/// cleanly"): reconnect at once while sends make progress, ask the User after three tries in a row without one.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct Retry {
    without_progress: u8,
    done_then: u32,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum RetryChoice {
    /// Wait for the DN2, turn the mode on again and go on with the same item.
    Reconnect,
    /// Three drops in a row without one item more: ask the User first.
    Ask,
}

impl Retry {
    /// A drop, with `done` items finished so far.
    pub fn dropped(&mut self, done: u32) -> RetryChoice {
        if done > self.done_then {
            self.without_progress = 0;
            self.done_then = done;
        } else {
            self.without_progress = self.without_progress.saturating_add(1);
        }
        if self.without_progress >= 3 {
            RetryChoice::Ask
        } else {
            RetryChoice::Reconnect
        }
    }

    /// The User said "try again": three more tries.
    pub fn asked_again(&mut self) {
        self.without_progress = 0;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn header_matches_the_web_managers() {
        // fastlink.js header(Uint8Array.from([1, 2, 3, 4, 5, 6]), 2, 65536): words 0x01020304, 0x05060000
        let h = block_header(&[1, 2, 3, 4, 5, 6], 2, 65_536);
        let mut want = b"WX01".to_vec();
        for v in [1u32, 2, 65_536, 6, 0x0608_0304, 0x070A_0608, 0] {
            want.extend_from_slice(&v.to_le_bytes());
        }
        assert_eq!(h.to_vec(), want);
    }

    #[test]
    fn header_sums_wrap_and_a_whole_block_keeps_its_length() {
        let data = vec![0xFFu8; BLOCK];
        let h = block_header(&data, 0, 0);
        assert_eq!(u32::from_le_bytes(h[16..20].try_into().unwrap()), BLOCK as u32);
        let (mut a, mut b) = (0u32, 0u32);
        for _ in 0..BLOCK / 4 {
            a = a.wrapping_add(0xFFFF_FFFF);
            b = b.wrapping_add(a);
        }
        assert_eq!(u32::from_le_bytes(h[20..24].try_into().unwrap()), a);
        assert_eq!(u32::from_le_bytes(h[24..28].try_into().unwrap()), b);
    }

    #[test]
    fn status_decodes_the_firmwares_layout() {
        let mut b = [0u8; 32];
        b[0] = 1;
        b[1] = 3;
        b[2] = 9;
        b[3] = 3;
        b[4..8].copy_from_slice(&1000u32.to_le_bytes());
        b[12..16].copy_from_slice(&512u32.to_le_bytes());
        let s = XferStatus::decode(&b).unwrap();
        assert_eq!((s.state, s.error, s.mode_on, s.dry, s.total, s.done), (XferState::Error, 9, true, true, 1000, 512));
        assert_eq!(error_text(s.error), "the DN2 was connected again");
        assert!(XferStatus::decode(&b[..31]).is_none());
    }

    #[test]
    fn retry_asks_after_three_drops_without_progress() {
        let mut r = Retry::default();
        assert_eq!(r.dropped(0), RetryChoice::Reconnect);
        assert_eq!(r.dropped(0), RetryChoice::Reconnect);
        assert_eq!(r.dropped(0), RetryChoice::Ask);
        r.asked_again();
        assert_eq!(r.dropped(0), RetryChoice::Reconnect);
        assert_eq!(r.dropped(5), RetryChoice::Reconnect);
        assert_eq!(r.dropped(5), RetryChoice::Reconnect);
        assert_eq!(r.dropped(6), RetryChoice::Reconnect);
    }
}
