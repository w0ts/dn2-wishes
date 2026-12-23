// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2's 42 channels from dn2d's ring, as dn2d gets them (USB or Elektron's Engine): peak and RMS of every channel over
//! a few seconds, to check the order and the levels with a pattern playing. Reads only.
//!
//!     cargo run --release -p dn2d --example ring_levels -- SECONDS
//!
//! dn2d is started on demand (`$DN2D_EXE`, else next to this program).

use dn2d::shm::CHANNELS;
use dn2d::{Client, ClientOptions, RingReader, Shm};
use std::time::{Duration, Instant};

fn main() -> Result<(), String> {
    let seconds: f64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).ok_or("usage: ring_levels SECONDS")?;
    let c = Client::connect(ClientOptions::new("ring_levels"))?;
    println!("DN2: {}", c.device().unwrap_or_else(|| "none".into()));
    let shm = Shm::open(&c.shm_name())?;
    c.set_audio(true)?;
    let mut r = RingReader::new(shm);
    let (mut peak, mut sum) = ([0f32; CHANNELS], [0f64; CHANNELS]);
    let mut frames = 0u64;
    let mut buf = vec![0f32; 4096 * CHANNELS];
    let until = Instant::now() + Duration::from_secs_f64(seconds);
    // past the start
    std::thread::sleep(Duration::from_millis(500));
    r.skip(r.available());
    while Instant::now() < until {
        let n = r.read_all(&mut buf, 4096);
        for f in buf[..n * CHANNELS].chunks_exact(CHANNELS) {
            for (ch, x) in f.iter().enumerate() {
                peak[ch] = peak[ch].max(x.abs());
                sum[ch] += f64::from(*x) * f64::from(*x);
            }
        }
        frames += n as u64;
        if n == 0 {
            std::thread::sleep(Duration::from_millis(5));
        }
    }
    let (on, err) = c.audio();
    let _ = c.set_audio(false);
    println!("{frames} frames in {seconds} s ({:.0}/s); audio {on}, error {err:?}", frames as f64 / seconds);
    let db = |x: f64| if x > 0.0 { 20.0 * x.log10() } else { -999.0 };
    for ch in 0..CHANNELS {
        let rms = (sum[ch] / frames.max(1) as f64).sqrt();
        println!("ch {:2}: peak {:7.1} dBFS, rms {:7.1} dBFS", ch + 1, db(f64::from(peak[ch])), db(rms));
    }
    Ok(())
}
