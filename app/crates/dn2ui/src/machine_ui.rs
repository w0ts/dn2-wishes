// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The machine selector (every machine the firmware offers on a track, in MACHINE SEL's order) as a
//! popup. A pick changes the machine at once: undo brings the old one back with its values (`history`).

use crate::model::Model;
use crate::theme;
use crate::pixicons;
use egui::{self, Align2, FontId, Pos2, Rect, Sense, Vec2};
use obclient::machines::{dn2_name, is_heavy, is_heavy_in, is_heavy_wide, max_voices, max_voices_wide, StarList};

/// The list: one column per lamp (the User, 2026-12-19: "we could display all the synth at once: one lamp per column"),
/// its icon and name on top, its machines under it in MACHINE SEL's order. Everything is on the screen at once, never in a
/// scroll area; one click picks a machine.
const CELL: Vec2 = Vec2::new(150.0, 32.0);
const CELL_GAP: f32 = 2.0;
const COL_GAP: f32 = 4.0;

/// The popup's inside for these categories.
fn popup_size(cats: &[(&str, Vec<u8>)]) -> Vec2 {
    let rows = 1 + cats.iter().map(|(_, ts)| ts.len()).max().unwrap_or(1);
    Vec2::new(cats.len() as f32 * (CELL.x + COL_GAP) - COL_GAP, rows as f32 * (CELL.y + CELL_GAP) + LINE_H)
}

/// The line under a column's name, with the space around it.
const LINE_H: f32 = 7.0;

/// The DN2's name for a type (MACHINE SEL's), else the catalog's; "NAME*" for a heavy machine, as on the DN2.
pub fn shown_name(m: &Model, t: u8) -> String {
    let name = dn2_name(t).map(str::to_string).unwrap_or_else(|| m.catalog().machine_name(t));
    if heavy(m, t) { format!("{name}*") } else { name }
}

/// The DN2's star for a machine type: a wide machine (64..95, given at power-on) has its word's (owner and machine, from
/// LAMPS STATUS); one the app has no lamp answer for gets none here, as its word is not known.
fn heavy(m: &Model, t: u8) -> bool {
    match wide_of(m, t) {
        Some(w) => is_heavy_wide(w.owner, w.machine),
        None => is_heavy(t),
    }
}

/// A starred machine's "MAX n" on the DN2 (voices.csv's count at its init sound), as [`heavy`] finds its star.
fn max_of(m: &Model, t: u8) -> Option<u8> {
    match wide_of(m, t) {
        Some(w) => max_voices_wide(w.owner, w.machine),
        None => max_voices(t),
    }
}

fn wide_of(m: &Model, t: u8) -> Option<&wishmidi::lamps::Wide> {
    m.lamps.wide.iter().find(|w| w.ty == t).filter(|_| (WIDE_FIRST..=WIDE_LAST).contains(&t))
}

/// A list entry's hover text: the starred machine's MAX n.
fn max_tip(m: &Model, t: u8) -> Option<String> {
    max_of(m, t).map(|n| format!("plays up to {n} voices on the DN2 (MAX {n}), at its init sound"))
}

/// The runtime types of the wide machines.
const WIDE_FIRST: u8 = 64;
const WIDE_LAST: u8 = 95;

/// A list entry's text: "NAME*" when that list stars the value on the DN2.
fn starred(list: Option<StarList>, v: u8, n: &str) -> String {
    if list.is_some_and(|l| is_heavy_in(l, v)) { format!("{n}*") } else { n.to_string() }
}

/// The track view's header: "T1", the preset's name as a button with an edit mark (a click opens the preset browser;
/// the User, 2026-12-17: "make the preset name clickable with a edit icon"), then the machine picker in the machine
/// name's own size and colour (the one machine picker of a track view). Returns the type picked this frame.
/// The header's parts have fixed widths, so nothing moves when the track or its preset changes (the User,
/// 2026-12-20: "the preset should always have the same size").
const TRACK_W: f32 = 52.0;
const NAME_W: f32 = 250.0;
const PICKER_W: f32 = 220.0;

pub fn header_picker(ui: &mut egui::Ui, m: &Model, t: u8) -> Option<u8> {
    let (tr, _) = ui.allocate_exact_size(Vec2::new(TRACK_W, 28.0), Sense::hover());
    ui.painter().text(tr.left_center(), Align2::LEFT_CENTER, format!("T{}", t + 1), FontId::proportional(20.0), theme::TEXT);
    // the name, the pencil at the right end of its fixed box
    let (rect, preset) = ui.allocate_exact_size(Vec2::new(NAME_W, 28.0), Sense::click());
    let preset = preset.on_hover_text(format!("Load another preset from the DN2's +Drive into T{} (a preview: Keep or Discard)", t + 1));
    let hot = preset.hovered();
    if hot {
        ui.painter().rect_filled(rect, 5.0, theme::CARD);
    }
    let font = FontId::proportional(20.0);
    let shown = crate::knob::fit(ui.painter(), &m.sound_name(t), font.clone(), NAME_W - 34.0);
    ui.painter().text(rect.left_center() + Vec2::new(4.0, 0.0), Align2::LEFT_CENTER, shown, font, theme::TEXT);
    let mark = Rect::from_center_size(Pos2::new(rect.right() - 14.0, rect.center().y), Vec2::splat(14.0));
    crate::icons::pencil(ui.painter(), mark, if hot { theme::TEXT } else { theme::DIM });
    if preset.clicked() {
        preset_button_clicked(ui.ctx(), t);
    }
    picker(ui, m, t)
}

fn preset_request_id() -> egui::Id {
    egui::Id::unique("preset-browser-open")
}

/// The "Preset…" button's click for track `t`: left for the app to take this frame ([`take_preset_request`]).
pub fn preset_button_clicked(ctx: &egui::Context, track: u8) {
    ctx.data_mut(|d| d.insert_temp(preset_request_id(), track));
}

/// The track whose "Preset…" was clicked, once.
pub fn take_preset_request(ctx: &egui::Context) -> Option<u8> {
    ctx.data_mut(|d| d.remove_temp::<u8>(preset_request_id()))
}

/// The machine's icon and name as a button; its popup is the list.
fn picker(ui: &mut egui::Ui, m: &Model, t: u8) -> Option<u8> {
    let cur = m.machine_type(t)?;
    let resp = picker_button(ui, pixicons::machine_in(m.catalog(), cur), &shown_name(m, cur));
    let cats = m.machine_groups();
    let mut picked = None;
    egui::Popup::menu(&resp).close_behavior(egui::PopupCloseBehavior::CloseOnClickOutside).show(|ui| {
        ui.set_min_size(popup_size(&cats));
        ui.spacing_mut().item_spacing = Vec2::new(COL_GAP, CELL_GAP);
        ui.horizontal_top(|ui| {
            for (name, types) in &cats {
                let own = types.contains(&cur);
                ui.vertical(|ui| {
                    lamp_title(ui, name, own);
                    for ty in types {
                        let mut cell = pixicons::cell_response(ui, CELL, pixicons::machine_in(m.catalog(), *ty), &shown_name(m, *ty), *ty == cur, theme::DIM);
                        if let Some(tip) = max_tip(m, *ty) {
                            cell = cell.on_hover_text(tip);
                        }
                        if cell.clicked() {
                            picked = (*ty != cur).then_some(*ty);
                            ui.close();
                        }
                    }
                });
            }
        });
    });
    resp.on_hover_text(format!("T{} machine: pick another to change it. NAME* = plays fewer than 16 voices on the DN2", t + 1));
    picked
}

/// A title-bar chip whose popup is the machine list's layout: a column per group, its name over a line, an icon and a
/// name per entry (the User, 2026-12-20: "can you use this layout for filter"). Returns the value picked this frame.
/// `stars`: the DN2 list whose stars the names carry (icons stay looked up by the plain name).
pub fn grouped_chip(ui: &mut egui::Ui, groups: &[(&str, Vec<(u8, &str)>)], cur: Option<u8>, enabled: bool, tip: &str, stars: Option<StarList>) -> Option<u8> {
    let text = groups.iter().flat_map(|g| g.1.iter()).find(|e| Some(e.0) == cur).map(|e| starred(stars, e.0, e.1));
    let resp = crate::widgets::head_chip(ui, text.as_deref(), true, enabled, tip);
    if !enabled {
        return None;
    }
    let mut picked = None;
    egui::Popup::menu(&resp).close_behavior(egui::PopupCloseBehavior::CloseOnClickOutside).show(|ui| {
        ui.spacing_mut().item_spacing = Vec2::new(COL_GAP, CELL_GAP);
        ui.horizontal_top(|ui| {
            for (name, entries) in groups {
                let own = entries.iter().any(|e| Some(e.0) == cur);
                ui.vertical(|ui| {
                    lamp_title(ui, name, own);
                    for &(v, n) in entries {
                        let icon = pixicons::named(n).or_else(|| (n == "OFF").then(|| crate::inserts::effect(0).and_then(|e| e.icon)).flatten());
                        if pixicons::cell(ui, CELL, icon, &starred(stars, v, n), Some(v) == cur, theme::DIM) {
                            picked = (Some(v) != cur).then_some(v);
                            ui.close();
                        }
                    }
                });
            }
        });
    });
    picked
}

/// A column's head: the lamp's name, in the accent colour for the track's own lamp, and a line.
fn lamp_title(ui: &mut egui::Ui, name: &str, own: bool) {
    let (rect, _) = ui.allocate_exact_size(Vec2::new(CELL.x, CELL.y + LINE_H - CELL_GAP), Sense::hover());
    let color = if own { theme::ACCENT } else { theme::DIM };
    ui.painter().text(Pos2::new(rect.left() + 8.0, rect.top() + CELL.y / 2.0), Align2::LEFT_CENTER, name, FontId::proportional(13.0), color);
    let y = rect.top() + CELL.y;
    ui.painter().hline(rect.left() + 4.0..=rect.right() - 4.0, y, egui::Stroke::new(1.0, if own { theme::ACCENT.gamma_multiply(0.6) } else { theme::LINE }));
}

fn picker_button(ui: &mut egui::Ui, icon: Option<pixicons::Icon>, name: &str) -> egui::Response {
    const PX: f32 = 3.0;
    let galley = ui.painter().layout_no_wrap(name.to_string(), FontId::proportional(17.0), theme::TEXT);
    let icon_w = if icon.is_some() { pixicons::size(PX).x + 10.0 } else { 0.0 };
    let (rect, resp) = ui.allocate_exact_size(Vec2::new((galley.size().x + icon_w + 40.0).max(PICKER_W), 28.0), Sense::click());
    let p = ui.painter_at(rect);
    let hot = resp.hovered() || egui::Popup::is_id_open(ui.ctx(), egui::Popup::default_response_id(&resp));
    p.rect_filled(rect, 5.0, if hot { theme::CARD } else { theme::WELL });
    p.rect_stroke(rect, 5.0, egui::Stroke::new(1.0, theme::ACCENT.gamma_multiply(0.6)), egui::StrokeKind::Inside);
    let y = rect.center().y;
    if let Some(i) = &icon {
        pixicons::paint(&p, Pos2::new(rect.left() + 10.0 + pixicons::size(PX).x / 2.0, y), PX, i, theme::ACCENT);
    }
    p.text(Pos2::new(rect.left() + 10.0 + icon_w, y), Align2::LEFT_CENTER, name, FontId::proportional(17.0), theme::TEXT);
    let c = Pos2::new(rect.right() - 14.0, y);
    let arrow = vec![c + Vec2::new(-5.0, -2.5), c + Vec2::new(5.0, -2.5), c + Vec2::new(0.0, 3.5)];
    p.add(egui::Shape::convex_polygon(arrow, theme::ACCENT, egui::Stroke::NONE));
    resp
}

#[cfg(test)]
mod tests {
    #[test]
    fn the_dn2_names_are_shown_where_the_dn2_has_them() {
        assert_eq!(dn2_name(5), Some("MACHINEDRUM"));
        assert_eq!(dn2_name(51), Some("ANALOG"));
        assert_eq!(dn2_name(200), None);
    }

    use super::*;

    #[test]
    fn wide_machines_carry_their_words_star() {
        let mut m = Model::new(obclient::Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap());
        // the digikit lamp (owner 0x2005, machines 0..3) as LAMPS STATUS gives it; 0x2000 is a lamp nobody listed
        let wide = |ty, machine, name: &str| wishmidi::lamps::Wide { ty, owner: 0x2005, machine, name: name.into() };
        let other = wishmidi::lamps::Wide { ty: 69, owner: 0x2000, machine: 3, name: "NEW".into() };
        m.set_lamps(wishmidi::lamps::Lamps { wide: vec![wide(64, 0, "PD"), wide(67, 3, "PLUCK"), other], ..Default::default() });
        assert_eq!((shown_name(&m, 64), shown_name(&m, 67), shown_name(&m, 69)), ("PD".into(), "PLUCK".into(), "NEW*".into()));
        assert_eq!((max_of(&m, 64), max_of(&m, 67), max_of(&m, 69)), (None, None, None), "PLUCK: 16 on the DN2 (pluckfast); NEW: the star alone");
        // the fixed types follow voices.csv: PLAITS plays 16 at its init sound, SOPHIE 12, FM+ PAR 8
        assert_eq!((shown_name(&m, 55), shown_name(&m, 53), shown_name(&m, 19)), ("PLAITS".into(), "SOPHIE*".into(), "FM+ PAR*".into()));
        assert_eq!(max_tip(&m, 53).as_deref(), Some("plays up to 12 voices on the DN2 (MAX 12), at its init sound"));
        assert_eq!(max_tip(&m, 55), None);
        // FILTER 2 follows voices.csv's 0.F2 row: 16 today, no TYPE starred
        assert_eq!((starred(Some(StarList::Filter2), 3, "EQUALIZER"), starred(Some(StarList::Filter2), 0, "OFF")), ("EQUALIZER".into(), "OFF".into()));
        assert_eq!(starred(None, 3, "EQUALIZER"), "EQUALIZER");
    }

    #[test]
    fn the_whole_list_fits_under_its_button_without_scrolling() {
        // Wishes with RIFT's ten: the longest category there is
        let there: Vec<u8> = obclient::machines::RIFT.iter().map(|r| r.0).collect();
        let cats = obclient::machines::categories_with(obclient::machines::Firmware::Wishes, &there);
        let size = popup_size(&cats);
        assert!(size.x + 30.0 < crate::winstate::MIN_SIZE.0 && size.y + 40.0 < crate::winstate::MIN_SIZE.1, "the smallest window holds it: {size:?}");
    }
}
