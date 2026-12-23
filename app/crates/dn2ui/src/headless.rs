// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--dump-kit`, `--dump-pages`, `--listen N`, `--probe-write`: the live checks without a window; `--diff-kit` and
//! `--pages-from`: the same views of saved kits, with no connection.

use crate::link::{self, Want};
use crate::model::Model;
use crate::pages::{dump, track_pages};
use crate::probe;
use obclient::kit::{SOUND_BASE, SOUND_LEN};
use obclient::layout;
use obclient::{Event, Transport};
use std::time::{Duration, Instant};

/// Connect (A or B, `link::open` says which) and read the kit.
pub(crate) fn connect_with(want: Want) -> Result<(Box<dyn Transport>, Model), String> {
    let mut t = link::open(want)?;
    println!("connected: {}", t.describe());
    let at = Instant::now();
    match t.read_kit() {
        Ok(kit) => {
            println!("kit read in {:.1} ms", link::ms(at.elapsed()));
            let mut model = Model::new(kit);
            resolve_wide(&mut model);
            Ok((t, model))
        }
        Err(e) => {
            t.close();
            Err(format!("kit read failed after {:.1} ms: {e}", link::ms(at.elapsed())))
        }
    }
}

pub(crate) fn connect() -> Result<(Box<dyn Transport>, Model), String> {
    connect_with(Want::Auto)
}

/// A kit with sounds on lamps' wide machines (stored byte 0x80..0xFE): read the lamps (LAMPS STATUS) and those sounds'
/// records (GET) over MIDI, read-only, as the window does, so the commands see the machine and its knobs. Nothing is
/// asked when no sound is wide; a failure is printed and the sounds stay unknown.
fn resolve_wide(model: &mut Model) {
    let wide: Vec<u8> = (0..model.kit.sounds.len() as u8).filter(|t| obclient::wishes::is_wide_byte(model.kit.sounds[*t as usize].machine_type)).collect();
    if wide.is_empty() {
        return;
    }
    let got = (|| -> Result<(), String> {
        let mut l = wishmidi::WishesLink::open().map_err(|e| e.to_string())?;
        let mut seq = wishmidi::Seq::new();
        let lamps = wishmidi::lamps::read(&mut l, &mut seq).map_err(|e| e.to_string())?.ok_or("the DN2 tells no lamps")?;
        model.set_lamps(lamps);
        for t in &wide {
            let Some(link) = model.wishes_link(*t) else { continue };
            let rec = wishmidi::link::fetch_record(&mut l, &mut seq, &link).map_err(|e| e.to_string())?;
            model.wishes.on_result(&link, Ok(wishmidi::record::decode(link, &rec)), Instant::now());
        }
        Ok(())
    })();
    match got {
        Ok(()) => wide.iter().for_each(|t| println!("T{} wide sound: type {}", t + 1, model.machine_type(*t).unwrap_or(0))),
        Err(e) => println!("wide sounds {:?} stay unknown: {e}", wide.iter().map(|t| t + 1).collect::<Vec<_>>()),
    }
}

/// `--dump-kit` (A or B) / `--usb-dump-kit` (B only, PASS/FAIL).
pub fn dump_kit(want: Want) -> Result<(), String> {
    let r = connect_with(want);
    if want == Want::Usb {
        match &r {
            Ok((_, m)) => println!("PASS usb kit read: \"{}\", {} tracks", m.kit.name, m.kit.sounds.len()),
            Err(e) => println!("FAIL usb kit read: {e}"),
        }
    }
    let (mut t, model) = r?;
    print_kit(&model);
    t.close();
    report_closed();
    Ok(())
}

pub fn print_kit(model: &Model) {
    println!("kit \"{}\"", model.kit.name);
    for tr in 0..model.kit.sounds.len() as u8 {
        let s = &model.kit.sounds[tr as usize];
        let v = model.track_view(tr);
        let var = v.variant.map(|x| format!(" [{x}]")).unwrap_or_default();
        let link = s.wishes_link().map(|l| format!("  [wishes record {:08x}{:08x}, {} B]", l.h0, l.h1, l.len)).unwrap_or_default();
        println!("T{:<2} type {:>3}  {:<18} {}{}{}", tr + 1, s.machine_type, v.machine_name, s.name, var, link);
        if !v.rows.is_empty() {
            let cells: Vec<String> = v
                .rows
                .iter()
                .map(|r| match r.value {
                    Some(x) => format!("{}={}", r.param.short, x >> 8),
                    None => format!("{}=—", r.param.short),
                })
                .collect();
            println!("      {}", cells.join(" "));
        }
    }
}

/// `--poke TRACK ID DELTA`: one live write and its exact restore. Reads the parameter's current value (live
/// if the DN2 sends one first, else the kit's), sends value + DELTA steps, holds 4 s (time to look at the DN2),
/// sends the exact old u16 back, listens 2 s, closes. TRACK is 1-based, ID hex (0x0102) or decimal.
pub fn poke(track: u8, id: u16, delta: i16) -> Result<(), String> {
    let (mut t, mut model) = connect()?;
    let rx = match t.subscribe() {
        Ok(rx) => rx,
        Err(e) => {
            t.close();
            return Err(e.to_string());
        }
    };
    let tr = track - 1;
    let view = model.track_view(tr);
    let Some(row) = view.rows.iter().find(|r| r.param.id == id) else {
        t.close();
        return Err(format!("id {id:#06x} is not a SYN parameter of T{track} ({})", view.machine_name));
    };
    let label = format!("{} ({})", row.param.short, row.param.name);
    let Some(old) = row.value else {
        t.close();
        return Err(format!("no known value for {label}: nothing written"));
    };
    let new_hi = ((old >> 8) as i16 + delta).clamp(0, 127) as u16;
    let new = new_hi << 8;
    println!("T{track} {label} id {id:#06x}: {} (raw {old:#06x}) -> {new_hi}", old >> 8);
    let result = (|| -> Result<(), String> {
        obclient::send::write(t.as_ref(), tr, id, new).map_err(|e| e.to_string())?;
        drain(&rx, &mut model, 4.0, "after write");
        obclient::send::write(t.as_ref(), tr, id, old).map_err(|e| e.to_string())?;
        println!("restored raw {old:#06x}");
        drain(&rx, &mut model, 2.0, "after restore");
        Ok(())
    })();
    t.close();
    report_closed();
    result
}

/// `--set TRACK ID 0xRAW`: one absolute write, then close (for write -> read-back checks).
pub fn set_raw(track: u8, id: u16, raw: u16) -> Result<(), String> {
    let (mut t, _model) = connect()?;
    let r = obclient::send::write(t.as_ref(), track - 1, id, raw).map_err(|e| e.to_string());
    std::thread::sleep(Duration::from_millis(300));
    t.close();
    println!("T{track} id {id:#06x} <- raw {raw:#06x}; closed");
    r
}

/// `--comp-route 0xMASK`: the master compressor's routing (`obclient::comproute`). Prints the kit's mask, writes
/// MASK (bits 0-15 T1-T16, 16 IN L, 17 IN R, 18 FX), reads the kit again after 1 s and prints what it holds; no
/// argument only reads. The live kit only: nothing is saved.
pub fn comp_route(mask: Option<u32>) -> Result<(), String> {
    let (mut t, model) = connect()?;
    let before = obclient::comproute::read(&model.kit.raw);
    println!("kit \"{}\": compressor routing {}", model.kit.name, fmt_mask(before));
    let Some(mask) = mask else {
        t.close();
        return Ok(());
    };
    let result = (|| -> Result<(), String> {
        obclient::send::write_comp_route(t.as_ref(), mask).map_err(|e| e.to_string())?;
        println!("sent {mask:#010x}");
        std::thread::sleep(Duration::from_secs(1));
        let kit = t.read_kit().map_err(|e| e.to_string())?;
        let after = obclient::comproute::read(&kit.raw);
        println!("kit read again: {}", fmt_mask(after));
        if after == Some(mask) { Ok(()) } else { Err(format!("the kit holds {} after writing {mask:#010x}", fmt_mask(after))) }
    })();
    t.close();
    result
}

fn fmt_mask(m: Option<u32>) -> String {
    m.map_or_else(|| "unknown (kit too short)".to_string(), |m| format!("{m:#010x}"))
}

fn drain(rx: &std::sync::mpsc::Receiver<Event>, model: &mut Model, seconds: f64, what: &str) {
    let start = Instant::now();
    while start.elapsed().as_secs_f64() < seconds {
        if let Ok(ev) = rx.recv_timeout(Duration::from_millis(100)) {
            if let Event::Param(c) = &ev {
                println!("  {what}: T{} {} id {:#06x} = {} (raw {:#06x})", c.track + 1, model.param_label(c.track, c.id), c.id, c.value >> 8, c.value);
            }
            model.apply(&ev);
        }
    }
}

/// `--listen N` (A or B) / `--usb-listen N` (B only: PASS when at least one knob change arrives).
pub fn listen(seconds: f64, want: Want) -> Result<(), String> {
    let r = connect_with(want);
    if let (Want::Usb, Err(e)) = (want, &r) {
        println!("FAIL usb listen: {e}");
    }
    let (mut t, mut model) = r?;
    println!("kit \"{}\"; listening {seconds} s", model.kit.name);
    let rx = match t.subscribe() {
        Ok(rx) => rx,
        Err(e) => {
            t.close();
            return Err(e.to_string());
        }
    };
    let start = Instant::now();
    let (mut n, mut knobs, mut closed) = (0u32, 0u32, None::<String>);
    while start.elapsed().as_secs_f64() < seconds {
        match rx.recv_timeout(Duration::from_millis(100)) {
            Ok(ev) => {
                let at = start.elapsed().as_secs_f64();
                if let Event::Param(_) = &ev {
                    knobs += 1;
                }
                if let Event::Closed(why) = &ev {
                    closed = Some(why.clone());
                }
                match &ev {
                    Event::Param(c) => println!(
                        "{at:6.2}  T{} {} id {:#06x} = {} (raw {:#06x})",
                        c.track + 1,
                        model.param_label(c.track, c.id),
                        c.id,
                        c.value >> 8,
                        c.value
                    ),
                    Event::ActiveTrack(a) => println!("{at:6.2}  active track T{}", a + 1),
                    Event::SeqMute { track, muted } => println!("{at:6.2}  T{} sequencer mute {}", track + 1, if *muted { "on" } else { "off" }),
                    Event::Kit(_) => println!("{at:6.2}  kit read again"),
                    Event::Closed(why) => {
                        println!("{at:6.2}  link closed: {why}");
                        break;
                    }
                }
                n += 1;
                model.apply(&ev);
            }
            Err(std::sync::mpsc::RecvTimeoutError::Timeout) => {}
            Err(std::sync::mpsc::RecvTimeoutError::Disconnected) => break,
        }
    }
    println!("{n} events");
    t.close();
    report_closed();
    if want == Want::Usb {
        match (&closed, knobs) {
            (Some(why), _) => println!("FAIL usb listen: the link closed: {why}"),
            (None, 0) => println!("FAIL usb listen: no knob change in {seconds} s (was a knob turned on the DN2?)"),
            (None, k) => println!("PASS usb listen: {k} knob change(s), {n} events in {seconds} s"),
        }
    }
    Ok(())
}

/// `--dump-pages T`: every page of the track, as the window would show it.
pub fn dump_pages(track: u8) -> Result<(), String> {
    let (mut t, model) = connect()?;
    print_pages(&model, track);
    t.close();
    report_closed();
    Ok(())
}

fn print_pages(model: &Model, track: u8) {
    let tr = track - 1;
    println!("T{track} \"{}\"  {} (type {})", model.sound_name(tr), model.machine_name(tr), model.machine_type(tr).map(|x| x.to_string()).unwrap_or_default());
    print!("{}", dump(&track_pages(model, tr)));
}

/// The record offset where the kit should hold `id` for this track, if the tables know it.
fn expected_cell(model: &Model, tr: u8, id: u16) -> Option<usize> {
    if let Some(r) = model.track_view(tr).rows.iter().find(|r| r.param.id == id) {
        return layout::machine_cell(r.param.slot);
    }
    layout::common_cell(id)
}

fn param_max(model: &Model, tr: u8, id: u16) -> f32 {
    let m = model.track_view(tr).rows.iter().find(|r| r.param.id == id).map(|r| r.param.max);
    m.or_else(|| model.catalog().common(id).map(|p| p.max)).unwrap_or(127.0)
}

struct Live<'a>(&'a mut dyn Transport);

impl probe::Dn2 for Live<'_> {
    fn read_kit(&mut self) -> Result<Vec<u8>, String> {
        self.0.read_kit().map(|k| k.raw).map_err(|e| e.to_string())
    }
    fn write(&mut self, track: u8, id: u16, raw: u16) -> Result<(), String> {
        obclient::send::write(&*self.0, track, id, raw).map_err(|e| e.to_string())
    }
    fn settle(&mut self) {
        std::thread::sleep(Duration::from_millis(500));
    }
}

/// Where the probe saves the whole kit before its write: `capture/probe-backup/` under the working directory.
fn backup(kit: &[u8], track: u8, id: u16) -> Result<String, String> {
    let dir = std::path::Path::new("capture/probe-backup");
    std::fs::create_dir_all(dir).map_err(|e| format!("no write: cannot make {}: {e}", dir.display()))?;
    let secs = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
    let path = dir.join(format!("T{track}-{id:04x}-{secs}.kit"));
    std::fs::write(&path, kit).map_err(|e| format!("no write: cannot save the kit to {}: {e}", path.display()))?;
    Ok(std::fs::canonicalize(&path).unwrap_or(path).display().to_string())
}

/// `--probe-write T ID [DELTA]`: ONE write and its restore on one connection (`probe.rs` says how it is guarded).
/// `--usb-probe-write`: the same over the USB transport only, with a PASS/FAIL line.
pub fn probe_write(track: u8, id: u16, delta: i16, want: Want) -> Result<(), String> {
    let r = connect_with(want);
    if let (Want::Usb, Err(e)) = (want, &r) {
        println!("FAIL usb probe-write: {e} (nothing written)");
    }
    let (mut t, model) = r?;
    let tr = track - 1;
    let result = backup(&model.kit.raw, track, id).and_then(|path| {
        println!("saved the whole kit before any write: {path}");
        let plan = probe::Plan { track: tr, id, expected: expected_cell(&model, tr, id), delta, max: param_max(&model, tr, id).min(127.0) as u8 };
        probe::run(&mut Live(t.as_mut()), &model.kit.raw, &plan, &mut |l| println!("{l}"))
    });
    t.close();
    report_closed();
    if let Err(e) = &result {
        println!("{e}");
    }
    if want == Want::Usb {
        match &result {
            Ok(()) => println!("PASS usb probe-write: T{track} id {id:#06x} took the value and the record is back to the saved one"),
            Err(e) => println!("FAIL usb probe-write: {e}"),
        }
    }
    result
}

/// `--diff-kit A B`: two saved kits (`--save-kit`), every differing cell per track, named (no connection).
pub fn diff_kit(a: &str, b: &str) -> Result<(), String> {
    let ka = std::fs::read(a).map_err(|e| format!("{a}: {e}"))?;
    let kb = std::fs::read(b).map_err(|e| format!("{b}: {e}"))?;
    for tr in 0..16u8 {
        for d in probe::record_diffs(&ka, &kb, tr) {
            println!("T{:<2} rec+{:<3} {:<24} {:#06x} -> {:#06x}", tr + 1, d.at, layout::describe_cell(d.at), d.saved, d.now);
        }
    }
    let rest: Vec<usize> = (0..ka.len().min(kb.len())).filter(|o| !(SOUND_BASE..SOUND_BASE + 16 * SOUND_LEN).contains(o) && ka[*o] != kb[*o]).collect();
    println!("outside the 16 sound records: {} byte(s) differ {:?}", rest.len(), rest);
    Ok(())
}

/// `--pages-from FILE T`: the pages of track T from a saved kit (no connection).
pub fn pages_from(path: &str, track: u8) -> Result<(), String> {
    let raw = std::fs::read(path).map_err(|e| format!("{path}: {e}"))?;
    let model = Model::new(obclient::Kit::parse(&raw).map_err(|e| e.to_string())?);
    print_pages(&model, track);
    Ok(())
}

/// `--save-kit PATH`: the raw decompressed kit object to a file (for offline comparison).
pub fn save_kit(path: &str) -> Result<(), String> {
    let (mut t, model) = connect()?;
    let r = std::fs::write(path, &model.kit.raw).map_err(|e| e.to_string());
    t.close();
    println!("saved {} bytes to {path}; closed", model.kit.raw.len());
    r
}

/// After `close()`: say so, with the USB message counters when the link was B.
fn report_closed() {
    println!("closed");
    if let Some(l) = link::usb_stats_line() {
        println!("{l}");
    }
}
