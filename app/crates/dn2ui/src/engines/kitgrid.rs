// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A kit panel as a grid of knob slots, in as many columns as its row asks: the picture (one graph beside the knobs)
//! takes a block of whole slots at the top left, shrunk or grown to them, and the knobs fill every other slot in
//! reading order, under the picture too (the User, 2026-12-20: "there is the space to put two knobs below the display,
//! maybe making the display a tiny bit smaller. but the lost space below the display is not okay", and a one-row panel
//! stretched in a tall row: "so much lost space!!!"). The page's packer picks a shape per panel (`pack.rs`).

use super::kit::{Spec, C, CELL, GAP, PAD, VGAP};
use egui::{Rect, Vec2};

/// One shape of a panel: `cols` slots wide, `rows` high; the picture covers `gc` x `gr` slots.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Grid {
    pub cols: usize,
    pub rows: usize,
    pub gc: usize,
    pub gr: usize,
    /// The panel's size, its title and padding included.
    pub size: Vec2,
}

/// Only knob-sized controls and at most one picture beside them can go in a grid; chips, switches and pictures
/// above the knobs keep the panel's own rows.
pub fn eligible(spec: &Spec, rows: &[Vec<C>]) -> bool {
    spec.gfx.len() <= 1 && !(spec.below && !spec.gfx.is_empty()) && rows.iter().flatten().all(|c| matches!(c, C::F(..) | C::A(..) | C::Menu(..)))
}

/// The picture's block in slots: its width and height rounded to whole slots (at least one each).
fn picture_slots(spec: &Spec) -> (usize, usize) {
    let Some(g) = spec.gfx.first() else { return (0, 0) };
    let gc = ((g.size.x + GAP) / (spec.cell + GAP)).round().max(1.0) as usize;
    let gr = ((g.size.y + VGAP) / (CELL.y + VGAP)).round().max(1.0) as usize;
    (gc, gr)
}

/// The rows `n` knobs need in `cols` columns around a `gc` x `gr` picture.
fn rows_for(n: usize, cols: usize, gc: usize, gr: usize) -> usize {
    let (mut left, mut r) = (n, 0);
    while left > 0 || r < gr {
        let free = if r < gr { cols - gc } else { cols };
        left = left.saturating_sub(free);
        r += 1;
    }
    r.max(1)
}

fn sized(spec: &Spec, cols: usize, rows: usize) -> Vec2 {
    let w = cols as f32 * spec.cell + (cols as f32 - 1.0) * GAP;
    let h = rows as f32 * CELL.y + (rows as f32 - 1.0) * VGAP;
    let title_w = spec.title.chars().count() as f32 * 7.6 + 24.0;
    Vec2::new((w + PAD.x).max(title_w), h + PAD.y)
}

/// Every useful shape of the panel, narrowest first for each height; the first is its natural one (as many rows as
/// the view wrote it with, as narrow as that allows).
pub fn shapes(spec: &Spec, rows: &[Vec<C>]) -> Vec<Grid> {
    let n: usize = rows.iter().map(Vec::len).sum();
    let (gc, gr) = picture_slots(spec);
    let mut out: Vec<Grid> = Vec::new();
    // from the picture's own width (every knob under it; the User, 2026-12-20: "base would fit BELOW the graph")
    for cols in gc.max(1)..=(gc + n.max(1)) {
        let r = rows_for(n, cols, gc, gr);
        if out.iter().any(|g| g.rows == r) {
            continue; // a wider grid of the same height only wastes room
        }
        out.push(Grid { cols, rows: r, gc, gr, size: sized(spec, cols, r) });
    }
    let natural = rows.len().max(gr);
    let first = out.iter().position(|g| g.rows <= natural).unwrap_or(0);
    let nat = out.remove(first);
    out.insert(0, nat);
    out
}

/// The slots' rectangles relative to the content's top left: the picture's, then one per knob in reading order.
pub fn slots(spec: &Spec, g: &Grid, n: usize) -> (Option<Rect>, Vec<Rect>) {
    let pitch = Vec2::new(spec.cell + GAP, CELL.y + VGAP);
    let slot = |c: usize, r: usize| Rect::from_min_size(egui::pos2(c as f32 * pitch.x, r as f32 * pitch.y), Vec2::new(spec.cell, CELL.y));
    let picture = (g.gc > 0).then(|| slot(0, 0).union(slot(g.gc - 1, g.gr - 1)));
    let mut cells = Vec::with_capacity(n);
    'fill: for r in 0..g.rows {
        for c in 0..g.cols {
            if cells.len() == n {
                break 'fill;
            }
            if !(c < g.gc && r < g.gr) {
                cells.push(slot(c, r));
            }
        }
    }
    (picture, cells)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn osc() -> (Spec, Vec<Vec<C>>) {
        let spec = Spec::new("Oscillator 1").gfx(110.0, 70.0, |_, _, _| {});
        let rows = vec![vec![C::A(1), C::A(2), C::A(3)], vec![C::A(4), C::A(5), C::A(6)]];
        (spec, rows)
    }

    #[test]
    fn knobs_fill_the_room_under_the_picture() {
        let (spec, rows) = osc();
        let g = shapes(&spec, &rows)[0];
        assert_eq!((g.gc, g.gr, g.cols, g.rows), (2, 1, 4, 2), "the picture takes two slots, two knobs go under it");
        let (pic, cells) = slots(&spec, &g, 6);
        assert_eq!(cells.len(), 6);
        assert!(cells[2].min.y > pic.unwrap().max.y && cells[2].min.x == 0.0, "the third knob sits under the picture");
    }

    #[test]
    fn two_knobs_go_under_a_two_slot_picture() {
        let spec = Spec::new("Noise filter").gfx(140.0, 70.0, |_, _, _| {});
        let g = shapes(&spec, &[vec![C::A(1)], vec![C::A(2)]])[0];
        assert_eq!((g.cols, g.rows), (2, 2), "the picture spans the panel, both knobs below");
    }

    #[test]
    fn a_one_row_panel_can_fold_into_two_rows() {
        let spec = Spec::new("Mix");
        let rows = vec![vec![C::A(1), C::A(2), C::A(3), C::A(4)]];
        let all = shapes(&spec, &rows);
        assert_eq!((all[0].cols, all[0].rows), (4, 1), "natural first");
        assert!(all.iter().any(|g| (g.cols, g.rows) == (2, 2)), "{all:?}");
        assert!(all.windows(2).all(|w| w[0].rows != w[1].rows), "one shape per height");
    }
}
