// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The audio stream on demand: it runs only while a client wants it, and the shared ring carries the fake's frames.

mod common;

use common::{wait_for, Dir, Running};
use dn2d::fake::fake_sample;
use dn2d::{Client, RingReader, Shm};
use std::time::Duration;

#[test]
fn the_stream_runs_only_while_wanted() {
    let dir = Dir::new("ondemand");
    let d = Running::start(dir.config());
    let a = Client::connect(dir.client("monitor")).unwrap();
    let b = Client::connect(dir.client("plugin")).unwrap();
    let shm = Shm::open(&a.shm_name()).unwrap();
    std::thread::sleep(Duration::from_millis(300));
    assert_eq!((d.fake.audio_starts(), shm.streaming(), shm.written()), (0, false, 0), "nobody asked: no stream");
    a.set_audio(true).unwrap();
    assert!(wait_for(Duration::from_secs(2), || shm.streaming() && shm.written() > 4800));
    assert!(wait_for(Duration::from_secs(1), || a.audio().0), "AUDIO_STATE told the client");
    b.set_audio(true).unwrap();
    a.set_audio(false).unwrap();
    std::thread::sleep(Duration::from_millis(500)); // past the 200 ms linger
    assert!(shm.streaming(), "b still wants it");
    b.set_audio(false).unwrap();
    assert!(wait_for(Duration::from_secs(2), || !shm.streaming()), "stopped after the linger");
    let w = shm.written();
    std::thread::sleep(Duration::from_millis(100));
    assert_eq!(shm.written(), w, "nothing written while stopped");
    assert_eq!(d.fake.audio_starts(), 1, "one start for both clients");
    // a client that leaves counts as not wanting it
    b.set_audio(true).unwrap();
    assert!(wait_for(Duration::from_secs(2), || shm.streaming()));
    drop(b);
    assert!(wait_for(Duration::from_secs(2), || !shm.streaming()));
}

#[test]
fn readers_get_the_fake_frames_in_order_with_stamps() {
    let dir = Dir::new("frames");
    let d = Running::start(dir.config());
    let c = Client::connect(dir.client("reader")).unwrap();
    let mut r = RingReader::new(Shm::open(&c.shm_name()).unwrap());
    c.set_audio(true).unwrap();
    let mut out = vec![0.0f32; 4096 * 2];
    let mut got = 0usize;
    let mut first: Option<u64> = None;
    while got < 48_000 / 2 {
        let n = r.read(&[0, 41], &mut out, 4096);
        for k in 0..n {
            // which fake frame is this? the reader started at 0 and the fake's counter starts at 0 too
            let f = r.position() - n as u64 + k as u64;
            first.get_or_insert(f);
            assert_eq!([out[2 * k], out[2 * k + 1]], [fake_sample(0, f), fake_sample(41, f)], "frame {f}");
        }
        got += n;
        if n == 0 {
            std::thread::sleep(Duration::from_millis(1));
        }
    }
    assert_eq!(r.overruns, 0);
    let s = r.shm().latest_stamp().unwrap();
    assert!(s.frame_end.is_multiple_of(168) && s.frame_end <= r.shm().written() && s.host_ticks > 0, "{s:?}");
    assert!(d.fake.frames() >= got as u64);
}
