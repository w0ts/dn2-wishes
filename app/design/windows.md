# The app and the plugin on Windows (2026-12-18)

The User: "the plugin and app should share the same code, we will want to have that on windows too".

State (2026-12-18, WOTS: Windows 11, 8 cores, Visual Studio 2022 tools, Rust 1.100):

- All tests of the app workspace and the plugin pass there, with the fake DN2: `dn2d` started on demand, socket,
  shared memory, locks, the plugin's audio end to end, its window drawn offscreen (the same picture as on the Mac).
- Sound: `dn2d --fake` -> `dn2-monitor --dn2d` -> Realtek output, 20 s: 0 underruns, 0 overruns, estimated latency
  38 ms (3.5 in + 24.7 ring + 10 out).
- Found there: Windows lets nobody read a locked file, so the pid of the running dn2d is in `dn2d.pid`.
- Packages: `crates/dn2plug/package.ps1` makes Wishes.vst3 (with Helpers/dn2d.exe) and CLAP/{Wishes.clap, dn2d.exe}. pluginval 1.0.4
  (strictness 5, without its window tests) passed. clap-validator 0.4.1 failed 4 of 35, on the Mac too: nice-plug told the
  host of a new latency while the plugin was switched off. Fixed in `third_party/nice-plug`; on the Mac 36 of 36 pass.
- Copies of that run, unsigned and from before this fix: `target/windows/` on the Mac.
- 2026-12-19: today's app and plugin (Total Recall, RIFT, INSERT and effects, lamps) build there and all tests pass: 180 + 88 + 81
  in the libraries, 59 of dn2d with the fake DN2. Unpack the sources with `tar xzmf`: with their old times cargo takes an older
  build for fresh. `capture/live` stays out of the archive (a macOS `Icon` file whose name Windows refuses).
- **Real windows, 2026-12-19** (WOTS over Remote Desktop, 200 %, a simulated DN2 with a kit: `dn2d --fake-kit FILE`): the app
  (`dn2app --through-dn2d`) and the plugin by itself (`cargo run --release --example alone --features alone -- --backend dummy`)
  draw, take clicks, keys, the wheel and knob drags, resize, keep their options and close cleanly. Found and fixed: the first
  window was taller than the screen; an empty gap where macOS has its window buttons; the error named Elektron's Engine when there
  is just no DN2; two faults of baseview 0.4.2, now a patched copy in `crates/dn2plug/third_party/baseview`: the delay of a redraw
  request was dropped, and a minimised window painted without end. The plugin window's thread: 57 % of a core before, 4-8 % after;
  minimised 100 % before, under 0.5 % after. On both systems every frame drawn for another reason also started one more row of
  timed frames (fixed in `third_party/egui-baseview`).
- Not done there: a host, the real DN2 over B (with Elektron's driver instead: "The real DN2 with Elektron's Overbridge" below). The plugin alone runs at 96 dpi and Windows enlarges it; in a host it takes the host's.

Checking types from the Mac, without a Windows PC:

    B=$(dirname $(rustup which rustc))     # Homebrew's cargo does not see rustup's Windows target
    PATH=$B:$PATH CARGO_TARGET_DIR=target/win cargo check --target x86_64-pc-windows-msvc --workspace
    (cd crates/dn2plug; PATH=$B:$PATH CARGO_TARGET_DIR=../../target/winplug cargo check --target x86_64-pc-windows-msvc --lib)

## Where the two systems differ (everything else is the same source)

| file | macOS | Windows |
|---|---|---|
| `dn2d/src/sys.rs` | Library folders, Unix socket, POSIX shared memory, Mach clock, signals, dladdr | %LOCALAPPDATA% / %APPDATA%, Unix socket (`uds_windows`), named file mapping, performance counter, console events, module name |
| `obaudio/src/hal/` | CoreAudio (`mac.rs`, `mac_io.rs`), `source_coreaudio.rs` (option A) | `other.rs`: cpal / WASAPI shared mode; option B only |
| `obusb/src/rt.rs`, `raise_thread_priority` | time-constraint threads, QoS | time-critical thread priority |
| `obusb/src/owners.rs`, `owners_win.rs` | ioreg says who holds an interface | SetupAPI: the driver service of the `MI_00` function (`OverbridgeUSBDriver` = Elektron's, A; `WinUSB` = ours, B) |
| `dn2d/src/engine.rs`, `engine_audio.rs` | not used (Elektron's driver stays off) | dn2d is the Engine's one client when Elektron's driver holds the DN2: messages, Total Recall, audio |
| `wishmidi/src/platform.rs` | CoreMIDI run loop, offline ports | nothing needed (measured on the DN2 2026-12-21) |
| `dn2plug/src/locate.rs` | `Contents/Helpers/dn2d` | the same for VST3; beside the file for CLAP |

## The USB driver

Facts from wishes' reading of stock 1.12 (2026-12-18, code only): no Microsoft OS descriptors (no string 0xEE, no
compatible ID, no BOS), so Windows never binds WinUSB by itself. One interface association (class FF) groups
interfaces 0-3, MIDI (4-5) is another: Windows should make ONE function of 0-3 (`MI_00`) and leave MIDI alone.

- nusb 0.1 opens only single interfaces there; **nusb 0.2.9** opens the ones behind the first of a function
  (`WinUsb_GetAssociatedInterface`). The USB code moved to it on both systems (2026-12-18). It has NOT run on the DN2
  since: the first visit must repeat the audio soak, the kit read and a Total Recall on the Mac.
- Only one driver can hold the function: our app and Elektron's Overbridge exclude each other on a Windows PC until
  the driver is changed back.
- First test on a real PC: bind WinUSB to VID 1935 PID 0B34 MI_00 by hand with Zadig. Later, for others: a signed
  driver package (INF + catalogue) that binds Microsoft's own WinUSB.
- The firmware way (Wishes answers the OS descriptors) helps only that Wishes version and needs a new bcdDevice; what
  that does to Elektron's driver is unknown. After 2.0, and only if the User wants it.

## The real DN2 with Elektron's Overbridge (2026-12-21, WOTS)

The User: "maybe on windows it is simpler if we only support elektron overbridge mode? we dont want user to mess with
drivers". So WinUSB was NOT bound. Measured on WOTS (Windows 11 Pro build 26300, `midisrv` running) with the DN2 on
Wishes 2.0 (slot 6), main 22f09328 built in release there (`cargo test --release -p obusb -p dn2d -p obclient -p wishmidi`:
28 + 1 + 2 + 4 + 4 + 20 + 96 + 31 + 1 + 99 pass). Everything below only read from the DN2.

**Before Elektron's software:** `MI_00` (interfaces 0-3) has no driver (Status Error); `MI_04` (MIDI) gets Microsoft's
`usbaudio`. **After Overbridge 2.26.10:** `MI_00` = `OverbridgeUSBDriver` (Elektron Music Machines MAV AB); MIDI still
`usbaudio`; a media device `MEDIA\ELEKTRON_OVERBRIDGE2_0B34`; WASAPI endpoints "Line (2- Elektron Digitone II)" (out) and
"Line In (2- Elektron Digitone II)" (in), both **2 channels**, 48 kHz, f32 in shared mode; an ASIO driver
"Elektron Digitone II"; `Overbridge Engine.exe` starts with Windows (HKLM Run) and listens on 127.0.0.1:46000; the VST3 is
in `Common Files\VST3\Elektron (64bit)`.

| feature | with Elektron's driver on Windows | how |
|---|---|---|
| Wishes SysEx (HELLO, `--wishes-lamps`, `--recall-status`, the records of `--wishes-read`) | **works** | MIDI port "Elektron Digitone II" (Windows MIDI, class driver); the same with and without Elektron's driver and app |
| Two programs on that MIDI port at once | **works** | `--recall-status 12` held the port while `--wishes-hello` answered (open item 3 below is closed on this build of Windows) |
| Lamps | **works** | 23 machines; 5 wide: types 64-68 = PD, ANALOG, BD, PLUCK, TERRN, owner 0x3f7f, machines 400-404 (the same as the Mac) |
| Kit read (all 16 tracks, wide machines resolved) | **works through the Engine (A)**, but only with the probe below | kit read in 30-39 ms on 46010; T8 = ANALOG (wide type 65, WTYPE 0xff91, machine 401), T9 = BD (66) |
| A while Elektron's "Digitone II" app is open | refused | the Engine answers port -1 (one client at a time, as on the Mac) |
| Link choice (`choose_link`), before branch winengine | **wrong: picks B** | `owners.rs` on Windows says "no owner" whenever the DN2 is listed, so the app tries B and stops at the claim ("incompatible driver is installed for this interface"; with no driver: "could not determine driver") instead of taking A |
| dn2d over B (before winengine: the app's B link, Total Recall COPY/LOAD, the plugin's 16 track streams, host sync) | **not possible** (now through the Engine: below) | dn2d must claim interfaces 1-3; `--recall-copy`: "no DN2 on USB in OVERBRIDGE mode" |
| The DN2's audio in the app's own monitor | not possible before winengine (now through the Engine: below) | `obaudio` on Windows has outputs only (`hal/other.rs`); Windows gives 2 channels (the main pair) over WASAPI, the 42 only through Elektron's ASIO driver |
| Plain WASAPI capture of "Line In" (throwaway cpal probe, 120 s) | works | 12,016 blocks of 480 frames (10 ms), 48,005 Hz measured, longest gap 12.5 ms, no late block, one "buffer underrun or overrun" error at the start; silent (nothing played); cpal gives no capture time stamp there, so no latency figure |

The probe: `owners.rs` with an environment variable that names Elektron as the owner (on WOTS only, not committed),
so that `--dump-kit` and `--wishes-read` took A.

### Elektron-only support: built and measured (branch claude/winengine, 2026-12-21)

The User: no WinUSB, no ASIO ("elektron app works without it, so we should be able to make it work too"). Measured on
WOTS with the DN2 (Wishes 2.0, Overbridge 2.26.10, Elektron's Digitone II app closed); only reads and one recall COPY.

| what | state | how |
|---|---|---|
| Link choice | **A, measured** | `owners_win.rs` reads `MI_00`'s driver service through SetupAPI: `OverbridgeUSBDriver` -> A (`--usb-owners` on WOTS: interfaces 1-3 = OverbridgeUSBDriver); `WinUSB` -> B; none -> "no driver: install Elektron's Overbridge". `elektron_app_running` looks for `DigitoneII.exe` (Toolhelp snapshot) |
| One Engine client for the app and the plugins | **built, measured** | dn2d's `AutoBackend` takes the Engine (`EngineBackend`: the same bodies as interface 3, on 46010) when Elektron's driver holds the DN2 (Windows, and the Mac since branch claude/appfull); the app's A link then goes through dn2d. Kit read through it: 23.5 ms, wide machines resolved |
| Total Recall COPY | **works, measured** | Elektron's plugin does its recall with the same `e1`/`e0` bodies on 46010 (localhost recordings `recall1.pcap`, `recall2.pcap`, 2026-12-18: `50 04`, `20 2c`, `50 0c`, GET `20 1d`; `50 0b`, SET `10 1d`). dn2d's recall runs unchanged: "NEW PROJECT" in 3.71 s, 10,580 B on the wire, 77,484 B packed once with Wishes' MTRL trailer, 12,890,116 B image |
| Total Recall LOAD | **works, measured** (branch claude/appfull) | `dn2app --recall-verify F --yes` with nobody touching the DN2: before, 7 compared fields differed (decoded by `--recall-diff`); LOAD 25.6 s; after, the whole image equals F but the project id (new at each load, never compared). In REAPER: save = COPY, reopen = "same" when the DN2 holds it, else a real LOAD (9.8 s to "loaded") after a snapshot |
| Audio, 42 channels in | **works, measured** | the DN2 playing: `ring_levels` (dn2d example) gives main on 1-2, T1..T4 on 3-10, the delay return on 35-36, the silent tracks at zero; peaks within 1 dB of Elektron's plugin's meters (main -0.9/-1.6, T1 -8.2/-8.2, T3 -3.6/-3.6, T4 -15.3/-14.9). `dn2-monitor --dn2d` 15 s: 0 underruns, 0 overruns, estimated latency 38.3 ms |
| The plugin in a host | **works, measured** (REAPER 7.86 on WOTS) | "Wishes (w0ts) (42 out)", Out 17-21 = T16, the FX returns, IN; an edit from the plugin reaches the DN2; the DN2 starts and stops with REAPER's transport, on the bar, at REAPER's 125 BPM (the User's eyes and ears) |
| Audio to the DN2 (8 channels) | not built; a possible later feature | dn2d answers every block with silence, as B does (`out_is_safe`). The User, 2026-12-21: "maybe, later" |
| Host sync | **works** (the User saw it; timing not measured) | below, "Host sync through the Engine" |
| Elektron's app or plugin open | refused | one client: the Engine answers port -1 |

**The Engine's audio on Windows** (read from engine.exe and the Digitone II VST3, then measured; `dn2d/src/engine_audio.rs`):

- The `08` answer ends with the stream id (`05 00 00 00` + `OB0x3`). The audio port (`08` word 2, 46011) wants
  `OBAWG` + 32 hex chars **inside a `79 a3 71 36` frame**; a bare token: "Invalid magic header in IPC message" in
  `%APPDATA%\Elektron Overbridge\slave_process_*.log` and no audio (the Mac took the bare token).
- No named mapping and no ASIO: a file `%TEMP%\Overbridge_Engine/<id>`, 114,717 B, opened `OPEN_EXISTING` and mapped
  unnamed. One block per Engine callback (128 frames), no ring:

| offset | content |
|---|---|
| 0x00 | f64 time in ms (3 ms per block measured) |
| 0x08 | u32 block counter (counts with nobody attached too) |
| 0x0C | u16, 1525 measured, not decoded |
| 0x0E / 0x10 / 0x12 | u16 frames (128), channels in (42), channels out (8) |
| 0x14 | float planes from the DN2, 0x800 B each (512 frames) |
| 0x15014 | float planes to the DN2, 0x800 B each (room for 12) |
| 0x1B014 / 0x1B018 | length (512) + extra bytes from the DN2 |
| 0x1B818 / 0x1B81C | length (512) + extra bytes to the DN2: one 4-byte private word a frame (host sync, below) |
| 0x1C01C | "client attached" |

- Pacing: two boost semaphores, `Global\bipc.sem.` + the first 8 bytes in hex (upper case) of the 16-byte files
  `<id>_IA` / `<id>_OA` (opened, never created: Elektron's reader writes a new id into a file of another size, and that
  semaphore is never posted). With the attached byte at 1 the Engine posts `_IA` and **waits for `_OA` without a time
  limit**: every block must be answered, and the detach (byte to 0) answers what was posted meanwhile. Measured: 5 s
  attached, 1,877 blocks, 48,051 frames/s, no wait timed out, longest gap 3.3 ms, clean detach.

**Host sync through the Engine** (branch claude/appfull; read from Elektron's Windows VST3, not measured yet). Elektron's
plugin fills the to-DN2 extra bytes in slots of `min(frames, 64)` frames (`0x180055120`), 4 bytes a frame, and starts
every slot with the 80-byte message its builder makes (`0x180055f80`): `EC`, flags (`| 0x20` when the transport is
valid), u16 tempo x 120 (`38 40` = 120 BPM), `ff ff ff ff`, u32 phase, i8 frames added to the moment, state, u16 count,
then 16 note words (`80 00 00 00` when empty, MIDI filled in). That is the USB blocks' private-word format word for word
(our `follow.rs` makes the same 20 words). So the Engine's extra bytes are the private words of the frames of that block,
and Elektron's kernel driver packs them into the USB blocks. dn2d now writes them: `Follow::for_engine` decides once per
64-frame slot (`ENGINE_SLOT`; messages at least 128 frames apart, above `SPACE`), a start may sit on any frame of its
slot, as on USB, and the DN2's pulse measures the round trip (no queue estimate holds for Elektron's driver).
Measured with Elektron's plugin playing in REAPER (`engine_peek`, 100 s, read-only): its messages sit only on frames 0
and 64 of each 128-frame block, one in EVERY slot, tempo `38 40`, phase always 0, states 1 (follow), 3 (start), 2
(stop); flag `20` comes with an offset byte of 0..63, at the state changes and every 7-9 blocks besides. So Elektron
places events with the offset byte, never with a message inside a slot. dn2d starts its messages inside the slot (as on
USB) by default, and the DN2 still started on the bar with REAPER (the User); `DN2D_ENGINE_OFFSETS=1` makes it do as
Elektron does. The start's timing through the Engine is not measured yet (`sync_check` in crates/dn2plug).

Also found on WOTS: a dn2d client that sent a message and closed at once lost it (closing both sides with unread
data resets a Windows socket). The client now closes its write side first (`client.rs`).

## The Mac through Elektron's Engine (branch claude/appfull, 2026-12-21)

The User, 2026-12-21: the Mac works "both ways": B (direct USB, Elektron's driver off) as before, and A when Elektron's
driver extension holds the DN2 (owners from ioreg: `se_elektron_overbridge_driverkit_driver` -> A). Then dn2d is the
Engine's one client, as on Windows; the app and the plugins read dn2d's ring as with B.

- The Engine's shared block is the same struct as on Windows (the Mac Engine's code sets `0x1B818` before it posts and
  copies `0x1B81C` to the DN2 after the answer). Read from Elektron's Mac plugin, not measured: boost emulates shared
  memory with a file, `/tmp/boost_interprocess/<id>` (open + `mmap`), and its named semaphores are POSIX ones,
  `sem_open("/<id>_IA")` / `"/<id>_OA"` (`dn2d/src/engine_mac.rs`). The Mac Engine's log says `BufferSize=64`: 64-frame
  blocks, one Engine slot each.
- POSIX semaphores on the Mac have no timed wait: the audio thread blocks in `sem_wait`, and the stop wakes it with posts
  of its own, counted so they are never answered as blocks. A Mac Engine that stops posting is noticed by the message
  link's end, not by a 2 s silence as on Windows.
- The audio token goes in a `79 a3 71 36` frame on the Mac too: the Mac Engine's slave log shows "Invalid magic header
  in IPC message" after every bare token our app sent since 2026-12-17.
- The app's monitor takes dn2d's ring with the Engine as well; only `--no-dn2d` still uses Elektron's CoreAudio device.
- Elektron's app or plugin open: refused, as on Windows (one client).

To test it, the User switches Elektron's driver on: System Settings > General > Login Items & Extensions > Driver
Extensions > "Overbridge Engine" **on**, then replugs the DN2's USB cable (the Overbridge Engine must be running; Elektron's
Digitone II app closed). Back to B afterwards: the same switch **off**, replug, and `systemextensionsctl list` shows the
driver `[activated disabled]` (measured 2026-12-17, option-b-direct-usb.md: a replug alone frees nothing).

## Open

1. A host on a Windows PC (`dn2d --fake-kit`: no DN2 needed). WOTS has REAPER 7.86 (`C:\Program Files\REAPER (x64)`).
2. With WinUSB bound (B): `interface_owners`, the claim, 42-channel audio without gaps. Not done: the User prefers no
   driver change on Windows (2026-12-21).
3. USB MIDI: closed for Windows 11 build 26300 (two programs share the port, measured 2026-12-21); older Windows MIDI
   drivers may still give a port to one program only.
4. WASAPI shared mode plays blocks of about 10 ms: the app's own monitor has more latency than on the Mac. The plugin
   is not affected (the host's audio driver).
5. The app's own package, an installer. Code signing (2.2.0): `packaging\sign-windows.ps1` signs every program of the zip
   (Authenticode, SHA-256, time-stamped) once the User adds an identity (the workflow's `WINDOWS_CERTIFICATE_PFX` and
   `WINDOWS_CERTIFICATE_PWD`, or `WINDOWS_SIGN_THUMBPRINT`); never run with a real certificate yet.
6. Elektron-only support: the start timing of host sync through the Engine (`sync_check`), the Mac's Engine path
   (built from reading, to measure with Elektron's driver on). Audio to the DN2: a possible later feature (the User,
   "maybe, later").
