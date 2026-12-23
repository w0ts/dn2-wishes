// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `--usb-set-machine TRACK TYPE` and `--usb-restore-track TRACK BACKUP_FILE` (B only, direct USB).
//!
//! set-machine: the whole kit saved first, then ONE sound header (class 06) built from the track's record as read
//! just before, with only the machine type changed; the kit read back; every changed cell printed.
//! restore-track: the saved track put back (`restore::plan`): header first, then every known cell, then the
//! level; the record read back and compared with the saved one.

use crate::headless::connect_with;
use crate::link::Want;
use crate::probe::{is_wishes_side_effect, outside_diffs, record_diffs};
use crate::restore::{self, LFO_DEP};
use obclient::layout::{common_cell, describe_cell};
use obclient::machines::{firmware_of, list, Firmware, RIFT};
use obclient::{send, Catalog, Kit, Transport};
use std::time::Duration;

/// The DN2 commits a machine in about 9,000 ColdFire instructions; this leaves room for the USB round trip.
const SETTLE: Duration = Duration::from_millis(800);
/// Between two value writes (Elektron's app sends about 100 a second).
const WRITE_GAP: Duration = Duration::from_millis(12);

fn read(t: &mut dyn Transport, what: &str) -> Result<Kit, String> {
    let mut last = String::new();
    for _ in 0..3 {
        std::thread::sleep(SETTLE);
        match t.read_kit() {
            Ok(k) => return Ok(k),
            Err(e) => last = e.to_string(),
        }
    }
    Err(format!("{what}: {last}"))
}

/// Save the whole kit under `capture/probe-backup/` before any write.
fn save_backup(kit: &[u8], name: &str) -> Result<String, String> {
    let dir = std::path::Path::new("capture/probe-backup");
    std::fs::create_dir_all(dir).map_err(|e| format!("no write: cannot make {}: {e}", dir.display()))?;
    let secs = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
    let path = dir.join(format!("{name}-{secs}.kit"));
    std::fs::write(&path, kit).map_err(|e| format!("no write: cannot save the kit to {}: {e}", path.display()))?;
    Ok(std::fs::canonicalize(&path).unwrap_or(path).display().to_string())
}

fn print_changes(before: &[u8], after: &[u8], tr: u8) {
    let diffs = record_diffs(before, after, tr);
    println!("T{} record: {} cell(s) changed", tr + 1, diffs.len());
    for d in &diffs {
        println!("  rec+{:<3} {:<26} {:#06x} -> {:#06x}", d.at, describe_cell(d.at), d.saved, d.now);
    }
    let out = outside_diffs(before, after, tr);
    println!("outside T{}'s record: {} byte(s) changed {:?}", tr + 1, out.len(), &out[..out.len().min(40)]);
}

fn close(mut t: Box<dyn Transport>) {
    t.close();
    println!("closed");
}

/// `--usb-set-machine TRACK TYPE [--then ID=VALUE,..]` (TRACK 1-16). `then`: values sent straight after it (id and stored value).
pub fn set_machine(track: u8, machine_type: u8, then: &[(u16, u16)]) -> Result<(), String> {
    let (mut t, model) = connect_with(Want::Usb).inspect_err(|e| println!("FAIL usb set-machine: {e} (nothing written)"))?;
    let tr = track - 1;
    let kit = model.kit;
    let fw = firmware_of(&kit);
    let name = Catalog::embedded().machine_name(machine_type);
    // what the DN2's lamps bring is not in the list: RIFT's, and the others Wishes names
    let lamp = fw == Firmware::Wishes && (RIFT.iter().any(|(t, _)| *t == machine_type) || obclient::machines::dn2_name(machine_type).is_some());
    if !list(fw).contains(&machine_type) && !lamp {
        close(t);
        let msg = format!("type {machine_type} ({name}) is not in the {fw:?} machine list {:?}; nothing written", list(fw));
        println!("FAIL usb set-machine: {msg}");
        return Err(msg);
    }
    let r = (|| -> Result<(), String> {
        let path = save_backup(&kit.raw, &format!("T{track}-machine"))?;
        println!("saved the whole kit before any write: {path}");
        let old = kit.sounds[tr as usize].machine_type;
        println!("T{track}: {} (type {old}) -> {name} (type {machine_type}), firmware {fw:?}", Catalog::embedded().machine_name(old));
        send::set_machine(t.as_ref(), tr, kit.sounds[tr as usize].raw(), machine_type).map_err(|e| e.to_string())?;
        then.iter().try_for_each(|(id, v)| send::write(t.as_ref(), tr, *id, *v)).map_err(|e| e.to_string())?;
        let after = read(t.as_mut(), "kit read after the machine change")?;
        print_changes(&kit.raw, &after.raw, tr);
        let now = after.sounds[tr as usize].machine_type;
        println!("undo: dn2app --usb-restore-track {track} {path}");
        if now == machine_type {
            println!("PASS usb set-machine: T{track} is {name} (type {now})");
            Ok(())
        } else {
            Err(format!("T{track} still reads type {now}"))
        }
    })();
    close(t);
    if let Err(e) = &r {
        println!("FAIL usb set-machine: {e}");
    }
    r
}

/// The record cells a restore leaves out of the verdict: the Wishes link lane and the LFO DEP cells move by
/// themselves on dn2-wishes (`probe::is_wishes_side_effect`).
fn left_out(at: usize) -> bool {
    is_wishes_side_effect(at) || LFO_DEP.iter().filter_map(|id| common_cell(*id)).any(|c| c == at)
}

/// `--usb-restore-track TRACK BACKUP_FILE [--hidden-slots]` (TRACK 1-16). `hidden_slots`: also write the machine
/// slots the current machine has no id for, with another machine's id for that slot (not known to be accepted).
pub fn restore_track(track: u8, backup: &str, hidden_slots: bool) -> Result<(), String> {
    let tr = track - 1;
    let raw = std::fs::read(backup).map_err(|e| format!("{backup}: {e}"))?;
    let saved = Kit::parse(&raw).map_err(|e| format!("{backup}: {e}"))?;
    let plan = restore::plan(&saved, tr, hidden_slots)?;
    println!("restore T{track} from {backup}: type {}, header + {} value(s)", plan.machine_type, plan.writes.len());
    for s in &plan.skipped {
        println!("  not restored: {s}");
    }
    if hidden_slots {
        println!("  --hidden-slots: {} slot(s) the machine has no id for, written with another machine's id:", plan.hidden.len());
        for h in &plan.hidden {
            println!("    {}", h.line(Catalog::embedded()));
        }
    }
    let (mut t, model) = connect_with(Want::Usb).inspect_err(|e| println!("FAIL usb restore-track: {e} (nothing written)"))?;
    if firmware_of(&model.kit) == Firmware::Stock && !obclient::machines::STOCK.contains(&plan.machine_type) {
        close(t);
        let msg = format!("the saved type {} is not a stock machine and this DN2 runs stock; nothing written", plan.machine_type);
        println!("FAIL usb restore-track: {msg}");
        return Err(msg);
    }
    let r = (|| -> Result<(), String> {
        let path = save_backup(&model.kit.raw, &format!("T{track}-before-restore"))?;
        println!("saved the whole kit before any write: {path}");
        let checked = send::check(send::CLASS_SOUND_HEADER, &plan.header).map_err(|e| e.to_string())?;
        t.send_checked(&checked).map_err(|e| e.to_string())?;
        let mid = read(t.as_mut(), "kit read after the header")?;
        let ty = mid.sounds[tr as usize].machine_type;
        if ty != plan.machine_type {
            return Err(format!("after the header T{track} reads type {ty}, wanted {}; no value written", plan.machine_type));
        }
        let mut failed = 0;
        for w in &plan.writes {
            if let Err(e) = send::write(t.as_ref(), tr, w.id, w.value) {
                println!("  write {:#06x} = {:#06x} failed: {e}", w.id, w.value);
                failed += 1;
            }
            std::thread::sleep(WRITE_GAP);
        }
        let after = read(t.as_mut(), "kit read after the values")?;
        let diffs: Vec<_> = record_diffs(&raw, &after.raw, tr).into_iter().filter(|d| !left_out(d.at)).collect();
        let lv = send::track_level_cell(tr).unwrap_or(0);
        let level_ok = raw.get(lv) == after.raw.get(lv);
        println!("T{track} compared with the saved record: {} cell(s) differ{}", diffs.len(), if level_ok { "" } else { "; the track level differs" });
        for d in &diffs {
            println!("  rec+{:<3} {:<26} saved {:#06x}, now {:#06x}", d.at, describe_cell(d.at), d.saved, d.now);
        }
        match (failed, diffs.is_empty() && level_ok) {
            (0, true) => Ok(()),
            (f, _) => Err(format!("{f} write(s) failed, {} cell(s) differ", diffs.len())),
        }
    })();
    close(t);
    match &r {
        Ok(()) => println!("PASS usb restore-track: T{track} matches {backup} (link lane and LFO DEP cells left out)"),
        Err(e) => println!("FAIL usb restore-track: {e}"),
    }
    r
}
