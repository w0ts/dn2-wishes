// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The display rules: a wire u16 (high byte = value, low byte = fine) to the text the DN2 shows.
//! Each rule was measured on stock OS 1.12 by running its own display code over every value (2026-12-17); the
//! formulas and tables here are our own description of what it printed.

use super::tables::*;

/// How one parameter's value reads.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Rule {
    /// The plain value (also the fallback for a rule we do not know).
    Int,
    /// value + 1 (algorithms, MIDI channel / bank / program).
    Plus1,
    /// value - 64.
    Signed,
    /// raw / 256 - `off`, two decimals (FREQ, TUNE, LFO speed ...).
    Hund { off: u8 },
    /// (raw / 256 - 64) x 2, two decimals (LFO depth).
    Depth,
    /// raw / 256, one decimal (FM Drum operator decay / end).
    Tenth,
    /// value and "%".
    Percent,
    /// FM Tone ratio offsets: raw / 16384 - 1, three decimals with a sign.
    RatioOffset,
    /// L64 .. CEN .. R63.
    Pan,
    /// 0 = OFF, else the value (sends).
    OffInt,
    /// 127 = INF, else the value.
    IntInf,
    /// 127 = NOTE, else the value (amp hold).
    IntNote,
    /// 127 = INF, else two decimals.
    HundInf,
    /// 127 = INF, else value + 1 (reverb decay).
    Plus1Inf,
    /// FM Drum ratio: raw / 1024.
    DrumRatio,
    /// WaveTone offset: raw / 1280 - 10.
    WaveOffset,
    /// (raw / 256 - 32) x 4, two decimals (MIDI pitch bend).
    PitchBend,
    /// Delay TIME (record 113): raw / 256 + 1 with two decimals, a whole value that is a note length by its name.
    DelayTime,
    /// Delay feedback 0..198.
    DelayFeedback,
    /// Compressor makeup gain in dB.
    Makeup,
    /// 0 = OFF, then a table.
    BitReduction,
    /// 0 = OFF, 1.. = ON.
    OnOff,
    /// Portamento: below 64 OFF, else ON.
    Portamento,
    /// One name per value.
    List(&'static [&'static str]),
    /// LFO multiplier: 12 synced steps, then the same steps at a fixed 120 BPM.
    Mult(&'static [&'static str]),
    /// FM Tone ratio B: one index over every B1 / B2 pair.
    RatioB,
    /// LFO destination: the high byte is the destination's sound slot (named by `dest`).
    Dest,
    /// A dn2-wishes machine's control (its own rules, `wishes`).
    Wishes(&'static super::wishes::Ctl),
    /// A dn2-wishes sample machine's own text (`sampler`); `lo` its record's low end.
    Sample { kind: super::sampler::Smp, lo: u8 },
    /// A knob of a RIFT machine (`rift`).
    Rift(&'static super::rift::Ctl),
    /// PERC's knob 0..127 over its record's range.
    PercKnob { lo: u8, top: u8 },
}

/// The rule of a stock OS 1.12 parameter record (params.json "record"); `Int` where none is known.
pub fn for_record(record: i32) -> Rule {
    use Rule::*;
    match record {
        19 | 36 | 39 | 41 | 54 | 57 | 205 | 264 | 267 | 268 | 270 | 279 | 285 | 287 | 318 => Hund { off: 0 },
        23 | 75 | 85 | 95 | 238 | 242 | 263 | 293 => Hund { off: 64 },
        204 => Hund { off: 63 },
        34 | 266 | 160..=162 | 167 | 200 => Plus1,
        29..=31 | 42 | 49 | 77 | 87 | 97 | 115 | 157 | 207 | 227..=234 | 307 => Signed,
        83 | 93 | 103 => Depth,
        271 | 272 | 275 | 276 => Tenth,
        32 | 51 | 240 | 244 => Percent,
        208..=211 => RatioOffset,
        70 | 71 | 136..=138 => Pan,
        67..=69 | 149 => OffInt,
        46 | 48 | 64 | 66 => IntInf,
        63 => IntNote,
        280 | 286 => HundInf,
        124 => Plus1Inf,
        273 | 277 => DrumRatio,
        246 | 250 => WaveOffset,
        163 => PitchBend,
        113 => DelayTime,
        116 => DelayFeedback,
        153 => Makeup,
        301 => BitReduction,
        25..=27 | 33 | 50 | 74 | 114 | 148 | 221 | 222 | 224 | 225 | 283 | 284 | 306 | 312 => OnOff,
        35 => Portamento,
        59 => List(&FILTER_TYPE),
        60 | 303 | 305 => List(&PRE_POST_FILTER),
        122 | 131 => List(&PRE_POST),
        73 => List(&ENV_MODE),
        79 | 89 | 99 => List(&WAVES),
        82 | 92 | 102 => List(&TRIG_MODES),
        76 | 86 | 96 => Mult(&MULT_STEPS),
        84 | 94 | 104 => Mult(&MULT_SHORT),
        78 | 88 | 98 => Dest,
        226 => List(&PHASE_RESET),
        247 | 251 => List(&WT_SET),
        248 => List(&WT_MOD),
        249 => List(&WT_RESET),
        297 => List(&OCTAVE),
        154 => List(&COMP_RATIO),
        309 => List(&RETRIG_RATE),
        201 => List(&RATIO_C),
        202 => List(&RATIO_A),
        203 => RatioB,
        _ => Int,
    }
}

/// Hundredths of `x / 256` (x >= 0), truncated, as "W.HH"; a nonzero value under 0.01 shows 0.01.
fn hundredths(x: u32) -> (u32, u32) {
    let (whole, frac) = (x >> 8, x & 0xff);
    let h = frac * 100 >> 8;
    (whole, if whole == 0 && h == 0 && frac != 0 { 1 } else { h })
}

/// A signed value in 1/256 units with two decimals, the sign kept for a tiny negative ("-0.01").
fn signed_hund(x: i32) -> String {
    let (w, h) = hundredths(x.unsigned_abs());
    let sign = if x < 0 { "-" } else { "" };
    format!("{sign}{w}.{h:02}")
}

fn tenth(raw: u16) -> String {
    let (whole, frac) = ((raw >> 8) as u32, (raw & 0xff) as u32);
    let t = frac * 10 >> 8;
    // a value just above 0 (under 0.03) shows 0.1, as the DN2 does
    let t = if whole == 0 && t == 0 && frac != 0 && frac * 100 < 3 * 256 { 1 } else { t };
    format!("{whole}.{t}")
}

fn ratio_offset(raw: u16) -> String {
    let d = ((raw as i32) * 1000 >> 14) - 1000;
    let sign = match d.signum() {
        1 => "+",
        -1 => "-",
        _ => "",
    };
    format!("{sign}{}.{:03}", d.unsigned_abs() / 1000, d.unsigned_abs() % 1000)
}

fn pan(raw: u16) -> String {
    let d = raw as i32 - 0x4000;
    match d.signum() {
        0 => "CEN".into(),
        1 => format!("R{}", d >> 8),
        _ => format!("L{}", -d >> 8),
    }
}

fn drum_ratio(raw: u16) -> String {
    // raw / 1024: whole numbers with one decimal, else three decimals below 10 and two from 10 on, the fraction
    // taken one step up and truncated (0 shows 0.001)
    let (whole, f) = ((raw >> 10) as u32, (raw & 0x3ff) as u32);
    if f == 0 && raw != 0 {
        return format!("{whole}.0");
    }
    if whole < 10 {
        let t = ((f + 1) * 1000 >> 10).min(999);
        format!("{whole}.{:03}", if whole == 0 { t.max(1) } else { t })
    } else {
        format!("{whole}.{:02}", ((f + 1) * 100 >> 10).min(99))
    }
}

fn wave_offset(raw: u16) -> String {
    // raw / 1280 - 10: whole numbers with one decimal, else two (truncated toward zero; a sign even on -0.00)
    if let (0, Some(h)) = (raw & 0xff, WAVE_OFFSET.get((raw >> 8) as usize)) {
        let (sign, m) = (if *h < 0 { "-" } else { "" }, h.unsigned_abs());
        return if m % 100 == 0 { format!("{sign}{}.0", m / 100) } else { format!("{sign}{}.{:02}", m / 100, m % 100) };
    }
    let d = raw as i32 - 12800;
    let m = d.unsigned_abs();
    let sign = if d < 0 { "-" } else { "" };
    if m % 1280 == 0 {
        return format!("{sign}{}.0", m / 1280);
    }
    let h = m * 100 / 1280;
    format!("{sign}{}.{:02}", h / 100, h % 100)
}

fn delay_time(raw: u16) -> String {
    let steps = (raw >> 8) as u16 + 1;
    match DELAY_NOTES.iter().find(|n| n.0 == steps) {
        Some((_, name)) if raw & 0xff == 0 => name.to_string(),
        _ => signed_hund(raw as i32 + 0x100),
    }
}

fn makeup(v: usize) -> String {
    format!("{:.1}dB", v as f64 * 24.0 / 127.0)
}

fn bit_reduction(v: usize) -> String {
    match v {
        0 => "OFF".into(),
        _ => {
            let h = BIT_REDUCTION[(v - 1).min(126)];
            if h >= 1000 { format!("{}.{}", h / 100, h % 100 / 10) } else { format!("{}.{:02}", h / 100, h % 100) }
        }
    }
}

fn mult(list: &[&str], v: usize) -> String {
    match list.get(v) {
        Some(s) => format!("x {s}"),
        None => match list.get(v - list.len()) {
            Some(s) => format!("x {s} F"),
            None => v.to_string(),
        },
    }
}

fn ratio_b(raw: u16) -> String {
    let i = (raw >> 1) as usize;
    let n = RATIO_C.len();
    match (RATIO_C.get(i % n), RATIO_C.get(i / n)) {
        (Some(a), Some(b)) => format!("{a}/{b}"),
        _ => "ERR/ERR".into(),
    }
}

impl Rule {
    /// The text the DN2 shows for the wire value `raw`.
    pub fn text(self, raw: u16) -> String {
        let v = (raw >> 8) as usize;
        let vi = v as i32;
        use Rule::*;
        match self {
            Int => v.to_string(),
            Plus1 => (v + 1).to_string(),
            Signed => (vi - 64).to_string(),
            Hund { off } => signed_hund(raw as i32 - ((off as i32) << 8)),
            Depth => signed_hund((raw as i32 - 0x4000) * 2),
            Tenth => tenth(raw),
            Percent => format!("{v}%"),
            RatioOffset => ratio_offset(raw),
            Pan => pan(raw),
            OffInt => if raw == 0 { "OFF".into() } else { v.to_string() },
            IntInf => if v == 127 { "INF".into() } else { v.to_string() },
            IntNote => if v == 127 { "NOTE".into() } else { v.to_string() },
            HundInf => if v == 127 { "INF".into() } else { signed_hund(raw as i32) },
            Plus1Inf => if v == 127 { "INF".into() } else { (v + 1).to_string() },
            DrumRatio => drum_ratio(raw),
            WaveOffset => wave_offset(raw),
            PitchBend => signed_hund((raw as i32 - 0x2000) * 4),
            DelayTime => delay_time(raw),
            DelayFeedback => (v * 25 >> 4).to_string(),
            Makeup => makeup(v),
            BitReduction => bit_reduction(v),
            OnOff => if v >= 1 { "ON".into() } else { "OFF".into() },
            Portamento => if v >= 64 { "ON".into() } else { "OFF".into() },
            List(names) => names.get(v).map(|s| s.to_string()).unwrap_or_else(|| v.to_string()),
            Mult(list) => mult(list, v),
            RatioB => ratio_b(raw),
            Dest => if v == 0 { "None".into() } else { format!("slot {v}") },
            Wishes(c) => super::wishes::text(c, raw),
            Rift(c) => super::rift::text(c, raw),
            Sample { kind, lo } => super::sampler::text(kind, lo, raw),
            PercKnob { lo, top } => super::sampler::perc_knob(v as u8, lo, top),
        }
    }

    /// Does the fine byte change the text (a value with decimals)?
    pub fn has_fine(self) -> bool {
        use Rule::*;
        if let Wishes(c) = self {
            return c.show == super::wishes::Show::Stock && for_record(c.record as i32).has_fine();
        }
        matches!(self, Hund { .. } | DelayTime | Depth | Tenth | RatioOffset | Pan | HundInf | DrumRatio | WaveOffset | PitchBend | RatioB)
    }
}
