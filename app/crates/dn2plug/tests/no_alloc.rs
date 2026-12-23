//! The process path allocates nothing. nice-plug's `assert_process_allocs` installs assert_no_alloc's allocator;
//! inside `assert_no_alloc(..)` any allocation aborts this test binary (debug build). The plugin runs against no
//! dn2d first, then against an in-process dn2d with a fake DN2 (its own directory: no USB), so the reader handover,
//! the priming and the playing all happen inside the guard.

use nice_assert_no_alloc::assert_no_alloc;
use dn2d::daemon;
use dn2d::fake::FakeBackend;
use dn2d::Config;
use dn2plug::link::LinkConfig;
use dn2plug::routing::OUTPUTS;
use dn2plug::status::LinkState;
use dn2plug::Dn2Plug;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::time::{Duration, Instant};

fn guarded_blocks(p: &mut Dn2Plug, out: &mut Vec<Vec<Vec<f32>>>, n: usize, blocks: usize) {
    let period = Duration::from_secs_f64(n as f64 / 48_000.0);
    for _ in 0..blocks {
        assert_no_alloc(|| {
            p.at(Some(dn2plug::clock::HostTime { playing: true, bpm: 120.0, beats: 0.0, bar_start: None, signature: (4, 4), loop_beats: None }));
            p.render(out, n)
        });
        std::thread::sleep(period);
    }
}

#[test]
fn render_never_allocates() {
    let dir = std::env::temp_dir().join(format!("dn2plug-alloc-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    let link = LinkConfig { dir: dir.clone(), data: dir.join("data"), follow: true, spawn: None, name: "alloc test".into(), period: Duration::from_millis(20), retry: Duration::from_millis(100), connect_timeout: Duration::from_millis(500) };
    let mut out = vec![vec![vec![0.0f32; 256]; 2]; OUTPUTS];

    // no dn2d yet: silent blocks
    let mut p = Dn2Plug::with_link_config(link);
    p.prepare(48_000.0, 256);
    guarded_blocks(&mut p, &mut out, 256, 20);

    // dn2d appears: the link hands a reader over (taken inside render), priming, then playing
    let mut cfg = Config::in_dir(dir.clone());
    cfg.idle_exit = None;
    let stop = Arc::new(AtomicBool::new(false));
    let s2 = stop.clone();
    let (backend, _fake) = FakeBackend::new();
    let d = std::thread::spawn(move || daemon::run(cfg, Box::new(backend), s2).unwrap());
    let end = Instant::now() + Duration::from_secs(5);
    while p.status().state() != LinkState::Connected && Instant::now() < end {
        guarded_blocks(&mut p, &mut out, 256, 1);
    }
    assert_eq!(p.status().state(), LinkState::Connected);
    guarded_blocks(&mut p, &mut out, 256, 200);
    assert!(p.status().running.load(Relaxed), "it played");
    assert!(out[0][0].iter().any(|&v| v != 0.0));
    drop(p);
    stop.store(true, Relaxed);
    d.join().unwrap();
    let _ = std::fs::remove_dir_all(&dir);
}
