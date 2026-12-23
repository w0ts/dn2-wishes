// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--list-presets BANK [--all] [--port NAME]`: one +Drive preset bank (A..H), listed through stock's file API (List
//! only: nothing on the +Drive is opened, read or written).
//! `--read-preset BANK SLOT [--port NAME]`: ONE preset file read (open, chunks, close), printed in hex with its
//! machine type if it holds a sound record (the User's go 2026-12-20: one file first).
//! `--preset-state [--port NAME]`: 72 PRESET STATE. It needs live control on (every PRESET op does), so this turns it
//! on (LIVE ON, the app's role: no push), reads, and turns it off again; nothing else is sent.

use crate::livectl::LiveDriver;
use crate::preset_live::{PresetCmd, PresetDriver};
use std::time::Instant;
use wishmidi::storage::{bank_letter, BANKS};
use wishmidi::WishesLink;

/// Runs and exits when the arguments ask for a preset command; returns otherwise.
pub fn run_if_asked(args: &[String]) {
    let r = match args.first().map(String::as_str) {
        Some("--list-presets") => list(args),
        Some("--preset-state") => state(args),
        Some("--read-preset") => read(args),
        _ => return,
    };
    match r {
        Ok(()) => std::process::exit(0),
        Err(e) => {
            eprintln!("error: {e}");
            std::process::exit(1);
        }
    }
}

/// "A".."H" (or "a".."h") -> 0..7.
pub fn parse_bank(s: Option<&String>) -> Option<u8> {
    let c = s?.trim();
    let mut ch = c.chars();
    let b = ch.next()?.to_ascii_uppercase();
    (ch.next().is_none() && ('A'..='H').contains(&b)).then(|| b as u8 - b'A')
}

fn open(args: &[String]) -> Result<WishesLink, String> {
    let l = match args.iter().position(|a| a == "--port").and_then(|i| args.get(i + 1)) {
        Some(p) => WishesLink::open_named(p),
        None => WishesLink::open(),
    }
    .map_err(|e| e.to_string())?;
    println!("MIDI port: {}", l.port_name());
    Ok(l)
}

fn list(args: &[String]) -> Result<(), String> {
    let bank = parse_bank(args.get(1)).ok_or("--list-presets wants a bank A..H")?;
    debug_assert!(bank < BANKS);
    let all = args.iter().any(|a| a == "--all");
    let mut l = open(args)?;
    let b = PresetDriver::new().list(&mut l, bank)?;
    for e in b.entries.iter().filter(|e| e.occupied || all) {
        println!("{}{:03}  {}{}", bank_letter(bank), e.slot, e.name, if e.occupied { "" } else { "(empty)" });
    }
    println!("bank {}: {} of {} slots hold a preset", bank_letter(bank), b.used(), b.entries.len());
    Ok(())
}

fn read(args: &[String]) -> Result<(), String> {
    let bank = parse_bank(args.get(1)).ok_or("--read-preset wants a bank A..H")?;
    let slot: u16 = args.get(2).and_then(|s| s.parse().ok()).filter(|s| (1..=256).contains(s)).ok_or("--read-preset wants a slot 1..256")?;
    let mut l = open(args)?;
    let t0 = Instant::now();
    let data = wishmidi::storage_read::read_preset(&mut l, &mut wishmidi::MsgIds::new(), bank, slot).map_err(|e| e.to_string())?;
    println!("{}{slot:03}: {} bytes in {} ms", bank_letter(bank), data.len(), t0.elapsed().as_millis());
    for (n, row) in data.chunks(16).enumerate() {
        println!("{:04x}  {}", n * 16, row.iter().map(|b| format!("{b:02x}")).collect::<Vec<_>>().join(" "));
    }
    Ok(())
}

fn state(args: &[String]) -> Result<(), String> {
    let mut l = open(args)?;
    let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
    d.handle(&mut l, &mut live, PresetCmd::State, Instant::now());
    live.off(&mut l);
    let v = d.view();
    if !v.msg.is_empty() {
        return Err(v.msg.clone());
    }
    let s = v.state.as_ref().ok_or("no PRESET STATE answer")?;
    let what = ["nothing pending", "a preview pending", "a LOAD queued"].get(s.state as usize).copied().unwrap_or("state ?");
    println!("PRESET STATE: {what} (state {}), track T{}, {} s pending, machine {}, name {:?}", s.state, s.track + 1, s.seconds, s.machine, s.name);
    println!("last ended: {:?} {}", s.how, s.how.text());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn banks_are_letters_a_to_h() {
        let p = |s: &str| parse_bank(Some(&s.to_string()));
        assert_eq!((p("A"), p("h"), p("C")), (Some(0), Some(7), Some(2)));
        assert_eq!((p("I"), p("AB"), p(""), p("1")), (None, None, None, None));
        assert_eq!(parse_bank(None), None);
    }
}
