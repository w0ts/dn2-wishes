// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! macOS: the two CoreAudio callbacks. Nothing in here allocates or locks.

use crate::resample::Frame;
use crate::stream::{InputState, OutputState};
use coreaudio_sys as ca;
use std::ffi::c_void;

/// Locate flat channel `ch` inside an AudioBufferList: (data pointer, channel offset
/// within the interleaved buffer, channels per buffer, frames in the buffer).
#[inline]
unsafe fn locate(list: *const ca::AudioBufferList, mut ch: usize) -> Option<(*mut f32, usize, usize, usize)> {
    let n = (*list).mNumberBuffers as usize;
    let bufs = (*list).mBuffers.as_ptr();
    for i in 0..n {
        let b = &*bufs.add(i);
        let nc = (b.mNumberChannels as usize).max(1);
        if ch < nc {
            let frames = b.mDataByteSize as usize / 4 / nc;
            return Some((b.mData as *mut f32, ch, nc, frames));
        }
        ch -= nc;
    }
    None
}

pub unsafe extern "C" fn input_proc(
    _dev: u32,
    _now: *const ca::AudioTimeStamp,
    input: *const ca::AudioBufferList,
    _in_time: *const ca::AudioTimeStamp,
    _out: *mut ca::AudioBufferList,
    _out_time: *const ca::AudioTimeStamp,
    data: *mut c_void,
) -> i32 {
    let st = &mut *(data as *mut InputState);
    if input.is_null() {
        return 0;
    }
    if let Some(snap) = st.mix.as_ref().map(|m| m.snapshot()) {
        let check = mixed_input(st, snap, input);
        if let Some(m) = &st.mix {
            m.note_check(&check);
        }
        return 0;
    }
    let l = locate(input, st.channels[0]);
    let r = locate(input, st.channels[1]);
    let frames = match (l, r) {
        (Some(a), Some(b)) => a.3.min(b.3),
        (Some(a), None) | (None, Some(a)) => a.3,
        (None, None) => (*input).mBuffers[0].mDataByteSize as usize / 4 / ((*input).mBuffers[0].mNumberChannels as usize).max(1),
    };
    st.feed((0..frames).map(|k| {
        let mut f: Frame = [0.0; 2];
        if let Some((p, off, nc, _)) = l {
            f[0] = *p.add(k * nc + off);
        }
        if let Some((p, off, nc, _)) = r {
            f[1] = *p.add(k * nc + off);
        }
        f
    }));
    if let Some(m) = &st.meters {
        let mut peaks = [0.0f32; obusb::audio::IN_CHANNELS];
        for (ch, slot) in peaks.iter_mut().enumerate() {
            if let Some((p, off, nc, n)) = locate(input, ch) {
                for k in 0..n {
                    *slot = slot.max((*p.add(k * nc + off)).abs());
                }
            }
        }
        m.note(&peaks, frames);
    }
    0
}

/// The input callback with the app's mix: every channel located once per block, each frame built by the snapshot.
#[inline]
unsafe fn mixed_input(st: &mut InputState, snap: crate::mix::Snapshot, input: *const ca::AudioBufferList) -> crate::mix::Check {
    const N: usize = obusb::audio::IN_CHANNELS;
    let mut check = crate::mix::Check::default();
    let mut locs: [Option<(*mut f32, usize, usize, usize)>; N] = [None; N];
    let mut n = 0usize;
    let mut frames = usize::MAX;
    for (ch, slot) in locs.iter_mut().enumerate() {
        *slot = locate(input, ch);
        if let Some(l) = slot {
            n = ch + 1;
            frames = frames.min(l.3);
        }
    }
    if frames == usize::MAX {
        return check;
    }
    let get = |c: usize, k: usize| locs.get(c).copied().flatten().map_or(0.0, |(p, off, nc, _)| *p.add(k * nc + off));
    let pick = st.channels;
    st.feed((0..frames).map(|k| snap.frame(n, |c| get(c, k), pick, &mut check)));
    if let Some(m) = &st.meters {
        let mut peaks = [0.0f32; N];
        for (ch, slot) in peaks.iter_mut().enumerate() {
            for k in 0..frames {
                *slot = slot.max(get(ch, k).abs());
            }
        }
        m.note(&peaks, frames);
    }
    check
}

pub unsafe extern "C" fn output_proc(
    _dev: u32,
    _now: *const ca::AudioTimeStamp,
    _input: *const ca::AudioBufferList,
    _in_time: *const ca::AudioTimeStamp,
    out: *mut ca::AudioBufferList,
    _out_time: *const ca::AudioTimeStamp,
    data: *mut c_void,
) -> i32 {
    let st = &mut *(data as *mut OutputState);
    if out.is_null() {
        return 0;
    }
    // silence everything first; we only write the first two channels
    let nb = (*out).mNumberBuffers as usize;
    for i in 0..nb {
        let b = &mut *(*out).mBuffers.as_mut_ptr().add(i);
        if !b.mData.is_null() {
            std::ptr::write_bytes(b.mData as *mut u8, 0, b.mDataByteSize as usize);
        }
    }
    let l = locate(out, 0);
    let r = locate(out, 1);
    let first = match l {
        Some(a) => a,
        None => return 0,
    };
    let frames = first.3;
    st.render(frames, |k, [a, b]| match r {
        Some((p, off, nc, _)) => {
            *first.0.add(k * first.2 + first.1) = a;
            *p.add(k * nc + off) = b;
        }
        None => *first.0.add(k * first.2 + first.1) = 0.5 * (a + b),
    });
    0
}
