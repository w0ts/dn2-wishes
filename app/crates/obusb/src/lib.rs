// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Direct Overbridge over USB (option B, design/option-b-direct-usb.md).
//!
//! The DN2 in OVERBRIDGE mode: interface 3 = the parameter/kit channel (EP 0x02 bulk OUT 512,
//! EP 0x82 interrupt IN 64). Its messages are the bodies of the Engine's port 46010 without
//! the TCP magic and length. Interfaces 1 / 2 (alt 3) = the audio stream (EP 0x83 IN, EP 0x03 OUT).
//! Never call set_configuration (config 1 is active, MIDI is in use by CoreMIDI).

pub mod audio;
pub mod owners;
pub mod owners_win;
pub mod pipe;
pub mod rt;
pub mod split;
pub mod transport;
pub mod wait;

pub use owners::{choose_link, InterfaceOwner, LinkChoice};
pub use pipe::{AudioOptions, AudioPipe, AudioStats};
pub use transport::UsbTransport;

use nusb::MaybeFuture;

pub const ELEKTRON_VID: u16 = 0x1935;
/// Digitone II in OVERBRIDGE mode (measured in ioreg 2026-12-17: idProduct 2868).
pub const DN2_OB_PID: u16 = 0x0b34;
pub const MSG_INTERFACE: u8 = 3;
pub const MSG_EP_OUT: u8 = 0x02;
pub const MSG_EP_IN: u8 = 0x82;

/// What to do when the interfaces cannot be opened.
#[cfg(not(target_os = "macos"))]
pub const DEXT_HINT: &str = "the DN2's Overbridge interfaces need the WinUSB driver here; Elektron's Overbridge driver cannot hold them at the same time";
/// Where the User turns Elektron's driver extension off (measured 2026-12-17).
#[cfg(target_os = "macos")]
pub const DEXT_HINT: &str = "is Elektron's driver extension still on? System Settings > General > Login Items & Extensions > \
Driver Extensions > \"Overbridge Engine\" off, then replug the DN2";

/// The firmware answers a message starting with 0xff with every byte inverted.
pub fn echo_expected(sent: &[u8]) -> Vec<u8> {
    sent.iter().map(|b| !b).collect()
}

/// The DN2 in OVERBRIDGE mode, if it is on USB.
pub fn find_dn2() -> Result<nusb::DeviceInfo, String> {
    nusb::list_devices()
        .wait()
        .map_err(|e| format!("cannot list USB devices: {e}"))?
        .find(|d| d.vendor_id() == ELEKTRON_VID && d.product_id() == DN2_OB_PID)
        .ok_or_else(|| "no Digitone II in OVERBRIDGE mode (1935:0b34) on USB".to_string())
}

/// Raise the calling thread (macOS: the user-interactive QoS class; Windows: time-critical priority), for the USB loops that must resubmit in time.
pub fn raise_thread_priority() {
    #[cfg(target_os = "macos")]
    {
        extern "C" {
            fn pthread_set_qos_class_self_np(qos_class: u32, relative_priority: i32) -> i32;
        }
        const QOS_CLASS_USER_INTERACTIVE: u32 = 0x21;
        // SAFETY: plain libSystem call on the current thread; the result is only informative.
        let _ = unsafe { pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0) };
    }
    #[cfg(windows)]
    {
        use windows_sys::Win32::System::Threading::{GetCurrentThread, SetThreadPriority, THREAD_PRIORITY_TIME_CRITICAL};
        // SAFETY: plain calls on the current thread's own handle; the result is only informative.
        let _ = unsafe { SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_TIME_CRITICAL) };
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn echo_inverts_every_byte() {
        assert_eq!(echo_expected(&[0xff, 1, 2, 3]), vec![0x00, 0xfe, 0xfd, 0xfc]);
    }
}
