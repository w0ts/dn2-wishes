// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Our own tables of the DN2's value names and steps, written from what stock OS 1.12 shows on its screen
//! (measured by running its display rules over every value, 2026-12-17; dn2-app DESIGN.md "Value display").
//! Index = the value (high byte of the wire u16).

/// FM Tone ratio C, and each of B1 / B2 (19 steps).
pub const RATIO_C: [&str; 19] = [
    "0.25", "0.50", "0.75", "1.00", "2.00", "3.00", "4.00", "5.00", "6.00", "7.00", "8.00", "9.00", "10.0", "11.0", "12.0", "13.0", "14.0",
    "15.0", "16.0",
];

/// FM Tone ratio A (36 steps).
pub const RATIO_A: [&str; 36] = [
    "0.25", "0.50", "0.75", "1.00", "1.25", "1.50", "1.75", "2.00", "2.25", "2.50", "2.75", "3.00", "3.25", "3.50", "3.75", "4.00", "4.25",
    "4.50", "4.75", "5.00", "5.50", "6.00", "6.50", "7.00", "7.50", "8.00", "8.50", "9.00", "9.50", "10.0", "11.0", "12.0", "13.0", "14.0",
    "15.0", "16.0",
];

/// LFO multiplier: 12 tempo-synced steps, then the same 12 at a fixed 120 BPM (the screen marks which).
pub const MULT_STEPS: [&str; 12] = ["1", "2", "4", "8", "16", "32", "64", "128", "256", "512", "1k", "2k"];
/// The short multiplier of the 12-step records (84 / 94 / 104): 6 synced, 6 fixed.
pub const MULT_SHORT: [&str; 6] = ["1", "2", "4", "8", "16", "32"];

/// LFO waveforms in the value's order.
pub const WAVES: [&str; 7] = ["TRI", "SINE", "SQR", "SAW", "EXPO", "RAMP", "RAND"];
pub const TRIG_MODES: [&str; 5] = ["FREE", "TRIG", "HOLD", "ONE", "HALF"];
/// FM Tone phase reset.
pub const PHASE_RESET: [&str; 5] = ["OFF", "ALL", "C", "A+B1+B2", "A+B2"];
pub const FILTER_TYPE: [&str; 3] = ["LP", "HP", "OFF"];
pub const PRE_POST_FILTER: [&str; 2] = ["Pre Filter", "Post Filter"];
pub const PRE_POST: [&str; 2] = ["Pre", "Post"];
pub const ENV_MODE: [&str; 2] = ["AHD", "ADSR"];
/// WaveTone: oscillator wave set, oscillator modulation, noise reset.
pub const WT_SET: [&str; 2] = ["Prim.", "Harm."];
pub const WT_MOD: [&str; 4] = ["Off", "Ring Mod", "Ring Mod Fixed", "Hard Sync"];
pub const WT_RESET: [&str; 3] = ["Off", "On", "Random"];
/// Swarmer main octave.
pub const OCTAVE: [&str; 3] = ["-2", "-1", "0"];
/// Compressor ratio.
pub const COMP_RATIO: [&str; 8] = ["1.50", "2.00", "3.00", "4.00", "6.00", "8.00", "16.00", "20.00"];
/// Retrig rate.
pub const RETRIG_RATE: [&str; 17] = ["1/1", "1/2", "1/3", "1/4", "1/5", "1/6", "1/8", "1/10", "1/12", "1/16", "1/20", "1/24", "1/32", "1/40", "1/48", "1/64", "1/80"];

/// Bit reduction, value 1..127, in hundredths (value 0 = OFF). Shown with two decimals below 10, one above.
pub const BIT_REDUCTION: [u16; 127] = [
    1600, 1550, 1500, 1480, 1450, 1420, 1400, 1370, 1340, 1300, 1290, 1260, 1240, 1200, 1180, 1160, 1140, 1110, 1100, 1070, 1050, 1030, 1000,
    985, 964, 944, 924, 900, 886, 867, 849, 831, 813, 800, 779, 762, 746, 730, 714, 700, 684, 669, 655, 641, 627, 614, 600, 588, 575, 563,
    551, 539, 527, 516, 500, 495, 484, 474, 464, 455, 445, 436, 427, 419, 410, 400, 394, 386, 379, 371, 364, 357, 351, 344, 338, 332, 326,
    320, 314, 309, 304, 300, 294, 289, 285, 280, 276, 272, 268, 264, 261, 257, 254, 250, 247, 244, 241, 239, 236, 233, 231, 228, 226, 224,
    222, 220, 218, 216, 214, 212, 211, 209, 208, 206, 205, 203, 202, 201, 200, 188, 175, 163, 150, 138, 125, 113, 100,
];

/// WaveTone oscillator offset at whole values 0..100, in hundredths (the DN2 computes it in floating point, so
/// several whole values read 0.01 below the exact -10 + v / 5; whole hundreds show one decimal).
pub const WAVE_OFFSET: [i16; 101] = [
    -1000, -980, -959, -939, -919, -900, -880, -860, -839, -819, -800, -779, -759, -740, -720, -700, -680, -660, -640, -619, -600, -579, -559, -540, -519, -500, -479, -459, -440, -419, -400, -379, -360, -340, -320, -300, -279, -259, -239, -220, -200, -180, -160, -139, -119, -100, -80, -59, -40, -20, 0, 20, 40, 59, 80, 100, 119, 139, 160, 180, 200, 220, 239, 259, 279, 300, 320, 340, 360, 379, 400, 419, 440, 459, 479, 500, 519, 540, 559, 579, 600, 619, 640, 660, 680, 700, 720, 740, 759, 779, 800, 819, 839, 860, 880, 900, 919, 939, 959, 980, 1000,
];

/// Delay TIME: the whole values (in 128ths of a note, the value + 1) the DN2 names as note lengths.
pub const DELAY_NOTES: [(u16, &str); 14] = [
    (1, "1/128"), (2, "1/64"), (3, "1/64."), (4, "1/32"), (6, "1/32."), (8, "1/16"), (12, "1/16."), (16, "1/8"), (24, "1/8."), (32, "1/4"),
    (48, "1/4."), (64, "1/2"), (96, "1/2."), (128, "1/1"),
];
