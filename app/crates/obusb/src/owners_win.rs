// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Who holds the DN2's Overbridge function on Windows: the driver service of its `MI_00` device (interfaces 0-3, one
//! function by the interface association). Measured on WOTS 2026-12-21: with Elektron's Overbridge 2.26.10 installed it
//! is `OverbridgeUSBDriver`; before it, `MI_00` has no driver at all; MIDI (`MI_04`) is Microsoft's `usbaudio` either way.
//! `WinUSB` is the driver our own direct link (B) needs. Read through SetupAPI: nothing is opened or claimed.

use crate::owners::InterfaceOwner;

/// The owner named when `MI_00` has no driver: neither link can work (Elektron's Engine needs its driver, B WinUSB).
pub const NO_DRIVER: &str = "no driver";

/// One present USB device node: its instance id (`USB\VID_1935&PID_0B34&MI_00\...`) and its driver service, if any.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DeviceNode {
    pub instance_id: String,
    pub service: Option<String>,
}

fn is_dn2(id: &str) -> bool {
    let id = id.to_ascii_uppercase();
    id.contains("VID_1935&PID_0B34")
}

fn interface_of(id: &str) -> Option<u8> {
    let id = id.to_ascii_uppercase();
    let at = id.find("&MI_")? + 4;
    u8::from_str_radix(id.get(at..at + 2)?, 16).ok()
}

/// Owner text of one service: `None` for WinUSB (ours to claim), [`NO_DRIVER`] when there is none.
fn owner_of(service: &Option<String>) -> Option<String> {
    match service.as_deref().map(str::trim) {
        None | Some("") => Some(NO_DRIVER.into()),
        Some(s) if s.eq_ignore_ascii_case("winusb") => None,
        Some(s) => Some(s.to_string()),
    }
}

/// Interfaces 1-3 with the owner of the function that carries them: `MI_00`'s service, or the device's own when Windows
/// made no composite function (then the whole device is one). Empty when no DN2 in OVERBRIDGE mode is present.
pub fn owners_from_nodes(nodes: &[DeviceNode]) -> Vec<InterfaceOwner> {
    let dn2: Vec<&DeviceNode> = nodes.iter().filter(|n| is_dn2(&n.instance_id)).collect();
    if dn2.is_empty() {
        return Vec::new();
    }
    let function = dn2.iter().find(|n| interface_of(&n.instance_id) == Some(0));
    let any_function = dn2.iter().any(|n| interface_of(&n.instance_id).is_some());
    let owner = match (function, any_function) {
        (Some(f), _) => owner_of(&f.service),
        // composite, but interface 0's function is not listed (yet): nothing holds it that we could name
        (None, true) => Some(NO_DRIVER.into()),
        (None, false) => owner_of(&dn2[0].service),
    };
    (1..=3).map(|number| InterfaceOwner { number, owner: owner.clone() }).collect()
}

#[cfg(windows)]
pub use sys::present_usb_nodes;

#[cfg(windows)]
mod sys {
    use super::DeviceNode;
    use windows_sys::Win32::Devices::DeviceAndDriverInstallation::{
        SetupDiDestroyDeviceInfoList, SetupDiEnumDeviceInfo, SetupDiGetClassDevsW, SetupDiGetDeviceInstanceIdW, SetupDiGetDeviceRegistryPropertyW,
        DIGCF_ALLCLASSES, DIGCF_PRESENT, HDEVINFO, SPDRP_SERVICE, SP_DEVINFO_DATA,
    };
    use windows_sys::Win32::Foundation::{GetLastError, ERROR_INSUFFICIENT_BUFFER, ERROR_INVALID_DATA, INVALID_HANDLE_VALUE};

    fn wide(s: &str) -> Vec<u16> {
        s.encode_utf16().chain(std::iter::once(0)).collect()
    }

    fn text(buf: &[u16]) -> String {
        let end = buf.iter().position(|&c| c == 0).unwrap_or(buf.len());
        String::from_utf16_lossy(&buf[..end])
    }

    /// Frees the device list on every path.
    struct List(HDEVINFO);

    impl Drop for List {
        fn drop(&mut self) {
            // SAFETY: the handle came from SetupDiGetClassDevsW and is freed once
            unsafe { SetupDiDestroyDeviceInfoList(self.0) };
        }
    }

    fn instance_id(list: &List, info: &SP_DEVINFO_DATA) -> Option<String> {
        let mut buf = vec![0u16; 512];
        let mut need = 0u32;
        // SAFETY: the buffer is as long as said; `info` came from SetupDiEnumDeviceInfo on this list
        let ok = unsafe { SetupDiGetDeviceInstanceIdW(list.0, info, buf.as_mut_ptr(), buf.len() as u32, &mut need) };
        (ok != 0).then(|| text(&buf))
    }

    /// The node's driver service; `Ok(None)` when it has none (Windows answers ERROR_INVALID_DATA then).
    fn service(list: &List, info: &SP_DEVINFO_DATA) -> Result<Option<String>, String> {
        let mut buf = vec![0u16; 256];
        let mut need = 0u32;
        let mut kind = 0u32;
        // SAFETY: the byte length given is the buffer's; `info` came from SetupDiEnumDeviceInfo on this list
        let ok = unsafe { SetupDiGetDeviceRegistryPropertyW(list.0, info, SPDRP_SERVICE, &mut kind, buf.as_mut_ptr().cast(), (buf.len() * 2) as u32, &mut need) };
        if ok != 0 {
            return Ok(Some(text(&buf)));
        }
        // SAFETY: plain thread-local error read
        match unsafe { GetLastError() } {
            ERROR_INVALID_DATA => Ok(None),
            ERROR_INSUFFICIENT_BUFFER => Err(format!("driver service name longer than {} characters", buf.len())),
            e => Err(format!("SetupAPI could not read a driver service (error {e})")),
        }
    }

    /// Every present device node of the USB enumerator, with its driver service.
    pub fn present_usb_nodes() -> Result<Vec<DeviceNode>, String> {
        let usb = wide("USB");
        // SAFETY: a null class GUID with DIGCF_ALLCLASSES is allowed; the enumerator string lives through the call
        let h = unsafe { SetupDiGetClassDevsW(std::ptr::null(), usb.as_ptr(), std::ptr::null_mut(), DIGCF_ALLCLASSES | DIGCF_PRESENT) };
        if h == INVALID_HANDLE_VALUE as HDEVINFO {
            // SAFETY: plain thread-local error read
            return Err(format!("SetupAPI could not list the USB devices (error {})", unsafe { GetLastError() }));
        }
        let list = List(h);
        let mut out = Vec::new();
        for index in 0u32.. {
            let mut info = SP_DEVINFO_DATA { cbSize: std::mem::size_of::<SP_DEVINFO_DATA>() as u32, ..Default::default() };
            // SAFETY: cbSize is set as SetupAPI requires
            if unsafe { SetupDiEnumDeviceInfo(list.0, index, &mut info) } == 0 {
                break; // ERROR_NO_MORE_ITEMS
            }
            let Some(instance_id) = instance_id(&list, &info) else { continue };
            if !super::is_dn2(&instance_id) {
                continue;
            }
            out.push(DeviceNode { instance_id, service: service(&list, &info)? });
        }
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn node(id: &str, service: Option<&str>) -> DeviceNode {
        DeviceNode { instance_id: id.into(), service: service.map(str::to_string) }
    }

    // the nodes WOTS listed on 2026-12-21 (instance ids shortened)
    fn wots(mi00: Option<&str>) -> Vec<DeviceNode> {
        vec![
            node(r"USB\VID_1935&PID_0B34\0123456789", Some("usbccgp")),
            node(r"USB\VID_1935&PID_0B34&MI_00\7&1A2B3C4D&0&0000", mi00),
            node(r"USB\VID_1935&PID_0B34&MI_04\7&1A2B3C4D&0&0004", Some("usbaudio")),
            node(r"USB\VID_046D&PID_C52B&MI_00\7&99&0&0000", Some("HidUsb")),
        ]
    }

    fn owners(o: &[InterfaceOwner]) -> Vec<(u8, Option<&str>)> {
        o.iter().map(|i| (i.number, i.owner.as_deref())).collect()
    }

    #[test]
    fn elektrons_driver_holds_1_to_3() {
        let o = owners_from_nodes(&wots(Some("OverbridgeUSBDriver")));
        assert_eq!(owners(&o), vec![(1, Some("OverbridgeUSBDriver")), (2, Some("OverbridgeUSBDriver")), (3, Some("OverbridgeUSBDriver"))]);
    }

    #[test]
    fn winusb_is_ours() {
        let o = owners_from_nodes(&wots(Some("WinUSB")));
        assert_eq!(owners(&o), vec![(1, None), (2, None), (3, None)]);
    }

    #[test]
    fn no_driver_is_named() {
        assert!(owners_from_nodes(&wots(None)).iter().all(|i| i.owner.as_deref() == Some(NO_DRIVER)));
        assert!(owners_from_nodes(&wots(Some(""))).iter().all(|i| i.owner.as_deref() == Some(NO_DRIVER)));
    }

    #[test]
    fn no_dn2_no_owners() {
        assert!(owners_from_nodes(&[node(r"USB\VID_046D&PID_C52B\1", Some("HidUsb"))]).is_empty());
        // the DN2 in another USB mode (another product id) is not the Overbridge function
        assert!(owners_from_nodes(&[node(r"USB\VID_1935&PID_0B35\1", Some("usbccgp"))]).is_empty());
    }

    #[test]
    fn a_device_without_functions_uses_its_own_service() {
        let o = owners_from_nodes(&[node(r"usb\vid_1935&pid_0b34\0123", Some("winusb"))]);
        assert_eq!(owners(&o), vec![(1, None), (2, None), (3, None)]);
    }

    #[test]
    fn composite_without_mi00_listed() {
        let nodes = vec![node(r"USB\VID_1935&PID_0B34\0123", Some("usbccgp")), node(r"USB\VID_1935&PID_0B34&MI_04\7&1&0&0004", Some("usbaudio"))];
        assert!(owners_from_nodes(&nodes).iter().all(|i| i.owner.as_deref() == Some(NO_DRIVER)));
    }

    #[test]
    fn interface_numbers_are_hex() {
        assert_eq!(interface_of(r"USB\VID_1935&PID_0B34&MI_0A\x"), Some(10));
        assert_eq!(interface_of(r"USB\VID_1935&PID_0B34\x"), None);
    }
}
