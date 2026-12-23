// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A machine change, its undo and its redo on the connected DN2, with no window. It CHANGES track `DN2_TRACK` (1..16, 3 when
//! not given) of the kit that is loaded and puts it back; nothing is saved. Only by hand, with nobody else on the DN2:
//!
//!     DN2D_EXE=$PWD/target/release/dn2d cargo test -p dn2ui --lib live_undo -- --ignored --nocapture

use super::*;
use crate::history::all_wishes;
use crate::host::Host;
use crate::record::Rec;
use crate::view::Sel;
use crate::wpoll::View;
use obclient::kit::{SOUND_BASE, SOUND_LEN, TYPE_OFFSET};
use obclient::layout;
use std::time::Duration;
use wishmidi::wedit::{EnvItem, F2Item, InsertField, WeditItem};

/// What a kit read holds from here on changes by itself: no value of ours is there.
const KIT_END: usize = 10_150;
const FRAME: Duration = Duration::from_millis(8);
const LIMIT: Duration = Duration::from_secs(20);

/// What the DN2 holds of one track: the sound's record, command 90's values, the Wishes record's routes and LFO depths as text.
struct Held {
    record: Vec<u8>,
    /// The kit around the sixteen sounds.
    around: Vec<(usize, u8)>,
    wishes: Vec<(u8, WeditItem, u16)>,
    link: String,
}

struct Live {
    a: App,
    t: u8,
}

impl Live {
    fn frame(&mut self) {
        let ctx = self.a.ctx.clone();
        ctx.run_ui(Default::default(), |ui| self.a.ui(ui)).textures_delta.clear();
        self.a.dirty_since = None; // the app's own settings file is left alone
        std::thread::sleep(FRAME);
    }

    fn until(&mut self, what: &str, ok: impl Fn(&App) -> bool) -> Duration {
        let start = Instant::now();
        while !ok(&self.a) {
            assert!(start.elapsed() < LIMIT, "{what}: not within {LIMIT:?}; {}", self.a.note);
            self.frame();
        }
        start.elapsed()
    }

    fn wait(&mut self, d: Duration) {
        let end = Instant::now() + d;
        while Instant::now() < end {
            self.frame();
        }
    }

    fn idle(&mut self) -> Duration {
        self.until("idle", |a| a.pending.is_empty() && a.restore.is_none() && a.restores.is_empty() && a.machine_job.is_none() && !a.wedit_ui.busy())
    }

    /// Reads everything again, then takes what is there.
    fn held(&mut self) -> Held {
        self.idle();
        self.wait(Duration::from_millis(600));
        let t = self.t;
        self.a.midi.wedit.read(&self.a.midi, t);
        if let Link::Up(c) = &self.a.link {
            c.transport.request_kit().unwrap();
        }
        self.wait(Duration::from_millis(2500));
        let Link::Up(c) = &self.a.link else { panic!("no link") };
        let link = match c.model.wishes_view(t) {
            // what it says, not how it is stored: after an edit it also holds values that equal the defaults
            View::Got(d) => format!("{:#?}\n{:#?}\n{:04x?}", d.routes, d.attenuverters, d.tags),
            _ => "no record".into(),
        };
        let sounds = SOUND_BASE..SOUND_BASE + 16 * SOUND_LEN;
        let around = c.model.kit.raw.iter().copied().enumerate().take(KIT_END).filter(|(i, _)| !sounds.contains(i)).collect();
        Held { around, record: c.model.kit.sounds[t as usize].raw().to_vec(), wishes: self.a.wedit_ui.state(t).map(|s| all_wishes(s, t)).unwrap_or_default(), link }
    }

    fn name(&self, ty: u8) -> String {
        let Link::Up(c) = &self.a.link else { panic!("no link") };
        c.model.catalog().machine_name(ty).to_string()
    }

    fn knob(&mut self, id: u16, v: u16) {
        let Link::Up(c) = &mut self.a.link else { panic!("no link") };
        self.a.past.lock().unwrap().history.pressed();
        Rec::new(&self.a.ctx, &self.a.past, Instant::now()).param(&c.model, self.t, id, v);
        c.model.set_local(self.t, id, v);
        self.a.pending.insert(Model::key(self.t, id), v);
        self.idle();
    }

    fn wish(&mut self, item: WeditItem, v: u16) {
        self.a.past.lock().unwrap().history.pressed();
        if !self.a.wedit_ui.set_wire(self.t, item, v) {
            println!("  {} = {v}: not sent ({})", item.name(), self.a.wedit_ui.note().unwrap_or("it has that value"));
        }
        self.idle();
        self.wait(Duration::from_millis(150));
    }

    fn press(&mut self, undo: bool) -> Duration {
        self.a.ask(undo);
        self.frame();
        self.idle()
    }

    /// What cells of the record no parameter of machine `ty` has: they keep what the machine before left there.
    fn unused(&self, ty: u8, at: usize) -> bool {
        let Link::Up(c) = &self.a.link else { panic!("no link") };
        let slot = layout::MACHINE_SLOT_FIRST..=layout::MACHINE_SLOT_LAST;
        let of_machine = slot.filter_map(layout::machine_cell).any(|c| c == at & !1);
        of_machine && !crate::restore::machine_cells(c.model.catalog(), ty).iter().any(|(_, c)| *c == at & !1)
    }

    /// What differs, as lines; nothing when both are the same.
    fn differ(&self, a: &Held, b: &Held) -> Vec<String> {
        let mut out: Vec<String> = (0..a.record.len()).filter(|i| a.record[*i] != b.record[*i]).map(|i| format!("record byte {i} (0x{i:x}): {:02x} -> {:02x}", a.record[i], b.record[i]) + if self.unused(b.record[TYPE_OFFSET], i) { " (this machine has no parameter there)" } else { "" }).collect();
        out.extend(a.around.iter().zip(&b.around).filter(|(p, q)| p != q).map(|(p, q)| format!("kit byte {} (0x{:x}): {:02x} -> {:02x}", p.0, p.0, p.1, q.1)));
        out.extend(a.wishes.iter().filter_map(|(_, i, v)| {
            let now = b.wishes.iter().find(|w| w.1 == *i).map(|w| w.2);
            (now != Some(*v)).then(|| format!("{}: {v} -> {now:?}", i.name()))
        }));
        let (x, y): (Vec<_>, Vec<_>) = (a.link.lines().collect(), b.link.lines().collect());
        if x.len() != y.len() {
            out.push(format!("Wishes record: {} lines -> {}", x.len(), y.len()));
        }
        out.extend(x.iter().zip(&y).filter(|(p, q)| p != q).map(|(p, q)| format!("Wishes record: {} -> {}", p.trim(), q.trim())));
        out
    }
}

#[test]
#[ignore = "needs a DN2 and changes a track of its kit"]
fn live_undo() {
    let t = std::env::var("DN2_TRACK").ok().and_then(|t| t.parse::<u8>().ok()).unwrap_or(3) - 1;
    let mut settings = crate::app::load_settings();
    (settings.monitor, settings.auto_usb) = (false, false);
    settings.view = Sel::Track(t);
    let a = App::new(egui::Context::default(), settings, Host::Window);
    crate::theme::apply(&a.ctx);
    let mut l = Live { a, t };
    l.until("the link", |a| matches!(a.link, Link::Up(_)));
    l.until("command 90", |a| a.wedit_ui.editable(t));
    let start = l.held();
    for id in [0x57u16, 0x52, 0x61, 0x4f] {
        let Link::Up(c) = &l.a.link else { panic!("no link") };
        println!("{}: {:?}, cell {:?}", c.model.param_label(t, id), c.model.current(t, id), layout::common_cell(id));
    }
    let first = start.record[TYPE_OFFSET];
    println!("T{}: {}, {} Wishes values", t + 1, l.name(first), start.wishes.len());

    // a sound with something in every place: LFO 1 depth and destination, LFO 2 speed, FILTER 2, ENV2, an FX swap, INSERT
    let dest = {
        let Link::Up(c) = &l.a.link else { panic!("no link") };
        c.model.catalog().common(0x27).and_then(crate::matrix::dest_of_param).expect("the filter's frequency")
    };
    for (id, v) in [(0x57u16, 0x5000u16), (0x52, u16::from(dest) << 8), (0x61, 0x3800), (0x4f, 0x2300)] {
        l.knob(id, v);
        println!("    set {id:#x} to {v:#x}");
    }
    for (item, v) in [
        (WeditItem::Filter2(F2Item::Type), 3),
        (WeditItem::Filter2(F2Item::Freq), 0x3c00),
        (WeditItem::Filter2(F2Item::Res), 44),
        (WeditItem::EnvLfo(EnvItem::Atk), 21),
        (WeditItem::EnvLfo(EnvItem::HKnob), 90),
        (WeditItem::Insert(InsertField::Type), 2),
        (WeditItem::Insert(InsertField::K1), 77),
        (WeditItem::Insert(InsertField::Mix), 99),
    ] {
        l.wish(item, v);
    }
    let set = l.held();
    let changed = l.differ(&start, &set);
    println!("the sound made for the test: {} differences to the start", changed.len());
    changed.iter().for_each(|d| println!("    {d}"));

    // a destination changed for another one, and back
    l.knob(0x52, 79 << 8);
    let other = l.held();
    l.press(true);
    let back = l.held();
    println!("LFO 1 DEST to another and undone: {} then {} differences", l.differ(&set, &other).len(), l.differ(&set, &back).len());
    l.differ(&set, &back).iter().for_each(|d| println!("    NOT BACK {d}"));

    let mut bad = 0;
    let others: Vec<u8> = std::env::var("DN2_TYPES").unwrap_or_else(|_| "0,1".into()).split(',').filter_map(|x| x.parse().ok()).filter(|x| *x != first).collect();
    for to in others {
        println!("\n{} to {} ({to})", l.name(first), l.name(to));
        l.a.pick_machine(t, to);
        l.idle();
        let there = l.held();
        println!("  changed: {} differences", l.differ(&set, &there).len());
        assert_eq!(there.record[TYPE_OFFSET], to, "the machine did not change: {}", l.a.note);
        let took = l.press(true);
        println!("  undo {} ms: {}", took.as_millis(), l.a.note);
        let back = l.held();
        let d = l.differ(&set, &back);
        d.iter().for_each(|d| println!("    NOT BACK {d}"));
        bad += d.len();
        let took = l.press(false);
        println!("  redo {} ms: {}", took.as_millis(), l.a.note);
        let again = l.held();
        let d = l.differ(&there, &again);
        d.iter().for_each(|d| println!("    redo differs {d}"));
        let took = l.press(true);
        println!("  undo again {} ms: {}", took.as_millis(), l.a.note);
        let d = { let h = l.held(); l.differ(&set, &h) };
        d.iter().for_each(|d| println!("    NOT BACK {d}"));
        bad += d.len();
    }

    let mut steps = 0;
    while l.a.past().history.next_undo().is_some() && steps < 40 {
        l.press(true);
        steps += 1;
    }
    let end = l.held();
    let d = l.differ(&start, &end);
    println!("\nevery step undone ({steps}): {} differences to the start", d.len());
    d.iter().for_each(|d| println!("    LEFT {d}"));
    println!("values not back after a machine change: {bad}");
}

/// Every value of a track with a known cell, sent at three points and read back as the app reads it, then put back: what
/// does not come back as sent is listed. LFO 1..3's DEST over the filter's and the sends' slots.
#[test]
#[ignore = "needs a DN2 and changes a track of its kit"]
fn live_values() {
    let t = std::env::var("DN2_TRACK").ok().and_then(|t| t.parse::<u8>().ok()).unwrap_or(3) - 1;
    let mut link = crate::link::open_info(crate::link::Want::Auto).expect("the link").0;
    let mut read = move |id: u16, sent: Option<u16>| {
        let cell = layout::common_cell(id).expect("a cell");
        sent.into_iter().for_each(|v| obclient::send::write(link.as_ref(), t, id, v).unwrap());
        // the DN2 stores a moment after it took the value
        (0..8).map(|_| {
            std::thread::sleep(Duration::from_millis(25));
            layout::value_of_cell(id, link.read_kit().unwrap().cell_word(t as usize, cell).unwrap())
        })
        .find(|got| sent.is_none_or(|v| got >> 8 == v >> 8))
    };
    let c = obclient::Catalog::embedded();
    let (mut asked, mut wrong) = (0, Vec::new());
    for id in 1..0x180u16 {
        let Some(p) = c.common(id).filter(|_| layout::common_cell(id).is_some() && !crate::restore::LFO_DEP.contains(&id)) else { continue };
        let before = read(id, None).unwrap();
        let (lo, hi) = (p.min.max(0.0) as u16, p.max.clamp(0.0, 127.0) as u16);
        let points = if layout::LFO_DEST.contains(&id) { vec![74, 78, 79, 86, 88, 99] } else { vec![hi, lo + (hi - lo) / 2, lo] };
        for v in points {
            asked += 1;
            if read(id, Some(v << 8)).is_none() {
                wrong.push(format!("{id:#x} {} {}: {v} is not read back", p.page.as_deref().unwrap_or(""), p.short));
            }
        }
        put_back(&mut read, id, before);
    }
    println!("T{}: {asked} values sent, {} not read back as sent", t + 1, wrong.len());
    wrong.iter().for_each(|w| println!("    {w}"));
}

fn put_back(read: &mut impl FnMut(u16, Option<u16>) -> Option<u16>, id: u16, before: u16) {
    assert!(read(id, Some(before)).is_some(), "{id:#x} was not put back to {before:#x}");
}
