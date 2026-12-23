// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What a dn2d client that only subscribes (as the plugin does, with no window and no kit read) hears of the DN2 for a
//! few seconds: every body, and the parameter changes among them. Reads only.
//!
//!     cargo run --release -p dn2d --example body_listen -- SECONDS
//!
//! dn2d is started on demand (`$DN2D_EXE`, else next to this program).

use dn2d::{Client, ClientEvent, ClientOptions};
use obclient::transport::Event;
use std::time::{Duration, Instant};

fn main() -> Result<(), String> {
    let seconds: f64 = std::env::args().nth(1).and_then(|s| s.parse().ok()).ok_or("usage: body_listen SECONDS")?;
    let c = Client::connect(ClientOptions::new("body_listen"))?;
    c.subscribe(true)?;
    let events = c.take_events().ok_or("dn2d gave no events")?;
    println!("DN2: {}", c.device().unwrap_or_else(|| "none".into()));
    let t0 = Instant::now();
    let (mut bodies, mut params) = (0u32, 0u32);
    while let Some(left) = Duration::from_secs_f64(seconds).checked_sub(t0.elapsed()) {
        match events.recv_timeout(left) {
            Ok(ClientEvent::Body(b)) => {
                bodies += 1;
                let ev = obclient::body::dispatch(&b);
                if matches!(ev, Some(Event::Param(_) | Event::SeqMute { .. })) {
                    params += 1;
                }
                let head: String = b.iter().take(12).map(|x| format!("{x:02x}")).collect();
                println!("{:7.2} s  body {} B {head}  {ev:?}", t0.elapsed().as_secs_f64(), b.len());
            }
            Ok(other) => println!("{:7.2} s  {other:?}", t0.elapsed().as_secs_f64()),
            Err(_) => break,
        }
    }
    println!("{bodies} bodies, {params} parameter changes in {seconds} s");
    Ok(())
}
