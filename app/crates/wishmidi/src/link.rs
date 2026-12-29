// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `WishesLink`: the DN2's MIDI port, read-only, and the GET loop that fetches a record.
//!
//! Port rule (dn2-wishes `tools/dn2tools/src/dn2tools/unit.py`): the first output port and the first input port whose
//! name contains "Elektron Digitone II", case blind. `open_named` takes another substring.
//! The unit answers over USB only (not its DIN ports), and only a dn2-wishes build answers (stock ignores the SysEx).

use crate::frame::{self, Reply};
use crate::live::{self, LiveRequest};
use crate::record::{self, Decoded};
use crate::request::{Request, CMD_GET};
use crate::storage::{self, StorageRequest, StorageWire};
use crate::usbmode::{self, UsbModeReply, UsbModeRequest};
use crate::platform;
use midir::{Ignore, MidiInput, MidiInputConnection, MidiInputPort, MidiOutput, MidiOutputPort};
use crate::tap::{Out, Tap};
use obclient::wishes::Link;
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Duration, Instant};

pub const DEFAULT_PORT: &str = "Elektron Digitone II";
/// One reply must arrive within this, else the request is asked again (a GET is idempotent).
pub const REPLY_TIMEOUT: Duration = Duration::from_millis(1000);
/// Asks of one request when nothing answers.
pub const TRIES: u32 = 3;
/// Status 5 ("being read from the +Drive, ask again"): the pause before the next ask, and how many asks.
pub const AGAIN_PAUSE: Duration = Duration::from_millis(60);
pub const AGAIN_MAX: u32 = 100;

/// GET's statuses (`store.c` get_rx): 0 ok, 1 bad arguments (or an offset past the end), 3 no sound in RAM and no
/// cell on the +Drive holds it, 5 ask again.
pub const ST_OK: u8 = 0;
pub const ST_BAD: u8 = 1;
pub const ST_NOT_HERE: u8 = 3;
pub const ST_AGAIN: u8 = 5;

#[derive(Debug)]
pub enum Error {
    /// No input or output port whose name holds the wanted text (the ports found are named).
    NoPort { want: String, outputs: Vec<String>, inputs: Vec<String> },
    Midi(String),
    /// Nothing answered `TRIES` times: stock firmware, USB CONFIG not USB MIDI/Overbridge, or the port is held.
    NoAnswer(String),
    /// The unit answered with a status the loop does not retry.
    Status { cmd: u8, status: u8 },
    /// The unit kept saying "ask again".
    Busy,
    /// No sound in RAM and no cell holds this record (status 3).
    NotHere,
    /// The pieces did not add up to the record the link names.
    Mismatch(String),
    /// A USB MODE answer that does not decode.
    BadReply(String),
}

impl std::fmt::Display for Error {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Error::NoPort { want, outputs, inputs } => write!(f, "no MIDI port with {want:?} in its name (outputs: {outputs:?}, inputs: {inputs:?})"),
            Error::Midi(e) => write!(f, "MIDI: {e}"),
            Error::NoAnswer(what) => write!(f, "no answer to {what}: stock firmware (it ignores this SysEx), USB CONFIG not USB MIDI / Overbridge, or another program holds the port"),
            Error::Status { cmd, status } => write!(f, "command {cmd} answered status {status}"),
            Error::Busy => write!(f, "the unit kept saying 'ask again' (status 5)"),
            Error::NotHere => write!(f, "no sound in RAM and no cell on the +Drive holds this record (status 3)"),
            Error::Mismatch(m) => write!(f, "{m}"),
            Error::BadReply(m) => write!(f, "{m}"),
        }
    }
}

impl std::error::Error for Error {}

/// One request out, its reply in. The real one is [`WishesLink`]; tests use a simulated unit.
pub trait Wire {
    /// `None`: nothing answered within the timeout.
    fn exchange(&mut self, req: &Request) -> Result<Option<Reply>, Error>;
    fn pause(&mut self, d: Duration) {
        std::thread::sleep(d);
    }
}

/// The send path of the USB MODE command: a separate trait from [`Wire`] on purpose, so code that is only given a
/// `Wire` (the read-only record loop) can never switch the unit's USB mode.
pub trait UsbModeWire {
    /// `None`: nothing answered within [`usbmode::REPLY_TIMEOUT`] (500 ms): stock or older firmware.
    fn exchange_usb_mode(&mut self, req: &UsbModeRequest) -> Result<Option<Reply>, Error>;
}

/// The send path of live control's allow-listed requests ([`LiveRequest`]: LIVE STATUS / ON / OFF, MIXER, MUTE SET,
/// CUE SET), a third trait so that code given only a `Wire` or a `UsbModeWire` can never send one.
pub trait LiveWire {
    /// `None`: nothing answered within [`LIVE_TIMEOUT`].
    fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error>;
}

/// A live request's answer comes in a few ms (the MIDI task answers it at once).
pub const LIVE_TIMEOUT: Duration = Duration::from_millis(500);

/// The DN2's MIDI port pair. Sends [`Request`]s (HELLO and GET) through [`Wire`], [`UsbModeRequest`]s only
/// through [`WishesLink::usb_mode`], and [`LiveRequest`]s only through [`LiveWire`].
pub struct WishesLink {
    out: Arc<Out>,
    /// The Launchpad's end, once [`WishesLink::share`]d.
    ear: Arc<Mutex<Option<Arc<Tap>>>>,
    // kept alive: the connection delivers the replies
    _input: MidiInputConnection<()>,
    rx: Receiver<Vec<u8>>,
    name: String,
    want: String,
    out_id: String,
    in_id: String,
    /// Pushes 91 (WISHES NOTICE) that came while a request waited or was drained: kept for [`PushWire::poll_pushes`].
    pushes: Vec<Reply>,
}

/// The receive side of the DN2's unasked pushes 91 (WISHES NOTICE, `wedit.rs`): nothing is sent through it.
pub trait PushWire {
    /// The pushes that came since the last call, waiting up to `wait` for the first one when none is kept.
    fn poll_pushes(&mut self, wait: Duration) -> Result<Vec<Reply>, Error>;
}

/// Pushes kept at most (the oldest go first): the DN2 sends one per 200 ms at most.
const PUSHES_KEPT: usize = 32;

/// One MIDI port as a scan saw it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PortInfo {
    pub id: String,
    pub name: String,
    pub online: bool,
}

/// The port to open: the first whose name holds `want` (case blind) among the ONLINE ones; when none is online, the
/// first match at all (never worse than before). The DN2 re-enumerates under a new name with each USB mode, and a dead
/// port of the old mode may still be listed beside the live one.
pub fn pick_port(ports: &[PortInfo], want: &str) -> Option<usize> {
    let w = want.to_lowercase();
    let hit = |p: &PortInfo| p.name.to_lowercase().contains(&w);
    ports.iter().position(|p| hit(p) && p.online).or_else(|| ports.iter().position(hit))
}

/// A scan: fresh clients, the ports they list, and the pair picked for `want`.
struct Scan {
    midi_out: MidiOutput,
    midi_in: MidiInput,
    out_ports: Vec<MidiOutputPort>,
    in_ports: Vec<MidiInputPort>,
    out_infos: Vec<PortInfo>,
    in_infos: Vec<PortInfo>,
}

impl Scan {
    /// Makes the port list current first (see `platform`): the run loop of THIS thread is spun before and after the
    /// clients are created.
    fn new() -> Result<Self, Error> {
        platform::pump_setup_changes();
        let midi_out = MidiOutput::new("dn2app wishes out").map_err(|e| Error::Midi(e.to_string()))?;
        let mut midi_in = MidiInput::new("dn2app wishes in").map_err(|e| Error::Midi(e.to_string()))?;
        midi_in.ignore(Ignore::None); // SysEx is ignored by default
        platform::pump_setup_changes();
        let out_ports = midi_out.ports();
        let in_ports = midi_in.ports();
        let info = |id: String, name: Result<String, _>| {
            let online = platform::port_online(&id);
            PortInfo { id, name: name.unwrap_or_default(), online }
        };
        let out_infos = out_ports.iter().map(|p| info(p.id(), midi_out.port_name(p))).collect();
        let in_infos = in_ports.iter().map(|p| info(p.id(), midi_in.port_name(p))).collect();
        Ok(Self { midi_out, midi_in, out_ports, in_ports, out_infos, in_infos })
    }

    fn pick(&self, want: &str) -> Option<(usize, usize)> {
        Some((pick_port(&self.out_infos, want)?, pick_port(&self.in_infos, want)?))
    }

    fn no_port(&self, want: &str) -> Error {
        let names = |v: &[PortInfo]| v.iter().map(|p| p.name.clone()).collect();
        Error::NoPort { want: want.to_string(), outputs: names(&self.out_infos), inputs: names(&self.in_infos) }
    }
}

/// The names of the MIDI ports (enumeration only: nothing is opened).
pub fn list_ports() -> Result<(Vec<String>, Vec<String>), Error> {
    let s = Scan::new()?;
    Ok((s.out_infos.into_iter().map(|p| p.name).collect(), s.in_infos.into_iter().map(|p| p.name).collect()))
}

impl WishesLink {
    pub fn open() -> Result<Self, Error> {
        Self::open_named(DEFAULT_PORT)
    }

    pub fn open_named(want: &str) -> Result<Self, Error> {
        Self::connect(Scan::new()?, want)
    }

    fn connect(scan: Scan, want: &str) -> Result<Self, Error> {
        let Some((io, ii)) = scan.pick(want) else { return Err(scan.no_port(want)) };
        let (out_id, in_id) = (scan.out_infos[io].id.clone(), scan.in_infos[ii].id.clone());
        let name = scan.out_infos[io].name.clone();
        let (tx, rx) = channel::<Vec<u8>>();
        // Replies are collected whole: a message may arrive in pieces; F0 starts one, F7 ends it.
        let mut acc: Vec<u8> = Vec::new();
        let ear: Arc<Mutex<Option<Arc<Tap>>>> = Arc::default();
        let tapped = Arc::clone(&ear);
        let hear = move |m: &[u8]| tapped.lock().unwrap_or_else(PoisonError::into_inner).as_ref().is_some_and(|t| t.hear(m));
        let input = scan
            .midi_in
            .connect(
                &scan.in_ports[ii],
                "dn2app wishes in",
                move |_, bytes, _| {
                    // a message that starts with another status byte (clock, a note, a CC) is not part of a SysEx: a
                    // long reply (a +Drive listing, several KB) can have the DN2's clock between its pieces
                    if bytes.first().is_some_and(|b| *b >= 0x80 && *b != 0xF0 && *b != frame::EOX) {
                        hear(bytes);
                        return;
                    }
                    if bytes.first() == Some(&0xF0) {
                        acc.clear();
                    }
                    acc.extend_from_slice(bytes);
                    if acc.last() == Some(&frame::EOX) {
                        let msg = std::mem::take(&mut acc);
                        if !hear(&msg) {
                            let _ = tx.send(msg);
                        }
                    }
                },
                (),
            )
            .map_err(|e| Error::Midi(e.to_string()))?;
        let out = scan.midi_out.connect(&scan.out_ports[io], "dn2app wishes out").map_err(|e| Error::Midi(e.to_string()))?;
        Ok(Self { out: Out::new(out), ear, _input: input, rx, name, want: want.to_string(), out_id, in_id, pushes: Vec::new() })
    }

    /// Scan again and connect to the port that is there now, dropping the old connection. After the DN2's USB
    /// re-enumeration the old handle is dead (and its port name is another one); this finds the live pair.
    pub fn reopen(&mut self) -> Result<(), Error> {
        let fresh = Self::connect(Scan::new()?, &self.want)?;
        *self = fresh;
        Ok(())
    }

    /// Reopen only when the port picked now is not the pair held (gone, offline, or another one): `Ok(true)` = reopened.
    /// `Err(NoPort)`: the unit's port is not there at all right now.
    pub fn ensure_current(&mut self) -> Result<bool, Error> {
        let scan = Scan::new()?;
        match scan.pick(&self.want) {
            None => Err(scan.no_port(&self.want)),
            Some((io, ii)) if scan.out_infos[io].id == self.out_id && scan.in_infos[ii].id == self.in_id && scan.out_infos[io].online => Ok(false),
            Some(_) => {
                *self = Self::connect(scan, &self.want.clone())?;
                Ok(true)
            }
        }
    }

    /// The Launchpad sends and hears through this port from now on (called again after every open: `tap` moves here).
    pub fn share(&self, tap: &Arc<Tap>) {
        let mut ear = self.ear.lock().unwrap_or_else(PoisonError::into_inner);
        if !ear.as_ref().is_some_and(|t| Arc::ptr_eq(t, tap)) {
            tap.set_out(&self.out);
            *ear = Some(Arc::clone(tap));
        }
    }

    pub fn port_name(&self) -> &str {
        &self.name
    }

    /// One USB MODE request (READ, SWITCH, SWITCH BACK), decoded. `Ok(None)`: no answer in 500 ms (not supported).
    /// Never retried here: a SWITCH must not be sent twice by a loop; the keeper decides.
    pub fn usb_mode(&mut self, req: &UsbModeRequest) -> Result<Option<UsbModeReply>, Error> {
        match self.exchange_usb_mode(req)? {
            None => Ok(None),
            Some(r) => usbmode::decode_reply(&r).map(Some).map_err(|e| Error::BadReply(e.to_string())),
        }
    }

    /// Like [`WishesLink::usb_mode`], but the port is made current first and a READ with no answer reopens the port and
    /// is asked once more (see [`exchange_usb_mode_reopening`]); a SWITCH is never asked twice.
    pub fn usb_mode_reopening(&mut self, req: &UsbModeRequest) -> Result<Option<UsbModeReply>, Error> {
        match exchange_usb_mode_reopening(self, req)? {
            None => Ok(None),
            Some(r) => usbmode::decode_reply(&r).map(Some).map_err(|e| Error::BadReply(e.to_string())),
        }
    }

    /// Replies that arrived unasked (stale ones from an earlier request) are dropped before a request goes out.
    fn drain(&mut self) {
        while let Ok(raw) = self.rx.try_recv() {
            self.keep_push(&raw);
        }
    }

    /// A frame that is a push 91 is kept (a stale reply is dropped, as before).
    fn keep_push(&mut self, raw: &[u8]) {
        if let Some(r) = frame::decode_reply(raw) {
            if r.cmd == crate::wedit::CMD_WEDIT_NOTICE {
                if self.pushes.len() >= PUSHES_KEPT {
                    self.pushes.remove(0);
                }
                self.pushes.push(r);
            }
        }
    }
}

impl Wire for WishesLink {
    fn exchange(&mut self, req: &Request) -> Result<Option<Reply>, Error> {
        self.drain();
        // the only send in this crate: a `Request` is HELLO or GET and nothing else (request.rs)
        self.out.send(req.bytes()).map_err(|e| Error::Midi(e.to_string()))?;
        let end = Instant::now() + REPLY_TIMEOUT;
        loop {
            let left = end.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(raw) => {
                    if let Some(r) = frame::decode_reply(&raw) {
                        if r.seq == req.seq() && r.cmd == req.cmd() {
                            return Ok(Some(r));
                        }
                    }
                }
                Err(RecvTimeoutError::Timeout) => return Ok(None),
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Midi("the input closed".into())),
            }
        }
    }
}

impl UsbModeWire for WishesLink {
    fn exchange_usb_mode(&mut self, req: &UsbModeRequest) -> Result<Option<Reply>, Error> {
        self.drain();
        // the only other send in this crate: a USB MODE request (usbmode.rs), never a Request
        self.out.send(req.bytes()).map_err(|e| Error::Midi(e.to_string()))?;
        let end = Instant::now() + usbmode::REPLY_TIMEOUT;
        loop {
            let left = end.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(raw) => {
                    if let Some(r) = frame::decode_reply(&raw) {
                        if r.seq == req.seq() && r.cmd == usbmode::CMD_USB_MODE {
                            return Ok(Some(r));
                        }
                    }
                }
                Err(RecvTimeoutError::Timeout) => return Ok(None),
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Midi("the input closed".into())),
            }
        }
    }
}

impl crate::recall::RecallWire for WishesLink {
    fn exchange_recall(&mut self, req: &crate::recall::RecallRequest) -> Result<Option<Reply>, Error> {
        self.drain();
        // the fourth send in this crate: BUILDINFO, the recall status or the lamps' (recall.rs), nothing else
        self.out.send(req.bytes()).map_err(|e| Error::Midi(e.to_string()))?;
        let end = Instant::now() + LIVE_TIMEOUT;
        loop {
            match self.rx.recv_timeout(end.saturating_duration_since(Instant::now())) {
                Ok(raw) => {
                    if let Some(r) = frame::decode_reply(&raw).filter(|r| req.answered_by(r)) {
                        return Ok(Some(r));
                    }
                    self.keep_push(&raw);
                }
                Err(RecvTimeoutError::Timeout) => return Ok(None),
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Midi("the input closed".into())),
            }
        }
    }
}

impl LiveWire for WishesLink {
    fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
        self.drain();
        // the third send in this crate: a LiveRequest (live.rs allow-list), nothing else
        self.out.send(req.bytes()).map_err(|e| Error::Midi(e.to_string()))?;
        let end = Instant::now() + LIVE_TIMEOUT;
        loop {
            let left = end.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(raw) => {
                    if let Some(r) = frame::decode_reply(&raw) {
                        if live::answers(&r, req) {
                            return Ok(Some(r));
                        }
                    }
                    self.keep_push(&raw);
                }
                Err(RecvTimeoutError::Timeout) => return Ok(None),
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Midi("the input closed".into())),
            }
        }
    }
}

impl PushWire for WishesLink {
    fn poll_pushes(&mut self, wait: Duration) -> Result<Vec<Reply>, Error> {
        if self.pushes.is_empty() && !wait.is_zero() {
            match self.rx.recv_timeout(wait) {
                Ok(raw) => self.keep_push(&raw),
                Err(RecvTimeoutError::Timeout) => {}
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Midi("the input closed".into())),
            }
        }
        self.drain();
        Ok(std::mem::take(&mut self.pushes))
    }
}

impl StorageWire for WishesLink {
    fn exchange_storage(&mut self, req: &StorageRequest) -> Result<Option<Vec<u8>>, Error> {
        self.drain();
        // the fourth send in this crate: a StorageRequest (storage.rs allow-list: List of a preset bank; storage_read.rs: open / read / close of one preset file; devname.rs: Device, the unit's name), nothing else
        self.out.send(req.bytes()).map_err(|e| Error::Midi(e.to_string()))?;
        let end = Instant::now() + storage::LIST_TIMEOUT;
        loop {
            let left = end.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(raw) => {
                    if storage::decode_api(&raw).is_some_and(|r| storage::answers(&r, req)) {
                        return Ok(Some(raw));
                    }
                }
                Err(RecvTimeoutError::Timeout) => return Ok(None),
                Err(RecvTimeoutError::Disconnected) => return Err(Error::Midi("the input closed".into())),
            }
        }
    }
}

impl crate::fastread::XferWire for WishesLink {
    fn exchange_xfer(&mut self, req: &crate::fastread::XferRequest) -> Result<Option<Reply>, String> {
        self.drain();
        // the sixth send in this crate: an XferRequest (fastread.rs: 101 STATUS, READ, STOP; never START), nothing else
        self.out.send(req.bytes()).map_err(|e| e.to_string())?;
        let end = Instant::now() + crate::fastread::XFER_TIMEOUT;
        loop {
            let left = end.saturating_duration_since(Instant::now());
            match self.rx.recv_timeout(left) {
                Ok(raw) => match frame::decode_reply(&raw) {
                    Some(r) if r.cmd == crate::fastusb::CMD_XFER && r.seq == req.seq() => return Ok(Some(r)),
                    _ => self.keep_push(&raw),
                },
                Err(RecvTimeoutError::Timeout) => return Ok(None),
                Err(RecvTimeoutError::Disconnected) => return Err("the input closed".into()),
            }
        }
    }
}

/// Is a port named like the DN2 (`want`, case blind; `DEFAULT_PORT` for the usual one) there now? Enumeration only:
/// nothing is opened. The name changes with the USB mode, so the app finds the port again by this.
pub fn port_present(want: &str) -> Result<bool, Error> {
    let (outs, ins) = list_ports()?;
    let w = want.to_lowercase();
    Ok(outs.iter().chain(ins.iter()).any(|n| n.to_lowercase().contains(&w)))
}

/// A wire that can find the unit's port again after its USB re-enumeration.
pub trait Reopen {
    /// Scan again and reconnect (see [`WishesLink::reopen`]).
    fn reopen(&mut self) -> Result<(), Error>;
    /// Reconnect only if the live port is not the one held; `Ok(true)` = reopened.
    fn ensure_current(&mut self) -> Result<bool, Error>;
}

impl Reopen for WishesLink {
    fn reopen(&mut self) -> Result<(), Error> {
        WishesLink::reopen(self)
    }
    fn ensure_current(&mut self) -> Result<bool, Error> {
        WishesLink::ensure_current(self)
    }
}

/// One USB MODE request over a wire that can be reopened. The port is made current first; a READ (idempotent) that
/// gets no answer reopens the port and is asked once more. A SWITCH or SWITCH BACK is NEVER asked twice here.
pub fn exchange_usb_mode_reopening<W: UsbModeWire + Reopen>(w: &mut W, req: &UsbModeRequest) -> Result<Option<Reply>, Error> {
    w.ensure_current()?;
    let first = w.exchange_usb_mode(req)?;
    if first.is_some() || req.op() != usbmode::OP_READ {
        return Ok(first);
    }
    w.reopen()?;
    w.exchange_usb_mode(req)
}

/// A sequence number counter, away from the other clients' ranges (travel.py starts at 0x700, dn2tools at 0x500).
/// Bit 15 stays clear: it is the link's "pause engine" bit (dn2-wishes `csrc/sampler/pause.c` `xfer_wants_pause`
/// reads it on every command of the channel), so after 0x7FFF the counter goes back to 1. The Launchpad's numbers are
/// skipped (`tap`).
pub struct Seq(u16);

impl Seq {
    pub fn new() -> Self {
        Seq(0x7A00)
    }
    pub fn next(&mut self) -> u16 {
        self.0 = (self.0.wrapping_add(1) & 0x7FFF).max(1);
        if crate::tap::LAUNCHPAD_SEQS.contains(&self.0) {
            self.0 = crate::tap::LAUNCHPAD_SEQS.end() + 1;
        }
        self.0
    }
}

impl Default for Seq {
    fn default() -> Self {
        Self::new()
    }
}

/// HELLO: the link protocol number the build answers with (reply data `u16 protocol`, then its numbers).
pub fn hello<W: Wire>(w: &mut W, seq: &mut Seq) -> Result<u16, Error> {
    let r = ask(w, &Request::hello(seq.next()), "HELLO")?;
    match r.data.get(..2) {
        Some(p) if r.status == ST_OK => Ok(u16::from_be_bytes([p[0], p[1]])),
        _ => Err(Error::Status { cmd: r.cmd, status: r.status }),
    }
}

/// One request, asked again up to `TRIES` times when nothing answers.
fn ask<W: Wire>(w: &mut W, req: &Request, what: &str) -> Result<Reply, Error> {
    for _ in 0..TRIES {
        if let Some(r) = w.exchange(req)? {
            return Ok(r);
        }
    }
    Err(Error::NoAnswer(what.to_string()))
}

/// GET the record `link` names, in chunks of 128 bytes, and check it against the link (length and hash).
pub fn fetch_record<W: Wire>(w: &mut W, seq: &mut Seq, link: &Link) -> Result<Vec<u8>, Error> {
    let mut out: Vec<u8> = Vec::new();
    let total = link.len as usize;
    while out.len() < total {
        let r = get_chunk(w, seq, link, out.len() as u16)?;
        let (Some(len), Some(off)) = (r.data.get(..2), r.data.get(2..4)) else {
            return Err(Error::Mismatch("a GET reply shorter than its 4-byte head".into()));
        };
        let (len, off) = (u16::from_be_bytes([len[0], len[1]]) as usize, u16::from_be_bytes([off[0], off[1]]) as usize);
        let chunk = &r.data[4..];
        if len != total || off != out.len() || chunk.is_empty() {
            return Err(Error::Mismatch(format!("a GET reply says {len} B at {off}; wanted {total} B at {} (chunk {} B)", out.len(), chunk.len())));
        }
        out.extend_from_slice(chunk);
    }
    out.truncate(total);
    if !record::matches(link, &out) {
        return Err(Error::Mismatch("the record does not match its link (length or hash)".into()));
    }
    Ok(out)
}

fn get_chunk<W: Wire>(w: &mut W, seq: &mut Seq, link: &Link, offset: u16) -> Result<Reply, Error> {
    for _ in 0..AGAIN_MAX {
        let r = ask(w, &Request::get(seq.next(), link, offset), "GET")?;
        match r.status {
            ST_OK => return Ok(r),
            ST_AGAIN => w.pause(AGAIN_PAUSE),
            ST_NOT_HERE => return Err(Error::NotHere),
            status => return Err(Error::Status { cmd: CMD_GET, status }),
        }
    }
    Err(Error::Busy)
}

/// The record `link` names, decoded.
pub fn read_decoded<W: Wire>(w: &mut W, seq: &mut Seq, link: &Link) -> Result<Decoded, Error> {
    let rec = fetch_record(w, seq, link)?;
    Ok(record::decode(*link, &rec))
}

#[cfg(test)]
mod tests {
    use super::*;

    const REC: &str = "0010000c0428480080325000c12e4000001100080a7f1e5a140101000013000c400048003f8050004000400000150014070d0000407f00145a80004000400000007f0002";

    fn rec() -> Vec<u8> {
        (0..REC.len() / 2).map(|i| u8::from_str_radix(&REC[2 * i..2 * i + 2], 16).unwrap()).collect()
    }

    fn link() -> Link {
        Link { version: 1, h0: 0x7087_26e7, h1: 0xea37_4603, len: 68 }
    }

    /// A simulated unit: GET from RAM in 128-byte chunks, with `again` status-5 answers first, and a few lost replies.
    struct Sim {
        rec: Option<Vec<u8>>,
        again: u32,
        lose: u32,
        sent: Vec<Vec<u8>>,
        paused: u32,
    }

    impl Sim {
        fn new(rec: Option<Vec<u8>>) -> Self {
            Sim { rec, again: 0, lose: 0, sent: vec![], paused: 0 }
        }
    }

    impl Wire for Sim {
        fn exchange(&mut self, req: &Request) -> Result<Option<Reply>, Error> {
            self.sent.push(req.bytes().to_vec());
            if self.lose > 0 {
                self.lose -= 1;
                return Ok(None);
            }
            let reply = |status: u8, data: Vec<u8>| Some(Reply { seq: req.seq(), cmd: req.cmd(), status, data });
            if req.cmd() == 1 {
                return Ok(reply(0, vec![0, 9, 1, 2]));
            }
            if self.again > 0 {
                self.again -= 1;
                return Ok(reply(ST_AGAIN, vec![]));
            }
            // the request's arguments: unpack what we sent (header, then h0 h1 offset)
            let body = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            let off = u16::from_be_bytes([body[11], body[12]]) as usize;
            let Some(rec) = &self.rec else { return Ok(reply(ST_NOT_HERE, vec![])) };
            let end = rec.len().min(off + crate::request::GET_CHUNK);
            let mut d = (rec.len() as u16).to_be_bytes().to_vec();
            d.extend_from_slice(&(off as u16).to_be_bytes());
            d.extend_from_slice(&rec[off..end]);
            Ok(reply(0, d))
        }
        fn pause(&mut self, _: Duration) {
            self.paused += 1;
        }
    }

    #[test]
    fn a_record_comes_in_two_chunks_and_matches_its_link() {
        let mut u = Sim::new(Some(rec()));
        let got = fetch_record(&mut u, &mut Seq::new(), &link()).unwrap();
        assert_eq!(got, rec());
        assert_eq!(u.sent.len(), 1, "68 B fit one chunk");
        // a 200-byte record needs two GETs, the second at offset 128
        let big: Vec<u8> = rec().into_iter().cycle().take(200).collect();
        let (h0, h1) = record::hash_of(&big);
        let l = Link { version: 1, h0, h1, len: 200 };
        let mut u = Sim::new(Some(big.clone()));
        assert_eq!(fetch_record(&mut u, &mut Seq::new(), &l).unwrap(), big);
        assert_eq!(u.sent.len(), 2);
        let second = frame::unpack7(&u.sent[1][6..u.sent[1].len() - 1]);
        assert_eq!(&second[3..], &[(h0 >> 24) as u8, (h0 >> 16) as u8, (h0 >> 8) as u8, h0 as u8, (h1 >> 24) as u8, (h1 >> 16) as u8, (h1 >> 8) as u8, h1 as u8, 0, 128]);
    }

    #[test]
    fn ask_again_is_waited_out_and_lost_replies_are_asked_again() {
        let mut u = Sim::new(Some(rec()));
        u.again = 3;
        u.lose = 2;
        assert_eq!(fetch_record(&mut u, &mut Seq::new(), &link()).unwrap(), rec());
        assert_eq!(u.paused, 3);
        let mut u = Sim::new(Some(rec()));
        u.lose = TRIES;
        assert!(matches!(fetch_record(&mut u, &mut Seq::new(), &link()), Err(Error::NoAnswer(_))));
        let mut u = Sim::new(Some(rec()));
        u.again = AGAIN_MAX + 5;
        assert!(matches!(fetch_record(&mut u, &mut Seq::new(), &link()), Err(Error::Busy)));
    }

    #[test]
    fn refusals_and_mismatches_are_errors_never_a_record() {
        let mut u = Sim::new(None);
        assert!(matches!(fetch_record(&mut u, &mut Seq::new(), &link()), Err(Error::NotHere)));
        let mut wrong = rec();
        wrong[30] ^= 1;
        let mut u = Sim::new(Some(wrong));
        assert!(matches!(fetch_record(&mut u, &mut Seq::new(), &link()), Err(Error::Mismatch(_))));
        let mut u = Sim::new(Some(rec()));
        assert_eq!(hello(&mut u, &mut Seq::new()).unwrap(), 9);
    }

    #[test]
    fn decoded_through_the_whole_path() {
        let mut u = Sim::new(Some(rec()));
        let d = read_decoded(&mut u, &mut Seq::new(), &link()).unwrap();
        assert_eq!(d.tags, [0x10, 0x11, 0x13, 0x15]);
    }

    /// A unit whose old port went dead: silent until the link is reopened (the long-running-process bug).
    struct Stale {
        reopened: bool,
        reopens: u32,
        ensures: u32,
        asked: Vec<u8>,
        port_gone: bool,
    }

    impl Stale {
        fn new() -> Self {
            Stale { reopened: false, reopens: 0, ensures: 0, asked: vec![], port_gone: false }
        }
    }

    impl UsbModeWire for Stale {
        fn exchange_usb_mode(&mut self, req: &UsbModeRequest) -> Result<Option<Reply>, Error> {
            self.asked.push(req.op());
            let r = Reply { seq: req.seq(), cmd: usbmode::CMD_USB_MODE, status: 0, data: vec![] };
            Ok(self.reopened.then_some(r))
        }
    }

    impl Reopen for Stale {
        fn reopen(&mut self) -> Result<(), Error> {
            self.reopens += 1;
            self.reopened = true;
            Ok(())
        }
        fn ensure_current(&mut self) -> Result<bool, Error> {
            self.ensures += 1;
            if self.port_gone {
                return Err(Error::NoPort { want: DEFAULT_PORT.into(), outputs: vec![], inputs: vec![] });
            }
            Ok(false)
        }
    }

    #[test]
    fn a_missing_answer_to_a_read_reopens_and_the_next_ask_is_answered() {
        let mut w = Stale::new();
        let r = exchange_usb_mode_reopening(&mut w, &UsbModeRequest::read(5).unwrap()).unwrap();
        assert_eq!(r.map(|r| r.seq), Some(5));
        assert_eq!((w.reopens, w.asked.len()), (1, 2), "one reopen, the READ asked twice");
        // an answered READ does not reopen
        let r = exchange_usb_mode_reopening(&mut w, &UsbModeRequest::read(6).unwrap()).unwrap();
        assert!(r.is_some());
        assert_eq!((w.reopens, w.asked.len()), (1, 3));
    }

    #[test]
    fn a_switch_without_an_answer_is_never_asked_twice() {
        let mut w = Stale::new();
        let sw = UsbModeRequest::switch(7, usbmode::Mode::Overbridge, false, 30).unwrap();
        assert!(exchange_usb_mode_reopening(&mut w, &sw).unwrap().is_none());
        let back = UsbModeRequest::switch_back(8).unwrap();
        assert!(exchange_usb_mode_reopening(&mut w, &back).unwrap().is_none());
        assert_eq!((w.reopens, w.asked.clone()), (0, vec![usbmode::OP_SWITCH, usbmode::OP_SWITCH_BACK]));
    }

    #[test]
    fn a_vanished_port_is_an_error_and_nothing_is_sent() {
        let mut w = Stale::new();
        w.port_gone = true;
        let e = exchange_usb_mode_reopening(&mut w, &UsbModeRequest::read(9).unwrap());
        assert!(matches!(e, Err(Error::NoPort { .. })));
        assert!(w.asked.is_empty());
    }

    #[test]
    fn the_sequence_number_never_sets_bit_15() {
        let mut s = Seq(0x7FFE);
        assert_eq!((s.next(), s.next(), s.next()), (0x7FFF, 1, 2));
        let mut s = Seq::new();
        assert!((0..70_000).all(|_| s.next() & 0x8000 == 0));
    }

    fn port(id: &str, name: &str, online: bool) -> PortInfo {
        PortInfo { id: id.into(), name: name.into(), online }
    }

    #[test]
    fn the_port_pick_matches_by_name_case_blind_and_prefers_an_online_one() {
        let ports = [
            port("1", "IAC Driver Bus 1", true),
            port("2", "Digitone OB Elektron Digitone II", false),
            port("3", "Digitone Audio+MIDI Elektron Digitone II", true),
        ];
        assert_eq!(pick_port(&ports, DEFAULT_PORT), Some(2), "the live port, not the dead one listed first");
        assert_eq!(pick_port(&ports, "elektron digitone ii"), Some(2));
        let all_dead = [port("2", "Digitone OB Elektron Digitone II", false)];
        assert_eq!(pick_port(&all_dead, DEFAULT_PORT), Some(0), "no online match: the first match, as before");
        assert_eq!(pick_port(&ports, "no such unit"), None);
        assert_eq!(pick_port(&[], DEFAULT_PORT), None);
    }

    #[test]
    fn this_crate_has_one_audited_send_per_request_kind() {
        let non_test = |src: &'static str| src.split("#[cfg(test)]").next().unwrap();
        let sends = |src: &str| src.lines().filter(|l| l.contains("out.send(") && !l.trim_start().starts_with("//")).count();
        let link = non_test(include_str!("link.rs"));
        // exactly five: the read-only Request in Wire::exchange, the UsbModeRequest in UsbModeWire::exchange_usb_mode,
        // the LiveRequest (live.rs allow-list) in LiveWire::exchange_live, the StorageRequest (storage.rs: List only)
        // in StorageWire::exchange_storage, the RecallRequest (recall.rs: two questions) in RecallWire::exchange_recall, the
        // XferRequest (fastread.rs: 101 STATUS, READ, STOP) in XferWire::exchange_xfer
        assert_eq!(sends(link), 6);
        let wire = link.split("impl Wire for WishesLink").nth(1).unwrap().split("impl UsbModeWire for WishesLink").next().unwrap();
        let usb = link.split("impl UsbModeWire for WishesLink").nth(1).unwrap().split("RecallWire for WishesLink").next().unwrap();
        let recall = link.split("RecallWire for WishesLink").nth(1).unwrap().split("impl LiveWire for WishesLink").next().unwrap();
        let live = link.split("impl LiveWire for WishesLink").nth(1).unwrap().split("impl StorageWire for WishesLink").next().unwrap();
        let store = link.split("impl StorageWire for WishesLink").nth(1).unwrap().split("impl crate::fastread::XferWire for WishesLink").next().unwrap();
        let xfer = link.split("impl crate::fastread::XferWire for WishesLink").nth(1).unwrap().split("pub fn port_present").next().unwrap();
        assert_eq!((sends(wire), sends(usb), sends(recall), sends(live), sends(store), sends(xfer)), (1, 1, 1, 1, 1, 1));
        assert!(xfer.contains("fn exchange_xfer(&mut self, req: &crate::fastread::XferRequest)") && xfer.contains("self.out.send(req.bytes())"));
        assert!(recall.contains("fn exchange_recall(&mut self, req: &crate::recall::RecallRequest)") && recall.contains("self.out.send(req.bytes())"));
        assert!(wire.contains("fn exchange(&mut self, req: &Request)") && wire.contains("self.out.send(req.bytes())"));
        assert!(usb.contains("fn exchange_usb_mode(&mut self, req: &UsbModeRequest)") && usb.contains("self.out.send(req.bytes())"));
        assert!(live.contains("fn exchange_live(&mut self, req: &LiveRequest)") && live.contains("self.out.send(req.bytes())"));
        assert!(store.contains("fn exchange_storage(&mut self, req: &StorageRequest)") && store.contains("self.out.send(req.bytes())"));
        for other in [include_str!("frame.rs"), include_str!("record.rs"), include_str!("request.rs"), include_str!("usbmode.rs"), include_str!("keeper.rs"), include_str!("live.rs"), include_str!("recall.rs"), include_str!("lamps.rs"), include_str!("storage.rs"), include_str!("wedit.rs"), include_str!("fastusb.rs"), include_str!("fastread.rs")] {
            assert_eq!(sends(non_test(other)), 0, "a send outside link.rs");
        }
        // the Launchpad's way out: one gated send
        let tap = non_test(include_str!("tap.rs"));
        assert!(tap.contains("allowed(msg) && out.is_some_and(|o| o.send(msg).is_ok())"));
        assert_eq!(tap.matches(".send(").count(), 2, "the gated one, and the connection's own");
    }
}
