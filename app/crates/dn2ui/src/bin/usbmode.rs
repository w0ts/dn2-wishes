// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Live probe of Wishes 2.0's USB MODE command (0x57) for the checks only the DN2 can answer:
//! the busy reasons 9/10 in each streaming state, and "no last=14 right after a SWITCH".
//!
//!   usbmode read
//!   usbmode watch SECONDS                      READ every 2 s (renews a lease), one line each
//!   usbmode switch MODE [--force] [--lease S]  then watch 30 s across the re-enumeration
//!   usbmode back                               SWITCH BACK
//!   usbmode cycle MODE SECONDS                 ONE process: SWITCH (lease 30), READ every 2 s for SECONDS,
//!                                              SWITCH BACK, READ until back; one line per READ, then PASS / FAIL
//!
//! MODE: a code (2, 5, 6, 16, 17) or midi / audio / ob / cue / cc42. Nothing else is ever sent.
//! Every READ goes through the reopening path: the port is made current first, and a READ with no answer reopens it.

use std::time::{Duration, Instant};
use wishmidi::{Mode, Seq, UsbModeReply, UsbModeRequest, WishesLink};

const READ_EVERY: Duration = Duration::from_secs(2);
const AFTER_SWITCH_WATCH_S: u64 = 30;
const CYCLE_LEASE_S: u16 = 30;
/// `cycle` gives up waiting for the unit to be back in its saved mode after this.
const CYCLE_BACK_WAIT: Duration = Duration::from_secs(60);

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if let Err(e) = run(&args) {
        eprintln!("error: {e}");
        std::process::exit(1);
    }
}

fn run(args: &[String]) -> Result<(), String> {
    // one program per DN2: never switch its USB mode under the program that holds it through dn2d
    dn2ui::link::not_held_elsewhere("usbmode")?;
    let mut seq = Seq::new();
    match args.first().map(String::as_str) {
        Some("read") => {
            let mut link = open()?;
            line(&mut link, &mut seq, 0.0).map(|_| ())
        }
        Some("watch") => {
            let secs = args.get(1).and_then(|s| s.parse::<u64>().ok()).filter(|s| (1..=3600).contains(s));
            watch(&mut seq, secs.ok_or("watch wants SECONDS 1..3600")?)
        }
        Some("switch") => {
            let mode = parse_mode(args.get(1).ok_or("switch wants a MODE")?)?;
            let force = args.iter().any(|a| a == "--force");
            let lease = flag_value(args, "--lease").unwrap_or(Ok(10))?;
            let mut link = open()?;
            let req = UsbModeRequest::switch(seq.next(), mode, force, lease).map_err(|e| e.to_string())?;
            println!("SWITCH to {} (code {}), force {force}, lease {lease} s", mode.name(), mode.code());
            print_reply(link.usb_mode_reopening(&req).map_err(|e| e.to_string())?.as_ref(), 0.0);
            drop(link);
            watch(&mut seq, AFTER_SWITCH_WATCH_S)
        }
        Some("back") => {
            let mut link = open()?;
            let req = UsbModeRequest::switch_back(seq.next()).map_err(|e| e.to_string())?;
            println!("SWITCH BACK");
            print_reply(link.usb_mode_reopening(&req).map_err(|e| e.to_string())?.as_ref(), 0.0);
            Ok(())
        }
        Some("cycle") => {
            let mode = parse_mode(args.get(1).ok_or("cycle wants a MODE")?)?;
            let secs = args.get(2).and_then(|s| s.parse::<u64>().ok()).filter(|s| (1..=600).contains(s));
            cycle(&mut seq, mode, secs.ok_or("cycle wants SECONDS 1..600")?)
        }
        _ => Err("usage: usbmode read | watch SECONDS | switch MODE [--force] [--lease S] | back | cycle MODE SECONDS".into()),
    }
}

fn open() -> Result<WishesLink, String> {
    WishesLink::open().map_err(|e| e.to_string())
}

/// READ every 2 s for `secs`; when the port is gone (re-enumeration) it says so and opens it again.
fn watch(seq: &mut Seq, secs: u64) -> Result<(), String> {
    let start = Instant::now();
    let mut link: Option<WishesLink> = None;
    while start.elapsed() < Duration::from_secs(secs) {
        poll(&mut link, seq, start.elapsed().as_secs_f64());
        std::thread::sleep(READ_EVERY);
    }
    Ok(())
}

/// One READ at time `t`: opens the port when there is none, prints one line, drops the link when the port is gone.
/// Returns the answer when there was one.
fn poll(link: &mut Option<WishesLink>, seq: &mut Seq, t: f64) -> Option<UsbModeReply> {
    if link.is_none() {
        match open() {
            Ok(l) => {
                println!("[{t:6.1}s] port open: {}", l.port_name());
                *link = Some(l);
            }
            Err(e) => {
                println!("[{t:6.1}s] no port yet: {e}");
                return None;
            }
        }
    }
    let l = link.as_mut()?;
    match read(l, seq, t) {
        Ok(r) => r,
        Err(_) => {
            *link = None;
            None
        }
    }
}

fn line(link: &mut WishesLink, seq: &mut Seq, t: f64) -> Result<(), String> {
    read(link, seq, t).map(|_| ())
}

/// READ through the reopening path and print the line. `Ok(None)`: no answer even after the reopen.
fn read(link: &mut WishesLink, seq: &mut Seq, t: f64) -> Result<Option<UsbModeReply>, String> {
    let req = UsbModeRequest::read(seq.next()).map_err(|e| e.to_string())?;
    match link.usb_mode_reopening(&req) {
        Ok(r) => {
            print_reply(r.as_ref(), t);
            Ok(r)
        }
        Err(e) => {
            println!("[{t:6.1}s] READ failed: {e}");
            Err(e.to_string())
        }
    }
}

/// SWITCH to `mode` (lease 30), READ every 2 s for `secs`, SWITCH BACK, READ until the unit is in its saved mode.
/// PASS: a READ answered in the target mode after the switch, and a READ answered in the saved mode after the back.
fn cycle(seq: &mut Seq, mode: Mode, secs: u64) -> Result<(), String> {
    let start = Instant::now();
    let mut link: Option<WishesLink> = None;
    let first = loop {
        if let Some(r) = poll(&mut link, seq, start.elapsed().as_secs_f64()) {
            break r;
        }
        if start.elapsed() > Duration::from_secs(10) {
            return Err("no first READ answered in 10 s".into());
        }
        std::thread::sleep(READ_EVERY);
    };
    let saved = first.answer.as_ref().ok_or("the first READ carried no answer")?.saved_mode;
    let req = UsbModeRequest::switch(seq.next(), mode, false, CYCLE_LEASE_S).map_err(|e| e.to_string())?;
    let t = start.elapsed().as_secs_f64();
    println!("[{t:6.1}s] SWITCH to {} (code {}), lease {CYCLE_LEASE_S} s; saved mode {}", mode.name(), mode.code(), saved.name());
    let l = link.as_mut().ok_or("no link")?;
    print_reply(l.usb_mode_reopening(&req).map_err(|e| e.to_string())?.as_ref(), t);
    let mut in_target = false;
    let hold_until = Instant::now() + Duration::from_secs(secs);
    while Instant::now() < hold_until {
        std::thread::sleep(READ_EVERY);
        let reply = poll(&mut link, seq, start.elapsed().as_secs_f64());
        in_target |= reply.as_ref().and_then(|r| r.answer.as_ref()).is_some_and(|a| a.current_mode == mode);
    }
    let t = start.elapsed().as_secs_f64();
    println!("[{t:6.1}s] SWITCH BACK");
    let back = UsbModeRequest::switch_back(seq.next()).map_err(|e| e.to_string())?;
    if link.is_none() {
        poll(&mut link, seq, t);
    }
    let l = link.as_mut().ok_or("no link for SWITCH BACK")?;
    print_reply(l.usb_mode_reopening(&back).map_err(|e| e.to_string())?.as_ref(), t);
    let mut is_back = false;
    let end = Instant::now() + CYCLE_BACK_WAIT;
    while Instant::now() < end && !is_back {
        std::thread::sleep(READ_EVERY);
        let reply = poll(&mut link, seq, start.elapsed().as_secs_f64());
        is_back = reply.as_ref().and_then(|r| r.answer.as_ref()).is_some_and(|a| a.current_mode == saved && !a.flags.temporary_on);
    }
    println!("RESULT {}: answered in {} after the switch: {in_target}; back in {}: {is_back}", if in_target && is_back { "PASS" } else { "FAIL" }, mode.name(), saved.name());
    if in_target && is_back {
        Ok(())
    } else {
        Err("cycle failed".into())
    }
}

fn print_reply(r: Option<&UsbModeReply>, t: f64) {
    let Some(r) = r else {
        println!("[{t:6.1}s] no answer in 500 ms (command not in this build?)");
        return;
    };
    let Some(a) = &r.answer else {
        println!("[{t:6.1}s] status {:?}, no answer bytes", r.status);
        return;
    };
    let f = a.flags;
    println!(
        "[{t:6.1}s] status {:?} | mode {} (saved {}, stock word {}) | temp {} auto {} pending {} fs {} remote {} | busy {} ({}) | last {} ({}) | reason {} | action {} delay {} ms | lease {} s | offers {}",
        r.status,
        a.current_mode.name(),
        a.saved_mode.name(),
        a.stock_mode_word,
        f.temporary_on as u8,
        f.auto_switch_on as u8,
        f.switch_pending as u8,
        f.full_speed_link as u8,
        f.remote_control_on as u8,
        a.busy_reason.code(),
        a.busy_reason.busy_text(),
        a.last_result.code(),
        a.last_result.busy_text(),
        a.reason.code(),
        a.action,
        a.delay_ms,
        a.lease_left_s,
        a.offered_list().iter().map(|m| m.code().to_string()).collect::<Vec<_>>().join(","),
    );
    if a.last_result.code() == 14 {
        println!("[{t:6.1}s] WARN last = 14 (ended: unplug / suspend)");
    }
}

fn parse_mode(s: &str) -> Result<Mode, String> {
    let m = match s.to_ascii_lowercase().as_str() {
        "midi" => Mode::UsbMidi,
        "audio" => Mode::UsbAudioMidi,
        "ob" | "overbridge" => Mode::Overbridge,
        "cue" => Mode::UsbCue,
        "cc42" => Mode::Class42,
        n => Mode::from_code(n.parse::<u8>().map_err(|_| format!("unknown mode {s}"))?),
    };
    match m {
        Mode::Other(c) => Err(format!("mode {c} is not one the DN2 offers (2, 5, 6, 16, 17)")),
        ok => Ok(ok),
    }
}

fn flag_value(args: &[String], name: &str) -> Option<Result<u16, String>> {
    let i = args.iter().position(|a| a == name)?;
    Some(
        args.get(i + 1)
            .and_then(|v| v.parse::<u16>().ok())
            .filter(|v| *v <= 3600)
            .ok_or_else(|| format!("{name} wants 0..3600")),
    )
}
