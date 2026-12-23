//! One program per DN2, as the Wishes app meets it: a dn2d with a fake DN2 (no USB), held by another program (a child
//! process of this test binary). The app's link says who holds the DN2, its commands stop with that sentence, and the
//! link gets in by itself once that program quits.

use dn2d::daemon;
use dn2d::fake::FakeBackend;
use dn2d::Config;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::time::{Duration, Instant};

fn wait_for(limit: Duration, mut ok: impl FnMut() -> bool) -> bool {
    let end = Instant::now() + limit;
    while Instant::now() < end {
        if ok() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(10));
    }
    ok()
}

/// Run by `another_program_holds_the_dn2` in a child process: a program that holds the DN2 through the dn2d in
/// `DN2UI_HOLD_DIR` until the file `release` appears there. Does nothing in a plain test run.
#[test]
fn hold_the_dn2_elsewhere() {
    let Some(dir) = std::env::var_os("DN2UI_HOLD_DIR").map(PathBuf::from) else { return };
    let o = dn2d::ClientOptions { dir: dir.clone(), name: "Wishes (Live plugin)".into(), spawn: None, connect_timeout: Duration::from_secs(3), reconnect: false };
    let c = dn2d::Client::connect(o).expect("the first program gets the DN2");
    std::fs::write(dir.join("held"), b"").unwrap();
    assert!(wait_for(Duration::from_secs(20), || dir.join("release").exists()), "released by the test");
    drop(c);
}

#[test]
fn another_program_holds_the_dn2() {
    let dir = std::env::temp_dir().join(format!("dn2ui-held-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    let mut cfg = Config::in_dir(dir.clone());
    cfg.idle_exit = None;
    let sock = cfg.socket();
    let stop = Arc::new(AtomicBool::new(false));
    let s2 = stop.clone();
    let (backend, _fake) = FakeBackend::new();
    let daemon = std::thread::spawn(move || daemon::run(cfg, Box::new(backend), s2).unwrap());
    assert!(wait_for(Duration::from_secs(3), || sock.exists()), "dn2d did not come up");
    dn2ui::link::set_dn2d(dir.clone(), None);

    let mut holder = std::process::Command::new(std::env::current_exe().unwrap())
        .args(["hold_the_dn2_elsewhere", "--exact", "--test-threads=1"])
        .env("DN2UI_HOLD_DIR", &dir)
        .stdout(std::process::Stdio::null())
        .spawn()
        .unwrap();
    assert!(wait_for(Duration::from_secs(10), || dir.join("held").exists()), "the other program holds the DN2");
    // the window's link (shown in its status line, tried again every 2 s) and a command
    assert_eq!(dn2ui::link::open_dn2d().err(), Some("Wishes (Live plugin) holds the DN2".to_string()));
    assert_eq!(dn2ui::link::not_held_elsewhere("dn2app wishes command"), Err("Wishes (Live plugin) holds the DN2".to_string()));

    std::fs::write(dir.join("release"), b"").unwrap();
    assert!(holder.wait().unwrap().success());
    assert_eq!(dn2ui::link::not_held_elsewhere("dn2app wishes command"), Ok(()), "free again");
    let t = dn2ui::link::open_dn2d().expect("the next try gets in, no restart");
    // the app's own monitor and editor are parts of the same process: let in beside it
    let monitor = dn2d::Client::connect(dn2ui::link::dn2d_options("dn2app monitor")).expect("same process");
    assert!(monitor.is_connected());
    drop((t, monitor));

    stop.store(true, Relaxed);
    daemon.join().unwrap();
    let _ = std::fs::remove_dir_all(&dir);
}
