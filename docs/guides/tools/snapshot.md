# `dn2test snapshot` and `dn2test shell`: debugging a DN2 from one JSON file (2026-11-28)

Host only (`tools/dn2tools`). Read only: the protocol's read-only commands (BUILDINFO, COUNTERS, STATE, SCREEN, TLM, USBBOX,
PEEK) and Multitone's INFO (the one command of that channel the host will send; `Unit.mt_request` refuses the rest).
Works with `--sim`. Plan: `docs/design/system/remote-debug-plan.md`.

## snapshot

    dn2test snapshot [--out DIR] [--only a,b] [--profile SECONDS] [--ours waverider_code.json|DIR] [--layout FILE]
    dn2test snapshot --diff A.json B.json          what changed (frames, ticks and timings left out)
    dn2test snapshot --watch N [--for TOTAL_S]     one snapshot every N seconds into DIR (an intermittent fault)
    dn2test snapshot --list

Writes `snapshot.json` (every collector, timestamps, tool version, `anomalies`) and `snapshot.txt` (anomalies first).
The symbol file is picked by the unit's code CRC (never otherwise); `--layout` uses one as given and says so.

| collector | reads | needs |
|---|---|---|
| buildinfo | BUILDINFO: version, code CRC, capabilities, REMOTE CONTROL | - |
| counters | COUNTERS | COUNTERS |
| state | STATE: keys held, machines per track, inserts, armed | STATE |
| screen | SCREEN: the glass as text art + hash | SCREEN |
| meter | TLM: DSP %, ColdFire %, heap %, skips | - |
| usb_blackbox | USBBOX sub 0 and 1 (`dn2tools/usbbox.py`, shared with `scripts/usb_snapshot.py`) | - |
| link | PEEK: the link record, push watchdog, the DSP's record (`dn2tools/linkrec.py`, shared with `scripts/link_capture.py`) | PEEK |
| multitone | Multitone INFO: pick, pending, tries, healthy_state | - |
| regions | PEEK of `data/snapshot_regions.json` (address, len, decoder; checked against PEEK's ranges at load; `--regions FILE` adds) | PEEK |
| profile | a CPU profile (whycpu); only with `--profile SECONDS` (PROFILE command) | PROFILE |

Anomalies (`anomalies.py`): CPU or DSP over 90 %, heap over 90 %, link dead, push watchdog fired or skipping, the DSP
dropping note-ons, USB state not 1, a black-box wait older than `--bb-wait` (5 s), watchdog trips, Multitone healthy
flag false / tries > 0 / pending, REMOTE CONTROL off, a failed collector.

**Add a source:** one function `def mything(env) -> dict` in `collectors.py` (data only; it may raise, the runner records
it) and one `Collector("mything", "CAP_OR_None", C.mything, "what it reads")` line in `snapshot.COLLECTORS`. Add rules
to `anomalies.py` if it has any. A new PEEK region needs no code: one row in the regions table.

## shell

    dn2test shell [--sim]                           REPL
    dn2test shell -c "peek 0x4058f8d4; dump link; ring 20"

Reads (nothing changes): `peek ADDR|SYMBOL [LEN] [as u8|u16|u32|i8|i32]` (test channel), `peek_any ADDR LEN [sensitive]` and
`peek_many ADDR:LEN ...` (the monitor: any readable range, scattered words), `sym NAME|ADDR|PART`, `decode LAYOUT [BASE]`,
`layouts [load FILE]`, `watch ADDR [LEN] --every MS --for S`, `screen [FILE.png]`, `snapshot`, `profile S`, `why-cpu [S]`,
`info`, `regions`, `log` (the monitor's 32-entry action log), `ring [N]` (the frame record ring decoded: what the DSP was
told), `fault` (the last exception's record), `dsp peek ADDR [WORDS] | regs | stack [WORDS]` (the DSP at its service point),
`dump [DIR|STATE|LINK|TASKS|STACK n|FAULT]`.

`dump` asks the unit's own DUMP: the unit sends the field table (names, types, counts, the address each value came from);
`dump_<id>.json` keeps every element's address, ready for `peek` / `watch` / `poke`. The host has no state layouts of its
own. Only a build WITHOUT the monitor gets the LIMITED fallback (audio frames, kit pointer, machine per track), marked as such.

Writes (a build with the monitor, `docs/design/system/debug-monitor.md`): `arm destructive` (prints a banner: destructive
mode is ON, it ends after ARMTIME s without a command or at `disarm`), `select REGION|NONE`, `poke ADDR VALUE [u8|u16|u32]`
or `poke ADDR bytes:HEX`, `call ADDR [ARGS]`, `disarm`. The host refuses before sending anything when not armed with the
destructive flag, when no region is selected, or when the bytes are outside the selected region (the unit then checks the
never-writable list again, and the selection ends at disarm / 60 s). Every poke echoes `old -> new`; a region flagged saved
(KITS, PATTERNS, PROJECT) adds "the next SAVE may write what is poked here to the +Drive", STOCKRAM / SRAM add "can reboot
the unit". `call` runs in the unit's UI task; a function that never returns hangs it (power cycle). Without the monitor
they answer "not supported by this build: it has no debug monitor".

`keys CHORD` / `knobs ENC DELTA [push]` go through the armed path of `keys.py` (destructive keys refused).

Snapshot collectors for the monitor (all reads, never POKE / CALL / SELECT): `monitor` (INFO), `dump_state`, `dump_link`,
`dump_tasks`, `fault` (a recorded fault is an alarm), `ring`. They are skipped on a build without the monitor (`MON`).

## Branches

`claude/remote-debug` carries local merges of `claude/frame-ring` and `claude/debug-monitor` (each its own merge commit, so
either can go to main alone). In the debug-monitor merge `waverider_code.json` (generated) is that branch's, so frame-ring's
new layout words are not in it until it is regenerated on main.

## Not verified without the DN2

Everything was run against the simulator only (`sim_monitor.py` models command 80; its rules are held to the firmware's source by test_sim_monitor). Unverified on the unit: every monitor command (POKE, CALL, SELECT, DUMP, the DSP reads over the sample link), the ring's contents on a real push stream, how fast `peek_any` runs over USB, the profile collector and why-cpu (last used
11-11), Multitone INFO over mido (`MidoUnit._mt_exchange`, a copy of mt_cli's request/answer framing), USBBOX on a real
build, `link` with a real symbol file, PEEK region contents, REMOTE CONTROL OFF behaviour (PEEK/SCREEN refused: reported
as failed collectors). The simulator's PEEK is a pattern, so its link/holdoff readings are noise.
