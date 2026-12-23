//! The plugin end to end against a dn2d with a fake DN2, in this process and its own directory (no USB at all:
//! `FakeBackend`, and the link never starts a dn2d binary).

use dn2d::daemon;
use dn2d::fake::{FakeBackend, FakeControl, OnSet};
use dn2d::recall::Allow;
use dn2d::Config;
use dn2plug::link::LinkConfig;
use dn2plug::routing::OUTPUTS;
use dn2plug::song::{Answer, Phase};
use dn2plug::status::LinkState;
use dn2plug::Dn2Plug;
use obclient::recall::{Project, Trailers};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::time::{Duration, Instant};

/// The DN2's project as recorded on 2026-12-18 (both layers).
const GET: &[u8] = include_bytes!("../../../testdata/recall_get.raw");

struct FakeDn2d {
    dir: PathBuf,
    stop: Arc<AtomicBool>,
    thread: Option<std::thread::JoinHandle<()>>,
    fake: FakeControl,
}

impl FakeDn2d {
    fn start(tag: &str) -> FakeDn2d {
        let dir = std::env::temp_dir().join(format!("dn2plug-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(&dir).unwrap();
        let mut cfg = Config::in_dir(dir.clone());
        cfg.idle_exit = None;
        cfg.recall = Allow::CopyAndLoad;
        cfg.retry = Duration::from_millis(100);
        cfg.audio_linger = Duration::from_millis(200);
        let sock = cfg.socket();
        let stop = Arc::new(AtomicBool::new(false));
        let s2 = stop.clone();
        let (backend, fake) = FakeBackend::new();
        fake.set_project(GET, OnSet::Load);
        let thread = std::thread::spawn(move || {
            daemon::run(cfg, Box::new(backend), s2).unwrap();
        });
        assert!(wait_for(Duration::from_secs(3), || sock.exists()), "dn2d did not come up");
        FakeDn2d { dir, stop, thread: Some(thread), fake }
    }

    fn link(&self) -> LinkConfig {
        LinkConfig { dir: self.dir.clone(), data: self.dir.join("data"), follow: true, spawn: None, name: "dn2plug test".into(), period: Duration::from_millis(20), retry: Duration::from_millis(200), connect_timeout: Duration::from_secs(2) }
    }
}

impl Drop for FakeDn2d {
    fn drop(&mut self) {
        self.stop.store(true, Relaxed);
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
        let _ = std::fs::remove_dir_all(&self.dir);
    }
}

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

fn outputs(n: usize) -> Vec<Vec<Vec<f32>>> {
    vec![vec![vec![0.0; n]; 2]; OUTPUTS]
}

/// Call the plugin like a host at 48 kHz for `blocks` blocks of `n`, in real time. Returns the last block.
fn run_blocks(p: &mut Dn2Plug, n: usize, blocks: usize) -> Vec<Vec<Vec<f32>>> {
    let mut out = outputs(n);
    let period = Duration::from_secs_f64(n as f64 / 48_000.0);
    let t0 = Instant::now();
    for b in 0..blocks {
        p.render(&mut out, n);
        let due = t0 + period * (b as u32 + 1);
        if let Some(d) = due.checked_duration_since(Instant::now()) {
            std::thread::sleep(d);
        }
    }
    out
}

#[test]
fn the_fake_dn2_plays_through_the_routing() {
    let d = FakeDn2d::start("play");
    let mut p = Dn2Plug::with_link_config(d.link());
    let st = p.status();
    let latency = p.prepare(48_000.0, 256);
    // "Tight starts" is off by default (the User, 2026-12-20): following the host adds nothing to the latency
    assert_eq!(latency, dn2plug::engine::latency_samples(256, 48_000.0, dn2plug::DEFAULT_SAFETY_MS as u32));
    assert!(wait_for(Duration::from_secs(3), || st.state() == LinkState::Connected), "state {:?} {}", st.state(), st.error());
    assert_eq!(st.device(), dn2d::fake::FAKE_NAME);
    let out = run_blocks(&mut p, 256, 300); // 1.6 s
    assert!(st.streaming.load(Relaxed), "dn2d streams for us");
    assert!(st.running.load(Relaxed), "primed and playing");
    assert_eq!(st.underruns.load(Relaxed), 0);
    // default routing: MAIN (channel 0/1) on Out 1, T1 (channel 2/3) on Out 2; the fake's channel c is a ramp
    // scaled by (1 - c/64), so T1 / MAIN = (1 - 2/64) / 1 wherever MAIN is clearly away from zero
    let (main_l, t1_l) = (&out[0][0], &out[1][0]);
    let mut checked = 0;
    for k in 0..256 {
        if main_l[k].abs() > 0.05 {
            let ratio = t1_l[k] / main_l[k];
            assert!((ratio - (1.0 - 2.0 / 64.0)).abs() < 0.01, "frame {k}: {} / {}", t1_l[k], main_l[k]);
            checked += 1;
        }
    }
    assert!(checked > 100, "only {checked} frames away from zero");
    // every bus on its own output, all 42 channels: Out 16 = T15 (channel 30), Out 17 = T16 (32), Out 18..20 = DELAY,
    // REVERB, CHORUS (34, 36, 38), Out 21 = IN (40); right = left + 1
    for (port, left) in [(15, 30.0), (16, 32.0), (17, 34.0), (18, 36.0), (19, 38.0), (20, 40.0)] {
        for (ch, c) in [(0, left), (1, left + 1.0)] {
            let o = &out[port][ch];
            let want = (1.0 - c / 64.0) / (1.0 - [0.0, 1.0][ch] / 64.0);
            let main = &out[0][ch];
            assert!(
                o.iter().zip(main).filter(|(_, m)| m.abs() > 0.05).all(|(o, m)| ((o / m) - want).abs() < 0.01),
                "Out {} channel {ch}: not DN2 channel {c}",
                port + 1
            );
        }
    }
}

/// A host plays a song twice with a stop between; every quarter note of the DN2's sequencer must come out of the plugin
/// on the host's grid, `latency` later. Returns the usual (median) and the worst distance in ms. The worst one depends on how
/// late this test's own threads get their turn, so it only has to keep the User's 1 ms.
/// `tight`: "Tight starts" on, both starts land on their first beat. Off (the default): the DN2 is told with no head start,
/// so each start is late and comes in on the next bar (`clock.rs`); the beats of the first bar after a start are not heard.
fn beats_on_the_grid(tag: &str, rate: f64, block: usize, bpm: f64, tight: bool) -> (f64, f64) {
    let d = FakeDn2d::start(tag);
    d.fake.use_sequencer();
    let cfg = d.link();
    let params = dn2plug::Dn2Params::new(cfg.follow).with_tight(tight);
    let mut p = Dn2Plug::with_params(cfg, params);
    let latency = p.prepare(rate as f32, block as u32) as f64;
    let st = p.status();
    assert!(wait_for(Duration::from_secs(3), || st.state() == LinkState::Connected));
    let per_sample = bpm / 60.0 / rate;
    let mut out = outputs(block);
    let (mut clicks, mut grid) = (Vec::new(), Vec::new());
    let mut beats = 0.0;
    let t0 = Instant::now();
    let seconds = |s: f64| (s * rate / block as f64) as usize;
    // stopped, playing from the start, stopped, playing from bar 3
    let (a, b, c, e) = (seconds(2.0), seconds(7.0), seconds(8.0), seconds(12.0));
    // the first bar after each start (beats 0 and 8, 4/4) is not heard without tight starts
    let unheard = |beat: f64| !tight && ((0.0..4.0).contains(&beat) || (8.0..12.0).contains(&beat));
    for k in 0..e {
        let playing = (a..b).contains(&k) || k >= c;
        if k == c {
            beats = 8.0;
        }
        p.at(Some(dn2plug::clock::HostTime { playing, bpm, beats, bar_start: None, signature: (4, 4), loop_beats: None }));
        p.render(&mut out, block);
        for (s, v) in out[0][0].iter().enumerate() {
            // the click is one frame long; at another rate the interpolation spreads it over two samples
            if v.abs() > 0.2 {
                clicks.push((k * block + s) as f64);
            }
        }
        if playing {
            for s in 0..block {
                let at = beats + s as f64 * per_sample;
                if (at.floor() > (at - per_sample).floor() || (s == 0 && at == at.floor())) && !unheard(at.floor()) {
                    grid.push((k * block + s) as f64 + latency);
                }
            }
            beats += block as f64 * per_sample;
        }
        let due = t0 + Duration::from_secs_f64((k + 1) as f64 * block as f64 / rate);
        if let Some(w) = due.checked_duration_since(Instant::now()) {
            std::thread::sleep(w);
        }
    }
    assert!(st.trip_measured.load(Relaxed), "the round trip was measured");
    assert_eq!((st.underruns.load(Relaxed), st.late_starts.load(Relaxed)), (0, if tight { 0 } else { 2 }));
    let (messages, bad, starts) = d.fake.heard();
    assert!(messages > 500 && bad == 0 && starts == 2, "{messages} messages, {bad} bad, {starts} starts");
    assert_eq!(d.fake.held(), 3);
    drop(p);
    assert!(wait_for(Duration::from_secs(5), || d.fake.held() == 0), "the DN2 is let go of when the plugin goes");
    assert_eq!(d.fake.heard().1, 0);
    let last = (e * block) as f64;
    let mut worst = 0.0f64;
    let mut all = Vec::new();
    let mut seen = 0;
    for g in grid.iter().filter(|g| **g < last - 10.0) {
        let near = clicks.iter().map(|c| c - g).min_by(|x, y| x.abs().total_cmp(&y.abs())).unwrap();
        // a beat within the latency after the stop may be cut
        if near.abs() > 1_000.0 && *g > b as f64 * block as f64 && *g < c as f64 * block as f64 {
            continue;
        }
        worst = worst.max(near.abs());
        all.push(near);
        seen += 1;
    }
    assert!(seen as f64 > if tight { 8.0 } else { 4.0 } * bpm / 60.0, "{seen} beats seen");
    eprintln!("{tag}: {seen} beats, worst {worst:.2} samples = {:.3} ms; each: {all:.1?}", worst * 1000.0 / rate);
    all.iter_mut().for_each(|v| *v = v.abs() * 1000.0 / rate);
    all.sort_by(f64::total_cmp);
    (all[all.len() / 2], all[all.len() - 1])
}

#[test]
fn the_dn2_hits_the_hosts_grid_at_48_khz() {
    let (usual, worst) = beats_on_the_grid("grid48", 48_000.0, 256, 125.0, true);
    assert!(usual <= 0.0625 && worst < 1.0, "{usual} ms, worst {worst} ms");
}

#[test]
fn the_dn2_hits_the_hosts_grid_at_44_khz_with_odd_numbers() {
    let (usual, worst) = beats_on_the_grid("grid44", 44_100.0, 441, 93.7, true);
    assert!(usual <= 0.0625 && worst < 1.0, "{usual} ms, worst {worst} ms");
}

/// The default: no head start. Each start comes in on the next bar, and from there the DN2 is on the grid as tightly.
#[test]
fn without_tight_starts_the_dn2_joins_on_the_next_bar() {
    let (usual, worst) = beats_on_the_grid("gridloose", 48_000.0, 256, 125.0, false);
    assert!(usual <= 0.0625 && worst < 1.0, "{usual} ms, worst {worst} ms");
}

#[test]
fn a_second_instance_is_silent_until_the_first_goes() {
    let d = FakeDn2d::start("two");
    let mut a = Dn2Plug::with_link_config(d.link());
    let mut b = Dn2Plug::with_link_config(d.link());
    a.prepare(48_000.0, 256);
    assert!(wait_for(Duration::from_secs(3), || a.status().state() == LinkState::Connected));
    b.prepare(48_000.0, 256);
    assert!(wait_for(Duration::from_secs(2), || b.status().state() == LinkState::OtherInstance));
    let out = run_blocks(&mut b, 256, 40);
    assert!(out.iter().flatten().flatten().all(|&v| v == 0.0), "the second instance is silent");
    drop(a);
    assert!(wait_for(Duration::from_secs(3), || b.status().state() == LinkState::Connected), "b takes over: {:?}", b.status().state());
    let _ = run_blocks(&mut b, 256, 200);
    assert!(b.status().running.load(Relaxed));
}

#[test]
fn without_dn2d_it_is_silent_and_says_so() {
    let dir = std::env::temp_dir().join(format!("dn2plug-none-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let cfg = LinkConfig { dir: dir.clone(), data: dir.join("data"), follow: true, spawn: None, name: "t".into(), period: Duration::from_millis(20), retry: Duration::from_millis(200), connect_timeout: Duration::from_millis(300) };
    let mut p = Dn2Plug::with_link_config(cfg);
    p.prepare(44_100.0, 512);
    assert!(wait_for(Duration::from_secs(3), || p.status().state() == LinkState::NoDn2d));
    assert!(p.status().error().contains("no dn2d"), "{}", p.status().error());
    let t0 = Instant::now();
    let out = run_blocks(&mut p, 512, 10);
    assert!(t0.elapsed() < Duration::from_millis(500), "never blocks");
    assert!(out.iter().flatten().flatten().all(|&v| v == 0.0));
    drop(p);
    let _ = std::fs::remove_dir_all(&dir);
}

/// Save a song with one project on the DN2, change the DN2, open the song again: its project is back.
#[test]
fn a_song_brings_its_project_back() {
    let d = FakeDn2d::start("recall");
    let saved = {
        let mut a = Dn2Plug::with_link_config(d.link());
        a.prepare(48_000.0, 256);
        assert!(wait_for(Duration::from_secs(3), || a.status().state() == LinkState::Connected));
        let song = a.params_arc().song.0.clone();
        let t0 = Instant::now();
        let first = song.save();
        assert!(t0.elapsed() < Duration::from_millis(50), "a save does not wait for the DN2");
        assert!(wait_for(Duration::from_secs(5), || song.has_project()), "{}", song.line());
        let second = song.save();
        assert_ne!(first.split(' ').next(), second.split(' ').next(), "every save gets its own copy");
        second
    };
    // the host closed right after the save: dn2d files the copy by itself
    let filed = d.link().data.join("songs").join(format!("{}.dn2r", saved.split(' ').next().unwrap()));
    assert!(wait_for(Duration::from_secs(8), || filed.exists()), "no {}", filed.display());
    let original = Project::from_wire(GET).unwrap();
    let mut image = original.image().to_vec();
    image[0xae_02ec] ^= 1;
    d.fake.set_project(&Project::from_image(&image).unwrap().to_wire(Trailers::Cut).unwrap(), OnSet::Load);
    let mut b = Dn2Plug::with_link_config(d.link());
    let song = b.params_arc().song.0.clone();
    song.load(&saved);
    b.prepare(48_000.0, 256);
    assert!(wait_for(Duration::from_secs(8), || song.phase() == Phase::Ask), "{:?} {}", song.phase(), song.line());
    assert_ne!(Project::from_wire(&d.fake.project().unwrap()).unwrap().inner(), original.inner(), "nothing is loaded before the yes");
    song.answer(Answer::Yes);
    assert!(wait_for(Duration::from_secs(15), || song.phase() == Phase::Follow), "{:?} {}", song.phase(), song.line());
    assert_eq!(Project::from_wire(&d.fake.project().unwrap()).unwrap().inner(), original.inner());
    assert_eq!(std::fs::read_dir(d.dir.join("snapshots")).unwrap().count(), 1, "what the DN2 held before is kept");
}

/// Run by `another_program_holds_the_dn2_until_it_quits` in a child process of this test binary: a program (the Wishes
/// app, say) that holds the DN2 through the dn2d in `DN2PLUG_HOLD_DIR` until the file `release` appears there. Does
/// nothing in a plain test run.
#[test]
fn hold_the_dn2_elsewhere() {
    let Some(dir) = std::env::var_os("DN2PLUG_HOLD_DIR").map(PathBuf::from) else { return };
    let o = dn2d::ClientOptions { dir: dir.clone(), name: "Wishes app".into(), spawn: None, connect_timeout: Duration::from_secs(3), reconnect: false };
    let c = dn2d::Client::connect(o).expect("the first program gets the DN2");
    std::fs::write(dir.join("held"), b"").unwrap();
    assert!(wait_for(Duration::from_secs(20), || dir.join("release").exists()), "released by the test");
    drop(c);
}

/// One program per DN2: the plugin (another process than the app) says who holds the DN2 and attaches by itself once
/// that program quits, without a restart.
#[test]
fn another_program_holds_the_dn2_until_it_quits() {
    let d = FakeDn2d::start("held");
    let mut holder = std::process::Command::new(std::env::current_exe().unwrap())
        .args(["hold_the_dn2_elsewhere", "--exact", "--test-threads=1"])
        .env("DN2PLUG_HOLD_DIR", &d.dir)
        .stdout(std::process::Stdio::null())
        .spawn()
        .unwrap();
    assert!(wait_for(Duration::from_secs(10), || d.dir.join("held").exists()), "the other program holds the DN2");
    let mut p = Dn2Plug::with_link_config(d.link());
    let mut second = Dn2Plug::with_link_config(d.link());
    p.prepare(48_000.0, 256);
    let st = p.status();
    assert!(wait_for(Duration::from_secs(3), || st.state() == LinkState::NoDn2d && st.error().contains("Wishes app holds the DN2")), "{:?} {}", st.state(), st.error());
    assert_eq!(dn2plug::status::no_dn2d_line(&st.error()), "Wishes app holds the DN2 (the plugin connects by itself once it quits)");
    std::fs::write(d.dir.join("release"), b"").unwrap();
    assert!(holder.wait().unwrap().success());
    assert!(wait_for(Duration::from_secs(3), || st.state() == LinkState::Connected), "attached by itself: {:?} {}", st.state(), st.error());
    let _ = run_blocks(&mut p, 256, 200);
    assert!(st.running.load(Relaxed), "and plays");
    // a second instance in the same host (the same process) is not refused by dn2d: the plugin's own lock keeps it silent
    second.prepare(48_000.0, 256);
    assert!(wait_for(Duration::from_secs(2), || second.status().state() == LinkState::OtherInstance));
}
