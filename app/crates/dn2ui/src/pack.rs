// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The track page's rows (the User, 2026-12-20): the instrument on top, then the modulators and effects below it,
//! always in the same order. Blocks go side by side in that order, as many per row as fit; every block of a row is as
//! tall as the row, and the row's blocks share its spare width, so each row fills the whole width.

/// Where a block went, relative to the area's top left.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Spot {
    pub x: f32,
    pub y: f32,
    pub w: f32,
    pub h: f32,
    /// How much taller the block is than its own content (a graph strip or its panels take it).
    pub extra_h: f32,
}

/// The rows of `blocks` (`(narrowest width, height)`, in order) in an area `width` wide with `gap` between blocks:
/// the indexes of each row.
pub fn rows(blocks: &[(f32, f32)], width: f32, gap: f32) -> Vec<Vec<usize>> {
    let mut out: Vec<Vec<usize>> = Vec::new();
    let mut used = 0.0;
    for (i, &(w, _)) in blocks.iter().enumerate() {
        match out.last_mut() {
            Some(row) if used + gap + w <= width + 0.5 => {
                row.push(i);
                used += gap + w;
            }
            _ => {
                out.push(vec![i]);
                used = w;
            }
        }
    }
    out
}

/// Places `blocks` in rows (see [`rows`]); each block widens by its share of the row's spare width and takes the
/// row's height. Returns the spots and the total height.
pub fn pack(blocks: &[(f32, f32)], width: f32, gap: f32) -> (Vec<Spot>, f32) {
    let mut out = vec![Spot { x: 0.0, y: 0.0, w: 0.0, h: 0.0, extra_h: 0.0 }; blocks.len()];
    let mut y = 0.0;
    for (n, row) in rows(blocks, width, gap).iter().enumerate() {
        if n > 0 {
            y += gap;
        }
        let row_h = row.iter().map(|&i| blocks[i].1).fold(0.0, f32::max);
        let mins: f32 = row.iter().map(|&i| blocks[i].0).sum();
        let spare = (width - mins - gap * (row.len() as f32 - 1.0)).max(0.0);
        let mut x = 0.0;
        for &i in row {
            let (w, h) = blocks[i];
            let grown = w + spare * w / mins.max(1.0);
            out[i] = Spot { x, y, w: grown, h: row_h, extra_h: row_h - h };
            x += grown + gap;
        }
        y += row_h;
    }
    (out, y)
}

/// How much taller a row may grow so that a box stacks under another instead of starting a column of its own: two
/// one-row panels (each with its title and padding) measure ~24 % more than one two-row panel.
pub const STACK_SLACK: f32 = 0.25;

/// Like [`pack`], but a row is made of columns: a box goes under the previous one in its column when the column then
/// stays within the row's height plus [`STACK_SLACK`] (the User, 2026-12-20: "Mod drift... and master could fit on one
/// column"). Every column is as tall as the row (its boxes share the spare height by their own height); the columns
/// share the spare width.
pub fn pack_stacked(blocks: &[(f32, f32)], width: f32, gap: f32) -> (Vec<Spot>, f32) {
    let shapes: Vec<Vec<(f32, f32)>> = blocks.iter().map(|b| vec![*b]).collect();
    let (spots, total, _) = pack_shapes(&shapes, width, gap);
    (spots, total)
}

/// [`pack_stacked`] where each box offers shapes (its natural one first): a box that does not stack takes the
/// narrowest shape no taller than the row, so a one-row panel folds into two rows beside a two-row one instead of
/// leaving the row's height empty (the User, 2026-12-20: "so much lost space!!!"). Returns the spots, the total
/// height and the shape each box took.
pub fn pack_shapes(shapes: &[Vec<(f32, f32)>], width: f32, gap: f32) -> (Vec<Spot>, f32, Vec<usize>) {
    // a box goes under the previous one or beside it, whichever gives the lowest page: every choice is tried when
    // there are few boxes (the User, 2026-12-20: "this could fit on one column with the three boxes on top of each
    // other"); of equal pages, the one with fewer stacks. Many boxes: stack within the row's height plus the slack.
    if shapes.len() > SEARCH_MAX {
        return pack_with(shapes, width, gap, |_, ch, h, row_h| ch + gap + h <= row_h * (1.0 + STACK_SLACK));
    }
    let mut best: Option<((Vec<Spot>, f32, Vec<usize>), u32)> = None;
    for mask in 0u32..(1 << shapes.len()) {
        if mask & 1 == 1 {
            continue; // the first box has nothing to go under
        }
        let r = pack_with(shapes, width, gap, |i, _, _, _| mask >> i & 1 == 1);
        let better = match &best {
            None => true,
            Some((b, m)) => r.1 < b.1 - 0.5 || (r.1 <= b.1 + 0.5 && mask.count_ones() < m.count_ones()),
        };
        if better {
            best = Some((r, mask));
        }
    }
    best.expect("one choice at least").0
}

/// The most boxes [`pack_shapes`] tries every stacking choice for (2^n layouts).
const SEARCH_MAX: usize = 10;

/// Packs with `stack(i, column height, box height, row height)` deciding whether box `i` may go under the previous
/// one (it still must fit the width).
fn pack_with(shapes: &[Vec<(f32, f32)>], width: f32, gap: f32, stack: impl Fn(usize, f32, f32, f32) -> bool) -> (Vec<Spot>, f32, Vec<usize>) {
    let mut pick = vec![0usize; shapes.len()];
    let mut rows: Vec<Vec<Vec<usize>>> = vec![Vec::new()];
    let size = |pick: &[usize], i: usize| shapes[i][pick[i]];
    for i in 0..shapes.len() {
        let row = rows.last_mut().expect("a row");
        let col_w = |c: &[usize]| c.iter().map(|&k| size(&pick, k).0).fold(0.0, f32::max);
        let col_h = |c: &[usize]| c.iter().map(|&k| size(&pick, k).1).sum::<f32>() + gap * (c.len().max(1) - 1) as f32;
        let row_h = row.iter().map(|c| col_h(c)).fold(0.0, f32::max);
        let used: f32 = row.iter().map(|c| col_w(c)).sum::<f32>() + gap * row.len().saturating_sub(1) as f32;
        // 1. under the last column, in the narrowest shape that keeps the row within its slack
        let stack = row.last().and_then(|c| {
            let (cw, ch) = (col_w(c), col_h(c));
            let fits = |&(w, h): &(f32, f32)| stack(i, ch, h, row_h) && used - cw + cw.max(w) <= width + 0.5;
            // the shape that keeps the column lowest, then the narrowest
            (0..shapes[i].len()).filter(|&k| fits(&shapes[i][k])).min_by(|&a, &b| {
                let (x, y) = (shapes[i][a], shapes[i][b]);
                x.1.total_cmp(&y.1).then(x.0.total_cmp(&y.0))
            })
        });
        // 2. a column of its own: the narrowest shape no taller than the row, else the natural one
        let beside = || {
            let fits = |&(w, _): &(f32, f32)| used + gap + w <= width + 0.5;
            let low = (0..shapes[i].len()).filter(|&k| shapes[i][k].1 <= row_h + 0.5 && fits(&shapes[i][k])).min_by(|&a, &b| shapes[i][a].0.total_cmp(&shapes[i][b].0));
            low.or_else(|| fits(&shapes[i][0]).then_some(0))
        };
        if let Some(k) = stack {
            pick[i] = k;
            row.last_mut().expect("a column").push(i);
        } else if row.is_empty() {
            row.push(vec![i]);
        } else if let Some(k) = beside() {
            pick[i] = k;
            row.push(vec![i]);
        } else {
            rows.push(vec![vec![i]]);
        }
    }
    let blocks: Vec<(f32, f32)> = (0..shapes.len()).map(|i| size(&pick, i)).collect();
    let (spots, total) = place(&rows, &blocks, width, gap);
    (spots, total, pick)
}

/// The spots of rows of columns of boxes: columns share the spare width, a column's boxes its spare height.
fn place(rows: &[Vec<Vec<usize>>], blocks: &[(f32, f32)], width: f32, gap: f32) -> (Vec<Spot>, f32) {
    let col_w = |c: &[usize]| c.iter().map(|&i| blocks[i].0).fold(0.0, f32::max);
    let col_h = |c: &[usize]| c.iter().map(|&i| blocks[i].1).sum::<f32>() + gap * (c.len().max(1) - 1) as f32;
    let mut out = vec![Spot { x: 0.0, y: 0.0, w: 0.0, h: 0.0, extra_h: 0.0 }; blocks.len()];
    let mut y = 0.0;
    for (n, row) in rows.iter().filter(|r| !r.is_empty()).enumerate() {
        if n > 0 {
            y += gap;
        }
        let row_h = row.iter().map(|c| col_h(c)).fold(0.0, f32::max);
        let mins: f32 = row.iter().map(|c| col_w(c)).sum();
        let spare = (width - mins - gap * (row.len() as f32 - 1.0)).max(0.0);
        let mut x = 0.0;
        for c in row {
            let w = col_w(c) + spare * col_w(c) / mins.max(1.0);
            let content: f32 = c.iter().map(|&i| blocks[i].1).sum();
            let extra = row_h - col_h(c);
            let mut cy = y;
            for &i in c {
                let h = blocks[i].1 + extra * blocks[i].1 / content.max(1.0);
                out[i] = Spot { x, y: cy, w, h, extra_h: h - blocks[i].1 };
                cy += h + gap;
            }
            x += w + gap;
        }
        y += row_h;
    }
    (out, y)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_row_fills_the_width_and_its_blocks_share_its_height() {
        let (s, total) = pack(&[(300.0, 200.0), (100.0, 120.0)], 1000.0, 10.0);
        assert_eq!(total, 200.0);
        assert_eq!((s[0].h, s[1].h, s[1].extra_h), (200.0, 200.0, 80.0));
        assert!((s[1].x + s[1].w - 1000.0).abs() < 0.01, "{s:?}");
        assert!((s[0].w / s[1].w - 3.0).abs() < 0.01); // the spare width is shared by width
    }

    #[test]
    fn the_order_is_kept_and_a_block_that_does_not_fit_starts_a_row() {
        let (s, total) = pack(&[(600.0, 100.0), (300.0, 50.0), (200.0, 80.0), (100.0, 60.0)], 1000.0, 10.0);
        assert_eq!(rows(&[(600.0, 100.0), (300.0, 50.0), (200.0, 80.0), (100.0, 60.0)], 1000.0, 10.0), vec![vec![0, 1], vec![2, 3]]);
        assert_eq!((s[2].x, s[2].y), (0.0, 110.0));
        assert!(s[3].x > s[2].x);
        assert_eq!(total, 190.0);
    }

    #[test]
    fn short_boxes_stack_in_one_column_and_the_row_stays_full() {
        // two tall boxes, then two short ones that fit one column of the row's height (the row is full without it)
        let blocks = [(370.0, 166.0), (370.0, 166.0), (250.0, 90.0), (165.0, 90.0), (170.0, 160.0)];
        let (s, total) = pack_stacked(&blocks, 1200.0, 8.0);
        assert_eq!(s[3].x, s[2].x, "MASTER under MOD");
        assert!(s[3].y > s[2].y);
        assert!(total <= 166.0 * (1.0 + STACK_SLACK) + 0.01, "{total}");
        assert_eq!(s[4].y, 0.0, "the last box joins the row");
        assert!((s[4].x + s[4].w - 1200.0).abs() < 0.01, "the row fills the width");
        assert!((s[3].y + s[3].h - total).abs() < 0.01, "the column fills the row");
    }

    #[test]
    fn stacked_boxes_never_overlap_nor_leave_the_area() {
        let blocks = [(370.0, 166.0), (370.0, 166.0), (250.0, 90.0), (165.0, 90.0), (285.0, 95.0), (240.0, 95.0), (360.0, 100.0), (120.0, 60.0)];
        for width in [700.0, 944.0, 1280.0, 1712.0, 2400.0] {
            let (s, _) = pack_stacked(&blocks, width, 8.0);
            for (i, a) in s.iter().enumerate() {
                assert!(a.x + a.w <= width + 0.5, "{i} leaves the area at {width}");
                for c in &s[i + 1..] {
                    let apart = a.x + a.w <= c.x + 0.01 || c.x + c.w <= a.x + 0.01 || a.y + a.h <= c.y + 0.01 || c.y + c.h <= a.y + 0.01;
                    assert!(apart, "overlap at {width}: {a:?} {c:?}");
                }
            }
        }
    }

    #[test]
    fn a_one_row_box_folds_beside_a_two_row_one() {
        // a two-row box, then one that is one row natural (400 x 90) or two rows folded (200 x 170)
        let shapes = vec![vec![(400.0, 170.0)], vec![(400.0, 90.0), (200.0, 170.0)]];
        let (_, total, pick) = pack_shapes(&shapes, 1000.0, 8.0);
        assert_eq!(pick, vec![0, 1], "folded: as tall as the row, narrower");
        assert_eq!(total, 170.0);
    }

    #[test]
    fn three_short_boxes_stack_when_that_saves_a_row() {
        // two tall boxes, three short ones, then a wide one that only fits beside them when the three stack
        let shapes: Vec<Vec<(f32, f32)>> = [(300.0, 170.0), (300.0, 170.0), (200.0, 100.0), (200.0, 100.0), (200.0, 60.0), (500.0, 280.0)].iter().map(|b| vec![*b]).collect();
        let (spots, total, _) = pack_shapes(&shapes, 1400.0, 8.0);
        assert_eq!(spots[5].y, 0.0, "the wide box joins the first row");
        assert!(total < 300.0, "{total}");
    }

    #[test]
    fn nothing_overlaps_and_nothing_leaves_the_area() {
        let blocks = [(350.0, 360.0), (280.0, 300.0), (390.0, 200.0), (130.0, 190.0), (310.0, 190.0), (545.0, 190.0), (360.0, 190.0), (150.0, 190.0), (420.0, 90.0), (550.0, 130.0)];
        for width in [900.0, 1280.0, 1700.0, 2400.0] {
            let (s, _) = pack(&blocks, width, 8.0);
            for (i, a) in s.iter().enumerate() {
                assert!(a.x + a.w <= width + 0.5, "{i} leaves the area at {width}");
                for c in &s[i + 1..] {
                    let apart = a.x + a.w <= c.x || c.x + c.w <= a.x || a.y + a.h <= c.y || c.y + c.h <= a.y;
                    assert!(apart, "overlap at {width}: {a:?} {c:?}");
                }
            }
        }
    }
}
