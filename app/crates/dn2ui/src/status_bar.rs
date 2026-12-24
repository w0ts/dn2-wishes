// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The bottom status line's text, decided apart from drawing so the stock-firmware rule can be tested: on a DN2 that
//! has not answered Wishes (stock 1.12, or not asked yet), the Wishes features it lacks (USB MODE, live control, the
//! kit store) are expected to be missing, so nothing is said about them (the User, 2026-12-21: "when connected to dn2
//! stock it should not display an error message at the bottom"). The app's own notes always show; a lost link shows in
//! the header and the body.

/// How a segment is drawn.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Tone {
    Dim,
    Warn,
    Ok,
}

/// What the status line is made of this frame.
pub struct StatusInput<'a> {
    /// The link is up (`Some`, with the wishes poll's summary) or not (`None`).
    pub link: Option<&'a str>,
    /// What the DN2 said to Wishes' LIVE STATUS: `Some(true)` Wishes, `Some(false)` stock, `None` not known yet.
    pub firmware: Option<bool>,
    /// The app's own note (a setting not saved, a note played, ...).
    pub note: &'a str,
    /// AUTO USB MODE is on, and the keeper's last words (empty: starting).
    pub auto_usb: bool,
    pub keeper: &'a str,
    /// Live control's last refusal or failure; empty when all is well.
    pub live: &'a str,
    /// The kit store's last outcome, and whether it was a success.
    pub kit: &'a str,
    pub kit_ok: bool,
}

/// The segments, left to right.
pub fn segments(s: &StatusInput) -> Vec<(String, Tone)> {
    let wishes = s.firmware == Some(true);
    let head = match (s.link, s.firmware) {
        (None, _) => "wishes values: waiting for the link".to_string(),
        (Some(_), Some(false)) => "Stock firmware".to_string(),
        (Some(_), None) => "checking the DN2's firmware…".to_string(),
        // empty when every value is read: nothing to say
        (Some(summary), Some(true)) => summary.to_string(),
    };
    let mut parts = vec![(head, Tone::Dim), (s.note.to_string(), Tone::Dim)];
    // the rest is about Wishes' own commands: said only to a DN2 that runs Wishes
    if wishes {
        if s.auto_usb {
            parts.push((if s.keeper.is_empty() { "USB MODE: starting" } else { s.keeper }.to_string(), Tone::Dim));
        }
        parts.push((plain(s.live), Tone::Warn));
        parts.push((plain(s.kit), if s.kit_ok { Tone::Ok } else { Tone::Warn }));
    }
    let mut out: Vec<(String, Tone)> = Vec::new();
    for (text, tone) in parts {
        if text.is_empty() || out.iter().any(|(t, _)| t.trim_start_matches("·  ") == text) {
            continue;
        }
        let text = if out.is_empty() { text } else { format!("·  {text}") };
        out.push((text, tone));
    }
    out
}

/// A worker's message in plain words: the DN2's MIDI port missing is one short sentence, not the port lists.
fn plain(msg: &str) -> String {
    if msg.contains("no MIDI port") {
        "The DN2's MIDI port is not there: live control is off".to_string()
    } else {
        msg.to_string()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// What the User saw on a stock DN2 (2026-12-21).
    fn seen(firmware: Option<bool>) -> StatusInput<'static> {
        StatusInput {
            link: Some("wishes values: 16 tracks"),
            firmware,
            note: "",
            auto_usb: true,
            keeper: "this firmware build has no USB MODE command, or refused it (status 2; Wishes 2.0 needed)",
            live: "DN2: LIVE refused (Wishes older than live protocol 15?)",
            kit: "DN2: command 92 refused its arguments (status 2)",
            kit_ok: false,
        }
    }

    fn text(v: &[(String, Tone)]) -> String {
        v.iter().map(|s| s.0.as_str()).collect::<Vec<_>>().join(" ")
    }

    #[test]
    fn stock_firmware_says_stock_and_nothing_about_what_wishes_would_add() {
        let v = segments(&seen(Some(false)));
        assert_eq!(v, vec![("Stock firmware".to_string(), Tone::Dim)]);
        assert!(v.iter().all(|s| s.1 == Tone::Dim), "no orange on stock");
        for w in ["USB MODE", "LIVE", "refused", "status 2", "Wishes"] {
            assert!(!text(&v).contains(w), "{w} on stock: {}", text(&v));
        }
    }

    #[test]
    fn before_the_answer_nothing_flashes_either() {
        let v = segments(&seen(None));
        assert_eq!(v.len(), 1);
        assert!(v[0].0.contains("checking"));
    }

    #[test]
    fn on_wishes_every_message_still_shows() {
        let v = segments(&seen(Some(true)));
        let t = text(&v);
        assert!(t.starts_with("wishes values: 16 tracks"));
        assert!(t.contains("USB MODE") && t.contains("LIVE refused") && t.contains("command 92"));
        assert_eq!(v.iter().filter(|s| s.1 == Tone::Warn).count(), 2);
    }

    #[test]
    fn the_apps_own_note_shows_on_stock_too() {
        let mut s = seen(Some(false));
        s.note = "settings not saved: disk full";
        assert!(text(&segments(&s)).contains("settings not saved"));
    }

    #[test]
    fn a_missing_midi_port_is_one_plain_sentence() {
        let mut s = seen(Some(true));
        let raw = "DN2: MIDI: no MIDI port with \"Elektron Digitone II\" in its name (outputs: [\"FM1-620C\"], inputs: [\"FM1-620C\"])";
        s.live = raw;
        s.kit = raw;
        let t = text(&segments(&s));
        assert!(t.contains("The DN2's MIDI port is not there"), "{t}");
        assert!(!t.contains("FM1-620C") && !t.contains("outputs"), "{t}");
        assert_eq!(t.matches("MIDI port").count(), 1, "said once: {t}");
    }

    #[test]
    fn nothing_said_when_every_value_is_read() {
        let s = StatusInput { link: Some(""), firmware: Some(true), note: "", auto_usb: false, keeper: "", live: "", kit: "", kit_ok: true };
        assert!(segments(&s).is_empty());
    }

    #[test]
    fn without_a_link_it_waits() {
        let mut s = seen(Some(false));
        s.link = None;
        assert_eq!(segments(&s)[0].0, "wishes values: waiting for the link");
    }
}
