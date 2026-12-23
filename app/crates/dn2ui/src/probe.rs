// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--probe-write`: ONE live write and its restore, built so that a wrong map can never leave the DN2 changed
//! without a loud report.
//!
//! 1. Before any write: the whole kit (first read) is saved to a file, then read again; the cells of the track's
//!    record that differ between those two reads are "drift" (dn2-wishes' link lane and stored DEPs move by
//!    themselves) and are the ONLY cells left out of every judgement.
//! 2. No write when the parameter's kit cell is unknown, or is a drift cell: there would be nothing to restore from.
//! 3. After the write, the record's changed cells decide the restore value: the expected cell if it took the
//!    written value; else the one cell that took it (the map was wrong: its saved value goes back); else nothing is
//!    written back (no guessed value) and the run stops.
//!    On Wishes firmware the record link lane and the three LFO DEP cells may also move with a write
//!    (`is_wishes_side_effect`): they are listed, not judged.
//! 4. After the restore the kit is read again and the WHOLE record is compared with the saved one; every other
//!    differing cell is printed with its saved value, and the run fails.

use obclient::kit::{SOUND_BASE, SOUND_LEN};
use obclient::layout::describe_cell;

/// What the probe needs from a DN2 (the Overbridge transport, or a fake in the tests).
pub trait Dn2 {
    fn read_kit(&mut self) -> Result<Vec<u8>, String>;
    fn write(&mut self, track: u8, id: u16, raw: u16) -> Result<(), String>;
    fn settle(&mut self) {}
}

/// One 2-byte cell of a sound record that differs from the saved kit.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CellDiff {
    /// Record offset (even).
    pub at: usize,
    pub saved: u16,
    pub now: u16,
}

fn record(kit: &[u8], tr: u8) -> &[u8] {
    let base = SOUND_BASE + SOUND_LEN * tr as usize;
    kit.get(base..base + SOUND_LEN).unwrap_or(&[])
}

fn cell(r: &[u8], at: usize) -> u16 {
    u16::from_be_bytes([r[at], r.get(at + 1).copied().unwrap_or(0)])
}

/// The record cells of track `tr` (record offsets, even; the last cell is the odd byte 358) that differ.
pub fn record_diffs(a: &[u8], b: &[u8], tr: u8) -> Vec<CellDiff> {
    let (ra, rb) = (record(a, tr), record(b, tr));
    (0..ra.len().min(rb.len()))
        .step_by(2)
        .filter(|at| ra[*at] != rb[*at] || ra.get(at + 1) != rb.get(at + 1))
        .map(|at| CellDiff { at, saved: cell(ra, at), now: cell(rb, at) })
        .collect()
}

/// Kit offsets outside track `tr`'s record that differ (reported, not judged).
pub fn outside_diffs(a: &[u8], b: &[u8], tr: u8) -> Vec<usize> {
    let own = SOUND_BASE + SOUND_LEN * tr as usize..SOUND_BASE + SOUND_LEN * (tr as usize + 1);
    (0..a.len().min(b.len())).filter(|o| !own.contains(o) && a[*o] != b[*o]).collect()
}

/// The cells a write on Wishes firmware may also move (measured 2026-12-17): the record link lane (rec+36..84, 7
/// cells) the DN2 attaches to the edited sound, and the three LFO DEP cells (rec+86/88/90, 0x7ffe -> 0x4000). Both
/// revert with the restore. They are listed, never judged; any other cell still fails the run.
pub fn is_wishes_side_effect(at: usize) -> bool {
    obclient::wishes::LINK_CELLS.contains(&at) || [86, 88, 90].contains(&at)
}

fn line(d: &CellDiff, base: usize) -> String {
    format!("rec+{} (kit offset {}, {}): saved {:#06x}, now {:#06x}", d.at, base + d.at, describe_cell(d.at), d.saved, d.now)
}

/// The probe's plan: which track, id and record cell, and the step to move.
pub struct Plan {
    pub track: u8,
    pub id: u16,
    /// The record offset the maps give for this id on this track.
    pub expected: Option<usize>,
    pub delta: i16,
    pub max: u8,
}

fn read(d: &mut impl Dn2, what: &str) -> Result<Vec<u8>, String> {
    let mut last = String::new();
    for _ in 0..3 {
        d.settle();
        match d.read_kit() {
            Ok(k) => return Ok(k),
            Err(e) => last = e,
        }
    }
    Err(format!("{what}: {last}"))
}

/// Run the probe. `saved` is the first read (already written to the backup file by the caller); `log` gets every
/// line. Ok = the expected cell took the value and the record is back to the saved one.
pub fn run(d: &mut impl Dn2, saved: &[u8], p: &Plan, log: &mut dyn FnMut(String)) -> Result<(), String> {
    let (tr, base) = (p.track, SOUND_BASE + SOUND_LEN * p.track as usize);
    let second = read(d, "second baseline read failed; nothing written")?;
    let drift: Vec<usize> = record_diffs(saved, &second, tr).iter().map(|c| c.at).collect();
    log(format!("drift between the two reads before the write (left out of every check): {:?}", drift.iter().map(|a| format!("rec+{a} {}", describe_cell(*a))).collect::<Vec<_>>()));
    let Some(exp) = p.expected else {
        return Err(format!("no write: id {:#06x} has no known kit cell on T{} (nothing to restore from)", p.id, tr + 1));
    };
    if drift.contains(&exp) {
        return Err(format!("no write: the expected cell rec+{exp} moves by itself between reads"));
    }
    let rec = record(saved, tr);
    let old = cell(rec, exp);
    let hi = (old >> 8) as i16;
    let d_ = if hi + p.delta > p.max as i16 { -p.delta.abs() } else { p.delta };
    let new_hi = (hi + d_).clamp(0, 127) as u16;
    let new = new_hi << 8;
    log(format!("T{} id {:#06x}: expected rec+{exp} (kit offset {}), saved {old:#06x} -> write {new:#06x}", tr + 1, p.id, base + exp));
    d.write(tr, p.id, new)?;
    let after = match read(d, "read after the write failed") {
        Ok(k) => k,
        Err(e) => return Err(format!("STOP: {e}; NO restore written (the changed cell is unknown); saved {old:#06x} at rec+{exp} if the map is right")),
    };
    let (side, changed): (Vec<CellDiff>, Vec<CellDiff>) =
        record_diffs(saved, &after, tr).into_iter().filter(|c| !drift.contains(&c.at)).partition(|c| is_wishes_side_effect(c.at));
    for c in &changed {
        log(format!("  after write: {}", line(c, base)));
    }
    for c in &side {
        log(format!("  after write (expected Wishes side effect, not judged): {}", line(c, base)));
    }
    let took = |c: &CellDiff| (c.now >> 8) == new_hi;
    let mut verdict = Ok(());
    let restore = if changed.iter().any(|c| c.at == exp && took(c)) {
        if changed.len() > 1 {
            verdict = Err(format!("the write also changed {} other cell(s), not only rec+{exp}", changed.len() - 1));
        }
        old
    } else if let [one] = changed.as_slice() {
        if !took(one) {
            return Err(format!("STOP: one cell changed but not to the written value: {}; NO restore written", line(one, base)));
        }
        verdict = Err(format!("WRONG MAP: id {:#06x} wrote rec+{} ({}), not rec+{exp}", p.id, one.at, describe_cell(one.at)));
        one.saved
    } else {
        return Err(format!("STOP: {} record cells changed (expected rec+{exp}); NO restore written (no guessed value)", changed.len()));
    };
    log(format!("  restore: id {:#06x} <- {restore:#06x}", p.id));
    d.write(tr, p.id, restore).map_err(|e| format!("STOP: restore write failed: {e}; id {:#06x} must get {restore:#06x}", p.id))?;
    let back = read(d, "read after the restore failed").map_err(|e| format!("STOP: {e}; the restore ({restore:#06x}) is not checked"))?;
    let (left_side, left): (Vec<CellDiff>, Vec<CellDiff>) =
        record_diffs(saved, &back, tr).into_iter().filter(|c| !drift.contains(&c.at)).partition(|c| is_wishes_side_effect(c.at));
    for c in &left_side {
        log(format!("  after restore (Wishes side effect left, not judged): {}", line(c, base)));
    }
    let out = outside_diffs(saved, &back, tr);
    if !out.is_empty() {
        log(format!("  outside T{}'s record {} kit byte(s) differ from the saved kit (not judged): {:?}", tr + 1, out.len(), out));
    }
    if !left.is_empty() {
        for c in &left {
            log(format!("  NOT RESTORED: {}", line(c, base)));
        }
        return Err(format!("STOP: RESTORE FAILED on T{}: {} cell(s) of the record differ from the saved kit (listed above)", tr + 1, left.len()));
    }
    log(format!("  restored: T{}'s whole record equals the saved kit (but the drift cells)", tr + 1));
    verdict
}

#[cfg(test)]
mod tests {
    use super::*;

    const KIT: &[u8] = include_bytes!("../../../testdata/kit_probe.raw");
    const T: u8 = 2; // T3 DRUM
    const DCAY: usize = 44 + 2 * 31; // rec+106

    /// A DN2 whose id writes `writes_to` (record offsets: all of them take the value), whose `drift` cells change
    /// at every read, and which can ignore writes.
    struct Fake {
        kit: Vec<u8>,
        writes_to: Vec<usize>,
        drift: Vec<usize>,
        reads: u8,
        ignore_writes_after: usize,
        writes: usize,
    }

    impl Fake {
        fn new(writes_to: &[usize]) -> Fake {
            Fake { kit: KIT.to_vec(), writes_to: writes_to.to_vec(), drift: vec![44], reads: 0, ignore_writes_after: usize::MAX, writes: 0 }
        }
    }

    impl Dn2 for Fake {
        fn read_kit(&mut self) -> Result<Vec<u8>, String> {
            self.reads += 1;
            let base = SOUND_BASE + SOUND_LEN * T as usize;
            for at in &self.drift {
                self.kit[base + at] = self.reads;
            }
            Ok(self.kit.clone())
        }
        fn write(&mut self, _t: u8, _id: u16, raw: u16) -> Result<(), String> {
            self.writes += 1;
            if self.writes > self.ignore_writes_after {
                return Ok(());
            }
            let base = SOUND_BASE + SOUND_LEN * T as usize;
            for at in &self.writes_to {
                self.kit[base + at..base + at + 2].copy_from_slice(&raw.to_be_bytes());
            }
            Ok(())
        }
    }

    fn plan(expected: Option<usize>) -> Plan {
        Plan { track: T, id: 0x0102, expected, delta: 5, max: 127 }
    }

    fn go(f: &mut Fake, p: &Plan) -> (Result<(), String>, Vec<String>) {
        let saved = f.read_kit().unwrap();
        let mut lines = Vec::new();
        let r = run(f, &saved, p, &mut |l| lines.push(l));
        (r, lines)
    }

    fn same_but_drift(a: &[u8], b: &[u8]) -> bool {
        record_diffs(a, b, T).iter().all(|c| c.at == 44)
    }

    #[test]
    fn right_map_passes_and_restores() {
        let mut f = Fake::new(&[DCAY]);
        let (r, _) = go(&mut f, &plan(Some(DCAY)));
        assert_eq!(r, Ok(()));
        assert!(same_but_drift(KIT, &f.kit));
    }

    #[test]
    fn a_wrong_map_is_restored_from_the_cell_that_really_changed() {
        let mut f = Fake::new(&[DCAY + 2]); // the id really lives one cell further
        let (r, lines) = go(&mut f, &plan(Some(DCAY)));
        assert!(r.unwrap_err().contains("WRONG MAP"));
        assert!(same_but_drift(KIT, &f.kit), "the DN2 was left changed: {lines:?}");
    }

    #[test]
    fn two_unexpected_cells_mean_no_guessed_restore() {
        let mut f = Fake::new(&[DCAY + 2, DCAY + 4]);
        let (r, _) = go(&mut f, &plan(Some(DCAY)));
        assert!(r.unwrap_err().contains("NO restore written"));
        assert_eq!(f.writes, 1);
    }

    #[test]
    fn a_failed_restore_lists_each_cell_with_its_saved_value() {
        let mut f = Fake::new(&[DCAY]);
        f.ignore_writes_after = 1; // the restore is lost
        let (r, lines) = go(&mut f, &plan(Some(DCAY)));
        assert!(r.unwrap_err().contains("RESTORE FAILED"));
        let saved = u16::from_be_bytes([KIT[SOUND_BASE + SOUND_LEN * 2 + DCAY], KIT[SOUND_BASE + SOUND_LEN * 2 + DCAY + 1]]);
        let nr: Vec<&String> = lines.iter().filter(|l| l.contains("NOT RESTORED")).collect();
        assert_eq!(nr.len(), 1);
        assert!(nr[0].contains("rec+106") && nr[0].contains(&format!("saved {saved:#06x}")), "{nr:?}");
    }

    #[test]
    fn unknown_or_drifting_cells_are_never_written() {
        let mut f = Fake::new(&[DCAY]);
        assert!(go(&mut f, &plan(None)).0.unwrap_err().starts_with("no write"));
        assert!(go(&mut f, &plan(Some(44))).0.unwrap_err().starts_with("no write"));
        assert_eq!(f.writes, 0);
    }

    #[test]
    fn wishes_link_lane_and_dep_cells_are_listed_not_failing() {
        // measured 2026-12-17: a DTUN edit also attached the link (7 cells) and set the 3 DEP cells
        let mut f = Fake::new(&[DCAY, 36, 52, 60, 68, 76, 84, 86, 88, 90]);
        let (r, lines) = go(&mut f, &plan(Some(DCAY)));
        assert_eq!(r, Ok(()), "{lines:?}");
        assert!(lines.iter().filter(|l| l.contains("expected Wishes side effect")).count() >= 9, "{lines:?}");
        // the fake restores every written cell to the old value: only the side-effect cells may differ
        assert!(record_diffs(KIT, &f.kit, T).iter().all(|c| c.at == 44 || is_wishes_side_effect(c.at)));
        // any other cell next to them still fails
        let mut f = Fake::new(&[DCAY, 36, 86, 216]);
        let (r, lines) = go(&mut f, &plan(Some(DCAY)));
        assert!(r.is_err());
        assert!(lines.iter().any(|l| l.starts_with("  after write: rec+216")), "{lines:?}");
        assert!(!lines.iter().any(|l| l.starts_with("  after write: rec+36") || l.starts_with("  after write: rec+86")), "{lines:?}");
    }

    #[test]
    fn the_whole_record_is_judged_not_only_the_written_cell() {
        // the write also moves a cell far from the expected one (a send): fails, and that cell is reported
        let mut f = Fake::new(&[DCAY, 216]);
        f.ignore_writes_after = 1;
        let (r, lines) = go(&mut f, &plan(Some(DCAY)));
        assert!(r.is_err());
        assert!(lines.iter().any(|l| l.contains("NOT RESTORED") && l.contains("rec+216")), "{lines:?}");
    }
}
