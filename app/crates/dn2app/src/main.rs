// Windows: no console window behind the app
#![cfg_attr(windows, windows_subsystem = "windows")]

mod window;

use dn2ui::link::{self, Want};
use dn2ui::{headless, keeper_cli, machine_cli, preset_cli, recall_cli, render, wedit_cli, wishes_cli};

/// `--click X,Y` of a picture: where to click before it is taken.
fn click_of(args: &[String]) -> Option<eframe::egui::Pos2> {
    let at = args.iter().position(|a| a == "--click")?;
    let (x, y) = args.get(at + 1)?.split_once(',')?;
    Some(eframe::egui::Pos2::new(x.parse().ok()?, y.parse().ok()?))
}

const USAGE: &str = "dn2app [--dump-kit | --dump-pages TRACK | --save-kit PATH | --listen SECONDS | --probe-write TRACK ID [DELTA] | --diff-kit A B | --pages-from KIT TRACK | --render-pages KIT TRACK OUT_DIR [--demo-wishes] [--as-type N] [--tab master|input|delay|reverb|chorus|settings] [--demo-meters] [--demo-dual]]\n  (no argument)   open the window\n  --recall-copy F   copy the DN2's whole project into F (Wishes 2.0, else DN2_RECALL=copy); --after-load: not if the DN2 went back to another project at its missing-lamps box\n  --recall-load F --yes  REPLACE the project on the DN2 with F (Wishes 2.0, else DN2_RECALL=load)\n  --dump-kit      connect, print the kit's tracks, names, machine types and mapped values, close\n  --dump-pages T  connect, print every page of track T (1-16) with its values, close\n  --save-kit PATH  connect, save the raw kit object, close\n  --probe-write T ID [DELTA]  saves the kit, one live write, read-back, restore; the whole record checked (default delta 5)\n  --diff-kit A B  two saved kits: every differing cell per track (no connection)\n  --pages-from KIT T  the pages of track T from a saved kit (no connection)\n  --render-pages KIT T OUT_DIR  every page of track T from a saved kit as PNG, drawn offscreen (no window, no DN2); --demo-wishes adds a made-up wishes record; --demo-meters made-up meter levels on the strips
  --recall-diff A B  every field where two kept projects differ, decoded (no connection)\n  --recall-verify F --yes  Total Recall checked: copy (before), LOAD F, copy (after), every field still differing, decoded; PASS/FAIL\n  --recall-status [SECONDS]  what the DN2 tells about its last recall and its missing-lamps box, as it changes; read-only
  --listen N      connect, print the DN2's parameter changes for N seconds, close\n  --wishes-ports  list the MIDI ports (nothing opened)\n  --wishes-hello  [--port NAME] HELLO (cmd 1) on the DN2's USB MIDI port: does a dn2-wishes build answer\n  --wishes-lamps  [--port NAME] the machines the DN2's lamps gave it; read-only\n  --wishes-get H L [--port NAME]  GET (cmd 13) the record with hash H (16 hex digits) and length L, decoded\n  --wishes-read T [--port NAME]  the kit's link for track T (Overbridge), then its record over MIDI; read-only\n  (A or B: every command above takes B, direct USB, when interfaces 1-3 have no owner; else A, the Engine)\n  --no-dn2d       with the window or any command above: B in this process, as before dn2d (default: B through dn2d, started on demand; the --usb-* commands below always claim the USB themselves)\n  --through-dn2d  ask dn2d without looking at USB first (a test against dn2d --fake-kit FILE)\n  --usb-keeper N  the app's USB-mode keeper without a window: to OVERBRIDGE, held N s, then quit as the window does\n  --usb-owners    the DN2 interfaces and their owners (ioreg, nothing opened) and the link the app would take\n  --usb-dump-kit  B only: claim interface 3, read the kit, PASS/FAIL (limit 20 s)\n  --usb-listen N  B only: knob changes for N s, PASS when at least one arrives (limit N + 20 s)\n  --usb-probe-write T ID [DELTA]  B only: --probe-write over USB, PASS/FAIL (limit 60 s)
  --usb-set-machine T TYPE  B only: saves the kit, commits machine TYPE on track T (sound header, class 06), prints what changed, PASS/FAIL (limit 60 s)
  --usb-restore-track T FILE [--hidden-slots]  B only: puts track T back as the saved kit FILE holds it (header, every known cell, level), compares, PASS/FAIL (limit 120 s); --hidden-slots also writes the machine slots this machine has no id for, using another machine's id for that slot (prints each id first; not known to be accepted)";

/// `--then 0x101=0x2000,..`
fn parse_then(args: &[String]) -> Result<Vec<(u16, u16)>, String> {
    let Some(at) = args.iter().position(|a| a == "--then") else { return Ok(Vec::new()) };
    let hex = |s: &str| u16::from_str_radix(s.trim_start_matches("0x"), 16).map_err(|_| format!("--then: {s:?} is not a hex number"));
    let pair = |p: &str| p.split_once('=').ok_or_else(|| format!("--then: {p:?} is not ID=VALUE")).and_then(|(a, b)| Ok((hex(a)?, hex(b)?)));
    args.get(at + 1).ok_or("--then: ID=VALUE,.. is missing")?.split(',').map(pair).collect()
}

fn parse_poke(args: &[String]) -> Result<(u8, u16, i16), String> {
    let err = || "--poke TRACK(1-16) ID(0x0102) DELTA(-127..127)".to_string();
    let track: u8 = args.get(1).and_then(|s| s.parse().ok()).filter(|t| (1..=16).contains(t)).ok_or_else(err)?;
    let id_s = args.get(2).ok_or_else(err)?;
    let id = match id_s.strip_prefix("0x") {
        Some(h) => u16::from_str_radix(h, 16).ok(),
        None => id_s.parse().ok(),
    }
    .ok_or_else(err)?;
    // --poke: a delta in steps (-127..127); --set: the raw u16 in hex (0x5100), kept in the i16's bits
    let third = args.get(3).ok_or_else(err)?;
    let delta: i16 = match third.strip_prefix("0x") {
        Some(h) => u16::from_str_radix(h, 16).ok().map(|v| v as i16),
        None => third.parse().ok().filter(|d: &i16| d.abs() <= 127),
    }
    .ok_or_else(err)?;
    Ok((track, id, delta))
}

fn parse_probe(args: &[String]) -> Result<(u8, u16, i16), String> {
    let delta = args.get(3).map(|d| d.parse::<i16>().map_err(|_| "DELTA is a number".to_string())).transpose()?.unwrap_or(5);
    let (t, id, _) = parse_poke(&["".to_string(), args.get(1).cloned().unwrap_or_default(), args.get(2).cloned().unwrap_or_default(), "0".to_string()])?;
    Ok((t, id, delta))
}

fn parse_track(s: Option<&String>) -> Option<u8> {
    s.and_then(|s| s.parse::<u8>().ok()).filter(|t| (1..=16).contains(t))
}

/// A hard end for the `--usb-*` checks: past `secs` the process prints FAIL and exits (macOS then releases the
/// interfaces), whatever is stuck.
fn deadline(what: &'static str, secs: f64) {
    std::thread::spawn(move || {
        std::thread::sleep(std::time::Duration::from_secs_f64(secs));
        println!("FAIL {what}: no end after {secs:.0} s (hard time limit); exiting");
        std::process::exit(3);
    });
}

fn usb_command(args: &[String]) -> Option<Result<(), String>> {
    let r = match args.first().map(String::as_str)? {
        "--usb-owners" => link::print_owners(),
        "--usb-dump-kit" => {
            deadline("usb kit read", 20.0);
            headless::dump_kit(Want::Usb)
        }
        "--usb-listen" => match args.get(1).and_then(|s| s.parse::<f64>().ok()).filter(|n| *n > 0.0 && *n <= 600.0) {
            Some(n) => {
                deadline("usb listen", n + 20.0);
                headless::listen(n, Want::Usb)
            }
            None => Err("--usb-listen wants a number of seconds (1..600)".to_string()),
        },
        "--usb-probe-write" => parse_probe(args).and_then(|(t, id, d)| {
            deadline("usb probe-write", 60.0);
            headless::probe_write(t, id, d, Want::Usb)
        }),
        "--usb-set-machine" => match (parse_track(args.get(1)), args.get(2).and_then(|s| s.parse::<u8>().ok())) {
            (Some(t), Some(ty)) => {
                deadline("usb set-machine", 60.0);
                parse_then(args).and_then(|then| machine_cli::set_machine(t, ty, &then))
            }
            _ => Err("--usb-set-machine wants a track 1-16 and a machine type number".to_string()),
        },
        "--usb-restore-track" => match (parse_track(args.get(1)), args.get(2)) {
            (Some(t), Some(f)) => {
                deadline("usb restore-track", 120.0);
                machine_cli::restore_track(t, f, args.iter().any(|a| a == "--hidden-slots"))
            }
            _ => Err("--usb-restore-track wants a track 1-16 and a saved kit file (and optionally --hidden-slots)".to_string()),
        },
        _ => return None,
    };
    Some(r)
}

/// Windows: a command typed in a terminal prints there (the window alone has no console).
#[cfg(windows)]
fn use_the_terminal() {
    use windows_sys::Win32::System::Console::{AttachConsole, ATTACH_PARENT_PROCESS};
    // SAFETY: a plain call; it fails when there is no terminal, and then nothing is to be printed.
    unsafe { AttachConsole(ATTACH_PARENT_PROCESS) };
}

fn main() {
    #[cfg(windows)]
    use_the_terminal();
    let all: Vec<String> = std::env::args().skip(1).collect();
    // anywhere on the line: B without dn2d (the old in-process path), for one release
    link::set_no_dn2d(all.iter().any(|a| a == "--no-dn2d"));
    link::set_through_dn2d(all.iter().any(|a| a == "--through-dn2d"));
    let args: Vec<String> = all.into_iter().filter(|a| a != "--no-dn2d" && a != "--through-dn2d").collect();
    preset_cli::run_if_asked(&args);
    wedit_cli::run_if_asked(&args);
    if let Some(r) = usb_command(&args) {
        if let Err(e) = r {
            eprintln!("error: {e}");
            std::process::exit(1);
        }
        return;
    }
    let result = match args.first().map(String::as_str) {
        None => window::run().map_err(|e| e.to_string()),
        Some("--recall-copy") => args.get(1).ok_or("--recall-copy wants a file to write".to_string()).and_then(|f| recall_cli::copy(f, args.iter().any(|a| a == "--after-load"))),
        Some("--recall-diff") => match (args.get(1), args.get(2)) {
            (Some(a), Some(b)) => recall_cli::diff(a, b),
            _ => Err("--recall-diff wants two kept projects".into()),
        },
        Some("--recall-load") => args.get(1).ok_or("--recall-load wants a file".to_string()).and_then(|f| recall_cli::load(f, args.iter().any(|a| a == "--yes"))),
        Some("--recall-verify") => args.get(1).ok_or("--recall-verify wants a file".to_string()).and_then(|f| recall_cli::verify(f, args.iter().any(|a| a == "--yes"))),
        Some("--dump-kit") => headless::dump_kit(Want::Auto),
        Some("--dump-pages") => match args.get(1).and_then(|s| s.parse::<u8>().ok()).filter(|t| (1..=16).contains(t)) {
            Some(t) => headless::dump_pages(t),
            None => Err("--dump-pages wants a track 1-16".to_string()),
        },
        Some("--save-kit") => match args.get(1) {
            Some(p) => headless::save_kit(p),
            None => Err("--save-kit wants a path".to_string()),
        },
        Some("--diff-kit") => match (args.get(1), args.get(2)) {
            (Some(a), Some(b)) => headless::diff_kit(a, b),
            _ => Err("--diff-kit wants two saved kit files".to_string()),
        },
        Some("--pages-from") => match (args.get(1), args.get(2).and_then(|s| s.parse::<u8>().ok()).filter(|t| (1..=16).contains(t))) {
            (Some(f), Some(t)) => headless::pages_from(f, t),
            _ => Err("--pages-from wants a saved kit file and a track 1-16".to_string()),
        },
        Some("--render-pages") => match (args.get(1), args.get(2).and_then(|s| s.parse::<u8>().ok()).filter(|t| (1..=16).contains(t)), args.get(3)) {
            (Some(k), Some(t), Some(o)) if args.iter().any(|a| a == "--tab") => match args.iter().position(|a| a == "--tab").and_then(|i| args.get(i + 1)) {
                Some(tab) => render::render_tab(k, t, o, tab, args.iter().any(|a| a == "--demo-meters"), args.iter().any(|a| a == "--demo-dual"), args.iter().any(|a| a == "--demo-wishes"), click_of(&args)).map(|f| println!("{}", f.display())),
                None => Err("--tab wants master, delay, reverb, chorus or settings (mixer = master, sendfx = delay)".to_string()),
            },
            (Some(k), Some(t), Some(o)) => render::render_pages(k, t, o, args.iter().any(|a| a == "--demo-wishes"), args.iter().position(|a| a == "--as-type").and_then(|i| args.get(i + 1)).and_then(|s| s.parse().ok()), args.iter().any(|a| a == "--demo-meters"), click_of(&args)).map(|files| {
                for f in files {
                    println!("{}", f.display());
                }
            }),
            _ => Err("--render-pages wants a saved kit file, a track 1-16 and an output folder".to_string()),
        },
        Some("--probe-write") => parse_probe(&args).and_then(|(t, id, d)| headless::probe_write(t, id, d, Want::Auto)),
        Some("--listen") => match args.get(1).and_then(|s| s.parse::<f64>().ok()) {
            Some(n) => headless::listen(n, Want::Auto),
            None => Err("--listen wants a number of seconds".to_string()),
        },
        Some("--set") => parse_poke(&args).and_then(|(t, id, raw)| headless::set_raw(t, id, raw as u16)),
        Some("--poke") => parse_poke(&args).and_then(|(t, id, d)| headless::poke(t, id, d)),
        Some("--comp-route") => match args.get(1) {
            None => headless::comp_route(None),
            Some(s) => match s.strip_prefix("0x").and_then(|h| u32::from_str_radix(h, 16).ok()) {
                Some(m) => headless::comp_route(Some(m)),
                None => Err("--comp-route wants nothing (read) or a mask in hex (0x0000fffb)".to_string()),
            },
        },
        Some("--wishes-ports") => wishes_cli::ports(),
        Some("--usb-keeper") => keeper_cli::run(&args),
        Some("--wishes-lamps") => wishes_cli::lamps(&args),
        Some("--wishes-hello") => wishes_cli::hello(&args),
        Some("--recall-status") => wishes_cli::recall_status(args.get(1).and_then(|s| s.parse().ok()).unwrap_or(0), &args),
        Some("--wishes-get") => match (args.get(1), args.get(2).and_then(|s| s.parse::<u16>().ok())) {
            (Some(h), Some(n)) => wishes_cli::get(h, n, &args),
            _ => Err("--wishes-get wants HASH (16 hex digits) and LENGTH".to_string()),
        },
        Some("--wishes-read") => match args.get(1).and_then(|s| s.parse::<u8>().ok()).filter(|t| (1..=16).contains(t)) {
            Some(t) => wishes_cli::read_track(t, &args),
            None => Err("--wishes-read wants a track 1-16".to_string()),
        },
        Some("-h") | Some("--help") => {
            println!("{USAGE}");
            return;
        }
        Some(other) => Err(format!("unknown argument {other}\n{USAGE}")),
    };
    if let Err(e) = result {
        eprintln!("error: {e}");
        std::process::exit(1);
    }
}
