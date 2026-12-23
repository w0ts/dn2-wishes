// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2d: owns the DN2's USB interfaces 1-3 for the app and the plugins (design/dn2d.md). Normally started by its
//! first client; exits 10 s after the last one left.

use dn2d::backend::Backend;
use dn2d::daemon::{self, DaemonError, EXIT_ALREADY_RUNNING};
use dn2d::fake::FakeBackend;
use dn2d::Config;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::time::Duration;

const USAGE: &str = "dn2d [--dir DIR] [--idle-exit SECS (0 = never)] [--audio-linger-ms MS] [--usb-blocks 10|12|16|24] [--usb-jitter-ms MS]
     [--fake | --fake-clicks | --fake-kit FILE]
  owns the Digitone II's USB interfaces 1-3; the app and plugins are its clients. --usb-blocks / --usb-jitter-ms: the direct
  USB stream's transfer size and late-delivery allowance (default 24 and 10).
  --fake: a fake DN2 (no USB at all), for tests. --fake-clicks: one whose sequencer follows the host and clicks on
  every quarter note. --fake-kit: a fake DN2 with this kit (a file of dn2app --save-kit).";

#[derive(Debug, Clone, PartialEq)]
enum Dn2 {
    Usb,
    Fake,
    FakeClicks,
    FakeKit(PathBuf),
}

static SIGNALED: AtomicBool = AtomicBool::new(false);

fn parse(args: &[String]) -> Result<(Config, Dn2), String> {
    let mut dir = None;
    let mut idle = None;
    let mut linger = None;
    let mut stream = dn2d::StreamOptions::default();
    let mut dn2 = Dn2::Usb;
    let mut it = args.iter();
    while let Some(a) = it.next() {
        let mut val = |what: &str| it.next().cloned().ok_or(format!("{a} wants {what}"));
        match a.as_str() {
            "--dir" => dir = Some(PathBuf::from(val("a directory")?)),
            "--idle-exit" => idle = Some(val("seconds")?.parse::<u64>().map_err(|_| "--idle-exit wants whole seconds")?),
            "--audio-linger-ms" => linger = Some(val("milliseconds")?.parse::<u64>().map_err(|_| "--audio-linger-ms wants milliseconds")?),
            "--usb-blocks" => stream.transfer_blocks = val("a block count")?.parse().map_err(|_| "--usb-blocks wants 10, 12, 16 or 24")?,
            "--usb-jitter-ms" => stream.jitter_ms = val("milliseconds")?.parse().map_err(|_| "--usb-jitter-ms wants milliseconds")?,
            "--fake" => dn2 = Dn2::Fake,
            "--fake-clicks" => dn2 = Dn2::FakeClicks,
            "--fake-kit" => dn2 = Dn2::FakeKit(PathBuf::from(val("a kit file")?)),
            "-h" | "--help" => return Err(USAGE.into()),
            other => return Err(format!("unknown argument {other}\n{USAGE}")),
        }
    }
    let mut cfg = dir.map(Config::in_dir).unwrap_or_default().for_user();
    cfg.stream = stream.checked()?;
    if let Some(s) = idle {
        cfg.idle_exit = (s > 0).then(|| Duration::from_secs(s));
    }
    if let Some(ms) = linger {
        cfg.audio_linger = Duration::from_millis(ms);
    }
    Ok((cfg, dn2))
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let (cfg, dn2) = match parse(&args) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("{e}");
            std::process::exit(2);
        }
    };
    dn2d::sys::stop_on_signal(&SIGNALED);
    let stop = Arc::new(AtomicBool::new(false));
    let s2 = stop.clone();
    std::thread::spawn(move || {
        while !SIGNALED.load(Relaxed) {
            std::thread::sleep(Duration::from_millis(50));
        }
        s2.store(true, Relaxed);
    });
    let backend: Box<dyn Backend> = match dn2 {
        // direct USB, or on Windows Elektron's Engine when its driver holds the DN2
        Dn2::Usb => dn2d::embedded::user_backend(&cfg),
        _ => {
            let (backend, control) = FakeBackend::new();
            match &dn2 {
                Dn2::FakeClicks => control.use_sequencer(),
                Dn2::FakeKit(f) => match std::fs::read(f) {
                    Ok(raw) => control.set_kit(raw),
                    Err(e) => {
                        eprintln!("dn2d: {}: {e}", f.display());
                        std::process::exit(2);
                    }
                },
                Dn2::Usb | Dn2::Fake => {}
            }
            Box::new(backend)
        }
    };
    match daemon::run(cfg, backend, stop) {
        Ok(()) => {}
        Err(e @ DaemonError::AlreadyRunning(_)) => {
            eprintln!("dn2d: {e}");
            std::process::exit(EXIT_ALREADY_RUNNING);
        }
        Err(e) => {
            eprintln!("dn2d: {e}");
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn a(s: &[&str]) -> Vec<String> {
        s.iter().map(|x| x.to_string()).collect()
    }

    #[test]
    fn arguments() {
        let (c, fake) = parse(&a(&["--dir", "/x/y", "--idle-exit", "0", "--fake", "--audio-linger-ms", "300"])).unwrap();
        assert_eq!((c.dir, c.idle_exit, c.audio_linger, fake), (PathBuf::from("/x/y"), None, Duration::from_millis(300), Dn2::Fake));
        let (c, fake) = parse(&a(&["--idle-exit", "3"])).unwrap();
        assert_eq!((c.idle_exit, fake), (Some(Duration::from_secs(3)), Dn2::Usb));
        assert!(parse(&a(&["--idle-exit"])).is_err());
        assert!(parse(&a(&["--bogus"])).is_err());
        assert_eq!(c.stream, dn2d::StreamOptions::default(), "unchanged without the flags");
        let (c, _) = parse(&a(&["--usb-blocks", "12", "--usb-jitter-ms", "4"])).unwrap();
        assert_eq!(c.stream, dn2d::StreamOptions { transfer_blocks: 12, jitter_ms: 4.0 });
        assert!(parse(&a(&["--usb-blocks", "20"])).is_err(), "only the allowed sizes");
    }
}
