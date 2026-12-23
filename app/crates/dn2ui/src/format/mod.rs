// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Value display: a parameter's wire u16 to the text the DN2 shows, and typed text back to a value.
//!
//! Every rule is keyed by the parameter's stock OS 1.12 record (params.json "record") and was measured by running
//! the DN2's own display code over every value (DESIGN.md "Value display"). The dn2-wishes machines and the upstream
//! engines that sit on WaveTone's records show their own texts (`wishes`, `sampler`: dn2-wishes' rules).

mod dest;
mod rules;
pub mod rift;
pub mod sampler;
pub mod tables;
pub mod wishes;
mod wishes_data;

pub use dest::dest_text;
pub use rules::{for_record, Rule};

use obclient::Param;

/// The rule of a parameter: its record's, or the plain number on a machine with its own display rules.
pub fn rule_for(p: &Param, stock_machine: bool) -> Rule {
    if stock_machine { for_record(p.record) } else { Rule::Int }
}

/// The rule of a machine parameter on a track of `machine` (type id); `choice` is the machine's selector choice
/// (DRUM's TYPE, MONOMACHINE's ENGN), if it has one and it is known. Stock machines read their records' rules; the
/// Monomachine-style machines their controls' units and choices; the sample machines dn2-wishes' sampler texts
/// (other records keep WaveTone's, whose formatter they do not swap); PERC its knob; anything else the number.
pub fn machine_rule(p: &Param, machine: u8, stock: bool, choice: Option<usize>) -> Rule {
    if stock {
        return for_record(p.record);
    }
    if let Some(c) = wishes::ctl(machine, choice, p.record) {
        return Rule::Wishes(c);
    }
    if let Some(c) = rift::ctl(machine, p.record) {
        return Rule::Rift(c);
    }
    if (64..=95).contains(&machine) && !p.choices.is_empty() {
        return Rule::Rift(rift::lamp_choices(&p.choices));
    }
    let lo = p.min.clamp(0.0, 255.0) as u8;
    let hi = p.max.clamp(0.0, 255.0) as u8;
    if wishes::is_wishes(machine) {
        return for_record(p.record);
    }
    if sampler::is_sampler(machine) {
        return sampler::rule(machine, p.record, lo, hi);
    }
    if machine == sampler::PERC || machine == obclient::machines::TRX_SD {
        return Rule::PercKnob { lo, top: hi.saturating_sub(lo) };
    }
    Rule::Int
}

/// The number a shown text stands for, for the nearest-value search ("L12" = -12, "CEN" = 0, "x 4" = 4).
fn numeric(text: &str) -> Option<f64> {
    let t = text.trim().trim_end_matches("dB").trim_end_matches('%').trim_start_matches("x ").trim();
    match t.as_bytes().first()? {
        b'L' | b'l' => t[1..].parse::<f64>().ok().map(|v| -v),
        b'R' | b'r' => t[1..].parse().ok(),
        _ if t.eq_ignore_ascii_case("cen") => Some(0.0),
        _ => t.parse().ok(),
    }
}

fn same(a: &str, b: &str) -> bool {
    let norm = |s: &str| s.chars().filter(|c| !c.is_whitespace()).collect::<String>().to_ascii_lowercase();
    norm(a) == norm(b)
}

/// The wire value whose text is `typed` (exact text first, coarse values before fine ones), else the one whose
/// number is nearest; `None` if nothing matches. `min` / `max` are the parameter's 0..127 range; `names` the
/// composed names of a destination parameter.
pub fn parse(rule: Rule, typed: &str, min: u8, max: u8, names: Option<&[String]>) -> Option<u16> {
    let text = |raw: u16| match names {
        Some(n) => n.get((raw >> 8) as usize).cloned().unwrap_or_default(),
        None => rule.text(raw),
    };
    let coarse = (min..=max).map(|v| (v as u16) << 8);
    let fine: Vec<u16> = if rule.has_fine() && names.is_none() { ((min as u16) << 8..=((max as u16) << 8 | 0xff)).collect() } else { Vec::new() };
    let all: Vec<u16> = coarse.chain(fine).collect();
    if let Some(r) = all.iter().find(|r| same(&text(**r), typed)) {
        return Some(*r);
    }
    let want = numeric(typed)?;
    let near = all.iter().filter_map(|r| numeric(&text(*r)).map(|v| ((v - want).abs(), *r))).min_by(|a, b| a.0.total_cmp(&b.0))?;
    Some(near.1)
}

#[cfg(test)]
mod tests;
#[cfg(test)]
mod tests_machines;
