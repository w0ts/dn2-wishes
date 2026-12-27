// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The 7 x 5 pixel icons of the machines and the effects: dn2-wishes' own (design/inserts.json, `tools/sync_inserts.py`),
//! so a machine looks here as it does in the DN2's MACHINE SEL; RIFT's machines have none there, theirs are drawn here.

use egui::{self, Color32, Pos2, Rect, Vec2};
use serde_json::Value;
use std::collections::HashMap;
use std::sync::OnceLock;

pub const COLS: usize = 7;
pub const ROWS: usize = 5;

/// Rows top to bottom, the left pixel in bit 6.
pub type Icon = [u8; ROWS];

/// RIFT's ten (our drawings): FASCIA woven layers, ORGAN pipes, SILT settling grains, LIGATURE joined rings, JUNCTION a
/// crossing, CONTOUR a hill's lines, SPALL a splitting slab, CONTACT two plates meeting, CHORUS voices, STRATA beds.
const RIFT: [(u8, [&str; ROWS]); 10] = [
    (36, ["#######", ".#.#.#.", "#######", "#.#.#.#", "#######"]),
    (37, ["...#...", ".#.#.#.", ".#.#.#.", "##.#.##", "#######"]),
    (38, ["..#...#", "#...#..", "..#...#", ".#.##.#", "#######"]),
    (39, [".##.##.", "#..#..#", "#..#..#", "#..#..#", ".##.##."]),
    (40, ["##...##", "..#.#..", "...#...", "..#.#..", "##...##"]),
    (41, [".#####.", "#.....#", "#.###.#", "#.....#", ".#####."]),
    (42, ["###..##", "##..###", "##.####", "#..####", "#.#####"]),
    (43, ["####...", "#......", "###.###", "......#", "...####"]),
    (44, [".#...#.", "#.#.#.#", ".......", ".#...#.", "#.#.#.#"]),
    (47, ["######.", ".......", ".######", ".......", "######."]),
];

/// The filters' icons by their list names (FILTER 2's TYPE list): read from the site's pictures,
/// docs/img/icons/filter-*.png (54 x 42: the 7 x 5 grid at 6 px with a one-cell border).
const FILTERS: [(&str, [&str; ROWS]); 11] = [
    ("MULTI-MODE", ["##....#", "..#..#.", "...##..", "..#..#.", "##....#"]),
    ("LOWPASS 4", ["####...", "....#..", ".....#.", "......#", "......#"]),
    ("EQUALIZER", ["...#...", "..#.#..", "##...##", ".......", "......."]),
    ("COMB -", ["#.#.#.#", "#.#.#.#", "#.#.#.#", ".#.#.#.", ".#.#.#."]),
    ("LEGACY LP/HP", ["###....", "...#...", "....#..", ".....#.", "......#"]),
    ("COMB +", [".#.#.#.", ".#.#.#.", "#.#.#.#", "#.#.#.#", "#.#.#.#"]),
    ("SVF", ["..#....", ".#.#...", "#...##.", "......#", "......#"]),
    ("LADR", ["###....", "#..#...", "#...#..", "#....#.", "#.....#"]),
    ("OTA", ["####...", "....#..", ".....#.", "......#", "......."]),
    ("DIOD", ["...#...", "..##...", "#####..", "..##...", "...#..."]),
    ("MS20", ["..#....", ".#.#...", "#...#..", ".....#.", "......#"]),
];

/// A list entry's icon by its name, for lists that are not effect ids (the filters, the send FX TYPEs by effect name).
pub fn named(name: &str) -> Option<Icon> {
    // LONG is FDN8's code run long (the reverb's TYPE list)
    let code = if name == "LONG" { "FDN8" } else { name };
    FILTERS.iter().find(|(n, _)| *n == name).and_then(|(_, rows)| parse(rows)).or_else(|| crate::inserts::effects().iter().find(|e| e.name == code).and_then(|e| e.icon))
}

/// The icon drawn by `rows`; `None` when it is not 7 x 5.
pub fn parse<S: AsRef<str>>(rows: &[S]) -> Option<Icon> {
    let row = |s: &str| (s.len() == COLS).then(|| s.bytes().fold(0, |a, c| a << 1 | u8::from(c == b'#')));
    let got: Vec<u8> = rows.iter().map(|s| row(s.as_ref())).collect::<Option<_>>()?;
    got.try_into().ok()
}

/// An icon of the table: a list of five strings.
pub fn from_json(v: &Value) -> Option<Icon> {
    parse(&v.as_array()?.iter().map(Value::as_str).collect::<Option<Vec<_>>>()?)
}

/// The icon of a machine type, if it has one.
pub fn machine(type_id: u8) -> Option<Icon> {
    static ICONS: OnceLock<HashMap<u8, Icon>> = OnceLock::new();
    let all = ICONS.get_or_init(|| {
        let table = crate::inserts::table()["machine_icons"].as_object().into_iter().flatten();
        let theirs = table.filter_map(|(t, rows)| Some((t.parse().ok()?, from_json(rows)?)));
        theirs.chain(RIFT.iter().filter_map(|(t, rows)| Some((*t, parse(rows)?)))).collect()
    });
    // TRX-SD has MACHINEDRUM's icon in MACHINE SEL
    let type_id = if type_id == obclient::machines::TRX_SD { 5 } else { type_id };
    all.get(&type_id).copied()
}

/// The lamp machines' icons by module (`design/lamps/icons.json`, from Wishes' lampise pack.py MODULE_ICONS).
static LAMP_ICONS: &str = include_str!("../../../design/lamps/icons.json");

/// The icon of a lamp machine's module, if the app has it.
pub fn lamp_module(module: &str) -> Option<Icon> {
    static ICONS: OnceLock<HashMap<String, Icon>> = OnceLock::new();
    let all = ICONS.get_or_init(|| {
        let v: Value = serde_json::from_str(LAMP_ICONS).unwrap_or(Value::Null);
        v["icons"].as_object().into_iter().flatten().filter_map(|(m, rows)| Some((m.clone(), from_json(rows)?))).collect()
    });
    all.get(module).copied()
}

/// The icon of a machine type in this catalog: the fixed types' own, else a wide machine's (64..95) by its lamp module.
pub fn machine_in(c: &obclient::Catalog, type_id: u8) -> Option<Icon> {
    machine(type_id).or_else(|| lamp_module(c.machine(type_id)?.module.as_deref()?))
}

/// The size of an icon whose pixels are `px` points.
pub fn size(px: f32) -> Vec2 {
    Vec2::new(COLS as f32, ROWS as f32) * px
}

/// Draw `icon` centred on `c`, its pixels `px` points, on whole screen pixels.
pub fn paint(p: &egui::Painter, c: Pos2, px: f32, icon: &Icon, color: Color32) {
    let snap = |v: f32| (v * p.pixels_per_point()).round() / p.pixels_per_point();
    let at = c - size(px) / 2.0;
    let at = Pos2::new(snap(at.x), snap(at.y));
    for (y, row) in icon.iter().enumerate() {
        for x in (0..COLS).filter(|x| row >> (COLS - 1 - x) & 1 == 1) {
            p.rect_filled(Rect::from_min_size(at + Vec2::new(x as f32, y as f32) * px, Vec2::splat(px)), 0.0, color);
        }
    }
}

/// A list cell with an icon before its text; the picked one is filled. True when it was clicked.
pub fn cell(ui: &mut egui::Ui, size: Vec2, icon: Option<Icon>, text: &str, on: bool, color: Color32) -> bool {
    cell_response(ui, size, icon, text, on, color).clicked()
}

/// [`cell`], its response kept (for a hover text).
pub fn cell_response(ui: &mut egui::Ui, size: Vec2, icon: Option<Icon>, text: &str, on: bool, color: Color32) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(size, egui::Sense::click());
    let p = ui.painter_at(rect);
    if on || resp.hovered() {
        p.rect_filled(rect, 4.0, if on { crate::theme::ACCENT.gamma_multiply(0.25) } else { crate::theme::CARD });
    }
    let color = if on || resp.hovered() { crate::theme::TEXT } else { color };
    let px = if size.y >= 30.0 { 3.0 } else { 2.0 };
    let box_w = self::size(px).x;
    if let Some(i) = &icon {
        paint(&p, Pos2::new(rect.left() + 8.0 + box_w / 2.0, rect.center().y), px, i, color);
    }
    let font = egui::FontId::proportional(if size.y >= 30.0 { 15.0 } else { 13.0 });
    p.text(Pos2::new(rect.left() + 16.0 + box_w, rect.center().y), egui::Align2::LEFT_CENTER, text, font, color);
    resp
}

#[cfg(test)]
mod tests {
    #[test]
    fn every_filter2_type_has_its_icon() {
        for name in obclient::wishes::FILTER2_TYPES.iter().filter(|n| **n != "OFF") {
            assert!(super::named(name).is_some(), "{name}");
        }
    }

    use super::*;

    #[test]
    fn every_machine_the_app_can_show_has_its_own_icon() {
        let all: Vec<u8> = obclient::machines::WISHES.iter().copied().chain(obclient::machines::RIFT.iter().map(|r| r.0)).collect();
        for t in &all {
            assert!(machine(*t).is_some_and(|i| i.iter().any(|r| *r != 0)), "type {t}");
        }
        let rift: std::collections::HashSet<Icon> = RIFT.iter().map(|r| machine(r.0).unwrap()).collect();
        assert_eq!(rift.len(), RIFT.len(), "two of RIFT's look the same");
        assert_eq!(machine(200), None);
    }

    #[test]
    fn an_icon_is_seven_by_five_or_none() {
        assert_eq!(parse(&["#......", "......#", ".......", ".......", "#######"]), Some([64, 1, 0, 0, 127]));
        assert_eq!(parse(&["#", "#", "#", "#", "#"]), None);
        assert_eq!(parse(&["#######"; 4]), None);
    }
}
