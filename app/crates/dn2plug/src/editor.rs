//! The plugin's own part of the window (crates/dn2ui draws the rest): the song's project and its questions, the link's
//! state, the latency reported, and the routing matrix (21 sources x Off + 21 outputs).

use crate::kept::Strips;
use crate::routing::{Route, OUTPUTS, SOURCES, SOURCE_NAMES};
use crate::song::{Answer, Phase, Song};
use crate::status::{LinkState, Status};
use crate::Dn2Params;
use dn2ui::host::{Kept, PluginSide};
use dn2ui::theme;
use nice_plug::context::gui::GuiContext;
use nice_plug::prelude::*;
use egui::{self, Color32, RichText};
use nice_plug_egui::widgets;
use obaudio::meters::Meters;
use obaudio::mix::MixGains;
use std::sync::atomic::Ordering::Relaxed;
use std::sync::{Arc, Mutex};

pub struct Side {
    pub params: Arc<Dn2Params>,
    pub status: Arc<Status>,
    pub strips: Arc<Strips>,
    pub gui: GuiContext,
}

impl PluginSide for Side {
    fn meters(&self) -> Arc<Meters> {
        self.strips.meters.clone()
    }

    fn mix(&self) -> Arc<MixGains> {
        self.strips.mix.clone()
    }

    fn kept(&self) -> Kept {
        self.strips.get()
    }

    fn keep(&self, k: Kept) {
        self.strips.set(k);
    }

    fn past(&self) -> Arc<Mutex<dn2ui::history::Past>> {
        self.strips.past.clone()
    }

    fn needs_answer(&self) -> bool {
        let song = &self.params.song.0;
        song.asking() || matches!(song.phase(), Phase::Ask | Phase::Hold(_))
    }

    fn answer_ui(&mut self, ui: &mut egui::Ui) {
        song_lines(ui, &self.params.song.0);
    }

    fn page(&mut self, ui: &mut egui::Ui) {
        status_lines(ui, &self.status);
        if !self.needs_answer() {
            song_lines(ui, &self.params.song.0);
        }
        ui.separator();
        let setter = self.gui.param_setter();
        ui.horizontal(|ui| {
            ui.label("Safety buffer (USB delivery gaps):");
            ui.add(widgets::ParamSlider::for_param(&self.params.safety_ms, &setter));
        });
        ui.horizontal(|ui| {
            ui.label("The DN2 follows the host:");
            ui.add(widgets::ParamSlider::for_param(&self.params.follow, &setter));
            ui.label("shifted by");
            ui.add(widgets::ParamSlider::for_param(&self.params.shift_ms, &setter));
        });
        ui.horizontal(|ui| {
            ui.label("Tight starts:");
            ui.add(widgets::ParamSlider::for_param(&self.params.tight, &setter))
                .on_hover_text("On: the DN2 comes in on the host's first beat, for 36 ms more latency. Off: it comes in on the next bar after play; loop jumps stay on time.");
        });
        follow_line(ui, &self.params, &self.status);
        ui.separator();
        matrix(ui, &self.params.routes, &setter);
    }
}

/// Total Recall: what the song holds, and the questions only the person can answer.
fn song_lines(ui: &mut egui::Ui, song: &Song) {
    let buttons: &[(&str, Answer)] = match song.phase() {
        Phase::Follow | Phase::Load { .. } => {
            let line = song.line();
            if !line.is_empty() {
                ui.label(format!("Project: {line}"));
            }
            if !song.asking() {
                return;
            }
            &[("Stop waiting", Answer::Stop)]
        }
        Phase::Ask => {
            ui.label(RichText::new("THE DN2 HOLDS ANOTHER PROJECT THAN THIS SONG").strong());
            ui.label("Loading keeps a snapshot of the DN2's project first. With Wishes on the DN2, inserts, send page 2, tuning and the sample list\nare not loaded: they stay from the project before. If you save it on the DN2, use a NEW slot.");
            ui.label(RichText::new("LOAD THE SONG'S PROJECT?").strong());
            &[("YES", Answer::Yes), ("NO", Answer::No)]
        }
        Phase::Hold(why) => {
            ui.label(RichText::new(why).color(Color32::from_rgb(230, 160, 40)));
            &[("Load the song's project into the DN2", Answer::Recall), ("Put the DN2's project into the song", Answer::TakeDn2)]
        }
    };
    ui.horizontal(|ui| {
        for (text, answer) in buttons {
            if ui.button(*text).clicked() {
                song.answer(*answer);
            }
        }
    });
}

fn status_lines(ui: &mut egui::Ui, st: &Status) {
    let (line, colour) = match st.state() {
        LinkState::Idle => ("Not active (the host has not started the plugin)".to_string(), Color32::GRAY),
        LinkState::OtherInstance => ("Another Wishes plugin is active: this one is silent. Remove it or use the other one.".to_string(), Color32::from_rgb(230, 160, 40)),
        LinkState::Connecting => ("Reaching dn2d ...".to_string(), Color32::GRAY),
        LinkState::NoDn2d => (crate::status::no_dn2d_line(&st.error()), Color32::from_rgb(220, 80, 80)),
        LinkState::Connected => (format!("dn2d connected (pid {})", st.dn2d_pid.load(Relaxed)), Color32::from_rgb(90, 190, 110)),
    };
    ui.label(RichText::new(line).color(colour));
    if st.state() == LinkState::Connected {
        let dev = st.device();
        ui.label(if dev.is_empty() { "DN2: not connected (dn2d looks for it every 2 s)".to_string() } else { format!("DN2: {dev}") });
        let stream = match (st.streaming.load(Relaxed), st.running.load(Relaxed)) {
            (true, true) => "streaming, playing".to_string(),
            (true, false) => "streaming, filling the buffer".to_string(),
            (false, _) => {
                let e = st.error();
                if e.is_empty() { "not streaming".to_string() } else { format!("not streaming: {e}") }
            }
        };
        ui.label(format!("Audio: {stream}"));
    }
    ui.label(format!(
        "Overruns {} ({} frames lost), underruns {}, backlogs dropped {}",
        st.overruns.load(Relaxed),
        st.lost_frames.load(Relaxed),
        st.underruns.load(Relaxed),
        st.backlogs.load(Relaxed)
    ));
    let (lat, rate, block) = (st.latency_samples.load(Relaxed), st.host_rate.load(Relaxed), st.max_block.load(Relaxed));
    if rate > 0 {
        ui.label(format!(
            "Latency reported to the host: {lat} samples ({:.1} ms at {rate} Hz, host block {block}): the ring's fill target + the resampler",
            lat as f64 * 1000.0 / rate as f64
        ));
    }
}

/// What the DN2 does with the host's tempo and transport.
fn follow_line(ui: &mut egui::Ui, params: &Dn2Params, st: &Status) {
    let trip = st.trip.load(Relaxed) as f64 / 48.0;
    let line = match (params.follow.value(), st.following.load(Relaxed)) {
        (false, _) => "The DN2 keeps its own tempo. Changing this changes the latency.".to_string(),
        (true, _) if st.state() == LinkState::Connected && !st.may_follow.load(Relaxed) => "Switched off for now: not tried on a DN2 yet".to_string(),
        (true, _) if trip == 0.0 => "Waiting for the DN2 (its pattern starts with the host, on a bar line)".to_string(),
        (true, playing) => {
            let how = if st.trip_measured.load(Relaxed) { "measured" } else { "usual value: the DN2 is within 0.5 ms" };
            let late = st.late_starts.load(Relaxed);
            let late = if late > 0 { format!(", {late} late starts") } else { String::new() };
            format!("{}, USB round trip {trip:.1} ms ({how}){late}", if playing { "Playing with the host" } else { "Stopped with the host" })
        }
    };
    ui.label(line);
}

/// One crossing of the matrix, drawn (the font has no round marks).
fn cell(ui: &mut egui::Ui, source: &str, output: i32, on: bool) -> egui::Response {
    let (rect, r) = ui.allocate_exact_size(egui::vec2(26.0, 16.0), egui::Sense::click());
    let name = if output == 0 { format!("{source} off") } else { format!("{source} to Out {output}") };
    r.widget_info(|| egui::WidgetInfo::selected(egui::Role::RadioButton, true, on, &name));
    let stroke = egui::Stroke::new(1.0, if r.hovered() { theme::TEXT } else { theme::LINE });
    let fill = if on { theme::ACCENT } else { Color32::TRANSPARENT };
    ui.painter().rect(rect.shrink2(egui::vec2(3.0, 2.0)), 3.0, fill, stroke, egui::StrokeKind::Inside);
    r.on_hover_text(name)
}

fn matrix(ui: &mut egui::Ui, routes: &[Route; SOURCES], setter: &ParamSetter) {
    ui.label("Routing: each DN2 bus to one output (buses on the same output are summed). Out 1 plays on this track.");
    egui::Grid::new("routing").spacing([4.0, 3.0]).striped(true).show(ui, |ui| {
        ui.label("");
        ui.label("Off");
        for o in 1..=OUTPUTS {
            ui.label(format!("{o}"));
        }
        ui.end_row();
        for (s, route) in routes.iter().enumerate() {
            ui.label(SOURCE_NAMES[s]);
            let cur = route.output.value();
            for o in 0..=OUTPUTS as i32 {
                if cell(ui, SOURCE_NAMES[s], o, o == cur).clicked() && o != cur {
                    setter.begin_set_parameter(&route.output);
                    setter.set_parameter(&route.output, o);
                    setter.end_set_parameter(&route.output);
                }
            }
            ui.end_row();
        }
    });
}
