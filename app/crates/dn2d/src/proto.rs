// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The socket protocol between dn2d and its clients (design/dn2d.md, IPC a).
//! Frame = `u32 LE length` + `u8 kind` + payload; the length counts kind + payload.

use crate::recall::News;
use std::io::{self, Read, Write};

/// 2: Total Recall (RECALL_COPY, RECALL_LOAD, RECALL_CANCEL, RECALL).
pub const VERSION: u16 = 4;
/// The largest frame either side accepts (kind + payload).
pub const MAX_FRAME: usize = 64 * 1024;

const HELLO: u8 = 0x01;
const SUBSCRIBE: u8 = 0x02;
const SEND: u8 = 0x03;
const AUDIO: u8 = 0x04;
const STATUS: u8 = 0x05;
const RECALL_COPY: u8 = 0x06;
const RECALL_LOAD: u8 = 0x07;
const RECALL_CANCEL: u8 = 0x08;
const WELCOME: u8 = 0x81;
const DEVICE: u8 = 0x82;
const BODY: u8 = 0x83;
const SENT: u8 = 0x84;
const AUDIO_STATE: u8 = 0x85;
const STATUS_TEXT: u8 = 0x86;
const REFUSED: u8 = 0x87;
const RECALL: u8 = 0x88;

/// The end of dn2d's refusal of a second program: "<holder> holds the DN2".
const HOLDS: &str = " holds the DN2";

/// What dn2d answers a client of another program than the holder (`Msg::Refused`), and what the Wishes app shows.
pub fn holds_text(holder: &str) -> String {
    format!("{holder}{HOLDS}")
}

/// The holder named in a refusal or in an error that carries one ("dn2d refused: Fades holds the DN2" -> "Fades").
pub fn holder_in(text: &str) -> Option<&str> {
    let t = text.split_once(HOLDS)?.0;
    let t = t.rsplit_once("dn2d refused: ").map_or(t, |(_, h)| h);
    (!t.is_empty()).then_some(t)
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Msg {
    // client -> dn2d
    Hello { version: u16, name: String },
    Subscribe(bool),
    /// One body for EP 0x02; dn2d answers with `Sent` carrying the same id.
    Send { id: u32, body: Vec<u8> },
    Audio(bool),
    Status,
    /// Copy the DN2's project; the news say where it is. `into`: dn2d files the copy there too, also when the client has
    /// left by then (a song saved just before its host closes).
    /// `after_load`: the client loaded a project before: no copy if the DN2 went back to another one at its missing-lamps box.
    RecallCopy { after_load: bool, into: Option<String> },
    /// Load the project in this file. `cut_ok`: the person said yes to losing what this DN2 does not take.
    /// `host_tempo`: the client's host drives the DN2's tempo.
    RecallLoad { cut_ok: bool, host_tempo: bool, file: String },
    RecallCancel,
    // dn2d -> client
    Welcome { version: u16, pid: u32, shm: String, device: Option<String> },
    Device(Option<String>),
    Body(Vec<u8>),
    Sent { id: u32, error: Option<String> },
    AudioState { streaming: bool, error: Option<String> },
    StatusText(String),
    Refused(String),
    /// `mine`: about this client's own request (dn2d tells everyone, one job at a time).
    Recall { mine: bool, news: News },
}

fn opt_text(s: &Option<String>) -> &[u8] {
    s.as_deref().unwrap_or("").as_bytes()
}

fn text(b: &[u8]) -> Result<String, String> {
    String::from_utf8(b.to_vec()).map_err(|_| "text is not UTF-8".to_string())
}

fn opt(b: &[u8]) -> Result<Option<String>, String> {
    text(b).map(|s| (!s.is_empty()).then_some(s))
}

fn flag(b: &[u8]) -> Result<bool, String> {
    match b {
        [0] => Ok(false),
        [1] => Ok(true),
        _ => Err("a flag is one byte 0 or 1".into()),
    }
}

fn u16_at(b: &[u8]) -> Result<u16, String> {
    b.get(..2).map(|x| u16::from_le_bytes([x[0], x[1]])).ok_or_else(|| "short frame".to_string())
}

fn u32_at(b: &[u8]) -> Result<u32, String> {
    b.get(..4).map(|x| u32::from_le_bytes([x[0], x[1], x[2], x[3]])).ok_or_else(|| "short frame".to_string())
}

impl Msg {
    /// The whole frame, length included.
    pub fn encode(&self) -> Vec<u8> {
        let mut p = Vec::new();
        let kind = match self {
            Msg::Hello { version, name } => {
                p.extend_from_slice(&version.to_le_bytes());
                p.extend_from_slice(name.as_bytes());
                HELLO
            }
            Msg::Subscribe(on) => {
                p.push(*on as u8);
                SUBSCRIBE
            }
            Msg::Send { id, body } => {
                p.extend_from_slice(&id.to_le_bytes());
                p.extend_from_slice(body);
                SEND
            }
            Msg::Audio(on) => {
                p.push(*on as u8);
                AUDIO
            }
            Msg::Status => STATUS,
            Msg::RecallCopy { after_load, into } => {
                p.push(*after_load as u8);
                p.extend_from_slice(into.as_deref().unwrap_or("").as_bytes());
                RECALL_COPY
            }
            Msg::RecallLoad { cut_ok, host_tempo, file } => {
                p.extend([*cut_ok as u8, *host_tempo as u8]);
                p.extend_from_slice(file.as_bytes());
                RECALL_LOAD
            }
            Msg::RecallCancel => RECALL_CANCEL,
            Msg::Recall { mine, news } => {
                let (kind, text) = news.encode();
                p.push(*mine as u8);
                p.push(kind);
                p.extend_from_slice(text.as_bytes());
                RECALL
            }
            Msg::Welcome { version, pid, shm, device } => {
                p.extend_from_slice(&version.to_le_bytes());
                p.extend_from_slice(&pid.to_le_bytes());
                p.push(shm.len().min(255) as u8);
                p.extend_from_slice(&shm.as_bytes()[..shm.len().min(255)]);
                p.extend_from_slice(opt_text(device));
                WELCOME
            }
            Msg::Device(d) => {
                p.extend_from_slice(opt_text(d));
                DEVICE
            }
            Msg::Body(b) => {
                p.extend_from_slice(b);
                BODY
            }
            Msg::Sent { id, error } => {
                p.extend_from_slice(&id.to_le_bytes());
                p.push(error.is_none() as u8);
                p.extend_from_slice(opt_text(error));
                SENT
            }
            Msg::AudioState { streaming, error } => {
                p.push(*streaming as u8);
                p.extend_from_slice(opt_text(error));
                AUDIO_STATE
            }
            Msg::StatusText(t) => {
                p.extend_from_slice(t.as_bytes());
                STATUS_TEXT
            }
            Msg::Refused(t) => {
                p.extend_from_slice(t.as_bytes());
                REFUSED
            }
        };
        let mut f = Vec::with_capacity(5 + p.len());
        f.extend_from_slice(&((1 + p.len()) as u32).to_le_bytes());
        f.push(kind);
        f.extend_from_slice(&p);
        f
    }

    /// One frame's kind + payload (the length already taken off).
    pub fn decode(frame: &[u8]) -> Result<Msg, String> {
        let (&kind, p) = frame.split_first().ok_or("empty frame")?;
        Ok(match kind {
            HELLO => Msg::Hello { version: u16_at(p)?, name: text(&p[2..])? },
            SUBSCRIBE => Msg::Subscribe(flag(p)?),
            SEND => Msg::Send { id: u32_at(p)?, body: p[4..].to_vec() },
            AUDIO => Msg::Audio(flag(p)?),
            STATUS if p.is_empty() => Msg::Status,
            RECALL_COPY => Msg::RecallCopy { after_load: flag(p.get(..1).ok_or("short frame")?)?, into: Some(text(&p[1..])?).filter(|f| !f.is_empty()) },
            RECALL_LOAD => Msg::RecallLoad { cut_ok: flag(p.get(..1).ok_or("short frame")?)?, host_tempo: flag(p.get(1..2).ok_or("short frame")?)?, file: text(&p[2..])? },
            RECALL_CANCEL if p.is_empty() => Msg::RecallCancel,
            RECALL => Msg::Recall { mine: flag(p.get(..1).ok_or("short frame")?)?, news: News::decode(*p.get(1).ok_or("short frame")?, text(&p[2..])?)? },
            WELCOME => {
                let (version, pid) = (u16_at(p)?, u32_at(p.get(2..).unwrap_or(&[]))?);
                let n = *p.get(6).ok_or("short frame")? as usize;
                let shm = p.get(7..7 + n).ok_or("short frame")?;
                Msg::Welcome { version, pid, shm: text(shm)?, device: opt(&p[7 + n..])? }
            }
            DEVICE => Msg::Device(opt(p)?),
            BODY => Msg::Body(p.to_vec()),
            SENT => {
                let id = u32_at(p)?;
                let ok = flag(p.get(4..5).ok_or("short frame")?)?;
                let why = text(&p[5..])?;
                Msg::Sent { id, error: (!ok).then_some(why) }
            }
            AUDIO_STATE => {
                let streaming = flag(p.get(..1).ok_or("short frame")?)?;
                Msg::AudioState { streaming, error: opt(&p[1..])? }
            }
            STATUS_TEXT => Msg::StatusText(text(p)?),
            REFUSED => Msg::Refused(text(p)?),
            k => return Err(format!("unknown frame kind {k:#04x}")),
        })
    }
}

/// Write one message (blocking).
pub fn write_msg(w: &mut impl Write, m: &Msg) -> io::Result<()> {
    w.write_all(&m.encode())
}

/// Read one message (blocking). `Ok(None)` = the other side closed between frames.
pub fn read_msg(r: &mut impl Read) -> io::Result<Option<Msg>> {
    let mut len = [0u8; 4];
    match r.read_exact(&mut len) {
        Ok(()) => {}
        Err(e) if e.kind() == io::ErrorKind::UnexpectedEof => return Ok(None),
        Err(e) => return Err(e),
    }
    let n = u32::from_le_bytes(len) as usize;
    if n == 0 || n > MAX_FRAME {
        return Err(io::Error::new(io::ErrorKind::InvalidData, format!("frame of {n} B (1..={MAX_FRAME})")));
    }
    let mut f = vec![0u8; n];
    r.read_exact(&mut f)?;
    Msg::decode(&f).map(Some).map_err(|e| io::Error::new(io::ErrorKind::InvalidData, e))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn all() -> Vec<Msg> {
        vec![
            Msg::Hello { version: VERSION, name: "dn2app link".into() },
            Msg::Subscribe(true),
            Msg::Subscribe(false),
            Msg::Send { id: 7, body: vec![0xe1, 2, 0, 0] },
            Msg::Send { id: u32::MAX, body: vec![] },
            Msg::Audio(true),
            Msg::Status,
            Msg::Welcome { version: VERSION, pid: 4242, shm: "/dn2d.501".into(), device: Some("Digitone II NAME".into()) },
            Msg::Welcome { version: VERSION, pid: 1, shm: "/x".into(), device: None },
            Msg::Device(None),
            Msg::Device(Some("Digitone II".into())),
            Msg::Body(vec![0xe0; 34]),
            Msg::Sent { id: 3, error: None },
            Msg::Sent { id: 4, error: Some("USB write on EP 0x02: stall".into()) },
            Msg::AudioState { streaming: true, error: None },
            Msg::AudioState { streaming: false, error: Some("no DN2".into()) },
            Msg::StatusText("DN2: none\naudio: off".into()),
            Msg::Refused("protocol 2, dn2d speaks 1".into()),
            Msg::RecallCopy { after_load: true, into: None },
            Msg::RecallCopy { after_load: false, into: Some("/a b/d.dn2r".into()) },
            Msg::RecallLoad { cut_ok: true, host_tempo: false, file: "/a b/c.dn2r".into() },
            Msg::RecallCancel,
            Msg::Recall { mine: true, news: News::Copying },
            Msg::Recall { mine: true, news: News::Loading },
            Msg::Recall { mine: true, news: News::Asking },
            Msg::Recall { mine: true, news: News::Copied { file: "/x".into() } },
            Msg::Recall { mine: true, news: News::Loaded { same: true, snapshot: None, missing: None } },
            Msg::Recall { mine: true, news: News::Loaded { same: false, snapshot: Some("/y".into()), missing: Some("1 sample".into()) } },
            Msg::Recall { mine: true, news: News::Cancelled { snapshot: "/z".into() } },
            Msg::Recall { mine: true, news: News::Failed("why".into()) },
            Msg::Recall { mine: true, news: News::Busy },
            Msg::Recall { mine: false, news: News::Off },
            Msg::Recall { mine: false, news: News::WouldCut },
            Msg::Recall { mine: true, news: News::AnotherProject },
        ]
    }

    #[test]
    fn every_message_round_trips() {
        for m in all() {
            let f = m.encode();
            assert_eq!(u32::from_le_bytes([f[0], f[1], f[2], f[3]]) as usize, f.len() - 4);
            assert_eq!(Msg::decode(&f[4..]).unwrap(), m);
        }
    }

    #[test]
    fn a_stream_of_frames_splits_at_the_lengths() {
        let mut bytes = Vec::new();
        for m in all() {
            write_msg(&mut bytes, &m).unwrap();
        }
        let mut r = std::io::Cursor::new(bytes);
        let mut got = Vec::new();
        while let Some(m) = read_msg(&mut r).unwrap() {
            got.push(m);
        }
        assert_eq!(got, all());
    }

    #[test]
    fn bad_frames_are_errors() {
        // a length of 0, a length over the limit, a truncated frame
        assert!(read_msg(&mut std::io::Cursor::new(vec![0, 0, 0, 0])).is_err());
        let big = ((MAX_FRAME + 1) as u32).to_le_bytes().to_vec();
        assert!(read_msg(&mut std::io::Cursor::new(big)).is_err());
        let mut cut = Msg::Body(vec![1, 2, 3]).encode();
        cut.pop();
        assert!(read_msg(&mut std::io::Cursor::new(cut)).is_err());
        assert!(Msg::decode(&[0x55]).is_err(), "unknown kind");
        assert!(Msg::decode(&[0x02, 7]).is_err(), "a flag must be 0 or 1");
        assert!(Msg::decode(&[0x84, 1, 0]).is_err(), "short SENT");
        assert!(Msg::decode(&[0x86, 0xff, 0xfe]).is_err(), "not UTF-8");
        assert!(Msg::decode(&[]).is_err());
        // a clean end between frames is not an error
        assert_eq!(read_msg(&mut std::io::Cursor::new(Vec::<u8>::new())).unwrap(), None);
    }
}
