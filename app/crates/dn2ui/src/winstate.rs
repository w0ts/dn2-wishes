// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The window's saved size and position, and the clamp that puts a restored window back onto a visible screen
//! (a monitor that is gone, a smaller one, a window dragged half off).

use serde_json::{json, Value};

/// The smallest window the app allows (its `with_min_inner_size`).
pub const MIN_SIZE: (f32, f32) = (960.0, 600.0);
/// Under this much of the window's width and height on a screen, it counts as not visible there.
const VISIBLE_MIN: f32 = 100.0;
/// A saved number beyond this is garbage, not a screen coordinate.
const LIMIT: f32 = 20000.0;

/// Logical points: the inner size and the outer position (top left) of the window.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct WinGeom {
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
}

/// One screen: its top-left corner and size in the same points (the main screen's top left is 0,0).
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Screen {
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
}

impl WinGeom {
    pub fn to_json(self) -> Value {
        json!({ "x": self.x, "y": self.y, "w": self.w, "h": self.h })
    }

    /// `None` when any number is missing, not finite, out of reason or the size is under the minimum.
    pub fn from_json(v: &Value) -> Option<WinGeom> {
        let n = |k: &str| v[k].as_f64().map(|f| f as f32).filter(|f| f.is_finite() && f.abs() <= LIMIT);
        let g = WinGeom { x: n("x")?, y: n("y")?, w: n("w")?, h: n("h")? };
        (g.w >= MIN_SIZE.0 && g.h >= MIN_SIZE.1).then_some(g)
    }

    /// The window on a visible screen: the screen it overlaps most (the first when none), the size cut to that
    /// screen (never under the minimum), the position moved inside it. No screens known: unchanged.
    pub fn clamped(self, screens: &[Screen]) -> WinGeom {
        let overlap = |s: &Screen| ((self.x + self.w).min(s.x + s.w) - self.x.max(s.x)).max(0.0) * ((self.y + self.h).min(s.y + s.h) - self.y.max(s.y)).max(0.0);
        let Some(first) = screens.first() else { return self };
        let best = screens.iter().fold(first, |b, s| if overlap(s) > overlap(b) { s } else { b });
        let seen_w = (self.x + self.w).min(best.x + best.w) - self.x.max(best.x);
        let seen_h = (self.y + self.h).min(best.y + best.h) - self.y.max(best.y);
        let target = if seen_w >= VISIBLE_MIN && seen_h >= VISIBLE_MIN { best } else { first };
        let w = self.w.min(target.w).max(MIN_SIZE.0.min(target.w));
        let h = self.h.min(target.h).max(MIN_SIZE.1.min(target.h));
        let x = self.x.clamp(target.x, (target.x + target.w - w).max(target.x));
        let y = self.y.clamp(target.y, (target.y + target.h - h).max(target.y));
        WinGeom { x, y, w, h }
    }
}

/// The first window: its size cut to the main screen, in the middle of it.
pub fn first_window(size: (f32, f32), screens: &[Screen]) -> Option<WinGeom> {
    let s = screens.first()?;
    let g = WinGeom { x: s.x, y: s.y, w: size.0, h: size.1 }.clamped(&screens[..1]);
    Some(WinGeom { x: s.x + ((s.w - g.w) / 2.0).floor(), y: s.y + ((s.h - g.h) / 2.0).floor(), ..g })
}

/// The screens the system has (CoreGraphics' active displays), empty when they cannot be listed.
#[cfg(target_os = "macos")]
pub fn screens() -> Vec<Screen> {
    use core_graphics::display::CGDisplay;
    let Ok(ids) = CGDisplay::active_displays() else { return Vec::new() };
    ids.into_iter()
        .map(|id| {
            let b = CGDisplay::new(id).bounds();
            Screen { x: b.origin.x as f32, y: b.origin.y as f32, w: b.size.width as f32, h: b.size.height as f32 }
        })
        .collect()
}

/// Windows: each monitor without its taskbar, less what a window's own frame takes, the main one first. To be called before
/// the window exists: until then Windows gives this process its coordinates already divided by the display's scale.
#[cfg(windows)]
pub fn screens() -> Vec<Screen> {
    use windows_sys::core::BOOL;
    use windows_sys::Win32::Foundation::{LPARAM, RECT};
    use windows_sys::Win32::Graphics::Gdi::{EnumDisplayMonitors, GetMonitorInfoW, HDC, HMONITOR, MONITORINFO};
    /// The borders and the title bar, outside the inner size.
    const FRAME: (f32, f32) = (16.0, 40.0);
    const PRIMARY: u32 = 1;
    unsafe extern "system" fn one(m: HMONITOR, _: HDC, _: *mut RECT, out: LPARAM) -> BOOL {
        // SAFETY: `out` is the Vec below, alive during the whole enumeration; the struct's size is set.
        unsafe {
            let mut i: MONITORINFO = std::mem::zeroed();
            i.cbSize = size_of::<MONITORINFO>() as u32;
            if GetMonitorInfoW(m, &mut i) != 0 {
                (*(out as *mut Vec<(bool, RECT)>)).push((i.dwFlags & PRIMARY != 0, i.rcWork));
            }
        }
        1
    }
    let mut found: Vec<(bool, RECT)> = Vec::new();
    // SAFETY: the callback only runs inside this call and gets a pointer to `found`.
    unsafe { EnumDisplayMonitors(std::ptr::null_mut(), std::ptr::null(), Some(one), &mut found as *mut _ as LPARAM) };
    found.sort_by_key(|(main, _)| !main);
    let screen = |(_, r): (bool, RECT)| Screen { x: r.left as f32, y: r.top as f32, w: (r.right - r.left) as f32 - FRAME.0, h: (r.bottom - r.top) as f32 - FRAME.1 };
    found.into_iter().map(screen).collect()
}

#[cfg(not(any(target_os = "macos", windows)))]
pub fn screens() -> Vec<Screen> {
    Vec::new()
}

#[cfg(test)]
mod tests {
    use super::*;

    const MAIN: Screen = Screen { x: 0.0, y: 0.0, w: 1728.0, h: 1117.0 };
    const SIDE: Screen = Screen { x: 1728.0, y: 0.0, w: 1920.0, h: 1080.0 };

    #[test]
    fn a_window_inside_a_screen_is_unchanged() {
        let g = WinGeom { x: 100.0, y: 80.0, w: 1280.0, h: 1000.0 };
        assert_eq!(g.clamped(&[MAIN]), g);
        assert_eq!(g.clamped(&[]), g);
    }

    #[test]
    fn a_window_on_a_gone_monitor_comes_back_onto_the_first_screen() {
        let g = WinGeom { x: 2300.0, y: 100.0, w: 1280.0, h: 900.0 };
        assert_eq!(g.clamped(&[MAIN]), WinGeom { x: 448.0, y: 100.0, w: 1280.0, h: 900.0 });
        assert_eq!(g.clamped(&[MAIN, SIDE]), g);
    }

    #[test]
    fn a_window_too_big_for_its_screen_is_cut_but_never_under_the_minimum() {
        let g = WinGeom { x: -50.0, y: -20.0, w: 3000.0, h: 2000.0 };
        assert_eq!(g.clamped(&[MAIN]), WinGeom { x: 0.0, y: 0.0, w: 1728.0, h: 1117.0 });
        let small = Screen { x: 0.0, y: 0.0, w: 800.0, h: 500.0 };
        let c = g.clamped(&[small]);
        assert_eq!((c.w, c.h), (800.0, 500.0));
        let c = WinGeom { x: 0.0, y: 0.0, w: 970.0, h: 610.0 }.clamped(&[MAIN]);
        assert_eq!((c.w, c.h), (970.0, 610.0));
    }

    #[test]
    fn a_window_mostly_off_the_screen_is_pulled_in() {
        let g = WinGeom { x: 1700.0, y: 1000.0, w: 1000.0, h: 700.0 };
        let c = g.clamped(&[MAIN]);
        assert!(c.x + c.w <= MAIN.x + MAIN.w && c.y + c.h <= MAIN.y + MAIN.h && c.x >= 0.0 && c.y >= 0.0, "{c:?}");
    }

    #[test]
    fn the_first_window_fits_the_main_screen_and_sits_in_its_middle() {
        // a 3456x2104 remote desktop at 200 %: 1728x1052 less the taskbar and the frame
        let s = Screen { x: 0.0, y: 0.0, w: 1712.0, h: 964.0 };
        assert_eq!(first_window((1280.0, 1000.0), &[s, SIDE]), Some(WinGeom { x: 216.0, y: 0.0, w: 1280.0, h: 964.0 }));
        assert_eq!(first_window((1280.0, 1000.0), &[SIDE]), Some(WinGeom { x: 2048.0, y: 40.0, w: 1280.0, h: 1000.0 }));
        assert_eq!(first_window((1280.0, 1000.0), &[]), None);
    }

    #[test]
    fn json_round_trip_and_bad_values() {
        let g = WinGeom { x: -30.5, y: 22.0, w: 1100.0, h: 700.0 };
        assert_eq!(WinGeom::from_json(&g.to_json()), Some(g));
        assert_eq!(WinGeom::from_json(&json!(null)), None);
        assert_eq!(WinGeom::from_json(&json!({ "x": 0, "y": 0, "w": 100, "h": 100 })), None);
        assert_eq!(WinGeom::from_json(&json!({ "x": 1e9, "y": 0, "w": 1000, "h": 700 })), None);
        assert_eq!(WinGeom::from_json(&json!({ "x": 0, "y": 0, "w": 1000 })), None);
    }
}
