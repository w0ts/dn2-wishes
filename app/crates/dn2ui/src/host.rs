// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Where the screens run: in the app's own window, or as the plugin's editor inside a host (Live ...). The plugin
//! brings its own audio (the host's callback) and its own page (the routing, the song's project). Embedded: inside a
//! panel of another egui app, which keeps its own look, fonts, keys and window.

use obaudio::meters::Meters;
use crate::strips::MuteSolo;
use crate::view::Sel;
use obaudio::mix::{master_gain, track_gains, MixGains, MASTER_UNITY};
use std::sync::{Arc, Mutex};

/// What the plugin keeps while its window is closed, and in the song.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Kept {
    pub ms: MuteSolo,
    /// MASTER's fader position, 0..1.
    pub master: f32,
    pub view: Sel,
}

impl Default for Kept {
    fn default() -> Self {
        Kept { ms: MuteSolo::default(), master: MASTER_UNITY, view: Sel::Track(0) }
    }
}

impl Kept {
    /// The audio's gains for these mutes, solos and level.
    pub fn apply(&self, mix: &MixGains) {
        mix.set_tracks(track_gains(&self.ms.mute, &self.ms.solo));
        mix.set_master(master_gain(self.master));
    }
}

/// What the plugin draws in our window, and what its audio shares with it.
pub trait PluginSide: Send {
    /// The DN2's channel peaks, written by the plugin's audio callback (the strips' meters).
    fn meters(&self) -> Arc<Meters>;
    /// The strips' MUTE / SOLO and the MASTER level, read by the plugin's audio callback.
    fn mix(&self) -> Arc<MixGains>;
    fn kept(&self) -> Kept;
    /// Called every frame: cheap when nothing changed.
    fn keep(&self, k: Kept);
    /// The undo history: it outlives the window.
    fn past(&self) -> Arc<Mutex<crate::history::Past>>;
    /// Something only the person can answer (drawn as a line under the title bar until it is answered).
    fn needs_answer(&self) -> bool;
    /// The lines and buttons of that question.
    fn answer_ui(&mut self, ui: &mut egui::Ui);
    /// The PLUGIN window: the routing, the song's project, the link.
    fn page(&mut self, ui: &mut egui::Ui);
}

/// What another egui app gives the editor it draws in one of its own panels. Every method has a default: an app with
/// no DN2 audio of its own gives nothing (dark meters, the strips' mix unused, a fresh undo history).
pub trait EmbedSide: Send {
    /// The DN2's channel peaks, when the embedding app plays the DN2's audio (the strips' meters).
    fn meters(&self) -> Option<Arc<Meters>> {
        None
    }
    /// The strips' MUTE / SOLO and the MASTER level, when the embedding app's audio follows them.
    fn mix(&self) -> Option<Arc<MixGains>> {
        None
    }
    /// The strips and the shown page when the editor opens again.
    fn kept(&self) -> Kept {
        Kept::default()
    }
    /// Called every frame: cheap when nothing changed.
    fn keep(&self, _k: Kept) {}
    /// The undo history, if it should outlive the editor.
    fn past(&self) -> Arc<Mutex<crate::history::Past>> {
        Arc::default()
    }
}

pub enum Host {
    /// The app's own window: the app plays the sound itself (the monitor) and keeps its settings.
    Window,
    Plugin(Box<dyn PluginSide>),
    /// Inside another egui app's panel (opt-in): the editor's look applies only to its own `Ui` and its own windows,
    /// the context's style, theme and fonts stay the app's, its keys act only while the pointer is over it, and it
    /// sends no viewport commands. No monitor, no USB-mode switch, no settings file written.
    Embedded(Box<dyn EmbedSide>),
}

impl Host {
    pub fn is_plugin(&self) -> bool {
        matches!(self, Host::Plugin(_))
    }

    /// The app's own window: it owns the viewport, the settings file and the sound.
    pub fn is_window(&self) -> bool {
        matches!(self, Host::Window)
    }

    pub fn is_embedded(&self) -> bool {
        matches!(self, Host::Embedded(_))
    }
}
