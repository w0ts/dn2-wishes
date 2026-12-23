// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! RIFT's ten machines (dn2-wishes 2.0's lamps): one panel for each of the machine's pages on the DN2, under that page's
//! own title and with its knobs in the same places; a choice's name opens its list. What the knobs are comes from design/rift.json, so a new or changed
//! machine needs no code here. Every page has its live picture (`riftgfx`).

use super::kit::*;
use crate::widgets::*;
use egui::{self, Vec2};
use obclient::catalog::MachineInfo;
use obclient::Catalog;

const PER_ROW: usize = 4;
/// Four pages of four knobs fit beside each other in the window's usual width.
const CELL_W: f32 = 64.0;
/// A page's picture over its knobs, and beside them with three and with two pages.
const OVER: Vec2 = Vec2::new(274.0, 48.0);
const BESIDE_3: Vec2 = Vec2::new(100.0, 136.0);
const BESIDE_2: Vec2 = Vec2::new(310.0, 136.0);

pub fn view() -> Layout {
    Layout(build)
}

/// The machine of this view's track, from the embedded table (its titles outlive the frame).
fn machine(cx: &Cx) -> Option<&'static MachineInfo> {
    Catalog::embedded().machine(cx.m.machine_type(cx.track)?)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let Some(m) = machine(cx) else { return Vec::new() };
    // the knobs' names now: JUNCTION's TYPE and LIGATURE's PATCH change them
    let now = cx.m.track_view(cx.track);
    let cols = m.pages.iter().enumerate().map(|(n, title)| vec![page(m.type_id, &now.rows, n as u32 + 1, title, m.pages.len())]).collect();
    with_rest(cx, cols, &[])
}

/// Page `n` as a panel: its knobs as the DN2 lays them out, two rows of four, and its live picture: over the knobs
/// where four pages share the window's width, beside them where the machine has fewer.
fn page(type_id: u8, rows: &[crate::model::Row], n: u32, title: &'static str, pages: usize) -> Spec {
    let on_page = |p: &obclient::Param| p.knob.as_deref().and_then(|k| k.chars().next()).and_then(|c| c.to_digit(10)) == Some(n);
    let mut params: Vec<&obclient::Param> = rows.iter().map(|r| r.param).filter(|p| on_page(p)).collect();
    params.sort_by(|a, b| a.knob.cmp(&b.knob));
    let s = match (super::riftgfx::of(type_id, n), pages) {
        (None, _) => Spec::new(title),
        (Some(g), 4..) => Spec::new(title).below().gfx(OVER.x, OVER.y, g),
        (Some(g), 3) => Spec::new(title).gfx(BESIDE_3.x, BESIDE_3.y, g),
        (Some(g), _) => Spec::new(title).gfx(BESIDE_2.x, BESIDE_2.y, g),
    };
    params.chunks(PER_ROW).fold(s.cell(CELL_W), |s, four| s.row(&four.iter().map(|p| control(p)).collect::<Vec<_>>()))
}

fn control(p: &obclient::Param) -> C {
    match () {
        _ if !p.choices.is_empty() => C::Menu(p.id),
        // a block this patch does not use: both its knobs have the same short name
        _ if p.name.ends_with(": empty") => C::F(p.id, "---"),
        _ => C::A(p.id),
    }
}
