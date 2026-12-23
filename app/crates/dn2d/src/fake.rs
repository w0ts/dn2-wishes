// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A fake DN2 for tests and `dn2d --fake`: no USB at all.
//! - messages: a body starting `ff` is answered with every byte inverted (as the DN2's queue B does); every body sent
//!   is recorded; `FakeControl::inject` delivers a body as if the DN2 had sent it; `unplug` / `plug`.
//! - audio: 42 channels of `fake_sample(channel, frame)`, 24 blocks of 7 frames per "transfer", paced at 48 kHz.

use crate::backend::{Backend, Deliver, FromDevice};
use crate::firmware::{Firmware, Kind, Told};
use crate::fake_sync::FakeSync;
use crate::follow::Allow;
use crate::shm::{RingWriter, CHANNELS};
use crate::stream::Stream;
use obusb::pipe::BlockSink;
use obclient::recall_wire::{answer_bodies, state_body};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};
use wishmidi::recall::{LampBox, Question, RecallStatus};

pub const FAKE_NAME: &str = "Fake DN2";
/// Frames per fake transfer (24 blocks of 7, as the real pipe's default).
pub const FAKE_TRANSFER: usize = 168;

/// Channel `ch` of the fake's frame `n` (counted from the first frame the fake ever produced): a ramp per channel,
/// so a reader can check order and continuity.
pub fn fake_sample(ch: usize, n: u64) -> f32 {
    ((n % 4096) as f32 / 4096.0 - 0.5) * (1.0 - ch as f32 / 64.0)
}

#[derive(Default)]
struct Shared {
    present: AtomicBool,
    deliver: Mutex<Option<Deliver>>,
    sent: Mutex<Vec<Vec<u8>>>,
    audio_starts: AtomicU64,
    frames: AtomicU64,
    project: Mutex<FakeProject>,
    /// Play clicks from a sequencer that follows our messages, instead of the ramps.
    sequencer: AtomicBool,
    /// (messages, bad ones, starts)
    heard: Mutex<(u64, u64, u64)>,
    held: AtomicU64,
}

/// What the fake does with a SET.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub enum OnSet {
    #[default]
    Load,
    /// As stock with data it does not like: not a word.
    Silence,
    /// Somebody answers NO on the DN2.
    No,
    /// The DN2 shows its question until `FakeControl::answer`.
    Ask,
}

/// The fake's project and its side of a recall (design/capture-recall-results.md). No project: GET is not answered.
#[derive(Default)]
struct FakeProject {
    wire: Option<Vec<u8>>,
    /// The active kit (the whole object). None: a kit request is not answered.
    kit: Option<Vec<u8>>,
    on_set: OnSet,
    ready: bool,
    set: Vec<u8>,
    answers: u32,
    /// Its firmware takes trailers and says so.
    ours: bool,
    /// Its firmware: stock (the default), Wishes 1.1.x (`FakeControl::wishes_11`) or, with `ours`, Wishes 2.0.
    wishes: bool,
    mute: bool,
    status: RecallStatus,
}

impl FakeProject {
    /// The question's end, or a load without one.
    fn answer(&mut self, yes: bool) -> Vec<Vec<u8>> {
        self.status.question = if yes { Question::Yes } else { Question::No };
        if !yes {
            return vec![state_body(3), state_body(1)];
        }
        self.wire = Some(std::mem::take(&mut self.set));
        self.status.recalls += 1;
        vec![state_body(2)]
    }

    fn on_body(&mut self, b: &[u8]) -> Vec<Vec<u8>> {
        if b.len() < 29 || b[0] != 0xe1 {
            return Vec::new();
        }
        match (b[14], b[15]) {
            (0x20, 0x0e) => self.kit.as_deref().and_then(|k| obclient::body::kit_bodies(k).ok()).unwrap_or_default(),
            (0x20, 0x1d) => {
                self.answers += 1;
                self.wire.as_deref().map(|w| answer_bodies(self.answers, w)).unwrap_or_default()
            }
            (0x50, 0x00) if b[28] == 0x04 => vec![state_body(6)],
            (0x50, 0x00) => {
                self.ready = b[28] == 0x0b;
                self.set.clear();
                vec![state_body(if self.ready { 0x0b } else { 1 })]
            }
            (0x10, 0x1d) if self.ready => {
                self.set.extend_from_slice(&b[28..]);
                let total = u32::from_be_bytes([b[18] & 0x7f, b[19], b[20], b[21]]) as usize;
                if self.set.len() < total || self.on_set == OnSet::Silence {
                    return Vec::new();
                }
                self.ready = false;
                match self.on_set {
                    OnSet::Ask => {
                        self.status.question = Question::Waits;
                        Vec::new()
                    }
                    other => self.answer(other != OnSet::No),
                }
            }
            _ => Vec::new(),
        }
    }
}

/// The test's handle on the fake.
#[derive(Clone)]
pub struct FakeControl(Arc<Shared>);

impl FakeControl {
    /// The fake's active kit, as `dn2app --save-kit` wrote it.
    pub fn set_kit(&self, raw: Vec<u8>) {
        self.0.project.lock().unwrap_or_else(|p| p.into_inner()).kit = Some(raw);
    }

    /// The fake's project (both layers, as on the wire).
    pub fn set_project(&self, wire: &[u8], on_set: OnSet) {
        let mut p = self.0.project.lock().unwrap_or_else(|p| p.into_inner());
        (p.wire, p.on_set) = (Some(wire.to_vec()), on_set);
    }

    /// Its firmware takes trailers, and the next recall finds this many samples missing.
    pub fn take_trailers(&self, samples_missing: u16) {
        let mut p = self.0.project.lock().unwrap_or_else(|p| p.into_inner());
        (p.ours, p.status.samples_missing) = (true, samples_missing);
    }

    /// Its firmware is a Wishes that does not take trailers (1.1.x).
    pub fn wishes_11(&self) {
        let mut p = self.0.project.lock().unwrap_or_else(|p| p.into_inner());
        (p.ours, p.wishes) = (false, true);
    }

    /// Its missing-lamps box, as command 90 op 3 tells it; `None` = its firmware stops telling anything.
    pub fn lamp_box(&self, b: Option<(u8, u8)>) {
        let mut p = self.0.project.lock().unwrap_or_else(|p| p.into_inner());
        p.mute = b.is_none();
        p.status.lamps = b.map(|(state, no)| LampBox { state, no, missing: 1 });
    }

    /// Somebody answers the question on the DN2.
    pub fn answer(&self, yes: bool) {
        let bodies = self.0.project.lock().unwrap_or_else(|p| p.into_inner()).answer(yes);
        bodies.into_iter().for_each(|b| {
            self.inject(b);
        });
    }

    pub fn project(&self) -> Option<Vec<u8>> {
        self.0.project.lock().unwrap_or_else(|p| p.into_inner()).wire.clone()
    }

    /// Deliver `body` as if the DN2 sent it. False if no link is open.
    pub fn inject(&self, body: Vec<u8>) -> bool {
        match self.0.deliver.lock().unwrap_or_else(|p| p.into_inner()).as_mut() {
            Some(d) => {
                d(FromDevice::Body(body));
                true
            }
            None => false,
        }
    }

    /// The DN2 leaves: the open link fails, `open` finds nothing.
    pub fn unplug(&self) {
        self.0.present.store(false, Relaxed);
        if let Some(d) = self.0.deliver.lock().unwrap_or_else(|p| p.into_inner()).as_mut() {
            d(FromDevice::Failed("fake DN2 unplugged".into()));
        }
    }

    pub fn plug(&self) {
        self.0.present.store(true, Relaxed);
    }

    /// Every body clients sent, in order.
    pub fn sent(&self) -> Vec<Vec<u8>> {
        self.0.sent.lock().unwrap_or_else(|p| p.into_inner()).clone()
    }

    /// From the next stream on: a sequencer that follows the host and clicks on every quarter note.
    pub fn use_sequencer(&self) {
        self.0.sequencer.store(true, Relaxed);
    }

    /// What that sequencer got: (messages, bad ones, starts).
    pub fn heard(&self) -> (u64, u64, u64) {
        *self.0.heard.lock().unwrap_or_else(|p| p.into_inner())
    }

    /// The state it is held in; in 2 and 3 a real DN2's own PLAY and STOP do nothing.
    pub fn held(&self) -> u64 {
        self.0.held.load(Relaxed)
    }

    pub fn audio_starts(&self) -> u64 {
        self.0.audio_starts.load(Relaxed)
    }

    /// Frames the fake produced so far.
    pub fn frames(&self) -> u64 {
        self.0.frames.load(Relaxed)
    }
}

pub struct FakeBackend {
    s: Arc<Shared>,
    audio: Option<(Arc<AtomicBool>, JoinHandle<()>)>,
}

impl FakeBackend {
    /// A fake that is plugged in.
    pub fn new() -> (FakeBackend, FakeControl) {
        let s = Arc::new(Shared::default());
        s.present.store(true, Relaxed);
        (FakeBackend { s: s.clone(), audio: None }, FakeControl(s))
    }
}

/// OUT transfers in flight, as the real pipe.
const OUT_QUEUE: usize = 4;

fn run_audio(w: RingWriter, s: Arc<Shared>, stop: Arc<AtomicBool>) {
    let mut w = Stream::new(w, Allow::SongAndPulse);
    let mut seq = s.sequencer.load(Relaxed).then(|| FakeSync::new(16));
    let mut made = Vec::new();
    let send = |w: &mut Stream, seq: &mut Option<FakeSync>| {
        w.out_begin(Duration::ZERO);
        for _ in 0..FAKE_TRANSFER / 7 {
            let mut p = [0; obusb::audio::PRIVATE_LEN];
            let mark = w.out_private(&mut p);
            if let Some(q) = seq {
                q.feed(mark, p);
            }
        }
    };
    (0..OUT_QUEUE).for_each(|_| send(&mut w, &mut seq));
    let mut buf = vec![0.0f32; FAKE_TRANSFER * CHANNELS];
    let start = Instant::now();
    let mut done = 0u64;
    let mut left = None;
    loop {
        if stop.load(Relaxed) {
            // as the pipe's 60 ms
            let n = left.get_or_insert_with(|| if w.leaving() { 17 } else { 0 });
            if *n == 0 {
                break;
            }
            *n -= 1;
        }
        let n0 = s.frames.load(Relaxed);
        for k in 0..FAKE_TRANSFER {
            for ch in 0..CHANNELS {
                buf[k * CHANNELS + ch] = fake_sample(ch, n0 + k as u64);
            }
        }
        if let Some(q) = &mut seq {
            while made.len() < buf.len() {
                q.period(&mut made);
            }
            let n = buf.len();
            buf.copy_from_slice(&made[..n]);
            made.drain(..n);
            *s.heard.lock().unwrap_or_else(|p| p.into_inner()) = (q.messages, q.bad, q.starts);
            s.held.store(q.state as u64, Relaxed);
        }
        // as the pipe does: blocks of 7, then the transfer's stamp, then the next OUT transfer
        for b in 0..FAKE_TRANSFER / 7 {
            w.frames(&buf[b * 7 * CHANNELS..(b + 1) * 7 * CHANNELS], 7);
        }
        w.transfer_end(Instant::now());
        send(&mut w, &mut seq);
        s.frames.store(n0 + FAKE_TRANSFER as u64, Relaxed);
        done += FAKE_TRANSFER as u64;
        let due = start + Duration::from_secs_f64(done as f64 / 48_000.0);
        if let Some(wait) = due.checked_duration_since(Instant::now()) {
            std::thread::sleep(wait);
        }
    }
}

struct FakeFirmware(Arc<Shared>, bool);

impl Firmware for FakeFirmware {
    fn ask(&mut self) {
        self.1 = true;
    }

    fn told(&mut self) -> Option<Told> {
        let p = self.0.project.lock().unwrap_or_else(|p| p.into_inner());
        let kind = match (p.ours, p.wishes) {
            (true, _) => Kind::Wishes { version: Some("2.0.0".into()) },
            (false, true) => Kind::Wishes { version: Some("1.1.1".into()) },
            _ => Kind::Stock,
        };
        std::mem::take(&mut self.1).then(|| Told { takes_trailers: p.ours, status: (p.ours && !p.mute).then_some(p.status), kind })
    }

    fn done(&mut self) {
        self.1 = false;
    }
}

impl Backend for FakeBackend {
    fn kind(&self) -> &'static str {
        "fake"
    }

    fn firmware(&self) -> Box<dyn Firmware> {
        Box::new(FakeFirmware(self.s.clone(), false))
    }

    fn open(&mut self, deliver: Deliver) -> Result<Option<String>, String> {
        if !self.s.present.load(Relaxed) {
            return Ok(None);
        }
        *self.s.deliver.lock().unwrap_or_else(|p| p.into_inner()) = Some(deliver);
        Ok(Some(FAKE_NAME.into()))
    }

    fn send(&mut self, body: &[u8]) -> Result<(), String> {
        if !obusb::transport::write_len_ok(body.len()) {
            return Err(format!("refused: a {}-byte body (USB writes are 1..1023 B, not 512)", body.len()));
        }
        self.s.sent.lock().unwrap_or_else(|p| p.into_inner()).push(body.to_vec());
        if body[0] == 0xff {
            let echo = body.iter().map(|b| !b).collect();
            if let Some(d) = self.s.deliver.lock().unwrap_or_else(|p| p.into_inner()).as_mut() {
                d(FromDevice::Body(echo));
            }
        }
        let answers = self.s.project.lock().unwrap_or_else(|p| p.into_inner()).on_body(body);
        if let Some(d) = self.s.deliver.lock().unwrap_or_else(|p| p.into_inner()).as_mut() {
            answers.into_iter().for_each(|b| d(FromDevice::Body(b)));
        }
        Ok(())
    }

    fn close(&mut self) {
        self.stop_audio();
        *self.s.deliver.lock().unwrap_or_else(|p| p.into_inner()) = None;
    }

    fn start_audio(&mut self, writer: RingWriter, log: &mut dyn FnMut(String)) -> Result<(), String> {
        let stop = Arc::new(AtomicBool::new(false));
        let (s, st) = (self.s.clone(), stop.clone());
        let t = std::thread::Builder::new().name("dn2d-fake-audio".into()).spawn(move || run_audio(writer, s, st)).map_err(|e| e.to_string())?;
        self.s.audio_starts.fetch_add(1, Relaxed);
        self.audio = Some((stop, t));
        log("audio: fake DN2 streaming".into());
        Ok(())
    }

    fn stop_audio(&mut self) -> Option<String> {
        let (stop, t) = self.audio.take()?;
        stop.store(true, Relaxed);
        let _ = t.join();
        None
    }

    fn audio_alive(&self) -> bool {
        self.audio.as_ref().is_some_and(|(_, t)| !t.is_finished())
    }

    fn audio_status(&self) -> Option<String> {
        Some(format!("fake: {} frames, {} starts", self.s.frames.load(Relaxed), self.s.audio_starts.load(Relaxed)))
    }

    fn transfer_frames(&self) -> u32 {
        if self.audio.is_some() { FAKE_TRANSFER as u32 } else { 0 }
    }
}

impl Drop for FakeBackend {
    fn drop(&mut self) {
        self.close();
    }
}
