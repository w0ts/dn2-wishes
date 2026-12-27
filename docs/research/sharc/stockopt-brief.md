# Stock machines on the DSP: the common brief for the three agents (2026-12-25)

The User asked for faster stock DN2 machines (FM TONE, WAVETONE, FM DRUM, SWARMER) on the SHARC. Every change is an
optimisation only: the output is equal to stock's, word for word, in every case (CLAUDE.md, "Elektron's own DSP code":
`stockout` bit-identical). A saving that cannot be equal to stock is dropped and reported, never approximated.

## Read first
- `docs/research/sharc/stock-machines.md` (the map, costs per function, the savings list; section 11: one oscillator
  without feedback computes two consecutive samples of itself at once, so most savings need no second voice).
- `scripts/prof_stock_machines.py` (the profiler; the two runner corrections, now G21 and G22 in `scripts/sharc_dn2_fixups.py`, G23 the tuning: the 16-bit Type 4b
  step in SIMD is 2, the long-word Type 3a post-modify is 4; master tuning 4400 at frame byte 0xa58). Without them FM
  TONE is silent and WAVETONE is noise in the runner, and a proof means nothing.
- `src/dnfw/voicechain/match.py`, `pairs.py` (the voice chain already pairs voices: reuse, never a second pairing).
- The snapshot `out/waverider/m2_init_75fdd2cdcbab_g17_on_G14s_G20.snap` is already copied into each worktree.

## Who does what (each in its own worktree, branch from claude/stock-map ae20deaa)
- **A, FM TONE** (`worktrees/so-fmtone`, `claude/so-fmtone`): saving 1 (the mix loop: each sample stored four times,
  three never read) and saving 3 (the operators: two samples at once where there is no self-feedback, two voices at
  once only for the self-feedback operators). **A also owns the shared parts, and does them FIRST:**
  (2026-12-25, later: both are on by default now, for 2.1.)
  1. the two runner corrections and the tuning as named, opt-in runner fixups beside G20 (`DNFW_FIXUPS_ON`), off by
     default. Making them default is the User's decision (new snapshots + rerunning the SHARC steps): do not.
  2. the build switch `DN2_STOCKOPT` (off: the build is byte-identical to today's; each saving its own name inside it,
     e.g. `DN2_STOCKOPT=fmtone-mix,swarm-osc`).
  3. one proof tool, `scripts/stockopt_proof.py`: stock vs optimised in the runner, every output word compared, many
     cases (16 voices; note on and off mid-block; each parameter at its ends and middle; the machines' modes; more than
     one block), plus instructions per block before and after; a control run that must differ (a deliberately broken
     variant) so a pass is known to mean something.
  Merge these three into `claude/stock-map` (no-ff, after their own tests pass) and message B and C at once.
- **B, SWARMER** (`worktrees/so-swarm`, `claude/so-swarm`): saving 2 (the six swarm oscillators: two samples at once
  per section 11, or as pairs where that is not possible).
- **C, WAVETONE + FM DRUM** (`worktrees/so-wave`, `claude/so-wave`): saving 4 (WAVETONE's oscillators) then saving 5
  (FM DRUM's wave folder).
- Until A's shared parts are on `claude/stock-map`, B and C read and design from the code and write their loops, but
  edit no shared file. Then merge `claude/stock-map` into their branch and prove.

## Talking to one another
- The coordinating session (main) sends each agent the others' ids. Use SendMessage to them directly for: a shared
  file you need changed (its owner changes it), a technique or trap the others can use, a merge into claude/stock-map.
- Message the main session only for: A's shared parts merged, a blocker or a decision for the User, your final report.
  No progress chatter. Short messages.

## Merging
- A saving that is proven merges into `claude/stock-map` (no-ff) with its proof's output summarised in the commit.
  Merge `claude/stock-map` into your branch first; never rewrite it. Never merge to main or touch `claude/release-2.0`:
  the main session takes it to main with the User.
- Relevant steps only, never a full gate: the proof tool, `stockout` with the switches off and on, the unit tests of
  the files you touch, and a build with `DN2_STOCKOPT` off that must be byte-identical to today's.
- Ask the main session before editing `scripts/ship_gate.py`, `scripts/sharc_memmap.py`,
  `scripts/emu_waverider_menu.py` or `scripts/gate_times.json` (an edit there voids gate passes).

## Machines
- No DN2, no flash, no push.
- Heavy runs go on the farm, in your own folder `~/worktrees/dn2-wishes-so-<a|b|c>/`. Before each launch, look
  (`uptime; free -g`); three agents share it: at most 8 CPUs and 12 GB each, every run under
  `systemd-run --user --scope -p MemoryMax=<2 x measured peak>G nice -n 19`, threads set explicitly
  (OMP/OPENBLAS/MKL/NUMBA = 1 per worker), logs to files (an SSH drop kills a foreground run). Check again a minute in.
- The Mac: light runs only, `nice -n 19`, after `uptime` and `memory_pressure`.
- Python: `.venv/bin/python -B` (the repo's own); pytest:
  `PYTHONDONTWRITEBYTECODE=1 uvx --quiet --with numpy pytest -q -p no:cacheprovider ...`. Never run uv/pip in the repo,
  never touch .venv.
- Git: commit named files only (never `git add -A`), single-line commands, no bare `git stash`, never set `user.*`.
  Commit messages end with `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Before any run of hours
Write one short paragraph (to yourself, and in your final report): what it answers, how long and why, the faster method
considered. Measure on one case before all cases. Collect all failures in one pass.

## Final report (to the main session, short)
Per saving: instructions per block saved for 16 voices (measured), the proof's cases and result, the commit on
`claude/stock-map`, what was dropped and why. Then the cleanup: remove your farm folder, scratch and any container;
keep your worktree and branch.
