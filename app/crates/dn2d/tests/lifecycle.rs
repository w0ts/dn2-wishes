// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d's lifecycle: one instance only, clients reconnect after a restart, launch on demand, idle exit.

mod common;

use common::{wait_for, Dir, Running};
use dn2d::sys::UnixStream;
use dn2d::daemon::{self, DaemonError, EXIT_ALREADY_RUNNING};
use dn2d::fake::{FakeBackend, FAKE_NAME};
use dn2d::proto::{read_msg, write_msg, Msg};
use dn2d::{Client, ClientEvent, SpawnSpec};
use std::process::Command;
use std::sync::atomic::AtomicBool;
use std::sync::Arc;
use std::time::Duration;

const BIN: &str = env!("CARGO_BIN_EXE_dn2d");

#[test]
fn a_second_dn2d_refuses() {
    let dir = Dir::new("second");
    let _first = Running::start(dir.config());
    // in this process
    let r = daemon::run(dir.config(), Box::new(FakeBackend::new().0), Arc::new(AtomicBool::new(false)));
    assert_eq!(r, Err(DaemonError::AlreadyRunning(Some(std::process::id()))));
    // and the real binary
    let out = Command::new(BIN).args(["--fake", "--dir"]).arg(&dir.0).output().unwrap();
    assert_eq!(out.status.code(), Some(EXIT_ALREADY_RUNNING), "{}", String::from_utf8_lossy(&out.stderr));
    assert!(String::from_utf8_lossy(&out.stderr).contains("another dn2d runs"));
    // the first one is untouched
    let c = Client::connect(dir.client("after")).unwrap();
    assert_eq!(c.device().as_deref(), Some(FAKE_NAME));
}

#[test]
fn a_client_of_another_protocol_is_refused() {
    let dir = Dir::new("proto");
    let _d = Running::start(dir.config());
    let mut s = UnixStream::connect(dir.0.join("dn2d.sock")).unwrap();
    write_msg(&mut s, &Msg::Hello { version: 99, name: "future".into() }).unwrap();
    assert!(matches!(read_msg(&mut s).unwrap(), Some(Msg::Refused(why)) if why.contains("protocol 99")));
    let mut s = UnixStream::connect(dir.0.join("dn2d.sock")).unwrap();
    write_msg(&mut s, &Msg::Status).unwrap();
    assert!(matches!(read_msg(&mut s).unwrap(), Some(Msg::Refused(_))));
}

#[test]
fn clients_reconnect_after_a_dn2d_restart() {
    let dir = Dir::new("restart");
    let mut d1 = Running::start(dir.config());
    let c = Client::connect(dir.client("plugin 1")).unwrap();
    let ev = c.take_events().unwrap();
    c.subscribe(true).unwrap();
    c.set_audio(true).unwrap();
    assert!(wait_for(Duration::from_secs(3), || d1.fake.audio_starts() == 1));
    let shm1 = c.shm_name();
    assert_eq!(c.generation(), 0);
    d1.stop().unwrap();
    assert!(wait_for(Duration::from_secs(3), || !c.is_connected()), "the client sees dn2d go");
    assert!(c.send_body(&[0xff, 1]).is_err(), "no dn2d: a send fails at once");
    let d2 = Running::start(dir.config());
    assert!(wait_for(Duration::from_secs(5), || c.is_connected()), "the client is back");
    assert!(ev.iter().take(20).any(|e| e == ClientEvent::Reconnected));
    assert_eq!(c.generation(), 1);
    assert_eq!(c.device().as_deref(), Some(FAKE_NAME));
    assert_eq!(c.shm_name(), shm1, "same directory, same shared-memory name (a new region)");
    // its wishes came back with it: audio streams again, bodies arrive again
    assert!(wait_for(Duration::from_secs(3), || d2.fake.audio_starts() == 1), "audio restarted for it");
    c.send_body(&[0xff, 0x10, 0x20]).unwrap();
    let got = ev.recv_timeout(Duration::from_secs(2));
    let mut seen = vec![got.unwrap()];
    seen.extend(ev.try_iter());
    assert!(seen.contains(&ClientEvent::Body(vec![0x00, 0xef, 0xdf])), "{seen:?}");
}

#[test]
fn started_on_demand_and_gone_when_idle() {
    let dir = Dir::new("spawn");
    let mut o = dir.client("app");
    o.spawn = Some(SpawnSpec { exe: BIN.into(), args: vec!["--fake".into(), "--idle-exit".into(), "1".into()] });
    let c = Client::connect(o).unwrap();
    let pid = c.daemon_pid();
    assert_ne!(pid, std::process::id(), "a separate dn2d process");
    assert_eq!(c.device().as_deref(), Some(FAKE_NAME));
    let st = c.status(Duration::from_secs(2)).unwrap();
    assert!(st.contains("fake link") && st.contains("\"app\""), "{st}");
    // while it runs, a second binary refuses
    let out = Command::new(BIN).args(["--fake", "--dir"]).arg(&dir.0).output().unwrap();
    assert_eq!(out.status.code(), Some(EXIT_ALREADY_RUNNING));
    drop(c);
    // its lock goes with its process
    let gone = || dn2d::daemon::acquire_lock(&dir.0.join("dn2d.lock")).is_ok();
    assert!(wait_for(Duration::from_secs(5), gone), "dn2d exits 1 s after its last client");
    assert!(!dir.0.join("dn2d.sock").exists(), "and removes its socket");
    let log = std::fs::read_to_string(dir.0.join("dn2d.log")).unwrap();
    assert!(log.contains("exiting") && log.contains("stopped"), "{log}");
}

/// A host waiting for the DN2 asks "who holds it?" (`holders`) every few hundred ms: those questions do not keep an idle
/// dn2d alive (2026-12-22: Fades asked every 3 s, dn2d's 10 s idle exit never came, the DN2 stayed out of its reach).
#[test]
fn holders_questions_do_not_keep_dn2d_alive() {
    let dir = Dir::new("probe");
    let mut o = dir.client("app");
    o.spawn = Some(SpawnSpec { exe: BIN.into(), args: vec!["--fake".into(), "--idle-exit".into(), "1".into()] });
    drop(Client::connect(o).unwrap());
    let gone = || dn2d::daemon::acquire_lock(&dir.0.join("dn2d.lock")).is_ok();
    let end = std::time::Instant::now() + Duration::from_secs(5);
    let mut exited = false;
    while std::time::Instant::now() < end {
        if gone() {
            exited = true;
            break;
        }
        let _ = dn2d::holders(&dir.0, "host", Duration::from_secs(1));
        std::thread::sleep(Duration::from_millis(300));
    }
    assert!(exited, "dn2d exits 1 s after its last real client although a host keeps asking who holds the DN2");
}
