# Gate speed: what takes the time, and what cuts it (2026-11-11, after v0.49)

The owner asked (2026-11-11) for ways to speed up the gate and the checks before a release
"that won't really be a significant detriment". Rule for everything here: **a speed-up is
only taken if every step's report comes out byte-identical** (or, for floating-point
analysis done after the emulation, equal to the last digits), checked against a pass of the
same build. No check is dropped, no threshold loosened, no negative control removed.

## Where the time goes (measured on v0.49)

The machine has **2 CPU cores** (hence the two-heavy-jobs rule). Every emulator is
single-threaded, so more parallelism cannot help: only less work per step can.

Step times on v0.49 (CPython, minutes): FLEX 60, link16 54, link16-dead 40, pools 36,
UI fuzz 29, machines ~30, boot 17, slice ~21, slides 16, fineknob 15, +DRIVE ~26, jump 13,
unit 13, erase 11, engine 8, thres 6, the rest ~25; the SHARC runner's ten parts ~181.
About **8 h of ColdFire work and 3 h of SHARC work**: over 5 h on two cores at best, so the
gate has to be run in batches under the 2-hour job limit.

Profiled with py-spy (`--native`):

- **link16 / pools / dead link**: 76% of the time in Unicorn's `helper_uc_tracecode`.
  Two things made Unicorn call it on *every* instruction: `guest_call`'s instruction
  counter (a Python callback per instruction, used only for printing), and
  `emu_start(count=limit)` itself (Unicorn implements `count=` as a hidden code hook on
  every address). With a code hook covering every address, each instruction walks all
  ~330 code hooks (272 of them the FF1/MOVEC patches).
- **FLEX (coupled)**: ~85% in the SHARC emulator, which is pure Python (decoding, symbolic
  `Const`/`Affine` values, `name_address` on every DSP read/write). About 9 s of computer
  time per 0.7 ms of audio.
- **SHARC runner**: the same pure-Python SHARC emulator.

## Found and measured

| change | what | measured | reports |
|---|---|---|---|
| A. guest_call's count only for callers that print it | removes a Python callback per instruction | link16 3250 → 2196 s | 10/10 byte-identical |
| B. guest_call's runaway guard = the fast stepper's block budget, not `count=` | no per-instruction hook at all; running out of budget now raises (count= truncated silently) | link16 3250 → **161 s**; pools 2184 → **118 s**; dead link 2410 → **127 s** | all byte-identical |
| C. PyPy (a faster Python, no code change) for the SHARC runner | JIT for the SHARC interpreter | wipe 124 → 58 s; chords 1306 → **302 s** | identical but timing fields |
| D. PyPy for the coupled tests (FLEX, THRES) | same, with the same patched libunicorn | FLEX's take 2422 → **735 s** (whole test ~60 → ~17 min) | emulation identical; two correlations differ in the 16th digit (numpy after the run) |

## B across the gate: verified on v0.49's build (2026-11-12)

`emulib/bounded.py` (the block budget) in every harness that stopped a call with `count=`. Every
ColdFire step re-run in speed-wt on `out/v049.syx` and each step's report files compared with
the v0.49 gate's: **all identical** (JSON reports equal once the work folder's path, which they
record, is normalised; every PNG, snapshot and dump byte-identical). 51 steps, no failures.

| step | v0.49 (min) | with B (min) |
|---|---|---|
| link16 | 54 | **2.7** |
| link16-dead | 40 | **2.1** |
| pools | 36 | **2.1** |
| flexcore, rectext, kbrec, fineswap | | 1.4-2.4 each |
| UI fuzz | 29 | 29 |
| boot | 17 | 17.5 |
| fineknob | 15 | 15.5 |
| erase | 11 | 11.7 |
| engine | 8 | 8 |
| machines (power-on + MACHINE SEL) | ~30 | 29 |
| +DRIVE (browser, nested, keys) | ~26 | 26 |
| jump (rapid presses 13 of it) | 13 | 18 (alone on the cores) |
| slides | 16 | 16.5 |

(Two batches ran side by side on the 2 cores, so the unchanged steps' times include sharing.)

B cuts about **2 h 10 min** of ColdFire work. The steps it did not speed up spend their time
elsewhere. Profiled: **boot from reset is 97% `helper_uc_tracecode`** too, but from digikit's
`emu/dspboot.run`, which puts a Python code hook on every instruction on purpose: it counts
instructions (the boot's frame timing and its 450M-instruction budget are counted in
instructions), records coverage and detects stalls. That count *is* what the step measures, so
a block budget would change where the boot stops, and the reports would not be identical. Not
proposed as a quick change; the steps built on that boot (engine, erase, fuzz, machines, +DRIVE,
fineknob) are likely the same, to be profiled one by one. A possible later route, if wanted: an
exact instruction count kept in C (a counting hook in our patched libunicorn), not in Python.
digikit is m-dwyer's toolkit, so a change there is a change to a dependency, not to our gate.

## C + D in the gate: the cross-check on v0.49's build (2026-11-12)

`ship_gate.py --pypy` (default `../pypy-venv/bin/python`: PyPy 3.11, numpy 2.4.6, the same
patched libunicorn; CPython if it is missing) runs the SHARC runner's ten parts and the coupled
THRES and FLEX. Run in speed-wt on `out/v049.syx`, each report compared with v0.49's own gate
pass under CPython:

| step | CPython (v0.49) | PyPy | reports |
|---|---|---|---|
| SHARC runner, 10 parts | ~181 min | **43.6 min** | every emulated value identical; all 38 WAVs byte-identical; 35 `rms` values (numpy, after the run) differ past the 12th digit; `seconds`/`wall_s` are timing |
| FLEX (coupled) | 60 min | **18 min** | identical but two correlations (numpy, after the run) in the 16th digit |
| THRES (coupled) | ~6 min | **2.4 min** | identical |

numpy cannot be pinned to the same version: PyPy has no numpy 2.5.3 (CPython's), so the
last-digit differences in numbers computed *after* the emulation are expected and are what the
cross-check allows (1e-12 relative), never in the emulation itself.

**The cross-check, every release** (`scripts/gate_crosscheck.py STOCK BUILD.syx GATE_WORK_DIR`,
in the background after the gate, before the next gate overwrites `out/waverider`): reruns those
twelve steps under CPython and compares every report and WAV. It does not clear or block a
build; a `CROSS-CHECK DIFFERS` means PyPy is no longer trusted until the difference is found.

## Totals

ColdFire ~8 h → ~5.8 h (B), SHARC ~3 h → ~45 min, the coupled 66 → 20 min (C, D). On two
cores, the full gate from scratch: about **3 h instead of 5+ h** of wall time. The rest is the
steps built on digikit's per-instruction boot hook (boot, engine, erase, fuzz, machines, +DRIVE,
fineknob, jump's rapid presses, slides: about 3 h of CPU), to be profiled one by one before
anything there is proposed. (The earlier 1.5-2 h estimate assumed B would reach them; it does not.)

## Proposed plan

1. **B everywhere** (low risk, large): the same `emu_start(count=)` guard is copied into
   about a dozen gate scripts (emu_coupled, emu_jump, emu_erase, emu_slides, emu_rectext,
   emu_flexcore, emu_encoder_trace, emu_rectrig, emulib.machine ...). One shared helper,
   each step re-run and its report compared byte for byte with a v0.49 pass. Expected:
   most ColdFire steps several times faster.
2. **PyPy for the SHARC runner and the coupled tests** (owner's call: it changes the
   interpreter the gate runs on). The gate cache already hashes the interpreter, so a
   switch reruns everything once. Proposed safeguard: one full gate run under both
   interpreters on the same build with every report compared, and after that a CPython
   cross-check run of the SHARC runner once per release (in the background, not blocking).
3. **Cheap SHARC-interpreter fixes** (later, ~10-20%): `name_address` called on every DSP
   memory access, dataclass construction per value.
4. **Pre-release extras** (not gate steps, owner's call): a test's negative controls rerun
   when that test or its harness changes, not on every release.

Estimate if 1 and 2 hold up across all steps: the full gate from scratch about **1.5-2 h
instead of 5+ h**, likely inside one 2-hour job, so no more batching. Not yet measured for
every step; the numbers above are the ones measured.

## Not proposed

- Faster tempo or shorter takes in the coupled tests: it would change what is tested.
- Skipping steps or sampling scenarios: it would weaken the gate.

## 2026-11-16: a clearing run in about an hour (`scripts/gate_parallel.py`)

Measured on v0.54.2 (the integrator's rr gate on the farm, then one full `ship_gate.py` run with the merged
reuse records): 79 steps, about 15 h of job time, 3.5-4 h of wall time. Three things made it long, none of
them a check:

1. **One process for the whole Monomachine step** (`sharc:mnm+frame`, 1 to 1.9 h). Its runs are independent
   (each starts from the same snapshot), so it is now seven parts, each a runner step of its own and a gate
   step of its own (`sharc_waverider_m5.MNM_PARTS`, `mnm_parts()` asserts that together they hold every unit
   of work exactly once). Each check is made on the runs of the part that made them; a check over every run
   (or every machine) is made in each part on its runs, so the whole step's verdict on it is the AND of the
   parts'. The insert steps that ran together (`insall` .. `twin`, 75 min in one process) are a part each.
2. **Reuse that missed for reasons that were not inputs.** (a) The `.pyc` files a step's Python read were
   inputs, and a copy of the tree held other ones (or none). A traced step now compiles its own byte-code into
   its trace folder (`PYTHONPYCACHEPREFIX`): it reads no `.pyc` at all, and what ran is its sources (traced) under
   its interpreter (traced). Not a widening: the record holds what decided the code that ran, and no longer a
   cache of it. (b) The unit tests' temporary folders (pytest's numbered folders, the compiler's output) were
   inputs under the shared TMPDIR, whose path differs from copy to copy. A traced step now gets a temporary
   folder made empty for it; it is left out of the record only when every program the step ran is accounted
   for: Python traces itself; for gcc (the m68k cross compiler and the host's `cc`, which the C unit tests use)
   the record now holds gcc's installation, its include folders' listings and every file each compile and link
   read, by gcc's and ld's own account taken as it started (`gcc -M`, `ld --trace`); for the cross binutils, and
   for the native libraries and programs the tests build and load or run, every file on their command lines; and
   that native code must import no libc call that opens, lists or looks up a file (`nm -D`), or the folder stays
   in. Before this, the compilers' inputs were in no record (Python never opened most headers; the temporary
   outputs had gone when the record was made); the folder's random paths kept the unit tests from ever being
   reused, so the gap never mattered. A step that runs any other program keeps the folder in its record.
3. **The steps ran in no particular order with a short limit.** `gate_parallel.py` runs each step alone, in
   its own copy of the tree, **longest first**, each under its own limit (`scripts/gate_times.json`: measured
   time and memory peak; limit 2.5 x the time, at least 30 min; jump's is about 67 min, not 15), and starts a
   step only while the memory available, less what the running steps may still grow to, holds its peak and
   16 GB more. Then it merges the copies' records into the tree and runs ONE full `ship_gate.py`, which
   reuses a pass only when every input re-hashes identical and runs everything else itself. Only that run can
   print CLEARED TO FLASH.

`ship_gate.py --list` prints the full run's order with each step's expected time, limit and memory, and
`gate_parallel.py`'s order. On the farm:

    SNAPDIR=SNAPS nice -n 19 python scripts/gate_parallel.py TREE STOCK BUILD --run-dir DIR --jobs 8 \
        --max-jobs 20 --venv $BENCH/venv/bin/python --wrap "$BENCH/bench_ns112.sh {tree}"

(`echo N > DIR/jobs` changes the number of jobs while it runs.)

**A wrap that runs each step in a container names it with `--container` (2026-12-14).** On the sandbox the
steps run through `scripts/sandbox_bench.sh`, each in a docker container that dockerd owns. The time-limit kill
used to reach the docker client alone, so the container ran on. In the 1.1.0 batch gate four killed steps went on
for hours at a CPU each, and rel110's did too. `--container 'gf-RUN-{step}'` (`{step}`: the step's id with
everything but A-Z a-z 0-9 - _ made `_`, as its copy and log are named) has the kill run `docker stop` on it
as well; the log says whether it stopped.

## 2026-11-25: the crash tests side by side on a Linux server (`scripts/sandbox_crash.sh`)

The User (2026-11-25): run the crash tests (CLAUDE.md rule 2, the brick-risk steps) in parallel on the Linux
server instead of one at a time on the shared Mac. Nothing in any check changed; two things did:

(2026-12-05: the `safeboot` step was removed with SAFE MODE's normal-boot half, the User's cut; what follows
about it is history.)

1. **safeboot's parts are processes of their own** (`ship_gate.py` `SAFEBOOT_PARTS`, `run_parts`). emu_safeboot.py's
   parts (a, b, e, n, t, m, s, s2, s3, s4) each build their own state from the two files and run their own boots,
   so one part alone makes exactly the checks it makes beside the others. s2's three cases (each a SAFE boot of its
   own, about 1,200 s on the server) are parts s2a, s2b, s2c: together exactly s2's checks. The step runs each as
   `emu_safeboot.py STOCK BUILD --parts P`, then the question, STOP and RPC harnesses, every one traced into the
   step's one trace folder under the same RAM guard (the reuse record holds what every part read). The step passes
   only if every part passes, with the same verdict text. `--jobs N` (default 1: one after another, in the parts'
   order) runs up to N side by side, longest first; `--mem-gb G` keeps the parts' measured peaks
   (`gate_times.json` "parts") running at once under G. Once a part fails no new part starts. A wild read or a
   RAM-guard trap in any part fails the step, as before. The reuse key is the parts' commands (not N): a pass made
   with any N is reused by a run with any other. `$DNFW_GATE_JOBS` / `$DNFW_GATE_MEM_GB` set the same for a run
   that does not pass the flags (gate_parallel.py's, a full run).
2. **`scripts/sandbox_crash.sh BUILD.syx`** (on the Mac) copies the tree and the build to the server named in
   `~/.config/dn2-wishes/hosts.toml` `[sandbox]`, and `scripts/sandbox_crash_run.py` (on the server) runs each crash
   step as its own `ship_gate.py --only STEP` in its own copy of the tree and its own capped container
   (`scripts/sandbox_bench.sh`: the Mac bench's image and mounts, `docker run --cpus --memory` inside
   `systemd-run --user --scope -p MemoryMax`, nice 19): the preflight group (preflight, code-fresh, rebuild,
   dsp-identity, hwrules, symbols, coldfire, overbridge, safeboot-table), rammap, linkfast, boot, machines, engine,
   safeboot (its parts side by side), and, once the build's own snapshot is made there, fuzz, paravoice, dronehold,
   drumamp. Each unit's cap is 2 x its measured peak; the caps together stay under half of what the server would
   have available without this bench's runs, less the caps of its other runs there (another crash run, a measuring
   run: any container named gf-*), re-measured every 30 s, and the CPUs under half of what the load leaves free.
   Every 30 s, a minute after a start, if the load passes the CPU count or the memory available falls under 15 %,
   the unit started last is stopped (its own scope) and queued again.
   It prints `STEP name PASS|FAIL seconds peak verdict` as each ends and `CRASH_STEPS PASS|FAIL`, and copies the
   logs and each step's reuse records back to `TREE/out/sandbox_crash/RUN/`. Each verdict is ship_gate's own; it
   is never a gate pass (`--only` never is). The reuse records name the server's interpreter and libraries, so a
   Mac run does not reuse them (they are kept for a later run on the server).

    scripts/sandbox_crash.sh --setup                       # once: the bench inputs and image on the server
    scripts/sandbox_crash.sh BUILD.syx [--snap DIR] [--units safeboot,fuzz] [--keep]

Measured on v0.72.1-vb2 (7af7c25d), 2026-11-25, on the server (50 CPUs, 40 GiB, idle but for another session's two
small runs), every crash step PASS, **wall 1,336 s (22 min)** from the first start to the verdict, against about
2 h 15 one step at a time on the Mac (safeboot alone 2,903 s there the same night, 3,694 s for the crash steps in one run):

| unit | s | peak GiB | | unit | s | peak GiB |
|---|---|---|---|---|---|---|
| safeboot (13 parts at once) | 1330 | 5.40 | | linkfast | 145 | 0.36 |
| fuzz (after the snapshot) | 1129 | 2.49 | | preflight group | 110 | 0.55 |
| machines | 240 | 3.18 | | boot | 70 | 0.46 |
| the build's snapshot | 116 | 1.82 | | engine | 45 | 0.31 |
| drumamp | 35 | 1.96 | | paravoice, dronehold | 25 | 1.96 |
| rammap | 15 | 0.15 | | | | |

One emulator process is 2 to 2.5 times slower on the server than on the Mac (boot 70 s against 29, fuzz 1,129 against 485, emu_safeboot.py's ten parts in one process 5,876 against 2,741); the gain is the parallelism. safeboot's
parts, each alone (`gate_times.json` "parts"): b 1056 s, s3 1056, s 818, s2a/s2b/s2c 1248/1140/1248 (s2 in one
process: their sum), e 236, rpc 198, question 115, s4 97, t 61, n 55, stop 50, a 48, m 9; the STOP harness peaks at
5.7 GB, the rest under 2.1 GB. In one process they take 5,876 s there (measured on vb2), plus the three harnesses; side by side the step takes its longest
part plus STOP (run alone at the end under the memory bound), 1,330 s. The longest parts are SAFE boots run to the
instruction limit: what is left to gain is inside those boots, not in their order.


**The proof that the split checks what the one process checked** (2026-11-25/26, on the server; every `ok`/`FAIL`
line compared, text and details, part by part; s2 against s2a + s2b + s2c, b's lines with its f checks):

- **vb2 (7af7c25d, passes):** `emu_safeboot.py --parts a,b,e,n,t,m,s,s2,s3,s4` in one process (main's
  emu_safeboot.py, through ship_gate's own `run()`: the RAM guard, the tracer) against the split step
  (`ship_gate.py --only safeboot --jobs 13 --mem-gb 5`, PASS, 1,328 s): one process 5,876 s, 41 checks, PASS; the split the same 41 lines, every part EQUAL. A second split (each part
  alone, the measuring runs) gave the same lines; the question harness's lines differ only in the work folder's
  path in its PNG name.
- **Negative control B** (the vb2 file with one byte of SAFE MODE's unpatch table flipped, made only for this,
  never flashed, deleted): the split step FAILs at `safeboot-b` (the kernel refuses the table: "the kernel applied
  SAFE MODE (why 3, applied 0)"); one process: 41 checks, 18 FAIL; split: the same 41 lines, the same 18 FAIL, every
  part EQUAL (a, b, e, n, t, m, s, s2, s3, s4). (Once b had failed the step started no new part: a, n, t, m, s4
  were then run alone, each as the step runs it, for the comparison.)
- **Negative control A** (an older build, v0.69.1 440085e4, before the record's move and the dual boot): both FAIL.
  One process stops at the RAM guard's first failure (`CODEGUARD FAIL`, exit 98, in part e: the guard ends the
  process) after 9 checks; the split step FAILs with the RAM guard's message (a part's trap is the step's), and
  each part, a process of its own, reports its own failures and its own guard trap: a and b EQUAL, e's lines begin
  with the one process's two and go on. No part passed in the split; the split shows more failures, never fewer.

## 2026-12-18: the loader's cases and the recall's parts are steps of their own

`loader` ran 17 cases one after another, about 11 hours on the server (the sum below), so it alone set the length of a parallel clearing.
Each case is a step now (`loader-empty` ... `loader-wide`, `ship_gate.py` `LOADER_STEPS`). A case shares nothing with the
others but the reference blocks, which each step makes for itself, and those only as far as the case reads them
(`sharc_loader_step.py --only CASE --own-refs`). `test/test_gate_loader_steps.py` holds the list of steps to the script's
list of cases, so a new case cannot be left out. The recall is six steps (`RECALL_STEPS`), each with the parts it names.

Measured on the server (2026-12-18, build 1d42ad7d, up to eight side by side, other sessions' runs beside them, load 14 to
31 of 50 CPUs), one CPU and at most 2.41 GiB each. All 17 together took 6,148 s; `loader-copy` alone is 6,142 s of it, so it
is the one to split next if the loader must be faster.

| step | s | | step | s | | step | s |
|---|---|---|---|---|---|---|---|
| loader-empty | 3764 | | loader-areas | 2571 | | loader-badhdr | 1348 |
| loader-filtuse | 3759 | | loader-hostile | 2536 | | loader-pick | 978 |
| loader-badsum | 3603 | | loader-wide | 2162 | | loader-stale | 972 |
| loader-rests | 3546 | | loader-switch | 1919 | | loader-restart | 275 |
| loader-moved | 1905 | | loader-insuse | 1846 | | loader-bootbad | 256 |
| loader-patch | 1834 | | recall-ask | 3039 | | recall-live | 2467 |
| recall-bad | 1667 | | recall-new | 1112 | | recall-wide | 1329 |
| recall | 796 | | | | | | |

`scripts/sandbox_crash.sh BUILD.syx --units NAME,...` takes any step of the gate since then, not the crash steps alone.

## 2026-12-19: the final run repeats nothing it already knows

1.1.1's first gate (bb68d02d) took about 8 hours: every step alone, then a final run of about 4 hours of its own. Two
steps made up 3.7 hours of that final run, both repeated although nothing they read had changed:

- **`flexlag`, a feature step with a known failure (10,313 s).** Only passes were kept, so a known failure ran again.
  `ship_gate.cached` now keeps a feature step's failure under its own name (`FAILED_AS`). While every input is
  byte-identical the final run reports that same failure again, as a known issue. It is never reported as a pass, and
  the step runs again when one input differs. A failure of the RAM guard, the code guard or a wild read is never kept
  and always blocks; until now a wild read in a feature step did not block.
- **The unit tests (3,144 s).** They run programs the trace cannot account for (clang, node, sh), so their temporary
  folder stays in the record, which never matches: they run in both. They used two workers;
  `$DNFW_GATE_UNIT_JOBS` sets the number (default 2). It is part of the reuse key.

The controls are in `test/test_gate_known_failure.py`.

## 2026-12-22: `fuzz` needs THIS build's ui800M snapshot (a stale one fails it falsely)

`fuzz` (and every other step that reads `ui800M-v014.snap` from the snapshot folder) starts from a snapshot that booted
the build itself (`scripts/emu_install_snapshot.py` from `boot400M.snap`, saved at 800,000,000 instructions, with the
build's MAIN OS section beside it as `ui800M-v014.snap.section_3_MAIN_OS.bin`). Its RAM holds that build's own state:
our C chunk's RAM blocks (the moving controls' cells, the pages' pointers) are laid out for that build's code. Run
with another build's snapshot, the fuzz fails in our code although nothing is wrong. Measured on the sandbox: the
cfcpu build 838595ed with speed20 49909a91's snapshot FAILS arpnote, seed 3 and seed 7, with exactly the faults an
agent had reported as a crash (`line_at` in csrc/modulation/moving.c, pc 0x46aafa50 read-unmapped and 0x46aafa6a
write-unmapped, and stock's 0x4002f184 reading 0xffffffff); the same build with its own fresh snapshot passes 3/3,
as do speed20 49909a91 and up115 6de6d577 each with their own. So: a hand-made bench run (a `scratch` script calling
`ship_gate.py --only ... fuzz` in a copied snapshot folder) makes the build's snapshot first, for that exact file,
every time the build changes, as `scripts/sandbox_crash.sh` does (or passes `--snap` a folder made for that file).
Before trusting a fuzz failure, check that `ui800M-v014.snap.section_3_MAIN_OS.bin` is byte-identical to the MAIN OS
section exported from the build under test (`scripts/export_sections_for_digikit.py BUILD.syx -o DIR`).

## 2026-12-27: the merge rule's steps come from `scripts/gate_affected.py`

CLAUDE.md rule 1 says a merge to `main` needs "the tests relevant to the change". In the 2.1.0 clearing 13 steps failed,
every one a test a feature had made stale on purpose (mirror after the dn2mk2 import, paralive after the one-voice list,
noexits after the JANK row, flexcore after BARS 16/32 ...), and each was found hours into the release gate. Before a
merge, run:

    python scripts/gate_affected.py main..claude/x --records DIR [DIR ...]

with the newest reuse records at hand (a tree's `out/gate_cache`, or a `gate_parallel.py` run's `records/`, copied from
the sandbox), and run the `ship_gate.py ... --only ...` line it prints, which starts with the preflight steps. Each step
it names says why: `record` (a file of the range is one of the step's own traced inputs; only the step's own record
counts, not the records a gate_parallel copy was made with), `block` (the range changed the step's own lines of
`ship_gate.py`, or a SHARC runner step's own block in `sharc_waverider_m5.py`), `import` (its harness imports a changed
`src/` module), `symbol` / `file` (a firmware change under `csrc/` touches a function, label or #define, or a file, that
its harness names). A file most steps read (`ship_gate.py`, `sharc_waverider_m5.py`, the compiled code, the modules
ship_gate imports) names no step by itself: it is printed with `!!` and its count, as is every firmware folder, file or
symbol that too many harnesses name. `--all` adds the steps that only name a changed file's folder. With no records it
falls back to a static map (each step's scripts from `ship_gate.py`'s text and what they import) and says so.

The firmware is the weak part, and the tool says it: every emulator step reads the build, so a `csrc/` change voids every
emulator pass, and only the names in a harness link a step to the code it checks. Checked on the four commits above, from
the 2.1.0 records and from the static map alike: each names its stale step (mirror by `SOUND_AT`, the kit-sound offset
both mk2.c and emu_mirror.py use; paralive by `csrc/sampler/rec.c`, named by emu_coupled_stocknote.py, which paralive
imports; noexits by `csrc/livectl/jank.c`; flexcore by `csrc/sampler/fmt.c`). The release still needs the full gate: this
is the merge-time check that keeps the failures out of it (`test/test_gate_affected.py`).

## 2026-12-27: `--jobs` in the Wishes profile (the final full run in parallel)

Until now `ship_gate.py --jobs N` ran emulator steps side by side only under `--profile stage1`; the Wishes profile's
full run took its emulator steps one after another, so a step whose pass could not be reused cost its whole time in a
queue. Now `--jobs N` (or `$DNFW_GATE_JOBS`, so `gate_parallel.py`'s final run gets it from the environment) runs them
up to N at once in the Wishes profile too, with stage 1's rules: the brick-risk steps first, side by side, all of them
before the unit tests and blocking; then the unit tests; then the rest, a failed SHARC part starting no new step. The
longest go first and `--mem-gb G` keeps the steps' measured peaks (`gate_times.json`) under G (`run_pool`, the scheduler
`run_parts` had). Each step goes through `cached()` exactly as before: the same commands and reuse key, the RAM guard
(its log is now one file a run, `logs/ramguard_<run>.jsonl`), the wild-read traps (kept by thread). A failure, or a
feature step's known issue, is reported as before; the verdicts go to the gate in its own order once the batch has
ended, so the first failure in that order stops it. Two things guard against steps disturbing each other: steps whose
commands name the same new file or folder under the work folder run one after another in one group (`emu_units`), and
after the batch every file a step's traced processes wrote is compared with what the steps of the other groups wrote
and read (`trace_clashes`): a clash fails the gate and those steps' records are not kept. CLEARED TO FLASH still comes
only from a full run, which `--jobs` does not change (`test/test_gate_emu_jobs.py`).

Measured on the sandbox (build 6d84c1c9 of claude/gatecut, one container of 4 CPUs and 8 GiB, other runs beside it,
`--only` the preflight steps + bootpoison, engine, paravoice, dronehold + tunerec, wishes, wishitems, drivemove,
insmove, insowner, mirror; two copies of the tree with empty reuse caches, so every step ran): one after another the
emulator steps took 263 s (brick 136 + the rest 127), with `--jobs 4 --mem-gb 7` 139 s (58 + 81: the longest step of
each batch, bootpoison and mirror). The 38 verdict lines were the same, in the same order, and all 11 reuse records the
same but their date. Memory: each emulator process 0.17 to 1.30 GiB RSS either way; the container's processes together
1.48 GiB at most one after another, 3.92 GiB with four at once (its cgroup peak, page cache included, 2.0 and 5.6 GiB).

## 2026-12-29: plan C (no step over 30 min): wsguard split, loader-lamplive not

`wsguard` (5,494 s alone, killed at 7,200 s in the 2.1.0 clearing) is now its 15 parts in the Wishes profile too, as the
stage-1 profile runs them (`WSG_PARTS`, `WSG_H_CASES`; `--only wsguard` names every part). On the same build the parts
and the old single step gave the same verdicts; the parts took about 26 min at 8 jobs (the longest, k, about 1,550 s),
the old step about 2 h.

`loader-lamplive` (6,972 s alone, 2026-12-28) was split by units into five steps and the split was dropped: every share
has to settle the release library first, 870 of the whole case's 2,140 blocks, so a share is 1,054 to 1,172 blocks.
Measured beside the guard's parts (8 jobs): `loader-lamplive1` passed in 5,273 s. Five parts cost about 2.7 times the CPU
for a longest step about a quarter shorter, still over 30 min. What would work: one settling, its runner state saved,
and each share started from it (the settling alone is about 2,800 s, so it would be its own step, or the shares would
wait on it). `loader-abi` (1,905 s, one SHARC case whose `--own-refs` makes pick's and pick_settled's references) is not
split either: its parts would need those references shared between steps.
