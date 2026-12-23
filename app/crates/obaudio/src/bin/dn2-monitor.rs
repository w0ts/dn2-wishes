// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
use obaudio::engine::{Config, Engine};
use obaudio::hal;
use obaudio::source::{AudioSource, UsbSource};
use obusb::audio::{IN_CHANNELS, IN_CHANNEL_NAMES, SAMPLE_RATE};
use obaudio::soak::{notes, verdict, window_line, Snapshot, UnderrunTotal};
use obusb::{AudioOptions, AudioStats};
use std::sync::Arc;
use std::sync::atomic::Ordering::Relaxed;
use std::sync::mpsc::RecvTimeoutError;
use std::time::{Duration, Instant};

const USAGE: &str = "dn2-monitor [--list] [--device NAME | --usb [USB options]] [--channels A,B] [--seconds N] [--gain G]\n\
                     \x20           [--simulate-switch DEVICE] [--tone LEVEL]\n\
  --list                 list CoreAudio devices (channels, nominal and available rates)\n\
  --device NAME          input device (default: the Digitone II)\n\
  --usb                  take the DN2's audio straight from USB (option B; Elektron's driver extension off)\n\
                         and print PASS/FAIL lines at the end (default --seconds 10)\n\
    --usb-blocks N       blocks of 7 frames per USB transfer, 10..24 (default 24)\n\
    --usb-inflight N     IN transfers kept in flight, 2..32 (default 12: the queue rides out a 38.5 ms stall)\n\
    --usb-out-inflight N OUT transfers kept in flight, 1..32 (default 4)\n\
    --usb-jitter-ms MS   how late a delivery may be without an underrun; sizes the ring = latency (default 32)\n\
    --usb-no-rt          no real-time (time-constraint) threads, user-interactive QoS only (the old behaviour)\n\
    --usb-no-out         do not run interface 2 (host -> DN2 silence): does IN flow without OUT?\n\
    --usb-no-vendor      skip vendor requests 1 and 2 before streaming\n\
  --usb-soak SECONDS     --usb for SECONDS: one summary line per 10 s, PASS/FAIL at the end\n\
  --dn2d                 the DN2's audio from a running dn2d (or `dn2d --fake`)\n\
  --channels A,B         1-based input channels for left,right (default 1,2; USB: 1..42, see --usb-channels)\n\
  --usb-channels         list the 42 USB channels\n\
  --seconds N            quit after N seconds (default: run until killed; with --usb 10)\n\
  --gain G               output gain, linear (default 1.0)\n\
  --simulate-switch DEV  after 3 s move only our own output to DEV, after 3 s more follow the system again\n\
  --tone LEVEL           replace the input audio with a 440 Hz tone at LEVEL (linear), to test the path";

struct Args {
    /// The DN2's audio from a running dn2d (or `dn2d --fake`).
    dn2d: bool,
    list: bool,
    device: Option<String>,
    usb: Option<AudioOptions>,
    channels: [usize; 2],
    seconds: Option<f64>,
    gain: f32,
    sim: Option<String>,
    tone: Option<f32>,
    soak: bool,
}

fn parse() -> Args {
    let raw: Vec<String> = std::env::args().skip(1).collect();
    let mut a = Args { dn2d: false, list: false, device: None, usb: None, channels: [1, 2], seconds: None, gain: 1.0, sim: None, tone: None, soak: false };
    let mut usb = AudioOptions::default();
    let mut want_usb = false;
    let mut it = raw.iter();
    while let Some(arg) = it.next() {
        let mut val = |name: &str| it.next().cloned().unwrap_or_else(|| die(&format!("{name} needs a value")));
        match arg.as_str() {
            "--list" => a.list = true,
            "--device" => a.device = Some(val("--device")),
            "--usb" => want_usb = true,
            "--dn2d" => a.dn2d = true,
            "--usb-blocks" => usb.blocks_per_transfer = val("--usb-blocks").parse().unwrap_or_else(|_| die("--usb-blocks wants a number")),
            "--usb-inflight" => usb.in_flight = val("--usb-inflight").parse().unwrap_or_else(|_| die("--usb-inflight wants a number")),
            "--usb-out-inflight" => usb.out_in_flight = val("--usb-out-inflight").parse().unwrap_or_else(|_| die("--usb-out-inflight wants a number")),
            "--usb-jitter-ms" => usb.jitter_ms = val("--usb-jitter-ms").parse().unwrap_or_else(|_| die("--usb-jitter-ms wants a number")),
            "--usb-no-rt" => usb.realtime = false,
            "--usb-soak" => {
                want_usb = true;
                a.soak = true;
                a.seconds = Some(val("--usb-soak").parse().unwrap_or_else(|_| die("--usb-soak wants seconds")));
            }
            "--usb-no-out" => usb.run_out = false,
            "--usb-no-vendor" => usb.vendor_requests = false,
            "--usb-channels" => {
                for (i, n) in IN_CHANNEL_NAMES.iter().enumerate() {
                    println!("{:>2}  {n}", i + 1);
                }
                std::process::exit(0);
            }
            "--channels" => {
                let v = val("--channels");
                let p: Vec<usize> = v.split(',').filter_map(|s| s.trim().parse().ok()).collect();
                if p.len() != 2 || p.iter().any(|c| *c == 0) {
                    die("--channels wants two 1-based numbers, e.g. 1,2");
                }
                a.channels = [p[0], p[1]];
            }
            "--seconds" => a.seconds = Some(val("--seconds").parse().unwrap_or_else(|_| die("--seconds wants a number"))),
            "--gain" => a.gain = val("--gain").parse().unwrap_or_else(|_| die("--gain wants a number")),
            "--simulate-switch" => a.sim = Some(val("--simulate-switch")),
            "--tone" => a.tone = Some(val("--tone").parse().unwrap_or_else(|_| die("--tone wants a number"))),
            "-h" | "--help" => {
                println!("{USAGE}");
                std::process::exit(0);
            }
            other => die(&format!("unknown argument {other}\n{USAGE}")),
        }
    }
    if want_usb {
        a.usb = Some(usb.checked().unwrap_or_else(|e| die(&e)));
        a.seconds = Some(a.seconds.unwrap_or(10.0));
        if a.channels.iter().any(|c| *c > IN_CHANNELS) {
            die("USB channels are 1..42 (--usb-channels lists them)");
        }
    }
    a
}

fn main() {
    let a = parse();
    if a.list {
        print_list();
        return;
    }
    let cfg = Config { channels: [a.channels[0] - 1, a.channels[1] - 1], gain: a.gain, tone: a.tone };
    let usb_stats = a.usb.map(|o| (o, UsbSource::new(o)));
    let stats = usb_stats.as_ref().map(|(o, s)| (*o, s.stats()));
    let source: Box<dyn AudioSource> = match usb_stats {
        Some((o, s)) => {
            println!(
                "source: the DN2 over USB (option B), channels {} / {}, {} blocks per transfer, {} IN / {} OUT in flight, OUT {}, vendor requests {}, jitter allowance {} ms, threads {}",
                IN_CHANNEL_NAMES[cfg.channels[0]],
                IN_CHANNEL_NAMES[cfg.channels[1]],
                o.blocks_per_transfer,
                o.in_flight,
                o.out_in_flight,
                if o.run_out { "on" } else { "off" },
                if o.vendor_requests { "on" } else { "off" },
                o.jitter_ms,
                if o.realtime { "real-time" } else { "QoS only" }
            );
            Box::new(s)
        }
        None if a.dn2d => {
            let o = dn2d::ClientOptions::new("dn2-monitor");
            // one program per DN2: say who holds it instead of waiting for it
            if let Some(h) = dn2d::holder_elsewhere(&o.dir, &o.name) {
                die(&dn2d::proto::holds_text(&h));
            }
            Box::new(obaudio::source_dn2d::Dn2dSource::new(o, 10.0))
        }
        #[cfg(target_os = "macos")]
        None => Box::new(obaudio::source_coreaudio::CoreAudioSource::new(a.device.clone())),
        #[cfg(not(target_os = "macos"))]
        None => die("only --usb here: Elektron's driver has a CoreAudio device on macOS alone"),
    };
    let (mut engine, rx) = Engine::new(cfg, source).unwrap_or_else(|e| die(&format!("cannot start: {e}")));
    engine.set_verbose(!a.soak);
    engine.reconcile();
    if let Err(e) = engine.input_missing() {
        println!("waiting: {e}");
    }
    let start = Instant::now();
    let mut soak = stats.as_ref().filter(|_| a.soak).map(|(o, s)| SoakState::new(*o, s.clone(), start));
    let mut underruns = UnderrunTotal::default();
    run(&mut engine, &rx, &a, start, &mut |e: &Engine| {
        underruns.note(e.stats.underruns.load(Relaxed) as u64);
        if let Some(s) = soak.as_mut() {
            s.tick(e, underruns.total);
        }
    });
    engine.print_status();
    if let Some((o, s)) = stats {
        underruns.note(engine.stats.underruns.load(Relaxed) as u64);
        let ok = usb_report(&engine, &o, &s, underruns.total);
        drop(engine); // stops the pipe: interfaces 1 and 2 released
        println!("released interfaces 1 and 2");
        std::process::exit(if ok { 0 } else { 1 });
    }
}

/// The soak's 10-second summary lines.
struct SoakState {
    stats: Arc<AudioStats>,
    start: Instant,
    last_at: Instant,
    last: Snapshot,
}

const SOAK_WINDOW: Duration = Duration::from_secs(10);

impl SoakState {
    fn new(opts: AudioOptions, stats: Arc<AudioStats>, start: Instant) -> SoakState {
        println!(
            "soak: one line per {} s; late = a gap above {:.1} ms; IN queue rides out {:.1} ms",
            SOAK_WINDOW.as_secs(),
            opts.late_after().as_secs_f64() * 1000.0,
            opts.queue_headroom().as_secs_f64() * 1000.0
        );
        SoakState { stats, start, last_at: start, last: Snapshot::default() }
    }

    /// Called once per second; prints when a window is complete.
    fn tick(&mut self, engine: &Engine, underruns: u64) {
        let now = Instant::now();
        if now - self.last_at < SOAK_WINDOW {
            return;
        }
        let snap = Snapshot::read(&self.stats, underruns);
        let gap = self.stats.take_window_max_gap_us();
        let low = engine.stats.take_low_fill();
        let t = (now - self.start).as_secs_f64();
        println!("{}", window_line(t, (now - self.last_at).as_secs_f64(), &self.last, &snap, gap, low, engine.ring_target()));
        self.last = snap;
        self.last_at = now;
    }
}

fn run(engine: &mut Engine, rx: &std::sync::mpsc::Receiver<(obaudio::engine::Event, Instant)>, a: &Args, start: Instant, each_second: &mut dyn FnMut(&Engine)) {
    let mut next_tick = start + Duration::from_secs(1);
    let mut sim_stage = 0;
    loop {
        if let Some(s) = a.seconds {
            if start.elapsed().as_secs_f64() >= s {
                break;
            }
        }
        if let Some(dev) = &a.sim {
            let t = start.elapsed().as_secs_f64();
            if sim_stage == 0 && t >= 3.0 {
                sim_stage = 1;
                println!("-- simulate: pin our own output to \"{dev}\" (system output untouched)");
                engine.set_pinned_output(Some(dev.clone()));
            } else if sim_stage == 1 && t >= 6.0 {
                sim_stage = 2;
                println!("-- simulate: follow the system output again");
                engine.set_pinned_output(None);
            }
        }
        let wait = next_tick.saturating_duration_since(Instant::now()).min(Duration::from_millis(50));
        match rx.recv_timeout(wait) {
            Ok((ev, at)) => {
                engine.handle_event(ev, at);
            }
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => break,
        }
        if Instant::now() >= next_tick {
            next_tick += Duration::from_secs(1);
            // the underrun counter is read before tick(): a restarted output resets it
            each_second(engine);
            engine.tick();
        }
    }
}

/// The end-of-run verdict for `--usb` / `--usb-soak`: one PASS/FAIL line per check. True when every check passes.
fn usb_report(engine: &Engine, opts: &AudioOptions, s: &AudioStats, underruns: u64) -> bool {
    let snap = Snapshot::read(s, underruns);
    println!("{}", s.line());
    let mut all = true;
    for (ok, what) in verdict(&snap, opts) {
        println!("{} {what}", if ok { "PASS" } else { "FAIL" });
        all &= ok;
    }
    let peak = engine.run_peak();
    let db = 20.0 * peak.max(1e-9).log10();
    println!("{} peak {:.4} ({db:.1} dBFS) on the monitored pair", if peak > 1e-3 { "INFO signal" } else { "INFO silent (is the DN2 playing?)" }, peak);
    for n in notes(&snap, opts) {
        println!("{n}");
    }
    if let (Some(l), Some(t)) = (engine.latency_estimate(), engine.ring_target()) {
        println!("INFO latency: ring target {t:.0} frames ({:.1} ms); est. total {:.1} ms (in {:.1} + ring {:.1} + out {:.1})", t / SAMPLE_RATE * 1000.0, l.0, l.1, l.2, l.3);
    }
    println!("{}", if all { "PASS usb audio" } else { "FAIL usb audio" });
    all
}

fn print_list() {
    let devs = hal::list_devices().unwrap_or_else(|e| die(&format!("cannot list devices: {e}")));
    let default = hal::default_output().ok();
    println!("{:>4}  {:<32} {:>5} {:>5} {:>9}  available rates", "id", "name", "in", "out", "rate Hz");
    for d in devs {
        let rates: Vec<String> = d.rates.iter().map(|(a, b)| if a == b { format!("{a}") } else { format!("{a}-{b}") }).collect();
        println!(
            "{:>4}  {:<32} {:>5} {:>5} {:>9}  {}{}",
            d.id,
            d.name,
            d.in_channels,
            d.out_channels,
            d.rate,
            rates.join(" "),
            if Some(d.id) == default { "   <- default output" } else { "" }
        );
    }
}

fn die(msg: &str) -> ! {
    eprintln!("error: {msg}");
    std::process::exit(2);
}
