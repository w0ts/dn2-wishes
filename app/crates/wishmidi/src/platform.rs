// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! macOS CoreMIDI: keep the port list current in a long-running process.
//!
//! [R] Apple, CoreMIDI `MIDIClientCreate` (MIDIServices.h), paraphrased: the client's notify proc is called on the
//! run loop that was current when the client was created, so a thread that never runs its run loop gets no setup
//! notifications. [I] The MIDI setup (the device and endpoint list `ports()` reads) is brought up to date by that
//! same delivery (not stated by Apple; the measured behaviour fits it). A process that
//! never runs the run loop of the thread that lists ports therefore keeps seeing the list it saw first, while a
//! fresh process reads the current one. [I] That is the bug measured on 2026-12-17 after the DN2's USB re-enumeration.
//!
//! The fix chosen: spin the CURRENT thread's run loop briefly (`CFRunLoopRunInMode`, default mode) right before
//! and right after the thread creates its midir clients, i.e. before ports are listed. No extra thread, no state:
//! the thread that lists ports is the thread whose run loop is run. Cost: about 50 ms per scan.
//! A dedicated run-loop thread owning every client was the other option; it needs channels for every call and
//! makes the connections `Send`-bound to that thread, for no gain here.

/// How long one spin of the run loop lasts.
#[cfg(target_os = "macos")]
const SPIN_SECONDS: f64 = 0.05;

/// Let CoreMIDI deliver pending setup changes to this thread (a no-op off macOS).
#[cfg(target_os = "macos")]
pub fn pump_setup_changes() {
    use core_foundation_sys::runloop::{kCFRunLoopDefaultMode, CFRunLoopRunInMode};
    // SAFETY: both are plain CoreFoundation calls on the current thread; the mode constant is a valid static.
    unsafe {
        CFRunLoopRunInMode(kCFRunLoopDefaultMode, SPIN_SECONDS, 0);
    }
}

#[cfg(not(target_os = "macos"))]
pub fn pump_setup_changes() {}

/// The same without waiting: what is already pending is delivered. For the thread that made the process's first
/// MIDI client (the app's MIDI worker), so that other threads see a device plugged in later.
#[cfg(target_os = "macos")]
pub fn deliver_setup_changes() {
    use core_foundation_sys::runloop::{kCFRunLoopDefaultMode, CFRunLoopRunInMode};
    // SAFETY: as above.
    unsafe {
        CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.0, 0);
    }
}

#[cfg(not(target_os = "macos"))]
pub fn deliver_setup_changes() {}

/// Is the endpoint with this midir port id (CoreMIDI's unique id, as text) online? `kMIDIPropertyOffline` is 1 for
/// an endpoint whose device is gone but still listed. Anything unreadable counts as online (never worse than before).
#[cfg(target_os = "macos")]
pub fn port_online(id: &str) -> bool {
    let Ok(uid) = id.parse::<i32>() else { return true };
    let mut obj: coremidi_sys::MIDIObjectRef = 0;
    let mut kind: coremidi_sys::MIDIObjectType = 0;
    let mut offline: i32 = 0;
    // SAFETY: out-pointers are valid locals; the property key is a static CFString owned by CoreMIDI.
    unsafe {
        if coremidi_sys::MIDIObjectFindByUniqueID(uid, &mut obj, &mut kind) != 0 || obj == 0 {
            return false; // no such object any more
        }
        if coremidi_sys::MIDIObjectGetIntegerProperty(obj, coremidi_sys::kMIDIPropertyOffline, &mut offline) != 0 {
            return true;
        }
    }
    offline == 0
}

#[cfg(not(target_os = "macos"))]
pub fn port_online(_id: &str) -> bool {
    true
}
