// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Is this the same project? Two questions with two answers (dn2-wishes docs/design/system/recall-records.md):
//!
//! - [`follows`]: what the DN2 holds after a recall, against what was sent. Wishes gives a sound without a record one at
//!   the next save, so some fields may differ: allowed field by field, never by a count of bytes.
//! - [`holds`]: does the DN2 hold this project already, so that nothing has to be sent? Strict: an edit is never missed;
//!   a needless load is the worse case.

use crate::recall::{Project, Trailers, TRAILER_MAGIC};
use std::ops::Range;

/// Drawn anew at each LOAD, NEW and recall.
const PROJECT_ID: Range<usize> = 24..28;
/// Our firmware's mark, only in an image straight from a GET.
const SETTINGS: usize = 12_836_864;
const MARK: Range<usize> = SETTINGS + 558..SETTINGS + 574;
/// Stamped anew by stock 1.12 at each LOAD (8 + 2 bytes, different each time; measured 2026-12-21 on a stock DN2: copies
/// without a load hold the same bytes, a load of the same project changes them). Not the user's data.
const LOAD_STAMP: [Range<usize>; 2] = [SETTINGS + 546..SETTINGS + 554, SETTINGS + 556..SETTINGS + 558];

fn load_stamp(at: usize) -> bool {
    LOAD_STAMP.iter().any(|r| r.contains(&at))
}
/// The project's tempo, BPM x 120. A host that drives the DN2 leaves its own here (measured 2026-12-18).
const TEMPO: Range<usize> = SETTINGS + 4..SETTINGS + 6;
const KITS: usize = 11_403_776;
const KIT_LEN: usize = 10_752;
const KIT_COUNT: usize = 129;
/// A word that stock's loader does not read and its saver fills from another place.
const KIT_WORD: Range<usize> = 5_808..5_810;
const KIT_SOUNDS: usize = 60;
const KIT_SOUND_COUNT: usize = 16;
const POOL: usize = 12_790_788;
const POOL_COUNT: usize = 128;
const SOUND_LEN: usize = 359;
/// The words of a sound that hold the link to its record.
const LINK: [usize; 7] = [36, 44, 52, 60, 68, 76, 84];
const LINK_KIND: [u8; 2] = [0x57, 0x01];
const PATTERNS: usize = 512;
const PATTERN_LEN: usize = 89_088;
const PATTERN_COUNT: usize = 128;
/// The lock records of a stored pattern: parameter, track, then a word for each of 128 steps.
const LOCKS: usize = 68_148;
const LOCK_LEN: usize = 258;
const LOCK_COUNT: usize = 80;
const UNUSED: [u8; 2] = [0xff, 0xff];
/// A pattern's link to its record stands in one piece in the body of an unused lock record, from `'W'` on.
const LOCK_LINK: Range<usize> = 2..16;
const LOCK_LINK_KIND: u8 = 0x57;

/// The sound that holds image byte `at`, if any: where it starts.
fn sound_at(at: usize) -> Option<usize> {
    let in_row = |base: usize, count: usize| {
        let n = at.checked_sub(base)? / SOUND_LEN;
        (n < count).then_some(base + n * SOUND_LEN)
    };
    if at >= POOL {
        return in_row(POOL, POOL_COUNT);
    }
    let kit = at.checked_sub(KITS)? / KIT_LEN;
    (kit < KIT_COUNT).then(|| in_row(KITS + kit * KIT_LEN + KIT_SOUNDS, KIT_SOUND_COUNT))?
}

/// Where image byte `at` sits, decoded as far as the maps know: for a list of what differs after a recall
/// (`dn2app --recall-diff`). Kit 0 is the working kit (the one the DN2 plays), kits 1..=128 the stored ones.
pub fn describe_image(at: usize) -> String {
    let what = if PROJECT_ID.contains(&at) {
        "project id (drawn anew at each load; not compared)".to_string()
    } else if MARK.contains(&at) {
        "our firmware's mark (not compared)".to_string()
    } else if load_stamp(at) {
        "stock's load stamp (drawn anew at each load; not compared)".to_string()
    } else if TEMPO.contains(&at) {
        "project tempo (a host may drive it)".to_string()
    } else if (PATTERNS..PATTERNS + PATTERN_COUNT * PATTERN_LEN).contains(&at) {
        let (n, p) = ((at - PATTERNS) / PATTERN_LEN, (at - PATTERNS) % PATTERN_LEN);
        match p.checked_sub(LOCKS).filter(|l| l / LOCK_LEN < LOCK_COUNT) {
            Some(l) => format!("pattern {} lock record {} byte {}", n + 1, l / LOCK_LEN, l % LOCK_LEN),
            None => format!("pattern {} byte {p}", n + 1),
        }
    } else if let Some(s) = sound_at(at) {
        let field = crate::layout::describe_cell(at - s);
        if s >= POOL {
            format!("pool sound {} byte {} ({field})", (s - POOL) / SOUND_LEN + 1, at - s)
        } else {
            let (kit, t) = ((s - KITS) / KIT_LEN, (s - KITS) % KIT_LEN / SOUND_LEN);
            format!("kit {kit} track {} sound byte {} ({field})", t + 1, at - s)
        }
    } else if (KITS..KITS + KIT_COUNT * KIT_LEN).contains(&at) {
        let (kit, k) = ((at - KITS) / KIT_LEN, (at - KITS) % KIT_LEN);
        let note = if KIT_WORD.contains(&k) { " (stock's loader skips it; not compared)" } else { "" };
        format!("kit {kit} byte {k}{note}")
    } else if (SETTINGS..).contains(&at) {
        format!("settings byte {}", at - SETTINGS)
    } else {
        "project header".to_string()
    };
    format!("0x{at:x}: {what}")
}

fn never_compared(at: usize) -> bool {
    let kit_word = (KITS..KITS + KIT_COUNT * KIT_LEN).contains(&at) && KIT_WORD.contains(&((at - KITS) % KIT_LEN));
    kit_word || PROJECT_ID.contains(&at) || MARK.contains(&at) || load_stamp(at)
}

/// What an unused lock record still holds of a lock it once had. Stock writes nothing but the record's head there and its
/// loader skips the record, so a pattern loaded over a fuller one keeps that one's values (measured 2026-12-19: 2.2 MB in
/// a project). A pattern's link in there counts.
fn left_over(now: &[u8], other: &[u8], at: usize) -> bool {
    let Some(p) = at.checked_sub(PATTERNS).filter(|p| p / PATTERN_LEN < PATTERN_COUNT) else { return false };
    let Some(l) = (p % PATTERN_LEN).checked_sub(LOCKS).filter(|l| l / LOCK_LEN < LOCK_COUNT) else { return false };
    let record = at - l % LOCK_LEN;
    let unused = |i: &[u8]| i.get(record..record + 2) == Some(&UNUSED[..]);
    let link = |i: &[u8]| i.get(record + LOCK_LINK.start) == Some(&LOCK_LINK_KIND);
    unused(now) && unused(other) && !(LOCK_LINK.contains(&(at - record)) && (link(now) || link(other)))
}

/// A link that the DN2 gave to a sound that had none.
fn new_link(now: &[u8], sent: &[u8], at: usize) -> bool {
    sound_at(at).is_some_and(|s| {
        LINK.iter().any(|w| (s + w..s + w + 2).contains(&at))
            && LINK.iter().all(|w| sent[s + w..s + w + 2] == [0, 0])
            && now[s + LINK[0]..s + LINK[0] + 2] == LINK_KIND
    })
}

fn image_difference(now: &[u8], other: &[u8], links_may_come: bool) -> Option<String> {
    let at: Vec<usize> = (0..now.len().max(other.len()))
        .filter(|&i| now.get(i) != other.get(i) && !never_compared(i) && !left_over(now, other, i))
        .filter(|&i| !(links_may_come && new_link(now, other, i)))
        .collect();
    Some(format!("{} image bytes differ (0x{:x}..=0x{:x})", at.len(), at.first()?, at.last()?))
}

/// The trailer of Wishes and other Multitone firmwares, as far as a comparison needs it.
#[derive(Debug, PartialEq)]
struct Mtrl<'a> {
    /// Each record with its head, from section 1.
    records: Vec<&'a [u8]>,
    /// Wishes' own section: tag and data of each part.
    parts: Vec<(u16, &'a [u8])>,
    /// Other firmwares' sections.
    others: Vec<(u16, &'a [u8])>,
}

const HEAD: usize = 20;
const KERNEL: u16 = 1;
const WISHES: u16 = 3;
/// The sample list and its folders: a slot's address is this DN2's own, and a missing sample leaves its slot as it is.
/// The DN2 counts those itself (command 90 op 3).
const SAMPLE_PARTS: [u16; 2] = [5, SAMPLES];
const SAMPLES: u16 = 6;

/// One used slot of the sample list, without what is this DN2's own (address, folder index).
#[derive(Debug, PartialEq)]
struct Slot<'a> {
    number: u16,
    /// Frame count, rate and format word.
    sound: &'a [u8],
    /// The loader's sum of the frames, 0 = not known.
    sum: usize,
    /// Start, end and loop of each slice.
    slices: &'a [u8],
}

fn slots(part: &[u8]) -> Option<Vec<Slot<'_>>> {
    let mut r = Reader(part);
    let mut out = Vec::new();
    while !r.0.is_empty() {
        let number = r.u16()?;
        let slices = r.take(2)?[0] as usize;
        r.take(4)?; // the address
        let (sound, sum) = (r.take(12)?, r.u32()?);
        r.take(4 + 8 + 36)?; // the library's sum, the names
        out.push(Slot { number, sound, sum, slices: r.take(12 * slices)? });
    }
    Some(out)
}

impl Slot<'_> {
    fn plays_as(&self, sent: &Slot) -> bool {
        let sums = self.sum == sent.sum || self.sum == 0 || sent.sum == 0;
        self.number == sent.number && self.sound == sent.sound && self.slices == sent.slices && sums
    }
}

struct Reader<'a>(&'a [u8]);

impl<'a> Reader<'a> {
    fn take(&mut self, n: usize) -> Option<&'a [u8]> {
        let (a, b) = self.0.split_at_checked(n)?;
        self.0 = b;
        Some(a)
    }
    fn u16(&mut self) -> Option<u16> {
        self.take(2).map(|b| u16::from_be_bytes([b[0], b[1]]))
    }
    fn u32(&mut self) -> Option<usize> {
        self.take(4).map(|b| u32::from_be_bytes([b[0], b[1], b[2], b[3]]) as usize)
    }
}

fn records(section: &[u8]) -> Option<Vec<&[u8]>> {
    let mut r = Reader(section);
    let stamp = r.u16()? as usize; // who made the project: the firmware that sends writes its own
    r.take(stamp)?;
    let out = (0..r.u16()?)
        .map(|_| {
            let len = u16::from_be_bytes([*r.0.get(2)?, *r.0.get(3)?]) as usize;
            r.take(12 + len)
        })
        .collect::<Option<Vec<_>>>()?;
    r.0.is_empty().then_some(out)
}

fn parts(section: &[u8]) -> Option<Vec<(u16, &[u8])>> {
    let mut r = Reader(section);
    let mut out = Vec::new();
    while !r.0.is_empty() {
        let (tag, len) = (r.u16()?, r.u32()?);
        out.push((tag, r.take(len)?));
    }
    Some(out)
}

impl<'a> Mtrl<'a> {
    /// `data` = the content of the skippable frame. `None` = another form: compared byte by byte.
    fn parse(data: &'a [u8]) -> Option<Mtrl<'a>> {
        if data.get(..6)? != b"MTRL\x01\x00" {
            return None;
        }
        let count = u16::from_be_bytes([*data.get(6)?, *data.get(7)?]);
        let mut r = Reader(data.get(HEAD..)?);
        let mut m = Mtrl { records: Vec::new(), parts: Vec::new(), others: Vec::new() };
        for _ in 0..count {
            let (number, _flags, len) = (r.u16()?, r.u16()?, r.u32()?);
            let section = r.take(len)?;
            match number {
                KERNEL => m.records = records(section)?,
                WISHES => m.parts = parts(section)?,
                n => m.others.push((n, section)),
            }
        }
        r.0.is_empty().then_some(m)
    }

    /// Everything of `sent` is in `self`. Records may have been added (sounds that had none).
    fn difference(&self, sent: &Mtrl, samples_too: bool) -> Option<String> {
        let lost = sent.records.iter().filter(|r| !self.records.contains(r)).count();
        let counted = |tag: u16| samples_too || !SAMPLE_PARTS.contains(&tag);
        let tags: Vec<u16> = sent.parts.iter().filter(|p| counted(p.0) && !self.parts.contains(p)).map(|p| p.0).collect();
        match (lost, tags.is_empty(), self.others == sent.others) {
            (0, true, true) => None,
            (n, _, others) => Some(format!("{n} records lost, parts {tags:?} differ, other firmwares' data {}", if others { "equal" } else { "differs" })),
        }
    }
}

fn trailer_difference(now: &Project, other: &Project, strict: bool) -> Option<String> {
    let (a, b) = (now.trailers(), other.trailers());
    if a == b || (b.is_empty() && !strict) {
        return None; // nothing was sent beside the image
    }
    let ours = |t: &[(u32, &[u8])]| t.len() == 1 && t[0].0 == TRAILER_MAGIC;
    if ours(&a) && ours(&b) {
        if let (Some(a), Some(b)) = (Mtrl::parse(a[0].1), Mtrl::parse(b[0].1)) {
            return a.difference(&b, strict);
        }
    }
    Some("what is behind the image differs".into())
}

fn both(image: Option<String>, trailer: Option<String>) -> Option<String> {
    let all: Vec<String> = [image, trailer].into_iter().flatten().collect();
    (!all.is_empty()).then(|| all.join("; "))
}

/// After a recall: what is not as it was sent, or `None`.
pub fn follows(now: &Project, sent: &Project, trailers: Trailers) -> Option<String> {
    let t = if trailers == Trailers::Keep { trailer_difference(now, sent, false) } else { None };
    both(image_difference(now.image(), sent.image(), true), t)
}

/// After a recall for which the DN2 counted no missing sample: the sent slots that hold something else now.
pub fn wrong_samples(now: &Project, sent: &Project) -> Option<String> {
    let list = |p: &Project| -> Option<Vec<u8>> {
        let t = p.trailers();
        let m = Mtrl::parse(t.iter().find(|t| t.0 == TRAILER_MAGIC)?.1)?;
        m.parts.iter().find(|p| p.0 == SAMPLES).map(|p| p.1.to_vec())
    };
    let sent = list(sent)?;
    let now = list(now).unwrap_or_default();
    let (Some(sent), Some(now)) = (slots(&sent), slots(&now)) else { return Some("the sample list cannot be read".into()) };
    let name = |n: u16| format!("{}{}", char::from(b'A' + (n >> 7).min(25) as u8), (n & 127) + 1);
    let wrong: Vec<String> = sent.iter().filter(|s| !now.iter().any(|n| n.plays_as(s))).map(|s| name(s.number)).collect();
    (!wrong.is_empty()).then(|| format!("sample slots that hold something else: {}", wrong.join(", ")))
}

/// Does the DN2, which just sent `now`, hold `target` already? `host_tempo`: a host drives the DN2's tempo, so the
/// project's own does not count (else every reopened song would be loaded again, and lose its slot on the DN2).
pub fn holds(now: &Project, target: &Project, trailers: Trailers, host_tempo: bool) -> bool {
    let same = |a: &[u8], b: &[u8]| image_difference(a, b, false).is_none();
    let image = if host_tempo && now.image().len() == target.image().len() {
        let mut with_its_tempo = now.image().to_vec();
        with_its_tempo[TEMPO].copy_from_slice(&target.image()[TEMPO]);
        same(&with_its_tempo, target.image())
    } else {
        same(now.image(), target.image())
    };
    image
        && (trailers == Trailers::Cut || trailer_difference(now, target, true).is_none())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn image_offsets_are_decoded() {
        // the 5 bytes that differed after the LOAD through Elektron's Engine on 2026-12-21
        assert_eq!(describe_image(0xae029a), "0xae029a: kit 0 track 1 sound byte 94 (machine slot 25)");
        assert_eq!(describe_image(0xae029e), "0xae029e: kit 0 track 1 sound byte 98 (machine slot 27)");
        assert_eq!(describe_image(25), "0x19: project id (drawn anew at each load; not compared)");
        assert!(describe_image(PATTERNS + PATTERN_LEN + LOCKS + LOCK_LEN + 3).ends_with("pattern 2 lock record 1 byte 3"));
        assert!(describe_image(POOL + SOUND_LEN + 244).contains("pool sound 2 byte 244 (machine type)"));
        assert!(describe_image(KITS + KIT_LEN + KIT_WORD.start).contains("kit 1 byte 5808 (stock's loader skips it"));
        assert!(describe_image(SETTINGS + 4).contains("project tempo"));
    }
    use crate::recall::tests::GET;

    fn project(change: impl Fn(&mut [u8]), trailer: Option<&[u8]>) -> Project {
        let mut image = Project::from_wire(GET).unwrap().image().to_vec();
        // every sound of kit 3 and the pool's last one without a link, as in a project nobody saved
        for s in (0..16).map(|t| KITS + 3 * KIT_LEN + KIT_SOUNDS + t * SOUND_LEN).chain([POOL + 127 * SOUND_LEN]) {
            LINK.iter().for_each(|w| image[s + w..s + w + 2].fill(0));
        }
        change(&mut image);
        let mut inner = Project::from_image(&image).unwrap().inner().to_vec();
        if let Some(t) = trailer {
            inner.extend([&TRAILER_MAGIC.to_le_bytes()[..], &(t.len() as u32).to_le_bytes(), t].concat());
        }
        Project::from_inner(inner).unwrap()
    }

    const SOUND: usize = KITS + 3 * KIT_LEN + KIT_SOUNDS + 5 * SOUND_LEN;

    fn link(image: &mut [u8], sound: usize, first: [u8; 2]) {
        image[sound + 36..sound + 38].copy_from_slice(&first);
        image[sound + 44..sound + 46].copy_from_slice(&[0xbb, 0xae]);
        image[sound + 84..sound + 86].copy_from_slice(&[0xe1, 0x96]);
    }

    #[test]
    fn only_the_named_fields_may_change_after_a_recall() {
        let sent = project(|_| (), None);
        let after = |f: &dyn Fn(&mut [u8])| follows(&project(f, None), &sent, Trailers::Cut);
        assert_eq!(after(&|i| i[24..28].fill(9)), None, "the id");
        assert_eq!(after(&|i| i[KITS + 128 * KIT_LEN + 5_808] ^= 0x40), None, "the word nobody reads");
        assert_eq!(after(&|i| i[MARK].fill(1)), None, "the mark");
        assert_eq!(after(&|i| LOAD_STAMP.iter().for_each(|r| i[r.clone()].fill(3))), None, "stock's load stamp");
        assert_eq!(after(&|i| link(i, SOUND, LINK_KIND)), None, "a sound got its record");
        assert_eq!(after(&|i| link(i, POOL + 127 * SOUND_LEN, LINK_KIND)), None, "a pool sound too");
        assert!(after(&|i| link(i, SOUND, [0x57, 0x02])).is_some(), "not a link");
        assert!(after(&|i| i[SOUND + 38] ^= 1).is_some(), "a byte between the link's words");
        for at in [23, 28, KITS + 5_807, KITS + 5_810, SETTINGS + 545, SETTINGS + 554, SETTINGS + 555, MARK.end] {
            assert!(after(&|i| i[at] ^= 1).unwrap().starts_with("1 image bytes differ"), "{at:#x}");
        }
    }

    #[test]
    fn what_an_unused_lock_record_still_holds_does_not_count() {
        let lock = |pattern: usize, n: usize| PATTERNS + pattern * PATTERN_LEN + LOCKS + n * LOCK_LEN;
        let with = |at: usize, bytes: &'static [u8]| project(move |i| i[at..at + bytes.len()].copy_from_slice(bytes), None);
        let empty = |at: usize| {
            project(move |i| { i[at..at + 2].fill(0xff); i[at + 2..at + LOCK_LEN].fill(0) }, None)
        };
        for at in [lock(0, 0), lock(127, 79)] {
            let sent = empty(at);
            let now = |f: &dyn Fn(&mut [u8])| {
                project(|i| { i[at..at + 2].fill(0xff); i[at + 2..at + LOCK_LEN].fill(0); f(&mut i[at..at + LOCK_LEN]) }, None)
            };
            let old = now(&|r| r[2..].fill(0x32));
            assert_eq!(follows(&old, &sent, Trailers::Cut), None, "an old lock's values");
            assert!(holds(&old, &sent, Trailers::Cut, false), "nothing to load");
            assert!(follows(&now(&|r| r[2..4].copy_from_slice(&[0x57, 1])), &sent, Trailers::Cut).is_some(), "a link");
            assert!(follows(&now(&|r| r[0..2].copy_from_slice(&[0x2b, 0])), &sent, Trailers::Cut).is_some(), "a lock in use");
        }
        let end = lock(0, LOCK_COUNT);
        assert!(follows(&with(end, &[0xee]), &project(|_| (), None), Trailers::Cut).is_some(), "behind the records");
    }

    #[test]
    fn two_different_links_are_a_difference() {
        let sent = project(|i| link(i, SOUND, LINK_KIND), None);
        let now = project(|i| { link(i, SOUND, LINK_KIND); i[SOUND + 44] ^= 1 }, None);
        assert!(follows(&now, &sent, Trailers::Cut).is_some());
        assert!(follows(&project(|_| (), None), &sent, Trailers::Cut).is_some(), "a link that went away");
    }

    #[test]
    fn an_edited_sound_is_never_taken_for_the_songs() {
        let song = project(|_| (), None);
        assert!(holds(&project(|i| i[24..28].fill(9), None), &song, Trailers::Cut, false));
        assert!(!holds(&project(|i| link(i, SOUND, LINK_KIND), None), &song, Trailers::Cut, false));
        let faster = |also: usize| project(|i| { i[TEMPO].copy_from_slice(&16_320u16.to_be_bytes()); i[also] ^= 1 }, None);
        assert!(holds(&faster(24), &song, Trailers::Cut, true), "the host's tempo");
        assert!(!holds(&faster(24), &song, Trailers::Cut, false), "nobody drives it: the project's tempo counts");
        assert!(!holds(&faster(TEMPO.end), &song, Trailers::Cut, true), "only the tempo is left out");
    }

    fn mtrl(image_sum: u8, stamp: &[u8], records: &[&[u8]], parts: &[(u16, &[u8])]) -> Vec<u8> {
        let mut one = [&(stamp.len() as u16).to_be_bytes()[..], stamp, &(records.len() as u16).to_be_bytes()].concat();
        for r in records {
            one.extend([&[1, 2][..], &(r.len() as u16).to_be_bytes(), &[0; 8], r].concat());
        }
        let three: Vec<u8> = parts.iter().flat_map(|(t, d)| [&t.to_be_bytes()[..], &(d.len() as u32).to_be_bytes(), d].concat()).collect();
        let section = |n: u16, d: &[u8]| [&n.to_be_bytes()[..], &[0, 0], &(d.len() as u32).to_be_bytes(), d].concat();
        let body = [section(1, &one), section(3, &three)].concat();
        [b"MTRL\x01\x00\x00\x02", &(body.len() as u32).to_be_bytes()[..], &[image_sum; 4], &[7; 4], &body].concat()
    }

    #[test]
    fn a_trailer_is_compared_by_what_it_says() {
        let p = |t: &[u8]| project(|_| (), Some(t));
        let sent = p(&mtrl(1, b"old", &[b"filter", b"route"], &[(1, b"inserts"), (3, b"tuning"), (6, b"at 100")]));
        let same = p(&mtrl(2, b"newer", &[b"route", b"filter", b"added"], &[(1, b"inserts"), (3, b"tuning"), (6, b"at 200")]));
        assert_eq!(follows(&same, &sent, Trailers::Keep), None);
        assert!(!holds(&same, &sent, Trailers::Keep, false), "another sample list: load it");
        let lost = p(&mtrl(1, b"old", &[b"filter"], &[(1, b"other!!"), (3, b"tuning")]));
        assert_eq!(follows(&lost, &sent, Trailers::Keep).unwrap(), "1 records lost, parts [1] differ, other firmwares' data equal");
        assert_eq!(follows(&lost, &sent, Trailers::Cut), None, "nothing of it was sent");
        assert!(follows(&project(|_| (), None), &sent, Trailers::Keep).is_some(), "all of it is gone");
        assert!(holds(&p(&mtrl(9, b"old", &[b"filter"], &[])), &p(&mtrl(1, b"old", &[b"filter"], &[])), Trailers::Keep, false));
    }

    /// Made by dn2-wishes' own writer (`dnfw.recall.trailer.build`, 2026-12-18) from invented contents.
    const REFERENCE: &str = "4d54524c0100000300000078b5f83ccdfe41efe4000100000000003500057374616d7000020102000a41d883fcf193aedc7265636f7264206f6e650201000a155d59380fca2fff6b6974207265636f72640003000000000026000100000007696e736572747300030000000674756e696e6700060000000773616d706c657300090000000000056f74686572";

    #[test]
    fn the_reference_writers_trailer_is_read() {
        let b: Vec<u8> = (0..REFERENCE.len() / 2).map(|i| u8::from_str_radix(&REFERENCE[2 * i..2 * i + 2], 16).unwrap()).collect();
        let m = Mtrl::parse(&b).unwrap();
        assert_eq!(m.records.iter().map(|r| &r[12..]).collect::<Vec<_>>(), [b"record one", b"kit record"]);
        assert_eq!(m.parts, [(1, &b"inserts"[..]), (3, b"tuning"), (6, b"samples")]);
        assert_eq!(m.others, [(9, &b"other"[..])]);
    }

    fn slot(number: u16, address: u32, frames: u32, sum: u32, slices: &[[u32; 3]]) -> Vec<u8> {
        let mut b = number.to_be_bytes().to_vec();
        b.extend([slices.len() as u8, address as u8]); // the folder's index is this DN2's own too
        [address, frames, 0x473b_8000, 1, sum, 99].iter().for_each(|w| b.extend(w.to_be_bytes()));
        b.extend([0; 44]);
        slices.iter().flatten().for_each(|w| b.extend(w.to_be_bytes()));
        b
    }

    #[test]
    fn a_wrong_sample_in_a_slot_is_seen() {
        let p = |list: &[Vec<u8>]| project(|_| (), Some(&mtrl(1, b"s", &[], &[(6, &list.concat())])));
        let sent = p(&[slot(0, 1, 1000, 7, &[[0, 10, 5]]), slot(129, 2, 500, 0, &[])]);
        let wrong = |list: &[Vec<u8>]| wrong_samples(&p(list), &sent);
        let second = || slot(129, 8, 500, 3, &[]);
        assert_eq!(wrong(&[slot(0, 9, 1000, 7, &[[0, 10, 5]]), second()]), None, "another address, a sum only one side knows");
        assert_eq!(wrong(&[slot(0, 1, 1001, 7, &[[0, 10, 5]]), second()]).unwrap(), "sample slots that hold something else: A1");
        assert!(wrong(&[slot(0, 1, 1000, 8, &[[0, 10, 5]]), second()]).is_some(), "another sum");
        assert!(wrong(&[slot(0, 1, 1000, 7, &[[0, 10, 6]]), second()]).is_some(), "another loop");
        assert_eq!(wrong(&[slot(0, 1, 1000, 7, &[[0, 10, 5]])]).unwrap(), "sample slots that hold something else: B2");
        assert_eq!(wrong_samples(&sent, &project(|_| (), None)), None, "no list was sent");
    }

    #[test]
    fn a_damaged_trailer_is_never_read_past_its_end() {
        let whole = mtrl(1, b"s", &[b"record"], &[(1, b"inserts")]);
        assert!(Mtrl::parse(&whole).is_some());
        assert!((0..whole.len()).all(|n| Mtrl::parse(&whole[..n]).is_none()));
        for at in 0..whole.len() {
            let mut bad = whole.clone();
            bad[at] = 0xff;
            let _ = Mtrl::parse(&bad);
        }
    }
}
