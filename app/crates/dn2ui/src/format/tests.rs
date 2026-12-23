// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
use super::*;
use obclient::Catalog;

fn t(record: i32, raw: u16) -> String {
    for_record(record).text(raw)
}

#[test]
fn plain_offset_and_bipolar_numbers() {
    assert_eq!(t(206, 0x0000), "0"); // FM Tone feedback
    assert_eq!(t(207, 0x0000), "-64"); // X-Y mix
    assert_eq!(t(207, 0x7f00), "63");
    assert_eq!(t(200, 0x0700), "8"); // ALGO value 7 = algorithm 8
    assert_eq!(t(266, 0x0000), "1"); // FM Drum ALGO
    assert_eq!(t(77, 0x3c00), "-4"); // LFO fade (Elektron screenshot)
    assert_eq!(t(81, 0x2700), "39"); // start phase (Elektron screenshot)
}

#[test]
fn two_decimal_values_truncate_and_keep_a_tiny_value_visible() {
    assert_eq!(t(36, 0x0000), "0.00"); // filter frequency
    assert_eq!(t(36, 0x0001), "0.01");
    assert_eq!(t(36, 0x0006), "0.02");
    assert_eq!(t(36, 0x7fff), "127.99");
    // TUNE: -60.00 .. 60.00 around 64
    assert_eq!(t(263, 0x0400), "-60.00");
    assert_eq!(t(263, 0x4000), "0.00");
    assert_eq!(t(263, 0x7c00), "60.00");
    assert_eq!(t(263, 0x3fff), "-0.01");
    assert_eq!(t(263, 0x0401), "-59.99");
    // LFO depth: (raw / 256 - 64) x 2
    assert_eq!(t(83, 0x0000), "-128.00");
    assert_eq!(t(83, 0x4000), "0.00");
    assert_eq!(t(83, 0x7fff), "127.99");
    // harmonics: 63 is the centre
    assert_eq!(t(204, 0x2500), "-26.00");
    assert_eq!(t(204, 0x3f00), "0.00");
    assert_eq!(t(204, 0x3f01), "0.01");
    assert_eq!(t(204, 0x5900), "26.00");
}

#[test]
fn elektron_screenshot_values_round_trip() {
    // (record, text): filter frequency, FM Drum sweep time, operator C wave, LFO speed, tune, LFO depth, FM Drum ratio
    for (rec, s) in [(36, "26.77"), (264, "15.67"), (267, "0.00"), (75, "46.96"), (263, "-36.00"), (83, "41.85"), (273, "0.500"), (273, "0.144")] {
        let r = for_record(rec);
        let raw = parse(r, s, 0, 127, None).unwrap_or_else(|| panic!("{rec} {s}"));
        assert_eq!(r.text(raw), s, "record {rec}");
    }
    // FM Tone defaults: ratios 1.00, offsets 0.000
    assert_eq!(t(202, 0x0300), "1.00");
    assert_eq!(t(201, 0x0300), "1.00");
    assert_eq!(t(203, 0x0078), "1.00/1.00");
    assert_eq!(t(208, 0x4000), "0.000");
    // FM Drum: body decay at 127 is INF, multiplier "x 2"
    assert_eq!(t(280, 0x7f00), "INF");
    assert_eq!(t(76, 0x0100), "x 2");
}

#[test]
fn fm_tone_ratio_lists_and_the_b_pair() {
    assert_eq!(t(201, 0), "0.25");
    assert_eq!(t(201, 0x1200), "16.0");
    assert_eq!(t(202, 0x0900), "2.50");
    assert_eq!(t(202, 0x1200), "4.75");
    assert_eq!(t(202, 0x1b00), "9.00");
    assert_eq!(t(202, 0x2300), "16.0");
    // B: index = raw >> 1 over 19 x 19 pairs; the faster-moving ratio is printed first
    assert_eq!(t(203, 0x0002), "0.50/0.25");
    assert_eq!(t(203, 0x0026), "0.25/0.50");
    assert_eq!(t(203, 0x02d0), "16.0/16.0");
    assert_eq!(t(203, 0x02d2), "ERR/ERR");
}

#[test]
fn ratio_offsets_pan_and_sends() {
    assert_eq!(t(208, 0x0000), "-1.000");
    assert_eq!(t(208, 0x0040), "-0.997");
    assert_eq!(t(208, 0x0042), "-0.996");
    assert_eq!(t(208, 0x3fff), "-0.001");
    assert_eq!(t(208, 0x6000), "+0.500");
    assert_eq!(t(208, 0x7fff), "+0.999");
    assert_eq!(t(71, 0x0000), "L64");
    assert_eq!(t(71, 0x3f00), "L1");
    assert_eq!(t(71, 0x3f01), "L0");
    assert_eq!(t(71, 0x4000), "CEN");
    assert_eq!(t(71, 0x4001), "R0");
    assert_eq!(t(71, 0x7f00), "R63");
    assert_eq!(t(68, 0x0000), "OFF");
    assert_eq!(t(68, 0x0001), "0");
    assert_eq!(t(68, 0x2000), "32");
}

#[test]
fn fm_drum_specials() {
    assert_eq!(t(271, 0x0000), "0.0");
    assert_eq!(t(271, 0x0001), "0.1");
    assert_eq!(t(271, 0x0008), "0.0");
    assert_eq!(t(271, 0x001a), "0.1");
    assert_eq!(t(271, 0x7f00), "127.0");
    assert_eq!(t(273, 0x0000), "0.001");
    assert_eq!(t(273, 0x0041), "0.064");
    assert_eq!(t(273, 0x03ff), "0.999");
    assert_eq!(t(273, 0x0400), "1.0");
    assert_eq!(t(273, 0x0401), "1.001");
    assert_eq!(t(273, 0x2801), "10.00");
    assert_eq!(t(273, 0x2840), "10.06");
    assert_eq!(t(273, 0x3fff), "15.99");
    assert_eq!(t(273, 0x7f00), "31.75");
}

#[test]
fn names_infinities_and_tables() {
    assert_eq!(t(79, 0x0000), "TRI");
    assert_eq!(t(79, 0x0600), "RAND");
    assert_eq!(t(82, 0x0400), "HALF");
    assert_eq!(t(226, 0x0300), "A+B1+B2");
    assert_eq!(t(76, 0x0b00), "x 2k");
    assert_eq!(t(76, 0x0c00), "x 1 F");
    assert_eq!(t(84, 0x0600), "x 1 F");
    assert_eq!(t(64, 0x7f00), "INF");
    assert_eq!(t(64, 0x7e00), "126");
    assert_eq!(t(63, 0x7f00), "NOTE");
    assert_eq!(t(124, 0x0000), "1");
    assert_eq!(t(124, 0x7f00), "INF");
    assert_eq!(t(301, 0x0000), "OFF");
    assert_eq!(t(301, 0x0100), "16.0");
    assert_eq!(t(301, 0x1800), "9.85");
    assert_eq!(t(301, 0x7f00), "1.00");
    assert_eq!(t(116, 0x4000), "100");
    assert_eq!(t(116, 0x7f00), "198");
    assert_eq!(t(153, 0x0500), "0.9dB");
    assert_eq!(t(153, 0x7f00), "24.0dB");
    assert_eq!(t(246, 0x0000), "-10.0");
    assert_eq!(t(246, 0x0001), "-9.99");
    assert_eq!(t(246, 0x31ff), "-0.00");
    assert_eq!(t(246, 0x6300), "9.80");
    assert_eq!(t(35, 0x3f00), "OFF");
    assert_eq!(t(35, 0x4000), "ON");
    // a record without a known rule shows the plain number
    assert_eq!(t(9999, 0x2000), "32");
}

#[test]
fn typed_text_finds_its_value() {
    let pan = for_record(71);
    assert_eq!(parse(pan, "CEN", 0, 127, None), Some(0x4000));
    assert_eq!(parse(pan, "l12", 0, 127, None), Some(0x3400));
    assert_eq!(parse(pan, "R 5", 0, 127, None), Some(0x4500));
    let wave = for_record(79);
    assert_eq!(parse(wave, "saw", 0, 6, None), Some(0x0300));
    let mult = for_record(76);
    assert_eq!(parse(mult, "x 4 F", 0, 23, None), Some(0x0e00));
    assert_eq!(parse(mult, "x 4", 0, 23, None), Some(0x0200));
    // the nearest value when the text is not shown exactly
    assert_eq!(parse(for_record(202), "2.6", 0, 35, None), Some(0x0900));
    assert_eq!(parse(for_record(207), "-70", 0, 127, None), Some(0x0000));
    assert_eq!(parse(wave, "nope", 0, 6, None), None);
    // every coarse value of every rule reads back to itself (lists, numbers, names)
    for rec in [36, 63, 64, 68, 71, 75, 76, 77, 79, 83, 200, 201, 202, 204, 206, 207, 208, 226, 263, 266, 271, 273, 280, 301] {
        let r = for_record(rec);
        for v in 0..=127u16 {
            let raw = v << 8;
            let s = r.text(raw);
            let back = parse(r, &s, 0, 127, None).unwrap();
            assert_eq!(r.text(back), s, "record {rec} value {v}");
        }
    }
}

#[test]
fn stock_machines_use_their_records_and_other_engines_keep_numbers() {
    let c = Catalog::embedded();
    let algo = c.track_params(0, None).params.iter().find(|p| p.short == "ALGO").unwrap().clone();
    assert_eq!(rule_for(&algo, true), Rule::Plus1);
    assert_eq!(rule_for(&algo, false), Rule::Int);
    assert_eq!(rule_for(c.common(0x52).unwrap(), true), Rule::Dest);
    assert_eq!(rule_for(c.common(0x4a).unwrap(), true), Rule::Pan);
}

#[test]
fn delay_time_names_note_lengths_and_counts_128ths() {
    // stock 1.12 over every wire value in a booted snapshot (2026-12-17): value + 1, notes by name
    assert_eq!(t(113, 0x0000), "1/128");
    assert_eq!(t(113, 0x0080), "1.50");
    assert_eq!(t(113, 0x0400), "5.00");
    assert_eq!(t(113, 0x0b00), "1/16.");
    assert_eq!(t(113, 0x0b01), "12.00");
    assert_eq!(t(113, 0x1f00), "1/4");
    assert_eq!(t(113, 0x2700), "40.00");
    assert_eq!(t(113, 0x7f00), "1/1");
    assert_eq!(t(113, 0x7fff), "128.99");
    let r = for_record(113);
    assert_eq!(parse(r, "1/8", 0, 127, None), Some(0x0f00));
    assert_eq!(parse(r, "40", 0, 127, None), Some(0x2700));
}
