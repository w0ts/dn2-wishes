// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--usb-keeper SECONDS`: the app's own USB-mode keeper (the same MIDI worker the window runs), without a window.
//! Switches the DN2 to OVERBRIDGE if it is in another mode, holds it for SECONDS, then quits as the window does
//! (SWITCH BACK when the keeper switched). Prints every change of the keeper's state line.

use crate::midi::{Cmd, Evt, Midi};
use std::time::{Duration, Instant};

pub fn run(args: &[String]) -> Result<(), String> {
    let secs: u64 = args.get(1).and_then(|s| s.parse().ok()).filter(|s| (1..=600).contains(s)).ok_or("--usb-keeper SECONDS (1-600)")?;
    let t0 = Instant::now();
    let stamp = |t0: Instant| format!("[{:6.1}s]", t0.elapsed().as_secs_f32());
    let midi = Midi::start(egui::Context::default());
    midi.send(Cmd::Keeper(true));
    let mut last = String::new();
    let drain = |midi: &Midi, last: &mut String| {
        while let Ok(e) = midi.rx.try_recv() {
            if let Evt::Keeper(m) = e {
                if m != *last {
                    println!("{} {m}", stamp(t0));
                    *last = m;
                }
            }
        }
    };
    while t0.elapsed() < Duration::from_secs(secs) {
        std::thread::sleep(Duration::from_millis(200));
        drain(&midi, &mut last);
    }
    println!("{} quitting (as the window does on close)", stamp(t0));
    drop(midi);
    println!("{} quit done", stamp(t0));
    Ok(())
}
