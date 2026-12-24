// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Launchpad's MIDI ports, opened with midir: what it sends comes to
//! the Launchpad thread as messages, what the thread sends goes to the
//! port for lights or the port for programmer-mode messages.

use std::sync::mpsc::Sender;

use midir::{Ignore, MidiInput, MidiInputConnection, MidiOutput, MidiOutputConnection};

use crate::lpx::Model;

use super::ports;
use super::worker::{Event, Opener, Pad, PadPort};

const CLIENT: &str = "Wishes Launchpad";
/// Held (locked) by the program that drives the Launchpad: the Wishes app
/// and Fades may run at once, the first one keeps it.
const LOCK_FILE: &str = "wishes-launchpad.lock";

/// The ports' names as the system lists them: outputs, then inputs.
fn listed() -> (Vec<String>, Vec<String>) {
    let outputs = MidiOutput::new(CLIENT).map_or_else(
        |_| Vec::new(),
        |m| {
            m.ports()
                .iter()
                .filter_map(|p| m.port_name(p).ok())
                .collect()
        },
    );
    let inputs = MidiInput::new(CLIENT).map_or_else(
        |_| Vec::new(),
        |m| {
            m.ports()
                .iter()
                .filter_map(|p| m.port_name(p).ok())
                .collect()
        },
    );
    (outputs, inputs)
}

/// Launchpads on the system's MIDI ports.
#[derive(Debug, Default)]
pub struct System;

impl Opener for System {
    fn open(
        &mut self,
        taken: &[String],
        events: &Sender<Event>,
    ) -> Option<(&'static Model, String, Box<dyn Pad>)> {
        open(taken, events)
    }

    fn still_there(&mut self, name: &str) -> bool {
        listed().0.iter().any(|n| n == name)
    }
}

/// A Launchpad found among the ports (none a controller of the person's
/// uses, `taken`), opened; its messages go to `events`.
fn open(
    taken: &[String],
    events: &Sender<Event>,
) -> Option<(&'static Model, String, Box<dyn Pad>)> {
    let (outputs, inputs) = listed();
    let found = ports::find(&outputs, &inputs, taken)?;
    let lock = lock()?;
    let lights = connect_out(&found.lights)?;
    let sysex = if found.sysex == found.lights {
        None
    } else {
        Some(connect_out(&found.sysex)?)
    };
    let inputs: Vec<_> = found
        .inputs
        .iter()
        .filter_map(|name| connect_in(name, events.clone()))
        .collect();
    if inputs.is_empty() {
        return None;
    }
    log::info!("Launchpad: {} on {}", found.model.label, found.lights);
    let pad = Opened {
        lights,
        sysex,
        _inputs: inputs,
        _lock: lock,
    };
    Some((found.model, found.lights, Box::new(pad)))
}

/// `None`: another program drives the Launchpad (or the file cannot be
/// made: said, and the Launchpad left alone).
fn lock() -> Option<std::fs::File> {
    let path = std::env::temp_dir().join(LOCK_FILE);
    let file = std::fs::File::create(&path)
        .map_err(|e| log::warn!("Launchpad: {}: {e}", path.display()))
        .ok()?;
    file.try_lock().ok()?;
    Some(file)
}

fn connect_out(name: &str) -> Option<MidiOutputConnection> {
    let out = MidiOutput::new(CLIENT).ok()?;
    let port = out
        .ports()
        .into_iter()
        .find(|p| out.port_name(p).is_ok_and(|n| n == name))?;
    out.connect(&port, "launchpad-out")
        .map_err(|e| log::warn!("Launchpad {name}: {e}"))
        .ok()
}

fn connect_in(name: &str, events: Sender<Event>) -> Option<MidiInputConnection<()>> {
    let mut input = MidiInput::new(CLIENT).ok()?;
    input.ignore(Ignore::TimeAndActiveSense);
    let port = input
        .ports()
        .into_iter()
        .find(|p| input.port_name(p).is_ok_and(|n| n == name))?;
    input
        .connect(
            &port,
            "launchpad-in",
            move |_, message, ()| drop(events.send(Event::Pad(message.to_vec()))),
            (),
        )
        .map_err(|e| log::warn!("Launchpad {name}: {e}"))
        .ok()
}

/// An open Launchpad.
struct Opened {
    lights: MidiOutputConnection,
    /// `None`: its programmer-mode messages go to the lights' port.
    sysex: Option<MidiOutputConnection>,
    _inputs: Vec<MidiInputConnection<()>>,
    _lock: std::fs::File,
}

impl std::fmt::Debug for Opened {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Opened").finish_non_exhaustive()
    }
}

impl Pad for Opened {
    fn send(&mut self, port: PadPort, bytes: &[u8]) -> bool {
        let out = match (port, &mut self.sysex) {
            (PadPort::Sysex, Some(sysex)) => sysex,
            _ => &mut self.lights,
        };
        out.send(bytes).is_ok()
    }
}
