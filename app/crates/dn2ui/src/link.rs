// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Which way the app talks to the DN2: B (straight over USB) when interfaces 1-3 have no exclusive owner
//! (Elektron's driver extension is off), A (the Overbridge Engine) otherwise. The choice is always printed.
//! On B the app is a client of dn2d (design/dn2d.md), which owns the USB interfaces so plugins can share the DN2;
//! `--no-dn2d` keeps the old in-process path (UsbTransport, UsbSource) for one release.

use obclient::{OverbridgeTransport, Transport};
use obusb::owners::interface_owners;
use obusb::transport::LinkStats;
use obusb::{choose_link, LinkChoice, UsbTransport};
use dn2d::SpawnSpec;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::{Arc, OnceLock};
use std::time::{Duration, Instant};

/// `--no-dn2d`: B talks to the DN2 in this process, as before dn2d.
static NO_DN2D: AtomicBool = AtomicBool::new(false);

pub fn set_no_dn2d(on: bool) {
    NO_DN2D.store(on, Relaxed);
}

/// `--through-dn2d`: the app asks dn2d without looking at USB first (a test against `dn2d --fake-kit`).
static THROUGH_DN2D: AtomicBool = AtomicBool::new(false);

pub fn set_through_dn2d(on: bool) {
    THROUGH_DN2D.store(on, Relaxed);
}

/// B goes through dn2d (the default).
pub fn use_dn2d() -> bool {
    !NO_DN2D.load(Relaxed)
}

/// Where dn2d is, when the program around these screens says so (the plugin: its own bundle's dn2d, not the host's folder).
static DN2D_AT: OnceLock<(PathBuf, Option<SpawnSpec>)> = OnceLock::new();

/// The plugin, once before its window opens; a later call changes nothing.
pub fn set_dn2d(dir: PathBuf, spawn: Option<SpawnSpec>) {
    let _ = DN2D_AT.set((dir, spawn));
}

/// dn2d's client settings for one part of the app (its name shows in dn2d's log and status).
pub fn dn2d_options(name: &str) -> dn2d::ClientOptions {
    let o = dn2d::ClientOptions::new(name);
    match DN2D_AT.get() {
        Some((dir, spawn)) => dn2d::ClientOptions { dir: dir.clone(), spawn: spawn.clone(), ..o },
        None => o,
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Want {
    /// B if the interfaces are free, else A.
    Auto,
    /// B only (the `--usb-*` checks): fail if the interfaces are held.
    Usb,
}

/// How the link was picked, for the window's indicator.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LinkInfo {
    /// "B" (direct USB) or "A" (Overbridge Engine).
    pub letter: &'static str,
    /// "direct USB" / "Overbridge Engine".
    pub name: &'static str,
    /// Why this one (shown in the tooltip).
    pub why: String,
}

impl LinkInfo {
    pub fn usb() -> LinkInfo {
        LinkInfo { letter: "B", name: "direct USB", why: "interfaces 1-3 have no owner (Elektron's driver is off): the app talks to the DN2 itself".into() }
    }

    pub fn dn2d() -> LinkInfo {
        LinkInfo {
            letter: "B",
            name: "USB via dn2d",
            why: "interfaces 1-3 have no owner (Elektron's driver is off): dn2d holds them for the app and the plugins (--no-dn2d: the app alone)".into(),
        }
    }

    /// Elektron's driver on: dn2d is the Engine's one client, for the app and the plugins.
    pub fn engine_dn2d(why: &str) -> LinkInfo {
        LinkInfo { letter: "A", name: "Overbridge Engine via dn2d", why: format!("through Elektron's Overbridge Engine, shared by dn2d with the plugins: {why}") }
    }

    pub fn engine(why: &str) -> LinkInfo {
        LinkInfo { letter: "A", name: "Overbridge Engine", why: format!("through Elektron's Overbridge Engine; direct USB not possible: {why}") }
    }

    /// "B · direct USB".
    pub fn label(&self) -> String {
        format!("{} · {}", self.letter, self.name)
    }
}

/// A connected transport and how it was picked.
pub fn open(want: Want) -> Result<Box<dyn Transport>, String> {
    open_info(want).map(|(t, _)| t)
}

/// The same, with the choice as a value (the window shows it).
pub fn open_info(want: Want) -> Result<(Box<dyn Transport>, LinkInfo), String> {
    let choice = if THROUGH_DN2D.load(Relaxed) { LinkChoice::Usb } else { choose_link() };
    match (want, choice) {
        (Want::Auto, LinkChoice::Usb) if use_dn2d() => {
            println!("link: B, over USB through dn2d (interfaces 1-3 have no owner)");
            Ok((Box::new(open_dn2d()?), LinkInfo::dn2d()))
        }
        (_, LinkChoice::Usb) => {
            println!("link: B, straight over USB (interfaces 1-3 have no owner)");
            Ok((Box::new(open_usb()?), LinkInfo::usb()))
        }
        (Want::Usb, LinkChoice::Engine(why)) => Err(format!("USB link not possible: {why} ({})", obusb::DEXT_HINT)),
        // dn2d takes the Engine when Elektron's driver holds the DN2 (dn2d::engine::AutoBackend), on Windows and the Mac
        (Want::Auto, LinkChoice::Engine(why)) if use_dn2d() && !why.contains(obusb::owners::NO_DN2) => {
            println!("link: A, through the Overbridge Engine, via dn2d ({why})");
            Ok((Box::new(open_dn2d()?), LinkInfo::engine_dn2d(&why)))
        }
        (Want::Auto, LinkChoice::Engine(why)) => {
            println!("link: A, through the Overbridge Engine ({why})");
            let mut t = OverbridgeTransport::new();
            // no DN2 at all, or Elektron's driver has it: that is what to say first, the Engine only after it
            t.connect().map_err(|e| if why.contains(obusb::owners::NO_DN2) { why.clone() } else { format!("{why}; {e}") })?;
            Ok((Box::new(t), LinkInfo::engine(&why)))
        }
    }
}

/// The link through dn2d (started on demand), connected.
pub fn open_dn2d() -> Result<dn2d::Dn2dTransport, String> {
    let mut t = dn2d::Dn2dTransport::new(dn2d_options("dn2app link"));
    let at = Instant::now();
    t.connect().map_err(|e| refusal_text(&e.to_string()))?;
    println!("dn2d link up in {:.1} ms: {}", ms(at.elapsed()), t.describe());
    Ok(t)
}

/// What the link status says when dn2d cannot be used: "<holder> holds the DN2" when another program's own dn2d refused
/// this one (one program per DN2 there), else the error.
fn refusal_text(e: &str) -> String {
    match dn2d::proto::holder_in(e) {
        Some(h) => dn2d::proto::holds_text(h),
        None => format!("{e} (dn2app --no-dn2d talks to the DN2 without dn2d)"),
    }
}

/// A dn2d error as the app says it: "<holder> holds the DN2" when that is why, else as it is.
pub fn dn2d_error(e: String) -> String {
    dn2d::proto::holder_in(&e).map(dn2d::proto::holds_text).unwrap_or(e)
}

/// For a command that uses the DN2 another way than through dn2d (its MIDI port): stop with "<holder> holds the DN2"
/// when another program holds it through dn2d (one program per DN2, the User, 2026-12-21).
pub fn not_held_elsewhere(name: &str) -> Result<(), String> {
    match dn2d::holder_elsewhere(&dn2d_options(name).dir, name) {
        Some(h) => Err(dn2d::proto::holds_text(&h)),
        None => Ok(()),
    }
}

/// The counters of the USB transport this process opened last (for the headless reports).
static USB_STATS: OnceLock<Arc<LinkStats>> = OnceLock::new();

/// The USB transport, connected.
pub fn open_usb() -> Result<UsbTransport, String> {
    let mut t = UsbTransport::new();
    let at = Instant::now();
    t.connect().map_err(|e| {
        let sock = dn2d::paths::default_dir().join(dn2d::paths::SOCKET_FILE);
        match sock.exists() {
            true => format!("{e} (dn2d runs and may hold the interfaces: quit the app, dn2d exits 10 s after its last client)"),
            false => e.to_string(),
        }
    })?;
    let _ = USB_STATS.set(t.stats());
    println!("claimed interface 3 in {:.1} ms", ms(at.elapsed()));
    Ok(t)
}

/// One line of the USB message channel's counters, if this process used it.
pub fn usb_stats_line() -> Option<String> {
    let s = USB_STATS.get()?;
    Some(format!(
        "usb messages: {} IN transfers, {} bytes, {} messages, {} bytes skipped (not a message start)",
        s.transfers.load(Relaxed),
        s.bytes.load(Relaxed),
        s.messages.load(Relaxed),
        s.skipped.load(Relaxed)
    ))
}

pub fn ms(d: Duration) -> f64 {
    d.as_secs_f64() * 1000.0
}

/// `--usb-owners`: the DN2's interfaces and their owners (ioreg on macOS, SetupAPI on Windows; nothing opened), and the link the app would take.
pub fn print_owners() -> Result<(), String> {
    let owners = interface_owners()?;
    if owners.is_empty() {
        println!("no Digitone II in OVERBRIDGE mode (1935:0b34) on USB");
    }
    for o in &owners {
        println!("interface {}: {}", o.number, o.owner.as_deref().unwrap_or("no owner"));
    }
    match obusb::owners::decide(&owners) {
        LinkChoice::Usb => println!("PASS interfaces 1-3 free: the app takes B (direct USB)"),
        LinkChoice::Engine(why) => println!("FAIL B not possible ({why}): the app takes A (Overbridge Engine)"),
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_indicator_names_the_link_and_why() {
        assert_eq!(LinkInfo::usb().label(), "B · direct USB");
        let a = LinkInfo::engine("interface 2 is owned by the driver");
        assert_eq!(a.label(), "A · Overbridge Engine");
        assert!(a.why.contains("interface 2 is owned"));
        assert_eq!(LinkInfo::dn2d().label(), "B · USB via dn2d");
    }

    #[test]
    fn a_holder_refusal_reads_as_who_holds_the_dn2() {
        assert_eq!(refusal_text("dn2d refused: Fades holds the DN2"), "Fades holds the DN2");
        assert_eq!(dn2d_error("dn2d refused: Wishes (Live plugin) holds the DN2".into()), "Wishes (Live plugin) holds the DN2");
        assert_eq!(dn2d_error("no DN2".into()), "no DN2");
        assert!(refusal_text("no dn2d at /x: refused").ends_with("(dn2app --no-dn2d talks to the DN2 without dn2d)"));
    }

    #[test]
    fn dn2d_is_the_default_and_the_flag_turns_it_off() {
        assert!(use_dn2d());
        set_no_dn2d(true);
        assert!(!use_dn2d());
        set_no_dn2d(false);
        assert_eq!(dn2d_options("x").name, "x");
    }
}
