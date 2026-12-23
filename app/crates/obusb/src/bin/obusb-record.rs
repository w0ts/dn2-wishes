// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Research aid: record the DN2's 42 Overbridge channels over direct USB (interfaces 1-2) for N seconds into a raw
//! file: f32 little-endian, 42 channels interleaved in `IN_CHANNEL_NAMES` order, 48 kHz. Reads only; the OUT side
//! sends silence as the monitor does. A FILE ending in `.wav` gets channels 1-2 only (MAIN L/R) as a 32-bit float
//! stereo WAV. An existing FILE is refused. Usage: obusb-record SECONDS FILE

use obusb::audio::{IN_CHANNELS, IN_CHANNEL_NAMES, SAMPLE_RATE};
use obusb::{AudioOptions, AudioPipe, AudioStats};
use std::io::Write;
use std::sync::{Arc, Mutex};
use std::time::Duration;

/// A stereo 32-bit float WAV of the first two channels of `b` (IN_CHANNELS interleaved).
fn main_wav(b: &[f32]) -> Vec<u8> {
    const CH: u16 = 2;
    const BYTES: u16 = 4;
    let rate = SAMPLE_RATE as u32;
    let data: Vec<u8> = b.chunks_exact(IN_CHANNELS).flat_map(|f| [f[0], f[1]]).flat_map(f32::to_le_bytes).collect();
    let len = data.len() as u32;
    let mut w = Vec::with_capacity(44 + data.len());
    w.extend_from_slice(b"RIFF");
    w.extend_from_slice(&(36 + len).to_le_bytes());
    w.extend_from_slice(b"WAVEfmt ");
    w.extend_from_slice(&16u32.to_le_bytes());
    w.extend_from_slice(&3u16.to_le_bytes()); // IEEE float
    w.extend_from_slice(&CH.to_le_bytes());
    w.extend_from_slice(&rate.to_le_bytes());
    w.extend_from_slice(&(rate * u32::from(CH * BYTES)).to_le_bytes());
    w.extend_from_slice(&(CH * BYTES).to_le_bytes());
    w.extend_from_slice(&(BYTES * 8).to_le_bytes());
    w.extend_from_slice(b"data");
    w.extend_from_slice(&len.to_le_bytes());
    w.extend_from_slice(&data);
    w
}

fn main() {
    if let Err(e) = run() {
        eprintln!("error: {e}");
        std::process::exit(1);
    }
}

fn run() -> Result<(), String> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let secs: f64 = args.first().and_then(|s| s.parse().ok()).filter(|s| *s > 0.0 && *s <= 60.0).ok_or("obusb-record SECONDS(<=60) FILE")?;
    let path = args.get(1).ok_or("obusb-record SECONDS FILE")?.clone();
    if std::path::Path::new(&path).exists() {
        return Err(format!("{path} exists: pick another name"));
    }
    let want = (secs * SAMPLE_RATE) as usize * IN_CHANNELS;
    let buf = Arc::new(Mutex::new(Vec::<f32>::with_capacity(want)));
    let sink_buf = buf.clone();
    let sink = move |s: &[f32], n: usize| {
        // a research tool: a short lock on the pipe thread, the vector is preallocated (no growth until full)
        if let Ok(mut b) = sink_buf.lock() {
            let room = b.capacity() - b.len();
            let take = (n * IN_CHANNELS).min(room);
            b.extend_from_slice(&s[..take]);
        }
    };
    let mut pipe = AudioPipe::start(AudioOptions::default(), Arc::new(AudioStats::default()), sink, &mut |l| println!("usb: {l}"))?;
    let end = std::time::Instant::now() + Duration::from_secs_f64(secs + 5.0);
    loop {
        std::thread::sleep(Duration::from_millis(100));
        let full = buf.lock().map(|b| b.len() >= want).unwrap_or(true);
        if full || std::time::Instant::now() > end || !pipe.is_running() {
            break;
        }
    }
    pipe.stop();
    let b = buf.lock().map_err(|_| "buffer lock poisoned".to_string())?;
    let frames = b.len() / IN_CHANNELS;
    let mut f = std::fs::File::create(&path).map_err(|e| format!("{path}: {e}"))?;
    let wav = path.to_lowercase().ends_with(".wav");
    let bytes: Vec<u8> = if wav { main_wav(&b) } else { b.iter().flat_map(|x| x.to_le_bytes()).collect() };
    f.write_all(&bytes).map_err(|e| format!("{path}: {e}"))?;
    println!("{frames} frames ({:.2} s) x {} ch -> {path}", frames as f64 / SAMPLE_RATE, if wav { 2 } else { IN_CHANNELS });
    for c in 0..IN_CHANNELS {
        let peak = (0..frames).map(|k| b[k * IN_CHANNELS + c].abs()).fold(0.0f32, f32::max);
        if peak > 0.0 {
            println!("  {:>10}  peak {:7.1} dBFS", IN_CHANNEL_NAMES[c], 20.0 * peak.log10());
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_wav_holds_main_left_and_right_only() {
        let two_frames: Vec<f32> = (0..2 * IN_CHANNELS).map(|i| i as f32).collect();
        let w = main_wav(&two_frames);
        assert_eq!((&w[..4], &w[8..12], w.len()), (&b"RIFF"[..], &b"WAVE"[..], 44 + 16));
        let got: Vec<f32> = w[44..].chunks_exact(4).map(|c| f32::from_le_bytes([c[0], c[1], c[2], c[3]])).collect();
        assert_eq!(got, [0.0, 1.0, IN_CHANNELS as f32, IN_CHANNELS as f32 + 1.0]);
        assert!(IN_CHANNEL_NAMES[0].to_lowercase().contains("main") && IN_CHANNEL_NAMES[1].to_lowercase().contains("main"));
    }
}
