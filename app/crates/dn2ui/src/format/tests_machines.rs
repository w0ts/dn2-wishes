// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The dn2-wishes machines' texts. Expected values: md_page.c's mu_value compiled natively on dn2-wishes' tables
//! (wishes) and csrc/sampler/fmt.c's formatters read by hand (sampler), 2026-12-17.
use super::sampler::{self, Smp};
use super::wishes;
use super::*;
use obclient::Catalog;

/// The text of record `record` at record value `v` on a track of `machine` (selector choice `choice`).
fn w(machine: u8, choice: Option<usize>, record: i32, v: u16) -> String {
    let c = wishes::ctl(machine, choice, record).unwrap_or_else(|| panic!("no control {record} on {machine}"));
    wishes::text(c, v << 8)
}

#[test]
fn wishes_units_read_their_curves() {
    // ANALOG 2 (51)
    assert_eq!(w(51, None, 242, 99), "101c");
    assert_eq!(w(51, None, 254, 63), "50%");
    assert_eq!(w(51, None, 254, 126), "99%");
    // GLID: OFF at 0, ms, tenths of seconds, seconds, tenths of minutes
    assert_eq!(w(51, None, 245, 0), "OFF");
    assert_eq!(w(51, None, 245, 9), "2ms");
    assert_eq!(w(51, None, 245, 72), "0.2s");
    assert_eq!(w(51, None, 245, 117), "50s");
    assert_eq!(w(51, None, 245, 126), "4.2m");
    // DRONE (52): tenths of cents, hundredths of Hz
    assert_eq!(w(52, None, 256, 117), "6.2c");
    assert_eq!(w(52, None, 260, 0), "OFF");
    assert_eq!(w(52, None, 260, 9), ".08H");
    assert_eq!(w(52, None, 260, 63), "1.4H");
    assert_eq!(w(52, None, 260, 108), "15Hz");
    // SOPHIE (53): ms, tenths of semitones
    assert_eq!(w(53, None, 238, 0), "30ms");
    assert_eq!(w(53, None, 238, 99), "1.5s");
    assert_eq!(w(53, None, 260, 45), "-7.2");
    assert_eq!(w(53, None, 260, 72), "+3.0");
    assert_eq!(w(53, None, 260, 90), "+10");
    // TB-303 (54): a percent from the curve
    assert_eq!(w(54, None, 242, 63), "80%");
    // DRUM (56): balance, dB; its CLAP (choice 1): tenths of ms
    assert_eq!(w(56, Some(0), 256, 0), "-64");
    assert_eq!(w(56, Some(0), 256, 126), "+62");
    assert_eq!(w(56, Some(0), 260, 0), "0dB");
    assert_eq!(w(56, Some(0), 260, 126), "29dB");
    assert_eq!(w(56, Some(1), 256, 9), "4ms");
}

#[test]
fn wishes_choices_semitones_cents_and_waves() {
    assert_eq!(w(51, None, 246, 0), "-24");
    assert_eq!(w(51, None, 246, 54), "+2");
    assert_eq!(w(55, None, 257, 63), "-1c");
    assert_eq!(w(55, None, 257, 72), "+8c");
    // PLAITS' second model is retired: it shows the first
    assert_eq!(w(55, None, 240, 9), "WS");
    assert_eq!(w(55, None, 240, 18), "VA");
    // MONOMACHINE (6): ENGN, a switch, and its WAVE engine's ROM waves
    assert_eq!(w(6, Some(0), 240, 27), "WAVE");
    assert_eq!(w(6, Some(0), 254, 63), "OFF");
    assert_eq!(w(6, Some(0), 254, 72), "ON");
    assert_eq!(w(6, Some(1), 238, 9), "S02");
    assert_eq!(w(6, Some(1), 238, 117), "S31");
    // DRUM's TYPE names its own place
    assert_eq!(w(56, Some(0), 240, 12), "KICK");
    assert_eq!(w(56, Some(0), 240, 13), "CLAP");
    assert_eq!(w(56, Some(0), 240, 99), "TOM");
    // FM+ STAT (18): the listed ratios; FM+ DYN (20): continuous ratios
    assert_eq!(w(18, None, 238, 0), "1/64");
    assert_eq!(w(18, None, 238, 81), "1");
    assert_eq!(w(18, None, 238, 117), "7/2");
    assert_eq!(w(20, None, 238, 27), "0.3");
    assert_eq!(w(20, None, 238, 117), "1.8");
}

#[test]
fn wishes_controls_without_a_unit_keep_wavetones_text() {
    let c = wishes::ctl(6, Some(0), 238).unwrap();
    assert_eq!(c.show, wishes::Show::Stock);
    assert_eq!(wishes::text(c, 0x4000), for_record(238).text(0x4000));
    assert!(wishes::ctl(1, None, 238).is_none(), "WaveTone is no Wishes machine");
}

#[test]
fn sampler_texts() {
    let t = |s, lo, v: u16| sampler::text(s, lo, v << 8);
    assert_eq!(t(Smp::Play, 0, 0), "REV");
    assert_eq!(t(Smp::Play, 0, 32), "REV LOOP");
    assert_eq!(t(Smp::Play, 0, 127), "FWD");
    assert_eq!(t(Smp::Bars, 0, 12), "1");
    assert_eq!(t(Smp::Bars, 0, 13), "2");
    assert_eq!(t(Smp::Bars, 0, 38), "4");
    assert_eq!(t(Smp::Bars, 0, 100), "8");
    let on = |machine, raw| sampler::rule(machine, 240, 0, 100).text(raw);
    for machine in [10, 11] {
        assert_eq!([0x0c00, 0x3200, 0x4b00, 0x4ba5, 0x4b5b].map(|w| on(machine, w)), ["1", "4", "8", "16", "32"]);
        assert_eq!([0x4b40, 0x4ba4, 0x4c00, 0x6400].map(|w| on(machine, w)), ["8"; 4], "any other low byte");
        assert_eq!([0x3ea5, 0x325b, 0x3fa5, 0x645b].map(|w| on(machine, w)), ["4", "4", "16", "32"], "the mark counts in 8's zone");
    }
    assert_eq!([0x4ba5, 0x4b5b].map(|w| on(9, w)), ["8"; 2], "WERP ends at 8");
    assert_eq!(t(Smp::Seg, 4, 4), "1/32");
    assert_eq!(t(Smp::Seg, 4, 44), "1/16");
    assert_eq!(t(Smp::Seg, 4, 124), "1/8");
    assert_eq!(t(Smp::Grid, 0, 23), "4");
    assert_eq!(t(Smp::Grid, 0, 24), "8");
    assert_eq!(t(Smp::Grid, 0, 120), "64");
    assert_eq!(t(Smp::Samp, 0, 0), "OFF");
    assert_eq!(t(Smp::Samp, 0, 5), "5");
    assert_eq!(t(Smp::Slce, 0, 1), "NOTE");
    assert_eq!(t(Smp::Slce, 0, 2), "1");
    assert_eq!(t(Smp::Slce, 0, 127), "63");
    assert_eq!(t(Smp::Slen, 0, 0), "1");
    assert_eq!(t(Smp::Slen, 0, 127), "64");
    assert_eq!(t(Smp::Buf { top: 100 }, 0, 12), "01");
    assert_eq!(t(Smp::Buf { top: 100 }, 0, 13), "02");
    assert_eq!(t(Smp::Buf { top: 100 }, 0, 100), "08");
    assert_eq!(t(Smp::Lev, 0, 100), "100%");
    assert_eq!(t(Smp::Lev, 0, 127), "127%");
}

#[test]
fn sampler_records_by_machine() {
    let r = |m, rec| sampler::rule(m, rec, 0, 127);
    assert_eq!(r(9, 255), Rule::Sample { kind: Smp::Play, lo: 0 }); // WERP's MODE
    assert_eq!(r(8, 255), for_record(255));
    assert_eq!(r(12, 239), Rule::Sample { kind: Smp::Grid, lo: 0 });
    assert_eq!(r(12, 257), Rule::Sample { kind: Smp::Slce, lo: 0 });
    // STRT, LEN, LOOP: FREQ's fine text on ONESHOT (all three) and STRETCH, REPITCH, FLEX (STRT, LEN)
    assert_eq!(r(8, 257), for_record(36));
    assert_eq!(r(10, 239), for_record(36));
    assert_eq!(r(17, 258), for_record(36));
    assert_eq!(r(10, 257), for_record(257));
    assert_eq!(r(13, 258), for_record(258));
    assert_eq!(r(8, 244), for_record(244)); // BUF only on FLEX
}

#[test]
fn perc_shows_its_knob() {
    assert_eq!(sampler::perc_knob(64, 0, 127), "64");
    assert_eq!(sampler::perc_knob(50, 0, 100), "64");
    assert_eq!(sampler::perc_knob(100, 0, 100), "127");
}

#[test]
fn machine_rule_picks_each_machines_texts() {
    let c = Catalog::embedded();
    let p = |m: u8, rec: i32| c.machine(m).unwrap().params.iter().find(|p| p.record == rec).unwrap().clone();
    assert!(matches!(machine_rule(&p(51, 254), 51, false, None), Rule::Wishes(_)));
    assert!(matches!(machine_rule(&p(56, 240), 56, false, Some(7)), Rule::Wishes(_)));
    assert_eq!(machine_rule(&p(8, 254), 8, false, None), Rule::Sample { kind: Smp::Play, lo: 0 });
    assert!(matches!(machine_rule(&c.machine(5).unwrap().params[0], 5, false, Some(0)), Rule::PercKnob { .. }));
    assert_eq!(machine_rule(&p(1, 238), 1, true, None), for_record(238));
}
