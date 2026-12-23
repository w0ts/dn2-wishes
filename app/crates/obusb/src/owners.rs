// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Who owns the DN2's Overbridge interfaces (read from ioreg on macOS, SetupAPI on Windows: nothing opened), and which link the app takes:
//! B (direct USB) when interfaces 1, 2 and 3 have no exclusive owner, A (Overbridge Engine) otherwise.
//! Measured 2026-12-17: with Elektron's driver extension on, 1-3 show `UsbExclusiveOwner =
//! "se_elektron_overbridge_driverkit_driver"`; switched off + replug, they show none; 5 = MIDIServer either way.

use crate::{DN2_OB_PID, ELEKTRON_VID};
#[cfg(target_os = "macos")]
use std::process::Command;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct InterfaceOwner {
    pub number: u8,
    /// `UsbExclusiveOwner`, if any (a driver's class, or "pid N, name" for a user-space client).
    pub owner: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LinkChoice {
    /// Option B: interfaces 1-3 are free; our app talks to the DN2 itself.
    Usb,
    /// Option A: go through the Overbridge Engine; the reason says why not B.
    Engine(String),
}

#[derive(Default)]
struct Record {
    vid: Option<u32>,
    pid: Option<u32>,
    number: Option<u8>,
    owner: Option<String>,
}

fn value(line: &str, key: &str) -> Option<String> {
    let t = line.trim_start_matches([' ', '|']).trim();
    let rest = t.strip_prefix(&format!("\"{key}\" = "))?;
    Some(rest.trim().trim_matches('"').to_string())
}

/// Parse `ioreg -r -c IOUSBHostInterface -l -w0`: one record per top-level `+-o IOUSBHostInterface` line; the
/// properties of child nodes (a driver attached below, indented `+-o`) are ignored.
pub fn parse_ioreg(text: &str) -> Vec<InterfaceOwner> {
    let mut out = Vec::new();
    let mut cur: Option<Record> = None;
    let mut in_child = false;
    let flush = |r: Option<Record>, out: &mut Vec<InterfaceOwner>| {
        if let Some(r) = r {
            if r.vid == Some(ELEKTRON_VID as u32) && r.pid == Some(DN2_OB_PID as u32) {
                if let Some(n) = r.number {
                    out.push(InterfaceOwner { number: n, owner: r.owner });
                }
            }
        }
    };
    for line in text.lines() {
        if line.starts_with("+-o ") {
            flush(cur.take(), &mut out);
            cur = line.contains("IOUSBHostInterface").then(Record::default);
            in_child = false;
            continue;
        }
        if line.contains("+-o ") {
            in_child = true;
            continue;
        }
        let Some(r) = cur.as_mut() else { continue };
        if in_child {
            continue;
        }
        if let Some(v) = value(line, "idVendor") {
            r.vid = v.parse().ok();
        } else if let Some(v) = value(line, "idProduct") {
            r.pid = v.parse().ok();
        } else if let Some(v) = value(line, "bInterfaceNumber") {
            r.number = v.parse().ok();
        } else if let Some(v) = value(line, "UsbExclusiveOwner") {
            r.owner = Some(v);
        }
    }
    flush(cur, &mut out);
    out.sort_by_key(|o| o.number);
    out
}

/// Windows: interfaces 1-3 carry the driver service of the DN2's `MI_00` function (`owners_win.rs`): Elektron's
/// `OverbridgeUSBDriver` makes the link A, WinUSB (ours) B.
#[cfg(windows)]
pub fn interface_owners() -> Result<Vec<InterfaceOwner>, String> {
    crate::owners_win::present_usb_nodes().map(|n| crate::owners_win::owners_from_nodes(&n))
}

/// Other systems (Linux): nobody to ask; the interfaces are there when the DN2 is, the claim reports a conflict.
#[cfg(not(any(target_os = "macos", windows)))]
pub fn interface_owners() -> Result<Vec<InterfaceOwner>, String> {
    use nusb::MaybeFuture;
    let there = nusb::list_devices().wait().map_err(|e| format!("cannot list USB devices: {e}"))?.any(|d| d.vendor_id() == ELEKTRON_VID && d.product_id() == DN2_OB_PID);
    Ok(if there { (1..=3).map(|number| InterfaceOwner { number, owner: None }).collect() } else { Vec::new() })
}

/// The DN2's interfaces and their owners, from ioreg (read only). Empty when the DN2 is not in OVERBRIDGE mode on USB.
#[cfg(target_os = "macos")]
pub fn interface_owners() -> Result<Vec<InterfaceOwner>, String> {
    let o = Command::new("/usr/sbin/ioreg")
        .args(["-r", "-c", "IOUSBHostInterface", "-l", "-w0"])
        .output()
        .map_err(|e| format!("cannot run ioreg: {e}"))?;
    if !o.status.success() {
        return Err(format!("ioreg failed: {}", o.status));
    }
    Ok(parse_ioreg(&String::from_utf8_lossy(&o.stdout)))
}

/// Why not B, when there is nothing to talk to.
pub const NO_DN2: &str = "no Digitone II in OVERBRIDGE mode (1935:0b34) on USB";

/// B when interfaces 1, 2 and 3 are all there and Elektron's driver extension holds none of them; A otherwise,
/// with the reason. Another owner (our own audio monitor on 1-2 while the app reads on 3, measured 2026-12-17)
/// does not make the link A: the claim itself reports a real conflict.
pub fn decide(owners: &[InterfaceOwner]) -> LinkChoice {
    if owners.is_empty() {
        return LinkChoice::Engine(NO_DN2.into());
    }
    for n in 1..=3u8 {
        match owners.iter().find(|o| o.number == n) {
            None => return LinkChoice::Engine(format!("interface {n} not found")),
            Some(InterfaceOwner { owner: Some(who), .. }) if is_elektron_driver(who) => {
                return LinkChoice::Engine(format!("interface {n} is held by {who}"));
            }
            Some(InterfaceOwner { owner: Some(who), .. }) if who == crate::owners_win::NO_DRIVER => {
                return LinkChoice::Engine(format!("interfaces 0-3 have no driver: install Elektron's Overbridge ({who} for interface {n})"));
            }
            Some(_) => {}
        }
    }
    LinkChoice::Usb
}

/// Elektron's driver: its DriverKit extension as ioreg names the owner ("se_elektron_overbridge_driverkit_driver"), or
/// its Windows driver service ("OverbridgeUSBDriver", measured on WOTS 2026-12-21).
pub fn is_elektron_driver(owner: &str) -> bool {
    let o = owner.to_ascii_lowercase();
    o.contains("elektron") || o.contains("overbridge")
}

/// Read ioreg and decide; an ioreg failure picks A with the reason.
pub fn choose_link() -> LinkChoice {
    match interface_owners() {
        Ok(o) => decide(&o),
        Err(e) => LinkChoice::Engine(e),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // ioreg -r -c IOUSBHostInterface -l -w0, 2026-12-17, the driver extension on (shortened)
    const DEXT_ON: &str = r#"+-o IOUSBHostInterface@0  <class IOUSBHostInterface, id 0x10000519b, registered>
      "idProduct" = 2868
      "USB Product Name" = "Elektron Digitone II"
      "idVendor" = 6453
      "bInterfaceNumber" = 0
+-o IOUSBHostInterface@1  <class IOUSBHostInterface, id 0x10000519c, registered>
  |   "idProduct" = 2868
  |   "UsbExclusiveOwner" = "se_elektron_overbridge_driverkit_driver"
  |   "bInterfaceNumber" = 1
  |   "idVendor" = 6453
  |
  +-o se_elektron_overbridge_driverkit_driver  <class IOUserService>
    |   "idProduct" = 2868
    |   "bInterfaceNumber" = 7
    |   "UsbExclusiveOwner" = "child, must be ignored"
    |   "idVendor" = 6453
+-o IOUSBHostInterface@2  <class IOUSBHostInterface, id 0x10000519d, registered>
      "idProduct" = 2868
      "UsbExclusiveOwner" = "se_elektron_overbridge_driverkit_driver"
      "bInterfaceNumber" = 2
      "idVendor" = 6453
+-o IOUSBHostInterface@3  <class IOUSBHostInterface, id 0x10000519e, registered>
      "idProduct" = 2868
      "UsbExclusiveOwner" = "se_elektron_overbridge_driverkit_driver"
      "bInterfaceNumber" = 3
      "idVendor" = 6453
+-o IOUSBHostInterface@5  <class IOUSBHostInterface, id 0x1000051a0, registered>
  |   "idProduct" = 2868
  |   "UsbExclusiveOwner" = "pid 1628, MIDIServer"
  |   "bInterfaceNumber" = 5
  |   "idVendor" = 6453
+-o IOUSBHostInterface@0  <class IOUSBHostInterface, id 0x100000dfa, registered>
  |   "idProduct" = 50475
  |   "UsbExclusiveOwner" = "someone"
  |   "bInterfaceNumber" = 0
  |   "idVendor" = 1133
"#;

    #[test]
    fn parses_the_dn2_interfaces_only() {
        let o = parse_ioreg(DEXT_ON);
        assert_eq!(o.iter().map(|i| i.number).collect::<Vec<_>>(), vec![0, 1, 2, 3, 5]);
        assert_eq!(o[0].owner, None);
        assert_eq!(o[1].owner.as_deref(), Some("se_elektron_overbridge_driverkit_driver"));
        assert_eq!(o[4].owner.as_deref(), Some("pid 1628, MIDIServer"));
    }

    #[test]
    fn dext_on_picks_the_engine() {
        let c = decide(&parse_ioreg(DEXT_ON));
        assert_eq!(c, LinkChoice::Engine("interface 1 is held by se_elektron_overbridge_driverkit_driver".into()));
    }

    #[test]
    fn free_interfaces_pick_usb() {
        let off = DEXT_ON.lines().filter(|l| !l.contains("se_elektron_overbridge_driverkit_driver\"")).collect::<Vec<_>>().join("\n");
        let o = parse_ioreg(&off);
        assert_eq!(o[1].owner, None);
        assert_eq!(decide(&o), LinkChoice::Usb);
    }

    #[test]
    fn our_own_audio_on_1_and_2_still_picks_usb() {
        // measured 2026-12-17: dn2-monitor --usb held 1-2 while dn2app --usb-listen wanted 3
        let mine = |n| InterfaceOwner { number: n, owner: Some("pid 99539, dn2-monitor".into()) };
        let o = vec![mine(1), mine(2), InterfaceOwner { number: 3, owner: None }];
        assert_eq!(decide(&o), LinkChoice::Usb);
    }

    #[test]
    fn no_dn2_or_missing_interface_picks_the_engine() {
        assert!(matches!(decide(&[]), LinkChoice::Engine(_)));
        let some = vec![InterfaceOwner { number: 1, owner: None }, InterfaceOwner { number: 3, owner: None }];
        assert_eq!(decide(&some), LinkChoice::Engine("interface 2 not found".into()));
    }

    #[test]
    fn windows_elektron_driver_picks_the_engine() {
        let node = |id: &str, s: Option<&str>| crate::owners_win::DeviceNode { instance_id: id.into(), service: s.map(str::to_string) };
        let nodes = |mi00| vec![node(r"USB\VID_1935&PID_0B34\1", Some("usbccgp")), node(r"USB\VID_1935&PID_0B34&MI_00\7&1&0&0000", mi00)];
        let o = crate::owners_win::owners_from_nodes(&nodes(Some("OverbridgeUSBDriver")));
        assert_eq!(decide(&o), LinkChoice::Engine("interface 1 is held by OverbridgeUSBDriver".into()));
        assert_eq!(decide(&crate::owners_win::owners_from_nodes(&nodes(Some("WinUSB")))), LinkChoice::Usb);
        let none = decide(&crate::owners_win::owners_from_nodes(&nodes(None)));
        assert!(matches!(&none, LinkChoice::Engine(why) if why.contains("no driver")), "{none:?}");
    }
}
