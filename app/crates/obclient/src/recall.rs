// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Total Recall: the DN2's whole project as stock 1.12's own recall carries it (design/total-recall.md,
//! design/capture-recall-results.md).
//!
//! Two LZ4 frames inside each other: the OUTER one is only transport (Elektron's plugin repacks it), the INNER layer is
//! what is stored: the image's frame, then skippable frames (`TRAILER_MAGIC`...) that a firmware added. The inner layer
//! is kept byte for byte, unknown trailers included. Stock's SET checks almost nothing, so everything is checked here.

use crate::error::{Error, Result};
use std::io::{Read, Write};

/// The unpacked image of OS 1.12: exactly this, stock unpacks into a block of this size without checking.
pub const IMAGE_LEN: usize = 12_890_116;
/// Image bytes +4..+8. Other versions have another layout: refused.
pub const STORAGE_VERSION: u32 = 5;
const IMAGE_MAGIC: [u8; 4] = [0xbe, 0xef, 0xba, 0xce];
const IMAGE_END: [u8; 4] = [0xba, 0xce, 0xf0, 0x0c];
/// The mark of a firmware that adds trailers, in free bytes of the project's settings.
const MARK_AT: usize = 12_836_864 + 558;
const MARK_NOT_MADE: u8 = 2;
const NAME: std::ops::Range<usize> = 8..24;
/// Song records: a row count above 99 makes stock write past its songs and halt (dn2-wishes old-project-load.md).
const SONG_BASE: usize = 0xc3_ee04;
const SONG_LEN: usize = 3072;
const SONG_ROWS: usize = 0x147;
const SONGS: usize = 17;
const MAX_ROWS: u16 = 99;

const LZ4_MAGIC: u32 = 0x184d_2204;
/// LZ4's skippable frames: `0x184D2A50..=0x184D2A5F`, then a u32 LE size.
const SKIPPABLE: u32 = 0x184d_2a50;
/// The one dn2-wishes uses (`MTRL` inside).
pub const TRAILER_MAGIC: u32 = 0x184d_2a57;
/// dn2d's own skippable frame: the firmware a copy was made on (`Made`). Kept in what is stored, never sent to a DN2, not
/// one of `Project::trailers`.
pub const MADE_MAGIC: u32 = 0x184d_2a5d;
const MADE_TAG: &[u8; 4] = b"DN2M";
const MADE_FORMAT: u8 = 1;
const MADE_VERSION_MAX: usize = 32;
/// The inner layer may hold at most this (a 12.9 MB image that does not pack, and a trailer).
const MAX_INNER: usize = 16 * 1024 * 1024;
/// The most a recall may have, packed once and packed twice. Above about 2.1 MB stock runs out of memory, does not check it
/// and goes on at address 0 (dn2-wishes, emulator, 2026-12-18). Never to be overridden.
pub const MAX_WIRE: usize = 2_000_000;

/// What the user is told of a project that the DN2 could not take back.
pub fn too_full(bytes: usize) -> String {
    format!("the project is too full for Total Recall: {} KB packed, the DN2 takes at most {} KB", bytes.div_ceil(1000), MAX_WIRE / 1000)
}

fn bad(why: impl Into<String>) -> Error {
    Error::Protocol(format!("project image: {}", why.into()))
}

fn u32_le(b: &[u8], at: usize) -> Result<u32> {
    b.get(at..at + 4).map(|x| u32::from_le_bytes([x[0], x[1], x[2], x[3]])).ok_or_else(|| bad("cut short"))
}

/// Length of the LZ4 frame at the start of `b`, by walking its blocks (nothing is unpacked).
fn lz4_frame_len(b: &[u8]) -> Result<usize> {
    if u32_le(b, 0)? != LZ4_MAGIC {
        return Err(bad("no LZ4 frame"));
    }
    let flags = *b.get(4).ok_or_else(|| bad("cut short"))?;
    let (block_sum, content_size, content_sum, dict) = (flags & 0x10 != 0, flags & 8 != 0, flags & 4 != 0, flags & 1 != 0);
    let mut at = 7 + if content_size { 8 } else { 0 } + if dict { 4 } else { 0 };
    loop {
        let size = (u32_le(b, at)? & 0x7fff_ffff) as usize;
        at += 4;
        if size == 0 {
            break;
        }
        at += size + if block_sum { 4 } else { 0 };
    }
    at += if content_sum { 4 } else { 0 };
    if at > b.len() {
        return Err(bad("the LZ4 frame is cut short"));
    }
    Ok(at)
}

/// Unpack one whole LZ4 frame into at most `max` bytes.
fn unpack(frame: &[u8], max: usize) -> Result<Vec<u8>> {
    let mut out = Vec::new();
    lz4_flex::frame::FrameDecoder::new(frame)
        .take(max as u64 + 1)
        .read_to_end(&mut out)
        .map_err(|e| bad(format!("LZ4: {e}")))?;
    if out.len() > max {
        return Err(bad(format!("unpacks to more than {max} bytes")));
    }
    Ok(out)
}

/// The outer layer as stock and Elektron's plugin write it: linked 64 KiB blocks, no sizes, no checksums.
fn pack(data: &[u8]) -> Result<Vec<u8>> {
    use lz4_flex::frame::{BlockMode, BlockSize, FrameEncoder, FrameInfo};
    let info = FrameInfo::new().block_size(BlockSize::Max64KB).block_mode(BlockMode::Linked);
    let mut enc = FrameEncoder::with_frame_info(info, Vec::new());
    enc.write_all(data).map_err(Error::Io)?;
    enc.finish().map_err(|e| bad(format!("LZ4: {e}")))
}

fn check_image(image: &[u8]) -> Result<()> {
    if image.len() != IMAGE_LEN {
        return Err(bad(format!("{} bytes, not {IMAGE_LEN}", image.len())));
    }
    if image[..4] != IMAGE_MAGIC || image[IMAGE_LEN - 4..] != IMAGE_END {
        return Err(bad("wrong start or end mark"));
    }
    let version = u32::from_be_bytes([image[4], image[5], image[6], image[7]]);
    if version != STORAGE_VERSION {
        return Err(bad(format!("storage version {version}, this app knows {STORAGE_VERSION}")));
    }
    for song in 0..SONGS {
        let at = SONG_BASE + song * SONG_LEN + SONG_ROWS;
        let rows = u16::from_be_bytes([image[at], image[at + 1]]);
        if rows > MAX_ROWS {
            return Err(bad(format!("song record {song} has {rows} rows (at most {MAX_ROWS}): the DN2 would halt")));
        }
    }
    Ok(())
}

/// What goes behind the image when a project is sent.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Trailers {
    /// Stock, Wishes 1.1.x, every DN2 that does not say it knows trailers: they refuse the whole recall otherwise.
    Cut,
    Keep,
}

/// The firmware a copy was made on, as dn2d writes it into the copy (`MADE_MAGIC`). The User, 2026-12-21: "wishes can
/// load stock, and stock cannot load wishes".
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Made {
    Stock,
    /// The version from BUILDINFO, when the firmware says it.
    Wishes { version: Option<String> },
}

impl Made {
    /// `"DN2M"`, format 1, kind (0 stock, 1 Wishes), version length, version (printable ASCII, at most 32 bytes).
    fn encode(&self) -> Vec<u8> {
        let (kind, version) = match self {
            Made::Stock => (0u8, Vec::new()),
            Made::Wishes { version } => {
                let v = version.as_deref().unwrap_or_default();
                (1, v.bytes().filter(|c| c.is_ascii_graphic() || *c == b' ').take(MADE_VERSION_MAX).collect())
            }
        };
        [&MADE_TAG[..], &[MADE_FORMAT, kind, version.len() as u8], &version].concat()
    }

    fn decode(d: &[u8]) -> Result<Made> {
        let damaged = || bad("dn2d's firmware word is damaged");
        if d.len() < 7 || d[..4] != MADE_TAG[..] || d[4] != MADE_FORMAT {
            return Err(damaged());
        }
        let version = d.get(7..7 + d[6] as usize).filter(|v| v.len() == d.len() - 7).ok_or_else(damaged)?;
        match d[5] {
            0 if version.is_empty() => Ok(Made::Stock),
            1 => Ok(Made::Wishes { version: (!version.is_empty()).then(|| String::from_utf8_lossy(version).into_owned()) }),
            _ => Err(damaged()),
        }
    }
}

/// A checked project: the inner layer exactly as the DN2 sent it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Project {
    inner: Vec<u8>,
    image_frame: usize,
    image: Vec<u8>,
}

impl Project {
    /// From a GET's joined data (both layers).
    pub fn from_wire(wire: &[u8]) -> Result<Project> {
        // stock pads nothing, so a frame that ends early is damage
        if lz4_frame_len(wire)? != wire.len() {
            return Err(bad("bytes after the outer LZ4 frame"));
        }
        Project::from_inner(unpack(wire, MAX_INNER)?)
    }

    /// From the stored inner layer.
    pub fn from_inner(inner: Vec<u8>) -> Result<Project> {
        let image_frame = lz4_frame_len(&inner)?;
        let image = unpack(&inner[..image_frame], IMAGE_LEN)?;
        check_image(&image)?;
        let p = Project { inner, image_frame, image };
        let made: Vec<&[u8]> = p.walk_trailers()?.into_iter().filter(|t| t.0 == MADE_MAGIC).map(|t| t.1).collect();
        match made[..] {
            [] => {}
            [word] => drop(Made::decode(word)?),
            _ => return Err(bad("two firmware words")),
        }
        Ok(p)
    }

    /// From an unpacked image, for fakes and tests: what is sent to a DN2 always comes from a DN2.
    pub fn from_image(image: &[u8]) -> Result<Project> {
        Project::from_inner(pack(image)?)
    }

    /// `(magic, content)` of every skippable frame behind the image. Anything else there is an error.
    fn walk_trailers(&self) -> Result<Vec<(u32, &[u8])>> {
        let mut out = Vec::new();
        let mut at = self.image_frame;
        while at < self.inner.len() {
            let magic = u32_le(&self.inner, at)?;
            if magic & !0xf != SKIPPABLE {
                return Err(bad(format!("unknown data behind the image ({magic:08x})")));
            }
            let len = u32_le(&self.inner, at + 4)? as usize;
            let data = at.checked_add(8 + len).and_then(|end| self.inner.get(at + 8..end)).ok_or_else(|| bad("a trailer is cut short"))?;
            out.push((magic, data));
            at += 8 + len;
        }
        Ok(out)
    }

    /// The firmwares' trailers, as the DN2 sent them (dn2d's firmware word is not one).
    pub fn trailers(&self) -> Vec<(u32, &[u8])> {
        let all = self.walk_trailers().unwrap_or_default(); // checked in from_inner
        all.into_iter().filter(|t| t.0 != MADE_MAGIC).collect()
    }

    /// The firmware this copy was made on, as dn2d wrote it. `None`: a copy without the word (made before 2026-12-21, or
    /// straight from a DN2).
    pub fn made(&self) -> Option<Made> {
        let all = self.walk_trailers().unwrap_or_default();
        all.into_iter().find(|t| t.0 == MADE_MAGIC).and_then(|t| Made::decode(t.1).ok())
    }

    /// The same project with `made` as its firmware word (an older word is replaced).
    pub fn with_made(&self, made: &Made) -> Project {
        let word = made.encode();
        let mut inner = self.sent_inner(true);
        inner.extend_from_slice(&MADE_MAGIC.to_le_bytes());
        inner.extend_from_slice(&(word.len() as u32).to_le_bytes());
        inner.extend_from_slice(&word);
        Project { inner, image_frame: self.image_frame, image: self.image.clone() }
    }

    /// Wishes' own signs in the copy itself: its mark in the image (every GET of Wishes 2.0 writes it) or its trailer.
    pub fn wishes_signs(&self) -> bool {
        self.image[MARK_AT..MARK_AT + 4] == *b"MTRL" || self.trailers().iter().any(|t| t.0 == TRAILER_MAGIC)
    }

    /// May a DN2 with stock firmware load it? Only a copy made on stock, by its word, with no sign of Wishes in it. A copy
    /// without the word was made before 2026-12-21, when this app copied only from Wishes 2.0 (unless switched on for a
    /// test): it counts as Wishes.
    pub fn loads_on_stock(&self) -> bool {
        self.made() == Some(Made::Stock) && !self.wishes_signs()
    }

    /// The inner layer as a DN2 gets it: the image's frame, then (with `trailers`) every trailer but dn2d's word.
    fn sent_inner(&self, trailers: bool) -> Vec<u8> {
        let mut out = self.inner[..self.image_frame].to_vec();
        if trailers {
            for (magic, data) in self.trailers() {
                out.extend_from_slice(&magic.to_le_bytes());
                out.extend_from_slice(&(data.len() as u32).to_le_bytes());
                out.extend_from_slice(data);
            }
        }
        out
    }

    /// What is stored (song, snapshot): the inner layer, byte for byte.
    pub fn inner(&self) -> &[u8] {
        &self.inner
    }

    pub fn image(&self) -> &[u8] {
        &self.image
    }

    pub fn name(&self) -> String {
        let n = &self.image[NAME];
        String::from_utf8_lossy(&n[..n.iter().position(|c| *c == 0).unwrap_or(n.len())]).trim_end().to_string()
    }

    /// The data of a SET (both layers), refused above `MAX_WIRE`.
    pub fn to_wire(&self, trailers: Trailers) -> Result<Vec<u8>> {
        let inner = self.sent_inner(trailers == Trailers::Keep);
        let wire = pack(&inner)?;
        let most = wire.len().max(inner.len());
        if most > MAX_WIRE {
            return Err(Error::Protocol(too_full(most)));
        }
        Ok(wire)
    }

    /// Why this copy could never be loaded again, or `None`. Asked before it goes into a song.
    pub fn no_way_back(&self) -> Option<String> {
        match self.to_wire(Trailers::Keep) {
            Err(Error::Protocol(why)) => Some(why),
            Err(e) => Some(e.to_string()),
            Ok(_) => None,
        }
    }

    /// The firmware says in its image that it could not add its own data (inserts, tuning, records): no whole copy.
    pub fn incomplete(&self) -> bool {
        let m = &self.image[MARK_AT..MARK_AT + 16];
        m[..4] == *b"MTRL" && m[5] & MARK_NOT_MADE != 0
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use crate::recall_same::holds;

    /// The GET answer at the Live save and the SET of the recall, joined (capture/recall1.pcap, 2026-12-18).
    pub(crate) const GET: &[u8] = include_bytes!("../../../testdata/recall_get.raw");
    pub(crate) const SET: &[u8] = include_bytes!("../../../testdata/recall_set.raw");

    fn skippable(magic: u32, data: &[u8]) -> Vec<u8> {
        [&magic.to_le_bytes()[..], &(data.len() as u32).to_le_bytes(), data].concat()
    }

    fn with_image(change: impl Fn(&mut Vec<u8>)) -> Result<Project> {
        let mut image = Project::from_wire(GET)?.image;
        change(&mut image);
        Project::from_inner(pack(&image)?)
    }

    #[test]
    fn the_recorded_copy_and_recall_hold_the_same_project() {
        let (get, set) = (Project::from_wire(GET).unwrap(), Project::from_wire(SET).unwrap());
        assert_eq!(get.name(), "NEW PROJECT");
        assert_eq!(get.image().len(), IMAGE_LEN);
        assert!(get.trailers().is_empty());
        assert_eq!(get.inner(), set.inner());
        assert!(holds(&get, &set, Trailers::Keep, false));
    }

    #[test]
    fn our_outer_layer_looks_like_elektrons() {
        let p = Project::from_wire(GET).unwrap();
        let wire = p.to_wire(Trailers::Cut).unwrap();
        assert_eq!(wire[..7], SET[..7], "frame header: linked 64 KiB blocks, no sizes, no checksums");
        assert_eq!(Project::from_wire(&wire).unwrap().inner(), p.inner());
        // linked blocks, as many as the recorded one
        let blocks = |b: &[u8]| {
            let (mut at, mut n) = (7, 0);
            while u32_le(b, at).unwrap() != 0 {
                at += 4 + (u32_le(b, at).unwrap() & 0x7fff_ffff) as usize;
                n += 1;
            }
            n
        };
        assert_eq!(blocks(&wire), blocks(SET));
    }

    #[test]
    fn trailers_survive_storing_and_are_cut_for_stock() {
        let plain = Project::from_wire(GET).unwrap();
        let inner = [plain.inner(), &skippable(TRAILER_MAGIC, b"MTRL unknown"), &skippable(SKIPPABLE, b"")].concat();
        let p = Project::from_inner(inner.clone()).unwrap();
        assert_eq!(p.inner(), &inner[..]);
        assert_eq!(p.trailers(), vec![(TRAILER_MAGIC, &b"MTRL unknown"[..]), (SKIPPABLE, &b""[..])]);
        assert_eq!(Project::from_wire(&p.to_wire(Trailers::Keep).unwrap()).unwrap().inner(), &inner[..]);
        assert_eq!(Project::from_wire(&p.to_wire(Trailers::Cut).unwrap()).unwrap().inner(), plain.inner());
        assert!(holds(&p, &plain, Trailers::Cut, false));
        assert!(!holds(&p, &plain, Trailers::Keep, false));
    }

    #[test]
    fn damage_is_refused() {
        for cut in [0, 3, 100, GET.len() / 2, GET.len() - 4, GET.len() - 1] {
            assert!(Project::from_wire(&GET[..cut]).is_err(), "cut at {cut}");
        }
        assert!(Project::from_wire(&[GET, &[0]].concat()).is_err());
        let inner = Project::from_wire(GET).unwrap().inner;
        assert!(Project::from_inner(inner[..inner.len() - 1].to_vec()).is_err());
        assert!(Project::from_inner([&inner[..], b"junk behind it"].concat()).is_err());
        let cut_trailer = skippable(TRAILER_MAGIC, b"MTRL");
        assert!(Project::from_inner([&inner[..], &cut_trailer[..10]].concat()).is_err());
        let huge = [&TRAILER_MAGIC.to_le_bytes()[..], &u32::MAX.to_le_bytes()].concat();
        assert!(Project::from_inner([&inner[..], &huge].concat()).is_err());
    }

    #[test]
    fn images_that_would_harm_the_dn2_are_refused() {
        assert!(with_image(|_| {}).is_ok());
        assert!(with_image(|i| i.push(0)).is_err(), "one byte too long");
        assert!(with_image(|i| i.truncate(IMAGE_LEN - 1)).is_err());
        assert!(with_image(|i| i[0] = 0).is_err());
        assert!(with_image(|i| i[IMAGE_LEN - 1] = 0).is_err());
        assert!(with_image(|i| i[7] = 4).is_err(), "another storage version");
        let rows = |song: usize, n: u16| move |i: &mut Vec<u8>| {
            let at = SONG_BASE + song * SONG_LEN + SONG_ROWS;
            i[at..at + 2].copy_from_slice(&n.to_be_bytes());
        };
        assert!(with_image(rows(0, 99)).is_ok());
        assert!(with_image(rows(0, 100)).is_err());
        assert!(with_image(rows(16, 21_503)).is_err(), "SKETCHPAD's count");
    }

    #[test]
    fn the_random_id_is_no_difference_but_one_value_is() {
        let p = Project::from_wire(GET).unwrap();
        assert!(holds(&p, &with_image(|i| i[25] ^= 0xff).unwrap(), Trailers::Keep, false));
        let other = with_image(|i| i[0xae_02ec] ^= 1).unwrap();
        assert!(!holds(&p, &other, Trailers::Keep, false));
    }

    #[test]
    fn a_copy_that_the_firmware_could_not_complete_is_known() {
        let mark = |flags: u8| with_image(|i| i[MARK_AT..MARK_AT + 6].copy_from_slice(&[b'M', b'T', b'R', b'L', 1, flags])).unwrap();
        assert!(mark(MARK_NOT_MADE).incomplete());
        assert!(!mark(1).incomplete() && !mark(0).incomplete() && !Project::from_wire(GET).unwrap().incomplete());
    }

    #[test]
    fn the_firmware_word_is_stored_never_sent_and_decides_stock() {
        let plain = Project::from_wire(GET).unwrap();
        assert_eq!(plain.made(), None);
        assert!(!plain.wishes_signs() && !plain.loads_on_stock(), "no word: made before the word, counts as Wishes");
        let stock = plain.with_made(&Made::Stock);
        assert_eq!(stock.made(), Some(Made::Stock));
        assert!(stock.loads_on_stock());
        assert!(stock.trailers().is_empty(), "not a firmware's trailer");
        assert_eq!(stock.inner().len(), plain.inner().len() + 8 + 7);
        assert_eq!(Project::from_inner(stock.inner().to_vec()).unwrap(), stock, "survives storing");
        for t in [Trailers::Keep, Trailers::Cut] {
            assert_eq!(stock.to_wire(t).unwrap(), plain.to_wire(t).unwrap(), "never sent");
        }
        assert!(holds(&plain, &stock, Trailers::Keep, false));
        let v = Some("2.0.0".to_string());
        let wishes = stock.with_made(&Made::Wishes { version: v.clone() });
        assert_eq!(wishes.made(), Some(Made::Wishes { version: v }), "replaces the old word");
        assert_eq!(wishes.walk_trailers().unwrap().len(), 1);
        assert!(!wishes.loads_on_stock());
        assert_eq!(plain.with_made(&Made::Wishes { version: None }).made(), Some(Made::Wishes { version: None }));
    }

    #[test]
    fn signs_of_wishes_in_the_copy_overrule_a_stock_word() {
        let mark = with_image(|i| i[MARK_AT..MARK_AT + 6].copy_from_slice(b"MTRL\x01\x00")).unwrap();
        assert!(mark.wishes_signs());
        assert!(!mark.with_made(&Made::Stock).loads_on_stock(), "Wishes 2.0's mark");
        let inner = [Project::from_wire(GET).unwrap().inner(), &skippable(TRAILER_MAGIC, b"MTRL")].concat();
        let trailer = Project::from_inner(inner).unwrap().with_made(&Made::Stock);
        assert!(trailer.wishes_signs() && !trailer.loads_on_stock(), "Wishes' trailer");
        assert_eq!(trailer.to_wire(Trailers::Keep).unwrap(), Project::from_inner(trailer.sent_inner(true)).unwrap().to_wire(Trailers::Keep).unwrap());
        assert_eq!(trailer.trailers(), vec![(TRAILER_MAGIC, &b"MTRL"[..])]);
    }

    #[test]
    fn a_damaged_or_doubled_firmware_word_is_refused() {
        let inner = Project::from_wire(GET).unwrap().inner().to_vec();
        let with = |words: &[&[u8]]| Project::from_inner([&inner[..], &words.iter().map(|w| skippable(MADE_MAGIC, w)).collect::<Vec<_>>().concat()].concat());
        assert!(with(&[b"DN2M\x01\x00\x00"]).is_ok());
        assert_eq!(with(&[b"DN2M\x01\x01\x031.1"]).unwrap().made(), Some(Made::Wishes { version: Some("1.1".into()) }));
        for bad in [&b"DN2M\x01\x00"[..], b"DN2X\x01\x00\x00", b"DN2M\x02\x00\x00", b"DN2M\x01\x02\x00", b"DN2M\x01\x01\x05ab", b"DN2M\x01\x00\x01x"] {
            assert!(with(&[bad]).is_err(), "{bad:?}");
        }
        assert!(with(&[b"DN2M\x01\x00\x00", b"DN2M\x01\x00\x00"]).is_err());
        let long = Made::Wishes { version: Some("x".repeat(100)) };
        assert_eq!(Project::from_inner(inner.clone()).unwrap().with_made(&long).made(), Some(Made::Wishes { version: Some("x".repeat(32)) }));
    }

    #[test]
    fn a_project_too_big_for_the_dn2_is_not_sent() {
        let mut x = 1u32;
        let noise: Vec<u8> = (0..MAX_WIRE)
            .map(|_| {
                x = x.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                (x >> 24) as u8
            })
            .collect();
        let inner = [Project::from_wire(GET).unwrap().inner(), &skippable(TRAILER_MAGIC, &noise)].concat();
        let p = Project::from_inner(inner).unwrap();
        assert!(p.to_wire(Trailers::Keep).is_err());
        assert!(p.to_wire(Trailers::Cut).is_ok());
        assert!(p.no_way_back().unwrap().ends_with(" KB packed, the DN2 takes at most 2000 KB"));
        assert_eq!(Project::from_wire(GET).unwrap().no_way_back(), None);
    }
}
