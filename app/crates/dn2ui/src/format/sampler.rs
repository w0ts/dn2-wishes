// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The value texts of the dn2-wishes sample machines (ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, FLEX) and of
//! PERC, the Machinedrum machine. Their own rules, read from dn2-wishes' code [R]: csrc/sampler/fmt.c (the header's
//! text while a sample machine's track is active: `smp_formats`, `smp_fine`) and csrc/waverider/md_page.c (PERC's
//! knob). A record they do not swap keeps WaveTone's own text.

use super::rules::{for_record, Rule};

const ONESHOT: u8 = 8;
const WERP: u8 = 9;
const STRETCH: u8 = 10;
const REPITCH: u8 = 11;
const GRID: u8 = 12;
const SLICE: u8 = 13;
const FLEX: u8 = 17;
/// PERC, the Machinedrum machine.
pub const PERC: u8 = 5;

/// Is `machine` one of the sample machines?
pub fn is_sampler(machine: u8) -> bool {
    matches!(machine, ONESHOT..=SLICE | FLEX)
}

/// A sample machine's own text; `lo` is its record's low end.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Smp {
    /// PLAY (and WERP's MODE): REV, REV LOOP, FWD LOOP, FWD, a quarter of the record each.
    Play,
    /// BARS: 1, 2, 4, 8 from 13, 38, 63 on.
    Bars,
    /// STRETCH's and REPITCH's BARS: the same, and 16 and 32, 8's zone with a mark in the low byte.
    LongBars,
    /// SEG: 1/32, 1/16, 1/8 from 40, 80 on.
    Seg,
    /// GRID: 4, 8, 16, 32, 64 slices, 24 values each.
    Grid,
    /// SAMP: OFF, then the sample's place (the DN2 shows its name from the +Drive pool, which the app does not have).
    Samp,
    /// SLCE: NOTE, then slice 1..63 (two values each).
    Slce,
    /// GRID's / SLICE's LEN: 1..64 slices (two values each).
    Slen,
    /// FLEX's BUF: 01..08, an eighth of the record's span each (`top` its high end).
    Buf { top: u8 },
    /// LEV: a percent of the sample's own level (100 % as recorded).
    Lev,
}

const PLAY: [&str; 4] = ["REV", "REV LOOP", "FWD LOOP", "FWD"];
const BARS_STEPS: [u8; 3] = [13, 38, 63];
const BARS: [&str; 4] = ["1", "2", "4", "8"];
/// 16 and 32 bars: 8's zone with this low byte (dnfw.sampler.machines BARS_MARKS); any other low byte is 8 bars.
const BARS_LONG: [(u8, &str); 2] = [(0xa5, "16"), (0x5b, "32")];
const SEG_STEPS: [u8; 2] = [40, 80];
const GRIDS: [u8; 5] = [4, 8, 16, 32, 64];
const BUF_N: i32 = 8;
const LEV_UNITY: i32 = 100;

/// The text of `s` for the wire value `raw` (`lo`: the record's low end).
pub fn text(s: Smp, lo: u8, raw: u16) -> String {
    let c = (raw >> 8) as i32 - lo as i32;
    let steps = |list: &[u8]| list.iter().filter(|t| c >= **t as i32).count();
    match s {
        Smp::Play => PLAY[(c >> 5).clamp(0, 3) as usize].into(),
        Smp::Bars => BARS[steps(&BARS_STEPS)].into(),
        Smp::LongBars => match BARS_LONG.iter().find(|(mark, _)| *mark == raw as u8) {
            Some((_, name)) if steps(&BARS_STEPS) == BARS_STEPS.len() => (*name).into(),
            _ => text(Smp::Bars, lo, raw),
        },
        Smp::Seg => match 32 >> steps(&SEG_STEPS) {
            1 => "1".into(),
            n => format!("1/{n}"),
        },
        Smp::Grid => GRIDS[(c / 24).clamp(0, 4) as usize].to_string(),
        Smp::Samp if c <= 0 => "OFF".into(),
        Smp::Samp => c.to_string(),
        Smp::Slce if c >> 1 <= 0 => "NOTE".into(),
        Smp::Slce => (c >> 1).to_string(),
        Smp::Slen => ((c >> 1) + 1).to_string(),
        Smp::Buf { top } => {
            let span = (top as i32 - lo as i32 + 1).max(BUF_N);
            format!("0{}", (c.max(0) * BUF_N / span).min(BUF_N - 1) + 1)
        }
        Smp::Lev => format!("{}%", c * 100 / LEV_UNITY),
    }
}

/// The rule of `record` on a sample machine's track (`lo`, `top`: the record's range).
pub fn rule(machine: u8, record: i32, lo: u8, top: u8) -> Rule {
    let fine = |mask: u8| -> u8 {
        match machine {
            ONESHOT => mask & 7,
            STRETCH | REPITCH | FLEX => mask & 3,
            _ => 0,
        }
    };
    let s = |kind| Rule::Sample { kind, lo };
    match record {
        254 => s(Smp::Play),
        255 if machine == WERP => s(Smp::Play),
        240 if matches!(machine, STRETCH | REPITCH) => s(Smp::LongBars),
        240 => s(Smp::Bars),
        242 => s(Smp::Seg),
        239 if machine == GRID => s(Smp::Grid),
        256 => s(Smp::Samp),
        257 if matches!(machine, GRID | SLICE) => s(Smp::Slce),
        260 if matches!(machine, GRID | SLICE) => s(Smp::Slen),
        244 if machine == FLEX => s(Smp::Buf { top }),
        241 => s(Smp::Lev),
        // STRT, LEN, LOOP: FREQ's fine two-decimal text over 0.00 .. 120.00 (fmt.c smp_fine)
        239 if fine(1) != 0 => for_record(36),
        258 if fine(2) != 0 => for_record(36),
        257 if fine(4) != 0 => for_record(36),
        _ => for_record(record),
    }
}

/// PERC's knob 0..127 for a record value (md_page.c knob: the nearest of the Machinedrum's 128).
pub fn perc_knob(v: u8, lo: u8, top: u8) -> String {
    let top = top as i32;
    if top <= 0 {
        return "0".into();
    }
    let x = (v as i32 - lo as i32).clamp(0, top);
    ((x * 127 + top / 2) / top).to_string()
}
