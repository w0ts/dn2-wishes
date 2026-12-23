// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d's end of the audio stream: the DN2's blocks into the shared ring, the host's song out to the DN2 (`follow.rs`).
//! Real-time safe: stores and loads only.

use crate::engine_audio::EngineSink;
use crate::follow::{Allow, Follow, ENGINE_SLOT};
use crate::shm::{host_ticks, timebase, RingWriter, CHANNELS};
use obusb::audio::{FRAMES_PER_BLOCK, PRIVATE_LEN};
use obusb::pipe::BlockSink;
use std::time::{Duration, Instant};

pub struct Stream {
    writer: RingWriter,
    follow: Follow,
    quiet: [f32; FRAMES_PER_BLOCK * CHANNELS],
    numer: u64,
    denom: u64,
}

impl Stream {
    pub fn new(writer: RingWriter, allow: Allow) -> Stream {
        let (numer, denom) = timebase();
        let follow = Follow::new(writer.sync(), allow);
        Stream { writer, follow, quiet: [0.0; FRAMES_PER_BLOCK * CHANNELS], numer: numer as u64, denom: denom as u64 }
    }

    /// The same through Elektron's Engine: the song goes into the Engine's extra bytes, one decision a slot.
    pub fn for_engine(writer: RingWriter, allow: Allow) -> Stream {
        let (numer, denom) = timebase();
        let follow = Follow::for_engine(writer.sync(), allow);
        Stream { writer, follow, quiet: [0.0; FRAMES_PER_BLOCK * CHANNELS], numer: numer as u64, denom: denom as u64 }
    }
}

impl EngineSink for Stream {
    fn frames(&mut self, samples: &[f32], frames: usize) {
        BlockSink::frames(self, samples, frames);
    }

    fn transfer_end(&mut self, at: Instant) {
        BlockSink::transfer_end(self, at);
    }

    /// Whole slots only: a block shorter than a slot (no Engine was seen to make one) carries no song.
    fn extra(&mut self, out: &mut [u8]) {
        self.follow.take(self.writer.sync());
        let newest = self.writer.position();
        for slot in out.chunks_exact_mut(4 * ENGINE_SLOT) {
            let words: &mut [u8; 4 * ENGINE_SLOT] = slot.try_into().expect("chunks_exact gives whole slots");
            self.follow.slot(newest, words);
        }
    }

    fn leaving(&mut self) -> bool {
        self.follow.leave()
    }
}

impl BlockSink for Stream {
    fn frames(&mut self, samples: &[f32], frames: usize) {
        for block in samples[..frames * CHANNELS].chunks(FRAMES_PER_BLOCK * CHANNELS) {
            let at = self.writer.position();
            let mut ours = false;
            for (k, f) in block.chunks_exact(CHANNELS).enumerate() {
                if self.follow.pulse(at + k as u64, f) {
                    if !ours {
                        self.quiet[..block.len()].copy_from_slice(block);
                        ours = true;
                    }
                    self.quiet[k * CHANNELS..(k + 1) * CHANNELS].fill(0.0);
                }
            }
            self.writer.write_interleaved(if ours { &self.quiet[..block.len()] } else { block }, block.len() / CHANNELS);
        }
    }

    fn transfer_end(&mut self, at: Instant) {
        // the completion time in the computer's ticks: now minus the time spent since the completion was seen
        let ns = at.elapsed().as_nanos() as u64;
        let ticks = ns * self.denom / self.numer.max(1);
        self.writer.note_transfer(host_ticks().saturating_sub(ticks));
    }

    fn lost(&mut self, blocks: u64) {
        // rare, and a skip in the music may follow: say it (Fades, 2026-12-22: a skipped beat with nothing in any log)
        crate::hub::log(&format!("IN lost {blocks} block(s): the ring moved against the DN2's frames"));
        self.follow.lost(blocks * FRAMES_PER_BLOCK as u64);
    }

    fn out_begin(&mut self, dry: Duration) {
        if !dry.is_zero() {
            if dry >= Duration::from_millis(1) {
                crate::hub::log(&format!("OUT queue dry {:.1} ms: the DN2 filled the gap", dry.as_secs_f64() * 1e3));
            }
            self.follow.starved((dry.as_secs_f64() * 48_000.0) as u64);
        }
        self.follow.take(self.writer.sync());
    }

    fn leaving(&mut self) -> bool {
        self.follow.leave()
    }

    fn out_private(&mut self, private: &mut [u8; PRIVATE_LEN]) -> u8 {
        self.follow.block(self.writer.position(), private)
    }
}
