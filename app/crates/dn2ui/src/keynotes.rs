// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The computer keyboard as a MIDI keyboard (the User, 2026-12-20): the bottom row Z..M the white keys C..B, the row
//! above S D G H J the black ones, comma / period one octave down / up, space C of the current octave. A note sounds
//! while its key is held. The notes go to the DN2's active track as live control's 53 PLAY (`play_live`), no MIDI
//! channel involved.

use std::collections::HashMap;

/// C4 = MIDI note 60 (octave 4).
pub const OCTAVE_DEFAULT: i8 = 4;
/// Octaves 0..=8: the top B (8 * 12 + 12 + 11 = 119) stays in MIDI's range.
const OCTAVE_RANGE: (i8, i8) = (0, 8);

/// A key's semitone above C, by physical key.
pub fn semitone(key: egui::Key) -> Option<u8> {
    use egui::Key::*;
    Some(match key {
        Z | Space => 0,
        S => 1,
        X => 2,
        D => 3,
        C => 4,
        V => 5,
        G => 6,
        B => 7,
        H => 8,
        N => 9,
        J => 10,
        M => 11,
        _ => return None,
    })
}

/// What a key did.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NoteAct {
    On(u8),
    Off(u8),
    /// The octave changed (shown in the status line).
    Octave(i8),
}

pub struct KeyNotes {
    octave: i8,
    /// The note each held key plays: released with the note it started, even when the octave changed meanwhile.
    held: HashMap<egui::Key, u8>,
}

impl Default for KeyNotes {
    fn default() -> Self {
        KeyNotes { octave: OCTAVE_DEFAULT, held: HashMap::new() }
    }
}

impl KeyNotes {
    pub fn octave(&self) -> i8 {
        self.octave
    }

    /// One key event; `None` for a key that is not the keyboard's. A repeat of a held key does nothing.
    pub fn key(&mut self, key: egui::Key, pressed: bool) -> Option<NoteAct> {
        if matches!(key, egui::Key::Comma | egui::Key::Period) {
            if !pressed {
                return None;
            }
            let step = if key == egui::Key::Comma { -1 } else { 1 };
            self.octave = (self.octave + step).clamp(OCTAVE_RANGE.0, OCTAVE_RANGE.1);
            return Some(NoteAct::Octave(self.octave));
        }
        let s = semitone(key)?;
        if pressed {
            if self.held.contains_key(&key) {
                return None;
            }
            let note = (self.octave as u8 + 1) * 12 + s;
            self.held.insert(key, note);
            Some(NoteAct::On(note))
        } else {
            self.held.remove(&key).map(NoteAct::Off)
        }
    }

    /// Every held note, released (the window lost the keyboard): their NOTE OFFs to send.
    pub fn release_all(&mut self) -> Vec<u8> {
        let mut notes: Vec<u8> = self.held.drain().map(|(_, n)| n).collect();
        notes.sort_unstable();
        notes.dedup();
        notes
    }
}

/// A note's name for the status line: 60 = "C4".
pub fn note_name(note: u8) -> String {
    const NAMES: [&str; 12] = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];
    format!("{}{}", NAMES[(note % 12) as usize], note as i16 / 12 - 1)
}

#[cfg(test)]
mod tests {
    use super::*;
    use egui::Key;

    #[test]
    fn the_bottom_rows_play_an_octave_from_c4() {
        let mut k = KeyNotes::default();
        assert_eq!(k.key(Key::Z, true), Some(NoteAct::On(60)));
        assert_eq!(k.key(Key::Z, true), None, "a repeat plays nothing");
        assert_eq!(k.key(Key::S, true), Some(NoteAct::On(61)));
        assert_eq!(k.key(Key::M, true), Some(NoteAct::On(71)));
        assert_eq!(k.key(Key::Z, false), Some(NoteAct::Off(60)));
        assert_eq!(k.key(Key::Q, true), None);
        assert_eq!(note_name(60), "C4");
        assert_eq!(note_name(61), "C#4");
    }

    #[test]
    fn octave_keys_move_and_a_held_note_ends_as_it_started() {
        let mut k = KeyNotes::default();
        assert_eq!(k.key(Key::Space, true), Some(NoteAct::On(60)));
        assert_eq!(k.key(Key::Period, true), Some(NoteAct::Octave(5)));
        assert_eq!(k.key(Key::Space, false), Some(NoteAct::Off(60)));
        assert_eq!(k.key(Key::Space, true), Some(NoteAct::On(72)));
        for _ in 0..12 {
            k.key(Key::Comma, true);
        }
        assert_eq!(k.octave(), 0);
        for _ in 0..12 {
            k.key(Key::Period, true);
        }
        assert_eq!(k.octave(), 8);
        assert_eq!(k.release_all(), vec![72]);
        assert_eq!(k.release_all(), Vec::<u8>::new());
    }
}
