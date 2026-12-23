// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The app against a simulated DN2 that holds a kit, takes the Overbridge writes and gives a new machine its defaults.

use super::*;
use crate::host::Host;
use crate::record::Rec;
use crate::settings::Settings;
use obclient::kit::{SOUND_BASE, SOUND_LEN, TYPE_OFFSET};
use obclient::send::{Checked, CLASS_KIT_FX, CLASS_TRACK_LEVEL};
use obclient::{header, layout, Catalog, Event, Kit, Transport};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::time::Duration;

const RAW: &[u8] = include_bytes!("../../../../testdata/kit_probe.raw");
/// What every value of a new machine is.
const DEFAULT: u16 = 0x2a00;

#[derive(Clone)]
struct Sim {
    raw: Arc<Mutex<Vec<u8>>>,
    tx: Sender<Event>,
    /// Takes no sound header.
    deaf: bool,
}

impl Sim {
    fn kit(&self) -> Kit {
        Kit::parse(&self.raw.lock().unwrap()).unwrap()
    }

    fn put(&self, at: usize, value: u16) {
        self.raw.lock().unwrap()[at..at + 2].copy_from_slice(&value.to_be_bytes());
    }

    fn record(&self, t: usize) -> Vec<u8> {
        self.kit().sounds[t].raw().to_vec()
    }
}

impl Transport for Sim {
    fn connect(&mut self) -> obclient::Result<()> {
        Ok(())
    }
    fn read_kit(&mut self) -> obclient::Result<Kit> {
        Ok(self.kit())
    }
    fn request_kit(&self) -> obclient::Result<()> {
        self.tx.send(Event::Kit(Box::new(self.kit()))).unwrap();
        Ok(())
    }
    fn subscribe(&mut self) -> obclient::Result<Receiver<Event>> {
        Ok(channel().1)
    }
    fn set_parameter(&self, track: u8, id: u16, value: u16) -> obclient::Result<()> {
        let ty = self.kit().sounds[track as usize].machine_type;
        let own = crate::restore::machine_cells(Catalog::embedded(), ty).into_iter().find(|(i, _)| *i == id).map(|(_, c)| c);
        let cell = own.or_else(|| layout::common_cell(id)).unwrap_or_else(|| panic!("id {id:#x} has no cell on machine {ty}"));
        let value = if layout::LFO_DEST.contains(&id) { u16::from(layout::cell_number_of_slot((value >> 8) as u8)) << 8 } else { value };
        self.put(SOUND_BASE + SOUND_LEN * track as usize + cell, value);
        Ok(())
    }
    fn send_checked(&self, m: &Checked) -> obclient::Result<()> {
        let b = m.bytes();
        let p = |n: usize| b[b.len() - n..].to_vec();
        match m.class() {
            CLASS_SOUND_HEADER if self.deaf => {}
            CLASS_SOUND_HEADER => {
                let h = p(header::HEADER_LEN);
                let t = h[1] as usize;
                let rec = header::apply(&self.record(t), &h);
                self.raw.lock().unwrap()[SOUND_BASE + SOUND_LEN * t..][..SOUND_LEN].copy_from_slice(&rec);
                let cells = (layout::MACHINE_SLOT_FIRST..=layout::MACHINE_SLOT_LAST).filter_map(layout::machine_cell);
                cells.for_each(|c| self.put(SOUND_BASE + SOUND_LEN * t + c, DEFAULT));
            }
            c => {
                let p = p(6);
                let (id, v) = (u16::from_be_bytes([p[2], p[3]]), u16::from_be_bytes([p[4], p[5]]));
                let at = match c {
                    CLASS_KIT_FX => obclient::send::kit_fx_cell(id),
                    CLASS_TRACK_LEVEL => obclient::send::track_level_cell(p[1]),
                    _ => None,
                };
                self.put(at.unwrap(), v);
            }
        }
        Ok(())
    }
    fn close(&mut self) {}
    fn describe(&self) -> String {
        "simulated".into()
    }
}

fn app(deaf: bool) -> (App, Sim) {
    let (tx, rx) = channel();
    let sim = Sim { raw: Arc::new(Mutex::new(RAW.to_vec())), tx, deaf };
    let a = App::over(egui::Context::default(), sim.kit(), Box::new(sim.clone()), rx, Settings::default(), Host::Window);
    (a, sim)
}

fn frames(a: &mut App, until: impl Fn(&App) -> bool) {
    let end = Instant::now() + Duration::from_secs(8);
    while !until(a) {
        assert!(Instant::now() < end, "it never ended: {}", a.note);
        a.poll();
        a.flush();
        a.undo_tick(Instant::now());
        std::thread::sleep(Duration::from_millis(2));
    }
}

fn idle(a: &App) -> bool {
    a.pending.is_empty() && a.restore.is_none() && a.restores.is_empty() && a.machine_job.is_none()
}

/// A knob turned to `v` in one gesture.
fn turn(a: &mut App, t: u8, id: u16, v: u16) {
    let Link::Up(c) = &mut a.link else { panic!() };
    a.past.lock().unwrap().history.pressed();
    Rec::new(&a.ctx, &a.past, Instant::now()).param(&c.model, t, id, v);
    c.model.set_local(t, id, v);
    a.pending.insert(Model::key(t, id), v);
    a.last_flush = Instant::now() - Duration::from_secs(1);
    frames(a, idle);
}

fn press(a: &mut App, undo: bool) {
    a.ask(undo);
    frames(a, idle);
}

#[test]
fn a_machine_comes_back_with_its_values_and_redo_changes_it_again() {
    let (mut a, sim) = app(false);
    let before = sim.record(2);
    let other = [before[TYPE_OFFSET] ^ 1, 0][usize::from(before[TYPE_OFFSET] ^ 1 > 8)];
    a.pick_machine(2, other);
    frames(&mut a, idle);
    assert_eq!(sim.record(2)[TYPE_OFFSET], other);
    assert_ne!(sim.record(2), before);
    press(&mut a, true);
    let named: Vec<usize> = crate::restore::plan(&Kit::parse(RAW).unwrap(), 2, false).unwrap().writes.iter().map(|w| w.cell).collect();
    let now = sim.record(2);
    assert_eq!(now[TYPE_OFFSET], before[TYPE_OFFSET]);
    for c in &named {
        assert_eq!(now[*c..c + 2], before[*c..c + 2], "cell {c}");
    }
    assert!(named.len() > 40 && a.note.starts_with("Undo: T3 ") && !a.note.contains("but not"), "{} cells, {}", named.len(), a.note);
    press(&mut a, false);
    assert_eq!(sim.record(2)[TYPE_OFFSET], other);
    press(&mut a, true);
    assert_eq!(sim.record(2)[TYPE_OFFSET], before[TYPE_OFFSET]);
}

#[test]
fn knobs_go_back_with_their_fine_byte_the_kits_too() {
    let (mut a, sim) = app(false);
    let start = sim.kit();
    let (speed, fx) = (0x4f, 0x83);
    let cell = layout::common_cell(speed).unwrap();
    turn(&mut a, 1, speed, 0x1100);
    turn(&mut a, 1, speed, 0x2200);
    turn(&mut a, 0, fx, 0x1300);
    turn(&mut a, 4, obclient::send::ID_TRACK_LEVEL, 0x1400);
    assert_eq!(sim.kit().cell_word(1, cell), Some(0x2200));
    press(&mut a, true);
    press(&mut a, true);
    assert_eq!(sim.kit().raw[..SOUND_BASE], start.raw[..SOUND_BASE], "the track level");
    press(&mut a, true);
    assert_eq!(sim.kit().cell_word(1, cell), Some(0x1100));
    press(&mut a, true);
    assert_eq!(sim.kit().raw, start.raw);
    press(&mut a, true);
    assert_eq!(sim.kit().raw, start.raw, "nothing left to undo");
    (0..4).for_each(|_| press(&mut a, false));
    assert_eq!(sim.kit().cell_word(1, cell), Some(0x2200));
}

#[test]
fn an_lfo_destination_goes_back_to_the_one_it_was() {
    let (mut a, sim) = app(false);
    let cell = layout::common_cell(0x52).unwrap();
    turn(&mut a, 1, 0x52, 67 << 8);
    let Link::Up(c) = &mut a.link else { panic!() };
    c.model = Model::new(sim.kit()); // only the kit knows it now
    assert_eq!((sim.kit().cell_word(1, cell), c.model.current(1, 0x52)), (Some(74 << 8), Some(67 << 8)));
    turn(&mut a, 1, 0x52, 40 << 8);
    assert_eq!(sim.kit().cell_word(1, cell), Some(48 << 8));
    press(&mut a, true);
    assert_eq!(sim.kit().cell_word(1, cell), Some(74 << 8));
}

#[test]
fn another_sound_on_the_track_is_left_alone() {
    let (mut a, sim) = app(false);
    turn(&mut a, 1, 0x4f, 0x1100);
    sim.raw.lock().unwrap()[SOUND_BASE + SOUND_LEN + obclient::kit::NAME_OFFSET] ^= 1; // a preset loaded on the DN2
    sim.request_kit().unwrap();
    frames(&mut a, |a| a.past().history.next_undo().is_some());
    a.poll();
    a.undo_tick(Instant::now());
    let there = sim.kit().raw;
    press(&mut a, true);
    assert_eq!(sim.kit().raw, there);
    assert!(a.note.contains("another sound"), "{}", a.note);
    assert!(a.past().history.next_undo().is_none());
}

#[test]
fn a_machine_that_does_not_come_back_is_said() {
    let (mut a, _sim) = app(true);
    let step = {
        let Link::Up(c) = &a.link else { panic!() };
        let m = &c.model;
        let mut before = image(m, 2, None).unwrap();
        before.machine ^= 1;
        let now = m.machine_type(2).unwrap();
        Step::machine(2, who(m, 2), "T3 A to B".into(), before, now, Instant::now())
    };
    a.past().history.add(step, false);
    press(&mut a, true);
    assert_eq!(a.note, "Undo: T3 A to B, but not: the machine (the DN2 did not change it)");
}
