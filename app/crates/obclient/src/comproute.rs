// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The master compressor's routing: which sources feed the compressor (the DN2's KIT menu > COMPRESSOR ROUTING; the
//! Overbridge plugin's "Tracks / External IN / Send" toggles). One u32 bit mask per kit, read from stock OS 1.12's code
//! (2026-12-21, `design/protocol.md` "Compressor routing"):
//!
//! - **Stored** in the kit's FX storage at +202 (RAM). The kit object (`20 0e`) carries it at **offset 5956, u32 BE**:
//!   the FX block's mirror starts at 5804 (0x40031f8c) and its serializer (0x400dcf34) copies storage +202 to mirror
//!   +152, then clears mirror +156..+160. Every captured kit reads `00 00 ff ff`: T1..T16 on, inputs and FX off.
//! - **Bits:** 0..15 = T1..T16, 16 = IN L, 17 = IN R, 18 = the send FX (the menu's page 2 draws L, R, FX for bits 16 + i,
//!   0x4007434e). No other bit is drawn or set by the DN2.
//! - **Linked inputs:** with Dual Mono off (record 148 = id 0x9c) a key on IN L or IN R sets BOTH bits to the opposite of
//!   the pressed one (0x40074894); with Dual on each input has its own bit.
//! - **MIDI tracks** cannot be selected on the DN2 (a MIDI track's key does nothing there); their bits are kept as they are.
//! - **Write:** Overbridge message class `0a` (`10 0a`), payload = the whole mask as u32 BE (the class dispatch 0x400d6c4c
//!   calls the mask setter 0x4002fde0 with the payload's first long). `obclient::send::comp_route` builds it.
//! - **Read alone:** request `20 0a 00 10` answers `21 0a 00 10` with the 4 bytes (0x400d5e32); the app reads the kit.

/// Kit offset of the routing mask (u32 BE).
pub const CELL: usize = 5956;
pub const BIT_IN_L: u32 = 16;
pub const BIT_IN_R: u32 = 17;
pub const BIT_FX: u32 = 18;
/// The bits the DN2 uses; a mask with any other bit is refused before it is sent.
pub const VALID: u32 = (1 << 19) - 1;

/// One toggle of the routing.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Source {
    /// T1..T16 as 0..15.
    Track(u8),
    InL,
    InR,
    /// The three send FX returns (delay, reverb, chorus) together.
    Fx,
}

impl Source {
    /// The source's bit, `None` for a track number above 15.
    pub fn bit(self) -> Option<u32> {
        match self {
            Source::Track(t) if t < 16 => Some(t as u32),
            Source::Track(_) => None,
            Source::InL => Some(BIT_IN_L),
            Source::InR => Some(BIT_IN_R),
            Source::Fx => Some(BIT_FX),
        }
    }
}

/// The mask in a kit object (`20 0e`, decompressed), `None` if the object is too short.
pub fn read(kit: &[u8]) -> Option<u32> {
    let b = kit.get(CELL..CELL + 4)?;
    Some(u32::from_be_bytes([b[0], b[1], b[2], b[3]]))
}

/// Does `src` feed the compressor?
pub fn is_on(mask: u32, src: Source) -> bool {
    src.bit().is_some_and(|b| mask >> b & 1 == 1)
}

/// The mask after a press on `src`, as the DN2's own menu does it: the pressed source flips; with Dual Mono off IN L and
/// IN R move together (both take the pressed one's new state). Bits outside [`VALID`] are dropped.
pub fn toggled(mask: u32, src: Source, dual: bool) -> u32 {
    let Some(bit) = src.bit() else { return mask & VALID };
    let on = !is_on(mask, src);
    let bits = match src {
        Source::InL | Source::InR if !dual => 1 << BIT_IN_L | 1 << BIT_IN_R,
        _ => 1 << bit,
    };
    let next = if on { mask | bits } else { mask & !bits };
    next & VALID
}

#[cfg(test)]
mod tests {
    use super::*;

    const KIT: &[u8] = include_bytes!("../../../testdata/kit_probe.raw");
    const LIVE: &[u8] = include_bytes!("../../../testdata/live-kit.raw");

    #[test]
    fn captured_kits_route_every_track_and_no_input_or_fx() {
        for k in [KIT, LIVE] {
            assert_eq!(&k[CELL..CELL + 8], &[0, 0, 0xff, 0xff, 0, 0, 0, 0], "the mask, then the 4 bytes the serializer clears");
            let m = read(k).unwrap();
            assert_eq!(m, 0x0000_ffff);
            assert!((0..16).all(|t| is_on(m, Source::Track(t))));
            assert!(!is_on(m, Source::InL) && !is_on(m, Source::InR) && !is_on(m, Source::Fx));
        }
        // the cell is the last cell of the kit FX block (5804..5964), before the first MIDI record
        assert_eq!(CELL + 8, crate::kit::MIDI_BASE);
        assert_eq!(&KIT[crate::kit::MIDI_BASE..crate::kit::MIDI_BASE + 4], &crate::kit::MAGIC);
        assert_eq!(read(&KIT[..CELL + 3]), None);
    }

    #[test]
    fn bits_are_the_menus_order() {
        assert_eq!(Source::Track(0).bit(), Some(0));
        assert_eq!(Source::Track(15).bit(), Some(15));
        assert_eq!(Source::Track(16).bit(), None);
        assert_eq!([Source::InL, Source::InR, Source::Fx].map(|s| s.bit().unwrap()), [16, 17, 18]);
        assert_eq!(VALID, 0x7_ffff);
    }

    #[test]
    fn a_press_flips_one_source_and_the_inputs_move_together_unless_dual() {
        let m = 0x0000_ffff;
        assert_eq!(toggled(m, Source::Track(2), false), 0x0000_fffb);
        assert_eq!(toggled(0x0000_fffb, Source::Track(2), false), m);
        assert_eq!(toggled(m, Source::Fx, false), 0x0004_ffff);
        // Dual off: either input sets both
        assert_eq!(toggled(m, Source::InL, false), 0x0003_ffff);
        assert_eq!(toggled(m, Source::InR, false), 0x0003_ffff);
        assert_eq!(toggled(0x0003_ffff, Source::InR, false), m);
        // only one was on (set while Dual was on): the pressed one decides, both follow it
        assert_eq!(toggled(0x0001_ffff, Source::InL, false), m);
        assert_eq!(toggled(0x0001_ffff, Source::InR, false), 0x0003_ffff);
        // Dual on: each its own
        assert_eq!(toggled(m, Source::InL, true), 0x0001_ffff);
        assert_eq!(toggled(m, Source::InR, true), 0x0002_ffff);
        // bits the DN2 does not use never go out
        assert_eq!(toggled(0xfff0_ffff, Source::Track(0), false), 0x0000_fffe);
        assert_eq!(toggled(0xfff0_ffff, Source::Track(16), false), 0x0000_ffff);
    }
}
