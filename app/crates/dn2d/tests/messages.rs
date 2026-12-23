// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Interface 3 through dn2d: bodies both ways, `Dn2dTransport` as the app uses it, the DN2 leaving.

mod common;

use common::{wait_for, Dir, Running};
use dn2d::{Client, ClientEvent, Dn2dTransport};
use obclient::{Event, ParamChange, Transport};
use std::time::Duration;

fn hex(s: &str) -> Vec<u8> {
    s.split_whitespace().map(|b| u8::from_str_radix(b, 16).unwrap()).collect()
}

/// A knob change as the DN2 sends it (obclient's body tests): T3, id 0x0102, value 0x670a.
const KNOB: &str = "e0 02 00 00 04 f3 ff ff ff ff 00 00 00 00 30 05 00 00 00 00 00 06 00 06 00 76 00 00 00 02 01 02 67 0a";

#[test]
fn bodies_go_both_ways_and_only_to_subscribers() {
    let dir = Dir::new("bodies");
    let d = Running::start(dir.config());
    let a = Client::connect(dir.client("a")).unwrap();
    let b = Client::connect(dir.client("b")).unwrap();
    let (ea, eb) = (a.take_events().unwrap(), b.take_events().unwrap());
    a.subscribe(true).unwrap();
    // the echo goes to every subscriber, the sender included
    a.send_body(&[0xff, 1, 2, 3]).unwrap();
    assert_eq!(ea.recv_timeout(Duration::from_secs(2)).unwrap(), ClientEvent::Audio { streaming: false, error: None });
    assert_eq!(ea.recv_timeout(Duration::from_secs(2)).unwrap(), ClientEvent::Body(vec![0x00, 0xfe, 0xfd, 0xfc]));
    assert!(d.fake.inject(hex(KNOB)));
    assert_eq!(ea.recv_timeout(Duration::from_secs(2)).unwrap(), ClientEvent::Body(hex(KNOB)));
    std::thread::sleep(Duration::from_millis(100));
    assert!(eb.try_iter().all(|e| !matches!(e, ClientEvent::Body(_))), "b did not subscribe");
    assert_eq!(d.fake.sent(), vec![vec![0xff, 1, 2, 3]]);
    // the 512-byte rule holds in the client and in dn2d
    assert!(a.send_body(&[0u8; 512]).is_err());
    assert!(a.send_body(&[]).is_err());
}

#[test]
fn the_app_transport_works_through_dn2d() {
    let dir = Dir::new("transport");
    let d = Running::start(dir.config());
    let mut t = Dn2dTransport::new(dir.client("dn2app link"));
    t.connect().unwrap();
    assert!(t.describe().contains("Fake DN2") && t.describe().contains("via dn2d"), "{}", t.describe());
    let rx = t.subscribe().unwrap();
    // an answer from dn2d: it has handled the subscription that was sent before
    t.daemon_status().unwrap();
    // a knob turned on the DN2 arrives as an event
    assert!(d.fake.inject(hex(KNOB)));
    assert_eq!(rx.recv_timeout(Duration::from_secs(2)).unwrap(), Event::Param(ParamChange { track: 2, id: 0x0102, value: 0x670a }));
    // a write from the app reaches the DN2 as the same body UsbTransport would send
    t.set_parameter(2, 0x0102, 0x5000).unwrap();
    let sent = d.fake.sent();
    assert_eq!(sent.len(), 1);
    assert_eq!(&sent[0][14..16], &[0x10, 0x05], "a 10 05 set");
    assert!(t.set_parameter(16, 1, 0).is_err(), "the transport's own checks stay");
    t.request_kit().unwrap();
    assert_eq!(&d.fake.sent()[1][14..16], &[0x20, 0x0e], "a kit request");
    assert!(t.daemon_status().unwrap().contains("dn2app link"));
    // the DN2 leaves: the app's link closes as it does on direct USB
    d.fake.unplug();
    assert!(matches!(rx.recv_timeout(Duration::from_secs(2)).unwrap(), Event::Closed(_)));
    t.close();
    t.close();
}

#[test]
fn the_transport_reads_the_kit_again_after_a_dn2d_restart() {
    let dir = Dir::new("rekit");
    let mut d1 = Running::start(dir.config());
    let mut t = Dn2dTransport::new(dir.client("dn2app link"));
    t.connect().unwrap();
    let _rx = t.subscribe().unwrap();
    d1.stop().unwrap();
    let d2 = Running::start(dir.config());
    let is_kit_request = |b: &Vec<u8>| b.len() > 15 && b[0] == 0xe1 && b[14] == 0x20 && b[15] == 0x0e;
    assert!(wait_for(Duration::from_secs(5), || d2.fake.sent().iter().any(is_kit_request)), "a fresh kit is asked for");
}

#[test]
fn no_dn2_means_no_link() {
    let dir = Dir::new("nodn2");
    let d = Running::start(dir.config());
    d.fake.unplug();
    // the hub opened the fake at start; after the unplug it is gone and stays gone
    assert!(wait_for(Duration::from_secs(2), || Client::connect(dir.client("probe")).unwrap().device().is_none()));
    let mut t = Dn2dTransport::new(dir.client("dn2app link"));
    assert!(matches!(t.connect(), Err(obclient::Error::Busy(why)) if why.contains("no DN2")));
    let c = Client::connect(dir.client("c")).unwrap();
    assert!(c.send_body(&[0xff, 1]).unwrap_err().contains("no DN2"));
    // it comes back: dn2d finds it on its next look
    d.fake.plug();
    assert!(wait_for(Duration::from_secs(2), || c.device().is_some()));
}
