// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! MATRIX EDIT (Wishes 2.0, live command 88; spec `design/matrix-edit-command.md`, the DN2's `csrc/matrix/mxedit.c`):
//! LIST a track's routes, and ADD / DEPTH / MUTE / REMOVE one route. An edit's reply means QUEUED (a ticket); the DN2
//! applies it in its UI pass, and its result (a reason) comes back in the next LIST.
//!
//! ```text
//! request  F0 00 20 3C 7D 01 <pack7( u16 seq, 88, op, args... )> F7
//! reply    cmd 0xD8, a status, then the data below
//! ```

/// The command.
pub const CMD_MXEDIT: u8 = 88;
/// The answers' version byte.
pub const VERSION: u8 = 1;
pub const OP_LIST: u8 = 0;
pub const OP_ADD: u8 = 1;
pub const OP_DEPTH: u8 = 2;
pub const OP_MUTE: u8 = 3;
pub const OP_REMOVE: u8 = 4;
/// LIST's / an edit's track: the DN2's active one.
pub const ACTIVE_TRACK: u8 = 255;
/// An edit's base generation: no check.
pub const NO_GEN_CHECK: u8 = 0xFF;
/// A depth that adds nothing (DEPTH to it removes the route), and the top.
pub const DEPTH_NONE: u16 = 0x4000;
pub const DEPTH_TOP: u16 = 0x7FFE;
/// The sources: 0-2 LFO1-3, 3 ENV1, 4 ENV2 (LFO 4 while ENV2 is OFF).
pub const SOURCES: u8 = 5;
/// LIST's bytes before the routes.
const LIST_HEAD: usize = 27;

/// One route edit.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MxEdit {
    Add { src: u8, dest: u8, depth: u16 },
    Depth { src: u8, dest: u8, depth: u16 },
    Mute { src: u8, dest: u8, on: bool },
    Remove { src: u8, dest: u8 },
}

impl MxEdit {
    fn route(self) -> (u8, u8) {
        match self {
            MxEdit::Add { src, dest, .. } | MxEdit::Depth { src, dest, .. } | MxEdit::Mute { src, dest, .. } | MxEdit::Remove { src, dest } => (src, dest),
        }
    }
}

pub fn list_args(track: u8) -> Result<Vec<u8>, String> {
    check_track(track)?;
    Ok(vec![OP_LIST, track])
}

/// An edit's arguments; refuses what the DN2 would answer status 2.
pub fn edit_args(track: u8, e: MxEdit, base_gen: u8) -> Result<Vec<u8>, String> {
    check_track(track)?;
    let (src, dest) = e.route();
    if src >= SOURCES || dest == 0 {
        return Err(format!("source {src}, destination {dest}: out of range"));
    }
    let mut a = match e {
        MxEdit::Add { depth, .. } => {
            if depth > DEPTH_TOP || depth == DEPTH_NONE {
                return Err(format!("depth {depth:#x}: 0..0x7ffe, not 0x4000 (none)"));
            }
            [vec![OP_ADD, track, src, dest], depth.to_be_bytes().to_vec()].concat()
        }
        MxEdit::Depth { depth, .. } => {
            if depth > DEPTH_TOP {
                return Err(format!("depth {depth:#x}: 0..0x7ffe (0x4000 removes)"));
            }
            [vec![OP_DEPTH, track, src, dest], depth.to_be_bytes().to_vec()].concat()
        }
        MxEdit::Mute { on, .. } => vec![OP_MUTE, track, src, dest, on as u8],
        MxEdit::Remove { .. } => vec![OP_REMOVE, track, src, dest],
    };
    a.push(base_gen);
    Ok(a)
}

fn check_track(track: u8) -> Result<(), String> {
    if track <= 15 || track == ACTIVE_TRACK {
        Ok(())
    } else {
        Err(format!("track {track}: 0..15 or 255"))
    }
}

/// An edit's reply: QUEUED with this ticket (1..255).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Ticket {
    pub op: u8,
    pub ticket: u8,
    pub queued: u8,
    pub track: u8,
}

impl Ticket {
    pub fn decode(d: &[u8]) -> Option<Self> {
        (d.len() >= 5 && d[0] == VERSION).then(|| Ticket { op: d[1], ticket: d[2], queued: d[3], track: d[4] })
    }
}

/// A route as LIST gives it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct MxRoute {
    pub src: u8,
    pub dest: u8,
    pub depth: u16,
    pub muted: bool,
    /// The LFO's first route: its stock DEST and DEP.
    pub first: bool,
    /// Past what the frame lays out: kept, heard by none.
    pub silent: bool,
}

pub const FLAG_LFO4: u8 = 0x01;
pub const FLAG_NOT_EDITABLE: u8 = 0x02;
pub const FLAG_NOT_READ: u8 = 0x04;
pub const FLAG_LOCKED: u8 = 0x08;
pub const FLAG_POPUP: u8 = 0x10;

/// LIST's answer: one track's live routes.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MxList {
    pub track: u8,
    pub gen: u8,
    pub flags: u8,
    pub queued: u8,
    pub pool: u8,
    pub lfo: u8,
    pub env1: u8,
    pub env2: u8,
    /// (ticket, reason), newest first; ticket 0: none.
    pub results: [(u8, u8); 8],
    /// First routes, then the record's order.
    pub routes: Vec<MxRoute>,
}

impl MxList {
    pub fn decode(d: &[u8]) -> Option<Self> {
        if d.len() < LIST_HEAD || d[0] != VERSION || d.len() != LIST_HEAD + 4 * d[26] as usize {
            return None;
        }
        let routes = d[LIST_HEAD..]
            .chunks_exact(4)
            .map(|c| MxRoute { src: c[0] & 0x1F, dest: c[1], depth: u16::from_be_bytes([c[2], c[3]]), muted: c[0] & 0x80 != 0, first: c[0] & 0x40 != 0, silent: c[0] & 0x20 != 0 })
            .collect();
        let results = std::array::from_fn(|k| (d[10 + 2 * k], d[11 + 2 * k]));
        Some(MxList { track: d[2], gen: d[3], flags: d[4], queued: d[5], pool: d[6], lfo: d[7], env1: d[8], env2: d[9], results, routes })
    }

    pub fn has(&self, flag: u8) -> bool {
        self.flags & flag != 0
    }

    /// The reason of `ticket`, once the DN2 has applied it.
    pub fn reason(&self, ticket: u8) -> Option<u8> {
        self.results.iter().find(|(t, _)| *t == ticket && *t != 0).map(|(_, r)| *r)
    }

    /// Routes can be edited now (not a MIDI track, read, not locked, no DN2 popup open on it).
    pub fn editable(&self) -> bool {
        self.flags & (FLAG_NOT_EDITABLE | FLAG_NOT_READ | FLAG_LOCKED | FLAG_POPUP) == 0
    }
}

/// A status in words (0 ok, 2 bad args, 5 ask again, 6 not now).
pub fn status_text(s: u8) -> String {
    match s {
        0 => "ok".into(),
        2 => "MATRIX EDIT: bad arguments".into(),
        5 => "MATRIX EDIT: busy, asked again".into(),
        6 => "MATRIX EDIT: not now (ERASE MOD DATA)".into(),
        n => format!("MATRIX EDIT: status {n}"),
    }
}

/// An applied edit's reason in words.
pub fn reason_text(r: u8) -> &'static str {
    match r {
        0 => "done",
        1 => "a MIDI track (or no sound)",
        2 => "destination not offered to this source",
        3 => "an LFO control: only as that LFO's DEST, and it is in use",
        4 => "ENV2 / LFO 4 into its own knobs",
        5 => "full (LFO pool 11, 8 heard, 4 per envelope, 16 in the record)",
        6 => "the route is there already",
        7 => "no such route",
        8 => "a first route into an LFO control cannot be muted",
        9 => "the record is not read yet",
        10 => "the record is locked",
        11 => "the record or the table is full",
        12 => "a DN2 popup is open on that track",
        13 => "changed meanwhile (stale generation)",
        14 => "dropped: the kit changed",
        15 => "not now (ERASE MOD DATA)",
        _ => "unknown reason",
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_requests_are_the_specs_bytes() {
        assert_eq!(list_args(255).unwrap(), [0, 255]);
        assert_eq!(edit_args(3, MxEdit::Add { src: 0, dest: 40, depth: 0x5000 }, 7).unwrap(), [1, 3, 0, 40, 0x50, 0x00, 7]);
        assert_eq!(edit_args(3, MxEdit::Depth { src: 4, dest: 40, depth: DEPTH_NONE }, 0xFF).unwrap(), [2, 3, 4, 40, 0x40, 0, 0xFF]);
        assert_eq!(edit_args(3, MxEdit::Mute { src: 1, dest: 40, on: true }, 2).unwrap(), [3, 3, 1, 40, 1, 2]);
        assert_eq!(edit_args(3, MxEdit::Remove { src: 1, dest: 40 }, 2).unwrap(), [4, 3, 1, 40, 2]);
    }

    #[test]
    fn what_the_dn2_refuses_is_not_sent() {
        assert!(list_args(16).is_err());
        assert!(edit_args(0, MxEdit::Add { src: 5, dest: 40, depth: 0x5000 }, 0xFF).is_err());
        assert!(edit_args(0, MxEdit::Add { src: 0, dest: 40, depth: DEPTH_NONE }, 0xFF).is_err());
        assert!(edit_args(0, MxEdit::Depth { src: 0, dest: 40, depth: 0x7FFF }, 0xFF).is_err());
        assert!(edit_args(0, MxEdit::Remove { src: 0, dest: 0 }, 0xFF).is_err());
    }

    #[test]
    fn a_list_answer_decodes() {
        let mut d = vec![1, 0, 3, 9, FLAG_LFO4, 0, 2, 2, 0, 1];
        d.extend([5, 0, 4, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
        d.push(2);
        d.extend([0x40, 30, 0x48, 0x00, 0x84, 0xE1, 0x30, 0x00]);
        let l = MxList::decode(&d).unwrap();
        assert_eq!((l.track, l.gen, l.pool), (3, 9, 2));
        assert!(l.has(FLAG_LFO4) && l.editable());
        assert_eq!(l.reason(5), Some(0));
        assert_eq!(l.reason(4), Some(6));
        assert_eq!(l.reason(9), None);
        assert_eq!(l.routes[0], MxRoute { src: 0, dest: 30, depth: 0x4800, muted: false, first: true, silent: false });
        assert_eq!(l.routes[1], MxRoute { src: 4, dest: 0xE1, depth: 0x3000, muted: true, first: false, silent: false });
        d.pop();
        assert!(MxList::decode(&d).is_none());
    }

    #[test]
    fn a_ticket_decodes() {
        assert_eq!(Ticket::decode(&[1, 1, 17, 1, 3]), Some(Ticket { op: 1, ticket: 17, queued: 1, track: 3 }));
        assert_eq!(Ticket::decode(&[2, 1, 17, 1, 3]), None);
    }
}
