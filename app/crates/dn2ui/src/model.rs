// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What the screen shows, independent of egui: the kit's initial values plus the DN2's live changes.

use obclient::layout;
use obclient::{Catalog, Event, Kit, Param};
use crate::learn::Learned;
use crate::wpoll::{View, WishState};
use std::collections::HashMap;
use std::time::Instant;

/// One row of the parameter panel.
pub struct Row<'a> {
    pub param: &'a Param,
    /// u16 as on the wire (high byte = the 0..127 value), `None` = unknown ("—").
    pub value: Option<u16>,
    pub live: bool,
}

pub struct TrackView<'a> {
    pub machine_name: String,
    pub variant: Option<&'a str>,
    pub rows: Vec<Row<'a>>,
}

pub struct Model {
    pub kit: Kit,
    live: HashMap<(u8, u16), u16>,
    /// The DN2's active track, once it said so.
    pub active_track: Option<u8>,
    catalog: &'static Catalog,
    /// dn2-wishes' records (FILTER 2, ENV2, LFO 4, routes), fetched over MIDI by their kit links.
    pub wishes: WishState,
    /// Ids learned for engines we do not know (`learn`), and the ids waiting to be paired with a slot.
    pub learned: Learned,
    candidates: Vec<Candidate>,
    /// What the DN2's lamps gave it and what does not fit, once it said so (`wishmidi::lamps`).
    pub lamps: wishmidi::lamps::Lamps,
    /// The DN2 did not answer Wishes' live control (stock firmware): set by the app each frame.
    pub stock_fw: bool,
    /// The compressor routing the app sent last and when, shown until a kit read carries it (or [`ROUTE_HOLD`] passed).
    comp_route_sent: Option<(u32, Instant)>,
}

/// How long the app's own compressor routing is shown when no kit read carries it yet (the kit is read every 2 s).
pub const ROUTE_HOLD: std::time::Duration = std::time::Duration::from_secs(5);

/// A `30 05` id of an unknown engine, waiting for the next kit reads to show which slot moved.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Candidate {
    track: u8,
    id: u16,
    reads: u8,
}

/// A candidate is dropped after this many kit reads without any slot change on its track.
const CANDIDATE_READS: u8 = 3;

/// The machine-type parameter (Machine Type, id 0x0006): a change means the track's pages must be rebuilt.
pub const ID_MACHINE_TYPE: u16 = 0x0006;
/// The track field of kit-level values (kit FX / master), as in a class-09 message.
pub const KIT_TRACK: u8 = obclient::send::KIT_TRACK;

impl Model {
    pub fn new(kit: Kit) -> Model {
        let mut m = Model { kit, live: HashMap::new(), active_track: None, catalog: Catalog::embedded(), wishes: WishState::default(), learned: Learned::default(), candidates: Vec::new(), lamps: Default::default(), stock_fw: false, comp_route_sent: None };
        m.wishes.on_kit(&m.links(), Instant::now());
        m
    }

    /// Every sound's wishes link, as the last kit read carries it.
    pub fn links(&self) -> Vec<Option<obclient::Link>> {
        (0..self.kit.sounds.len() as u8).map(|t| self.wishes_link(t)).collect()
    }

    /// What the wishes pages show for this track.
    pub fn wishes_view(&self, track: u8) -> View<'_> {
        self.wishes.view(self.wishes_link(track))
    }

    /// Take one event in. Returns `true` when the kit must be read again (a machine type changed on the DN2).
    pub fn apply(&mut self, ev: &Event) -> bool {
        match ev {
            Event::Param(c) => {
                if c.id == ID_MACHINE_TYPE {
                    return true;
                }
                self.live.insert((c.track, c.id), c.value);
                return self.note_unknown_id(c.track, c.id);
            }
            Event::ActiveTrack(t) => self.active_track = Some(*t),
            Event::Kit(k) => self.replace_kit((**k).clone()),
            // the strips keep the sequencer mute (app.rs): it is not a kit value
            Event::SeqMute { .. } | Event::Closed(_) => {}
        }
        false
    }

    /// Is this track's engine one the tables do not know (the generic view)?
    pub fn is_unknown_engine(&self, track: u8) -> bool {
        self.machine_type(track).is_some_and(|t| t != 4 && !crate::engines::is_known(self, t))
    }

    /// A parameter message for a track of an unknown engine whose id nobody knows yet: remember it, and ask for
    /// the kit (true) so the slot that moved can be seen. Known ids (machine, common, learned) are ignored.
    fn note_unknown_id(&mut self, track: u8, id: u16) -> bool {
        let Some(t) = self.machine_type(track) else { return false };
        if !self.is_unknown_engine(track) || self.catalog.common(id).is_some() || self.learned.slot_for_id(t, id).is_some() {
            return false;
        }
        if self.candidates.iter().any(|c| c.track == track && c.id == id) {
            return false;
        }
        self.candidates.push(Candidate { track, id, reads: 0 });
        true
    }

    /// The new kit read decides the waiting candidates: a track with exactly one waiting id and exactly one machine
    /// slot (25..64) that differs from the kit read before pairs them; zero changed slots wait (up to
    /// `CANDIDATE_READS` reads), two or more changed slots or two waiting ids pair nothing.
    fn settle_candidates(&mut self, new: &Kit) {
        let cands = std::mem::take(&mut self.candidates);
        let mut keep = Vec::new();
        for track in 0..16u8 {
            let on: Vec<Candidate> = cands.iter().filter(|c| c.track == track).copied().collect();
            if on.is_empty() {
                continue;
            }
            let (Some(o), Some(n)) = (self.kit.sounds.get(track as usize), new.sounds.get(track as usize)) else { continue };
            if o.machine_type != n.machine_type {
                continue;
            }
            let changed: Vec<i32> = (obclient::kit::SLOT_FIRST..=obclient::kit::SLOT_LAST).filter(|s| o.slot_value(*s) != n.slot_value(*s)).collect();
            match (changed.as_slice(), on.as_slice()) {
                ([], _) => keep.extend(on.iter().filter(|c| c.reads + 1 < CANDIDATE_READS).map(|c| Candidate { reads: c.reads + 1, ..*c })),
                ([slot], [one]) => {
                    self.learned.insert(n.machine_type, one.id, *slot);
                }
                _ => {}
            }
        }
        self.candidates = keep;
    }

    /// A freshly read kit is the truth. Live values are dropped for a track whose machine type or sound name
    /// changed (the old machine's values); the others keep theirs, because the 2 s poll reads the kit again and
    /// the LFO DEP knobs have no kit cell to fall back on. Its links go to the wishes poll.
    pub fn replace_kit(&mut self, kit: Kit) {
        self.settle_candidates(&kit);
        let same: Vec<bool> = (0..16u8)
            .map(|t| match (self.kit.sounds.get(t as usize), kit.sounds.get(t as usize)) {
                (Some(a), Some(b)) => a.machine_type == b.machine_type && a.name == b.name,
                _ => false,
            })
            .collect();
        self.live.retain(|(t, _), _| same.get(*t as usize).copied().unwrap_or(false));
        if self.comp_route_sent.is_some_and(|(m, _)| obclient::comproute::read(&kit.raw) == Some(m)) {
            self.comp_route_sent = None;
        }
        self.kit = kit;
        self.wishes.on_kit(&self.links(), Instant::now());
    }

    /// Where a value is kept: kit FX / master ids under the kit's own track field (0x10), the rest per track.
    pub fn key(track: u8, id: u16) -> (u8, u16) {
        if obclient::send::kit_fx_cell(id).is_some() {
            (KIT_TRACK, id)
        } else {
            (track, id)
        }
    }

    /// The kit's u16 at a kit offset (FX block, track levels).
    pub fn kit_word(&self, offset: usize) -> Option<u16> {
        let b = self.kit.raw.get(offset..offset + 2)?;
        Some(u16::from_be_bytes([b[0], b[1]]))
    }

    /// A kit-level value: an FX / master id (any track), or the track level (id 0x000a); `None` for other ids.
    pub fn kit_level(&self, track: u8, id: u16) -> Option<Option<(u16, bool)>> {
        let cell = obclient::send::kit_fx_cell(id).or_else(|| (id == obclient::send::ID_TRACK_LEVEL).then(|| obclient::send::track_level_cell(track)).flatten())?;
        if let Some(v) = self.live.get(&Model::key(track, id)) {
            return Some(Some((*v, true)));
        }
        Some(self.kit_word(cell).map(|v| (v, false)))
    }

    /// Live value if the DN2 sent one (or we wrote one), else the kit's cell at `cell` (record offset). Kit FX and
    /// track levels come from the kit's own cells.
    pub fn value_at(&self, track: u8, id: u16, cell: Option<usize>) -> Option<(u16, bool)> {
        if let Some(v) = self.kit_level(track, id) {
            return v;
        }
        if let Some(v) = self.live.get(&(track, id)) {
            return Some((*v, true));
        }
        Some((layout::value_of_cell(id, self.kit.cell_word(track as usize, cell?)?), false))
    }

    /// The value a control of `id` shows now, whatever table knows its cell. `None`: not known (an LFO's depth until the
    /// DN2 or the app sent one, or the wishes record told it).
    pub fn current(&self, track: u8, id: u16) -> Option<u16> {
        if let Some(v) = self.kit_level(track, id) {
            return v.map(|v| v.0);
        }
        if let Some(r) = self.track_view(track).rows.iter().find(|r| r.param.id == id) {
            return r.value;
        }
        if let Some(l) = crate::matrix::LFO_DEP_IDS.iter().position(|d| *d == id) {
            let knob = match self.wishes_view(track) {
                View::Got(d) => d.attenuverters.map(|a| a[l].a),
                _ => None,
            };
            return self.value_at(track, id, None).map(|v| v.0).or(knob);
        }
        let ty = self.machine_type(track);
        let slot = ty.and_then(|t| self.learned.slot_for_id(t, id)).or_else(|| {
            let m = self.catalog.machine(ty?)?;
            m.params.iter().chain(m.variants.iter().flat_map(|(_, l)| l.iter())).find(|p| p.id == id).map(|p| p.slot)
        });
        let cell = slot.and_then(layout::machine_cell).or_else(|| layout::common_cell(id));
        self.value_at(track, id, cell).map(|v| v.0)
    }

    /// The kit's stored cell only (no live value), as a wire u16.
    pub fn kit_value(&self, track: u8, cell: Option<usize>) -> Option<u16> {
        self.kit.cell_word(track as usize, cell?)
    }

    /// The track's sound's link to its dn2-wishes record, as this kit read carries it.
    pub fn wishes_link(&self, track: u8) -> Option<obclient::Link> {
        self.kit.sounds.get(track as usize)?.wishes_link()
    }

    pub fn catalog(&self) -> &'static Catalog {
        self.catalog
    }

    /// Our own change (a dragged control); the DN2 echoes nothing we rely on.
    pub fn set_local(&mut self, track: u8, id: u16, value: u16) {
        self.live.insert(Model::key(track, id), value);
    }

    /// The master compressor's routing (`obclient::comproute`): the app's own last write for a moment, else the kit's.
    pub fn comp_route(&self, now: Instant) -> Option<u32> {
        match self.comp_route_sent {
            Some((m, at)) if now.saturating_duration_since(at) < ROUTE_HOLD => Some(m),
            _ => obclient::comproute::read(&self.kit.raw),
        }
    }

    /// The app sent this routing now.
    pub fn set_comp_route(&mut self, mask: u32, now: Instant) {
        self.comp_route_sent = Some((mask, now));
    }

    /// A drag is over: show the whole step the DN2 has, not the fraction of the drag.
    pub fn settle(&mut self, track: u8, id: u16) {
        if let Some(v) = self.live.get_mut(&(track, id)) {
            *v &= 0xff00;
        }
    }

    /// The track's machine: the kit's type, a wide sound's under this power-on's runtime type (64..95).
    pub fn machine_type(&self, track: u8) -> Option<u8> {
        self.kit.sounds.get(track as usize).map(|s| self.runtime_type(track, s.machine_type))
    }

    /// The DN2's kit read gives a sound on a lamp's wide machine as its stored byte (0x80..0xFE, `0x80 | owner >> 7`); its
    /// wishes record's WTYPE says which machine (owner, number), and LAMPS STATUS op 4 under which type it runs this
    /// power-on. Until the record and the lamps are read, or when the machine's lamp is not in, the byte stays (unknown).
    fn runtime_type(&self, track: u8, byte: u8) -> u8 {
        if !obclient::wishes::is_wide_byte(byte) {
            return byte;
        }
        let View::Got(d) = self.wishes_view(track) else { return byte };
        let Some((owner, machine)) = d.wtype.and_then(|w| obclient::wishes::wide_machine(byte, w)) else { return byte };
        self.lamps.wide.iter().find(|w| w.owner == owner && w.machine == machine).map_or(byte, |w| w.ty)
    }

    /// FILTER 1's machine on the track (sound record +245; `obclient::header::FILTERS` names it).
    pub fn filter_type(&self, track: u8) -> Option<u8> {
        self.kit.sounds.get(track as usize).and_then(|s| s.raw().get(obclient::header::FILTER_OFFSET).copied())
    }

    /// The DN2 refused this track's machine for lack of room: the track is silent.
    pub fn no_room(&self, track: u8) -> bool {
        self.machine_type(track).is_some_and(|t| self.lamps.full_machines.contains(&t))
    }

    /// What the lamps hold. Their wide machines (LAMPS STATUS op 4, runtime types 64..95) join the catalog under this
    /// power-on's types: names, and pages for those `design/lamps.json` knows.
    pub fn set_lamps(&mut self, lamps: wishmidi::lamps::Lamps) {
        let wide: Vec<obclient::catalog::WideMachine> = lamps.wide.iter().map(|w| obclient::catalog::WideMachine { ty: w.ty, owner: w.owner, machine: w.machine, name: w.name.clone() }).collect();
        self.catalog = Catalog::with_wide(&wide);
        self.lamps = lamps;
    }

    /// The machines this DN2 offers, in groups: the firmware's, RIFT's that its lamps or its tracks hold, then the lamps'
    /// wide machines: Wishes' own owners' in their columns (WISHES, DN2MK2, MD+MNM), every other owner's in one OTHER group (the User via wishes,
    /// 2026-12-20; the test owner 0x3F7F counts as OTHER).
    pub fn machine_groups(&self) -> Vec<(&'static str, Vec<u8>)> {
        let there: Vec<u8> = self.lamps.machines.iter().copied().chain((0..self.kit.sounds.len() as u8).filter_map(|t| self.machine_type(t))).collect();
        let fw = if self.stock_fw { obclient::machines::Firmware::Stock } else { obclient::machines::firmware_of(&self.kit) };
        let mut groups = obclient::machines::categories_with(fw, &there);
        for w in &self.lamps.wide {
            if groups.iter().any(|(_, ts)| ts.contains(&w.ty)) {
                continue;
            }
            let name = w.group().unwrap_or(obclient::machines::OTHER);
            match groups.iter_mut().find(|(n, _)| *n == name) {
                Some((_, ts)) => ts.push(w.ty),
                None => groups.push((name, vec![w.ty])),
            }
        }
        groups
    }

    pub fn sound_name(&self, track: u8) -> &str {
        self.kit.sounds.get(track as usize).map(|s| s.name.as_str()).unwrap_or("")
    }

    pub fn machine_name(&self, track: u8) -> String {
        self.machine_type(track).map(|t| self.catalog.machine_name(t)).unwrap_or_default()
    }

    /// Live value if the DN2 sent one, else the kit's stored value of the parameter's slot.
    pub fn value(&self, track: u8, p: &Param) -> Option<(u16, bool)> {
        self.value_at(track, p.id, layout::machine_cell(p.slot))
    }

    /// The track's machine's selector choice (DRUM's TYPE, MONOMACHINE's ENGN, PERC's TYPE), if it has one.
    pub fn selector_choice(&self, track: u8) -> Option<usize> {
        let t = self.machine_type(track)?;
        self.catalog.selector_choice(t, self.selector_value(track, t)?)
    }

    fn selector_value(&self, track: u8, type_id: u8) -> Option<u8> {
        let sel = self.catalog.machine(type_id)?.selector.as_ref()?;
        let sound = self.kit.sounds.get(track as usize)?;
        if let Some(v) = self.live.get(&(track, sel.id)) {
            return Some((*v >> 8) as u8);
        }
        // the selector is one of the machine's parameters: find its slot in the default list
        let m = self.catalog.machine(type_id)?;
        let p = m.params.iter().find(|p| p.id == sel.id)?;
        sound.slot_value(p.slot)
    }

    pub fn track_view(&self, track: u8) -> TrackView<'_> {
        let Some(t) = self.machine_type(track) else {
            return TrackView { machine_name: String::new(), variant: None, rows: Vec::new() };
        };
        let tp = self.catalog.track_params(t, self.selector_value(track, t));
        let rows = tp.params.iter().map(|p| {
            let v = self.value(track, p);
            Row { param: p, value: v.map(|x| x.0), live: v.map(|x| x.1).unwrap_or(false) }
        });
        TrackView { machine_name: self.catalog.machine_name(t), variant: tp.variant, rows: rows.collect() }
    }

    /// A readable name for an id on a track: its page, short name and long name ("LFO1 SPD (Speed)"). The pages
    /// of the whole track are searched (SYN, FILTER, AMP, LFO, FX, MIDI), then the common table; "?" if unknown.
    pub fn param_label(&self, track: u8, id: u16) -> String {
        crate::pages::id_label(self, track, id).unwrap_or_else(|| "?".to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use obclient::ParamChange;

    fn model() -> Model {
        Model::new(Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap())
    }

    #[test]
    fn compressor_routing_shows_the_write_until_a_kit_read_carries_it() {
        let mut m = model();
        let t0 = Instant::now();
        assert_eq!(m.comp_route(t0), Some(0xffff), "the kit's mask");
        m.set_comp_route(0xfffb, t0);
        assert_eq!(m.comp_route(t0 + ROUTE_HOLD / 2), Some(0xfffb), "the app's write at once");
        assert_eq!(m.comp_route(t0 + ROUTE_HOLD), Some(0xffff), "no kit read carried it: the kit again");
        // a kit read with the old mask keeps the write shown; one with the new mask ends the hold
        m.set_comp_route(0xfffb, t0);
        m.replace_kit(m.kit.clone());
        assert_eq!(m.comp_route(t0), Some(0xfffb));
        let mut raw = m.kit.raw.clone();
        raw[obclient::comproute::CELL..obclient::comproute::CELL + 4].copy_from_slice(&0xfffbu32.to_be_bytes());
        m.replace_kit(Kit::parse(&raw).unwrap());
        assert_eq!(m.comp_route(t0 + ROUTE_HOLD * 2), Some(0xfffb), "the kit now says it");
        assert_eq!(m.comp_route_sent, None);
    }

    #[test]
    fn t3_drum_shows_kit_values_then_live_ones() {
        let mut m = model();
        assert_eq!(m.machine_name(2), "Drum");
        let v = m.track_view(2);
        assert_eq!(v.variant, Some("KICK"));
        let dcay = v.rows.iter().find(|r| r.param.short == "DCAY").unwrap();
        assert_eq!((dcay.value, dcay.live), (Some(0x66fc), false)); // the kit cell with its fine byte
        m.apply(&Event::Param(ParamChange { track: 2, id: 0x0102, value: 0x670a }));
        let v = m.track_view(2);
        let dcay = v.rows.iter().find(|r| r.param.short == "DCAY").unwrap();
        assert_eq!((dcay.value, dcay.live), (Some(0x670a), true));
        assert_eq!(m.param_label(2, 0x0102), "SYN DCAY (Decay)");
        assert_eq!(m.param_label(2, 0x7777), "?");
    }

    #[test]
    fn every_page_of_the_track_is_searched_for_a_label() {
        let m = model();
        // the LFO1 page's ids (the headless --listen printed "?" for them)
        assert_eq!(m.param_label(1, 0x004f), "LFO1 SPD (Speed)");
        for id in 0x004f..=0x0057u16 {
            assert!(!m.param_label(1, id).starts_with('?'), "{id:#06x}");
        }
        assert!(m.param_label(1, 0x0029).starts_with("FILTER 1 "));
        assert!(m.param_label(0, 0x00ab).starts_with("SRC "), "MIDI track: {}", m.param_label(0, 0x00ab));
        assert_eq!(m.param_label(1, 0x7777), "?");
    }

    #[test]
    fn midi_and_unmapped_tracks_have_no_rows() {
        let m = model();
        assert!(m.track_view(0).rows.is_empty());
        assert_eq!(m.machine_name(0), "MIDI");
        // T4 is type 10 (Stretch): its parameters come from params.json
        assert_eq!(m.machine_name(3), "Stretch");
        assert!(!m.track_view(3).rows.is_empty());
    }

    #[test]
    fn a_machine_type_change_asks_for_the_kit_and_a_new_kit_replaces_live_values() {
        let mut m = model();
        m.set_local(2, 0x0102, 0x1000);
        assert!(m.apply(&Event::Param(ParamChange { track: 2, id: ID_MACHINE_TYPE, value: 0x0200 })));
        assert!(!m.apply(&Event::Param(ParamChange { track: 2, id: 0x0102, value: 0x1100 })));
        // the same sound read again (the 2 s poll): its live value stays
        let kit = m.kit.clone();
        assert!(!m.apply(&Event::Kit(Box::new(kit))));
        let dcay = |m: &Model| m.track_view(2).rows.iter().find(|r| r.param.short == "DCAY").map(|r| (r.value, r.live)).unwrap();
        assert_eq!(dcay(&m), (Some(0x1100), true));
        // another sound on the track (its name changed): the old live values are dropped
        let mut raw = m.kit.raw.clone();
        raw[obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * 2 + 12] ^= 0x01;
        assert!(!m.apply(&Event::Kit(Box::new(Kit::parse(&raw).unwrap()))));
        assert_eq!(dcay(&m), (Some(0x66fc), false)); // the kit cell with its fine byte
    }

    /// T6 as an engine nobody knows (type 99), and a copy of its kit with the given machine slots changed.
    fn unknown() -> (Model, impl Fn(&[i32]) -> Kit) {
        let mut raw = include_bytes!("../../../testdata/kit_probe.raw").to_vec();
        let base = obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * 5;
        raw[base + obclient::kit::TYPE_OFFSET] = 99;
        let m = Model::new(Kit::parse(&raw).unwrap());
        let changed = move |slots: &[i32]| {
            let mut r = raw.clone();
            for s in slots {
                r[base + obclient::kit::SLOT_BASE + 2 * *s as usize] ^= 0x10;
            }
            Kit::parse(&r).unwrap()
        };
        (m, changed)
    }

    fn knob_msg(id: u16) -> Event {
        Event::Param(ParamChange { track: 5, id, value: 0x1000 })
    }

    #[test]
    fn one_changed_slot_pairs_the_id_with_it() {
        let (mut m, kit_with) = unknown();
        assert!(m.apply(&knob_msg(0x0321)), "an unknown id asks for the kit");
        assert!(!m.apply(&knob_msg(0x0321)), "once");
        m.apply(&Event::Kit(Box::new(kit_with(&[40]))));
        assert_eq!(m.learned.slot_for_id(99, 0x0321), Some(40));
        assert!(m.learned.take_dirty());
        // known now: no more candidates, and the slot shows its live value
        assert!(!m.apply(&knob_msg(0x0321)));
    }

    #[test]
    fn zero_or_two_changed_slots_pair_nothing() {
        let (mut m, kit_with) = unknown();
        m.apply(&knob_msg(0x0321));
        m.apply(&Event::Kit(Box::new(kit_with(&[]))));
        assert_eq!(m.learned.len(), 0, "no slot moved yet: it waits");
        m.apply(&Event::Kit(Box::new(kit_with(&[40, 41]))));
        assert_eq!(m.learned.len(), 0, "two slots moved");
        // a later single change is no longer attributed (the candidate was judged)
        m.apply(&Event::Kit(Box::new(kit_with(&[40]))));
        assert_eq!(m.learned.len(), 0);
    }

    #[test]
    fn a_wait_ends_after_a_few_quiet_reads_and_two_ids_at_once_pair_nothing() {
        let (mut m, kit_with) = unknown();
        m.apply(&knob_msg(0x0321));
        for _ in 0..3 {
            m.apply(&Event::Kit(Box::new(kit_with(&[]))));
        }
        m.apply(&Event::Kit(Box::new(kit_with(&[40]))));
        assert_eq!(m.learned.len(), 0, "the candidate expired");
        m.apply(&knob_msg(0x0321));
        m.apply(&knob_msg(0x0322));
        m.apply(&Event::Kit(Box::new(kit_with(&[40]))));
        assert_eq!(m.learned.len(), 0, "two ids waiting: ambiguous");
    }

    #[test]
    fn known_engines_and_common_ids_never_become_candidates() {
        let mut m = model();
        assert!(!m.apply(&Event::Param(ParamChange { track: 2, id: 0x0555, value: 0 })), "T3 is a known engine");
        let (mut u, _) = unknown();
        assert!(!u.apply(&Event::Param(ParamChange { track: 5, id: 0x0027, value: 0 })), "FILTER FREQ is common");
    }

    #[test]
    fn active_track_event_is_kept() {
        let mut m = model();
        m.apply(&Event::ActiveTrack(5));
        assert_eq!(m.active_track, Some(5));
    }
}
