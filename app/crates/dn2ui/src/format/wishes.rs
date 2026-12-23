// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The value texts of the dn2-wishes machines that sit on WaveTone's records (Analog 2, Drone, Sophie, TB-303,
//! Plaits, Drum, Juno, Monomachine, FM+). They are dn2-wishes' own rules (csrc/waverider/md_page.c: the header
//! shows `mu_value` while one of these machines' tracks is active, csrc/sampler/fmt.c `smp_formats`), described
//! here from its tables (dnfw.engines.units: each knob's unit and curve; dnfw.waverider.pages: choices) [R], and
//! checked against md_page.c's own formatter, compiled natively over every place, control and value (2026-12-17).
//!
//! A control's knob is its record value over the record's span: `(v x 254 + top) / (2 top)`, 0..127. A control
//! with neither a unit nor a choice keeps WaveTone's own text of that record (its formatter is not swapped).

use super::rules::for_record;
use super::wishes_data::{CURVES, GLID, HOSTS, PLACES, TYPES};

/// What a unit counts (md_page.c MU_*).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Pct,
    Spct,
    Hz,
    Hz100,
    Ms,
    C10,
    C,
    Db,
    Pctc,
    Ms10,
    Glid,
    St10,
    Bal,
}

/// How a control's knob reads.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Show {
    /// WaveTone's own text of the record.
    Stock,
    /// A unit; `curve` indexes `CURVES` (17 points 8 knobs apart), or `GLID` for `Kind::Glid`; `off`: knob 0 is OFF.
    Unit { kind: Kind, off: bool, curve: u8 },
    /// One of `names`: choice `(k n) >> 7`, or `idx[k]`; a `retired` choice shows the one before it.
    Names { n: u8, idx: Option<&'static [u8; 128]>, names: &'static [&'static str], retired: Option<u8> },
    /// Semitones around the middle of `n` steps (+7, -12, 0).
    Semis { n: u8 },
    /// Cents around the middle of `n` steps (+12c, +0c).
    Cents { n: u8 },
    /// FM+ DYN's frequencies: 2 k / 128 (x.x), or 4 (k / 128)^2 (x.xx).
    Cont { sqr: bool },
    /// A ROM wave, S01..S32.
    Waves { n: u8 },
}

#[derive(Debug, PartialEq, Eq)]
pub struct Ctl {
    pub record: u16,
    pub lo: u8,
    pub top: u8,
    pub show: Show,
}

#[derive(Debug)]
pub struct Place {
    pub ctls: &'static [Ctl],
}

/// A machine whose selector (DRUM's TYPE, MONOMACHINE's ENGN) picks the place: its choice (the firmware counts the
/// thresholds the selector's record value reaches, the same as the catalog's `selector_choice`) indexes `places`.
pub struct Host {
    pub machine: u8,
    pub places: &'static [u8],
}

/// The place of a machine type; a host's by its selector's choice (0.. in its list).
fn place(machine: u8, choice: Option<usize>) -> Option<&'static Place> {
    let host = HOSTS.iter().find(|h| h.machine == machine);
    let ix = match (host, choice) {
        (Some(h), Some(c)) => *h.places.get(c)?,
        _ => TYPES.iter().find(|t| t.0 == machine)?.1,
    };
    PLACES.get(ix as usize)
}

/// The control of `record` on a track of `machine` (selector choice `choice`), if that machine is one of these.
pub fn ctl(machine: u8, choice: Option<usize>, record: i32) -> Option<&'static Ctl> {
    place(machine, choice)?.ctls.iter().find(|c| c.record as i32 == record)
}

/// Is `machine` one of the machines here?
pub fn is_wishes(machine: u8) -> bool {
    TYPES.iter().any(|t| t.0 == machine)
}

/// The knob 0..127 of a record value.
pub fn knob(c: &Ctl, v: u8) -> usize {
    let top = c.top.max(1) as i32;
    let x = (v as i32 - c.lo as i32).clamp(0, top);
    ((x * 254 + top) / (2 * top)) as usize
}

/// The text the DN2 shows for the wire value `raw`.
pub fn text(c: &Ctl, raw: u16) -> String {
    let k = knob(c, (raw >> 8) as u8);
    match c.show {
        Show::Stock => for_record(c.record as i32).text(raw),
        Show::Unit { kind, off, curve } => unit_text(kind, off, curve as usize, k),
        Show::Names { n, idx, names, retired } => {
            let count = idx.map(|t| t[127] as usize + 1).unwrap_or(n as usize);
            let ch = idx.map(|t| t[k] as usize).unwrap_or(k * n as usize >> 7).min(count - 1);
            let ch = if retired == Some(ch as u8) { ch - 1 } else { ch };
            names.get(ch).map(|s| s.to_string()).unwrap_or_else(|| ch.to_string())
        }
        Show::Semis { n } => signed(choice(n, k) as i32 - n as i32 / 2),
        Show::Cents { n } => match choice(n, k) as i32 - n as i32 / 2 {
            0 => "+0c".into(),
            d => format!("{}c", signed(d)),
        },
        Show::Cont { sqr } => cont(sqr, k),
        Show::Waves { n } => format!("S{:02}", (choice(n, k) & 31) + 1),
    }
}

fn choice(n: u8, k: usize) -> usize {
    (k * n as usize >> 7).min(n as usize - 1)
}

fn signed(v: i32) -> String {
    if v > 0 { format!("+{v}") } else { v.to_string() }
}

fn cont(sqr: bool, k: usize) -> String {
    let k = k as i32;
    let h = match (k >= 127, sqr) {
        (true, false) => 200,
        (true, true) => 400,
        (false, false) => 200 * k / 128,
        (false, true) => 400 * k * k / 16384,
    };
    if sqr { format!("{}.{}{}", h / 100, h / 10 % 10, h % 10) } else { format!("{}.{}", h / 100, h / 10 % 10) }
}

/// The curve's value at knob `k`: straight between its 17 points.
fn curve_at(curve: usize, k: usize) -> i32 {
    let cv = &CURVES[curve.min(CURVES.len() - 1)];
    let i = k >> 3;
    let den = if i == 15 { 7 } else { 8 };
    cv[i] as i32 + (cv[i + 1] as i32 - cv[i] as i32) * (k as i32 - 8 * i as i32) / den
}

/// A unit's text at knob `k` (md_page.c unit_text_of; the kinds these machines use: a regenerated table that
/// names another kind does not compile until it is added here).
fn unit_text(kind: Kind, off: bool, curve: usize, k: usize) -> String {
    use Kind::*;
    if off && k == 0 {
        return "OFF".into();
    }
    let ki = k as i32;
    match kind {
        Bal => match ki - 64 {
            0 => "C".into(),
            d => format!("{}{}", if d < 0 { '-' } else { '+' }, d.abs()),
        },
        Glid => glid(GLID[curve.min(GLID.len() - 1)][k.min(127)] as i32),
        Pct => format!("{}%", (ki * 100 + 63) / 127),
        Spct => {
            let d = ((ki - 64) * 100 / 64).clamp(-99, 99);
            format!("{}{}%", if d < 0 { '-' } else { '+' }, d.abs())
        }
        C => format!("{k}c"),
        _ => curve_unit(kind, curve_at(curve, k)),
    }
}

/// The kinds read from the curve: `v` is the curve's value.
fn curve_unit(kind: Kind, v: i32) -> String {
    use Kind::*;
    match kind {
        Ms10 if v < 10 => format!(".{v}ms"),
        Ms10 => ms((v + 5) / 10, false),
        St10 => {
            let a = v.abs();
            let s = if v < 0 { '-' } else { '+' };
            match a {
                0 => format!("{s}0"),
                1..=94 => format!("{s}{}.{}", a / 10, a % 10),
                _ => format!("{s}{}", (a + 5) / 10),
            }
        }
        Pctc => format!("{v}%"),
        Db if v < 0 && v <= -10 => format!("{v}"),
        Db => format!("{v}dB"),
        C10 => format!("{}.{}c", v / 10, v % 10),
        Hz100 if v < 100 => format!(".{}{}H", v / 10, v % 10),
        Hz100 if v < 1000 => {
            let t = (v + 5) / 10;
            format!("{}.{}H", t / 10, t % 10)
        }
        Hz100 => hz((v + 50) / 100),
        Hz => hz(v),
        _ => ms(v, true),
    }
}

fn hz(v: i32) -> String {
    if v < 100 {
        format!("{v}Hz")
    } else if v < 9950 {
        let t = (v + 50) / 100;
        format!("{}.{}k", t / 10, t % 10)
    } else {
        format!("{}k", (v + 500) / 1000)
    }
}

/// Milliseconds; `whole_s`: from 9.95 s on whole seconds (MU_MS), else tenths of a second on (MU_MS10).
fn ms(v: i32, whole_s: bool) -> String {
    if v < 100 {
        format!("{v}ms")
    } else if v < 9950 || !whole_s {
        let t = (v + 50) / 100;
        format!("{}.{}s", t / 10, t % 10)
    } else {
        format!("{}s", (v + 500) / 1000)
    }
}

/// A GLID time code: ms under 100, tenths of a second, whole seconds, then tenths of a minute.
fn glid(e: i32) -> String {
    if e == 0xFFFF {
        "INF".into()
    } else if e < 100 {
        format!("{e}ms")
    } else if e < 9950 {
        let t = (e + 50) / 100;
        format!("{}.{}s", t / 10, t % 10)
    } else if e < 10595 {
        format!("{}s", if e < 10000 { 10 } else { (e - 10000 + 5) / 10 })
    } else {
        let t = (e - 10000 + 30) / 60;
        format!("{}.{}m", t / 10, t % 10)
    }
}
