// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Watch the Overbridge Engine's shared audio block while another client (Elektron's own plugin) is attached: every new
//! block's header and its extra bytes, both ways, as hex lines. Reads the file only: never attaches, never answers.
//!
//!     cargo run --release -p dn2d --example engine_peek -- SECONDS OUT.txt [FILE]
//!
//! FILE: the block's file; without it the newest file of the right size in the Engine's folder (Windows
//! `%TEMP%\Overbridge_Engine`, macOS `/tmp/boost_interprocess`, design/windows.md). Used to read Elektron's MIDI and
//! transport format (design/windows.md, "Host sync through the Engine").

use dn2d::engine_audio::{folder, peek_extra, FILE_LEN};
use std::fs::File;
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::PathBuf;
use std::time::{Duration, Instant};

fn newest() -> Result<PathBuf, String> {
    let dir = folder();
    let files = std::fs::read_dir(&dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    files
        .filter_map(Result::ok)
        .filter_map(|e| Some((e.metadata().ok()?, e.path())))
        .filter(|(m, _)| m.len() as usize >= FILE_LEN)
        .max_by_key(|(m, _)| m.modified().ok())
        .map(|(_, p)| p)
        .ok_or_else(|| format!("{}: no block file", dir.display()))
}

fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}

/// The bytes up to the last non-zero one.
fn trimmed(b: &[u8]) -> &[u8] {
    &b[..b.iter().rposition(|x| *x != 0).map_or(0, |n| n + 1)]
}

fn main() -> Result<(), String> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let seconds: f64 = args.first().and_then(|s| s.parse().ok()).ok_or("usage: engine_peek SECONDS OUT.txt [FILE]")?;
    let out = args.get(1).ok_or("usage: engine_peek SECONDS OUT.txt [FILE]")?;
    let path = match args.get(2) {
        Some(p) => PathBuf::from(p),
        None => newest()?,
    };
    let mut f = File::open(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut w = std::io::BufWriter::new(File::create(out).map_err(|e| format!("{out}: {e}"))?);
    writeln!(w, "# {}", path.display()).map_err(|e| e.to_string())?;
    let mut block = vec![0u8; FILE_LEN];
    let (t0, until) = (Instant::now(), Instant::now() + Duration::from_secs_f64(seconds));
    let (mut last, mut seen, mut missed) = (None::<u32>, 0u64, 0u64);
    while Instant::now() < until {
        f.seek(SeekFrom::Start(0)).and_then(|_| f.read_exact(&mut block)).map_err(|e| e.to_string())?;
        let h = dn2d::engine_audio::head(&block);
        if last == Some(h.counter) {
            std::thread::sleep(Duration::from_micros(200));
            continue;
        }
        if let Some(l) = last {
            missed += u64::from(h.counter.wrapping_sub(l).saturating_sub(1));
        }
        last = Some(h.counter);
        seen += 1;
        let (to, from) = peek_extra(&block);
        let line = format!(
            "{:.3} {} f{} att{} to{}:{} from{}:{}",
            t0.elapsed().as_secs_f64() * 1000.0,
            h.counter,
            h.frames,
            block[dn2d::engine_audio::ATTACHED],
            to.len(),
            hex(trimmed(to)),
            from.len(),
            hex(trimmed(from))
        );
        writeln!(w, "{line}").map_err(|e| e.to_string())?;
    }
    println!("{seen} blocks seen, {missed} missed, written to {out}");
    Ok(())
}
