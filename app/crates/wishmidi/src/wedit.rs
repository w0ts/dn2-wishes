// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2-wishes live command 90 WISHES EDIT and its push 91 WISHES NOTICE, the client's side
//! (`design/wishes-edit-wire.md`, the final wire from wishes, 2026-12-17; LC_PROTO 19).
//!
//! The requests are built by `LiveRequest::wedit_read / wedit_set / wedit_notices` (live.rs, the crate's one allow-list);
//! this module holds what they carry (typed areas and items with their static ranges), and decodes what comes back:
//! the 88 READ bytes ([`WeditState`]), the SET and NOTICES answers, and the push 91 ([`Push`]).
//!
//! Nothing is clamped here or on the DN2: a value outside an item's static range never leaves the app (the DN2 would
//! answer status 2); a range that depends on the type or mode is the DN2's (reason 2 in the ticket's result).

use crate::frame::Reply;
use crate::live::LiveError;

pub const CMD_WEDIT: u8 = 90;
/// The push that comes unasked while a NOTICES lease runs.
pub const CMD_WEDIT_NOTICE: u8 = 91;
/// The first live protocol with 90 and 91.
pub const MIN_PROTO_WEDIT: u8 = 19;
pub const OP_READ: u8 = 0;
pub const OP_SET: u8 = 1;
pub const OP_NOTICES: u8 = 2;
/// READ / SET's track 255: the DN2's active track.
pub const ACTIVE_TRACK: u8 = 255;
/// SET's `base_gen` 0xFF: no stale check.
pub const NO_GEN_CHECK: u8 = 0xFF;
/// READ's data (after the status byte).
pub const READ_LEN: usize = 88;
/// A push's data after the status byte: ver, u16 mask, kit changed, 16 gens, kit gen.
pub const PUSH_DATA_LEN: usize = 21;
/// NOTICES' longest lease in seconds.
pub const MAX_LEASE_S: u16 = 3600;

/// Does a DN2 speaking live protocol `proto` have commands 90 and 91?
pub fn supports_wedit(proto: u8) -> bool {
    proto >= MIN_PROTO_WEDIT
}

/// SET's areas.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Area {
    Filter2 = 0,
    EnvLfo = 1,
    FxSwap = 2,
    FxAmount = 3,
    Insert = 4,
    KitFx = 5,
}

/// The FX 1/3 slots: A (BR), B (OVER), C (SRR).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FxSlot {
    A = 0,
    B = 1,
    C = 2,
}

impl FxSlot {
    pub const ALL: [FxSlot; 3] = [FxSlot::A, FxSlot::B, FxSlot::C];

    pub fn name(self) -> &'static str {
        ["A (BR)", "B (OVER)", "C (SRR)"][self as usize]
    }
}

/// FILTER 2's items = the index of the byte in its 20 (`WT_FLT2`). Bytes 9 (FREQ's low byte) and 19 are not items.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum F2Item {
    Type = 0,
    G = 1,
    Driv = 2,
    KeyT = 3,
    Env = 4,
    Mix = 5,
    Par = 6,
    Res = 7,
    /// The stored u16 word (both bytes, 0..=0x7F00).
    Freq = 8,
    Atk = 10,
    Dec = 11,
    Sus = 12,
    Rel = 13,
    Del = 14,
    Rset = 15,
    Base = 16,
    Wdth = 17,
    BwRt = 18,
}

impl F2Item {
    pub const ALL: [F2Item; 18] = [
        F2Item::Type,
        F2Item::G,
        F2Item::Driv,
        F2Item::KeyT,
        F2Item::Env,
        F2Item::Mix,
        F2Item::Par,
        F2Item::Res,
        F2Item::Freq,
        F2Item::Atk,
        F2Item::Dec,
        F2Item::Sus,
        F2Item::Rel,
        F2Item::Del,
        F2Item::Rset,
        F2Item::Base,
        F2Item::Wdth,
        F2Item::BwRt,
    ];

    pub fn from_code(c: u8) -> Option<Self> {
        Self::ALL.into_iter().find(|i| *i as u8 == c)
    }

    pub fn name(self) -> &'static str {
        match self {
            F2Item::Type => "TYPE",
            F2Item::G => "G",
            F2Item::Driv => "DRIV",
            F2Item::KeyT => "KEY.T",
            F2Item::Env => "ENV",
            F2Item::Mix => "MIX",
            F2Item::Par => "PAR",
            F2Item::Res => "RES",
            F2Item::Freq => "FREQ",
            F2Item::Atk => "ATK",
            F2Item::Dec => "DEC",
            F2Item::Sus => "SUS",
            F2Item::Rel => "REL",
            F2Item::Del => "DEL",
            F2Item::Rset => "RSET",
            F2Item::Base => "BASE",
            F2Item::Wdth => "WDTH",
            F2Item::BwRt => "BW.RT",
        }
    }

    /// The static maximum (the minimum is 0). TYPE is applied as a FILTER 2 SEL pick; G's real top depends on the
    /// type (LP4: 0, LEGACY: 0..=2) and is the DN2's check (reason 2).
    pub fn max(self) -> u16 {
        match self {
            F2Item::Type => 11,
            F2Item::KeyT => 100,
            F2Item::Par | F2Item::Rset | F2Item::BwRt => 1,
            F2Item::Freq => 0x7F00,
            _ => 127,
        }
    }
}

/// ENV2 / LFO 4's items = the byte 0..=7 (`WT_MX_ENV`). The names are ENV2's; [`EnvItem::name`] gives LFO 4's.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EnvItem {
    Atk = 0,
    Hold = 1,
    Dec = 2,
    Sus = 3,
    Rel = 4,
    Mode = 5,
    Rset = 6,
    /// The H knob (ENV2) or the DEP knob (LFO 4), 0..=127 as the knob shows it (64 = 0). The DN2 stores 127 - v.
    HKnob = 7,
}

impl EnvItem {
    pub const ALL: [EnvItem; 8] = [EnvItem::Atk, EnvItem::Hold, EnvItem::Dec, EnvItem::Sus, EnvItem::Rel, EnvItem::Mode, EnvItem::Rset, EnvItem::HKnob];

    pub fn from_code(c: u8) -> Option<Self> {
        Self::ALL.get(c as usize).copied()
    }

    /// `lfo4`: the byte 6 is 2 (ENV2 off, LFO 4 on).
    pub fn name(self, lfo4: bool) -> &'static str {
        const ENV: [&str; 8] = ["ATK", "HOLD", "DEC", "SUS", "REL", "MODE", "RSET", "H"];
        const LFO: [&str; 8] = ["SPD", "MULT", "FADE", "WAVE", "SPH", "MODE", "RSET", "DEP"];
        if lfo4 { LFO[self as usize] } else { ENV[self as usize] }
    }

    /// The static maximum: items 0..=5 and 7 up to 127, RSET up to 2 (2 = ENV2 off, LFO 4 on).
    pub fn max(self) -> u16 {
        if self == EnvItem::Rset { 2 } else { 127 }
    }
}

/// FX 1/3 swap's values: 0 stock, or one of these (the `offered now` check is the DN2's, reason 2).
pub const SWAP_FX: [(u16, &str); 12] = [(0, "STOCK"), (1, "FUZZ"), (2, "TAPE"), (3, "FOLD"), (6, "HARM"), (9, "SUB"), (10, "DIST"), (11, "GATR"), (12, "RING"), (14, "RECT"), (15, "FLNG"), (16, "FILT")];
/// INSERT's TYPE values (0..=16, must be listed): the same numbers, 0 = OFF. TAPE has the TAPE PGAIN.
pub const INSERT_TAPE: u16 = 2;
/// The INSERT also takes what cannot swap an FX knob: CHOR 4, WIDE 5, FDN8 7, XDLY 8, JUNO 13.
pub const INSERT_TYPE_MAX: u16 = 16;

pub fn swap_fx_name(v: u16) -> Option<&'static str> {
    SWAP_FX.iter().find(|(n, _)| *n == v).map(|(_, s)| *s)
}

/// INSERT's fields, slot 0 only (item = slot << 4 | field; slot 1 is status 2).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum InsertField {
    Type = 0,
    K1 = 1,
    K2 = 2,
    K3 = 3,
    K4 = 4,
    K5 = 5,
    K6 = 6,
    Mix = 7,
    /// Only 0 or 127; the type must have an AUTO.
    Auto = 8,
    /// TAPE only, 32..=95.
    PGain = 9,
}

impl InsertField {
    pub const ALL: [InsertField; 10] = [
        InsertField::Type,
        InsertField::K1,
        InsertField::K2,
        InsertField::K3,
        InsertField::K4,
        InsertField::K5,
        InsertField::K6,
        InsertField::Mix,
        InsertField::Auto,
        InsertField::PGain,
    ];

    /// `slot << 4 | field` of slot 0 (the one item byte): the field's number.
    pub fn code(self) -> u8 {
        self as u8
    }

    pub fn from_code(c: u8) -> Option<Self> {
        if c >> 4 != 0 {
            return None;
        }
        Self::ALL.get((c & 15) as usize).copied()
    }

    /// K1..K6 = the type's stored fields 0..=5.
    pub fn k(n: usize) -> Option<Self> {
        (1..=6).contains(&n).then(|| Self::ALL[n])
    }
}

/// KIT FX's items (the track is ignored). Delay page 2 B..E are items 9..=12 (8 + place), Reverb page 2 A..C are
/// items 16..=18 (16 + place); everything else (8 = stock's TIME, 13..=15, 19..=23) is status 2.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum KitItem {
    /// 0 STOCK, 1 JUNO.
    Chorus,
    /// 0 XDLY, 1 STOCK.
    Delay,
    /// 0 FDN8, 1 STOCK, 2 LONG.
    Reverb,
    /// Delay page 2: place 1..=4 = B..E (SLEW, KNEE, WDTH, INPT), 0..=127.
    DelayP2(u8),
    /// Reverb page 2: place 0..=2 = A..C (DIFF, WDTH, FREZ), 0..=127.
    ReverbP2(u8),
}

impl KitItem {
    pub fn code(self) -> Option<u8> {
        match self {
            KitItem::Chorus => Some(0),
            KitItem::Delay => Some(1),
            KitItem::Reverb => Some(2),
            KitItem::DelayP2(p) if (1..=4).contains(&p) => Some(8 + p),
            KitItem::ReverbP2(p) if p <= 2 => Some(16 + p),
            _ => None,
        }
    }

    pub fn from_code(c: u8) -> Option<Self> {
        match c {
            0 => Some(KitItem::Chorus),
            1 => Some(KitItem::Delay),
            2 => Some(KitItem::Reverb),
            9..=12 => Some(KitItem::DelayP2(c - 8)),
            16..=18 => Some(KitItem::ReverbP2(c - 16)),
            _ => None,
        }
    }

    pub fn max(self) -> u16 {
        match self {
            KitItem::Chorus | KitItem::Delay => 1,
            KitItem::Reverb => 2,
            KitItem::DelayP2(_) | KitItem::ReverbP2(_) => 127,
        }
    }

    pub fn name(self) -> String {
        const D2: [&str; 8] = ["A", "SLEW", "KNEE", "WDTH", "INPT", "F", "G", "H"];
        match self {
            KitItem::Chorus => "Chorus TYPE".into(),
            KitItem::Delay => "Delay TYPE".into(),
            KitItem::Reverb => "Reverb TYPE".into(),
            KitItem::DelayP2(p) => format!("Delay page 2 {}", D2.get(p as usize).copied().unwrap_or("?")),
            KitItem::ReverbP2(p) => format!("Reverb page 2 {}", ["DIFF", "WDTH", "FREZ"].get(p as usize).copied().unwrap_or("?")),
        }
    }
}

/// What a SET changes.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum WeditItem {
    Filter2(F2Item),
    EnvLfo(EnvItem),
    FxSwap(FxSlot),
    FxAmount(FxSlot),
    Insert(InsertField),
    Kit(KitItem),
}

/// A value the app never sends (the DN2 would answer status 2).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WeditError(pub String);

impl std::fmt::Display for WeditError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

impl std::error::Error for WeditError {}

impl From<WeditError> for LiveError {
    fn from(e: WeditError) -> Self {
        LiveError::BadArgs(e.0)
    }
}

fn range(name: &str, v: u16, lo: u16, hi: u16) -> Result<(), WeditError> {
    if (lo..=hi).contains(&v) { Ok(()) } else { Err(WeditError(format!("{name} {v}: {lo}..{hi}"))) }
}

impl WeditItem {
    pub fn area(self) -> Area {
        match self {
            WeditItem::Filter2(_) => Area::Filter2,
            WeditItem::EnvLfo(_) => Area::EnvLfo,
            WeditItem::FxSwap(_) => Area::FxSwap,
            WeditItem::FxAmount(_) => Area::FxAmount,
            WeditItem::Insert(_) => Area::Insert,
            WeditItem::Kit(_) => Area::KitFx,
        }
    }

    /// The item byte, `None` for a kit place that is a hole.
    pub fn code(self) -> Option<u8> {
        match self {
            WeditItem::Filter2(i) => Some(i as u8),
            WeditItem::EnvLfo(i) => Some(i as u8),
            WeditItem::FxSwap(s) | WeditItem::FxAmount(s) => Some(s as u8),
            WeditItem::Insert(f) => Some(f.code()),
            WeditItem::Kit(k) => k.code(),
        }
    }

    /// The item an (area, item) byte pair names, `None` for what the DN2 answers status 2.
    pub fn from_codes(area: u8, item: u8) -> Option<Self> {
        let slot = |c: u8| FxSlot::ALL.get(c as usize).copied();
        match area {
            0 => F2Item::from_code(item).map(WeditItem::Filter2),
            1 => EnvItem::from_code(item).map(WeditItem::EnvLfo),
            2 => slot(item).map(WeditItem::FxSwap),
            3 => slot(item).map(WeditItem::FxAmount),
            4 => InsertField::from_code(item).map(WeditItem::Insert),
            5 => KitItem::from_code(item).map(WeditItem::Kit),
            _ => None,
        }
    }

    pub fn name(self) -> String {
        match self {
            WeditItem::Filter2(i) => format!("FILTER 2 {}", i.name()),
            WeditItem::EnvLfo(i) => format!("ENV2/LFO 4 {}", i.name(false)),
            WeditItem::FxSwap(s) => format!("FX swap {}", s.name()),
            WeditItem::FxAmount(s) => format!("FX amount {}", s.name()),
            WeditItem::Insert(f) => format!("INSERT {f:?}"),
            WeditItem::Kit(k) => k.name(),
        }
    }

    /// The doc's static range: a value that fails this gets status 2 from the DN2, so it is never sent.
    pub fn check(self, v: u16) -> Result<(), WeditError> {
        let n = self.name();
        if self.code().is_none() {
            return Err(WeditError(format!("{n}: not an item (a hole in the page)")));
        }
        match self {
            WeditItem::Filter2(i) => range(&n, v, 0, i.max()),
            WeditItem::EnvLfo(i) => range(&n, v, 0, i.max()),
            WeditItem::FxSwap(_) if swap_fx_name(v).is_some() => Ok(()),
            WeditItem::FxSwap(_) => Err(WeditError(format!("{n} {v}: 0 or one of FUZZ 1 TAPE 2 FOLD 3 HARM 6 SUB 9 DIST 10 GATR 11 RING 12 RECT 14 FLNG 15 FILT 16"))),
            WeditItem::FxAmount(_) => range(&n, v, 0, 127),
            WeditItem::Insert(InsertField::Type) => range(&n, v, 0, INSERT_TYPE_MAX),
            WeditItem::Insert(InsertField::Auto) if v == 0 || v == 127 => Ok(()),
            WeditItem::Insert(InsertField::Auto) => Err(WeditError(format!("{n} {v}: 0 or 127 only"))),
            WeditItem::Insert(InsertField::PGain) => range(&n, v, 32, 95),
            WeditItem::Insert(_) => range(&n, v, 0, 127),
            WeditItem::Kit(k) => range(&n, v, 0, k.max()),
        }
    }

    /// [`WeditItem::check`] plus what the state READ last shows already decides: ENV2's MODE is 0..=1 while ENV2 runs,
    /// TAPE PGAIN is for the TAPE type only. (LFO 4's and the type-bound ranges stay the DN2's: reason 2.)
    pub fn check_for(self, v: u16, st: &WeditState) -> Result<(), WeditError> {
        self.check(v)?;
        match self {
            WeditItem::EnvLfo(EnvItem::Mode) if !st.env.is_lfo4() => range(&self.name(), v, 0, 1),
            WeditItem::Insert(InsertField::PGain) if u16::from(st.insert.ty) != INSERT_TAPE => Err(WeditError("INSERT TAPE PGAIN: the insert is not TAPE".into())),
            _ => Ok(()),
        }
    }
}

/// The H knob as SET takes it (0..=127, 64 = 0) from the byte READ shows (stored 127 - knob).
pub fn knob_from_stored(stored: u8) -> u8 {
    127u8.saturating_sub(stored.min(127))
}

/// The byte READ will show after a SET of knob value `knob`.
pub fn stored_from_knob(knob: u8) -> u8 {
    127u8.saturating_sub(knob.min(127))
}

pub(crate) fn read_args(track: u8) -> Result<[u8; 2], WeditError> {
    if track > 15 && track != ACTIVE_TRACK {
        return Err(WeditError(format!("WISHES EDIT READ track {track}: 0..15 or 255")));
    }
    Ok([OP_READ, track])
}

pub(crate) fn set_args(track: u8, item: WeditItem, value: u16, base_gen: u8) -> Result<[u8; 7], WeditError> {
    item.check(value)?;
    let kit = item.area() == Area::KitFx;
    if !kit && track > 15 && track != ACTIVE_TRACK {
        return Err(WeditError(format!("WISHES EDIT SET track {track}: 0..15 or 255")));
    }
    let code = item.code().ok_or_else(|| WeditError(format!("{}: not an item", item.name())))?;
    let [vh, vl] = value.to_be_bytes();
    // area 5 ignores the track; 255 is what its answer shows
    Ok([OP_SET, if kit { ACTIVE_TRACK } else { track }, item.area() as u8, code, vh, vl, base_gen])
}

pub(crate) fn notices_args(lease_s: u16) -> Result<[u8; 3], WeditError> {
    if lease_s > MAX_LEASE_S {
        return Err(WeditError(format!("NOTICES lease {lease_s} s: 0 (off) or 1..{MAX_LEASE_S}")));
    }
    let [h, l] = lease_s.to_be_bytes();
    Ok([OP_NOTICES, h, l])
}

/// A reply's status (the byte after 0xDA).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    Ok,
    /// Bad arguments, or a build without command 90.
    BadArgs,
    /// Live control is not on (the lease). The wire doc does not list it for 90.
    NoLease,
    /// The queue of 8 is full, or a READ's snapshot is being made: ask again after a UI pass.
    AskAgain,
    /// ERASE MOD DATA runs.
    NotNow,
    /// REMOTE CONTROL is off (the doc says 7 is never sent for 90).
    RemoteOff,
    Other(u8),
}

impl Status {
    pub fn from_byte(b: u8) -> Self {
        match b {
            0 => Status::Ok,
            2 => Status::BadArgs,
            4 => Status::NoLease,
            5 => Status::AskAgain,
            6 => Status::NotNow,
            7 => Status::RemoteOff,
            b => Status::Other(b),
        }
    }

    pub fn text(self) -> String {
        match self {
            Status::Ok => "ok".into(),
            Status::BadArgs => format!("DN2: refused the arguments (or Wishes older than live protocol {MIN_PROTO_WEDIT})"),
            Status::NoLease => "DN2: live control is not on".into(),
            Status::AskAgain => "DN2: busy, asked again".into(),
            Status::NotNow => "DN2: not now (ERASE MOD DATA runs)".into(),
            Status::RemoteOff => "DN2: REMOTE CONTROL is off (SETTINGS > SYSTEM > USB CONFIG)".into(),
            Status::Other(b) => format!("DN2: WISHES EDIT answered status {b}"),
        }
    }
}

/// How a queued SET ended (the reason in READ's last-8 list).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Reason {
    Done,
    NoSound,
    NotOffered,
    RecordNotRead,
    Locked,
    TableFull,
    ListOpen,
    Stale,
    Dropped,
    NotNowErase,
    Superseded,
    PresetPending,
    SetterUnreachable,
    Other(u8),
}

impl Reason {
    pub fn from_byte(b: u8) -> Self {
        match b {
            0 => Reason::Done,
            1 => Reason::NoSound,
            2 => Reason::NotOffered,
            9 => Reason::RecordNotRead,
            10 => Reason::Locked,
            11 => Reason::TableFull,
            12 => Reason::ListOpen,
            13 => Reason::Stale,
            14 => Reason::Dropped,
            15 => Reason::NotNowErase,
            16 => Reason::Superseded,
            17 => Reason::PresetPending,
            18 => Reason::SetterUnreachable,
            b => Reason::Other(b),
        }
    }

    pub fn code(self) -> u8 {
        match self {
            Reason::Done => 0,
            Reason::NoSound => 1,
            Reason::NotOffered => 2,
            Reason::RecordNotRead => 9,
            Reason::Locked => 10,
            Reason::TableFull => 11,
            Reason::ListOpen => 12,
            Reason::Stale => 13,
            Reason::Dropped => 14,
            Reason::NotNowErase => 15,
            Reason::Superseded => 16,
            Reason::PresetPending => 17,
            Reason::SetterUnreachable => 18,
            Reason::Other(b) => b,
        }
    }

    /// Nothing for the UI to show: done, or replaced by a newer SET of the same item (a drag).
    pub fn is_fine(self) -> bool {
        matches!(self, Reason::Done | Reason::Superseded)
    }

    pub fn text(self) -> String {
        match self {
            Reason::Done => "done".into(),
            Reason::NoSound => "this track is a MIDI track or has no sound".into(),
            Reason::NotOffered => "not offered now for this sound".into(),
            Reason::RecordNotRead => "the track's record is not read yet".into(),
            Reason::Locked => "the track is locked on the DN2".into(),
            Reason::TableFull => "the DN2's record table is full".into(),
            Reason::ListOpen => "a list is open on the DN2 for this track (close it there)".into(),
            Reason::Stale => "the sound changed on the DN2 meanwhile".into(),
            Reason::Dropped => "dropped: the kit changed on the DN2".into(),
            Reason::NotNowErase => "not now: ERASE MOD DATA runs".into(),
            Reason::Superseded => "replaced by a newer change".into(),
            Reason::PresetPending => "a preset preview is pending on this track (keep or discard it)".into(),
            Reason::SetterUnreachable => "the DN2 could not reach the parameter now; nothing was written".into(),
            Reason::Other(b) => format!("the DN2 gave reason {b}"),
        }
    }
}

/// READ byte 5.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct WeditFlags {
    pub flt2_present: bool,
    pub mx_env_present: bool,
    pub fx1_present: bool,
    pub not_editable: bool,
    pub record_not_read: bool,
    pub locked: bool,
    /// A DN2 list is open on this track.
    pub list_open: bool,
    /// A PRESET preview is pending on this track.
    pub preset_pending: bool,
}

impl WeditFlags {
    pub fn from_byte(b: u8) -> Self {
        let f = |bit: u8| b & (1 << bit) != 0;
        Self { flt2_present: f(0), mx_env_present: f(1), fx1_present: f(2), not_editable: f(3), record_not_read: f(4), locked: f(5), list_open: f(6), preset_pending: f(7) }
    }

    /// Nothing in the flags stops a SET (the DN2 still checks each one).
    pub fn editable(&self) -> bool {
        !(self.not_editable || self.record_not_read || self.locked || self.list_open)
    }
}

/// One of the last 8 SETs' end: `ticket` 0 is an empty place.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct TicketResult {
    pub ticket: u8,
    pub reason: Reason,
}

/// FILTER 2's 20 bytes as the page shows them (FILTER 2's defaults, OFF, while it is not present).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Filter2 {
    pub ty: u8,
    pub g: u8,
    pub driv: u8,
    pub key_t: u8,
    pub env: u8,
    pub mix: u8,
    pub par: u8,
    pub res: u8,
    /// The stored word, bytes 8 and 9 (big-endian).
    pub freq: u16,
    pub atk: u8,
    pub dec: u8,
    pub sus: u8,
    pub rel: u8,
    pub del: u8,
    pub rset: u8,
    pub base: u8,
    pub wdth: u8,
    pub bw_rt: u8,
    /// Byte 19 (not an item).
    pub b19: u8,
}

impl Filter2 {
    fn decode(b: &[u8]) -> Self {
        Self {
            ty: b[0],
            g: b[1],
            driv: b[2],
            key_t: b[3],
            env: b[4],
            mix: b[5],
            par: b[6],
            res: b[7],
            freq: u16::from_be_bytes([b[8], b[9]]),
            atk: b[10],
            dec: b[11],
            sus: b[12],
            rel: b[13],
            del: b[14],
            rset: b[15],
            base: b[16],
            wdth: b[17],
            bw_rt: b[18],
            b19: b[19],
        }
    }

    /// The value to show for an item, in SET's own terms.
    pub fn get(&self, i: F2Item) -> u16 {
        match i {
            F2Item::Type => self.ty.into(),
            F2Item::G => self.g.into(),
            F2Item::Driv => self.driv.into(),
            F2Item::KeyT => self.key_t.into(),
            F2Item::Env => self.env.into(),
            F2Item::Mix => self.mix.into(),
            F2Item::Par => self.par.into(),
            F2Item::Res => self.res.into(),
            F2Item::Freq => self.freq,
            F2Item::Atk => self.atk.into(),
            F2Item::Dec => self.dec.into(),
            F2Item::Sus => self.sus.into(),
            F2Item::Rel => self.rel.into(),
            F2Item::Del => self.del.into(),
            F2Item::Rset => self.rset.into(),
            F2Item::Base => self.base.into(),
            F2Item::Wdth => self.wdth.into(),
            F2Item::BwRt => self.bw_rt.into(),
        }
    }
}

/// ENV2 / LFO 4's 8 bytes (stock's ENV2 defaults while `WT_MX_ENV` is not present). Fields carry ENV2's names; for
/// LFO 4 (`rset` = 2) see [`EnvItem::name`].
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct EnvLfo {
    pub atk: u8,
    pub hold: u8,
    pub dec: u8,
    pub sus: u8,
    pub rel: u8,
    pub mode: u8,
    pub rset: u8,
    /// Byte 7 as stored: 127 - the knob.
    pub h_stored: u8,
}

impl EnvLfo {
    fn decode(b: &[u8]) -> Self {
        Self { atk: b[0], hold: b[1], dec: b[2], sus: b[3], rel: b[4], mode: b[5], rset: b[6], h_stored: b[7] }
    }

    /// Byte 6 is 2: ENV2 is off, LFO 4 is on.
    pub fn is_lfo4(&self) -> bool {
        self.rset == 2
    }

    /// The H (or DEP) knob as the UI shows it and SET takes it.
    pub fn knob(&self) -> u8 {
        knob_from_stored(self.h_stored)
    }

    /// The value to show for an item, in SET's own terms (the H / DEP knob un-stored).
    pub fn get(&self, i: EnvItem) -> u16 {
        match i {
            EnvItem::Atk => self.atk.into(),
            EnvItem::Hold => self.hold.into(),
            EnvItem::Dec => self.dec.into(),
            EnvItem::Sus => self.sus.into(),
            EnvItem::Rel => self.rel.into(),
            EnvItem::Mode => self.mode.into(),
            EnvItem::Rset => self.rset.into(),
            EnvItem::HKnob => self.knob().into(),
        }
    }
}

/// READ byte 58.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum InsertState {
    Off,
    /// MIX 0, sent as OFF.
    MixZeroAsOff,
    Runs,
    Full,
    Other(u8),
}

impl InsertState {
    pub fn from_byte(b: u8) -> Self {
        match b {
            0 => InsertState::Off,
            1 => InsertState::MixZeroAsOff,
            2 => InsertState::Runs,
            3 => InsertState::Full,
            b => InsertState::Other(b),
        }
    }
}

/// The track's INSERT (slot 0).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct InsertView {
    pub ty: u8,
    pub state: InsertState,
    pub mix: u8,
    /// K1..K6 = the type's stored fields 0..=5 (0 for OFF).
    pub k: [u8; 6],
    /// 0 if the type has none.
    pub auto: u8,
    pub pgain: u8,
}

/// The kit's FX types and page-2 places (the same in every track's READ).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct KitFxView {
    pub chorus: u8,
    pub delay: u8,
    pub reverb: u8,
    /// Places A..H.
    pub delay_p2: [u8; 8],
    pub reverb_p2: [u8; 8],
}

/// READ's 88 bytes, every field named (`design/wishes-edit-wire.md` "READ data").
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct WeditState {
    pub ver: u8,
    pub track: u8,
    /// The track gen (0..=254): SET's `base_gen` for areas 0..=4.
    pub track_gen: u8,
    /// The kit gen: SET's `base_gen` for area 5.
    pub kit_gen: u8,
    pub flags: WeditFlags,
    /// SETs queued on the DN2.
    pub queued: u8,
    /// The last 8 {ticket, reason}, newest first (ticket 0 = empty place).
    pub results: [TicketResult; 8],
    pub filter2: Filter2,
    pub env: EnvLfo,
    /// The FX 1/3 swap picks A, B, C (0 stock, else [`SWAP_FX`]).
    pub swap: [u8; 3],
    /// The stock FX amounts A, B, C (0..=127).
    pub amount: [u8; 3],
    pub insert: InsertView,
    pub kit: KitFxView,
    pub notices_on: bool,
    pub lfo4_on: bool,
}

impl WeditState {
    /// `data` = the reply's bytes after the status byte.
    pub fn decode(d: &[u8]) -> Option<Self> {
        let d = d.get(..READ_LEN)?;
        if d[0] != 1 || d[1] != OP_READ {
            return None;
        }
        let mut results = [TicketResult { ticket: 0, reason: Reason::Done }; 8];
        for (k, r) in results.iter_mut().enumerate() {
            *r = TicketResult { ticket: d[7 + 2 * k], reason: Reason::from_byte(d[8 + 2 * k]) };
        }
        let arr6 = |s: &[u8]| [s[0], s[1], s[2], s[3], s[4], s[5]];
        let arr8 = |s: &[u8]| [s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7]];
        Some(Self {
            ver: d[0],
            track: d[2],
            track_gen: d[3],
            kit_gen: d[4],
            flags: WeditFlags::from_byte(d[5]),
            queued: d[6],
            results,
            filter2: Filter2::decode(&d[23..43]),
            env: EnvLfo::decode(&d[43..51]),
            swap: [d[51], d[52], d[53]],
            amount: [d[54], d[55], d[56]],
            insert: InsertView { ty: d[57], state: InsertState::from_byte(d[58]), mix: d[59], k: arr6(&d[60..66]), auto: d[66], pgain: d[67] },
            kit: KitFxView { chorus: d[68], delay: d[69], reverb: d[70], delay_p2: arr8(&d[71..79]), reverb_p2: arr8(&d[79..87]) },
            notices_on: d[87] & 1 != 0,
            lfo4_on: d[87] & 2 != 0,
        })
    }

    /// The end of ticket `t`, if it is in the last 8.
    pub fn result_of(&self, t: u8) -> Option<Reason> {
        (t != 0).then(|| self.results.iter().find(|r| r.ticket == t).map(|r| r.reason)).flatten()
    }
}

/// SET's answer: `ver 1, op 1, u8 ticket (1..=255), u8 queued, u8 track` (track 255 for area 5).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct SetAck {
    pub ticket: u8,
    pub queued: u8,
    pub track: u8,
}

impl SetAck {
    pub fn decode(d: &[u8]) -> Option<Self> {
        let d = d.get(..5)?;
        (d[0] == 1 && d[1] == OP_SET).then(|| Self { ticket: d[2], queued: d[3], track: d[4] })
    }
}

/// NOTICES' answer: `ver 1, op 2, u16 lease left, u8 on`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct NoticesAck {
    pub lease_left_s: u16,
    pub on: bool,
}

impl NoticesAck {
    pub fn decode(d: &[u8]) -> Option<Self> {
        let d = d.get(..5)?;
        (d[0] == 1 && d[1] == OP_NOTICES).then(|| Self { lease_left_s: u16::from_be_bytes([d[2], d[3]]), on: d[4] != 0 })
    }
}

/// Push 91 WISHES NOTICE: `u16 push seq, 0xDB, 0, ver 1, u16 changed-track mask, u8 kit changed, 16 x u8 track gen,
/// u8 kit gen` (25 bytes in all).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Push {
    pub seq: u16,
    /// Bit t = track t changed.
    pub changed: u16,
    pub kit_changed: bool,
    pub track_gen: [u8; 16],
    pub kit_gen: u8,
}

impl Push {
    /// `data` = the bytes after the status byte.
    pub fn decode(seq: u16, d: &[u8]) -> Option<Self> {
        let d = d.get(..PUSH_DATA_LEN)?;
        if d[0] != 1 {
            return None;
        }
        let mut track_gen = [0u8; 16];
        track_gen.copy_from_slice(&d[4..20]);
        Some(Self { seq, changed: u16::from_be_bytes([d[1], d[2]]), kit_changed: d[3] != 0, track_gen, kit_gen: d[20] })
    }

    /// A decoded frame, if it is a push 91 (status 0).
    pub fn from_reply(r: &Reply) -> Option<Self> {
        (r.cmd == CMD_WEDIT_NOTICE && r.status == 0).then(|| Self::decode(r.seq, &r.data)).flatten()
    }

    /// The changed tracks, 0-based, lowest first.
    pub fn tracks(&self) -> Vec<u8> {
        (0..16u8).filter(|t| self.changed & (1 << t) != 0).collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::frame;
    use crate::live::LiveRequest;

    fn body(r: &LiveRequest) -> Vec<u8> {
        frame::unpack7(&r.bytes()[6..r.bytes().len() - 1])
    }

    #[test]
    fn builders_match_the_doc_bytes() {
        // READ of track 3: u16 seq, 90, op 0, track 3
        assert_eq!(body(&LiveRequest::wedit_read(0x0102, 3).unwrap()), [0x01, 0x02, 90, 0, 3]);
        assert_eq!(body(&LiveRequest::wedit_read(0x0102, 255).unwrap()), [0x01, 0x02, 90, 0, 255]);
        // the whole frame, byte for byte: 7a 20 5a 00 03 (top bits 0)
        let hex: Vec<String> = LiveRequest::wedit_read(0x7a20, 3).unwrap().bytes().iter().map(|b| format!("{b:02x}")).collect();
        assert_eq!(hex.join(" "), "f0 00 20 3c 7d 01 00 7a 20 5a 00 03 f7");
        // SET T2 FILTER 2 FREQ = 0x7F00, base_gen 5: op 1, track 1, area 0, item 8, u16 7f 00, gen 5
        assert_eq!(body(&LiveRequest::wedit_set(0x0103, 1, WeditItem::Filter2(F2Item::Freq), 0x7F00, 5).unwrap()), [0x01, 0x03, 90, 1, 1, 0, 8, 0x7F, 0x00, 5]);
        // SET active track ENV2 H knob 64, no gen check
        assert_eq!(body(&LiveRequest::wedit_set(1, 255, WeditItem::EnvLfo(EnvItem::HKnob), 64, NO_GEN_CHECK).unwrap()), [0, 1, 90, 1, 255, 1, 7, 0, 64, 0xFF]);
        // FX swap B = FILT 16; amount C = 100
        assert_eq!(body(&LiveRequest::wedit_set(1, 0, WeditItem::FxSwap(FxSlot::B), 16, 0).unwrap()), [0, 1, 90, 1, 0, 2, 1, 0, 16, 0]);
        assert_eq!(body(&LiveRequest::wedit_set(1, 0, WeditItem::FxAmount(FxSlot::C), 100, 0).unwrap()), [0, 1, 90, 1, 0, 3, 2, 0, 100, 0]);
        // INSERT slot 0 TAPE PGAIN 95 = item 0<<4 | 9
        assert_eq!(body(&LiveRequest::wedit_set(1, 7, WeditItem::Insert(InsertField::PGain), 95, 9).unwrap()), [0, 1, 90, 1, 7, 4, 9, 0, 95, 9]);
        assert_eq!(body(&LiveRequest::wedit_set(1, 7, WeditItem::Insert(InsertField::K6), 3, 9).unwrap()), [0, 1, 90, 1, 7, 4, 6, 0, 3, 9]);
        // KIT FX: the track is ignored (255 is sent); Delay page 2 E = 8 + 4, Reverb page 2 C = 16 + 2
        assert_eq!(body(&LiveRequest::wedit_set(1, 2, WeditItem::Kit(KitItem::DelayP2(4)), 127, 0).unwrap()), [0, 1, 90, 1, 255, 5, 12, 0, 127, 0]);
        assert_eq!(body(&LiveRequest::wedit_set(1, 0, WeditItem::Kit(KitItem::ReverbP2(2)), 1, 0).unwrap()), [0, 1, 90, 1, 255, 5, 18, 0, 1, 0]);
        // NOTICES: 60 s lease, off
        assert_eq!(body(&LiveRequest::wedit_notices(2, 60).unwrap()), [0, 2, 90, 2, 0, 60]);
        assert_eq!(body(&LiveRequest::wedit_notices(2, 3600).unwrap()), [0, 2, 90, 2, 0x0E, 0x10]);
        assert_eq!(body(&LiveRequest::wedit_notices(2, 0).unwrap()), [0, 2, 90, 2, 0, 0]);
        assert!(LiveRequest::wedit_notices(2, 3601).is_err());
        assert!(LiveRequest::wedit_read(0x8000, 0).is_err(), "bit 15 of the seq");
        assert!(LiveRequest::wedit_read(1, 16).is_err());
        assert!(LiveRequest::wedit_set(1, 16, WeditItem::Filter2(F2Item::G), 1, 0).is_err());
    }

    #[test]
    fn static_ranges_mirror_the_doc() {
        let f = |i, v| WeditItem::Filter2(i).check(v).is_ok();
        assert!(f(F2Item::Type, 11) && !f(F2Item::Type, 12));
        assert!(f(F2Item::G, 127) && !f(F2Item::G, 128), "G: 0..127 static, the type's top is the DN2's");
        assert!(f(F2Item::KeyT, 100) && !f(F2Item::KeyT, 101));
        for i in [F2Item::Par, F2Item::Rset, F2Item::BwRt] {
            assert!(f(i, 1) && !f(i, 2), "{i:?}");
        }
        assert!(f(F2Item::Freq, 0x7F00) && !f(F2Item::Freq, 0x7F01), "FREQ is the stored word");
        for i in [F2Item::Driv, F2Item::Env, F2Item::Mix, F2Item::Res, F2Item::Atk, F2Item::Dec, F2Item::Sus, F2Item::Rel, F2Item::Del, F2Item::Base, F2Item::Wdth] {
            assert!(f(i, 127) && !f(i, 128), "{i:?}");
        }
        // the items that are status 2: 9, 19, 20+
        for c in [9u8, 19, 20, 255] {
            assert_eq!(WeditItem::from_codes(0, c), None, "FILTER 2 item {c}");
        }
        assert_eq!(WeditItem::from_codes(0, 8), Some(WeditItem::Filter2(F2Item::Freq)));
        let e = |i, v| WeditItem::EnvLfo(i).check(v).is_ok();
        assert!(e(EnvItem::Rset, 2) && !e(EnvItem::Rset, 3) && e(EnvItem::HKnob, 127) && !e(EnvItem::HKnob, 128) && !e(EnvItem::Atk, 128));
        assert_eq!(WeditItem::from_codes(1, 8), None);
        // FX swap: only the listed values
        let s = |v| WeditItem::FxSwap(FxSlot::A).check(v).is_ok();
        for v in [0u16, 1, 2, 3, 6, 9, 10, 11, 12, 14, 15, 16] {
            assert!(s(v), "{v}");
        }
        for v in [4u16, 5, 7, 8, 13, 17] {
            assert!(!s(v), "{v}");
        }
        assert!(WeditItem::FxAmount(FxSlot::B).check(127).is_ok() && WeditItem::FxAmount(FxSlot::B).check(128).is_err());
        assert_eq!(WeditItem::from_codes(2, 3), None);
        // INSERT
        let i = |f, v| WeditItem::Insert(f).check(v).is_ok();
        assert!(i(InsertField::Type, 16) && i(InsertField::Type, 4) && !i(InsertField::Type, 17));
        assert!(i(InsertField::K3, 127) && !i(InsertField::K3, 128) && i(InsertField::Mix, 127) && !i(InsertField::Mix, 128));
        assert!(i(InsertField::Auto, 0) && i(InsertField::Auto, 127) && !i(InsertField::Auto, 1) && !i(InsertField::Auto, 126));
        assert!(i(InsertField::PGain, 32) && i(InsertField::PGain, 95) && !i(InsertField::PGain, 31) && !i(InsertField::PGain, 96));
        assert_eq!(WeditItem::from_codes(4, 0x10), None, "slot 1");
        assert_eq!(WeditItem::from_codes(4, 10), None);
        assert_eq!(WeditItem::from_codes(4, 15), None);
        assert_eq!(InsertField::from_code(9), Some(InsertField::PGain));
        // KIT: the page-2 holes
        let k = |c: u8| WeditItem::from_codes(5, c).is_some();
        for c in [0u8, 1, 2, 9, 10, 11, 12, 16, 17, 18] {
            assert!(k(c), "{c}");
        }
        for c in [3u8, 4, 7, 8, 13, 14, 15, 19, 20, 23, 24] {
            assert!(!k(c), "kit item {c} is status 2");
        }
        assert!(KitItem::DelayP2(0).code().is_none() && KitItem::DelayP2(5).code().is_none() && KitItem::ReverbP2(3).code().is_none());
        assert!(WeditItem::Kit(KitItem::DelayP2(0)).check(0).is_err(), "8 is stock's TIME");
        assert!(WeditItem::Kit(KitItem::ReverbP2(3)).check(0).is_err());
        assert!(LiveRequest::wedit_set(1, 0, WeditItem::Kit(KitItem::DelayP2(5)), 0, 0).is_err());
        assert!(WeditItem::Kit(KitItem::Chorus).check(1).is_ok() && WeditItem::Kit(KitItem::Chorus).check(2).is_err());
        assert!(WeditItem::Kit(KitItem::Reverb).check(2).is_ok() && WeditItem::Kit(KitItem::Reverb).check(3).is_err());
        assert!(WeditItem::Kit(KitItem::ReverbP2(1)).check(128).is_err());
        // every codes pair round-trips
        for a in 0..=5u8 {
            for c in 0..=255u8 {
                if let Some(it) = WeditItem::from_codes(a, c) {
                    assert_eq!((it.area() as u8, it.code()), (a, Some(c)));
                }
            }
        }
        // an area of 6 and up is no item
        assert_eq!(WeditItem::from_codes(6, 0), None);
    }

    #[test]
    fn the_h_knob_is_stored_as_127_minus_v() {
        assert_eq!((stored_from_knob(64), knob_from_stored(63)), (63, 64));
        assert_eq!((stored_from_knob(0), stored_from_knob(127)), (127, 0));
        assert_eq!(knob_from_stored(stored_from_knob(33)), 33);
    }

    /// 88 bytes, a different non-default value in every field.
    pub(crate) fn sample() -> Vec<u8> {
        let mut d = vec![0u8; READ_LEN];
        d[0] = 1;
        d[1] = 0;
        d[2] = 5; // track
        d[3] = 200; // track gen
        d[4] = 17; // kit gen
        d[5] = 0b1010_0111; // flt2, mx_env, fx1, locked, preset pending
        d[6] = 3; // queued
        for k in 0..8 {
            d[7 + 2 * k] = 10 + k as u8; // tickets
            d[8 + 2 * k] = [0, 16, 2, 12, 13, 17, 18, 9][k];
        }
        for k in 0..20 {
            d[23 + k] = 100 + k as u8;
        }
        d[23 + 8] = 0x3F; // FREQ word 0x3F55
        d[23 + 9] = 0x55;
        for k in 0..8 {
            d[43 + k] = 50 + k as u8;
        }
        d[43 + 6] = 2; // LFO 4
        d[43 + 7] = 63; // stored: knob 64
        d[51..54].copy_from_slice(&[2, 16, 0]);
        d[54..57].copy_from_slice(&[30, 31, 32]);
        d[57] = 2; // TAPE
        d[58] = 3;
        d[59] = 77;
        d[60..66].copy_from_slice(&[1, 2, 3, 4, 5, 6]);
        d[66] = 127;
        d[67] = 60;
        d[68] = 1;
        d[69] = 1;
        d[70] = 2;
        for k in 0..8 {
            d[71 + k] = 20 + k as u8;
            d[79 + k] = 40 + k as u8;
        }
        d[87] = 3;
        d
    }

    #[test]
    fn read_parses_every_field() {
        let s = WeditState::decode(&sample()).unwrap();
        assert_eq!((s.ver, s.track, s.track_gen, s.kit_gen, s.queued), (1, 5, 200, 17, 3));
        assert_eq!(s.flags, WeditFlags { flt2_present: true, mx_env_present: true, fx1_present: true, not_editable: false, record_not_read: false, locked: true, list_open: false, preset_pending: true });
        assert!(!s.flags.editable());
        assert_eq!(s.results[0], TicketResult { ticket: 10, reason: Reason::Done });
        assert_eq!(s.results[1], TicketResult { ticket: 11, reason: Reason::Superseded });
        assert_eq!(s.results[7], TicketResult { ticket: 17, reason: Reason::RecordNotRead });
        assert_eq!(s.result_of(14), Some(Reason::Stale));
        assert_eq!(s.result_of(99), None);
        assert_eq!(s.result_of(0), None);
        let f = s.filter2;
        assert_eq!((f.ty, f.g, f.driv, f.key_t, f.env, f.mix, f.par, f.res), (100, 101, 102, 103, 104, 105, 106, 107));
        assert_eq!(f.freq, 0x3F55);
        assert_eq!((f.atk, f.dec, f.sus, f.rel, f.del, f.rset, f.base, f.wdth, f.bw_rt, f.b19), (110, 111, 112, 113, 114, 115, 116, 117, 118, 119));
        assert_eq!(f.get(F2Item::Freq), 0x3F55);
        assert_eq!(f.get(F2Item::BwRt), 118);
        let e = s.env;
        assert_eq!((e.atk, e.hold, e.dec, e.sus, e.rel, e.mode, e.rset, e.h_stored), (50, 51, 52, 53, 54, 55, 2, 63));
        assert!(e.is_lfo4());
        assert_eq!(e.knob(), 64);
        assert_eq!(e.get(EnvItem::HKnob), 64);
        assert_eq!((s.swap, s.amount), ([2, 16, 0], [30, 31, 32]));
        let i = s.insert;
        assert_eq!((i.ty, i.state, i.mix, i.k, i.auto, i.pgain), (2, InsertState::Full, 77, [1, 2, 3, 4, 5, 6], 127, 60));
        let k = s.kit;
        assert_eq!((k.chorus, k.delay, k.reverb), (1, 1, 2));
        assert_eq!(k.delay_p2, [20, 21, 22, 23, 24, 25, 26, 27]);
        assert_eq!(k.reverb_p2, [40, 41, 42, 43, 44, 45, 46, 47]);
        assert!(s.notices_on && s.lfo4_on);
        // too short, wrong version, wrong op
        assert_eq!(WeditState::decode(&sample()[..87]), None);
        let mut bad = sample();
        bad[0] = 2;
        assert_eq!(WeditState::decode(&bad), None);
        let mut bad = sample();
        bad[1] = 1;
        assert_eq!(WeditState::decode(&bad), None);
        // flags2 bits apart
        let mut d = sample();
        d[87] = 2;
        let s = WeditState::decode(&d).unwrap();
        assert!(!s.notices_on && s.lfo4_on);
        // a longer answer is read by its first 88 bytes
        d.push(0);
        assert!(WeditState::decode(&d).is_some());
    }

    #[test]
    fn state_aware_checks() {
        let mut d = sample();
        d[43 + 6] = 0; // ENV2
        let env2 = WeditState::decode(&d).unwrap();
        let lfo4 = WeditState::decode(&sample()).unwrap();
        let mode = WeditItem::EnvLfo(EnvItem::Mode);
        assert!(mode.check_for(2, &env2).is_err(), "ENV2 MODE is 0..1");
        assert!(mode.check_for(1, &env2).is_ok());
        assert!(mode.check_for(2, &lfo4).is_ok(), "LFO 4's MODE range is a record's: the DN2's");
        let pg = WeditItem::Insert(InsertField::PGain);
        assert!(pg.check_for(60, &lfo4).is_ok(), "the sample's insert is TAPE");
        d[57] = 1;
        assert!(pg.check_for(60, &WeditState::decode(&d).unwrap()).is_err());
        assert!(pg.check_for(20, &lfo4).is_err(), "static range still holds");
    }

    #[test]
    fn answers_and_the_push_decode() {
        assert_eq!(SetAck::decode(&[1, 1, 9, 2, 255]), Some(SetAck { ticket: 9, queued: 2, track: 255 }));
        assert_eq!(SetAck::decode(&[1, 0, 9, 2, 255]), None);
        assert_eq!(SetAck::decode(&[1, 1, 9, 2]), None);
        assert_eq!(NoticesAck::decode(&[1, 2, 0x00, 0x3C, 1]), Some(NoticesAck { lease_left_s: 60, on: true }));
        assert_eq!(NoticesAck::decode(&[1, 2, 0, 0, 0]), Some(NoticesAck { lease_left_s: 0, on: false }));
        // the push, as it comes in a frame: u16 seq, 0xDB, 0, ver 1, mask, kit, 16 gens, kit gen = 25 bytes
        let mut raw = vec![0x12, 0x34, 0xDB, 0, 1, 0x80, 0x05, 1];
        raw.extend((0..16).map(|t| 100 + t));
        raw.push(42);
        assert_eq!(raw.len(), 25);
        let mut msg = frame::HEADER.to_vec();
        msg.extend(frame::pack7(&raw));
        msg.push(frame::EOX);
        let r = frame::decode_reply(&msg).unwrap();
        assert_eq!((r.seq, r.cmd, r.status, r.data.len()), (0x1234, 91, 0, PUSH_DATA_LEN));
        let p = Push::from_reply(&r).unwrap();
        assert_eq!((p.seq, p.changed, p.kit_changed, p.kit_gen), (0x1234, 0x8005, true, 42));
        assert_eq!(p.track_gen[0], 100);
        assert_eq!(p.track_gen[15], 115);
        assert_eq!(p.tracks(), vec![0, 2, 15]);
        // not a push: another command, a short body
        assert_eq!(Push::from_reply(&Reply { seq: 1, cmd: 90, status: 0, data: r.data.clone() }), None);
        assert_eq!(Push::decode(1, &r.data[..20]), None);
    }

    #[test]
    fn status_and_reason_have_words() {
        for (b, r) in [(0, Reason::Done), (1, Reason::NoSound), (2, Reason::NotOffered), (9, Reason::RecordNotRead), (10, Reason::Locked), (11, Reason::TableFull), (12, Reason::ListOpen), (13, Reason::Stale), (14, Reason::Dropped), (15, Reason::NotNowErase), (16, Reason::Superseded), (17, Reason::PresetPending), (18, Reason::SetterUnreachable), (77, Reason::Other(77))] {
            assert_eq!(Reason::from_byte(b), r);
            assert_eq!(r.code(), b);
            assert!(!r.text().is_empty());
        }
        assert!(Reason::Done.is_fine() && Reason::Superseded.is_fine() && !Reason::Locked.is_fine());
        assert_eq!((Status::from_byte(0), Status::from_byte(5), Status::from_byte(6), Status::from_byte(3)), (Status::Ok, Status::AskAgain, Status::NotNow, Status::Other(3)));
        assert!(Status::BadArgs.text().contains("19"));
        assert!(supports_wedit(19) && supports_wedit(20) && !supports_wedit(18));
    }
}
