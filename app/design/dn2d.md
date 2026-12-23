# dn2d: one process owns the DN2's USB (VST plan, stage 1, 2026-12-17)

Why: only one program can claim the DN2's interfaces 1-3. dn2d claims them once; the app and, from stage 2,
every plugin instance are its clients, so they run at the same time. dn2d has no window and no CoreAudio.

## Process model

- **Binary `dn2d`** (crate `crates/dn2d`: a lib with the client side, the daemon and the ring, plus the bin).
  It sits next to the app's binary (`target/release/dn2d`, later `Contents/MacOS/dn2d` in the .app); `DN2D_EXE`
  overrides where clients look for it. The plugin (stage 2) carries its own signed copy in its bundle's
  `Contents/Helpers/dn2d` and finds it with `dladdr` (design/vst-plugin.md).
- **Launched on demand** by the first client that finds no socket: `dn2d` started detached (own process group,
  stdin closed, stdout/stderr appended to `dn2d.log`). Nobody installs a launchd job.
- **Single instance:** `flock` on `~/Library/Caches/dn2d/dn2d.lock` (exclusive, non-blocking; the pid is written
  into it). A second dn2d prints "another dn2d runs (pid N)" and exits with status 3. Two clients that start one
  each at the same moment are therefore harmless: the loser exits, both clients connect to the winner.
  A lock the process itself let go of can look held for a moment: a program another thread starts gets a copy of
  the open lock file until it runs its own image (measured: up to 5.7 ms, 1 lock in 18 while programs started in a
  loop). So when the pid file names this process, `acquire_lock` tries again for up to 200 ms before "already runs"
  (a host stopping and starting its dn2d while it starts programs).
- **Exits after 10 s without clients** (`--idle-exit SECS`, 0 = never), and on SIGINT/SIGTERM. On exit it stops the
  audio, releases interfaces 1-3, removes the socket, unlinks the shared memory, drops the lock, and only then
  ends its clients' connections (in that order, so a new instance never meets a half-closed one, and a client that
  starts its own dn2d as soon as it reads the end finds the USB and the lock free). dn2d keeps the client connections
itself, outside the hub, so they are ended this way even when the hub's thread died by a panic (`run` then returns
an error saying so). A crash leaves a stale socket and shared-memory name:
  the next instance, holding the lock, removes both before it creates its own.
- **The DN2 comes and goes:** without a DN2 dn2d keeps running (clients see "no DN2") and looks for it every 2 s;
  when it appears dn2d claims interface 3 and tells every client. A failed read (unplug) closes it and tells them.
- Directory `~/Library/Caches/dn2d/` (mode 0700): `dn2d.lock`, `dn2d.sock` (0600), `dn2d.log`. `DN2D_DIR` or
  `--dir` moves it (tests, a second test instance).

## IPC

**(a) Messages: a Unix stream socket `dn2d.sock`.** Frame = `u32 LE length` + `u8 kind` + payload (length counts
kind + payload, at most 64 KiB). Protocol version 1; a mismatch is refused with a reason.

| kind | direction | payload |
|---|---|---|
| 01 HELLO | client -> dn2d | u16 version, client name (UTF-8) |
| 02 SUBSCRIBE | client -> dn2d | u8 on: receive every body the DN2 sends on interface 3 |
| 03 SEND | client -> dn2d | u32 id, one body for EP 0x02 (the Engine's 46010 body, as `obusb` sends it) |
| 04 AUDIO | client -> dn2d | u8 on: this client wants the audio stream |
| 05 STATUS | client -> dn2d | none |
| 81 WELCOME | dn2d -> client | u16 version, u32 pid, shared-memory name, DN2 name (empty = none) |
| 82 DEVICE | dn2d -> client | DN2 name, empty = gone |
| 83 BODY | dn2d -> client | one body from EP 0x82, cut by `obusb::split` |
| 84 SENT | dn2d -> client | u32 id, u8 ok, error text: the answer to SEND once the USB write ended |
| 85 AUDIO_STATE | dn2d -> client | u8 streaming, error text |
| 86 STATUS_TEXT | dn2d -> client | lines: DN2, audio, clients, the pipe's counters |
| 87 REFUSED | dn2d -> client | why (then dn2d closes the connection) |

- Bodies from the DN2 go to **every subscribed client** (knob changes, active track, kit answers). The kit read
  is one piece, so a client that did not ask simply gets a fresh kit too (the app treats it as a kit re-read).
  dn2d does not rewrite sequence bytes: whether the DN2 echoes the request's sequence in its answer is not measured.
- SEND keeps today's rules: one body = one bulk transfer, 1..511 B (no ZLP case), checked in the client and again
  in dn2d. The client waits for SENT (1.5 s), so `Transport::set_parameter` still returns the USB result.
- A client that does not read (its queue of 1,024 frames full) is dropped; it reconnects on its own.
- **The client library (`dn2d::Client`) reconnects by itself** when the socket closes (dn2d restarted or crashed):
  it starts dn2d again if needed, says HELLO, re-sends its SUBSCRIBE and AUDIO wishes, bumps its generation and
  emits `Reconnected`. `dn2d::Dn2dTransport` (obclient's `Transport`) then asks for the kit again; the app's
  monitor source sees the new generation and maps the new shared memory.

**Decision: the Wishes MIDI link stays in each client (CoreMIDI), not in dn2d.** Interface 5 is not ours: macOS'
MIDIServer owns it and is already multi-client. The host sync needs no
MIDI at all: it travels in dn2d's audio blocks (`vst-sync.md`). Open point for the User/stage 2: two clients
doing Wishes SysEx requests at the same moment both see every answer; whether those answers carry enough to pair
them with the right request is not checked here. Suggestion: only the app talks Wishes SysEx; the plugin's
host sync goes through dn2d's shared memory.

**(b) Audio: POSIX shared memory** (`shm_open`, name `/dn2d.<uid>`, or `/dn2d.<uid>.<hash>` for another
directory; no file on disk, so no write-back to the SSD). Read-only mapping in the clients. Layout (version 1):

| offset | what |
|---|---|
| 0 | header: magic `DN2DSHM1`, version, channels 42, capacity 16,384 frames, rate 48,000, stamp capacity 256, Mach timebase, dn2d pid |
| 64 | `write`: u64 frames written since dn2d started (one cache line) |
| 128 | `stamps written`: u64 |
| 192 | `streaming` (0/1), audio starts |
| 4,096 | 256 stamps of {frame index at the end of a USB transfer, host time in Mach ticks of that transfer's completion} |
| 8,192 | 42 planar channel rings of 16,384 f32 (341 ms each), 2.6 MiB |

- **One writer, any number of readers, the writer never waits.** The writer (the USB pipe's real-time thread
  in dn2d) stores the 7 frames of a block into the 42 rings and then publishes `write` (release). Each reader keeps
  its own read position in its own process and starts at the newest frame.
- **A slow reader is detected, never waited for:** a reader more than capacity - 512 frames behind (or overtaken
  while it copied: `write` is checked again after the copy) drops the read, counts an overrun and the lost frames,
  and jumps to the newest frame. 512 frames is the margin for a block the writer is storing but has not published.
- Each USB transfer's completion time (Mach ticks, the clock CoreAudio's host time uses) and its last frame index
  go into the stamp ring: the latency (stage 2) reads them; the host sync does not need them.
- Everything is relaxed atomics (plain loads/stores on Apple silicon) plus one acquire/release pair per block: no
  lock, no allocation, no syscall on either side of the audio path.

**(c) The stream runs only while a client wants it** (the User: it costs the DN2 about 10 % of its CPU). dn2d
counts clients with AUDIO on; it claims interfaces 1-2 and starts the pipe at the first, and stops it 2 s after the
last left (`--audio-linger-ms`; 2 s keeps a monitor restart from re-running the 100 ms start sequence). With no
audio client, only interface 3 is claimed. `streaming` in the header and AUDIO_STATE say which.

## dn2d inside a host program (2026-12-21)

A host that uses the DN2 itself (the Fades DJ app) runs dn2d on a thread of its own process when none runs:
`dn2d::embedded::start(cfg)` (`host_config()`: the usual directory, socket, shared memory and lock, no idle exit) ->
`Handle`; `Handle::stop()` or dropping it stops it. It is the same code as the binary (`daemon::bind` + `Bound::run`,
`embedded::user_backend`), so a Wishes app or plugin started later connects to it like to any dn2d. When a dn2d
already runs, `start` returns `AlreadyRunning` and the host is only a client. No signal handler, umask, working
directory or environment is touched; start, stop and start again work in one process.

**Stream options** (`Config::stream`, `--usb-blocks 10|12|16|24`, `--usb-jitter-ms MS`; default 24 and 10 ms, as
always): the transfer size of direct USB (B) and the late-delivery allowance. They are set when dn2d starts and hold
for every client; a host whose settings differ from a running dn2d's keeps the running ones. dn2d writes them into the
shared memory's header (offsets 40-48: a "set" word, frames per burst, allowance in frames; an older dn2d leaves
them 0) and a reader gets them from `Shm::stream_params()` (the defaults, 168 and 480 frames, when not set), to size
its fill target. The burst is what really runs, written by the hub when a stream starts (`Backend::transfer_frames`):
B's configured transfer, or through Elektron's Engine (A) the Engine's own block (128 frames on Windows), never B's
setting; 0 until a stream runs (or until the Engine's first block). A reader reads it again once `streaming` is on.

**Host sync at 10, 12 or 16 blocks is unmeasured.** `follow.rs` assumes 168-frame OUT transfers (`TRANSFER`) and its
estimate of the round trip without the pulse (`ESTIMATED`, 764 frames: 3 OUT transfers queued, half an IN transfer)
was measured on the DN2 with 24 blocks only. Before Fades ships a non-default size, measure host sync with that size on
the DN2 (start on the bar, with and without the pulse) and adjust both if they differ.

**Host sync: the reach word (tight starts, 2026-12-21).** The sync region (`<shm name>.s`, `hostsync::SyncShm`) has, beside
the segments (from 256) and dn2d's report (128, 136), one word the host writes: **offset 192, the reach**, in ring frames
(`SyncShm::set_reach(frames: u32)`, a relaxed atomic store; `SyncShm::reach()` reads it). It is the same place as in
Fades' own sync region, so the two write one layout. dn2d's `Follow` reads it before every transfer (`Follow::take` ->
`Follow::set_reach`) and keeps it within `follow::REACH` (128) and `follow::MAX_REACH` (1,728 = 36 ms; more was never
tried on the DN2). What it decides: a start whose bar line is already behind the first moment the DN2 can still take
keeps that bar if it is at most `reach` frames behind, and the DN2 starts at once and catches up with the next phase
(a late start, counted in `late_starts`); further behind, it waits for the next bar. **0 (a new region, or a host that
never writes it) is today's rule exactly: 128 frames.** Who writes it: a host with tight starts (Fades: the box's Normal
latency, `TIGHT_LEAD_MS`, writes 1,728; Low latency writes 0). Why the plugin does not need it: a DAW delays every other
track by the plugin's reported latency, so the plugin can tell dn2d its start that far ahead; Fades delays nothing else,
so it keeps the box on its own grid and lets the start come late within the reach instead. The word outlives a client
(the region lives as long as dn2d): the plugin writes 0 every time it maps the region, and a host writes its value after
every map, a reconnect included (a new dn2d's region starts at 0).

**One program per DN2, every dn2d** (2026-12-21, the User: "one program per box, everywhere"): the DN2 is held by one
program (process) at a time. The holder is an embedded dn2d's host for as long as it runs (`Bound::held_by_this_process`),
else the process of the first client let in, until its last connection closes; then the next program may take it. Every
connection of the holder's process is let in (its editor, monitor, plugin parts inside it); one from another process
(the peer's pid, `sys::peer_pid`: `LOCAL_PEERPID` on macOS; on Windows `SIO_AF_UNIX_GETPEERPID`, since dn2d's socket is
AF_UNIX there through `uds_windows`, not a named pipe; Windows writes the pid but reports 0 bytes) gets, after its HELLO,
`REFUSED "<holder> holds the DN2"`, the holder's name being its first client's HELLO name. A refused client does not
reconnect by itself (its program tries again: the plugin's link, the app's link retry); the Wishes app's link status
shows that sentence (`dn2ui::link`). The decision is made under one lock (`Conns::admit`), so two programs connecting at
once never both get in. Every status ends with `sharing: one program at a time ...` and one `holder: NAME` line per
other client (names made one line); `dn2d::holders(dir, name, timeout)` asks a running dn2d without starting one:
`NoDn2d`, `Clients([...])` (let in: the holder's other clients) or `Held(holder)`, so a program can say which one to
quit. No protocol change: REFUSED and STATUS already existed.

What this changes for the Wishes programs: the app (with its monitor and editor, one process) and the plugin (inside its
host, another process) no longer use the DN2 at the same time: the second one shows "<first> holds the DN2" until the
first quits. Two plugin instances in one host were already one active (`instance_lock`). The `dn2-monitor` tool is a
process of its own: it is refused while the app or a plugin holds the DN2. After a dn2d restart, the first program to
reconnect holds it. The plugin's status line reads "<holder> holds the DN2 (the plugin connects by itself once it
quits)" (`dn2plug::status::no_dn2d_line`). The commands that reach the DN2 another way than dn2d (`dn2app
--wishes-*`, `usbmode`, over its MIDI port) first ask dn2d (`dn2ui::link::not_held_elsewhere`); those through dn2d
(`--recall-*`, `--comp-route`) and `dn2-monitor --dn2d` get the refusal; each stops with "<holder> holds the DN2" and
a non-zero exit. `usbmode` moved from wishmidi to dn2ui for that (dn2d depends on wishmidi, so wishmidi cannot ask dn2d).

**IN queue** (`obusb::pipe::in_flight_for`): the IN transfers in flight follow the transfer size so the queue stays
~42 ms (ceil(2016 / frames per transfer), at most 32): 29 at 10 blocks, 24 at 12, 18 at 16, 12 at 24 as always.
**Host sync** (`Config::sync`, default `follow::Allow::current()` as before) goes to both backends and the recall.

**When the host quits** (since one program holds the DN2, no other program's client is on a host's dn2d any more; this
stays for a client that reconnects after any dn2d's end): that client reads the end of its connection,
reconnects by itself and, finding no socket, starts its own dn2d binary (`ClientOptions::spawn`: the app's own, the
plugin's bundle helper), which takes the USB and the lock its predecessor already let go of. The audio gap is the
new process's start, its DN2 open and its stream start (with the fake DN2, the client is served again 0.17 s after the
stop began; not measured on the DN2). The host's own clients use `spawn: None` and call `start` again instead.

## Latency

dn2d adds no buffer: a block is in the shared ring the moment the pipe thread decodes it (as the app's ring was
fed in-process before). Added latency per reader:
- the plugin (stage 2) reads in its host's audio callback: **0 added** beyond the jitter margin it keeps anyway;
- the app's monitor: a reader thread polls the ring every 1 ms (time-constraint policy) and feeds its existing
  rtrb ring: **0-1 ms added, 0.5 ms on average**; its fill target grows by 1 ms (48 frames) for the poll.
The socket is never in the audio path.

## The app on dn2d (stage 1)

- Link B (interfaces 1-3 free of Elektron's driver): the app's interface-3 link is `dn2d::Dn2dTransport` and the
  monitor/meters read `obaudio::source_dn2d::Dn2dSource`; dn2d is started on demand. Link A is unchanged.
- **`dn2app --no-dn2d`** keeps the old in-process path (UsbTransport + UsbSource) for one release.
- The `--usb-*` research commands stay direct (they claim the interfaces themselves): run them with no app and no
  dn2d (`dn2d` exits 10 s after its last client).

## Tests (offline, no USB)

Ring: wraparound, readers in parallel, a slow reader's overrun detected while the writer goes on. Socket framing.
Lifecycle: a second dn2d refuses; clients reconnect after a dn2d restart; on-demand launch and idle exit of the
real binary with `--fake`. Inside a host (`tests/embedded.rs`): start, stop and start again in one process without a
signal handler; the stream options in the header; a client of a stopping host goes on with its own dn2d. End to end: dn2d with a fake DN2 (42 channels of a known signal, 24-block transfers at
48 kHz) -> shared memory -> the monitor's `Dn2dSource` -> the rtrb ring the output side reads.
