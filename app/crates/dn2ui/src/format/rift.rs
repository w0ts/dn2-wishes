// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The value texts of RIFT's machines (dn2-wishes 2.0's lamps): a choice's name, -64..+63 around a middle, an input gain
//! in dB, "--" for a knob that does nothing yet, else the knob 0..127 (docs/design/dsp-load/rift-lamp.md "Value texts").

use obclient::catalog::Style;
use obclient::Catalog;
use std::collections::HashMap;
use std::sync::OnceLock;

/// One knob: its record's range 0..`top`, and how it reads.
#[derive(Debug, PartialEq, Eq)]
pub struct Ctl {
    top: u8,
    style: Style,
    choices: Vec<String>,
}

/// The knob of `record` on machine type `machine`, if that is one of RIFT's.
pub fn ctl(machine: u8, record: i32) -> Option<&'static Ctl> {
    static T: OnceLock<HashMap<(u8, i32), Ctl>> = OnceLock::new();
    let table = T.get_or_init(|| {
        let machines = obclient::machines::RIFT.iter().filter_map(|(t, _)| Catalog::embedded().machine(*t));
        machines.flat_map(|m| m.params.iter().map(|p| ((m.type_id, p.record), Ctl { top: p.max as u8, style: p.style, choices: p.choices.clone() }))).collect()
    });
    table.get(&(machine, record))
}

/// A lamp's wide machine's choice knob (TERRAIN's BANK, WAVX, WAVY): its names over the record's whole 0..127, as the
/// DN2's page reads a class 4 knob (Wishes' lampdesc `Knob3`: `choices[k x n >> 7]`). One per list of names, kept for the run.
pub fn lamp_choices(choices: &[String]) -> &'static Ctl {
    static T: OnceLock<std::sync::Mutex<HashMap<Vec<String>, &'static Ctl>>> = OnceLock::new();
    let mut t = T.get_or_init(Default::default).lock().unwrap_or_else(|e| e.into_inner());
    t.entry(choices.to_vec()).or_insert_with(|| Box::leak(Box::new(Ctl { top: 127, style: Style::Plain, choices: choices.to_vec() })))
}

/// The knob 0..127 of a record value.
fn knob(top: u8, v: u8) -> usize {
    let top = top.max(1) as usize;
    ((v as usize).min(top) * 254 + top) / (2 * top)
}

/// The text the DN2 shows for the wire value `raw`.
pub fn text(c: &Ctl, raw: u16) -> String {
    let k = knob(c.top, (raw >> 8) as u8);
    match c.style {
        Style::Unused => "--".into(),
        Style::Gain => gain(k as i32),
        _ if !c.choices.is_empty() => c.choices[(k * c.choices.len() >> 7).min(c.choices.len() - 1)].clone(),
        Style::Middle if k != 64 => format!("{:+}", k as i32 - 64),
        Style::Middle => "0".into(),
        Style::Plain => k.to_string(),
    }
}

/// 0 = OFF, else (k - 96) x 12 / 31 dB, rounded to a tenth.
fn gain(k: i32) -> String {
    if k <= 0 {
        return "OFF".into();
    }
    let tenths = ((k - 96).abs() * 120 + 15) / 31;
    let sign = match (tenths, k < 96) {
        (0, _) => "",
        (_, true) => "-",
        _ => "+",
    };
    format!("{sign}{}.{}", tenths / 10, tenths % 10)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn show(machine: u8, place: &str, v: u8) -> String {
        let p = Catalog::embedded().machine(machine).unwrap().params.iter().find(|p| p.knob.as_deref() == Some(place)).unwrap();
        text(ctl(machine, p.record).unwrap(), (v as u16) << 8)
    }

    #[test]
    fn the_texts_are_the_dn2s() {
        // FASCIA TYPA: six names over a record of 0..120
        assert_eq!((show(36, "1A", 0), show(36, "1A", 120), show(36, "1A", 60)), ("STRIKE".into(), "TZFM".into(), "DUST".into()));
        // a knob with a middle, one over 0..120
        assert_eq!((show(41, "1E", 64), show(41, "1E", 0), show(41, "1E", 127)), ("0".into(), "-64".into(), "+63".into()));
        assert_eq!((show(41, "1A", 60), show(41, "1A", 120)), ("0".into(), "+63".into()));
        // CONTACT: a gain, and a knob that does nothing yet
        assert_eq!((show(43, "1B", 0), show(43, "1B", 96), show(43, "1B", 127), show(43, "1B", 1)), ("OFF".into(), "0.0".into(), "+12.0".into(), "-36.8".into()));
        assert_eq!(show(43, "1C", 50), "--");
        assert_eq!(show(37, "1C", 110), "110");
        assert!(ctl(57, 239).is_none());
    }
}
