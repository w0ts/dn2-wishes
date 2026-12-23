// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--wishes-ports`, `--wishes-hello`, `--wishes-get`, `--wishes-read TRACK`: dn2-wishes' own values over its SysEx
//! channel (`wishmidi`), without a window. Every request is HELLO or GET: read-only on the DN2 (`wishmidi::request`).

use crate::headless;
use obclient::Link;
use wishmidi::{link, record, Seq, WishesLink};

/// `--port NAME` anywhere in the arguments picks another MIDI port (a substring of its name).
fn port_arg(args: &[String]) -> Option<&str> {
    args.iter().position(|a| a == "--port").and_then(|i| args.get(i + 1)).map(String::as_str)
}

fn open(args: &[String]) -> Result<WishesLink, String> {
    crate::link::not_held_elsewhere("dn2app wishes command")?;
    let l = match port_arg(args) {
        Some(p) => WishesLink::open_named(p),
        None => WishesLink::open(),
    }
    .map_err(|e| e.to_string())?;
    println!("MIDI port: {}", l.port_name());
    Ok(l)
}

/// Enumeration only: nothing is opened or sent.
pub fn ports() -> Result<(), String> {
    let (outs, ins) = link::list_ports().map_err(|e| e.to_string())?;
    println!("MIDI outputs: {outs:?}\nMIDI inputs:  {ins:?}");
    Ok(())
}

/// HELLO (command 1): proves a dn2-wishes build answers on the port.
pub fn hello(args: &[String]) -> Result<(), String> {
    let mut l = open(args)?;
    let p = link::hello(&mut l, &mut Seq::new()).map_err(|e| e.to_string())?;
    println!("HELLO answered: link protocol {p}");
    Ok(())
}

/// `--wishes-lamps`: the machines the DN2's lamps gave it (command 84 op 0 and 3). Read-only.
pub fn lamps(args: &[String]) -> Result<(), String> {
    let types = wishmidi::lamps::read(&mut open(args)?, &mut Seq::new()).map_err(|e| e.to_string())?;
    let got = types.ok_or("this firmware does not tell about lamps")?;
    println!("no room for: machines {:?}, effects {:?}", got.full_machines, got.full_effects.iter().map(|t| crate::inserts::type_name(*t)).collect::<Vec<_>>());
    println!("{} machines from lamps", got.machines.len());
    got.machines.iter().for_each(|t| println!("{t:3}  {}", obclient::machines::dn2_name(*t).unwrap_or("?")));
    println!("{} wide machines (LAMPS STATUS op 4)", got.wide.len());
    let wide: Vec<obclient::catalog::WideMachine> = got.wide.iter().map(|w| obclient::catalog::WideMachine { ty: w.ty, owner: w.owner, machine: w.machine, name: w.name.clone() }).collect();
    let c = obclient::Catalog::with_wide(&wide);
    for w in &got.wide {
        let knobs = c.machine(w.ty).map_or(0, |m| m.params.len());
        println!("{:3}  {:<8} owner {:#06x} machine {:3}  {knobs} knobs in the app's tables", w.ty, w.name, w.owner, w.machine);
    }
    Ok(())
}

/// `--recall-status SECONDS`: what the DN2 tells about its last recall (command 90 op 3), each time it changes. Read-only.
pub fn recall_status(seconds: u64, args: &[String]) -> Result<(), String> {
    let (mut l, mut seq, t0) = (open(args)?, Seq::new(), std::time::Instant::now());
    let mut last = None;
    loop {
        let now = wishmidi::recall::recall_status(&mut l, &mut seq).map_err(|e| e.to_string())?;
        if last != Some(now) {
            println!("{:7.2} s  {now:?}", t0.elapsed().as_secs_f64());
            last = Some(now);
        }
        if t0.elapsed().as_secs() >= seconds {
            return Ok(());
        }
        std::thread::sleep(std::time::Duration::from_millis(250));
    }
}

/// `--wishes-get HASH LEN`: GET a record by its 16 hex digits (h0 then h1) and length, print it decoded.
pub fn get(hash: &str, len: u16, args: &[String]) -> Result<(), String> {
    if hash.len() != 16 || !hash.chars().all(|c| c.is_ascii_hexdigit()) || !(1..=wishes_max()).contains(&len) {
        return Err("--wishes-get wants 16 hex digits (h0 h1) and a length 1..488".into());
    }
    let h0 = u32::from_str_radix(&hash[..8], 16).map_err(|e| e.to_string())?;
    let h1 = u32::from_str_radix(&hash[8..], 16).map_err(|e| e.to_string())?;
    let mut l = open(args)?;
    print_record(&mut l, Link { version: 1, h0, h1, len })
}

fn wishes_max() -> u16 {
    obclient::wishes::REC_MAX
}

/// `--wishes-read TRACK`: the kit's link for the track (Overbridge read, closed again), then the record over MIDI.
pub fn read_track(track: u8, args: &[String]) -> Result<(), String> {
    let (mut t, model) = headless::connect()?;
    let link = model.wishes_link(track - 1);
    t.close();
    let Some(link) = link else {
        println!("T{track}: the kit read links no dn2-wishes record (a stock sound, or never saved with one): FILTER 2 OFF, stock envelopes");
        return Ok(());
    };
    println!("T{track}: kit link {:08x}{:08x}, {} B, link v{}", link.h0, link.h1, link.len, link.version);
    let mut l = open(args)?;
    print_record(&mut l, link)
}

fn print_record(l: &mut WishesLink, link: Link) -> Result<(), String> {
    let mut seq = Seq::new();
    let rec = match link::fetch_record(l, &mut seq, &link) {
        Ok(r) => r,
        Err(wishmidi::Error::NotHere) => {
            println!("status 3: no sound in RAM and no +Drive cell holds this record (the unit answered: the channel works)");
            return Ok(());
        }
        Err(e) => return Err(e.to_string()),
    };
    println!("{}B received, length and hash match the link; spelled ok: {}", rec.len(), record::spelled_ok(&rec));
    println!("  bytes: {}", rec.iter().map(|b| format!("{b:02x}")).collect::<String>());
    print!("{}", record::report(&record::decode(link, &rec)));
    Ok(())
}
