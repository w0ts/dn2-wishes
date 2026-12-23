// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Measures one read of the DN2's whole live project: sends the dump protocol's WholeProject request (0x6f, empty
//! body) once, collects the stream (0x50 pattern+kit, 0x53 sound, 0x54 settings), checks every message and reports the
//! time and the sizes. Sends nothing else.
//!
//! `cargo run --release -p wishmidi --example project_dump -- OUT.syx` (writes OUT.syx and OUT.syx.bin, the payloads
//! unpacked; refuses to overwrite).
//!
//! Framing (dn2-wishes' DNX notes, docs/sysex-format.md): F0 00 20 3C 15 00 TYPE 01 01 OBJ payload(8-in-7, MSB first)
//! checksum(14 bits) length(14 bits) F7.

use midir::{Ignore, MidiInput, MidiOutput};
use std::collections::BTreeMap;
use std::path::Path;
use std::sync::mpsc::channel;
use std::time::{Duration, Instant};

/// WholeProject with an empty body: checksum 0, length 5 (total 15 bytes - 10).
const REQUEST: [u8; 15] = [0xF0, 0x00, 0x20, 0x3C, 0x15, 0x00, 0x6F, 0x01, 0x01, 0x00, 0x00, 0x00, 0x00, 0x05, 0xF7];
const HEAD: [u8; 6] = [0xF0, 0x00, 0x20, 0x3C, 0x15, 0x00];
const PAYLOAD_AT: usize = 10;
const TAIL: usize = 5;
const SETTINGS: u8 = 0x54;
const FIRST_WAIT: Duration = Duration::from_secs(10);
/// Quiet for this long ends the read (shorter once the settings record, the last of the stream, is in).
const QUIET: Duration = Duration::from_secs(10);
const QUIET_DONE: Duration = Duration::from_secs(2);
const MAX: Duration = Duration::from_secs(600);

struct Message {
    kind: u8,
    payload: Vec<u8>,
    ok: bool,
}

fn unpack(enc: &[u8]) -> Vec<u8> {
    enc.chunks(8).flat_map(|c| c[1..].iter().enumerate().map(|(i, b)| b | ((c[0] << (i + 1)) & 0x80)).collect::<Vec<_>>()).collect()
}

/// `None` = not a DN2 dump message (the app's own link traffic goes over the same port).
fn parse(m: &[u8]) -> Option<Message> {
    if m.len() < PAYLOAD_AT + TAIL || m[..HEAD.len()] != HEAD {
        return None;
    }
    let enc = &m[PAYLOAD_AT..m.len() - TAIL];
    let t = &m[m.len() - TAIL..];
    let word = |a: u8, b: u8| (usize::from(a) << 7) | usize::from(b);
    let sum = enc.iter().map(|b| usize::from(*b)).sum::<usize>() & 0x3FFF;
    let ok = sum == word(t[0], t[1]) && (m.len() - 10) & 0x3FFF == word(t[2], t[3]);
    Some(Message { kind: m[6], payload: unpack(enc), ok })
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let out_path = std::env::args().nth(1).ok_or("usage: project_dump OUT.syx")?;
    let bin_path = format!("{out_path}.bin");
    if Path::new(&out_path).exists() || Path::new(&bin_path).exists() {
        return Err(format!("{out_path} exists: pick another name").into());
    }
    let midi_out = MidiOutput::new("dn2app dump out")?;
    let mut midi_in = MidiInput::new("dn2app dump in")?;
    midi_in.ignore(Ignore::None);
    let want = wishmidi::link::DEFAULT_PORT;
    let outs = midi_out.ports();
    let ins = midi_in.ports();
    let op = outs.iter().find(|p| midi_out.port_name(p).is_ok_and(|n| n.contains(want))).ok_or("no DN2 output port")?;
    let ip = ins.iter().find(|p| midi_in.port_name(p).is_ok_and(|n| n.contains(want))).ok_or("no DN2 input port")?;

    let (tx, rx) = channel::<(Instant, Vec<u8>)>();
    let mut acc: Vec<u8> = Vec::new();
    let _input = midi_in.connect(
        ip,
        "dn2app dump in",
        move |_, bytes, _| {
            // clock and notes may come between the pieces of a long message
            if bytes.first().is_some_and(|b| *b >= 0x80 && *b != 0xF0 && *b != 0xF7) {
                return;
            }
            if bytes.first() == Some(&0xF0) {
                acc.clear();
            }
            acc.extend_from_slice(bytes);
            if acc.last() == Some(&0xF7) {
                let _ = tx.send((Instant::now(), std::mem::take(&mut acc)));
            }
        },
        (),
    )?;
    let mut output = midi_out.connect(op, "dn2app dump out")?;

    let t0 = Instant::now();
    output.send(&REQUEST)?;
    let (mut raw, mut bin) = (Vec::new(), Vec::new());
    let mut kinds: BTreeMap<u8, (usize, usize)> = BTreeMap::new();
    let (mut bad, mut other, mut settings) = (0usize, 0usize, false);
    let (mut first, mut last, mut gap) = (None, t0, Duration::ZERO);
    while t0.elapsed() < MAX {
        // quiet is counted from the last DUMP message: the app's own link traffic must not keep the read open
        let allowed = if first.is_none() { FIRST_WAIT } else if settings { QUIET_DONE } else { QUIET };
        let Some(left) = allowed.checked_sub(last.elapsed()) else { break };
        let Ok((at, m)) = rx.recv_timeout(left) else { break };
        let Some(p) = parse(&m) else {
            other += 1;
            continue;
        };
        if first.is_some() {
            gap = gap.max(at - last);
        }
        first.get_or_insert(at);
        last = at;
        bad += usize::from(!p.ok);
        settings |= p.kind == SETTINGS;
        let e = kinds.entry(p.kind).or_default();
        *e = (e.0 + 1, e.1 + p.payload.len());
        raw.extend_from_slice(&m);
        bin.extend_from_slice(&p.payload);
    }
    let Some(first) = first else { return Err("no dump message within 10 s".into()) };
    std::fs::write(&out_path, &raw)?;
    std::fs::write(&bin_path, &bin)?;
    let secs = (last - t0).as_secs_f64();
    println!("first message after {:.0} ms, last after {secs:.2} s, longest gap {:.0} ms", (first - t0).as_secs_f64() * 1e3, gap.as_secs_f64() * 1e3);
    for (k, (n, bytes)) in &kinds {
        println!("type {k:#04x}: {n} messages, {bytes} bytes unpacked");
    }
    println!("on the wire {} bytes ({:.2} MB/s), unpacked {} bytes; bad messages {bad}; settings seen: {settings}; other SysEx {other}", raw.len(), raw.len() as f64 / 1e6 / secs, bin.len());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unpack_puts_the_high_bits_back_msb_first() {
        assert_eq!(unpack(&[0b0100_0001, 1, 2, 3, 4, 5, 6, 7]), [0x81, 2, 3, 4, 5, 6, 0x87]);
        assert_eq!(unpack(&[0b0010_0000, 1, 2]), [1, 0x82]);
    }

    #[test]
    fn the_request_is_a_well_formed_empty_message() {
        let p = parse(&REQUEST).expect("a dump message");
        assert!(p.ok && p.payload.is_empty() && p.kind == 0x6F);
    }
}
