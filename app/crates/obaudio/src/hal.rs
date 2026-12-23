// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The computer's sound devices, behind one interface: CoreAudio on macOS (`mac`), `cpal` elsewhere (`other`:
//! WASAPI on Windows).

use std::fmt;

#[cfg(target_os = "macos")]
mod mac;
#[cfg(target_os = "macos")]
mod mac_io;
#[cfg(not(target_os = "macos"))]
mod other;

#[cfg(target_os = "macos")]
pub use mac::*;
#[cfg(target_os = "macos")]
pub use mac_io::{input_proc, output_proc};
#[cfg(not(target_os = "macos"))]
pub use other::*;

/// A device as long as it stays plugged in.
pub type DevId = u32;

#[derive(Debug, Clone)]
pub struct Error(pub String);

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for Error {}

pub type Result<T> = std::result::Result<T, Error>;

/// What `Watch` tells.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Event {
    DefaultOutputChanged,
    DevicesChanged,
}

#[derive(Debug, Clone)]
pub struct DeviceInfo {
    pub id: DevId,
    pub name: String,
    pub in_channels: u32,
    pub out_channels: u32,
    pub rate: f64,
    pub rates: Vec<(f64, f64)>,
}

/// The Digitone II among the sound devices: Elektron's driver names it "Digitone II" and the name its owner gave it. The one
/// with the most inputs, when its plain stereo USB device is there too.
pub fn find_dn2(devs: &[DeviceInfo]) -> Option<&DeviceInfo> {
    devs.iter().filter(|d| d.in_channels > 0 && d.name.starts_with("Digitone II")).max_by_key(|d| d.in_channels)
}

/// Exact (case-insensitive) name match first, then substring match.
pub fn find_by_name<'a>(devs: &'a [DeviceInfo], name: &str) -> Option<&'a DeviceInfo> {
    let n = name.to_lowercase();
    devs.iter().find(|d| d.name.to_lowercase() == n).or_else(|| devs.iter().find(|d| d.name.to_lowercase().contains(&n)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_digitone_is_found_whatever_its_owner_called_it() {
        let d = |name: &str, i: u32, o: u32| DeviceInfo { id: Default::default(), name: name.into(), in_channels: i, out_channels: o, rate: 48_000.0, rates: Vec::new() };
        let devs = [d("MacBook Pro Microphone", 1, 0), d("Digitone II", 2, 2), d("Digitone II studio", 42, 4), d("Digitone II out", 0, 2)];
        assert_eq!(find_dn2(&devs).map(|d| d.name.as_str()), Some("Digitone II studio"));
        assert!(find_dn2(&devs[..1]).is_none());
    }
}
