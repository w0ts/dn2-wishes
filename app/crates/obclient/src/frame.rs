// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Message framing: 4 magic bytes + u32 LE length + body (protocol.md, "Processes and ports").

use crate::error::{Error, Result};
use std::io::{ErrorKind, Read};

/// Port 46000 (device list, connect request).
pub const MAGIC_CONTROL: [u8; 4] = [0xb1, 0x68, 0xde, 0x3a];
/// Port 46010 (plugin async: requests, answers, parameter messages).
pub const MAGIC_ASYNC: [u8; 4] = [0x79, 0xa3, 0x71, 0x36];
/// Sanity bound for one body (the largest piece seen is about 1 KB).
const MAX_BODY: usize = 1 << 20;

pub fn encode_frame(magic: [u8; 4], body: &[u8]) -> Vec<u8> {
    let mut v = Vec::with_capacity(8 + body.len());
    v.extend_from_slice(&magic);
    v.extend_from_slice(&(body.len() as u32).to_le_bytes());
    v.extend_from_slice(body);
    v
}

/// Reads frames from a stream that may time out in the middle of a frame: partial data stays buffered.
pub struct FrameReader<R: Read> {
    inner: R,
    magic: [u8; 4],
    buf: Vec<u8>,
}

impl<R: Read> FrameReader<R> {
    pub fn new(inner: R, magic: [u8; 4]) -> Self {
        FrameReader { inner, magic, buf: Vec::new() }
    }

    fn take_frame(&mut self) -> Result<Option<Vec<u8>>> {
        if self.buf.len() < 8 {
            return Ok(None);
        }
        if self.buf[..4] != self.magic {
            return Err(Error::Protocol(format!("bad frame magic {:02x?}", &self.buf[..4])));
        }
        let n = u32::from_le_bytes([self.buf[4], self.buf[5], self.buf[6], self.buf[7]]) as usize;
        if n > MAX_BODY {
            return Err(Error::Protocol(format!("frame of {n} bytes")));
        }
        if self.buf.len() < 8 + n {
            return Ok(None);
        }
        let body = self.buf[8..8 + n].to_vec();
        self.buf.drain(..8 + n);
        Ok(Some(body))
    }

    /// The next complete frame; `Ok(None)` when the read timed out first.
    pub fn next_frame(&mut self) -> Result<Option<Vec<u8>>> {
        loop {
            if let Some(b) = self.take_frame()? {
                return Ok(Some(b));
            }
            let mut tmp = [0u8; 4096];
            match self.inner.read(&mut tmp) {
                Ok(0) => return Err(Error::Closed),
                Ok(n) => self.buf.extend_from_slice(&tmp[..n]),
                Err(e) if matches!(e.kind(), ErrorKind::WouldBlock | ErrorKind::TimedOut) => return Ok(None),
                Err(e) if e.kind() == ErrorKind::Interrupted => continue,
                Err(e) => return Err(e.into()),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::Cursor;

    #[test]
    fn roundtrip_two_frames() {
        let mut wire = encode_frame(MAGIC_ASYNC, &[1, 2, 3]);
        wire.extend(encode_frame(MAGIC_ASYNC, &[]));
        let mut r = FrameReader::new(Cursor::new(wire), MAGIC_ASYNC);
        assert_eq!(r.next_frame().unwrap().unwrap(), vec![1, 2, 3]);
        assert_eq!(r.next_frame().unwrap().unwrap(), Vec::<u8>::new());
        assert!(matches!(r.next_frame(), Err(Error::Closed)));
    }

    /// A reader that hands out one byte per call and times out in between.
    struct Dribble {
        data: Vec<u8>,
        pos: usize,
        flip: bool,
    }
    impl Read for Dribble {
        fn read(&mut self, out: &mut [u8]) -> std::io::Result<usize> {
            self.flip = !self.flip;
            if self.flip {
                return Err(ErrorKind::WouldBlock.into());
            }
            if self.pos >= self.data.len() {
                return Ok(0);
            }
            out[0] = self.data[self.pos];
            self.pos += 1;
            Ok(1)
        }
    }

    #[test]
    fn partial_data_survives_timeouts() {
        let data = encode_frame(MAGIC_CONTROL, &[9, 8, 7, 6]);
        let mut r = FrameReader::new(Dribble { data, pos: 0, flip: false }, MAGIC_CONTROL);
        let mut got = None;
        for _ in 0..100 {
            if let Some(b) = r.next_frame().unwrap() {
                got = Some(b);
                break;
            }
        }
        assert_eq!(got.unwrap(), vec![9, 8, 7, 6]);
    }

    #[test]
    fn wrong_magic_is_an_error() {
        let wire = encode_frame(MAGIC_CONTROL, &[1]);
        let mut r = FrameReader::new(Cursor::new(wire), MAGIC_ASYNC);
        assert!(matches!(r.next_frame(), Err(Error::Protocol(_))));
    }
}
