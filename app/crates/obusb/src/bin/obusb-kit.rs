// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! S2 (design/option-b-direct-usb.md): read the active kit straight over USB, read-only.
//! Claims interface 3, keeps reads pending on EP 0x82, sends the same 36-byte `e1 .. 20 0e` request the
//! Engine relays, splits the IN transfers into messages, reassembles the LZ4 kit and prints its tracks.
//! Exit: 0 kit read, 1 no kit within 8 s, 2 cannot open/claim.

use nusb::transfer::{Buffer, Bulk, In, Interrupt, Out};
use nusb::MaybeFuture;
use obclient::kit::{lz4_decompress, Reassembler};
use obclient::overbridge::request_body;
use obclient::Kit;
use obusb::*;
use std::sync::mpsc;
use std::time::{Duration, Instant};

const RUN_FOR: Duration = Duration::from_secs(8);

fn hex(b: &[u8]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" ")
}

/// Length of the message starting at `b[0]`: e0 = 14 + 20, e1 = 14 + 14 + piece length.
fn msg_len(b: &[u8]) -> Option<usize> {
    match b.first()? {
        0xe0 => Some(34),
        0xe1 if b.len() >= 24 => Some(28 + u16::from_be_bytes([b[22], b[23]]) as usize),
        _ => None,
    }
}

fn main() {
    std::process::exit(match run() {
        Ok(c) => c,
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
        .ok_or("no Digitone II in OVERBRIDGE mode on USB")?;
    let dev = info.open().wait().map_err(|e| format!("open: {e}"))?;
    let intf = dev.claim_interface(MSG_INTERFACE).wait().map_err(|e| format!("claim interface {MSG_INTERFACE}: {e}"))?;
    println!("claimed interface {MSG_INTERFACE}");

    let (tx, rx) = mpsc::channel::<Result<Vec<u8>, String>>();
    let mut q = intf.endpoint::<Interrupt, In>(MSG_EP_IN).map_err(|e| e.to_string())?;
    let mut out = intf.endpoint::<Bulk, Out>(MSG_EP_OUT).map_err(|e| e.to_string())?;
    std::thread::spawn(move || {
        for _ in 0..3 {
            q.submit(Buffer::new(1024));
        }
        loop {
            let Some(c) = q.wait_next_complete(Duration::from_secs(3600)) else { return };
            let ok = c.status.is_ok();
            let msg = c.status.map(|()| c.buffer.to_vec()).map_err(|e| e.to_string());
            if tx.send(msg).is_err() || !ok {
                return;
            }
            q.submit(Buffer::new(1024));
        }
    });

    let start = Instant::now();
    let mut sent = false;
    let mut asm = Reassembler::default();
    let mut carry: Vec<u8> = Vec::new();
    let (mut n_in, mut n_e0, mut n_e1) = (0usize, 0usize, 0usize);
    while start.elapsed() < RUN_FOR {
        if !sent && start.elapsed() > Duration::from_millis(200) {
            let req = request_body(1, 0x0e, 0);
            let r = out.transfer_blocking(req.clone().into(), Duration::from_secs(1));
            println!("{:6.3}  OUT {} B {} -> {:?}", start.elapsed().as_secs_f64(), req.len(), hex(&req[..24]), r.status);
            sent = true;
        }
        let data = match rx.recv_timeout(Duration::from_millis(100)) {
            Ok(Ok(d)) => d,
            Ok(Err(e)) => return Err(format!("IN: {e}")),
            Err(mpsc::RecvTimeoutError::Timeout) => continue,
            Err(mpsc::RecvTimeoutError::Disconnected) => break,
        };
        n_in += 1;
        if n_in <= 6 {
            println!("{:6.3}  IN {:4} B  {}", start.elapsed().as_secs_f64(), data.len(), hex(&data[..data.len().min(32)]));
        }
        carry.extend_from_slice(&data);
        while let Some(len) = msg_len(&carry) {
            if carry.len() < len {
                break;
            }
            let m: Vec<u8> = carry.drain(..len).collect();
            if m[0] == 0xe0 {
                n_e0 += 1;
                continue;
            }
            n_e1 += 1;
            if m.len() > 15 && m[14] == 0x21 && m[15] == 0x0e {
                // over USB the DN2 marks its answers dir 00; the Engine relays them as 02 (measured 2026-12-17)
                let mut m = m;
                m[4] = 0x02;
                if let Some(packed) = asm.add_answer(&m).map_err(|e| e.to_string())? {
                    let kit = Kit::parse(&lz4_decompress(&packed).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
                    println!("{:6.3}  KIT \"{}\" ({} IN transfers, {} e0, {} e1)", start.elapsed().as_secs_f64(), kit.name, n_in, n_e0, n_e1);
                    for (i, s) in kit.sounds.iter().enumerate() {
                        println!("  T{:<2} type {:>3}  {}", i + 1, s.machine_type, s.name);
                    }
                    return Ok(0);
                }
            }
        }
        if !carry.is_empty() && msg_len(&carry).is_none() {
            println!("unknown message start: {}", hex(&carry[..carry.len().min(32)]));
            carry.clear();
        }
    }
    println!("no kit: {n_in} IN transfers, {n_e0} e0, {n_e1} e1");
    Ok(1)
}
