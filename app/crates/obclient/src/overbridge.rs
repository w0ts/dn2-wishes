// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Overbridge Engine session, exactly as design/protocol.md ("A client session, and its traps") says:
//!
//! 1. 46000: `01` (version 5), `04` (list); read `02` (UID); send `07` + UID; read `08` (ports).
//! 2. Open the audio/RPC port (46011) and send `OBAWG` + 32 random hex chars.
//! 3. Open the plugin async port (46010); wait for the Engine's first `e0` message; only then send requests.
//! 4. While connected, send `0e` + UID on 46000 every 5 s (Elektron's app does, capture/ob2.txt) and read what the
//!    Engine sends there, so its buffer never fills.
//! 5. On quit or error close 46010, 46011 and 46000. Never send `09` (it is the slave's own report).
//!
//! The Engine hands its ports to ONE client and keeps them reserved until that client really connects and leaves,
//! so every failure path after the `08` answer still opens and closes both ports.

pub use crate::body::request_body;
use crate::body::{dispatch, is_other_answer, kit_answer, OBJ_KIT};
use crate::error::{Error, Result};
use crate::frame::{encode_frame, FrameReader, MAGIC_ASYNC, MAGIC_CONTROL};
use crate::kit::{lz4_decompress, Kit, Reassembler};
use crate::message;
use crate::transport::{Event, Transport};
use std::collections::VecDeque;
use std::io::{Read, Write};
use std::net::{Shutdown, SocketAddr, TcpStream};
#[cfg(not(windows))]
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

pub const CONTROL_PORT: u16 = 46000;
const STEP_TIMEOUT: Duration = Duration::from_secs(5);
const KIT_TIMEOUT: Duration = Duration::from_secs(8);
const READ_TICK: Duration = Duration::from_millis(300);
/// Elektron's app repeats the 46000 keep-alive every 5 s (capture/ob2.txt: 26.1 s, 31.1 s).
pub const KEEPALIVE_EVERY: Duration = Duration::from_secs(5);

/// `01 00 00 00 05 00 00 00`: hello, version 5.
fn control_hello() -> Vec<u8> {
    [1u32, 5].iter().flat_map(|v| v.to_le_bytes()).collect()
}
fn control_list() -> Vec<u8> {
    4u32.to_le_bytes().to_vec()
}
fn control_connect(uid: &[u8]) -> Vec<u8> {
    let mut b = 7u32.to_le_bytes().to_vec();
    b.extend_from_slice(uid);
    b
}

/// The 46000 keep-alive body: `0e 00 00 00` + the 12-byte device UID.
pub fn keepalive_body(uid: &[u8]) -> Vec<u8> {
    let mut b = 0x0eu32.to_le_bytes().to_vec();
    b.extend_from_slice(uid);
    b
}

/// `OBAWG` + 32 hex chars of randomness.
pub fn audio_token() -> Vec<u8> {
    let mut rnd = [0u8; 16];
    let ok = std::fs::File::open("/dev/urandom").and_then(|mut f| f.read_exact(&mut rnd)).is_ok();
    if !ok {
        let t = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_nanos()).unwrap_or(1);
        for (i, b) in rnd.iter_mut().enumerate() {
            *b = (t >> ((i % 8) * 8)) as u8 ^ (i as u8).wrapping_mul(37);
        }
    }
    let mut v = b"OBAWG".to_vec();
    for b in rnd {
        v.extend_from_slice(format!("{b:02x}").as_bytes());
    }
    v
}

/// Elektron's Digitone II app as Windows names its process (`C:\Program Files\Elektron Overbridge\DigitoneII.exe`,
/// Overbridge 2.26.10 on WOTS); the second spelling for an installer that keeps the Mac's name.
pub const ELEKTRON_APP_EXES: [&str; 2] = ["DigitoneII.exe", "Digitone II.exe"];

/// Is this process name (as the Toolhelp snapshot gives it) Elektron's Digitone II app?
pub fn is_elektron_app_exe(name: &str) -> bool {
    ELEKTRON_APP_EXES.iter().any(|e| e.eq_ignore_ascii_case(name.trim()))
}

/// What goes to the audio port: the token in a 46010-style frame (`79 a3 71 36` + length), else the Engine's slave logs
/// "Invalid magic header in IPC message" and starts no audio (measured on WOTS 2026-12-21, slave log; the check is
/// engine.exe 0x14008e14a). The Mac Engine has the same check: its slave log shows that error after each bare token our
/// app sent from 2026-12-17 on, where Elektron's plugin's sessions go on to "Starting audio".
pub fn audio_hello(token: &[u8]) -> Vec<u8> {
    encode_frame(MAGIC_ASYNC, token)
}

/// True while Elektron's Digitone II app is running (it and we cannot share the Engine's async port).
#[cfg(not(windows))]
pub fn elektron_app_running() -> bool {
    Command::new("pgrep").args(["-f", "Digitone II.app"]).output().map(|o| o.status.success()).unwrap_or(false)
}

/// True while Elektron's Digitone II app is running: a Toolhelp snapshot of the processes. A failed snapshot says
/// no: the Engine's own refusal (port -1) still tells it.
#[cfg(windows)]
pub fn elektron_app_running() -> bool {
    crate::winproc::process_names().map(|names| names.iter().any(|n| is_elektron_app_exe(n))).unwrap_or(false)
}

/// The three ports of an `08` answer (`[async][audio/rpc-order as sent]` ...): see protocol.md. `-1` means refused.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Ports {
    pub async_port: u32,
    pub third: u32,
    /// The audio stream's id (`OB0x2`): on Windows the name of the Engine's shared audio file and of its two semaphores
    /// (design/windows.md); empty when the answer has none.
    pub stream_id: String,
}

pub fn parse_ports(body: &[u8]) -> Result<Ports> {
    if body.len() < 16 || u32::from_le_bytes([body[0], body[1], body[2], body[3]]) != 8 {
        return Err(Error::Protocol("not an 08 answer".into()));
    }
    let word = |i: usize| u32::from_le_bytes([body[4 + 4 * i], body[5 + 4 * i], body[6 + 4 * i], body[7 + 4 * i]]);
    // probe.py: ports[0] is the plugin async port (46010), ports[2] the port that gets the OBAWG token (46011).
    // then u32 LE length + the stream id (`05 00 00 00 4f 42 30 78 33` = "OB0x3")
    let stream_id = match body.get(16..20) {
        Some(n) => {
            let n = u32::from_le_bytes([n[0], n[1], n[2], n[3]]) as usize;
            body.get(20..20 + n.min(64)).map(|b| String::from_utf8_lossy(b).into_owned()).unwrap_or_default()
        }
        None => String::new(),
    };
    Ok(Ports { async_port: word(0), third: word(2), stream_id })
}

fn local(port: u32) -> Result<SocketAddr> {
    if port == 0 || port > 65535 {
        return Err(Error::Busy(format!(
            "the Engine answered port {} (-1 = refused: another client holds the DN2, or an earlier client took its ports and never connected)",
            port as i32
        )));
    }
    Ok(SocketAddr::from(([127, 0, 0, 1], port as u16)))
}

fn open(port: u32) -> Result<TcpStream> {
    let s = TcpStream::connect_timeout(&local(port)?, STEP_TIMEOUT)?;
    s.set_nodelay(true).ok();
    Ok(s)
}

fn shut(s: &TcpStream) {
    let _ = s.shutdown(Shutdown::Both);
}

type SharedStream = Arc<Mutex<TcpStream>>;

pub struct OverbridgeTransport {
    control: Option<TcpStream>,
    audio: Option<TcpStream>,
    writer: Option<SharedStream>,
    reader: Option<FrameReader<TcpStream>>,
    async_stream: Option<TcpStream>,
    pending: VecDeque<Event>,
    seq: Arc<Mutex<u8>>,
    stop: Arc<AtomicBool>,
    thread: Option<JoinHandle<()>>,
    keepalive: Option<JoinHandle<()>>,
    uid: Vec<u8>,
    device: String,
    /// The ports the Engine reserved for us (set from the `08` answer on).
    reserved: Option<Ports>,
}

impl Default for OverbridgeTransport {
    fn default() -> Self {
        Self::new()
    }
}

impl OverbridgeTransport {
    pub fn new() -> Self {
        OverbridgeTransport {
            control: None,
            audio: None,
            writer: None,
            reader: None,
            async_stream: None,
            pending: VecDeque::new(),
            seq: Arc::new(Mutex::new(0)),
            stop: Arc::new(AtomicBool::new(false)),
            thread: None,
            keepalive: None,
            uid: Vec::new(),
            device: String::new(),
            reserved: None,
        }
    }

    fn control_read(&mut self, want: u32, what: &'static str) -> Result<Vec<u8>> {
        let ctrl = self.control.as_ref().ok_or(Error::State("not connected"))?;
        ctrl.set_read_timeout(Some(READ_TICK))?;
        let mut rd = FrameReader::new(ctrl.try_clone()?, MAGIC_CONTROL);
        let end = Instant::now() + STEP_TIMEOUT;
        while Instant::now() < end {
            if let Some(b) = rd.next_frame()? {
                if b.len() >= 4 && u32::from_le_bytes([b[0], b[1], b[2], b[3]]) == want {
                    return Ok(b);
                }
            }
        }
        Err(Error::Timeout(what))
    }

    fn control_send(&mut self, body: &[u8]) -> Result<()> {
        let ctrl = self.control.as_mut().ok_or(Error::State("not connected"))?;
        ctrl.write_all(&encode_frame(MAGIC_CONTROL, body))?;
        Ok(())
    }

    fn handshake(&mut self) -> Result<()> {
        if elektron_app_running() {
            return Err(Error::Busy(
                "Elektron's Digitone II app is running: quit it first (only one client can use the Overbridge Engine)".into(),
            ));
        }
        let ctrl = TcpStream::connect_timeout(&SocketAddr::from(([127, 0, 0, 1], CONTROL_PORT)), STEP_TIMEOUT)
            .map_err(|e| Error::Busy(format!("Overbridge Engine not reachable on port {CONTROL_PORT}: {e}")))?;
        ctrl.set_nodelay(true).ok();
        self.control = Some(ctrl);
        self.control_send(&control_hello())?;
        self.control_send(&control_list())?;
        let dev = self.control_read(2, "waiting for the device list")?;
        if dev.len() < 16 {
            return Err(Error::Protocol("02 answer too short".into()));
        }
        let uid = dev[4..16].to_vec();
        self.uid = uid.clone();
        self.control_send(&control_connect(&uid))?;
        let answer = self.control_read(8, "waiting for the ports")?;
        let ports = parse_ports(&answer)?;
        self.reserved = Some(ports.clone());
        // From here on the Engine has reserved the ports for us: every exit path must connect to and close both.
        self.take_ports(ports)
    }

    /// The audio stream id the Engine gave this session (`OB0x2`), once connected.
    pub fn stream_id(&self) -> Option<&str> {
        self.reserved.as_ref().map(|p| p.stream_id.as_str()).filter(|s| !s.is_empty())
    }

    fn take_ports(&mut self, ports: Ports) -> Result<()> {
        local(ports.async_port)?;
        local(ports.third)?;
        let mut audio = open(ports.third)?;
        audio.write_all(&audio_hello(&audio_token()))?;
        self.audio = Some(audio);
        let asy = open(ports.async_port)?;
        asy.set_read_timeout(Some(READ_TICK))?;
        self.writer = Some(Arc::new(Mutex::new(asy.try_clone()?)));
        self.async_stream = Some(asy.try_clone()?);
        self.reader = Some(FrameReader::new(asy, MAGIC_ASYNC));
        self.device = format!("Overbridge Engine :{} ", ports.async_port);
        self.wait_first_message()
    }

    /// The Engine's first `e0` message marks the session as ready for requests.
    fn wait_first_message(&mut self) -> Result<()> {
        let rd = self.reader.as_mut().ok_or(Error::State("not connected"))?;
        let end = Instant::now() + KIT_TIMEOUT;
        while Instant::now() < end {
            if let Some(b) = rd.next_frame()? {
                if b.len() >= 4 && b[0] == 0xe0 {
                    if let Some(ev) = dispatch(&b) {
                        self.pending.push_back(ev);
                    }
                    return Ok(());
                }
            }
        }
        Err(Error::Timeout("waiting for the Engine's first message"))
    }

    /// Send the keep-alive every `KEEPALIVE_EVERY` and discard whatever the Engine sends on 46000.
    fn start_keepalive(&mut self) -> Result<()> {
        let ctrl = self.control.as_ref().ok_or(Error::State("not connected"))?.try_clone()?;
        ctrl.set_read_timeout(Some(Duration::from_millis(100)))?;
        let frame = encode_frame(MAGIC_CONTROL, &keepalive_body(&self.uid));
        let stop = self.stop.clone();
        self.keepalive = Some(std::thread::spawn(move || {
            let mut ctrl = ctrl;
            let mut scratch = [0u8; 512];
            let mut next = Instant::now() + KEEPALIVE_EVERY;
            while !stop.load(Ordering::Relaxed) {
                match ctrl.read(&mut scratch) {
                    Ok(0) => break, // the Engine closed 46000
                    Ok(_) => {}
                    Err(e) if matches!(e.kind(), std::io::ErrorKind::WouldBlock | std::io::ErrorKind::TimedOut) => {}
                    Err(_) => break,
                }
                if Instant::now() >= next {
                    next += KEEPALIVE_EVERY;
                    if ctrl.write_all(&frame).is_err() {
                        break;
                    }
                }
            }
        }));
        Ok(())
    }

    fn next_seq(&self) -> u8 {
        let mut s = self.seq.lock().unwrap_or_else(|e| e.into_inner());
        let v = *s;
        *s = s.wrapping_add(1);
        v
    }

    fn send_async(&self, body: &[u8]) -> Result<()> {
        let w = self.writer.as_ref().ok_or(Error::State("not connected"))?;
        let mut g = w.lock().unwrap_or_else(|e| e.into_inner());
        g.write_all(&encode_frame(MAGIC_ASYNC, body))?;
        Ok(())
    }

    /// Raw mode, for dn2d's Engine link: the reader of every 46010 body (the same bodies as interface 3 carries on
    /// USB). Call once after `connect`, instead of `subscribe`. Its reads end in an error once `close` ran.
    pub fn take_bodies(&mut self) -> Result<FrameReader<TcpStream>> {
        self.pending.clear();
        self.reader.take().ok_or(Error::State("not connected or already subscribed"))
    }

    /// One body on 46010, as it would go out on USB EP 0x02 (raw mode; the owner checks what it sends).
    pub fn send_body(&self, body: &[u8]) -> Result<()> {
        self.send_async(body)
    }

    /// Open and close the ports the Engine reserved for us, after a failure in between.
    fn release_reserved(&mut self, ports: Option<Ports>) {
        if let Some(p) = ports {
            for port in [p.third, p.async_port] {
                if let Ok(a) = local(port) {
                    if let Ok(s) = TcpStream::connect_timeout(&a, Duration::from_millis(500)) {
                        shut(&s);
                    }
                }
            }
        }
    }
}

impl Transport for OverbridgeTransport {
    fn connect(&mut self) -> Result<()> {
        if self.control.is_some() {
            return Err(Error::State("already connected"));
        }
        let r = self.handshake().and_then(|_| self.start_keepalive());
        if r.is_err() {
            // a port the Engine reserved but we never opened must still be opened and closed, or it stays blocked
            let unopened = self.audio.is_none() || self.async_stream.is_none();
            let reserved = self.reserved.take();
            self.close();
            if unopened {
                self.release_reserved(reserved);
            }
        }
        r
    }

    fn read_kit(&mut self) -> Result<Kit> {
        let seq = self.next_seq();
        self.send_async(&request_body(seq, OBJ_KIT, 0))?;
        let mut asm = Reassembler::default();
        let end = Instant::now() + KIT_TIMEOUT;
        while Instant::now() < end {
            let frame = self.reader.as_mut().ok_or(Error::State("subscribe() already took the reader"))?.next_frame()?;
            let Some(b) = frame else { continue };
            if let Some(ev) = dispatch(&b) {
                self.pending.push_back(ev);
                continue;
            }
            if is_other_answer(&b) {
                continue;
            }
            if let Some(packed) = asm.add_answer(&b)? {
                return Kit::parse(&lz4_decompress(&packed)?);
            }
        }
        Err(Error::Timeout("reading the kit"))
    }

    fn request_kit(&self) -> Result<()> {
        self.send_async(&request_body(self.next_seq(), OBJ_KIT, 0))
    }

    fn subscribe(&mut self) -> Result<Receiver<Event>> {
        let mut reader = self.reader.take().ok_or(Error::State("not connected or already subscribed"))?;
        let (tx, rx): (Sender<Event>, Receiver<Event>) = channel();
        for ev in self.pending.drain(..) {
            let _ = tx.send(ev);
        }
        let stop = self.stop.clone();
        self.thread = Some(std::thread::spawn(move || {
            let mut asm = Reassembler::default();
            while !stop.load(Ordering::Relaxed) {
                match reader.next_frame() {
                    Ok(Some(b)) => {
                        let ev = dispatch(&b).or_else(|| kit_answer(&mut asm, &b));
                        if let Some(ev) = ev {
                            if tx.send(ev).is_err() {
                                break;
                            }
                        }
                    }
                    Ok(None) => {}
                    Err(e) => {
                        if !stop.load(Ordering::Relaxed) {
                            let _ = tx.send(Event::Closed(e.to_string()));
                        }
                        break;
                    }
                }
            }
        }));
        Ok(rx)
    }

    fn set_parameter(&self, track: u8, id: u16, value: u16) -> Result<()> {
        if id > crate::transport::MAX_PARAM_ID || track > 15 {
            return Err(Error::Protocol(format!("refused: track {track} id {id:#06x} is no Overbridge parameter")));
        }
        if crate::send::KIT_FX_IDS.contains(&id) {
            return Err(Error::Protocol(format!("refused: kit FX id {id:#06x} goes through class 09, never 05")));
        }
        let body = message::async_body(self.next_seq(), &message::encode_set(track, id, value));
        self.send_async(&body)
    }

    /// On the async port (46010) like every parameter message; class 09 here is a kit FX value, never the `09`
    /// control message of port 46000 (see the module doc).
    fn send_checked(&self, msg: &crate::send::Checked) -> Result<()> {
        self.send_async(&crate::send::async_body(self.next_seq(), msg))
    }

    fn close(&mut self) {
        self.stop.store(true, Ordering::Relaxed);
        // 46010 first, then 46011, then 46000 (protocol.md: TCP close is enough)
        if let Some(s) = self.async_stream.take() {
            shut(&s);
        }
        self.writer = None;
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
        self.reader = None;
        if let Some(s) = self.audio.take() {
            shut(&s);
        }
        if let Some(s) = self.control.take() {
            shut(&s);
        }
        if let Some(t) = self.keepalive.take() {
            let _ = t.join();
        }
    }

    fn describe(&self) -> String {
        self.device.trim().to_string()
    }
}

impl Drop for OverbridgeTransport {
    fn drop(&mut self) {
        self.close();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(s: &str) -> Vec<u8> {
        s.split_whitespace().map(|b| u8::from_str_radix(b, 16).unwrap()).collect()
    }

    #[test]
    fn control_messages_match_the_capture() {
        // capture/knobs2.txt: 46000 `01 00 00 00 05 00 00 00`; ob2: `04 00 00 00`, `07` + the 12-byte UID
        assert_eq!(control_hello(), hex("01 00 00 00 05 00 00 00"));
        assert_eq!(control_list(), hex("04 00 00 00"));
        let uid = hex("00 00 00 00 00 00 00 11 22 33 44 55");
        assert_eq!(control_connect(&uid), hex("07 00 00 00 00 00 00 00 00 00 00 11 22 33 44 55"));
    }

    #[test]
    fn ports_come_from_the_08_answer() {
        let p = parse_ports(&hex("08 00 00 00 ba b3 00 00 bc b3 00 00 bb b3 00 00 05 00 00 00 4f 42 30 78 33")).unwrap();
        assert_eq!(p, Ports { async_port: 46010, third: 46011, stream_id: "OB0x3".into() });
        // refused: -1 ports are never opened
        let refused = parse_ports(&hex("08 00 00 00 ff ff ff ff ff ff ff ff ff ff ff ff")).unwrap();
        assert!(matches!(local(refused.async_port), Err(Error::Busy(_))));
        assert!(parse_ports(&hex("02 00 00 00")).is_err());
    }

    #[test]
    fn token_is_obawg_plus_32_hex() {
        let t = audio_token();
        assert_eq!(&t[..5], b"OBAWG");
        assert_eq!(t.len(), 37);
        assert!(t[5..].iter().all(|c| c.is_ascii_hexdigit()));
        assert_ne!(audio_token(), t);
    }

    #[test]
    fn the_audio_token_is_framed_on_both_systems() {
        // measured on Windows; on macOS read from Elektron's plugin (the same framing), not measured yet
        let t = audio_token();
        let h = audio_hello(&t);
        assert_eq!(h[..4], MAGIC_ASYNC);
        assert_eq!(u32::from_le_bytes([h[4], h[5], h[6], h[7]]) as usize, t.len());
        assert_eq!(h[8..], t[..]);
    }

    #[test]
    fn elektron_app_names() {
        assert!(is_elektron_app_exe("DigitoneII.exe"));
        assert!(is_elektron_app_exe("digitoneii.EXE"));
        assert!(is_elektron_app_exe("Digitone II.exe"));
        assert!(!is_elektron_app_exe("Overbridge Engine.exe"));
        assert!(!is_elektron_app_exe("DigitoneII.exe.bak"));
        assert!(!is_elektron_app_exe("dn2app.exe"));
    }

    #[test]
    fn keepalive_matches_the_capture() {
        // capture/ob2.txt: 46000 `0e 00 00 00` + the UID, every 5 s
        let uid = hex("00 00 00 00 00 00 00 11 22 33 44 55");
        assert_eq!(keepalive_body(&uid), hex("0e 00 00 00 00 00 00 00 00 00 00 11 22 33 44 55"));
        assert_eq!(KEEPALIVE_EVERY, Duration::from_secs(5));
        let f = encode_frame(MAGIC_CONTROL, &keepalive_body(&uid));
        assert_eq!(f[..8], hex("b1 68 de 3a 10 00 00 00")[..]);
    }
}
