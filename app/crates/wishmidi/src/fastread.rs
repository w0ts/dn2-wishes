// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Reading back by fast transfer (dn2-wishes `csrc/usbfs/usbxfer.c` 101 READ, 2026-12-28; the web manager's
//! `fastlink.js` `read`): sectors of the DN2's own region as USB blocks (a send this way measured 40 times MIDI's
//! speed, 2026-12-25; a read is not measured yet).
//!
//! Two ways out, both typed: [`XferRequest`] (101 STATUS, READ, STOP: nothing that writes; no START, which sends a
//! sample to the library) through [`XferWire`], and the USB pipe through [`FastPipe`] (`obusb::fast` is the real one).
//! [`read_sectors`] is one read with the stuck watchdog (USB has no "the DN2 went away" of its own: a transfer that
//! does not move for [`STUCK`] makes it ask the DN2 on the control pipe).
//! [`FastSession`] keeps the connection across reads with the User's rule for a drop (2026-12-25 / 12-28): connect again
//! at once, ask after three drops in a row without a read done.

use crate::fastusb::{block_header, error_text, Retry, RetryChoice, XferState, XferStatus, BLOCK, CMD_XFER, HEADER_LEN};
use crate::frame::{self, Reply};
use std::time::Duration;

pub const OP_STATUS: u8 = 0;
pub const OP_STOP: u8 = 2;
pub const OP_READ: u8 = 3;
/// A transfer that has not moved for this long: the DN2 is asked whether it still moves the data.
pub const STUCK: Duration = Duration::from_secs(10);
/// 101 answers at once (the MIDI task).
pub const XFER_TIMEOUT: Duration = Duration::from_millis(500);
/// The most sectors one READ takes (its bytes in a u32 on the DN2).
pub const MAX_SECTORS: u32 = 0x7F_FFFF;

/// One 101 request. Bit 15 of `seq` is always 0.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct XferRequest {
    seq: u16,
    op: u8,
    msg: Vec<u8>,
}

impl XferRequest {
    pub fn status(seq: u16) -> Result<Self, FastError> {
        Self::build(seq, OP_STATUS, &[])
    }

    /// STOP: what runs ends (a read: nothing more is posted).
    pub fn stop(seq: u16) -> Result<Self, FastError> {
        Self::build(seq, OP_STOP, &[])
    }

    /// READ `count` sectors from `sector` (the DN2 checks READ 11's bounds: its own region only).
    pub fn read(seq: u16, sector: u32, count: u32) -> Result<Self, FastError> {
        if count == 0 || count > MAX_SECTORS {
            return Err(FastError::BadArgs(format!("{count} sectors")));
        }
        let mut a = sector.to_le_bytes().to_vec();
        a.extend_from_slice(&count.to_le_bytes());
        Self::build(seq, OP_READ, &a)
    }

    fn build(seq: u16, op: u8, args: &[u8]) -> Result<Self, FastError> {
        if seq & 0x8000 != 0 {
            return Err(FastError::BadArgs(format!("seq {seq:#x}")));
        }
        let mut a = vec![op];
        a.extend_from_slice(args);
        Ok(Self { seq, op, msg: frame::encode(seq, CMD_XFER, &a) })
    }

    pub fn seq(&self) -> u16 {
        self.seq
    }

    pub fn op(&self) -> u8 {
        self.op
    }

    pub fn bytes(&self) -> &[u8] {
        &self.msg
    }
}

/// The send path of [`XferRequest`]s (`WishesLink`'s is in link.rs; tests simulate the unit).
pub trait XferWire {
    /// `Ok(None)`: no answer within [`XFER_TIMEOUT`].
    fn exchange_xfer(&mut self, req: &XferRequest) -> Result<Option<Reply>, String>;
}

/// EP2 IN of the mode's vendor interface, and its control requests.
pub trait FastPipe {
    /// One bulk IN transfer of `len` bytes, pending until [`FastPipe::wait_in`] gives it.
    fn submit_in(&mut self, len: usize);
    /// The oldest pending transfer, if it ends within `timeout`; it stays pending otherwise.
    fn wait_in(&mut self, timeout: Duration) -> Option<Result<Vec<u8>, String>>;
    /// Every pending transfer cancelled (and waited for).
    fn cancel_in(&mut self);
    /// The 32-byte STATUS on the control pipe (it answers when the bulk pipe is stuck).
    fn status(&mut self) -> Result<XferStatus, String>;
    fn clear_halt_in(&mut self) -> Result<(), String>;
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum FastError {
    BadArgs(String),
    /// The DN2 refused READ: 1 out of bounds, 4 busy (something of ours writes, a send is open, the mode is off).
    Refused(u8),
    NoAnswer,
    /// The connection is gone or stuck (a cable, the computer's sleep, the DN2 out of the mode, enumerated again):
    /// connect again.
    Lost(String),
    /// A block whose header or sums are not its data's.
    Damaged(u32),
    /// The DN2 ended it with its own error (`usbxfer.c` E_*).
    Device(u8),
}

impl FastError {
    pub fn is_lost(&self) -> bool {
        matches!(self, FastError::Lost(_) | FastError::NoAnswer)
    }
}

impl std::fmt::Display for FastError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            FastError::BadArgs(s) => write!(f, "not a read: {s}"),
            FastError::Refused(1) => write!(f, "the DN2 refused the read: outside its own region"),
            FastError::Refused(4) => write!(f, "the DN2 is busy (a send or a write of its own)"),
            FastError::Refused(s) => write!(f, "the DN2 refused the read (status {s})"),
            FastError::NoAnswer => write!(f, "the DN2 does not answer"),
            FastError::Lost(s) => write!(f, "{s}"),
            FastError::Damaged(k) => write!(f, "a block read back damaged (block {k})"),
            FastError::Device(e) => write!(f, "{}", error_text(*e)),
        }
    }
}

/// The DN2's errors that mean the host is gone or came back: connect again (8 idle 10 s, 9 enumerated again).
fn lost_kind(err: u8) -> bool {
    err == 8 || err == 9
}

/// The next transfer of exactly `len` bytes; the watchdog asks STATUS each [`STUCK`] and gives up when `done` stood still.
fn take<P: FastPipe>(pipe: &mut P, len: usize, stuck: Duration) -> Result<Vec<u8>, FastError> {
    let mut seen = None;
    loop {
        match pipe.wait_in(stuck) {
            Some(Ok(b)) if b.len() == len => return Ok(b),
            Some(Ok(b)) => return Err(FastError::Lost(format!("a short transfer ({} of {len} bytes)", b.len()))),
            Some(Err(e)) => return Err(FastError::Lost(e)),
            None => {
                let s = pipe.status().map_err(FastError::Lost)?;
                if s.state == XferState::Error {
                    return Err(if lost_kind(s.error) { FastError::Lost(error_text(s.error).into()) } else { FastError::Device(s.error) });
                }
                if s.state != XferState::Running || seen == Some(s.done) {
                    return Err(FastError::Lost("the DN2 stopped moving the data".into()));
                }
                seen = Some(s.done);
            }
        }
    }
}

/// After an error inside a read: STOP, nothing left pending, a fresh pipe; the DN2's own reason when it has one.
fn ended<W: XferWire, P: FastPipe>(wire: &mut W, pipe: &mut P, seq: &mut u16, e: FastError) -> FastError {
    pipe.cancel_in();
    let own = pipe.status().ok().filter(|s| s.state == XferState::Error && s.error != 0);
    if let Ok(r) = XferRequest::stop(next(seq)) {
        let _ = wire.exchange_xfer(&r); // (no answer: the connection is gone, which E says already)
    }
    let _ = pipe.clear_halt_in(); // (as above)
    match own {
        Some(s) if !e.is_lost() && !lost_kind(s.error) => FastError::Device(s.error),
        _ => e,
    }
}

fn next(seq: &mut u16) -> u16 {
    *seq = (*seq + 1) & 0x7FFF;
    *seq
}

/// `count` sectors from `sector`, every block's header and sums checked. `Ok(None)`: this firmware has no READ (the
/// caller reads by MIDI). `progress(bytes)` after each block. Two transfers stay pending (a block's header and data).
pub fn read_sectors<W: XferWire, P: FastPipe>(wire: &mut W, pipe: &mut P, seq: &mut u16, sector: u32, count: u32,
                                              progress: &mut dyn FnMut(usize)) -> Result<Option<Vec<u8>>, FastError> {
    read_sectors_with(wire, pipe, seq, sector, count, progress, STUCK)
}

fn read_sectors_with<W: XferWire, P: FastPipe>(wire: &mut W, pipe: &mut P, seq: &mut u16, sector: u32, count: u32,
                                               progress: &mut dyn FnMut(usize), stuck: Duration) -> Result<Option<Vec<u8>>, FastError> {
    let req = XferRequest::read(next(seq), sector, count)?;
    match wire.exchange_xfer(&req) {
        Ok(Some(r)) if r.status == 0 => {}
        Ok(Some(r)) if r.status == 2 => return Ok(None),
        Ok(Some(r)) => return Err(FastError::Refused(r.status)),
        Ok(None) => return Err(FastError::NoAnswer),
        Err(e) => return Err(FastError::Lost(e)),
    }
    let total = 512 * count as usize;
    let mut out = Vec::with_capacity(total);
    let mut blocks = || -> Result<(), FastError> {
        for (k, at) in (0..total).step_by(BLOCK).enumerate() {
            let n = (total - at).min(BLOCK);
            pipe.submit_in(HEADER_LEN);
            pipe.submit_in(n);
            let h = take(pipe, HEADER_LEN, stuck)?;
            let d = take(pipe, n, stuck)?;
            if h[..] != block_header(&d, k as u32, at as u32)[..] {
                return Err(FastError::Damaged(k as u32));
            }
            out.extend_from_slice(&d);
            progress(out.len());
        }
        Ok(())
    };
    match blocks() {
        Ok(()) => Ok(Some(out)),
        Err(e) => Err(ended(wire, pipe, seq, e)),
    }
}

/// Opens the fast connection: the DN2 switched to TRANSFER (87, code 18) through `wire` and the vendor interface
/// claimed (`fastpipe::NusbOpen` is the real one; tests simulate it).
pub trait FastOpen<W> {
    type Pipe: FastPipe;
    fn open(&mut self, wire: &mut W) -> Result<Self::Pipe, String>;
}

/// One fast connection kept across reads, with the User's rule for a drop: the same read on a new connection at once,
/// `ask(why)` after three drops in a row without a read done (true: three more tries; false: given up, the error back).
pub struct FastSession<W, O: FastOpen<W>> {
    pub opener: O,
    pipe: Option<O::Pipe>,
    seq: u16,
    retry: Retry,
    reads_done: u32,
    _wire: std::marker::PhantomData<fn(&mut W)>,
}

impl<W: XferWire, O: FastOpen<W>> FastSession<W, O> {
    pub fn new(opener: O) -> Self {
        Self { opener, pipe: None, seq: 0, retry: Retry::default(), reads_done: 0, _wire: std::marker::PhantomData }
    }

    /// Opened connections are dropped (the caller switches the DN2 back to its mode afterwards).
    pub fn close(&mut self) {
        self.pipe = None;
    }

    /// [`read_sectors`] on this session. `Ok(None)`: no READ in this firmware (read by MIDI).
    pub fn read(&mut self, wire: &mut W, sector: u32, count: u32, ask: &mut dyn FnMut(&str) -> bool)
                             -> Result<Option<Vec<u8>>, FastError> {
        loop {
            if self.pipe.is_none() {
                match self.opener.open(wire) {
                    Ok(p) => self.pipe = Some(p),
                    Err(why) => {
                        if ask(&why) {
                            self.retry.asked_again();
                            continue;
                        }
                        return Err(FastError::Lost(why));
                    }
                }
            }
            let Some(p) = self.pipe.as_mut() else { continue };
            match read_sectors(wire, p, &mut self.seq, sector, count, &mut |_| {}) {
                Ok(r) => {
                    self.reads_done += 1;
                    return Ok(r);
                }
                Err(e) if e.is_lost() => {
                    self.pipe = None;
                    if self.retry.dropped(self.reads_done) == RetryChoice::Ask {
                        if !ask(&e.to_string()) {
                            return Err(e);
                        }
                        self.retry.asked_again();
                    }
                }
                Err(e) => return Err(e),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::VecDeque;

    /// The DN2's side: READ posts the region's bytes as blocks; DROP_AFTER: the connection dies after that many
    /// transfers; HANG_AFTER: it stops sending (done stands still).
    #[derive(Default)]
    struct Unit {
        reading: Option<(u32, usize, usize, u32)>, // sector, total, at, seq
        stops: u32,
        refuse: u8,
        no_read: bool,
    }

    fn byte(sector: u32, at: usize) -> u8 {
        (sector as usize * 31 + at / 512 * 31 + (at % 512) * 7) as u8
    }

    struct SimWire<'a>(&'a std::cell::RefCell<Unit>);
    impl XferWire for SimWire<'_> {
        fn exchange_xfer(&mut self, req: &XferRequest) -> Result<Option<Reply>, String> {
            let mut u = self.0.borrow_mut();
            let raw = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            let status = match raw[3] {
                OP_READ if u.no_read => 2,
                OP_READ if u.refuse != 0 => u.refuse,
                OP_READ => {
                    let s = u32::from_le_bytes(raw[4..8].try_into().unwrap());
                    let c = u32::from_le_bytes(raw[8..12].try_into().unwrap());
                    u.reading = Some((s, 512 * c as usize, 0, 0));
                    0
                }
                OP_STOP => {
                    u.stops += 1;
                    u.reading = None;
                    0
                }
                _ => 0,
            };
            Ok(Some(Reply { seq: req.seq(), cmd: CMD_XFER, status, data: vec![] }))
        }
    }

    struct SimPipe<'a> {
        u: &'a std::cell::RefCell<Unit>,
        pending: VecDeque<usize>,
        transfers: u32,
        drop_after: Option<u32>,
        hang_after: Option<u32>,
        damage: bool,
        header_next: bool,
    }

    impl<'a> SimPipe<'a> {
        fn new(u: &'a std::cell::RefCell<Unit>) -> Self {
            Self { u, pending: VecDeque::new(), transfers: 0, drop_after: None, hang_after: None, damage: false, header_next: true }
        }
    }

    impl FastPipe for SimPipe<'_> {
        fn submit_in(&mut self, len: usize) {
            self.pending.push_back(len);
        }
        fn wait_in(&mut self, _t: Duration) -> Option<Result<Vec<u8>, String>> {
            if self.drop_after == Some(self.transfers) {
                return Some(Err("the device was disconnected".into()));
            }
            if self.hang_after == Some(self.transfers) {
                return None;
            }
            let len = self.pending.pop_front()?;
            let mut u = self.u.borrow_mut();
            let (sector, total, at, seq) = u.reading?;
            self.transfers += 1;
            let n = (total - at).min(BLOCK);
            let data: Vec<u8> = (at..at + n).map(|i| byte(sector, i)).collect();
            if self.header_next {
                self.header_next = false;
                let mut h = block_header(&data, seq, at as u32).to_vec();
                if self.damage {
                    h[20] ^= 1;
                }
                h.truncate(len);
                return Some(Ok(h));
            }
            self.header_next = true;
            u.reading = Some((sector, total, at + n, seq + 1));
            Some(Ok(data[..len.min(n)].to_vec()))
        }
        fn cancel_in(&mut self) {
            self.pending.clear();
        }
        fn status(&mut self) -> Result<XferStatus, String> {
            if self.drop_after == Some(self.transfers) {
                return Err("the device was disconnected".into());
            }
            let u = self.u.borrow();
            let mut b = [0u8; 32];
            b[0] = 1;
            b[1] = if u.reading.is_some() { 1 } else { 0 };
            b[12..16].copy_from_slice(&(u.reading.map_or(0, |r| r.2) as u32).to_le_bytes());
            Ok(XferStatus::decode(&b).unwrap())
        }
        fn clear_halt_in(&mut self) -> Result<(), String> {
            Ok(())
        }
    }

    fn want(sector: u32, count: u32) -> Vec<u8> {
        (0..512 * count as usize).map(|i| byte(sector, i)).collect()
    }

    #[test]
    fn a_read_is_its_sectors_byte_for_byte_in_blocks() {
        let u = std::cell::RefCell::new(Unit::default());
        let (mut w, mut p, mut seq) = (SimWire(&u), SimPipe::new(&u), 0u16);
        let mut seen = vec![];
        let got = read_sectors(&mut w, &mut p, &mut seq, 0x70_0000, 300, &mut |n| seen.push(n)).unwrap().unwrap();
        assert_eq!(got, want(0x70_0000, 300));
        assert_eq!(seen, vec![65_536, 131_072, 153_600], "one progress a block, the last one short");
        assert_eq!(p.transfers, 6);
    }

    #[test]
    fn request_bytes_and_bounds() {
        let r = XferRequest::read(5, 0x70_0000, 300).unwrap();
        let raw = frame::unpack7(&r.bytes()[6..r.bytes().len() - 1]);
        assert_eq!(&raw[..3], &[0, 5, CMD_XFER]);
        assert_eq!(&raw[3..], &[3, 0, 0, 0x70, 0, 0x2C, 1, 0, 0]);
        assert!(XferRequest::read(1, 0, 0).is_err());
        assert!(XferRequest::read(1, 0, MAX_SECTORS + 1).is_err());
        assert!(XferRequest::status(0x8000).is_err());
    }

    #[test]
    fn refused_no_read_and_damage() {
        let u = std::cell::RefCell::new(Unit { refuse: 4, ..Default::default() });
        let (mut w, mut p, mut seq) = (SimWire(&u), SimPipe::new(&u), 0u16);
        assert_eq!(read_sectors(&mut w, &mut p, &mut seq, 1, 1, &mut |_| {}), Err(FastError::Refused(4)));
        u.borrow_mut().refuse = 0;
        u.borrow_mut().no_read = true;
        assert_eq!(read_sectors(&mut w, &mut p, &mut seq, 1, 1, &mut |_| {}), Ok(None));
        u.borrow_mut().no_read = false;
        p.damage = true;
        assert_eq!(read_sectors(&mut w, &mut p, &mut seq, 1, 200, &mut |_| {}), Err(FastError::Damaged(0)));
        assert_eq!(u.borrow().stops, 1, "a damaged block: STOP sent");
        assert!(!FastError::Damaged(0).is_lost());
    }

    #[test]
    fn a_stuck_pipe_is_lost_after_the_watchdog_saw_no_progress() {
        let u = std::cell::RefCell::new(Unit::default());
        let (mut w, mut p, mut seq) = (SimWire(&u), SimPipe::new(&u), 0u16);
        p.hang_after = Some(3);
        let e = read_sectors_with(&mut w, &mut p, &mut seq, 0x70_0000, 300, &mut |_| {}, Duration::ZERO).unwrap_err();
        assert!(e.is_lost(), "{e}");
        assert_eq!(e.to_string(), "the DN2 stopped moving the data");
        assert!(p.pending.is_empty(), "nothing left pending");
        assert_eq!(u.borrow().stops, 1);
    }

    struct SimOpen<'a> {
        u: &'a std::cell::RefCell<Unit>,
        opened: u32,
        drops: Vec<Option<u32>>,
        fail_opens: u32,
    }
    impl<'a, W> FastOpen<W> for SimOpen<'a> {
        type Pipe = SimPipe<'a>;
        fn open(&mut self, _wire: &mut W) -> Result<SimPipe<'a>, String> {
            if self.fail_opens > 0 {
                self.fail_opens -= 1;
                return Err("the DN2 is not connected".into());
            }
            self.opened += 1;
            let mut p = SimPipe::new(self.u);
            p.drop_after = if self.drops.is_empty() { None } else { self.drops.remove(0) };
            Ok(p)
        }
    }

    #[test]
    fn a_drop_reconnects_and_reads_the_same_sectors_again() {
        let u = std::cell::RefCell::new(Unit::default());
        let mut w = SimWire(&u);
        let mut s = FastSession::new(SimOpen { u: &u, opened: 0, drops: vec![Some(3)], fail_opens: 0 });
        let mut asked = 0;
        let got = s.read(&mut w, 0x70_0000, 300, &mut |_| { asked += 1; true });
        assert_eq!(got.unwrap().unwrap(), want(0x70_0000, 300));
        assert_eq!((s.opener.opened, asked, s.reads_done), (2, 0, 1), "opened again once, nothing asked");
    }

    #[test]
    fn three_drops_in_a_row_ask_and_no_gives_up() {
        let u = std::cell::RefCell::new(Unit::default());
        let mut w = SimWire(&u);
        let mut s = FastSession::new(SimOpen { u: &u, opened: 0, drops: vec![Some(1), Some(1), Some(1), Some(1)], fail_opens: 0 });
        let mut asked = vec![];
        let got = s.read(&mut w, 0x70_0000, 300, &mut |why| {
            asked.push(why.to_string());
            false
        });
        assert!(got.unwrap_err().is_lost());
        assert_eq!((s.opener.opened, asked.len()), (3, 1), "three connections, then asked once");
        // the DN2 not there when opening: asked, yes, then it is
        let mut s = FastSession::new(SimOpen { u: &u, opened: 0, drops: vec![], fail_opens: 1 });
        let got = s.read(&mut w, 0x70_0000, 3, &mut |_| true);
        assert_eq!(got.unwrap().unwrap(), want(0x70_0000, 3));
    }
}
