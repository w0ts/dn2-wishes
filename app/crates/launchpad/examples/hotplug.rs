// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Finds and drives a Launchpad with no DN2 there (its port sends nothing): prints what the thread does for 20 s.
//! A check of finding, a later plug-in and giving back: `cargo run -p launchpad --example hotplug`, and in another
//! terminal `... hotplug fake` (macOS): a made-up Launchpad X there for 6 s.

use launchpad::host::Facts;
use launchpad::run::{Launchpads, Line, Listener};
use std::sync::Arc;
use std::time::{Duration, Instant};

#[derive(Debug)]
struct Nobody;

impl Line for Nobody {
    fn send(&self, _: &[u8]) -> bool {
        false
    }
    fn listen(&self, to: Option<Listener>) {
        println!("{}", if to.is_some() { "a Launchpad is driven" } else { "the Launchpad is given back" });
    }
}

/// A virtual "LPX MIDI" that answers the mode messages as the X does, and counts what it is sent.
#[cfg(target_os = "macos")]
fn fake() -> Result<(), Box<dyn std::error::Error>> {
    use midir::os::unix::{VirtualInput, VirtualOutput};
    let mut source = midir::MidiOutput::new("fake")?.create_virtual("LPX MIDI")?;
    let (tx, rx) = std::sync::mpsc::channel::<Vec<u8>>();
    let mut input = midir::MidiInput::new("fake")?;
    input.ignore(midir::Ignore::None);
    let _input = input.create_virtual("LPX MIDI", move |_, m, ()| drop(tx.send(m.to_vec())), ())?;
    let (start, mut lights) = (Instant::now(), 0);
    while start.elapsed() < Duration::from_secs(6) {
        if let Ok(m) = rx.recv_timeout(Duration::from_millis(50)) {
            if m.first() == Some(&0xF0) {
                println!("fake: {m:02X?}");
                source.send(&m)?;
            } else {
                lights += 1;
            }
        }
    }
    println!("fake: {lights} lights, unplugged");
    Ok(())
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    #[cfg(target_os = "macos")]
    if std::env::args().nth(1).as_deref() == Some("fake") {
        return fake();
    }
    // as the app's MIDI worker: this thread has the first MIDI client and takes the setup's news
    println!("ports: {:?}", wishmidi::list_ports()?.0);
    let line: Arc<dyn Line> = Arc::new(Nobody);
    let mut pads = Launchpads::default().dn2_leads();
    let start = Instant::now();
    while start.elapsed() < Duration::from_secs(20) {
        wishmidi::platform::deliver_setup_changes();
        pads.tick(Some(Arc::clone(&line)), Facts::default(), &[]);
        std::thread::sleep(Duration::from_millis(100));
    }
    pads.quit();
    Ok(())
}
