# dn2-app: our own Digitone II app (stage 1 design, 2026-12-17)

Why (the User): Elektron's Digitone II app does not follow the system audio output and does not know the
dn2-wishes machines. Decisions taken with the User today: native Mac app, **Rust + egui**; full editor for **all
machines**, stock and ours; **A now (client of Overbridge Engine); END GOAL = B (the User, 2026-12-17: "B
totally"): our app speaks Overbridge over USB to the DN2 itself, no Elektron software, no firmware change**
(study: `option-b-direct-usb.md`); C (firmware class-compliant USB audio) only if other apps/OSes need it.
The automatic switch to Overbridge mode when the app starts/quits = a firmware SysEx command, requested from the
wishes session for 2.0 or 1.1.x (the User). The transport sits behind one trait so B replaces A without UI changes.

Reference screens (function, not look): `refs/elektron-*.png`. Protocol: `protocol.md`. Parameter names:
`params.json`. Option C study: `option-c-usb-audio.md`.

## What it does (the User's list)

| area | content | source today (A) |
|---|---|---|
| Audio monitoring | DN2 main out to the CURRENT system output, follows every switch; later any of the 42 channels | CoreAudio device "Digitone II NAME" (`crates/obaudio`, works) |
| Per-track audio | the 16 tracks, FX returns, inputs (42 channels DN2 -> Mac, 8 Mac -> DN2) | same CoreAudio device (channel map from Overwitch's list: to verify) |
| Sound pages | per track: SYN (every machine, ours included), FILTER, AMP, LFO 1-3, mod sources, FX sends | kit object `0e` + parameter messages (`protocol.md`) |
| Kit | name, track names/machines, load / save | `0e`, `2a` (+Drive kit library) |
| Preset browser | sound library pages, tags | `28` x 8 |
| Mixer | levels, mutes, solos, routing ("Audio to"), compressor and its routing, ext-in | parameter ids (`params.json` "common"); compressor routing: kit 5956 + class `0a` (`protocol.md`); `11`/`26` objects to decode |
| Settings | channel assign, USB/audio settings | `1a` object (not decoded) |
| Memory monitoring | the DN2's DSP / DRAM / CPU / RAM meters (as on its screen) | not in Overbridge: our firmware's live channel (SysEx) later |

## Structure

```
crates/obclient  the DN2's Overbridge protocol: kit, parameters, projects; Transport trait
crates/obusb     the same protocol and the 42-channel audio straight over USB
crates/wishmidi  Wishes' SysEx commands over USB MIDI
crates/dn2d      the one process that holds the USB; the app and plugins are its clients; `sys.rs` = macOS / Windows
crates/obaudio   the mix, meters, resampler, and the app's sound output (`hal` = macOS / Windows)
crates/dn2ui     every screen of the editor (egui), for the app AND the plugin; `host.rs` = what differs
crates/dn2app    the app: a window around dn2ui, and the command line
crates/dn2plug   the plugin: VST3 / CLAP / AU around dn2ui (own workspace, `vst-plugin.md`)
```

Windows: `windows.md`.

## Rules the client must keep (measured the hard way, `protocol.md`)

- One editor client at a time per DN2 (our app OR Elektron's app OR its VST3).
- Never send `09`; always connect to the ports the Engine handed out, and close them.
- No write (`10 05`, kit save/load) before the reads are proved; the first live write is the User's call.

## Stages

1. **Stage 1 (now):** protocol decoded, kit read by our client, parameter names, audio follow, one TRK page
   with live values (no live writes). **Stop for the User's go.**
2. Stage 2: every page (SYN per machine, FILTER, AMP, LFO, FX), knob writes, the mixer; kit load/save after a
   decoded `0e`/`2a` write path; per-track audio picker.
3. Stage 3: preset browser, settings, memory meters (needs a dn2-wishes SysEx channel); packaging (signed .app).
4. Later: option C in the firmware (gated like any firmware feature); a VST3/AU of the same UI.

## Open questions

- DRUM knob A = id 0x0102 (two captures) or 0x00fe (code reading)? One single-knob capture settles it.
- Knob places (page, A..H) for the stock machines: built in RAM at boot; read them in the emulator or the DN2.
- Objects `1a`, `26`, `11`, `2e`, `0a` and port 46011's RPC: not decoded.
- How the 42 CoreAudio channels map to tracks (Overwitch's list says main, T1-16 L/R, FX returns, inputs).

## Engine views (the User, 2026-12-17)

**Rule: an engine we know gets a custom view, an engine we do not know gets a generic view.** `crates/dn2ui/src/engines.rs`
(`EngineView` trait, registry `view_for` keyed by the machine type).

- **Known engine (in params.json) = custom view.** Its SYNTH area is organised by FUNCTION in titled panels, not in pages of
  8 knobs and not by the DN2's knob places (the User: "known engines: no"). Reference for function only:
  `design/refs/elektron-trk-*.png` (our look stays our own). Live graphics follow the values (envelope curves, the
  base/width band, the filter response, LFO and harmonics shapes, the FM algorithm boxes), enumerations are choice rows.
  Full views: FM Tone (0), dn2-wishes Drum (56, variant chips + panels by function). Panels from a table of ids
  (`GROUPS`): FM Drum (2), WaveTone (1), Swarmer (3). Every other known machine: one panel of fields in table order
  (`DataDriven`, flagged in its title) until it gets a table.
- **Unknown engine (type not in params.json) = generic view.** The 40 machine slots as `P25`..`P64`, 8 per row, raw 0..127
  from the kit, read-only; the header says "machine type N · unknown engine: generic view". A slot becomes writable and
  named "P<slot> (id 0x....)" once its id is learned: a `30 05` message with an id nobody knows is a candidate; the next kit
  read in which exactly ONE machine slot of that track changed pairs them (zero changed slots: wait up to 3 reads; two
  slots, or two waiting ids: nothing is paired). Pairs per machine type are kept in
  `~/Library/Application Support/Wishes/learned-ids.json` (`learn.rs`), never in params.json.
- **Common to all engines** (`screen.rs`): BASE/WIDTH FILTER, FILTER, AMP, MODULATION (tabs LFO1-3 drawn here; LFO4, ENV2,
  FILTER 2, ROUTES = dn2-wishes values read over MIDI), FX. The whole track is one screen; only MIDI tracks keep page tabs.
- Adding a known engine: a `Group` table (or an `EngineView` impl for graphics) and its registry line. A guest engine
  (third party) with a table in params.json gets a custom view the same way; without one it is generic.

## Value display (2026-12-17)

Every control shows its value as the DN2 does (`crates/dn2ui/src/format/`): the rule is keyed by the parameter's stock
OS 1.12 record (params.json `record`). The rules were measured by running stock 1.12's own display code over every
wire value in an emulator (not kept here); the formulas and name tables in `format/` are our own description of what it
printed. All match exactly, except: FM Drum RATIO and WaveTone OFS differ by 0.01 / 0.001 on some FINE values (the DN2
rounds in floating point; whole values match); the LFO multiplier is shown as "x N" (synced) and "x N F" (fixed 120
BPM; the DN2 prints the bare number for both). Delay TIME (record 113) counts 128ths of a bar: raw / 256 + 1 with two
decimals (hundredths cut), and a whole value that is a note length by its name (1/128 ... 1/1, dotted ones "1/16.");
it does not depend on the tempo (all 32,768 values, 0 differ). LFO DEST is the destination's slot by Overbridge, and the number of its cell in the kit (`layout::value_of_cell`); its name is
composed here ("FM Drum End B", inferred from Elektron's app). Typed entry: right-click a field, "Type a value...",
type it as shown, Enter. The FM algorithm diagrams (`algo.rs`) are read from the manual (FM Tone, all 8) and from the
DN2's own ALGO pictures in the emulator (FM Drum, all 7).

The machines that are not stock show dn2-wishes' own texts (`format/wishes.rs`, `format/sampler.rs`; its code is ours,
read, never copied): the Monomachine-style machines (Analog 2, Drone, Sophie, TB-303, Plaits, Drum by TYPE, Juno,
Monomachine by ENGN, FM+) a unit from each control's curve or a choice's name, as md_page.c `mu_value` (the tables in
`wishes_data.rs` are described from dn2-wishes' tables and checked against that code compiled natively: 53,768 texts,
0 differ); a control without a unit keeps WaveTone's text, as on the DN2. The sample machines read csrc/sampler/fmt.c
(PLAY, BARS, SEG, GRID, SAMP, SLCE, LEN, BUF, LEV; STRT/LEN/LOOP as FREQ's 0.00..120.00 where the DN2 makes them fine);
SAMP shows the sample's number (the DN2 its name from the +Drive pool). PERC shows its knob 0..127, as its page does.
The recorder settings on sample tracks (records 243, 247, 248, 251, 252, 253, 259) keep WaveTone's text: the DN2 shows
them on its recorder screen (rec_dt2.c), and on FLEX they hold FLEX REC's settings (rectrig.c: GAIN, QREC, MUTE...),
which params.json's labels do not match yet. A selector's choice (DRUM TYPE, ENGN, PERC TYPE) is its knob over the
record's span, `k x n >> 7` (`Catalog::selector_choice`, the same as the firmware's thresholds).

## Modulation matrix on the track screen (2026-12-17)

Read only until Wishes 2.0 is on the DN2 (`matrix-edit-command.md`, command 88). Drawn today: each modulator's output
port (LFO1-3, ENV2 or LFO 4 on the MODULATION tab strip, ENV1 in the AMP title row), a badge on every knob a route
reaches, the knob's right-click menu (the one right-click: "Type a value...", "Modulate by" > sources, the knob's routes
with Mute / Remove), and the ROUTES tab. Every edit item is disabled with the tooltip "needs Wishes 2.0 (MATRIX EDIT,
command 88)"; `matrix_ui` returns `MatrixEdit`s only when `MatrixCx::writable` is true, and nothing sends them.
LFO 4 exists only while the track's ENV2 is OFF (WT_MX_ENV byte 6 = 2, `Env4::Lfo4`): that track has an LFO4 tab and no
ENV2 tab, and route source 4 is named "LFO4" (else "ENV2").

How the app will use command 88 later (not implemented):
- **Live routes come from LIST** (op 0, track), never from the kit read + GET: the kit's link can stay old after a
  route-only edit. `TrackMatrix::build` will take LIST's rows (src, dest, depth, flags muted / first / silent) in place
  of the record's, and the pool / LFO / ENV counts from the answer; the kit side (LFO DEST and DEP) stays the fallback
  while there is no LIST. LIST's flags say what the screen must show: b0 LFO 4 on (the tab choice), b1 not editable,
  b2 record not read yet, b3 locked, b4 a DN2 popup is open on the track (edits would be refused), b6 notices on.
- **Edits** (ADD / DEPTH / MUTE / REMOVE) go out with `base_gen` = the gen of the last LIST of that track, are answered
  with a ticket ("queued"), and take effect in the DN2's UI pass. After sending: LIST again (or wait for the notice)
  and look the ticket up in LIST's last 8 {ticket, reason}; a reason other than 0 is shown next to the knob (the
  reasons' words are the `Refusal` texts plus "locked", "popup open", "stale", "dropped").
- **NOTICES** (op 5, lease in seconds) on while the window is open; every 88 request renews the lease. A notice
  (cmd 89: changed-track mask and a gen per track) makes the app LIST the changed tracks only.
- `writable` turns true only when a LIST answer came back (the firmware has the command), the flags allow it, and the
  link is the SysEx one; every route edit then still passes `TrackMatrix::check_add` first, as the DN2's popups do.

## Effects, icons and the machine list (the User, 2026-12-19)

- **INSERT** shows the picked effect's own knobs: names, order, defaults and the DN2's text for every value 0..127, from
  `design/inserts.json`. `tools/sync_inserts.py` makes that file from a Wishes source tree (read-only); run it again when Wishes
  adds an effect or a machine icon. A new TYPE starts with MIX 0 on the DN2, so the panel says "turn MIX up to hear it".
- **FX** holds the three swaps (BR, SRR, OD) beside their amounts; **send FX** pages start with TYPE, and the knobs of Wishes'
  second page are off while TYPE is STOCK.
- **Order**: filters, AMP, INSERT, FX, then MODULATION and ENV2. In a window too narrow for AMP + INSERT + FX on one line, the
  older order that needs only three lines (`screen.rs` `arranged`).
- **Icons**: 7 x 5 pixels (`pixicons.rs`), the DN2's where Wishes has one, our own drawings for the RIFT machines.
- **Machine list**: one column per lamp, all machines at once; it never scrolls (a test checks it). A pick changes the machine at once, undo brings
  the old one back.
- **TRX-SD** (type 58, the MD lamp): in MD behind MACHINEDRUM when the lamps or a track hold it; MACHINEDRUM's first eight
  knobs and icon, its own page with two pictures of ours, defaults as the DN2 stores them (read 2026-12-19).
- **RIFT**: each of the 31 pages has a picture that follows its knobs (`engines/riftgfx.rs`). They are our own drawings of what
  the knobs do, not the machine's real signal.
- Pictures without a DN2: `dn2app --render-pages KIT TRACK DIR --demo-wishes [--click X,Y]`, `DN2_RENDER_H=1400` for the whole page.
- On the DN2: `dn2app --wedit effects T` sets every INSERT type and knob, every swap and every send FX TYPE, reads each back and
  puts the track as it was.
- **No room**: the DSP loads machines and effects when they are used; one that does not fit is refused (the DN2 shows POOL FULL once).
  The app asks LAMPS STATUS (84) op 3 after a change and every 10 s (`lamps_poll.rs`) and says so at the INSERT, the swaps, the
  send FX TYPE and the machine; a silent track also has its machine's name in orange on its button. One state per effect type answers for every place that uses it; reverb LONG is FDN8's code.
  Command 90's INSERT state says "runs" for a refused effect in the 2.0 test build of 19 Dec (fixed by wishes in the next one).
- **The wheel** turns a knob only when the mouse rested on it before the scroll began; scrolling the page turns none.
- **Edits by command 90**: only the first SET after a READ carries its generation. The DN2 counts our own SETs as one run from where it
  began, so a later SET with a generation read in the middle is refused as stale (reason 13; measured 2026-12-19 on build h).
- **"Done" with the old value**: the DN2 writes a SET's result before it marks the track as changed, so a READ in between tells "done"
  with the values from before (8 of about 4,800 edits, build ccfb67fc, 2026-12-19; the next READ was right). The app reads once more.
- **The name is Wishes** (the User, 2026-12-19): app (`/Applications/Wishes.app`, `crates/dn2app/package.sh --install`) and plugin
  (`Wishes.vst3`, `.clap`, `.component`), own files in `~/Library/Application Support/Wishes` (Windows `%APPDATA%\Wishes`). The plugin's
  ids stay those of "DN2": a song finds the plugin by them. The program's and crates' names (dn2app, dn2d, dn2plug) stay. Where a text
  means the firmware it says "Wishes ... on the DN2".
- **Undo and redo** (the User, 2026-12-19: "can we avoid that [the question before a machine change] and implement undo/redo"):
  `history.rs` (what was changed), `record.rs` (writes the edits in), `undo.rs` (puts them back in an order the DN2 takes), `app/undoing.rs`
  (arrows, keys, sending). The arrows are in the title bar; the keys are Cmd+Z and Shift+Cmd+Z (Windows Ctrl+Z, Ctrl+Y), in the app only:
  in a host they stay the host's.
  - One gesture is one step: a drag, a click, a run of wheel steps. 200 steps. The plugin keeps them while its window is closed.
  - In it: all knobs by Overbridge (track, FX, level) and by command 90, the types, the machine. A type or a machine takes its values along:
    undo puts the type back, reads the DN2, and sends only what differs. What does not come back is named in the status line.
  - Not in it: mutes, solos, cue, MASTER (played live), presets (Keep / Discard), what is turned on the DN2 itself.
  - The DN2 does not say that another pattern or project plays. Another kit name, or three or more sounds changed at once by somebody else, empties
    the history; a step whose track holds another machine or sound name is dropped.
  - Measured on a DN2 (2026-12-19, `app/undoing_live.rs`, T1 and T3, eight pairs of machines): after the undo every value of the
    sound, FILTER 2, ENV2, the LFO depths and INSERT are what they were, in under 0.5 s. Not measured: Wishes' routes (the
    test sound had none).
  - VOICES is not given back: it belongs to the pattern, and Wishes sets it to 1 when a track comes back to a machine that plays
    one voice (MACHINEDRUM, SLICE, the Monomachine's, RIFT's). No message writes it.
