// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
use super::*;
use crate::wedit_io::WeditJob;
use egui_kittest::kittest::{NodeT, Queryable};
use egui_kittest::Harness;
use std::cell::RefCell;
use wishmidi::kitstore::{KitResult, PresetStoreState, ENTRY_ACTIVE, ENTRY_PROTECTED, ENTRY_USED, STATE_SAVED};

#[derive(Default)]
struct Rec(RefCell<Vec<WeditJob>>);

impl WeditSink for Rec {
    fn send_wedit(&self, job: WeditJob) {
        self.0.borrow_mut().push(job);
    }
}

impl Rec {
    fn writes(&self) -> Vec<KitWrite> {
        self.0.borrow().iter().filter_map(|j| if let WeditJob::Kit(KitJob::Write(w)) = j { Some(w.clone()) } else { None }).collect()
    }

    fn only_reads(&self) -> bool {
        self.0.borrow().iter().all(|j| matches!(j, WeditJob::Kit(KitJob::State | KitJob::KitList { .. } | KitJob::PresetList { .. })))
    }
}

const NO_RESULT: KitResult = KitResult { ticket: 0, op: 0, place: 0, target: 0, outcome: 0, code: 0 };

fn state(flags: u8) -> KitState {
    KitState { project_slot: Some(2), flags, pattern: 4, kit_name: "DEEP KIT".into(), results: [NO_RESULT; 4], serials: None }
}

fn entry(i: u16, used: bool, name: &str, flags: u8) -> Entry {
    Entry { index: i, flags: if used { ENTRY_USED | flags } else { flags }, machine: None, name: name.into() }
}

fn view() -> KitView {
    let mut k = KitView { supported: Some(true), state: Some(state(STATE_SAVED)), pstate: Some(PresetStoreState { flags: 0, results: [NO_RESULT; 4], serials: None }), ..Default::default() };
    for i in 0..14u16 {
        let flags = if i == 4 { ENTRY_ACTIVE } else { 0 };
        k.project.insert(i, entry(i, true, &format!("PATTERN KIT {}", i + 1), flags));
    }
    for i in 0..14u16 {
        let used = i % 3 != 2 || i == 5;
        let flags = if i == 5 { ENTRY_PROTECTED } else { 0 };
        k.library.insert(i, entry(i, used, &format!("LIB {}", i + 1), flags));
    }
    k
}

fn run<'a>(ui_state: &'a mut KitUi, kit: &'a KitView, rec: &'a Rec) -> Harness<'a> {
    let client = WeditClient::new();
    let mut h = Harness::builder().with_size(egui::vec2(760.0, 640.0)).build_ui(move |ui| ui_state.show_with(&ui.ctx().clone(), kit, &client, rec));
    h.run();
    h
}

fn disabled(h: &Harness<'_>, label: &str) -> bool {
    h.get_by_label(label).accesskit_node().is_disabled()
}

#[test]
fn opening_only_reads_and_asks_the_visible_pages() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.toggle();
    let kit = KitView { supported: Some(true), ..Default::default() };
    {
        let h = run(&mut k, &kit, &rec);
        assert!(h.query_all_by_label_contains("A01").next().is_some());
    }
    assert!(rec.only_reads());
    let jobs = rec.0.borrow().clone();
    assert!(jobs.contains(&WeditJob::Kit(KitJob::State)));
    assert!(jobs.contains(&WeditJob::Kit(KitJob::KitList { where_: 0, first: 0, count: 7 })), "the project's first page");
    assert!(jobs.contains(&WeditJob::Kit(KitJob::KitList { where_: 1, first: 0, count: 7 })), "the library's first page");
    assert!(rec.writes().is_empty());
}

#[test]
fn project_save_to_another_slot_asks_twice_then_sends_overwrite() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.toggle();
    let kit = view();
    {
        let mut h = run(&mut k, &kit, &rec);
        h.get_by_label("A07  PATTERN KIT 7").click();
        h.run();
        h.get_by_label("SAVE").click();
        h.run();
        assert!(h.query_all_by_label_contains("Save kit").next().is_some(), "the first question");
        assert!(h.query_by_label("Save kit 'DEEP KIT' to project slot A07?").is_some());
        assert!(rec.writes().is_empty(), "nothing before the yes");
        h.get_by_label("Save").click();
        h.run();
        assert!(h.query_by_label("Overwrite 'PATTERN KIT 7'?").is_some(), "the explicit second question");
        assert!(rec.writes().is_empty(), "still nothing");
    }
    // the second yes (the button is the modal's, not driven here: the flow is stepped directly)
    let flow = save_flow(Where::Project, 6, kit.project.get(&6), kit.state.as_ref().unwrap(), "");
    assert_eq!(flow.steps(), 2);
    let mut flow = flow;
    assert_eq!(flow.yes(), None);
    assert_eq!(
        flow.yes(),
        Some(KitWrite::KitSave { where_: 0, target: 6, overwrite: true, base_pattern: 4, name: String::new(), label: "Kit 'DEEP KIT' saved to project slot A07".into() })
    );
}

#[test]
fn the_own_project_slot_is_one_question_without_overwrite() {
    let kit = view();
    let mut flow = save_flow(Where::Project, 4, kit.project.get(&4), kit.state.as_ref().unwrap(), "ignored");
    assert_eq!(flow.steps(), 1);
    assert_eq!(flow.yes(), Some(KitWrite::KitSave { where_: 0, target: 0xFFFF, overwrite: false, base_pattern: 4, name: String::new(), label: "Kit 'DEEP KIT' saved to project slot A05".into() }));
}

#[test]
fn a_library_save_asks_overwrite_only_for_a_used_slot() {
    let kit = view();
    let st = kit.state.as_ref().unwrap();
    let mut used = save_flow(Where::Library, 0, kit.library.get(&0), st, "NEW NAME");
    assert_eq!(used.steps(), 2);
    assert_eq!(used.step().title, "Save kit 'NEW NAME' to library slot A001?");
    assert_eq!(used.yes(), None);
    assert_eq!(used.step().title, "Overwrite 'LIB 1'?");
    assert!(matches!(used.yes(), Some(KitWrite::KitSave { overwrite: true, target: 0, where_: 1, .. })));
    let mut free = save_flow(Where::Library, 2, kit.library.get(&2), st, "");
    assert_eq!(free.steps(), 1);
    assert_eq!(free.yes(), Some(KitWrite::KitSave { where_: 1, target: 2, overwrite: false, base_pattern: 4, name: String::new(), label: "Kit 'DEEP KIT' saved to library slot A003".into() }));
}

#[test]
fn load_warns_about_lost_changes_and_guards_the_pattern() {
    let kit = view();
    let st = kit.state.as_ref().unwrap();
    let mut f = load_flow(Where::Library, 1, kit.library.get(&1), st);
    assert!(f.step().title.starts_with("Load kit 'LIB 2'"));
    assert!(f.step().body.contains("Unsaved changes"));
    assert_eq!(f.yes(), Some(KitWrite::KitLoad { where_: 1, source: 1, base_pattern: 4, label: "Kit loaded into pattern A05".into() }));
    let mut own = load_flow(Where::Project, 4, kit.project.get(&4), st);
    assert!(own.step().title.starts_with("Reload the active pattern's kit"));
    assert!(matches!(own.yes(), Some(KitWrite::KitLoad { where_: 0, source: 0xFFFF, .. })));
}

#[test]
fn load_through_the_window_sends_nothing_until_the_yes() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.toggle();
    let kit = view();
    let mut h = run(&mut k, &kit, &rec);
    h.get_by_label("A002  LIB 2").click();
    h.run();
    h.get_by_label("LOAD").click();
    h.run();
    assert!(h.query_by_label_contains("Unsaved changes").is_some());
    h.get_by_label("Cancel").click();
    h.run();
    assert!(rec.writes().is_empty(), "Cancel sends nothing");
    assert!(h.query_by_label_contains("Unsaved changes").is_none());
}

#[test]
fn everything_is_disabled_with_a_reason_when_the_dn2_cannot_write() {
    for (flags, project, why) in [(STATE_SAVED | wishmidi::kitstore::STATE_JOB_PENDING, 2u8, "busy"), (STATE_SAVED | wishmidi::kitstore::STATE_VIEW_OPEN, 2, "menu"), (0, 2, "saved again")] {
        let rec = Rec::default();
        let mut k = KitUi::new();
        k.toggle();
        let mut kit = view();
        kit.state = Some(KitState { project_slot: Some(project), flags, ..state(0) });
        let mut h = run(&mut k, &kit, &rec);
        h.get_by_label("A07  PATTERN KIT 7").click();
        h.run();
        assert!(disabled(&h, "SAVE") && disabled(&h, "LOAD"), "{why}");
        let blocked = kit.state.as_ref().unwrap().blocked(true).unwrap();
        assert!(blocked.contains(why), "{blocked}");
    }
    let mut kit = view();
    kit.state = Some(KitState { project_slot: None, ..state(STATE_SAVED) });
    assert!(kit.state.as_ref().unwrap().blocked(true).unwrap().contains("not saved"));
    assert_eq!(kit.state.as_ref().unwrap().blocked(false), None, "the library does not need a saved project");
}

#[test]
fn a_protected_or_empty_slot_blocks_its_button() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.toggle();
    let kit = view();
    let mut h = run(&mut k, &kit, &rec);
    h.get_by_label("A006  LIB 6").click();
    h.run();
    assert!(disabled(&h, "SAVE"), "write-protected library slot");
    assert!(!disabled(&h, "LOAD"));
    h.get_by_label("A003  ·").click();
    h.run();
    assert!(!disabled(&h, "SAVE") && disabled(&h, "LOAD"), "an empty slot can be saved to, not loaded");
}

#[test]
fn a_dn2_without_the_commands_says_so_and_sends_no_write() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.toggle();
    let kit = KitView { supported: Some(false), msg: NEEDS_20.into(), ..Default::default() };
    let h = run(&mut k, &kit, &rec);
    assert!(h.query_all_by_label_contains(NEEDS_20).next().is_some());
    assert!(h.query_by_label("SAVE").is_none());
    assert!(rec.0.borrow().is_empty(), "no polling once it is known the DN2 has no 92 / 93");
}

#[test]
fn the_preset_window_asks_the_slot_and_overwrite_only_for_a_used_one() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.open_preset_save(2, 0, false);
    let mut kit = view();
    // a full bank: no empty slot to move to, so it stays on A001
    for n in 2..=256u16 {
        kit.presets.insert((0, n), Entry { index: n, flags: ENTRY_USED, machine: Some(14), name: "X".into() });
    }
    kit.presets.insert((0, 1), Entry { index: 1, flags: ENTRY_USED, machine: Some(14), name: "WARM PAD".into() });
    {
        let mut h = run(&mut k, &kit, &rec);
        assert!(h.query_by_label("A001 holds 'WARM PAD'").is_some());
        h.get_by_label("SAVE").click();
        h.run();
        assert!(h.query_by_label("Save T3's sound as preset A001?").is_some());
    }
    assert!(rec.writes().is_empty());
    assert!(rec.only_reads());
    let mut f = k.confirm.take().unwrap();
    assert_eq!(f.steps(), 2);
    assert_eq!(f.yes(), None);
    assert_eq!(f.step().title, "Overwrite 'WARM PAD'?");
    assert_eq!(f.yes(), Some(KitWrite::PresetSave { track: 2, bank: 0, slot: 1, overwrite: true, name: String::new(), label: "Preset A001 saved".into() }));
}

#[test]
fn the_preset_window_starts_on_the_banks_first_empty_slot() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.open_preset_save(2, 0, false);
    let mut kit = view();
    for n in 1..=3u16 {
        kit.presets.insert((0, n), Entry { index: n, flags: ENTRY_USED, machine: Some(14), name: format!("P{n}") });
    }
    kit.presets.insert((0, 4), Entry { index: 4, flags: 0, machine: Some(0), name: String::new() });
    let h = run(&mut k, &kit, &rec);
    assert!(h.query_by_label("A004 is free").is_some());
}

#[test]
fn a_midi_track_cannot_be_saved_as_a_preset() {
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.open_preset_save(5, 1, true);
    let mut kit = view();
    kit.presets.insert((1, 1), Entry { index: 1, flags: 0, machine: Some(0), name: String::new() });
    let h = run(&mut k, &kit, &rec);
    assert!(disabled(&h, "SAVE"));
    assert!(h.query_by_label("B001 is free").is_some());
}

#[test]
fn the_pictures() {
    let Ok(dir) = std::env::var("DN2APP_KIT_PNG") else { return };
    let rec = Rec::default();
    let mut k = KitUi::new();
    k.toggle();
    let mut kit = view();
    kit.msg = "Kit 'DEEP KIT' saved to library slot A001".into();
    kit.msg_ok = true;
    let mut h = run(&mut k, &kit, &rec);
    h.get_by_label("A001  LIB 1").click();
    h.run();
    h.get_by_label("SAVE").click();
    h.run();
    h.get_by_label("Save").click();
    h.run();
    // the window with its question on top: the overwrite step
    h.render().expect("render").save(format!("{dir}/kit_confirm.png")).expect("png");
    h.get_by_label("Cancel").click();
    h.run();
    h.get_by_label("A07  PATTERN KIT 7").click();
    h.run();
    h.render().expect("render").save(format!("{dir}/kit_window.png")).expect("png");
}
