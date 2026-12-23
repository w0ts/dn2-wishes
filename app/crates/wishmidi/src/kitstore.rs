// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! KIT (live command 92) and PRESET STORE (live command 93), Wishes 2.0 (spec `design/kit-preset-commands.md`, section 3):
//! save and load kits (the project's 128 pattern kits, or the library's 1,024), save a track's sound as a +Drive preset.
//! Framing as 88 / 90: request `seq, cmd, op, args`, reply `seq, cmd|0x80, status, data`, big-endian.
//!
//! A write's reply means QUEUED (a ticket). The DN2 does it in its UI pass; the outcome comes later in STATE's last
//! four results, by ticket (`0xFF` while it is pending). The app never sends a write on its own: the constructors in
//! `live.rs` are called only after the User's yes.

/// 92 KIT.
pub const CMD_KIT: u8 = 92;
/// 93 PRESET STORE.
pub const CMD_PSTORE: u8 = 93;
/// The answers' version byte.
pub const VERSION: u8 = 1;
pub const OP_STATE: u8 = 0;
pub const OP_LIST: u8 = 1;
pub const OP_SAVE: u8 = 2;
/// 92 only.
pub const OP_LOAD: u8 = 3;
/// `where`: the current project's 128 pattern kits.
pub const WHERE_PROJECT: u8 = 0;
/// `where`: the kit library, 1,024 kits (bank x 128 + slot - 1).
pub const WHERE_LIBRARY: u8 = 1;
pub const PROJECT_KITS: u16 = 128;
pub const LIBRARY_KITS: u16 = 1024;
pub const KITS_PER_BANK: u16 = 128;
pub const PRESET_BANKS: u8 = 8;
pub const PRESET_SLOTS: u16 = 256;
/// SAVE / LOAD: the project's own slot / the active pattern.
pub const OWN_PATTERN: u16 = 0xFFFF;
/// A write's `base_pattern`: no check.
pub const NO_PATTERN_CHECK: u8 = 0xFF;
/// PRESET SAVE's track: the active one.
pub const ACTIVE_TRACK: u8 = 255;
/// SAVE's flag bit 0.
pub const FLAG_OVERWRITE: u8 = 0x01;
/// A LIST asks 1..=16 entries on the wire; the app asks this many (a reply must fit one SysEx).
pub const LIST_PAGE: u8 = 7;
/// A result still pending.
pub const OUTCOME_PENDING: u8 = 0xFF;
pub const NAME_LEN: usize = 16;

/// STATE flags (92; 93 has bits 1..3 as well).
pub const STATE_SAVED: u8 = 0x01;
pub const STATE_WRITE_PROTECTED: u8 = 0x02;
pub const STATE_VIEW_OPEN: u8 = 0x04;
pub const STATE_JOB_PENDING: u8 = 0x08;

/// A LIST entry's flags.
pub const ENTRY_USED: u8 = 0x01;
pub const ENTRY_ACTIVE: u8 = 0x02;
pub const ENTRY_PROTECTED: u8 = 0x04;

/// A name as the wire carries it: 16 bytes, NUL padded; empty = all zero (the DN2 keeps the source's own name).
pub fn name_bytes(name: &str) -> Result<[u8; NAME_LEN], String> {
    let name = name.trim();
    if name.chars().count() > NAME_LEN || !name.chars().all(|c| (' '..='~').contains(&c)) {
        return Err(format!("name \"{name}\": at most {NAME_LEN} plain characters"));
    }
    let mut b = [0u8; NAME_LEN];
    b[..name.len()].copy_from_slice(name.as_bytes());
    Ok(b)
}

fn name_of(b: &[u8]) -> String {
    let end = b.iter().position(|c| *c == 0).unwrap_or(b.len());
    String::from_utf8_lossy(&b[..end]).trim().to_string()
}

fn check_count(count: u8) -> Result<(), String> {
    if (1..=LIST_PAGE_MAX).contains(&count) {
        Ok(())
    } else {
        Err(format!("count {count}: 1..{LIST_PAGE_MAX}"))
    }
}

/// STATE's arguments (both commands): op 0, then 2 = "answer wire 2" (kit-preset-commands.md section 9, wishes
/// claude/kitcmd2 de895cec): the directory serials and the largest LIST page. An older build ignores the 2 and answers
/// wire 1.
pub fn state_args() -> Vec<u8> {
    vec![OP_STATE, WIRE2]
}

/// STATE's trailing argument asking for wire 2, and the version byte of its answer.
pub const WIRE2: u8 = 2;
/// A wire-2 STATE answer's length.
const STATE_V2_LEN: usize = 66;
/// The largest LIST page a wire-2 build takes.
pub const LIST_PAGE_MAX: u8 = 99;

/// Wire 2's directory serials (they change on any SAVE, delete, rename or project load: compare for equality only) and
/// the largest LIST page the DN2 takes.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Serials {
    pub presets: u32,
    pub library_kits: u32,
    pub project_kits: u32,
    pub page_max: u8,
}

fn serials(d: &[u8]) -> Option<Serials> {
    if d.first() != Some(&WIRE2) || d.len() < STATE_V2_LEN {
        return None;
    }
    let u32_at = |i: usize| u32::from_be_bytes([d[i], d[i + 1], d[i + 2], d[i + 3]]);
    Some(Serials { presets: u32_at(53), library_kits: u32_at(57), project_kits: u32_at(61), page_max: d[65].clamp(1, LIST_PAGE_MAX) })
}

/// A STATE answer of either wire: (its 53 bytes of wire 1, its serials when wire 2).
fn state_body(d: &[u8]) -> Option<(Vec<u8>, Option<Serials>)> {
    match d.first() {
        Some(&VERSION) => Some((d.to_vec(), None)),
        Some(&WIRE2) => {
            let s = serials(d)?;
            let mut v1 = d[..STATE_HEAD + 4 * RESULT_LEN].to_vec();
            v1[0] = VERSION;
            Some((v1, Some(s)))
        }
        _ => None,
    }
}

/// 92 LIST: `where_` 0 project (index 0..127) or 1 library (0..1023), from `first`, `count` entries.
pub fn kit_list_args(where_: u8, first: u16, count: u8) -> Result<Vec<u8>, String> {
    check_count(count)?;
    let size = kit_count(where_)?;
    if first >= size {
        return Err(format!("kit {first}: 0..{}", size - 1));
    }
    Ok([vec![OP_LIST, where_], first.to_be_bytes().to_vec(), vec![count]].concat())
}

fn kit_count(where_: u8) -> Result<u16, String> {
    match where_ {
        WHERE_PROJECT => Ok(PROJECT_KITS),
        WHERE_LIBRARY => Ok(LIBRARY_KITS),
        w => Err(format!("where {w}: 0 project or 1 library")),
    }
}

/// 92 SAVE: the active pattern's kit to `target` (a pattern for the project, `OWN_PATTERN` = its own slot; an index
/// for the library). `name` empty = keep the kit's own (library only; the DN2 ignores it for the project).
pub fn kit_save_args(where_: u8, target: u16, overwrite: bool, base_pattern: u8, name: &str) -> Result<Vec<u8>, String> {
    check_target(where_, target)?;
    check_pattern(base_pattern)?;
    let flags = if overwrite { FLAG_OVERWRITE } else { 0 };
    Ok([vec![OP_SAVE, where_], target.to_be_bytes().to_vec(), vec![flags, base_pattern], name_bytes(name)?.to_vec()].concat())
}

/// 92 LOAD: a kit into the active pattern.
pub fn kit_load_args(where_: u8, source: u16, base_pattern: u8) -> Result<Vec<u8>, String> {
    check_target(where_, source)?;
    check_pattern(base_pattern)?;
    Ok([vec![OP_LOAD, where_], source.to_be_bytes().to_vec(), vec![base_pattern]].concat())
}

fn check_target(where_: u8, t: u16) -> Result<(), String> {
    let size = kit_count(where_)?;
    if t < size || (where_ == WHERE_PROJECT && t == OWN_PATTERN) {
        Ok(())
    } else {
        Err(format!("kit {t}: 0..{}", size - 1))
    }
}

fn check_pattern(p: u8) -> Result<(), String> {
    if p < 128 || p == NO_PATTERN_CHECK {
        Ok(())
    } else {
        Err(format!("pattern {p}: 0..127 or 255"))
    }
}

/// 93 LIST: bank 0..7, slots from `first` (1..256), `count` of them.
pub fn preset_list_args(bank: u8, first: u16, count: u8) -> Result<Vec<u8>, String> {
    check_count(count)?;
    check_slot(bank, first)?;
    Ok([vec![OP_LIST, bank], first.to_be_bytes().to_vec(), vec![count]].concat())
}

/// 93 SAVE: track 0..15 (255 = the active one) as preset `slot` of `bank`.
pub fn preset_save_args(track: u8, bank: u8, slot: u16, overwrite: bool, name: &str) -> Result<Vec<u8>, String> {
    if track > 15 && track != ACTIVE_TRACK {
        return Err(format!("track {track}: 0..15 or 255"));
    }
    check_slot(bank, slot)?;
    let flags = if overwrite { FLAG_OVERWRITE } else { 0 };
    Ok([vec![OP_SAVE, track, bank], slot.to_be_bytes().to_vec(), vec![flags], name_bytes(name)?.to_vec()].concat())
}

fn check_slot(bank: u8, slot: u16) -> Result<(), String> {
    if bank < PRESET_BANKS && (1..=PRESET_SLOTS).contains(&slot) {
        Ok(())
    } else {
        Err(format!("bank {bank} slot {slot}: bank 0..7, slot 1..256"))
    }
}

/// A write's reply: QUEUED with this ticket (1..255).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ticket {
    pub op: u8,
    pub ticket: u8,
}

impl Ticket {
    pub fn decode(d: &[u8]) -> Option<Self> {
        (d.len() >= 3 && d[0] == VERSION && d[2] != 0).then(|| Ticket { op: d[1], ticket: d[2] })
    }
}

/// One of STATE's last results.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct KitResult {
    pub ticket: u8,
    pub op: u8,
    /// 92: where (0 / 1); 93: the bank.
    pub place: u8,
    pub target: u16,
    /// [`OUTCOME_PENDING`] until the DN2 has done it.
    pub outcome: u8,
    /// Stock's code behind outcome 5.
    pub code: u8,
}

/// The STATE answer's head, before its results: `ver, op 0, slot (92) / 0xFF (93), flags, pattern (92) / track (93),
/// name[16]` (kit-preset-commands.md section 5).
const STATE_HEAD: usize = 21;
/// One result: `ticket, cmd, op, where (92) / bank (93), u16 target, outcome, code`.
const RESULT_LEN: usize = 8;

/// STATE's four results.
fn results(d: &[u8]) -> Option<[KitResult; 4]> {
    let rest = d.get(STATE_HEAD..).filter(|r| r.len() == 4 * RESULT_LEN)?;
    let mut out = [KitResult { ticket: 0, op: 0, place: 0, target: 0, outcome: 0, code: 0 }; 4];
    for (k, c) in rest.chunks_exact(RESULT_LEN).enumerate() {
        out[k] = KitResult { ticket: c[0], op: c[2], place: c[3], target: u16::from_be_bytes([c[4], c[5]]), outcome: c[6], code: c[7] };
    }
    Some(out)
}

/// The result of `ticket` once the DN2 has stored one (not while pending).
fn result_of(rs: &[KitResult; 4], ticket: u8) -> Option<KitResult> {
    rs.iter().find(|r| r.ticket == ticket && ticket != 0).copied()
}

/// 92 STATE.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct KitState {
    /// The project's +Drive slot; `None` = never saved.
    pub project_slot: Option<u8>,
    pub flags: u8,
    pub pattern: u8,
    pub kit_name: String,
    pub results: [KitResult; 4],
    /// Wire 2's serials; `None` from a wire-1 build.
    pub serials: Option<Serials>,
}

impl KitState {
    pub fn decode(d: &[u8]) -> Option<Self> {
        let (d, serials) = state_body(d)?;
        if d.len() < STATE_HEAD || d[1] != OP_STATE {
            return None;
        }
        Some(KitState { project_slot: (d[2] != 0xFF).then_some(d[2]), flags: d[3], pattern: d[4], kit_name: name_of(&d[5..21]), results: results(&d)?, serials })
    }

    pub fn result(&self, ticket: u8) -> Option<KitResult> {
        result_of(&self.results, ticket)
    }

    /// Why a write cannot be sent now, in words; `None` = it can.
    pub fn blocked(&self, project_store: bool) -> Option<&'static str> {
        if self.flags & STATE_JOB_PENDING != 0 {
            Some("the DN2 is busy with an earlier job")
        } else if self.flags & STATE_VIEW_OPEN != 0 {
            Some("a menu or manager is open on the DN2")
        } else if project_store && self.project_slot.is_none() {
            Some("the project is not saved on the DN2")
        } else if project_store && self.flags & STATE_SAVED == 0 {
            Some("the project must be saved again on the DN2 first")
        } else if project_store && self.flags & STATE_WRITE_PROTECTED != 0 {
            Some("the project is write-protected")
        } else {
            None
        }
    }
}

/// 93 STATE.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PresetStoreState {
    pub flags: u8,
    pub results: [KitResult; 4],
    /// Wire 2's serials; `None` from a wire-1 build.
    pub serials: Option<Serials>,
}

impl PresetStoreState {
    pub fn decode(d: &[u8]) -> Option<Self> {
        // ver, op 0, 0xFF, flags, active track, its sound's name[16]
        let (d, serials) = state_body(d)?;
        (d.len() >= STATE_HEAD && d[1] == OP_STATE).then(|| results(&d).map(|results| PresetStoreState { flags: d[3], results, serials })).flatten()
    }

    pub fn result(&self, ticket: u8) -> Option<KitResult> {
        result_of(&self.results, ticket)
    }

    pub fn blocked(&self) -> Option<&'static str> {
        if self.flags & STATE_JOB_PENDING != 0 {
            Some("the DN2 is busy with an earlier job")
        } else if self.flags & STATE_VIEW_OPEN != 0 {
            Some("a menu or manager is open on the DN2")
        } else if self.flags & STATE_WRITE_PROTECTED != 0 {
            Some("the preset library is write-protected")
        } else {
            None
        }
    }
}

/// One LIST entry (a kit, or a preset).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entry {
    /// Kit index, or preset slot (1..256).
    pub index: u16,
    pub flags: u8,
    /// Presets: the machine type.
    pub machine: Option<u8>,
    pub name: String,
}

impl Entry {
    pub fn used(&self) -> bool {
        self.flags & ENTRY_USED != 0
    }

    pub fn active(&self) -> bool {
        self.flags & ENTRY_ACTIVE != 0
    }

    pub fn write_protected(&self) -> bool {
        self.flags & ENTRY_PROTECTED != 0
    }
}

/// A LIST page: `place` is the `where` (92) or the bank (93).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Page {
    pub place: u8,
    pub first: u16,
    pub entries: Vec<Entry>,
}

impl Page {
    /// 92: `n x {u16 index, u8 flags, name[16]}`.
    pub fn decode_kits(d: &[u8]) -> Option<Self> {
        Self::decode(d, 19, |c| Entry { index: u16::from_be_bytes([c[0], c[1]]), flags: c[2], machine: None, name: name_of(&c[3..19]) })
    }

    /// 93: `n x {u16 slot, u8 flags, u8 machine, name[16]}`.
    pub fn decode_presets(d: &[u8]) -> Option<Self> {
        Self::decode(d, 20, |c| Entry { index: u16::from_be_bytes([c[0], c[1]]), flags: c[2], machine: Some(c[3]), name: name_of(&c[4..20]) })
    }

    fn decode(d: &[u8], size: usize, entry: impl Fn(&[u8]) -> Entry) -> Option<Self> {
        // ver, op 1, where / bank, u16 first, n, then the entries
        if d.len() < 6 || d[0] != VERSION || d[1] != OP_LIST || d.len() != 6 + size * d[5] as usize {
            return None;
        }
        Some(Page { place: d[2], first: u16::from_be_bytes([d[3], d[4]]), entries: d[6..].chunks_exact(size).map(entry).collect() })
    }
}

/// A status in words. 5 (ask again) is the app's to retry for reads; for a write it is shown, never retried.
pub fn status_text(cmd: u8, s: u8) -> String {
    let what = if cmd == CMD_KIT { "KIT" } else { "PRESET STORE" };
    match s {
        0 => "ok".into(),
        2 => format!("{what}: the DN2 refused the arguments"),
        5 => format!("{what}: the DN2 is not ready, try again"),
        6 => format!("{what}: not now, an earlier job is still queued on the DN2"),
        n => format!("{what}: status {n}"),
    }
}

/// An applied write's outcome in words (`code` = stock's code behind outcome 5).
pub fn outcome_text(outcome: u8, code: u8) -> String {
    match outcome {
        0 => "done".into(),
        1 => "the project is not saved on the DN2, or its slot is not ready (save the project there first)".into(),
        2 => "write-protected".into(),
        3 => "the target is in use (needs OVERWRITE)".into(),
        4 => "a menu or manager is open on the DN2".into(),
        5 => format!("+Drive error (stock code {code})"),
        6 => "the source is empty".into(),
        7 => "the pattern changed on the DN2 meanwhile: nothing was written".into(),
        8 => "the DN2 is busy (a sample transfer, ERASE, an install or a preset preview)".into(),
        9 => "refused like stock: a MIDI track has no preset".into(),
        10 => "dropped: the DN2 stayed busy for 10 s, nothing was written".into(),
        OUTCOME_PENDING => "not done yet".into(),
        n => format!("unknown outcome {n}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_wire_2_state_brings_serials_and_reads_like_wire_1() {
        let mut d = vec![2u8, 0, 0xFF, 0x04, 3];
        d.extend(*b"BASS SOUND\0\0\0\0\0\0");
        d.extend([0u8; 32]);
        d.extend(7u32.to_be_bytes());
        d.extend(8u32.to_be_bytes());
        d.extend(9u32.to_be_bytes());
        d.push(99);
        assert_eq!(d.len(), 66);
        let p = PresetStoreState::decode(&d).unwrap();
        assert_eq!(p.flags, 0x04);
        assert_eq!(p.serials, Some(Serials { presets: 7, library_kits: 8, project_kits: 9, page_max: 99 }));
        let mut v1 = d[..53].to_vec();
        v1[0] = 1;
        assert_eq!(PresetStoreState::decode(&v1).unwrap().serials, None, "wire 1: no serials");
        assert!(PresetStoreState::decode(&d[..60]).is_none(), "a cut wire-2 answer");
        assert!(preset_list_args(0, 1, 99).is_ok() && preset_list_args(0, 1, 100).is_err());
    }

    #[test]
    fn the_requests_are_the_specs_bytes() {
        assert_eq!(state_args(), [0, 2]);
        assert_eq!(kit_list_args(WHERE_LIBRARY, 1000, 7).unwrap(), [1, 1, 0x03, 0xE8, 7]);
        assert_eq!(kit_list_args(WHERE_PROJECT, 0, 16).unwrap(), [1, 0, 0, 0, 16]);
        let own = kit_save_args(WHERE_PROJECT, OWN_PATTERN, true, 5, "").unwrap();
        assert_eq!(own[..6], [2, 0, 0xFF, 0xFF, 1, 5]);
        assert_eq!(own.len(), 6 + 16);
        let lib = kit_save_args(WHERE_LIBRARY, 129, false, NO_PATTERN_CHECK, "DEEP KIT").unwrap();
        assert_eq!(lib[..6], [2, 1, 0, 129, 0, 0xFF]);
        assert_eq!(lib[6..], *b"DEEP KIT\0\0\0\0\0\0\0\0");
        assert_eq!(kit_load_args(WHERE_LIBRARY, 1023, 3).unwrap(), [3, 1, 0x03, 0xFF, 3]);
        assert_eq!(kit_load_args(WHERE_PROJECT, OWN_PATTERN, 3).unwrap(), [3, 0, 0xFF, 0xFF, 3]);
        assert_eq!(preset_list_args(7, 256, 1).unwrap(), [1, 7, 1, 0, 1]);
        let p = preset_save_args(255, 2, 17, true, "LEAD").unwrap();
        assert_eq!(p[..6], [2, 255, 2, 0, 17, 1]);
        assert_eq!(p[6..10], *b"LEAD");
        assert_eq!(p.len(), 6 + 16);
    }

    #[test]
    fn what_the_dn2_refuses_is_not_sent() {
        assert!(kit_list_args(2, 0, 1).is_err());
        assert!(kit_list_args(WHERE_PROJECT, 128, 1).is_err());
        assert!(kit_list_args(WHERE_LIBRARY, 1024, 1).is_err());
        assert!(kit_list_args(WHERE_LIBRARY, 0, 0).is_err());
        assert!(kit_list_args(WHERE_LIBRARY, 0, 100).is_err());
        assert!(kit_save_args(WHERE_LIBRARY, OWN_PATTERN, false, 0, "").is_err(), "0xFFFF is the project's own slot only");
        assert!(kit_save_args(WHERE_PROJECT, 128, false, 0, "").is_err());
        assert!(kit_save_args(WHERE_LIBRARY, 0, false, 128, "").is_err());
        assert!(kit_save_args(WHERE_LIBRARY, 0, false, 0, "SEVENTEEN CHARS!!").is_err());
        assert!(kit_save_args(WHERE_LIBRARY, 0, false, 0, "Ünï").is_err());
        assert!(kit_load_args(WHERE_LIBRARY, 1024, 0).is_err());
        assert!(preset_list_args(8, 1, 1).is_err());
        assert!(preset_list_args(0, 0, 1).is_err());
        assert!(preset_save_args(16, 0, 1, false, "").is_err());
        assert!(preset_save_args(0, 0, 257, false, "").is_err());
    }

    fn name16(s: &str) -> Vec<u8> {
        let mut v = s.as_bytes().to_vec();
        v.resize(16, 0);
        v
    }

    /// One 8-byte result as section 5 lays it out: ticket, cmd, op, where/bank, u16 target, outcome, code.
    fn result8(t: u8, cmd: u8, op: u8, place: u8, target: u16, outcome: u8, code: u8) -> Vec<u8> {
        [vec![t, cmd, op, place], target.to_be_bytes().to_vec(), vec![outcome, code]].concat()
    }

    #[test]
    fn a_kit_state_decodes_the_spec_layout() {
        // ver, op 0, slot, flags, pattern, name[16], 4 x 8-byte result = 53 bytes
        let mut d = vec![1, 0, 3, STATE_SAVED | STATE_JOB_PENDING, 12];
        d.extend(name16("SUB BASS"));
        d.extend(result8(9, 92, 2, 1, 129, OUTCOME_PENDING, 0));
        d.extend(result8(8, 92, 3, 0, 4, 5, 3));
        d.extend(result8(0, 0, 0, 0, 0, 0, 0).repeat(2));
        assert_eq!(d.len(), 53);
        let s = KitState::decode(&d).unwrap();
        assert_eq!((s.project_slot, s.pattern, s.kit_name.as_str()), (Some(3), 12, "SUB BASS"));
        assert_eq!(s.result(9), Some(KitResult { ticket: 9, op: 2, place: 1, target: 129, outcome: OUTCOME_PENDING, code: 0 }));
        assert_eq!(s.result(8), Some(KitResult { ticket: 8, op: 3, place: 0, target: 4, outcome: 5, code: 3 }));
        assert_eq!(s.result(7), None);
        assert_eq!(s.result(0), None, "ticket 0 is an empty slot");
        assert!(KitState::decode(&d[..52]).is_none());
        let mut other_op = d.clone();
        other_op[1] = 1;
        assert!(KitState::decode(&other_op).is_none());
        d[2] = 0xFF;
        assert_eq!(KitState::decode(&d).unwrap().project_slot, None);
    }

    #[test]
    fn what_blocks_a_write() {
        let mut s = KitState { project_slot: Some(1), flags: STATE_SAVED, pattern: 0, kit_name: String::new(), results: [KitResult { ticket: 0, op: 0, place: 0, target: 0, outcome: 0, code: 0 }; 4], serials: None };
        assert_eq!(s.blocked(true), None);
        s.flags = 0;
        assert!(s.blocked(true).unwrap().contains("saved again"));
        assert_eq!(s.blocked(false), None, "the library does not need a saved project");
        s.project_slot = None;
        assert!(s.blocked(true).unwrap().contains("not saved"));
        s.flags = STATE_SAVED | STATE_WRITE_PROTECTED;
        s.project_slot = Some(1);
        assert!(s.blocked(true).unwrap().contains("write-protected"));
        s.flags = STATE_VIEW_OPEN;
        assert!(s.blocked(false).unwrap().contains("menu"));
        s.flags = STATE_JOB_PENDING;
        assert!(s.blocked(false).unwrap().contains("busy"));
    }

    #[test]
    fn a_preset_state_decodes() {
        // ver, op 0, 0xFF, flags, active track, its sound's name[16], 4 x 8-byte result
        let mut d = vec![1, 0, 0xFF, STATE_WRITE_PROTECTED, 2];
        d.extend(name16("WARM PAD"));
        d.extend(result8(4, 93, 2, 2, 17, 3, 0));
        d.extend([0; 24]);
        let s = PresetStoreState::decode(&d).unwrap();
        assert_eq!(s.result(4).unwrap().outcome, 3);
        assert_eq!(s.result(4).unwrap().place, 2, "the bank");
        assert!(s.blocked().unwrap().contains("write-protected"));
        assert!(PresetStoreState::decode(&d[..30]).is_none());
    }

    #[test]
    fn list_pages_decode() {
        // ver, op 1, where, u16 first, n, then n x 19-byte entries
        let mut d = vec![1, 1, 1, 0x00, 0x80, 2];
        d.extend([0, 0x80, ENTRY_USED | ENTRY_ACTIVE]);
        d.extend(name16("KICK KIT"));
        d.extend([0, 0x81, 0]);
        d.extend(name16(""));
        let p = Page::decode_kits(&d).unwrap();
        assert_eq!((p.place, p.first, p.entries.len()), (1, 128, 2));
        assert!(p.entries[0].used() && p.entries[0].active() && !p.entries[0].write_protected());
        assert_eq!((p.entries[0].index, p.entries[0].name.as_str()), (128, "KICK KIT"));
        assert!(!p.entries[1].used());
        d.pop();
        assert!(Page::decode_kits(&d).is_none());

        // ver, op 1, bank, u16 first slot, n, then n x 20-byte entries
        let mut d = vec![1, 1, 0, 0, 1, 1];
        d.extend([0, 1, ENTRY_USED | ENTRY_PROTECTED, 14]);
        d.extend(name16("WARM PAD"));
        let p = Page::decode_presets(&d).unwrap();
        assert_eq!(p.entries[0], Entry { index: 1, flags: ENTRY_USED | ENTRY_PROTECTED, machine: Some(14), name: "WARM PAD".into() });
        assert!(Page::decode_presets(&d[..d.len() - 1]).is_none());
    }

    #[test]
    fn a_ticket_decodes() {
        assert_eq!(Ticket::decode(&[1, 2, 17]), Some(Ticket { op: 2, ticket: 17 }));
        assert_eq!(Ticket::decode(&[2, 2, 17]), None);
        assert_eq!(Ticket::decode(&[1, 2, 0]), None);
    }

    #[test]
    fn the_words() {
        assert_eq!(outcome_text(0, 0), "done");
        assert!(outcome_text(5, 7).contains("stock code 7"));
        assert!(outcome_text(3, 0).contains("in use"));
        assert!(outcome_text(77, 0).contains("77"));
        assert!(status_text(CMD_KIT, 6).starts_with("KIT: not now"));
        assert!(status_text(CMD_PSTORE, 2).starts_with("PRESET STORE"));
    }
}
