//! The routing matrix: 21 DN2 stereo buses (sources) onto 21 stereo plugin outputs, all 42 of the DN2's channels as
//! Elektron's plugin offers them (REAPER lists it "8->42ch").
//!
//! By default every bus has its own output, in the DN2's order: MAIN, T1..T16, DELAY, REVERB, CHORUS, IN. Ableton
//! documents 16 stereo outputs as the most Live uses from one plugin (help.ableton.com, "Using multi-out plug-ins"), so
//! the first 16 carry what Live had before (MAIN, T1..T15) and the matrix puts any bus on them (the User, 2026-12-21:
//! "we need the routing because ableton only support 16, not to limit to 16"). One layout only: a VST3 host cannot change
//! the number of buses (nice-plug's `setBusArrangements` matches the count).

use nice_plug::prelude::*;
use std::sync::Arc;

pub const SOURCES: usize = 21;
pub const OUTPUTS: usize = 21;
/// The outputs Live uses (above).
pub const LIVE_OUTPUTS: usize = 16;
/// MAIN's row.
pub const MAIN_SOURCE: usize = 20;

/// The matrix's rows, in the order the editor shows them.
pub const SOURCE_NAMES: [&str; SOURCES] = [
    "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12", "T13", "T14", "T15", "T16", "IN", "DELAY",
    "REVERB", "CHORUS", "MAIN",
];

/// The left channel of each source among dn2d's 42 (obusb::audio::IN_CHANNEL_NAMES: Main 0/1, T1..T16 2..33,
/// Delay 34/35, Reverb 36/37, Chorus 38/39, Input 40/41). Right = left + 1.
pub const SOURCE_LEFT: [usize; SOURCES] = [2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 40, 34, 36, 38, 0];

/// The plugin's output port names: port 0 is the main output (it plays on the plugin's own track in Live).
pub const OUTPUT_NAMES: [&str; OUTPUTS] = [
    "Out 1", "Out 2", "Out 3", "Out 4", "Out 5", "Out 6", "Out 7", "Out 8", "Out 9", "Out 10", "Out 11", "Out 12",
    "Out 13", "Out 14", "Out 15", "Out 16", "Out 17", "Out 18", "Out 19", "Out 20", "Out 21",
];

/// The default: every bus on its own output, in the DN2's order: MAIN on Out 1, T1..T16 on Out 2..17, DELAY, REVERB,
/// CHORUS on 18..20, IN on 21.
/// Why: inserting the plugin plays the whole DN2 (its main mix, FX included) on its own track at once, and the
/// tracks are ready on the other outputs to be picked up by other tracks' "Audio From". Out 1..16 are what they were
/// when there were 16 (Live's limit), so a Live set keeps them.
pub fn default_route(source: usize) -> u8 {
    match source {
        MAIN_SOURCE => 1,
        s @ 0..=15 => s as u8 + 2, // T1..T16 -> Out 2..17
        17..=19 => source as u8 + 1, // DELAY, REVERB, CHORUS -> Out 18..20
        _ => 21,                   // IN
    }
}

pub fn default_routes() -> [u8; SOURCES] {
    std::array::from_fn(default_route)
}

/// One row of the matrix: which output a source goes to (0 = off). Not automatable; saved with the host's project.
#[derive(Params)]
pub struct Route {
    #[id = "out"]
    pub output: IntParam,
}

impl Route {
    pub fn new(source: usize) -> Route {
        Route {
            output: IntParam::new(format!("{} output", SOURCE_NAMES[source]), default_route(source) as i32, IntRange::Linear { min: 0, max: OUTPUTS as i32 })
                .non_automatable()
                .with_value_to_string(Arc::new(|v| if v <= 0 { "Off".to_string() } else { format!("Out {v}") }))
                .with_string_to_value(Arc::new(parse_output)),
        }
    }
}

fn parse_output(s: &str) -> Option<i32> {
    let t = s.trim().to_ascii_lowercase();
    if t == "off" {
        return Some(0);
    }
    let n: i32 = t.trim_start_matches("out").trim().parse().ok()?;
    (0..=OUTPUTS as i32).contains(&n).then_some(n)
}

/// The current routes, read without allocating (the audio thread).
pub fn read_routes(routes: &[Route; SOURCES]) -> [u8; SOURCES] {
    std::array::from_fn(|s| routes[s].output.value().clamp(0, OUTPUTS as i32) as u8)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn source_channels_match_the_dn2_channel_names() {
        let names = obusb::audio::IN_CHANNEL_NAMES;
        for (s, &l) in SOURCE_LEFT.iter().enumerate() {
            let want = match SOURCE_NAMES[s] {
                "MAIN" => "Main",
                "IN" => "Input",
                "DELAY" => "Delay",
                "REVERB" => "Reverb",
                "CHORUS" => "Chorus",
                t => t,
            };
            assert_eq!(names[l], format!("{want} L"), "source {}", SOURCE_NAMES[s]);
            assert_eq!(names[l + 1], format!("{want} R"));
        }
    }

    #[test]
    fn the_default_routing() {
        let r = default_routes();
        assert_eq!(r[20], 1, "MAIN on Out 1");
        assert_eq!(&r[..16], &(2..=17).collect::<Vec<u8>>()[..], "T1..T16 on Out 2..17");
        assert_eq!(&r[17..20], &[18, 19, 20], "the FX returns on Out 18..20");
        assert_eq!(r[16], 21, "IN on Out 21");
        let mut outs: Vec<u8> = r.to_vec();
        outs.sort();
        assert_eq!(outs, (1..=OUTPUTS as u8).collect::<Vec<_>>(), "every bus on its own output: all 42 channels");
        // what Live sees (Out 1..16) is what it saw when there were 16 outputs
        for (s, &o) in r.iter().enumerate().filter(|(_, &o)| o as usize <= LIVE_OUTPUTS) {
            assert!(s == MAIN_SOURCE || s < 15, "{} on Out {o}", SOURCE_NAMES[s]);
        }
    }

    #[test]
    fn route_values_print_and_parse() {
        let p = Route::new(0);
        assert_eq!(p.output.value(), 2);
        assert_eq!(parse_output("Off"), Some(0));
        assert_eq!(parse_output("Out 16"), Some(16));
        assert_eq!(parse_output("7"), Some(7));
        assert_eq!(parse_output("Out 21"), Some(21));
        assert_eq!(parse_output("Out 22"), None);
        assert_eq!(read_routes(&std::array::from_fn(Route::new)), default_routes());
    }
}
