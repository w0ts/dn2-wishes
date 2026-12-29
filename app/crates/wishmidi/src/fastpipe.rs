// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The real fast connection for [`crate::fastread`]: the DN2 switched to USB TRANSFER (87, code 18) through the MIDI
//! port, then its vendor interface 2 opened with nusb (WinUSB on Windows, bound by the DN2's MS OS 2.0 descriptors).
//! The same steps as the web manager's `fastlink.js` `openFast`: a lease of [`LEASE_S`] (the DN2 leaves the mode by
//! itself when the app goes away), the halt cleared at open (an endpoint left stalled by an earlier error), and nothing
//! sent on MIDI while the DN2 re-enumerates.

use crate::fastread::{FastOpen, FastPipe};
use crate::fastusb::{XferStatus, FAST_INTERFACE, FAST_PID, FAST_VID, STATUS_REQUEST, TRANSFER_MODE};
use crate::link::{Reopen, UsbModeWire};
use crate::usbmode::{self, Mode, UsbModeRequest};
use nusb::transfer::{Buffer, Bulk, ControlIn, ControlType, In, Recipient};
use nusb::MaybeFuture;
use std::time::{Duration, Instant};

/// EP2 IN of interface 2.
pub const FAST_EP_IN: u8 = 0x82;
/// The DN2 leaves the mode by itself this long after the last READ of USB MODE (fastlink.js's LEASE_S).
pub const LEASE_S: u16 = 180;
/// How long the DN2 may take to leave the bus and come back after a switch.
pub const COME_BACK: Duration = Duration::from_secs(15);
const PACKET: usize = 512;

/// The vendor interface's EP2 IN and its control requests.
pub struct NusbPipe {
    intf: nusb::Interface,
    ep: nusb::Endpoint<Bulk, In>,
}

impl NusbPipe {
    /// The DN2 in TRANSFER mode, found by its USB ID; `Err` names why it could not be opened.
    pub fn open() -> Result<Self, String> {
        let info = nusb::list_devices()
            .wait()
            .map_err(|e| format!("the USB devices cannot be listed: {e}"))?
            .find(|d| d.vendor_id() == FAST_VID && d.product_id() == FAST_PID)
            .ok_or("the DN2 is not in fast transfer mode")?;
        let dev = info.open().wait().map_err(|e| format!("the DN2 cannot be opened: {e}"))?;
        let intf = dev
            .claim_interface(FAST_INTERFACE)
            .wait()
            .map_err(|e| format!("the DN2's fast interface is held by another program: {e}"))?;
        let mut ep = intf.endpoint::<Bulk, In>(FAST_EP_IN).map_err(|e| format!("endpoint 0x82: {e}"))?;
        ep.clear_halt().wait().map_err(|e| format!("endpoint 0x82 cannot be cleared: {e}"))?;
        Ok(Self { intf, ep })
    }
}

impl FastPipe for NusbPipe {
    fn submit_in(&mut self, len: usize) {
        // an IN transfer asks whole packets; the DN2's 32-byte header ends it early with a short packet
        self.ep.submit(Buffer::new(len.div_ceil(PACKET) * PACKET));
    }

    fn wait_in(&mut self, timeout: Duration) -> Option<Result<Vec<u8>, String>> {
        if self.ep.pending() == 0 {
            return Some(Err("nothing asked of the DN2".into()));
        }
        let c = self.ep.wait_next_complete(timeout)?;
        Some(match c.status {
            Ok(()) => Ok(c.buffer[..c.actual_len].to_vec()),
            Err(e) => Err(format!("the DN2's transfer broke off: {e}")),
        })
    }

    fn cancel_in(&mut self) {
        self.ep.cancel_all();
        while self.ep.pending() > 0 {
            if self.ep.wait_next_complete(Duration::from_secs(1)).is_none() {
                break; // (the host stack keeps it: the endpoint is dropped with the connection)
            }
        }
    }

    fn status(&mut self) -> Result<XferStatus, String> {
        let req = ControlIn {
            control_type: ControlType::Vendor,
            recipient: Recipient::Interface,
            request: STATUS_REQUEST,
            value: 0,
            index: u16::from(FAST_INTERFACE),
            length: 32,
        };
        let b = self.intf.control_in(req, Duration::from_secs(1)).wait().map_err(|e| format!("the DN2 does not answer on USB: {e}"))?;
        XferStatus::decode(&b).ok_or_else(|| format!("a short status ({} bytes)", b.len()))
    }

    fn clear_halt_in(&mut self) -> Result<(), String> {
        self.ep.clear_halt().wait().map_err(|e| e.to_string())
    }
}

/// Opens [`NusbPipe`]s, switching the DN2 to TRANSFER first when it is not in it (again after a drop: it left the mode
/// when it saw nothing for 10 s, or its lease ran out).
#[derive(Default)]
pub struct NusbOpen {
    seq: u16,
}

impl NusbOpen {
    fn next(&mut self) -> u16 {
        self.seq = (self.seq + 1) & 0x7FFF;
        self.seq
    }

    /// Back to the mode the DN2 was in before (close the pipe first: [`crate::fastread::FastSession::close`]).
    pub fn leave<W: UsbModeWire + Reopen>(&mut self, wire: &mut W) -> Result<(), String> {
        let now = Self::ask(wire, &UsbModeRequest::read(self.next()).map_err(|e| e.to_string())?)?;
        if now.answer.is_none_or(|a| a.current_mode != Mode::Transfer) {
            return Ok(());
        }
        let r = Self::ask(wire, &UsbModeRequest::switch_back(self.next()).map_err(|e| e.to_string())?)?;
        let a = r.answer.ok_or("the DN2 did not say whether it switched back")?;
        if r.status != usbmode::Status::Ok {
            return Err(a.reason.busy_text());
        }
        Self::wait_back(wire, Duration::from_millis(u64::from(a.delay_ms)))
    }

    fn ask<W: UsbModeWire>(wire: &mut W, req: &UsbModeRequest) -> Result<usbmode::UsbModeReply, String> {
        let r = wire.exchange_usb_mode(req).map_err(|e| e.to_string())?.ok_or("the DN2 does not answer")?;
        usbmode::decode_reply(&r).map_err(|e| e.to_string())
    }

    /// Sends nothing on MIDI until the port is back (a SysEx cut by the re-enumeration leaks the DN2's memory).
    fn wait_back<W: Reopen>(wire: &mut W, delay: Duration) -> Result<(), String> {
        std::thread::sleep(delay + Duration::from_millis(500));
        let end = Instant::now() + COME_BACK;
        loop {
            match wire.reopen() {
                Ok(()) => return Ok(()),
                Err(e) if Instant::now() > end => return Err(format!("the DN2 did not come back on USB: {e}")),
                Err(_) => std::thread::sleep(Duration::from_millis(200)),
            }
        }
    }
}

impl<W: UsbModeWire + Reopen> FastOpen<W> for NusbOpen {
    type Pipe = NusbPipe;

    fn open(&mut self, wire: &mut W) -> Result<NusbPipe, String> {
        let now = Self::ask(wire, &UsbModeRequest::read(self.next()).map_err(|e| e.to_string())?)?;
        let a = now.answer.ok_or("this firmware has no USB MODE")?;
        if a.offered_modes >> TRANSFER_MODE & 1 == 0 {
            return Err("this firmware has no fast transfer".into());
        }
        if a.current_mode != Mode::Transfer {
            let req = UsbModeRequest::switch(self.next(), Mode::Transfer, false, LEASE_S).map_err(|e| e.to_string())?;
            let r = Self::ask(wire, &req)?;
            let sw = r.answer.ok_or_else(|| format!("the DN2 refused the switch (status {:?})", r.status))?;
            if r.status != usbmode::Status::Ok {
                return Err(sw.reason.busy_text());
            }
            Self::wait_back(wire, Duration::from_millis(u64::from(sw.delay_ms)))?;
        }
        let end = Instant::now() + COME_BACK;
        loop {
            match NusbPipe::open() {
                Ok(p) => return Ok(p),
                Err(e) if Instant::now() > end => return Err(e),
                Err(_) => std::thread::sleep(Duration::from_millis(200)),
            }
        }
    }
}
