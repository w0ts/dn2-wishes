// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Which machines the DN2 holds in its lamps (dn2-wishes 2.0 reads them at power-on): LAMPS STATUS (84) op 0, the count,
//! and op 3, each lamp's genies (docs/design/dsp-load/plugins.md 3.4), and op 4, the wide machines (3.5: a lamp's own
//! machine, named by its owner and number; its type is a runtime slot 64..95 that may change at the next power-on).
//! Read-only, sent as [`RecallRequest`]s.

use crate::frame::Reply;
use crate::link::{Error, Seq};
use crate::recall::{RecallRequest, RecallWire};

pub const CMD_LAMPS: u8 = 84;
const FORMAT: u8 = 1;
const HEAD: usize = 4;
const RECORD: usize = 18;
/// A record's kinds: a machine, and a machine with a record map of its own (RIFT's); 1 is an insert, 0 a filter.
const MACHINES: [u8; 2] = [2, 3];
/// A record of an insert effect: the FX swaps and the send FX of the same name run it too.
const EFFECT: u8 = 1;
/// A record's state: the DN2 took it.
const IN: u8 = 0;
/// A record's place in the DSP's memory now: wanted, but it does not fit (the DN2 said POOL FULL).
const REFUSED: u8 = 3;
/// The records one firmware can hold: the end of any asking.
const GENIES_MAX: usize = 128;

/// What the lamps hold, and what of it the DSP has no room for at the moment.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct Lamps {
    /// The machine types, in the lamps' order.
    pub machines: Vec<u8>,
    /// Machine types a track uses that do not fit: that track is silent.
    pub full_machines: Vec<u8>,
    /// Effect types (command 90's INSERT numbers) in use that do not fit: the sound passes them unchanged.
    pub full_effects: Vec<u8>,
    /// The wide machines this power-on (op 4): a firmware without op 4 leaves it empty.
    pub wide: Vec<Wide>,
}

/// A wide machine: its slot this power-on, and what names it for good (owner, machine).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wide {
    /// The runtime type, 64..95 (what a sound record and the preset list carry this power-on).
    pub ty: u8,
    /// The lamp's owner (dn2-wishes `registry/lamps.txt`, 0x2000..0x3F7F).
    pub owner: u16,
    pub machine: u16,
    pub name: String,
}

/// Wishes' own owners (`registry/lamps.txt`, read 2026-12-20): its engines, De-Pattern's FM+, the MD machines, the
/// inserts and the FX. Any other owner's machine is a third-party lamp, shown as OTHER (the User via wishes,
/// 2026-12-20); the test owner 0x3F7F counts as OTHER.
pub const WISHES_OWNERS: [u16; 5] = [0x2000, 0x2001, 0x2002, 0x2003, 0x2004];

impl Wide {
    pub fn is_wishes(&self) -> bool {
        WISHES_OWNERS.contains(&self.owner)
    }

    /// The MACHINE SEL group its owner puts it in: the registry's names, as the app's columns already call them
    /// (0x2001 dn2mk2 = De-Pattern's FM+, 0x2002 md = the Machinedrum machines); `None` = a third-party lamp (OTHER).
    pub fn group(&self) -> Option<&'static str> {
        match self.owner {
            0x2001 => Some("DN2MK2"),
            0x2002 => Some("MD+MNM"),
            o if WISHES_OWNERS.contains(&o) => Some("WISHES"),
            _ => None,
        }
    }
}

/// A record of op 4: type, 0, owner and machine as little-endian u16 (lamps.c wide_reply, dnfw.waverider.lamp `<BBHH8s`;
/// measured on the DN2 2026-12-21), the name (8, zeros after).
const WIDE_RECORD: usize = 14;
/// Wide slots at most (64..95).
const WIDE_MAX: usize = 32;

/// One page of op 4: (how many are in, this page's machines).
fn wide_page(d: &[u8]) -> Option<(usize, Vec<Wide>)> {
    let &[FORMAT, all, _, m, ..] = d else { return None };
    let records = d.get(HEAD..HEAD + WIDE_RECORD * m as usize)?;
    let got = records
        .chunks_exact(WIDE_RECORD)
        .map(|r| {
            let name = r[6..14].iter().take_while(|b| **b != 0).map(|b| if b.is_ascii_graphic() || *b == b' ' { *b as char } else { '?' }).collect::<String>();
            Wide { ty: r[0], owner: u16::from_le_bytes([r[2], r[3]]), machine: u16::from_le_bytes([r[4], r[5]]), name: name.trim().to_string() }
        })
        .collect();
    Some((all as usize, got))
}

/// Op 4, every page; an older firmware (status not 0, or no answer) gives none.
fn read_wide<W: RecallWire>(w: &mut W, seq: &mut Seq) -> Result<Vec<Wide>, Error> {
    let mut out = Vec::new();
    while out.len() < WIDE_MAX {
        let Some(r) = w.exchange_recall(&RecallRequest::lamp_wide(seq.next(), out.len() as u8))?.filter(|r| r.status == 0) else { break };
        let Some((all, page)) = wide_page(&r.data) else { break };
        if page.is_empty() {
            break;
        }
        out.extend(page);
        if out.len() >= all {
            break;
        }
    }
    Ok(out)
}

/// One page of op 3: (how many genies the lamp has, what this page's records say, their number).
fn page(d: &[u8]) -> Option<(usize, Lamps, usize)> {
    let &[FORMAT, all, _, n, ..] = d else { return None };
    let records = d.get(HEAD..HEAD + RECORD * n as usize)?;
    let types = |want: &dyn Fn(&[u8]) -> bool| records.chunks_exact(RECORD).filter(|r| want(r)).map(|r| r[5]).collect();
    let got = Lamps {
        machines: types(&|r| MACHINES.contains(&r[1]) && r[2] == IN),
        full_machines: types(&|r| MACHINES.contains(&r[1]) && r[4] == REFUSED),
        full_effects: types(&|r| r[1] == EFFECT && r[4] == REFUSED),
        wide: Vec::new(),
    };
    Some((all as usize, got, n as usize))
}

/// What the DN2's lamps gave it; `None` = a firmware without lamps, or no clear answer.
pub fn read<W: RecallWire>(w: &mut W, seq: &mut Seq) -> Result<Option<Lamps>, Error> {
    let ok = |r: Option<Reply>| r.filter(|r| r.status == 0);
    let Some(sum) = ok(w.exchange_recall(&RecallRequest::lamps(seq.next()))?) else { return Ok(None) };
    let Some(&lamps) = sum.data.get(8) else { return Ok(None) };
    let mut got = Lamps::default();
    for lamp in 0..lamps {
        let mut from = 0;
        loop {
            let Some(r) = ok(w.exchange_recall(&RecallRequest::lamp_genies(seq.next(), lamp, from as u8))?) else { return Ok(None) };
            let Some((all, page, n)) = page(&r.data) else { return Ok(None) };
            got.machines.extend(page.machines);
            got.full_machines.extend(page.full_machines);
            got.full_effects.extend(page.full_effects);
            from += n;
            if n == 0 || from >= all.min(GENIES_MAX) {
                break;
            }
        }
    }
    got.wide = read_wide(w, seq)?;
    Ok(Some(got))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Lamps as lists of (kind, state, type).
    struct Fake(Vec<Vec<(u8, u8, u8)>>, u8);
    impl RecallWire for Fake {
        fn exchange_recall(&mut self, req: &RecallRequest) -> Result<Option<Reply>, Error> {
            let body = crate::frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            let data = match body[3..] {
                [0] => [&[0; 8][..], &[self.0.len() as u8, 45]].concat(),
                [3, lamp, from] => {
                    let l = &self.0[lamp as usize];
                    let part: Vec<_> = l.iter().skip(from as usize).take(8).collect();
                    let mut d = vec![1, l.len() as u8, from, part.len() as u8];
                    for (kind, state, ty) in part {
                        // state 8: in, but refused by the pool
                        let (state, pool) = if *state == 8 { (0, 3) } else { (*state, 0) };
                        d.extend([0, *kind, state, 0, pool, *ty]);
                        d.extend([b'X'; 12]);
                    }
                    d
                }
                [4, from] => {
                    let all = [(64u8, 0x2000u16, 3u16, &b"SOPHIE"[..]), (65, 0x2105, 0, b"PD"), (66, 0x3F7F, 1, b"TESTMACH")];
                    let part: Vec<_> = if self.0.is_empty() { vec![] } else { all.iter().skip(from as usize).take(2).collect() };
                    let mut d = vec![1, if self.0.is_empty() { 0 } else { 3 }, from, part.len() as u8];
                    for (ty, owner, m, name) in part {
                        d.extend([*ty, 0]);
                        d.extend(owner.to_le_bytes());
                        d.extend(m.to_le_bytes());
                        let mut n = name.to_vec();
                        n.resize(8, 0);
                        d.extend(n);
                    }
                    d
                }
                _ => panic!("{body:?}"),
            };
            let seq = u16::from_be_bytes([body[0], body[1]]);
            Ok((self.1 != 9).then_some(Reply { seq, cmd: body[2], status: self.1, data }))
        }
    }

    #[test]
    fn every_page_is_asked_for_and_only_machines_that_are_in_count() {
        let many: Vec<(u8, u8, u8)> = (0..11).map(|k| (1, 0, k)).chain([(2, 0, 57), (2, 1, 55), (2, 2, 54)]).collect();
        let mut f = Fake(vec![vec![(3, 0, 36), (3, 0, 47), (0, 0, 7)], many, vec![]], 0);
        assert_eq!(read(&mut f, &mut Seq::new()).unwrap(), Some(Lamps { machines: vec![36, 47, 57], wide: wide3(), ..Lamps::default() }));
    }

    #[test]
    fn what_the_pool_refused_is_told_apart_by_kind() {
        let mut f = Fake(vec![vec![(3, 8, 36), (3, 0, 47)], vec![(1, 8, 7), (1, 0, 2), (0, 8, 5)]], 0);
        let want = Lamps { machines: vec![36, 47], full_machines: vec![36], full_effects: vec![7], wide: wide3() };
        assert_eq!(read(&mut f, &mut Seq::new()).unwrap(), Some(want));
    }

    fn wide3() -> Vec<Wide> {
        vec![
            Wide { ty: 64, owner: 0x2000, machine: 3, name: "SOPHIE".into() },
            Wide { ty: 65, owner: 0x2105, machine: 0, name: "PD".into() },
            Wide { ty: 66, owner: 0x3F7F, machine: 1, name: "TESTMACH".into() },
        ]
    }

    #[test]
    fn wide_machines_are_read_page_by_page_and_wishes_owners_told_apart() {
        let mut f = Fake(vec![vec![]], 0);
        let got = read(&mut f, &mut Seq::new()).unwrap().unwrap();
        assert_eq!(got.wide, wide3());
        assert_eq!(got.wide.iter().map(Wide::is_wishes).collect::<Vec<_>>(), [true, false, false]);
    }

    #[test]
    fn op_4_as_the_dn2_answered_it() {
        // LAMPS STATUS op 4 from 0, captured from the DN2 on 2026-12-21 (Wishes 2.0 batch3, digikit + terrain lamps); dn2lamps
        // status read the same as owner 0x3f7f, machines 400..404
        let hex = "0105000540007f3f9001504400000000000041007f3f9101414e414c4f47000042007f3f9201424400000000000043007f3f9301504c55434b00000044007f3f9401544552524e000000";
        let d: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap()).collect();
        let (all, got) = wide_page(&d).unwrap();
        assert_eq!(all, 5);
        let want = [(64u8, 400u16, "PD"), (65, 401, "ANALOG"), (66, 402, "BD"), (67, 403, "PLUCK"), (68, 404, "TERRN")];
        assert_eq!(got, want.map(|(ty, machine, name)| Wide { ty, owner: 0x3F7F, machine, name: name.into() }));
    }

    #[test]
    fn a_firmware_without_lamps_says_nothing() {
        for status in [2, 9] {
            assert_eq!(read(&mut Fake(vec![], status), &mut Seq::new()).unwrap(), None);
        }
        assert_eq!(page(&[1, 3, 0, 2, 0, 0]), None, "cut short");
        assert_eq!(page(&[2, 0, 0, 0]), None, "another format");
    }
}
