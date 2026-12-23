// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Total Recall through dn2d with a fake DN2 that answers like the recorded one.

mod common;

use common::{Dir, Running};
use dn2d::fake::OnSet;
use dn2d::recall::{Allow, News, WISHES_ON_STOCK};
use dn2d::{Client, ClientEvent};
use obclient::recall::{Made, Project, TRAILER_MAGIC};
use std::path::PathBuf;
use std::sync::mpsc::Receiver;
use std::time::{Duration, Instant};

const GET: &[u8] = include_bytes!("../../../testdata/recall_get.raw");

struct Rig {
    d: Running,
    c: Client,
    ev: Receiver<ClientEvent>,
    dir: Dir,
}

impl Rig {
    fn new(tag: &str, allow: Allow, on_set: OnSet) -> Rig {
        let dir = Dir::new(tag);
        let mut cfg = dir.config();
        cfg.recall = allow;
        let d = Running::start(cfg);
        d.fake.set_project(GET, on_set);
        let c = Client::connect(dir.client("recall")).unwrap();
        let ev = c.take_events().unwrap();
        Rig { d, c, ev, dir }
    }

    /// A DN2 whose firmware takes trailers.
    fn ours(tag: &str, on_set: OnSet) -> Rig {
        let r = Rig::new(tag, Allow::CopyAndLoad, on_set);
        r.d.fake.take_trailers(0);
        r
    }

    fn news(&self) -> News {
        loop {
            // the fake packs a 2 MB answer for about 40 s in a debug build, between the copy's first news and its end
            if let ClientEvent::Recall { mine, news } = self.ev.recv_timeout(Duration::from_secs(90)).expect("news") {
                assert!(mine);
                return news;
            }
        }
    }

    /// The fake's project with a trailer of ours behind it, in a file.
    fn other(&self) -> (Project, PathBuf) {
        let mut inner = Project::from_wire(GET).unwrap().inner().to_vec();
        inner.extend_from_slice(&TRAILER_MAGIC.to_le_bytes());
        inner.extend_from_slice(&4u32.to_le_bytes());
        inner.extend_from_slice(b"MTRL");
        let p = Project::from_inner(inner).unwrap();
        let f = self.dir.0.join("other.dn2r");
        std::fs::write(&f, p.inner()).unwrap();
        (p, f)
    }

    fn snapshots(&self) -> usize {
        std::fs::read_dir(self.dir.0.join("snapshots")).map(|d| d.count()).unwrap_or(0)
    }

    /// A project other than the fake's, with `made` as its firmware word, in a file.
    fn changed(&self, made: Option<Made>) -> (Project, PathBuf) {
        let mut image = Project::from_wire(GET).unwrap().image().to_vec();
        image[0xae_02ec] ^= 1;
        let p = Project::from_image(&image).unwrap();
        let p = made.map_or(p.clone(), |m| p.with_made(&m));
        let f = self.dir.0.join("changed.dn2r");
        std::fs::write(&f, p.inner()).unwrap();
        (p, f)
    }

    fn sets(&self) -> usize {
        self.d.fake.sent().iter().filter(|b| b.len() > 15 && b[14..16] == [0x10, 0x1d]).count()
    }
}

#[test]
fn nothing_goes_out_while_it_is_switched_off() {
    let r = Rig::new("recall-off", Allow::Off, OnSet::Load);
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Off);
    let r2 = Rig::new("recall-copyonly", Allow::Copy, OnSet::Load);
    let (_, f) = r2.other();
    r2.c.recall_load(&f, false).unwrap();
    assert_eq!(r2.news(), News::Off);
    assert!(r.d.fake.sent().is_empty() && r2.d.fake.sent().is_empty());
}

#[test]
fn by_default_it_is_on_with_stock_and_where_the_firmware_tells_about_its_box() {
    let r = Rig::new("recall-default", Allow::ByFirmware, OnSet::Load);
    let (_, f) = r.other();
    let none = |what: &str| {
        r.c.recall_copy().unwrap();
        assert_eq!((r.news(), r.news()), (News::Copying, News::Off), "{what}");
        r.c.recall_load(&f, true).unwrap();
        assert_eq!((r.news(), r.news()), (News::Copying, News::Off), "{what}");
        assert!(r.d.fake.sent().is_empty(), "{what}");
    };
    r.d.fake.wishes_11();
    none("Wishes 1.1.x");
    r.d.fake.take_trailers(0);
    none("takes our data, does not tell about the box");
    r.d.fake.lamp_box(Some((0, 0)));
    r.c.recall_copy().unwrap();
    assert!(matches!((r.news(), r.news()), (News::Copying, News::Copied { .. })));
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert!(matches!(r.news(), News::Loaded { same: true, snapshot: Some(_), .. }));
    // it has told, so silence is a fault now, not another firmware
    r.d.fake.lamp_box(None);
    r.c.recall_load(&f, false).unwrap();
    assert_eq!(r.news(), News::Copying);
    assert!(matches!(r.news(), News::Failed(w) if w.contains("did not answer")));
}

#[test]
fn a_late_first_answer_does_not_switch_it_off() {
    let r = Rig::new("recall-late", Allow::ByFirmware, OnSet::Load);
    r.d.fake.wishes_11();
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Copying);
    std::thread::sleep(Duration::from_millis(500));
    r.d.fake.take_trailers(0);
    r.d.fake.lamp_box(Some((0, 0)));
    assert!(matches!(r.news(), News::Copied { .. }));
}

#[test]
fn stock_copies_and_loads_and_says_so_in_every_copy() {
    let r = Rig::new("recall-stock", Allow::ByFirmware, OnSet::Load);
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Copying);
    let News::Copied { file } = r.news() else { panic!("no copy") };
    let copy = Project::from_inner(std::fs::read(file).unwrap()).unwrap();
    assert_eq!(copy.made(), Some(Made::Stock));
    assert_eq!(copy.inner(), Project::from_wire(GET).unwrap().with_made(&Made::Stock).inner());
    let (want, f) = r.changed(Some(Made::Stock));
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::WouldCut), "a load that changes a stock DN2 asks first");
    assert_eq!((r.sets(), r.snapshots()), (0, 0));
    r.c.recall_load(&f, true).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    let News::Loaded { same: true, snapshot: Some(snap), missing: None } = r.news() else { panic!("not loaded") };
    let snap = Project::from_inner(std::fs::read(snap).unwrap()).unwrap();
    assert_eq!((snap.made(), snap.image()), (Some(Made::Stock), Project::from_wire(GET).unwrap().image()), "the snapshot is a stock copy");
    let held = Project::from_wire(&r.d.fake.project().unwrap()).unwrap();
    assert_eq!((held.image(), held.made()), (want.image(), None), "the word never goes to the DN2");
    // the snapshot goes back as well
    let back = r.dir.0.join("back.dn2r");
    std::fs::write(&back, snap.inner()).unwrap();
    r.c.recall_load(&back, true).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert!(matches!(r.news(), News::Loaded { same: true, .. }));
    assert_eq!(Project::from_wire(&r.d.fake.project().unwrap()).unwrap().image(), Project::from_wire(GET).unwrap().image());
}

#[test]
fn a_copy_made_on_wishes_is_refused_on_stock_before_anything_is_written() {
    for allow in [Allow::ByFirmware, Allow::CopyAndLoad] {
        let r = Rig::new("recall-wishes-on-stock", allow, OnSet::Load);
        let refused = |f: &PathBuf, what: &str| {
            r.c.recall_load(f, true).unwrap();
            assert_eq!((r.news(), r.news()), (News::Copying, News::Failed(WISHES_ON_STOCK.into())), "{what}");
        };
        refused(&r.changed(Some(Made::Wishes { version: Some("2.0.0".into()) })).1, "Wishes 2.0");
        refused(&r.changed(Some(Made::Wishes { version: None })).1, "a Wishes without its version");
        refused(&r.changed(None).1, "no word: made before 2026-12-21, on Wishes 2.0");
        let (p, f) = r.other();
        std::fs::write(&f, p.with_made(&Made::Stock).inner()).unwrap();
        refused(&f, "Wishes' trailer under a stock word");
        assert!(r.d.fake.sent().is_empty(), "not even the snapshot's GET");
        assert_eq!((r.snapshots(), r.d.fake.project().unwrap()), (0, GET.to_vec()));
    }
}

#[test]
fn a_stock_copy_loads_on_wishes() {
    let r = Rig::new("recall-stock-on-wishes", Allow::ByFirmware, OnSet::Load);
    r.d.fake.take_trailers(0);
    r.d.fake.lamp_box(Some((0, 0)));
    let (want, f) = r.changed(Some(Made::Stock));
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    let News::Loaded { same: true, snapshot: Some(snap), .. } = r.news() else { panic!("not loaded") };
    assert_eq!(Project::from_wire(&r.d.fake.project().unwrap()).unwrap().image(), want.image());
    let snap = Project::from_inner(std::fs::read(snap).unwrap()).unwrap();
    assert_eq!(snap.made(), Some(Made::Wishes { version: Some("2.0.0".into()) }), "what the Wishes DN2 held is a Wishes copy");
}

#[test]
fn a_song_record_stock_would_halt_on_is_never_sent() {
    let r = Rig::new("recall-rows", Allow::ByFirmware, OnSet::Load);
    let mut image = Project::from_wire(GET).unwrap().image().to_vec();
    let at = 0xc3_ee04 + 0x147; // song record 0, its row count
    image[at..at + 2].copy_from_slice(&100u16.to_be_bytes());
    let word = Project::from_wire(GET).unwrap().with_made(&Made::Stock);
    let word = &word.inner()[Project::from_wire(GET).unwrap().inner().len()..];
    let f = r.dir.0.join("rows.dn2r");
    std::fs::write(&f, [&lz4_wire(&image)[..], word].concat()).unwrap();
    r.c.recall_load(&f, true).unwrap();
    assert!(matches!(r.news(), News::Failed(w) if w.contains("100 rows")));
    assert!(r.d.fake.sent().is_empty());
}

#[test]
fn a_copy_lands_in_a_file() {
    let r = Rig::new("recall-copy", Allow::Copy, OnSet::Load);
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Copying);
    let News::Copied { file } = r.news() else { panic!("no copy") };
    assert_eq!(std::fs::read(file).unwrap(), Project::from_wire(GET).unwrap().with_made(&Made::Stock).inner());
    assert_eq!(r.d.fake.sent().len(), 1, "one GET, nothing else");
}

#[test]
fn a_copy_is_filed_for_a_client_that_has_left() {
    let Rig { c, d, dir, ev: _ } = Rig::new("recall-left", Allow::Copy, OnSet::Load);
    let into = dir.0.join("songs/7.dn2r");
    c.recall_copy_for(Some(&into), false).unwrap();
    drop(c);
    let until = Instant::now() + Duration::from_secs(10);
    while !into.exists() && Instant::now() < until {
        std::thread::sleep(Duration::from_millis(10));
    }
    assert_eq!(std::fs::read(&into).unwrap(), Project::from_wire(GET).unwrap().with_made(&Made::Stock).inner());
    drop(d);
}

#[test]
fn a_recall_keeps_a_snapshot_and_loads_the_project() {
    let r = Rig::ours("recall-load", OnSet::Load);
    let (want, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    let News::Loaded { same: true, snapshot: Some(snap), missing: None } = r.news() else { panic!("not loaded") };
    let wishes = Made::Wishes { version: Some("2.0.0".into()) };
    assert_eq!(std::fs::read(snap).unwrap(), Project::from_wire(GET).unwrap().with_made(&wishes).inner(), "what the DN2 held before");
    assert_eq!(Project::from_wire(&r.d.fake.project().unwrap()).unwrap().inner(), want.inner());
}

#[test]
fn the_same_project_is_not_sent_again() {
    let r = Rig::new("recall-same", Allow::CopyAndLoad, OnSet::Load);
    r.d.fake.wishes_11();
    let (_, f) = r.other(); // differs by its trailer only, and that is cut for this DN2
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loaded { same: true, snapshot: None, missing: None }));
    assert_eq!((r.sets(), r.snapshots()), (0, 0));
}

#[test]
fn no_on_the_dn2_changes_nothing() {
    let r = Rig::ours("recall-no", OnSet::No);
    let (_, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert!(matches!(r.news(), News::Cancelled { .. }));
    assert_eq!(r.d.fake.project().unwrap(), GET);
}

#[test]
fn damaged_files_and_a_missing_snapshot_folder_stop_it_before_anything_is_sent() {
    let r = Rig::ours("recall-bad", OnSet::Load);
    let (p, f) = r.other();
    std::fs::write(&f, &p.inner()[..5000]).unwrap();
    r.c.recall_load(&f, false).unwrap();
    assert!(matches!(r.news(), News::Failed(_)));
    assert!(r.d.fake.sent().is_empty());
    std::fs::write(&f, p.inner()).unwrap();
    std::fs::write(r.dir.0.join("snapshots"), b"a file where the folder should be").unwrap();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!(r.news(), News::Copying);
    assert!(matches!(r.news(), News::Failed(w) if w.contains("no snapshot")));
    assert_eq!(r.sets(), 0);
}

#[test]
fn the_dn2_leaving_and_a_second_job_are_said() {
    let r = Rig::ours("recall-gone", OnSet::Silence);
    let (_, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Busy);
    r.d.fake.unplug();
    assert!(matches!(r.news(), News::Failed(w) if w.contains("left USB")));
    let before = r.d.fake.sent().len();
    r.d.fake.plug();
    assert!(common::wait_for(Duration::from_secs(3), || r.d.fake.sent().len() > before), "the session left open is closed");
    let last = r.d.fake.sent().pop().unwrap();
    assert_eq!((&last[14..16], last[25]), (&[0x50, 0x00][..], 3));
}

#[test]
fn cutting_our_data_off_needs_a_yes() {
    let r = Rig::new("recall-cut", Allow::CopyAndLoad, OnSet::Load);
    r.d.fake.wishes_11();
    let mut image = Project::from_wire(GET).unwrap().image().to_vec();
    image[0xae_02ec] ^= 1;
    let changed = Project::from_image(&image).unwrap();
    let mut inner = changed.inner().to_vec();
    inner.extend_from_slice(&[TRAILER_MAGIC.to_le_bytes(), 4u32.to_le_bytes(), *b"MTRL"].concat());
    let f = r.dir.0.join("cut.dn2r");
    std::fs::write(&f, inner).unwrap();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::WouldCut));
    assert_eq!((r.sets(), r.snapshots()), (0, 0));
    r.c.recall_load(&f, true).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert!(matches!(r.news(), News::Loaded { same: true, snapshot: Some(_), missing: None }));
    assert_eq!(Project::from_wire(&r.d.fake.project().unwrap()).unwrap().inner(), changed.inner(), "loaded without the trailer");
}

#[test]
fn others_hear_of_a_job_that_is_not_theirs() {
    let r = Rig::new("recall-two", Allow::Copy, OnSet::Load);
    let other = Client::connect(r.dir.client("other")).unwrap();
    let ev = other.take_events().unwrap();
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Copying);
    let heard = std::iter::from_fn(|| ev.recv_timeout(Duration::from_secs(5)).ok()).find(|e| matches!(e, ClientEvent::Recall { .. }));
    assert_eq!(heard, Some(ClientEvent::Recall { mine: false, news: News::Copying }));
}

/// The fake's project with so many bytes behind it that do not pack.
fn with_noise(bytes: usize) -> Vec<u8> {
    let mut x = 1u32;
    let noise = (0..bytes).map(|_| {
        x = x.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        (x >> 24) as u8
    });
    let mut inner = Project::from_wire(GET).unwrap().inner().to_vec();
    inner.extend_from_slice(&[TRAILER_MAGIC.to_le_bytes(), (bytes as u32).to_le_bytes()].concat());
    inner.extend(noise);
    inner
}

fn lz4_wire(inner: &[u8]) -> Vec<u8> {
    let mut enc = lz4_flex::frame::FrameEncoder::new(Vec::new());
    std::io::Write::write_all(&mut enc, inner).unwrap();
    enc.finish().unwrap()
}

#[test]
fn a_project_too_full_to_come_back_is_not_taken_into_a_song() {
    let r = Rig::ours("recall-too-full", OnSet::Load);
    r.d.fake.set_project(&lz4_wire(&with_noise(2_100_000)), OnSet::Load);
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Copying);
    let News::Failed(why) = r.news() else { panic!("taken") };
    assert!(why.contains("too full for Total Recall"), "{why}");
}

#[test]
fn a_project_as_large_as_the_test_builds_large_case_goes_both_ways() {
    let r = Rig::ours("recall-large", OnSet::Load);
    let inner = with_noise(1_219_584);
    let f = r.dir.0.join("large.dn2r");
    std::fs::write(&f, &inner).unwrap();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert!(matches!(r.news(), News::Loaded { same: true, .. }));
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Copying);
    let News::Copied { file } = r.news() else { panic!("no copy") };
    let wishes = Made::Wishes { version: Some("2.0.0".into()) };
    assert!(std::fs::read(file).unwrap() == Project::from_inner(inner).unwrap().with_made(&wishes).inner());
}

#[test]
fn only_the_asker_stops_a_waiting_load() {
    let r = Rig::ours("recall-stop", OnSet::Silence);
    let (_, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    let other = Client::connect(r.dir.client("other")).unwrap();
    other.recall_cancel().unwrap();
    std::thread::sleep(Duration::from_millis(200));
    r.c.recall_copy().unwrap();
    assert_eq!(r.news(), News::Busy, "still running");
    r.c.recall_cancel().unwrap();
    assert!(matches!(r.news(), News::Failed(w) if w.contains("stopped")));
}

#[test]
fn the_question_on_the_dn2_is_followed() {
    let r = Rig::ours("recall-ask", OnSet::Ask);
    let (want, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news(), r.news()), (News::Copying, News::Loading, News::Asking));
    r.d.fake.answer(false);
    assert!(matches!(r.news(), News::Cancelled { .. }));
    assert_eq!(r.d.fake.project().unwrap(), GET, "the DN2 keeps its own");
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news(), r.news()), (News::Copying, News::Loading, News::Asking));
    r.d.fake.answer(true);
    assert_eq!(r.news(), News::Loading, "answered");
    assert!(matches!(r.news(), News::Loaded { same: true, .. }));
    assert_eq!(Project::from_wire(&r.d.fake.project().unwrap()).unwrap().inner(), want.inner());
}

#[test]
fn samples_this_dn2_lacks_are_said() {
    let r = Rig::ours("recall-samples", OnSet::Load);
    r.d.fake.take_trailers(2);
    let (_, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    let News::Loaded { same: true, missing: Some(m), .. } = r.news() else { panic!("not said") };
    assert_eq!(m, "2 samples are not on this DN2");
}

#[test]
fn a_no_to_missing_lamps_is_never_copied_into_the_song() {
    let r = Rig::ours("recall-lamps", OnSet::Load);
    let into = r.dir.0.join("songs/7.dn2r");
    let copy = || {
        let _ = std::fs::remove_file(&into);
        r.c.recall_copy_for(Some(&into), true).unwrap();
        assert_eq!(r.news(), News::Copying);
        (r.news(), into.exists())
    };
    r.d.fake.lamp_box(Some((2, 1)));
    let (_, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert_eq!(r.news(), News::Loaded { same: true, snapshot: newest(&r), missing: Some("1 machine or effect misses its lamp".into()) });
    assert!(matches!(copy(), (News::Copied { .. }, true)), "nobody answered yet");
    r.d.fake.lamp_box(Some((3, 0)));
    assert!(matches!(copy(), (News::Copied { .. }, true)), "YES");
    r.d.fake.lamp_box(Some((4, 0)));
    assert!(matches!(copy(), (News::Copied { .. }, true)), "a NO that loads nothing");
    for gone in [(4, 1), (4, 2), (4, 3), (5, 0)] {
        r.d.fake.lamp_box(Some(gone));
        assert_eq!(copy(), (News::AnotherProject, false), "{gone:?}");
    }
    // the person took the DN2's project: copied without asking, and the same song opened again finds it there
    r.c.recall_copy().unwrap();
    assert!(matches!((r.news(), r.news()), (News::Copying, News::Copied { .. })));
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loaded { same: true, snapshot: None, missing: None }));
    assert!(matches!(copy(), (News::Copied { .. }, true)), "an answer from before this load");
    // it told about its box before, and does not answer now
    r.d.fake.lamp_box(None);
    assert!(matches!(copy(), (News::Failed(_), false)));
}

#[test]
fn a_no_during_the_load_is_not_called_loaded() {
    let r = Rig::ours("recall-lamps-no", OnSet::Load);
    r.d.fake.lamp_box(Some((4, 2)));
    let (_, f) = r.other();
    r.c.recall_load(&f, false).unwrap();
    assert_eq!((r.news(), r.news()), (News::Copying, News::Loading));
    assert_eq!(r.news(), News::AnotherProject);
}

/// The snapshot a load just made.
fn newest(r: &Rig) -> Option<PathBuf> {
    std::fs::read_dir(r.dir.0.join("snapshots")).ok()?.filter_map(|e| Some(e.ok()?.path())).max()
}

#[test]
fn news_survive_the_socket() {
    let all = [
        News::Loaded { same: true, snapshot: None, missing: None },
        News::Loaded { same: false, snapshot: Some("/a b/c.dn2r".into()), missing: Some("1 sample is not on this DN2".into()) },
        News::Loaded { same: true, snapshot: Some("/x".into()), missing: None },
        News::Failed("why".into()),
        News::WouldCut,
        News::AnotherProject,
    ];
    for n in all {
        let (kind, text) = n.encode();
        assert_eq!(News::decode(kind, text), Ok(n));
    }
}
