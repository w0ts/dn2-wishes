// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! E1 (design/option-b-direct-usb.md): claim the DN2's Overbridge message interface (3) for at most
//! 10 s, keep a read pending on EP 0x82, print everything the DN2 sends, send ONE echo request
//! (ff 01 02 03) on EP 0x02 and look for its inverted answer. No alt setting, no configuration,
//! no audio, no other write. Exit: 0 echo seen, 1 no echo, 2 cannot claim (driver still holds it).

use nusb::transfer::{Buffer, Bulk, In, Interrupt, Out};
use nusb::MaybeFuture;
use obusb::*;
use std::sync::mpsc;
use std::time::{Duration, Instant};

const RUN_FOR: Duration = Duration::from_secs(10);
const ECHO: [u8; 4] = [0xff, 0x01, 0x02, 0x03];

fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" ")
}

fn main() {
    std::process::exit(match run() {
        Ok(code) => code,
        Err(e) => {
            eprintln!("error: {e}");
            2
        }
    });
}

fn run() -> Result<i32, String> {
    let info = nusb::list_devices()
        .wait()
        .map_err(|e| e.to_string())?
        .find(|d| d.vendor_id() == ELEKTRON_VID && d.product_id() == DN2_OB_PID)
        .ok_or("no Digitone II in OVERBRIDGE mode (1935:0b34) on USB")?;
    println!("found {:?} {:04x}:{:04x}", info.product_string(), info.vendor_id(), info.product_id());
    let dev = info.open().wait().map_err(|e| format!("open: {e}"))?;
    let intf = dev
        .claim_interface(MSG_INTERFACE)
        .wait()
        .map_err(|e| format!("claim interface {MSG_INTERFACE}: {e} (is Elektron's driver extension still on?)"))?;
    println!("claimed interface {MSG_INTERFACE}");

    let (tx, rx) = mpsc::channel::<Result<Vec<u8>, String>>();
    let mut q = intf.endpoint::<Interrupt, In>(MSG_EP_IN).map_err(|e| e.to_string())?;
    let mut out = intf.endpoint::<Bulk, Out>(MSG_EP_OUT).map_err(|e| e.to_string())?;
    std::thread::spawn(move || {
        // the firmware waits for a 128-byte first read; keep two reads pending at all times
        q.submit(Buffer::new(128));
        q.submit(Buffer::new(128));
        loop {
            let Some(c) = q.wait_next_complete(Duration::from_secs(3600)) else { return };
            let ok = c.status.is_ok();
            let msg = c.status.map(|()| c.buffer.to_vec()).map_err(|e| e.to_string());
            if tx.send(msg).is_err() || !ok {
                return;
            }
            q.submit(Buffer::new(128));
        }
    });

    let want = echo_expected(&ECHO);
    let start = Instant::now();
    let mut sent_at: Option<Instant> = None;
    let mut seen = false;
    let mut n_in = 0usize;
    while start.elapsed() < RUN_FOR {
        // send the echo once the first read has come back, or after 1 s without any
        if sent_at.is_none() && (n_in > 0 || start.elapsed() > Duration::from_secs(1)) {
            let r = out.transfer_blocking(ECHO.to_vec().into(), Duration::from_secs(1));
            println!("{:6.3}  OUT ep02 {} -> {:?}", start.elapsed().as_secs_f64(), hex(&ECHO), r.status);
            sent_at = Some(Instant::now());
        }
        match rx.recv_timeout(Duration::from_millis(100)) {
            Ok(Ok(data)) => {
                n_in += 1;
                let shown = &data[..data.len().min(64)];
                println!("{:6.3}  IN  ep82 {:3} B  {}", start.elapsed().as_secs_f64(), data.len(), hex(shown));
                if data.windows(want.len()).any(|w| w == want.as_slice()) {
                    println!("ECHO SEEN: {}", hex(&want));
                    seen = true;
                }
            }
            Ok(Err(e)) => {
                println!("IN error: {e}");
                break;
            }
            Err(mpsc::RecvTimeoutError::Timeout) => {}
            Err(mpsc::RecvTimeoutError::Disconnected) => break,
        }
        if seen && sent_at.is_some_and(|t| t.elapsed() > Duration::from_secs(1)) {
            break;
        }
    }
    println!("{n_in} IN transfers; echo {}", if seen { "seen" } else { "NOT seen" });
    Ok(if seen { 0 } else { 1 })
}
