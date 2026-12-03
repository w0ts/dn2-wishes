# Remote debugging: what exists, what is missing, the plan (2026-11-28)

The User, 2026-11-28: "do we have all the tools in place to allow remote debug? Like if cpu is high, if a voice goes
nuts, anything." This is the plan, nothing built. Marks: **[R]** read in our code or docs today, **[I]** inferred,
**[O]** open (to measure).

"Remote" means two cases: (A) the User's DN2 on the Mac's USB with a Claude session (debugging during development);
(B) a released Wishes on someone else's DN2 (the user sends a report).

## 0. What exists today

| tool | what it reads | where |
|---|---|---|
| test channel (SysEx 7D, `csrc/devtest`) | BUILDINFO (version, CRC of our code), COUNTERS, TRACE, STATE, SCREEN (the 128 x 64 glass), KEY/ENC (armed only), PEEK | `docs/guides/tools/remote-ui-protocol.md` [R] |
| PEEK | ColdFire RAM 0x40000000..0x48000000, DDR window 0x80000000..0x80010000 (frames, per-voice cells such as 0x8000dd40), TDM receive window 0x4E6E7100..0x4E6E8100 (the DSP's link packets) | protocol doc "35 PEEK" [R] |
| CPU profiler PROFILE (command 43, `csrc/devtest/prof.c`) | PC samples ~1,000/s at level 6 (task, SR, TCB, lateness) into 1 MB at 0x47700000; `dn2test profile` maps PCs to functions (stock from an objdump, ours from `waverider_code.json`); `--compare` two runs | `docs/guides/tools/remote-ui.md` "The CPU profiler"; in every Wishes build (cpage.py) [R] |
| system meter (hold [TEMPO]) | DSP %, ColdFire %, heap %; values also PEEKable | `csrc/meter/meter.c` [R] |
| black box (hold [TEMPO] 6 s; USBBOX request) | USB / MIDI task / SysEx parser state, waits and their age | `csrc/livectl/usbbox.c`, `docs/research/coldfire/usb-stall.md` [R] |
| `scripts/link_capture.py` | ColdFire -> DSP link alive, push watchdog, the DSP's own record (drops, same frames, stale, fades, released voices) | 2026-11-26 [R] |
| `mt_cli info` | Multitone: pick, pending, tries, healthy state, route | [R] |
| `scripts/service_console.py` | stock maintenance mode, a read-only allow list | [R] |
| telemetry (`csrc/telemetry`, TLM capability bit 0) | a MIDI out stream of values | **never sent a byte on hardware** (tlm.c header) [R] |

All of case (A). Nothing of case (B).

## 1. "The CPU is high": make the profiler a one-command answer

Exists: the sampler and the host report [R]. Missing:
1. **A one-shot report:** `dn2test why-cpu --seconds 20` = BUILDINFO (which build), the meter's three values, a
   20 s PROFILE, the report by function and by task (the TCB is in every sample), the top 20, written as one JSON +
   a short text. Today it is three commands and a symbol file the user has to point at.
2. **Symbols found by the build's CRC:** BUILDINFO gives our code's CRC; the tool picks the matching
   `waverider_code.json` (scratch/flash/*.json or a build's out/) itself, refuses a mismatch.
3. **Interrupt time split:** the audio interrupt (level 5) is sampled; report it apart (it is about half the CPU [R,
   prof.c "AUDIO"]), and the share that is ours (our hooks) vs stock's.
4. **Verified on 1.12 lately?** [O]: last used on 11-11 (remoteui-5). One run on the unit before relying on it.
Cost: host Python only, no firmware change. ~half a day. Test: a known-heavy scenario (dense pattern) vs idle,
the compare showing our hot spots.

## 2. "A voice goes nuts": a per-voice view

Exists: the link record and the DDR window [R]. Missing: the DSP's own per-voice state (L1/L2) is not readable from
the ColdFire; PEEK sees only what the DSP writes to DDR or sends on the TDM link [R: the whitelist].
Plan, cheapest first:
1. **Per-slot anomaly counters on the DSP** [S]: per voice slot, every block: NaN/Inf seen, denormal count, peak
   |sample|, a "stuck" flag (the same non-zero block repeated). Sent in the existing link packet (`dnfw.perc.fresh`'s
   record) or written to a fixed DDR area inside PEEK's window. `link_capture.py` prints them per slot with the slot's
   track and machine (the frame's slot map).
   **Blocker: DSP upload room**: ~200 B free on main [R: 201 B after FILTER 2, 2026-11-27]; 16 slots x a few
   counters + the code is roughly 150-300 B [I]. Needs room first (the measured bit-exact shrinks in
   `docs/design/dsp-load/dsp-room.md`: constant pool, exp2 sharing), or the code lives in the second load [R: not
   built].
2. **Voice snapshot on request** [S]: the ColdFire writes "slot n" into a request word; the DSP copies that slot's
   state block (oscillator phases, envelope stage/level, filter states, FILTER 2 state) into the DDR window once;
   `dn2test voice n` PEEKs and decodes it with the engine's layout (the DSL programs know their state offsets).
   More DSP code than 1. [I]; same room blocker.
3. **Frame record ring** [S; built 2026-11-28, `frame-ring.md`, `dn2tools.framering`; not yet on the DN2]: the last N frames the ColdFire sent (note-ons, slot map) in our ColdFire RAM, PEEKable,
   to see what the DSP was told before the voice went wrong. ColdFire only, no DSP room. Cheap.
Order: 3 (no DSP cost) -> 1 (after room is made) -> 2 if 1 is not enough.

## 3. Other people's units: a debug report

Nothing exists [R]. Plan:
1. **The web manager speaks the test channel** [S]: the protocol is SysEx 7D, documented; `dn2tools.protocol` is the
   Python reference. A JS port of the read-only commands (BUILDINFO, COUNTERS, STATE, SCREEN, PEEK of a fixed list,
   PROFILE START/STOP/READ, USBBOX, Multitone INFO).
2. **"Debug report" button** [S]: collects the above + a 10 s profile + the link record + the meter, makes one JSON
   (no project or sample data, no names: a privacy check like `scripts/privacy_check.py` decides what may go in),
   the user downloads it and sends it (Discord / issue). A `dn2test report FILE` reads it on our side.
3. **Fault record** [S]: the fault reporter (0x4011ea6a, "V%02x M%x P%08x") writes its three words and a short
   stack into a fixed +Drive sector (Wishes' own range); the next boot's report shows it. ColdFire only; must never
   write when the +Drive is not proven up (the 11-27 wipe lessons, `spec/boot-rule.md`).
4. **REMOTE CONTROL** must be ON for most commands [R: status 7]; the report button says so.
Cost: the JS port ~1 day, the button + format ~half a day, the fault record ~half a day + its gate step.

## 4. Telemetry: test it or remove it

`csrc/telemetry` has never sent a byte on hardware [R]. Either one emulator + unit test (it sends over MIDI out:
check it cannot block the MIDI task, the usb-stall lessons), or remove it so nothing untested ships. The User decides;
nothing in this plan needs it.

## 5. Order and gates

1. CPU one-shot report (host only): no gate beyond its own tests.
2. Frame record ring (ColdFire): its gate step + the guest quick checks; then on the DN2.
3. Debug report in the web manager + the fault record: the site check, the privacy check; the fault record's gate step.
4. DSP per-slot counters: only after DSP room is made; `stockout` must stay bit-identical (counters only read).
5. Voice snapshot: only if 4 is not enough.

Questions for the User before building: which first (recommended: 1 then 2); is a downloadable report acceptable for
other users (privacy); telemetry: test or remove.
