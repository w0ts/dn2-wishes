// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The app's settings (`~/Library/Application Support/Wishes/settings.json`, beside `learned-ids.json`): the
//! monitor's output buffer, the USB jitter allowance and the output device, and (the User, 2026-12-17: "can the app
//! save its options") the monitor on/off, the auto USB-mode switch, the MASTER level, the last view and the window
//! geometry. M / S and SEQ are not saved: they reflect live state. Plus the latency sum the Settings window shows
//! (the same parts `dn2-monitor` prints: in + ring + out).

use crate::view::Sel;
use crate::winstate::WinGeom;
use serde_json::{json, Value};
use obaudio::mix::MASTER_UNITY;
use std::path::{Path, PathBuf};

/// The output buffer sizes offered (frames).
pub const BUFFER_SIZES: [u32; 6] = [32, 64, 128, 256, 512, 1024];
/// obusb's default jitter allowance (`obusb::pipe::DEFAULT_JITTER_MS`) and the range offered.
pub const JITTER_DEFAULT_MS: u32 = 10;
pub const JITTER_RANGE_MS: (u32, u32) = (1, 40);

#[derive(Debug, Clone, PartialEq)]
pub struct Settings {
    /// Output buffer in frames; `None` = the device's current size.
    pub buffer_frames: Option<u32>,
    /// How late a USB delivery may be without an underrun (sizes the ring).
    pub jitter_ms: u32,
    /// The output device by name; `None` = follow the system output.
    pub output: Option<String>,
    /// The monitor (the app's audio out) was running.
    pub monitor: bool,
    /// The auto USB-mode switch (keeper) was on.
    pub auto_usb: bool,
    /// MASTER's fader position (0..1), the app's own output level.
    pub master: f32,
    /// The last selected view.
    pub view: Sel,
    /// The strips at the top show only the tracks' heads (no meters, faders, SEQ / M / S).
    pub compact: bool,
    /// The window's size and position (logical points); `None` = the default size, the system's place.
    pub window: Option<WinGeom>,
    /// The Launchpad pages' settings (layout, octave, track pads...), as the `launchpad` crate stores them; empty: the
    /// defaults.
    pub launchpad: Vec<u8>,
}

impl Default for Settings {
    fn default() -> Self {
        Settings { buffer_frames: None, jitter_ms: JITTER_DEFAULT_MS, output: None, monitor: false, auto_usb: false, master: MASTER_UNITY, view: Sel::Track(0), compact: false, window: None, launchpad: Vec::new() }
    }
}

impl Settings {
    pub fn to_json(&self) -> Value {
        let window = self.window.map(|w| w.to_json());
        json!({
            "version": 1,
            "audio": { "buffer_frames": self.buffer_frames, "jitter_ms": self.jitter_ms, "output": self.output },
            "ui": { "monitor": self.monitor, "auto_usb": self.auto_usb, "master": self.master, "view": self.view.key(), "compact": self.compact },
            "window": window,
            "launchpad": self.launchpad,
        })
    }

    /// Unknown or out-of-range values fall back to their defaults (a file from another version still loads).
    pub fn from_json(v: &Value) -> Settings {
        let a = &v["audio"];
        let d = Settings::default();
        let buffer_frames = a["buffer_frames"].as_u64().map(|f| f as u32).filter(|f| BUFFER_SIZES.contains(f));
        let jitter_ms = a["jitter_ms"].as_u64().map(|j| j as u32).filter(|j| (JITTER_RANGE_MS.0..=JITTER_RANGE_MS.1).contains(j)).unwrap_or(d.jitter_ms);
        let output = a["output"].as_str().filter(|s| !s.is_empty()).map(str::to_string);
        let u = &v["ui"];
        let master = u["master"].as_f64().map(|m| m as f32).filter(|m| m.is_finite() && (0.0..=1.0).contains(m)).unwrap_or(d.master);
        Settings {
            buffer_frames,
            jitter_ms,
            output,
            monitor: u["monitor"].as_bool().unwrap_or(d.monitor),
            auto_usb: u["auto_usb"].as_bool().unwrap_or(d.auto_usb),
            master,
            view: u["view"].as_str().and_then(Sel::from_key).unwrap_or(d.view),
            compact: u["compact"].as_bool().unwrap_or(d.compact),
            window: WinGeom::from_json(&v["window"]),
            launchpad: v["launchpad"].as_array().and_then(|a| a.iter().map(|b| b.as_u64().and_then(|b| u8::try_from(b).ok())).collect()).unwrap_or_default(),
        }
    }

    /// The saved settings, or the defaults when there is no file. A broken file is reported, not hidden.
    pub fn load(path: &Path) -> Result<Settings, String> {
        match std::fs::read_to_string(path) {
            Ok(s) => serde_json::from_str::<Value>(&s).map(|v| Settings::from_json(&v)).map_err(|e| format!("{}: {e}", path.display())),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(Settings::default()),
            Err(e) => Err(format!("{}: {e}", path.display())),
        }
    }

    pub fn save(&self, path: &Path) -> Result<(), String> {
        if let Some(dir) = path.parent() {
            std::fs::create_dir_all(dir).map_err(|e| format!("{}: {e}", dir.display()))?;
        }
        let text = serde_json::to_string_pretty(&self.to_json()).map_err(|e| e.to_string())?;
        std::fs::write(path, text).map_err(|e| format!("{}: {e}", path.display()))
    }
}

pub fn default_path() -> Option<PathBuf> {
    crate::learn::default_path().map(|p| p.with_file_name("settings.json"))
}

/// The monitor's latency parts in ms, as `obaudio::Engine::latency_estimate` measures them.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Latency {
    pub input_ms: f64,
    pub ring_ms: f64,
    pub output_ms: f64,
}

impl Latency {
    pub fn total_ms(&self) -> f64 {
        self.input_ms + self.ring_ms + self.output_ms
    }

    /// "12.3 ms (in 4.0 + ring 5.3 + out 3.0)", as dn2-monitor prints it.
    pub fn line(&self) -> String {
        format!("{:.1} ms (in {:.1} + ring {:.1} + out {:.1})", self.total_ms(), self.input_ms, self.ring_ms, self.output_ms)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn round_trip_through_json_and_a_file() {
        let window = Some(WinGeom { x: 40.0, y: 60.0, w: 1100.0, h: 800.0 });
        let s = Settings { buffer_frames: Some(128), jitter_ms: 7, output: Some("MacBook Pro Speakers".into()), monitor: true, auto_usb: true, master: 0.5, view: Sel::Fx(crate::view::FxKind::Reverb), compact: true, window, launchpad: vec![2, 1, 255] };
        assert_eq!(Settings::from_json(&s.to_json()), s);
        assert_eq!(Settings::from_json(&Settings::default().to_json()), Settings::default());
        let dir = std::env::temp_dir().join(format!("dn2app-settings-test-{}", std::process::id()));
        let path = dir.join("settings.json");
        s.save(&path).unwrap();
        assert_eq!(Settings::load(&path).unwrap(), s);
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn missing_file_gives_defaults_and_bad_values_fall_back() {
        assert_eq!(Settings::load(Path::new("/nonexistent/dn2app/settings.json")).unwrap(), Settings::default());
        let v = json!({ "audio": { "buffer_frames": 100, "jitter_ms": 99, "output": "" } });
        assert_eq!(Settings::from_json(&v), Settings::default());
        let v = json!({ "audio": { "buffer_frames": 1024, "jitter_ms": 1 } });
        assert_eq!(Settings::from_json(&v), Settings { buffer_frames: Some(1024), jitter_ms: 1, output: None, ..Settings::default() });
    }

    #[test]
    fn an_old_file_without_the_new_parts_loads_with_their_defaults() {
        let old = json!({ "version": 1, "audio": { "buffer_frames": 256, "jitter_ms": 5, "output": "X" } });
        let s = Settings::from_json(&old);
        assert_eq!((s.buffer_frames, s.jitter_ms, s.output.as_deref()), (Some(256), 5, Some("X")));
        assert_eq!((s.monitor, s.auto_usb, s.master, s.view, s.window), (false, false, MASTER_UNITY, Sel::Track(0), None));
    }

    #[test]
    fn bad_ui_values_fall_back_one_by_one() {
        let v = json!({ "ui": { "monitor": "yes", "auto_usb": true, "master": 3.0, "view": "nonsense" }, "window": { "x": 1.0, "y": 2.0, "w": -5.0, "h": 600.0 } });
        let s = Settings::from_json(&v);
        assert_eq!((s.monitor, s.auto_usb, s.master, s.view, s.window), (false, true, MASTER_UNITY, Sel::Track(0), None));
        let v = json!({ "ui": { "master": -0.1, "view": "t17" } });
        let s = Settings::from_json(&v);
        assert_eq!((s.master, s.view), (MASTER_UNITY, Sel::Track(0)));
        assert_eq!(Settings::from_json(&json!({ "ui": { "master": 0.0, "view": "master" } })).view, Sel::Master);
        assert_eq!(Settings::from_json(&json!({ "ui": { "view": "kit" } })).view, Sel::Master);
    }

    #[test]
    fn a_file_from_the_time_of_the_wishes_switch_still_loads() {
        // the Wishes switch is gone (the User, 2026-12-21: "it should be automatic. not a switch"); it was never saved,
        // but a file carrying such a key, anywhere, loads as before and drops it on the next save
        let v = json!({ "ui": { "wishes": false, "monitor": true, "auto_usb": true }, "wishes": false });
        let s = Settings::from_json(&v);
        assert_eq!((s.monitor, s.auto_usb), (true, true));
        assert!(!s.to_json().to_string().contains("wishes"));
    }

    #[test]
    fn latency_is_the_sum_of_its_parts() {
        let l = Latency { input_ms: 4.0, ring_ms: 5.3, output_ms: 2.7 };
        assert!((l.total_ms() - 12.0).abs() < 1e-9);
        assert_eq!(l.line(), "12.0 ms (in 4.0 + ring 5.3 + out 2.7)");
    }
}
