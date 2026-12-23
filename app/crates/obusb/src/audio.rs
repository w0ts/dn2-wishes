// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2's Overbridge 2 audio blocks (interface 1 alt 3 EP 0x83 IN, interface 2 alt 3 EP 0x03 OUT).
//!
//! Layout and sample format ported from Overwitch's `src/engine.c` / `src/engine.h` (github.com/dagargo/overwitch,
//! HEAD 2412fe6, 2026-12-12), which carry this licence:
//!
//! > Copyright (C) 2019 Stefan Rehm
//! > Copyright (C) 2021 David García Goñi
//! > Copyright (C) 2026 Ladislav Rauch
//! > Copyright (C) 2026 Zach Denton
//! >
//! > Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
//! > documentation files (the "Software"), to deal in the Software without restriction, including without limitation
//! > the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and
//! > to permit persons to whom the Software is furnished to do so, subject to the following conditions:
//! >
//! > The above copyright notice and this permission notice shall be included in all copies or substantial portions
//! > of the Software.
//! >
//! > THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
//! > THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
//! > AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
//! > CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
//! > IN THE SOFTWARE.
//!
//! Block (engine.h `struct ow_engine_usb_blk_v2`, all big-endian): `u16 header | u16 frame counter | 28 private bytes
//! | 7 frames`. IN header 0x0700; OUT header 0x07ff (engine.c `ow_engine_init_mem_v2`), the counter += 7 per block
//! (`ow_engine_write_usb_output_blocks_v2`). An IN frame = 42 channels: 14 of 4 bytes then 28 of 3 bytes (the channel
//! sizes are the DN2's entry in Overwitch's device list; the firmware's table agrees, option-c). A "version 2.1"
//! device (the DN2) carries 24 bits in the LOW three bytes of a 4-byte sample: Overwitch reads it as
//! `be32toh(le_word >> 8)` (`ow_engine_read_usb_input_blocks_v2`), i.e. bytes 1..3 as a 24-bit big-endian value; a
//! 3-byte sample is that 24-bit value directly. OUT samples (8 x 4 bytes) are written the same way: `htobe32(v >> 8)`,
//! a sign-extended 24-bit value in 4 bytes. The private bytes are written zero and never read by Overwitch.

/// Frames per block, both directions.
pub const FRAMES_PER_BLOCK: usize = 7;
pub const IN_CHANNELS: usize = 42;
pub const OUT_CHANNELS: usize = 8;
pub const PRIVATE_LEN: usize = 28;
pub const BLOCK_HEADER_LEN: usize = 4 + PRIVATE_LEN;
pub const IN_HEADER: u16 = 0x0700;
pub const OUT_HEADER: u16 = 0x07ff;
/// Channels 0..14 are 4 bytes on the wire, 14..42 are 3 bytes.
pub const IN_WIDE_CHANNELS: usize = 14;
pub const IN_FRAME_LEN: usize = IN_WIDE_CHANNELS * 4 + (IN_CHANNELS - IN_WIDE_CHANNELS) * 3;
pub const OUT_FRAME_LEN: usize = OUT_CHANNELS * 4;
/// 32 + 7 x 140 = 1,012 B = EP 0x83's wMaxPacketSize at alt 3.
pub const IN_BLOCK_LEN: usize = BLOCK_HEADER_LEN + FRAMES_PER_BLOCK * IN_FRAME_LEN;
/// 32 + 7 x 32 = 256 B = EP 0x03's wMaxPacketSize at alt 3.
pub const OUT_BLOCK_LEN: usize = BLOCK_HEADER_LEN + FRAMES_PER_BLOCK * OUT_FRAME_LEN;
pub const SAMPLE_RATE: f64 = 48_000.0;
const FULL_SCALE: f32 = 8_388_608.0; // 2^23

/// The 42 channels the DN2 sends, in wire order (Overwitch's device list for pid 0x0b34).
pub const IN_CHANNEL_NAMES: [&str; IN_CHANNELS] = [
    "Main L", "Main R", "T1 L", "T1 R", "T2 L", "T2 R", "T3 L", "T3 R", "T4 L", "T4 R", "T5 L", "T5 R", "T6 L", "T6 R",
    "T7 L", "T7 R", "T8 L", "T8 R", "T9 L", "T9 R", "T10 L", "T10 R", "T11 L", "T11 R", "T12 L", "T12 R", "T13 L",
    "T13 R", "T14 L", "T14 R", "T15 L", "T15 R", "T16 L", "T16 R", "Delay L", "Delay R", "Reverb L", "Reverb R",
    "Chorus L", "Chorus R", "Input L", "Input R",
];
/// The 8 channels the DN2 takes (Overwitch: Main L/R, Delay, Reverb, Chorus inputs).
pub const OUT_CHANNEL_NAMES: [&str; OUT_CHANNELS] =
    ["Main L in", "Main R in", "Delay L in", "Delay R in", "Reverb L in", "Reverb R in", "Chorus L in", "Chorus R in"];

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BlockError {
    Short(usize),
    Header(u16),
}

/// A 24-bit big-endian two's-complement value as f32 in [-1, 1).
#[inline]
fn s24(b: &[u8]) -> f32 {
    let v = i32::from_be_bytes([b[0], b[1], b[2], 0]) >> 8;
    v as f32 / FULL_SCALE
}

#[inline]
fn to_s24(x: f32) -> i32 {
    ((x.clamp(-1.0, 1.0) * FULL_SCALE) as i32).clamp(-(1 << 23), (1 << 23) - 1)
}

/// Decode one IN block into `out` (7 x 42 samples, frame-interleaved); returns its frame counter.
pub fn decode_in_block(block: &[u8], out: &mut [f32; FRAMES_PER_BLOCK * IN_CHANNELS]) -> Result<u16, BlockError> {
    if block.len() < IN_BLOCK_LEN {
        return Err(BlockError::Short(block.len()));
    }
    let header = u16::from_be_bytes([block[0], block[1]]);
    if header != IN_HEADER {
        return Err(BlockError::Header(header));
    }
    let counter = u16::from_be_bytes([block[2], block[3]]);
    let mut s = BLOCK_HEADER_LEN;
    let mut i = 0;
    for _ in 0..FRAMES_PER_BLOCK {
        for ch in 0..IN_CHANNELS {
            // a 4-byte sample: its last three bytes (Overwitch ignores the first)
            let w = if ch < IN_WIDE_CHANNELS { 4 } else { 3 };
            out[i] = s24(&block[s + w - 3..s + w]);
            s += w;
            i += 1;
        }
    }
    Ok(counter)
}

/// Encode one OUT block (7 x 8 samples, frame-interleaved) with its counter.
pub fn encode_out_block(counter: u16, frames: &[f32], out: &mut [u8]) {
    // the private bytes: zero, as Overwitch sends them; `out_transfer` lets the sink fill them
    debug_assert!(out.len() >= OUT_BLOCK_LEN && frames.len() >= FRAMES_PER_BLOCK * OUT_CHANNELS);
    out[..2].copy_from_slice(&OUT_HEADER.to_be_bytes());
    out[2..4].copy_from_slice(&counter.to_be_bytes());
    out[4..BLOCK_HEADER_LEN].fill(0);
    for (k, x) in frames[..FRAMES_PER_BLOCK * OUT_CHANNELS].iter().enumerate() {
        let at = BLOCK_HEADER_LEN + 4 * k;
        out[at..at + 4].copy_from_slice(&to_s24(*x).to_be_bytes());
    }
}

/// This OUT transfer cannot harm: whole blocks that begin with 07 (80 and more makes the DN2 write outside its buffer), a mark
/// on one of the block's 7 frames or none, every audio byte (from 32 on) zero.
pub fn out_is_safe(buf: &[u8]) -> bool {
    let (blocks, rest) = buf.as_chunks::<OUT_BLOCK_LEN>();
    rest.is_empty() && blocks.iter().all(|b| b[0] == OUT_HEADER.to_be_bytes()[0] && (b[1] == 0xff || b[1] <= 24 && b[1] % 4 == 0) && b[BLOCK_HEADER_LEN..].iter().all(|x| *x == 0))
}

/// `silence_transfer`, with each block's private bytes and the header's second byte from `private` (ff = no message).
pub fn out_transfer(buf: &mut [u8], blocks: usize, counter: &mut u16, mut private: impl FnMut(&mut [u8; PRIVATE_LEN]) -> u8) {
    silence_transfer(buf, blocks, counter);
    for b in buf.chunks_exact_mut(OUT_BLOCK_LEN).take(blocks) {
        let mut p = [0; PRIVATE_LEN];
        b[1] = private(&mut p);
        b[4..BLOCK_HEADER_LEN].copy_from_slice(&p);
    }
}

/// Fill a whole OUT transfer with silent blocks; the counter runs on (+7 a block).
pub fn silence_transfer(buf: &mut [u8], blocks: usize, counter: &mut u16) {
    const ZERO: [f32; FRAMES_PER_BLOCK * OUT_CHANNELS] = [0.0; FRAMES_PER_BLOCK * OUT_CHANNELS];
    for b in 0..blocks {
        encode_out_block(*counter, &ZERO, &mut buf[b * OUT_BLOCK_LEN..(b + 1) * OUT_BLOCK_LEN]);
        *counter = counter.wrapping_add(FRAMES_PER_BLOCK as u16);
    }
}

/// Follows the IN frame counter (+7 per block, wrapping at 16 bits): blocks lost between two received ones, and
/// jumps that are not a multiple of 7 (the counter is not what we think it is).
#[derive(Debug, Default, Clone)]
pub struct CounterTracker {
    last: Option<u16>,
    pub blocks: u64,
    pub lost: u64,
    pub jumps: u64,
}

impl CounterTracker {
    /// Note one received block; returns the blocks lost just before it.
    pub fn note(&mut self, counter: u16) -> u64 {
        self.blocks += 1;
        let lost = match self.last {
            None => 0,
            Some(prev) => {
                let step = counter.wrapping_sub(prev);
                if step == FRAMES_PER_BLOCK as u16 {
                    0
                } else if step != 0 && step % FRAMES_PER_BLOCK as u16 == 0 && step < 0x8000 {
                    (step / FRAMES_PER_BLOCK as u16 - 1) as u64
                } else {
                    self.jumps += 1;
                    0
                }
            }
        };
        self.lost += lost;
        self.last = Some(counter);
        lost
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sizes_match_the_endpoints() {
        assert_eq!(IN_FRAME_LEN, 140);
        assert_eq!(IN_BLOCK_LEN, 1012);
        assert_eq!(OUT_BLOCK_LEN, 256);
        assert_eq!(IN_CHANNEL_NAMES.len(), 42);
    }

    /// A hand-built IN block: every channel's 24-bit value = (frame + 1) * 1000 * (+1 / -1 by channel parity) + ch,
    /// 4-byte channels with a junk first byte (must be ignored), 3-byte channels plain.
    fn block(counter: u16) -> (Vec<u8>, Vec<f32>) {
        let mut b = vec![0x07, 0x00];
        b.extend_from_slice(&counter.to_be_bytes());
        b.extend((0..PRIVATE_LEN).map(|i| 0xa0 + i as u8));
        let mut want = Vec::new();
        for f in 0..FRAMES_PER_BLOCK {
            for ch in 0..IN_CHANNELS {
                let sign = if ch % 2 == 0 { 1 } else { -1 };
                let v: i32 = sign * ((f as i32 + 1) * 1000) + ch as i32;
                let be = v.to_be_bytes(); // [sign ext, hi, mid, lo]
                if ch < IN_WIDE_CHANNELS {
                    b.push(0x5a);
                }
                b.extend_from_slice(&be[1..]);
                want.push(v as f32 / 8_388_608.0);
            }
        }
        (b, want)
    }

    #[test]
    fn decodes_a_hand_built_block() {
        let (b, want) = block(0x1234);
        assert_eq!(b.len(), IN_BLOCK_LEN);
        let mut out = [0f32; FRAMES_PER_BLOCK * IN_CHANNELS];
        assert_eq!(decode_in_block(&b, &mut out), Ok(0x1234));
        assert_eq!(out.to_vec(), want);
    }

    #[test]
    fn full_scale_and_sign() {
        let (mut b, _) = block(0);
        let at = BLOCK_HEADER_LEN; // frame 0, Main L (4 bytes)
        b[at..at + 4].copy_from_slice(&[0x00, 0x80, 0x00, 0x00]);
        let at3 = BLOCK_HEADER_LEN + IN_WIDE_CHANNELS * 4; // frame 0, T7 L (3 bytes)
        b[at3..at3 + 3].copy_from_slice(&[0x7f, 0xff, 0xff]);
        let mut out = [0f32; FRAMES_PER_BLOCK * IN_CHANNELS];
        decode_in_block(&b, &mut out).unwrap();
        assert_eq!(out[0], -1.0);
        assert!((out[IN_WIDE_CHANNELS] - (1.0 - 1.0 / 8_388_608.0)).abs() < 1e-9);
    }

    #[test]
    fn rejects_short_and_foreign_blocks() {
        let (mut b, _) = block(0);
        let mut out = [0f32; FRAMES_PER_BLOCK * IN_CHANNELS];
        assert_eq!(decode_in_block(&b[..1000], &mut out), Err(BlockError::Short(1000)));
        b[1] = 0xff;
        assert_eq!(decode_in_block(&b, &mut out), Err(BlockError::Header(0x07ff)));
    }

    #[test]
    fn private_bytes_never_become_sound() {
        let (mut buf, mut counter, mut n) = (vec![0xaa; 24 * OUT_BLOCK_LEN], 0, 0);
        out_transfer(&mut buf, 24, &mut counter, |p| {
            p.fill(0xee);
            n += 1;
            (n % 7) << 2
        });
        assert!(n == 24 && counter == 168 && out_is_safe(&buf));
        for (k, b) in buf.chunks(OUT_BLOCK_LEN).enumerate() {
            assert_eq!((b[0], b[1], &b[2..4]), (7, (k as u8 + 1) % 7 * 4, &(7 * k as u16).to_be_bytes()[..]));
            assert!(b[4..32].iter().all(|x| *x == 0xee) && b[32..].iter().all(|x| *x == 0));
        }
        for at in [32, 255, OUT_BLOCK_LEN + 32, 24 * OUT_BLOCK_LEN - 1] {
            let mut bad = buf.clone();
            bad[at] = 1;
            assert!(!out_is_safe(&bad), "byte {at}");
        }
        for (at, v) in [(0, 0x80), (0, 6), (1, 28), (1, 5), (OUT_BLOCK_LEN + 1, 0x80)] {
            let mut bad = buf.clone();
            bad[at] = v;
            assert!(!out_is_safe(&bad), "header byte {at} = {v}");
        }
        assert!(!out_is_safe(&buf[1..]) && !out_is_safe(&buf[..100]));
    }

    #[test]
    fn out_blocks_are_like_overwitchs() {
        let mut frames = [0f32; FRAMES_PER_BLOCK * OUT_CHANNELS];
        frames[0] = 0.5;
        frames[1] = -1.0;
        frames[2] = 2.0; // clipped
        let mut out = [0u8; OUT_BLOCK_LEN];
        encode_out_block(0x0e, &frames, &mut out);
        assert_eq!(out[..4], [0x07, 0xff, 0x00, 0x0e]);
        assert!(out[4..32].iter().all(|b| *b == 0));
        assert_eq!(out[32..36], [0x00, 0x40, 0x00, 0x00]); // 0.5 = 0x400000, sign-extended to 4 bytes
        assert_eq!(out[36..40], [0xff, 0x80, 0x00, 0x00]); // -1.0
        assert_eq!(out[40..44], [0x00, 0x7f, 0xff, 0xff]);
        let mut buf = vec![0u8; 3 * OUT_BLOCK_LEN];
        let mut c = 0xfffcu16;
        silence_transfer(&mut buf, 3, &mut c);
        let counters: Vec<u16> = (0..3).map(|i| u16::from_be_bytes([buf[i * OUT_BLOCK_LEN + 2], buf[i * OUT_BLOCK_LEN + 3]])).collect();
        assert_eq!(counters, vec![0xfffc, 0x0003, 0x000a]);
        assert_eq!(c, 0x0011);
    }

    #[test]
    fn counter_tracker_counts_losses_and_jumps() {
        let mut t = CounterTracker::default();
        assert_eq!(t.note(0), 0);
        assert_eq!(t.note(7), 0);
        assert_eq!(t.note(28), 2); // 14 and 21 missing
        assert_eq!(t.note(30), 0); // not a multiple of 7: a jump
        assert_eq!(t.note(37), 0);
        // wrap: 65534 -> 5 is +7
        let mut w = CounterTracker::default();
        w.note(65534);
        assert_eq!(w.note(5), 0);
        assert_eq!((t.blocks, t.lost, t.jumps), (5, 2, 1));
        // a repeat or a step back is a jump, never a huge loss
        let mut r = CounterTracker::default();
        r.note(70);
        r.note(70);
        r.note(63);
        assert_eq!((r.lost, r.jumps), (0, 2));
    }
}
