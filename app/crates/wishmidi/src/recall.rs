// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Read-only questions: two about Total Recall (dn2-wishes docs/design/system/recall-records.md, section 6), a request
//! type of their own with nothing else in it: BUILDINFO (33) says whether the firmware's own data travels with the
//! project; WISHES EDIT (90) op 3 says how a recall stands. `lamps` asks two more (LAMPS STATUS 84, op 0 and 3). None
//! changes anything on the DN2.

use crate::frame::{self, Reply};
use crate::link::{Error, Seq};

pub const CMD_BUILDINFO: u8 = 33;
pub const CMD_WEDIT: u8 = crate::wedit::CMD_WEDIT;
pub const OP_RECALL: u8 = 3;
/// BUILDINFO's capability bit 15: GET sends the trailer, SET takes it.
pub const CAP_RECALL: u32 = 0x8000;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RecallRequest {
    seq: u16,
    cmd: u8,
    msg: Vec<u8>,
}

impl RecallRequest {
    pub fn build_info(seq: u16) -> Self {
        Self { seq, cmd: CMD_BUILDINFO, msg: frame::encode(seq, CMD_BUILDINFO, &[]) }
    }

    pub fn status(seq: u16) -> Self {
        Self { seq, cmd: CMD_WEDIT, msg: frame::encode(seq, CMD_WEDIT, &[OP_RECALL]) }
    }

    /// 84 LAMPS STATUS op 0: how many lamps the DN2 read at power-on.
    pub fn lamps(seq: u16) -> Self {
        Self { seq, cmd: crate::lamps::CMD_LAMPS, msg: frame::encode(seq, crate::lamps::CMD_LAMPS, &[0]) }
    }

    /// 84 LAMPS STATUS op 3: lamp `lamp`'s genies from number `from` on, 8 at most.
    pub fn lamp_genies(seq: u16, lamp: u8, from: u8) -> Self {
        Self { seq, cmd: crate::lamps::CMD_LAMPS, msg: frame::encode(seq, crate::lamps::CMD_LAMPS, &[3, lamp, from]) }
    }

    /// 84 LAMPS STATUS op 4: the wide machines (the lamps' own, by owner and number) from slot index `from`.
    pub fn lamp_wide(seq: u16, from: u8) -> Self {
        Self { seq, cmd: crate::lamps::CMD_LAMPS, msg: frame::encode(seq, crate::lamps::CMD_LAMPS, &[4, from]) }
    }

    pub fn bytes(&self) -> &[u8] {
        &self.msg
    }

    pub fn answered_by(&self, r: &Reply) -> bool {
        r.seq == self.seq && r.cmd == self.cmd
    }
}

/// The send path of [`RecallRequest`]s only.
pub trait RecallWire {
    /// `None`: nothing answered in time.
    fn exchange_recall(&mut self, req: &RecallRequest) -> Result<Option<Reply>, Error>;
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum Question {
    #[default]
    None,
    /// The DN2 shows its question now.
    Waits,
    Yes,
    No,
    Closed,
}

/// The DN2's missing-lamps box after a recall. Its NO may load the project that was open before.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct LampBox {
    /// 0 none, 1 not known yet, 2 waits for an answer, 3 YES, 4 NO, 5 closed because another project was loaded.
    pub state: u8,
    /// What NO does or did about the project before: 0 nothing, else it is loaded again (or was tried).
    pub no: u8,
    /// How many machines and effects it names.
    pub missing: u8,
}

/// Command 90 op 3's answer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct RecallStatus {
    /// The recalled values are not all live yet.
    pub under_way: bool,
    /// About the last question since power-on.
    pub question: Question,
    /// How the last recall's trailer was taken; 0..=2 = nothing was wrong.
    pub result: u8,
    /// Samples of that recall that are not on this DN2; 0xFFFF = no memory for the list.
    pub samples_missing: u16,
    /// Recalls loaded since power-on.
    pub recalls: u32,
    /// `None`: a build that does not tell (24 bytes instead of 28).
    pub lamps: Option<LampBox>,
}

impl RecallStatus {
    pub fn decode(d: &[u8]) -> Option<RecallStatus> {
        if d.len() < 24 || d[0] == 0 || d[1] != OP_RECALL {
            return None;
        }
        let question = match d[3] {
            0 => Question::None,
            1 => Question::Waits,
            2 => Question::Yes,
            3 => Question::No,
            _ => Question::Closed,
        };
        Some(RecallStatus {
            under_way: d[2] & 2 != 0,
            question,
            result: d[4],
            samples_missing: u16::from_be_bytes([d[6], d[7]]),
            recalls: u32::from_be_bytes([d[20], d[21], d[22], d[23]]),
            lamps: (d.len() >= 28).then(|| LampBox { state: d[24], no: d[25], missing: d[26] }),
        })
    }

    /// The DN2 no longer holds the recalled project: its missing-lamps box ended with another one.
    pub fn another_project(&self) -> bool {
        self.lamps.is_some_and(|l| l.state == 5 || (l.state == 4 && l.no != 0))
    }

    /// What of the last recall did not arrive, in words; `None` = all of it did.
    pub fn trouble(&self) -> Option<String> {
        let data = match self.result {
            0..=2 => None,
            3 => Some("the inserts, tuning and other Wishes data were missing".to_string()),
            4 => Some("the Wishes data was damaged and not used".to_string()),
            5 => Some("the Wishes data was made by a newer version and not used".to_string()),
            7 => Some("the Wishes data belongs to another state of the project and was not used".to_string()),
            8 => Some("the DN2 had no memory for the Wishes data".to_string()),
            n => Some(format!("the Wishes data was not used (reason {n})")),
        };
        let samples = match self.samples_missing {
            0 => None,
            0xFFFF => Some("the DN2 had no memory for the sample list".to_string()),
            1 => Some("1 sample is not on this DN2".to_string()),
            n => Some(format!("{n} samples are not on this DN2")),
        };
        let lamps = match self.lamps.map_or(0, |l| l.missing) {
            0 => None,
            1 => Some("1 machine or effect misses its lamp".to_string()),
            n => Some(format!("{n} machines or effects miss their lamps")),
        };
        let all: Vec<String> = [data, samples, lamps].into_iter().flatten().collect();
        (!all.is_empty()).then(|| all.join("; "))
    }
}

/// What BUILDINFO says (docs/guides/tools/remote-ui-protocol.md, command 33).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BuildInfo {
    pub caps: u32,
    /// The mod's version (bytes 37..45, from remoteui-6), when it is there.
    pub version: Option<String>,
}

impl BuildInfo {
    pub fn decode(d: &[u8]) -> Option<BuildInfo> {
        let caps = d.get(8..12).filter(|_| d.starts_with(b"DTB1")).map(|b| u32::from_be_bytes([b[0], b[1], b[2], b[3]]))?;
        let version = d.get(37..45).map(|v| &v[..v.iter().position(|c| *c == 0).unwrap_or(v.len())]);
        let version = version.filter(|v| !v.is_empty() && v.iter().all(u8::is_ascii_graphic)).map(|v| String::from_utf8_lossy(v).into_owned());
        Some(BuildInfo { caps, version })
    }

    /// GET sends the firmware's own data with the project, SET takes it.
    pub fn takes_trailers(&self) -> bool {
        self.caps & CAP_RECALL != 0
    }
}

/// BUILDINFO, `None` when nothing answers (stock) or the answer is not one (status, form).
pub fn build_info<W: RecallWire>(w: &mut W, seq: &mut Seq) -> Result<Option<BuildInfo>, Error> {
    let r = w.exchange_recall(&RecallRequest::build_info(seq.next()))?;
    Ok(r.filter(|r| r.status == 0).and_then(|r| BuildInfo::decode(&r.data)))
}

/// Does the firmware take its own data back with a project? `false` also when nothing answers (stock, 1.1.x).
pub fn takes_trailers<W: RecallWire>(w: &mut W, seq: &mut Seq) -> Result<bool, Error> {
    Ok(build_info(w, seq)?.is_some_and(|b| b.takes_trailers()))
}

/// How a recall stands; `None` = an older firmware, or no answer.
pub fn recall_status<W: RecallWire>(w: &mut W, seq: &mut Seq) -> Result<Option<RecallStatus>, Error> {
    let r = w.exchange_recall(&RecallRequest::status(seq.next()))?;
    Ok(r.filter(|r| r.status == 0).and_then(|r| RecallStatus::decode(&r.data)))
}

#[cfg(test)]
mod tests {
    use super::*;

    struct Fake(Vec<u8>, u8);
    impl RecallWire for Fake {
        fn exchange_recall(&mut self, req: &RecallRequest) -> Result<Option<Reply>, Error> {
            Ok((!self.0.is_empty()).then(|| Reply { seq: req.seq, cmd: req.cmd, status: self.1, data: self.0.clone() }))
        }
    }

    fn info(caps: u32) -> Vec<u8> {
        [&b"DTB1\x00\x01\x01\x12"[..], &caps.to_be_bytes(), &[0; 25]].concat()
    }

    #[test]
    fn only_the_bit_makes_us_send_our_data() {
        let ask = |d: Vec<u8>, st| takes_trailers(&mut Fake(d, st), &mut Seq::new()).unwrap();
        assert!(ask(info(0xFFFF), 0));
        assert!(!ask(info(0x7FFF), 0), "every other bit");
        assert!(!ask(Vec::new(), 0), "stock does not answer");
        assert!(!ask(info(0x8000), 2));
        assert!(!ask(info(0x8000)[..11].to_vec(), 0));
        assert!(!ask([&b"XXXX"[..], &info(0x8000)[4..]].concat(), 0));
    }

    #[test]
    fn the_version_is_read_when_the_answer_has_it() {
        let ask = |d: Vec<u8>| build_info(&mut Fake(d, 0), &mut Seq::new()).unwrap();
        assert_eq!(ask(info(0x8000)), Some(BuildInfo { caps: 0x8000, version: None }), "36 bytes: no version");
        let mut d = info(0x8000);
        d.truncate(37);
        d.extend(b"2.0.0\0\0\0");
        assert_eq!(ask(d.clone()).unwrap().version.as_deref(), Some("2.0.0"));
        d[37..45].copy_from_slice(&[0; 8]);
        assert_eq!(ask(d).unwrap().version, None);
        assert_eq!(ask(Vec::new()), None);
    }

    #[test]
    fn the_status_is_read_as_the_text_says() {
        let mut d = vec![1, 3, 0b111, 1, 4, 0, 0, 2];
        d.extend([0; 12]);
        d.extend(7u32.to_be_bytes());
        let st = RecallStatus::decode(&d).unwrap();
        assert_eq!(st, RecallStatus { under_way: true, question: Question::Waits, result: 4, samples_missing: 2, recalls: 7, lamps: None });
        assert_eq!(st.trouble().unwrap(), "the Wishes data was damaged and not used; 2 samples are not on this DN2");
        assert_eq!(RecallStatus { result: 2, ..Default::default() }.trouble(), None);
        assert!(RecallStatus::decode(&d[..23]).is_none());
        assert_eq!(RecallStatus::decode(&[&d[..], &[9, 9]].concat()), Some(st), "a later answer only gets longer");
        let lamps = |b: [u8; 4]| RecallStatus::decode(&[&d[..], &b].concat()).unwrap();
        assert_eq!(lamps([2, 1, 3, 0]).lamps, Some(LampBox { state: 2, no: 1, missing: 3 }));
        assert!(lamps([2, 0, 3, 0]).trouble().unwrap().ends_with("3 machines or effects miss their lamps"));
        let away: Vec<(u8, u8)> = (0..6).flat_map(|s| (0..4).map(move |n| (s, n))).filter(|&(s, n)| lamps([s, n, 1, 0]).another_project()).collect();
        assert_eq!(away, [(4, 1), (4, 2), (4, 3), (5, 0), (5, 1), (5, 2), (5, 3)]);
        assert!(!st.another_project(), "a build that does not tell");
        assert_eq!(recall_status(&mut Fake(d, 2), &mut Seq::new()).unwrap(), None, "status 2: an older firmware");
    }

    #[test]
    fn the_requests_are_these_four() {
        let body = |r: RecallRequest| frame::unpack7(&r.bytes()[6..r.bytes().len() - 1]);
        assert_eq!(body(RecallRequest::build_info(0x0102)), [1, 2, 33]);
        assert_eq!(body(RecallRequest::status(0x0102)), [1, 2, 90, 3]);
        assert_eq!(body(RecallRequest::lamps(0x0102)), [1, 2, 84, 0]);
        assert_eq!(body(RecallRequest::lamp_genies(0x0102, 5, 8)), [1, 2, 84, 3, 5, 8]);
        assert_eq!(body(RecallRequest::lamp_wide(0x0102, 8)), [1, 2, 84, 4, 8]);
    }
}
