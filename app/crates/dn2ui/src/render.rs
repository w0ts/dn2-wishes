// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--render-pages KIT TRACK OUT_DIR [--demo-wishes]`: every page of a track from a saved kit, drawn offscreen
//! (egui_kittest on wgpu: no window, no DN2, no USB or MIDI) and written as PNG files.

use crate::link::LinkInfo;
use crate::model::Model;
use crate::pages::track_pages;
use crate::meter::MeterBank;
use crate::strips::{self, Dn2Side, MuteSolo, StripState};
use crate::theme;
use crate::view::{self, Header, Sel};
use crate::wedit_ui::WeditUi;
use egui::{self, Pos2, Vec2};
use egui_kittest::Harness;
use obclient::Kit;
use std::path::{Path, PathBuf};
use std::time::Instant;
use wishmidi::record;

/// The pictures' size; `DN2_RENDER_H` makes them higher (the whole track page at once), `DN2_RENDER_W` wider.
pub fn size() -> Vec2 {
    let env = |k: &str, d: f32| std::env::var(k).ok().and_then(|v| v.parse().ok()).unwrap_or(d);
    Vec2::new(env("DN2_RENDER_W", 1280.0), env("DN2_RENDER_H", 1000.0))
}

/// One whole window as the app draws it, from a model alone.
pub fn screen(ui: &mut egui::Ui, m: &Model, selected: Sel, page: &mut String, link: &LinkInfo, bank: Option<&MeterBank>, w: &mut WeditUi) {
    egui::Panel::top("bar").exact_size(44.0).frame(egui::Frame::new().fill(theme::PANEL).inner_margin(egui::Margin::symmetric(14, 6))).show(ui, |ui| {
        ui.horizontal_centered(|ui| {
            view::header(ui, &Header { dot: theme::DIM, state: "saved kit (offline)".into(), link: Some(link), kit: Some(&m.kit.name) });
        });
    });
    egui::Panel::bottom("status").exact_size(24.0).frame(egui::Frame::new().fill(theme::PANEL).inner_margin(egui::Margin::symmetric(14, 2))).show(ui, |ui| {
        let summary = m.wishes.summary();
        let input = crate::status_bar::StatusInput { link: Some(&summary), firmware: w.firmware(), note: "", auto_usb: false, keeper: "", live: "", kit: "", kit_ok: true };
        ui.horizontal_centered(|ui| {
            for (text, _) in crate::status_bar::segments(&input) {
                ui.label(egui::RichText::new(text).size(12.0).color(theme::DIM));
            }
        });
    });
    egui::Panel::top("tracks").exact_size(strips::rows_h(std::env::var_os("DN2_RENDER_COMPACT").is_some()) + 16.0).frame(egui::Frame::new().fill(theme::BG).inner_margin(egui::Margin::symmetric(14, 8))).show(ui, |ui| {
        let mut ms = MuteSolo::default();
        let mut dn2 = Dn2Side::default();
        if bank.is_some() {
            // made up: app mix M on T3, S on T1; the DN2's SEQ mute on T2 and T5, the cue on T7 (VOL 100, MIX at noon)
            ms.mute[2] = true;
            ms.solo[0] = true;
            dn2 = Dn2Side { seq_mute: Some(0b1_0010), cue_track: Some(6), cue_vol: Some(100), cue_mix: Some(64) };
        }
        let compact = std::env::var_os("DN2_RENDER_COMPACT").is_some();
        let st = StripState { bank, ms: &ms, dn2, master: obaudio::mix::MASTER_UNITY, compact };
        strips::strip_row(ui, m, selected, &st);
    });
    egui::CentralPanel::default().frame(egui::Frame::new().fill(theme::BG).inner_margin(egui::Margin::symmetric(14, 10))).show(ui, |ui| {
        view::body(ui, m, selected, page, w);
    });
}

/// `--render-pages KIT TRACK OUT_DIR --tab master|delay|reverb|chorus|settings|snapshots`: one kit-wide tab, or the Settings window
/// over the track screen (made-up monitor status: no audio runs here), as `tab-NAME.png`.
pub fn render_tab(kit_path: &str, track: u8, out_dir: &str, tab: &str, demo_meters: bool, demo_dual: bool, demo_wishes: bool, click: Option<Pos2>) -> Result<PathBuf, String> {
    let bank = demo_meters.then(MeterBank::demo);
    let raw = std::fs::read(kit_path).map_err(|e| format!("{kit_path}: {e}"))?;
    let mut model = Model::new(Kit::parse(&raw).map_err(|e| e.to_string())?);
    model.stock_fw = std::env::var_os("DN2_RENDER_STOCK").is_some();
    if demo_dual {
        // the external input split into two mono inputs (Dual, id 0x9c, kit-wide), as a local value only
        model.set_local(0, 0x9c, 1 << 8);
    }
    model.active_track = Some(track - 1);
    std::fs::create_dir_all(out_dir).map_err(|e| format!("{out_dir}: {e}"))?;
    let link = LinkInfo::usb();
    let settings_win = tab == "settings";
    let mut snaps = (tab == "snapshots").then(crate::snapshots::Snapshots::demo);
    let sel = if settings_win || snaps.is_some() { Sel::Track(track - 1) } else { Sel::from_tab(tab).ok_or_else(|| format!("--tab {tab}: master, input, delay, reverb, chorus, settings or snapshots"))? };
    let settings = crate::settings::Settings { buffer_frames: Some(128), ..Default::default() };
    let status = crate::monitor::MonStatus {
        latency: Some(crate::settings::Latency { input_ms: 4.0, ring_ms: 10.4, output_ms: 3.6 }),
        underruns: 0,
        output: Some(("MacBook Pro Speakers".into(), 128)),
        source: "USB (B)".into(),
    };
    let devices = vec!["MacBook Pro Speakers".to_string(), "External Headphones".to_string()];
    let mut page = crate::screen::MOD_TABS[0].to_string();
    let mut wedit = demo_wedit(demo_wishes);
    let mut h = Harness::builder().with_size(size()).wgpu().with_context_setup(theme::apply).build_ui(|ui| {
        screen(ui, &model, sel, &mut page, &link, bank.as_ref(), &mut wedit);
        if let Some(s) = &mut snaps {
            s.show(ui.ctx());
        }
        if settings_win {
            let mut open = true;
            let v = crate::settings_ui::View { settings: &settings, monitor_on: true, status: Some(status.clone()), devices: &devices, auto_usb: false, plugin: false, embedded: false };
            crate::settings_ui::window(ui.ctx(), &mut open, &v);
        }
    });
    h.run();
    click_at(&mut h, click);
    let img = h.render().map_err(|e| format!("render {tab}: {e}"))?;
    let path = Path::new(out_dir).join(format!("tab-{tab}{}.png", if demo_dual { "-dual" } else { "" }));
    img.save(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    Ok(path)
}

/// `--click X,Y`: a click there before the picture (an open popup).
fn click_at<S>(h: &mut Harness<S>, at: Option<Pos2>) {
    let Some(pos) = at else { return };
    h.event(egui::Event::PointerMoved(pos));
    for pressed in [true, false] {
        h.event(egui::Event::PointerButton { pos, button: egui::PointerButton::Primary, pressed, modifiers: egui::Modifiers::NONE });
        // one frame: a longer press is no click
        h.step();
    }
    h.event(egui::Event::PointerGone);
    h.run();
}

/// A made-up record for the demo (FILTER 2 type 7, ENV2 set, two routes), as the DN2 would answer a GET.
pub fn demo_record(link: obclient::Link) -> wishmidi::Decoded {
    let tlv = |fields: &[(u16, &[u8])]| -> Vec<u8> { fields.iter().flat_map(|(t, v)| [&t.to_be_bytes()[..], &(v.len() as u16).to_be_bytes()[..], v].concat()).collect() };
    let flt = [7u8, 13, 0, 0, 64, 127, 0, 20, 90, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, 2];
    let env = [10u8, 127, 30, 90, 20, 1, 1, 0];
    let rts = [4u8, 40, 0x48, 0x00, 0x01, 0xCE, 0x60, 0x00, 0x00, 0xCF, 0x30, 0x00, 0x80, 50, 0x50, 0x00]; // LFO2 -> FILTER 2 FREQ +32, LFO1 -> RES -16: arcs in the pictures
    let fx1 = [16u8, 0, 1];
    record::decode(link, &tlv(&[(obclient::wishes::WT_MX_ROUTES, &rts), (obclient::wishes::WT_MX_ENV, &env), (obclient::wishes::WT_FLT2, &flt), (obclient::wishes::WT_FX1, &fx1)]))
}

/// The editing state of a picture: with `--demo-wishes` a made-up READ of every track (and a refusal's notice), else none.
fn demo_wedit(demo: bool) -> WeditUi {
    // DN2_RENDER_STOCK=1: a stock 1.12 DN2 (no answer to Wishes)
    let stock = std::env::var_os("DN2_RENDER_STOCK").is_some();
    let mut w = if stock { WeditUi::stock_dn2() } else if demo { WeditUi::demo(Instant::now()) } else { WeditUi::wishes_dn2() };
    // DN2_RENDER_FULL=7,1: these effect types do not fit on the DN2
    w.full = std::env::var("DN2_RENDER_FULL").unwrap_or_default().split(',').filter_map(|t| t.parse().ok()).collect();
    w
}

fn file_name(track: u8, i: usize, page: &str) -> String {
    let clean: String = page.chars().map(|c| if c.is_ascii_alphanumeric() { c } else { '-' }).collect();
    format!("T{track}-{i:02}-{clean}.png")
}

/// Render every page of `track` (1-16) of the saved kit at `kit_path` into `out_dir`. Returns the files.
pub fn render_pages(kit_path: &str, track: u8, out_dir: &str, demo_wishes: bool, as_type: Option<u8>, demo_meters: bool, click: Option<Pos2>) -> Result<Vec<PathBuf>, String> {
    let bank = demo_meters.then(MeterBank::demo);
    let mut raw = std::fs::read(kit_path).map_err(|e| format!("{kit_path}: {e}"))?;
    if let Some(ty) = as_type {
        // for the pictures only: the track's machine type byte patched in the loaded copy (an engine nobody knows)
        let at = obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * (track as usize - 1) + obclient::kit::TYPE_OFFSET;
        *raw.get_mut(at).ok_or("kit too short")? = ty;
    }
    let mut model = Model::new(Kit::parse(&raw).map_err(|e| e.to_string())?);
    model.stock_fw = std::env::var_os("DN2_RENDER_STOCK").is_some();
    let t = track - 1;
    model.active_track = Some(t);
    if std::env::var_os("DN2_RENDER_LAMPS").is_some() {
        // the wide machines Wishes 2.0 batch3 reported on 2026-12-21 (digikit + terrain, test owner 0x3F7F), types 64..68
        let wide = [(400, "PD"), (401, "ANALOG"), (402, "BD"), (403, "PLUCK"), (404, "TERRN")];
        let wide = wide.iter().enumerate().map(|(k, (m, n))| wishmidi::lamps::Wide { ty: 64 + k as u8, owner: 0x3F7F, machine: *m, name: n.to_string() }).collect();
        model.set_lamps(wishmidi::lamps::Lamps { wide, ..Default::default() });
    }
    if demo_wishes {
        model.lamps.machines = obclient::machines::RIFT.iter().map(|r| r.0).collect();
        if let Some(l) = model.wishes_link(t) {
            model.wishes.on_result(&l, Ok(demo_record(l)), Instant::now());
        }
    }
    std::fs::create_dir_all(out_dir).map_err(|e| format!("{out_dir}: {e}"))?;
    // a sound track is one screen (one picture per modulation tab); a MIDI track has its pages
    let names: Vec<String> = if model.machine_type(t) == Some(4) { track_pages(&model, t).iter().map(|p| p.name.clone()).collect() } else { crate::screen::mod_tabs(std::env::var_os("DN2_RENDER_LFO4").is_some()).iter().map(|s| s.to_string()).collect() };
    let link = LinkInfo::usb();
    let mut files = Vec::new();
    for (i, name) in names.iter().enumerate() {
        let mut page = name.clone();
        let mut wedit = demo_wedit(demo_wishes);
        let mut h = Harness::builder().with_size(size()).wgpu().with_context_setup(theme::apply).build_ui(|ui| screen(ui, &model, Sel::Track(t), &mut page, &link, bank.as_ref(), &mut wedit));
        h.run();
        click_at(&mut h, click);
        let img = h.render().map_err(|e| format!("render {name}: {e}"))?;
        let path = Path::new(out_dir).join(file_name(track, i + 1, name));
        img.save(&path).map_err(|e| format!("{}: {e}", path.display()))?;
        files.push(path);
    }
    Ok(files)
}
