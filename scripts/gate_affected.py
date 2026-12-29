"""The gate steps a commit range can make stale (2026-12-27, the gate-cut plan, item A).

    python scripts/gate_affected.py main..claude/x [--records DIR ...] [--all]
    python scripts/gate_affected.py 07c7a4ad                 # one commit: against its first parent
    python scripts/gate_affected.py --files scripts/emu_mirror.py csrc/wishes/types.S

The 2.1.0 clearing found 13 stale tests one at a time: a feature changed what the DN2 does on purpose, and the step
that checks it was not run before the merge. This lists, for a range, every step whose test may no longer hold, and a
ship_gate.py --only line that runs exactly those (CLAUDE.md rule 1: the tests relevant to the change).

What decides a step (each line of the output says which):

- record    a file of the range is one of the step's own traced inputs (its reuse record, scripts/gate_cache.py).
            Only the step's OWN record counts: a gate_parallel copy also carries the records it was copied with.
            A file that is an input of most steps (BROAD: ship_gate.py's own imports among them) names no step here;
            it is printed loudly with its count instead.
- block     ship_gate.py lines inside the step's own block (its commands, its body, its later()); or
            sharc_waverider_m5.py lines inside a runner step's own block or step_* function.
- import    the step's harness scripts (named in its block, and the scripts they import) import a src/ module of the
            range directly (for the modules every record holds, because ship_gate itself imports them).
- firmware  a file under csrc/: every emulator step reads the build, so the build alone names every step. The tool
            therefore reads the step's harness text (its block and its scripts): `symbol` when it names a function,
            label or #define the range changed, `file` when it names the changed file (csrc/x/y.c, or its .h/.c
            pair), `area` when it names the changed file's folder (csrc/x/). --all adds the area tier to the
            command line; without it the area steps are listed but not run.

With no records the step's inputs are the static map: the scripts its block names and the scripts they import,
said in the output. Whatever this prints, a release still needs the full gate: this is the merge-time check.
"""

from __future__ import annotations

import argparse
import collections
import dataclasses
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import gate_affected_map as M                                   # noqa: E402

PREFLIGHT = "preflight,code-fresh,rebuild,dsp-identity,hwrules,symbols,coldfire,overbridge"
BROAD_SHARE = 0.5                   # a file in more than this share of the records is BROAD (names no step alone)
OWN_SCRIPT_SHARE = 0.1             # a script in the harness of at most this share of the steps is a step's own text
FIRMWARE_SHARE = 0.15               # a firmware file, symbol or folder named by more than this share: names none alone
IMPORT_SHARE = 0.25                 # a src/ module imported by the harnesses of more than this share: names none alone
SHIP_GATE, M5 = "scripts/ship_gate.py", "scripts/sharc_waverider_m5.py"
GATE_SHARC = "scripts/gate_sharc.py"
GENERATED = ("src/dnfw/mods/waverider_code.json", "src/dnfw/waverider/sharc_code.json")   # the compiled csrc
TIER_ORDER = ("record", "block", "import", "symbol", "file", "area")


def git_try(*args: str) -> str | None:
    """git ARGS' output, None when it fails"""
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def git(*args: str) -> str:
    """git ARGS' output; a failure stops the tool with git's message"""
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def resolve_range(spec: str) -> tuple[str, str]:
    """'A..B' -> (A, B); 'A...B' -> (merge-base, B); one revision C -> (C's first parent, C)"""
    if "..." in spec:
        a, b = spec.split("...", 1)
        return git("merge-base", a or "HEAD", b or "HEAD").strip(), b or "HEAD"
    if ".." in spec:
        a, b = spec.split("..", 1)
        return a or "HEAD", b or "HEAD"
    return spec + "^", spec


def changed_files(base: str, head: str) -> list[str]:
    return [f for f in git("diff", "--name-only", base, head).splitlines() if f]


@dataclasses.dataclass(frozen=True)
class Hunk:
    start: int                      # first line on the head side (for a deletion: the line after it)
    count: int
    context: str                    # git's hunk header (the function it sits in)
    lines: tuple[str, ...]          # the changed lines, without their + / -


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@ ?(.*)$")


def parse_hunks(diff: str) -> list[Hunk]:
    heads: list[tuple[int, int, str]] = []
    bodies: list[list[str]] = []
    for ln in diff.splitlines():
        m = HUNK.match(ln)
        if m:
            heads.append((int(m.group(1)), int(m.group(2) or 1), m.group(3)))
            bodies.append([])
        elif bodies and ln[:1] in "+-" and not ln.startswith(("+++", "---")):
            bodies[-1].append(ln[1:])
    return [Hunk(s, n, c, tuple(b)) for (s, n, c), b in zip(heads, bodies)]


def hunks(base: str, head: str | None, path: str) -> list[Hunk]:
    return parse_hunks(git("diff", "-U0", base, *([head] if head else []), "--", path))


def hunk_lines(h: Hunk) -> range:
    return range(h.start, h.start + max(h.count, 1))


class Tree:
    """the files of the tree at a revision (None: the working tree)"""

    def __init__(self, rev: str | None):
        self.rev = rev
        self._ls: set[str] | None = None
        self._cache: dict[str, str | None] = {}
        self._batch: subprocess.Popen | None = None

    def files(self) -> set[str]:
        if self._ls is None:
            out = git("ls-tree", "-r", "--name-only", self.rev) if self.rev else git("ls-files")
            self._ls = set(out.splitlines())
        return self._ls

    def exists(self, path: str) -> bool:
        return path in self.files()

    def _blob(self, path: str) -> str | None:
        """PATH at REV, through one `git cat-file --batch` for the whole run (a git show each is minutes)"""
        if path not in self.files():
            return None
        if self._batch is None:
            self._batch = subprocess.Popen(["git", "-C", str(ROOT), "cat-file", "--batch"], stdin=subprocess.PIPE,
                                           stdout=subprocess.PIPE)
        pin, pout = self._batch.stdin, self._batch.stdout
        if pin is None or pout is None:
            return None
        pin.write(f"{self.rev}:{path}\n".encode())
        pin.flush()
        head = pout.readline().split()
        if len(head) < 3 or head[1] != b"blob":
            return None
        data = pout.read(int(head[2]) + 1)[:-1]
        return data.decode("utf-8", errors="replace")

    def close(self) -> None:
        if self._batch is not None and self._batch.stdin is not None:
            self._batch.stdin.close()
            self._batch.wait()
            self._batch = None

    def read(self, path: str) -> str | None:
        if path not in self._cache:
            if self.rev:
                self._cache[path] = self._blob(path)
            else:
                f = ROOT / path
                self._cache[path] = f.read_text(encoding="utf-8", errors="replace") if f.is_file() else None
        return self._cache[path]


# ---------------------------------------------------------------------------------------------------------------- records

def slug(name: str) -> str:
    """a record file's name for a step name (gate_cache._cache)"""
    return "".join(c if c.isalnum() else "_" for c in name)


def safe_name(step_id: str) -> str:
    """gate_parallel.safe_name: a step's copy folder"""
    return "".join(c if c.isascii() and (c.isalnum() or c in "-_") else "_" for c in step_id)


def tree_root(inputs: dict) -> str | None:
    """the tree a record was made in: the folder holding scripts/gate_cache.py (every record has it: own_inputs)"""
    return next((k[: -len("/scripts/gate_cache.py")] for k in inputs if k.endswith("/scripts/gate_cache.py")), None)


def rel_inputs(inputs: dict) -> set[str]:
    """a record's inputs inside its tree, as tree paths; @WORK (the gate's work folder: the build) as '@BUILD'"""
    root = tree_root(inputs)
    out = set()
    for k in inputs:
        if k.startswith("@WORK"):
            out.add("@BUILD")
        elif root and k.startswith(root + "/"):
            out.add(k[len(root) + 1:])
    return out


@dataclasses.dataclass
class Records:
    own: dict[str, dict]            # step id -> its own newest record
    sources: list[str]
    notes: list[str]


def _newest(recs: list) -> dict | None:
    recs = [r for r in recs if isinstance(r, dict) and r.get("inputs")]
    return max(recs, key=lambda r: r.get("date", "")) if recs else None


def load_records(dirs: list[pathlib.Path], names: dict[str, str], ids: set[str]) -> Records:
    """DIRS: reuse-record folders. A flat one (a tree's out/gate_cache): each file is a step's, named after the step
    (its record's "step", else the names NAMES maps, else unmapped). A gate_parallel run's records/ (a folder per
    step, named for its id): the step's own record is the one whose name maps to it, else the one with the newest
    entry (a copy carries the records it was copied with, older than its own step's)."""
    by_slug = {slug(n): sid for n, sid in names.items()}
    by_slug.update({slug("SHARC runner: " + ",".join(sid[6:].split("+"))): sid for sid in ids if sid.startswith("sharc:")})
    by_safe = {safe_name(i): i for i in ids}
    own: dict[str, dict] = {}
    notes, unmapped = [], []

    def take(sid, rec):
        if rec and (sid not in own or rec.get("date", "") > own[sid].get("date", "")):
            own[sid] = rec

    def read(f):
        try:
            return json.loads(f.read_text())
        except (OSError, ValueError):
            notes.append(f"unreadable record {f}")
            return []

    for d in dirs:
        if not d.is_dir():
            notes.append(f"no such folder: {d}")
            continue
        for f in sorted(d.glob("*.json")):          # flat
            rec = _newest(read(f))
            sid = (rec or {}).get("step") or by_slug.get(f.stem)
            if sid:
                take(sid, rec)
            elif rec:
                unmapped.append(f.stem)
        for sub in sorted(p for p in d.iterdir() if p.is_dir()):   # a folder per step (gate_parallel)
            sid = by_safe.get(sub.name)
            if sid is None:
                unmapped.append(sub.name + "/")
                continue
            files = {f: _newest(read(f)) for f in sub.glob("*.json")}
            mine = [r for f, r in files.items() if r and (r.get("step") == sid or by_slug.get(f.stem) == sid)]
            take(sid, _newest(mine) or _newest([r for r in files.values() if r]))
    if unmapped:
        notes.append(f"{len(unmapped)} records name no step of this revision: {', '.join(sorted(unmapped)[:8])}"
                     + (" ..." if len(unmapped) > 8 else ""))
    return Records(own, [str(d) for d in dirs], notes)


# ---------------------------------------------------------------------------------------------------------------- the map

@dataclasses.dataclass
class StepMap:
    ids: list[str]
    blocks: list[tuple[int, int, list[str]]]
    emu_rows: dict[int, str]
    parts: dict[str, list[str]]
    harness: dict[str, set[str]]    # step -> its scripts (static closure, plus a record's own scripts)
    modules: dict[str, set[str]]    # step -> the src/ modules its scripts import
    text: dict[str, str]            # step -> its block and its scripts' text


def build_map(tree: Tree, records: Records | None, broad: set[str]) -> StepMap:
    sg = tree.read(SHIP_GATE) or ""
    m5 = tree.read(M5) or ""
    gs = tree.read(GATE_SHARC) or ""
    blocks, emu_rows = M.ship_gate_blocks(sg)
    parts = M.sharc_parts(gs, m5) if gs and m5 else {}
    ids = list(dict.fromkeys(M.emu_ids(sg) + ["unit"] + list(parts)))
    lines = sg.splitlines()
    block_text: dict[str, list[str]] = collections.defaultdict(list)
    for s, e, sids in blocks:
        for sid in sids:
            block_text[sid].append("\n".join(lines[s - 1:e]))
    harness, modules, text = {}, {}, {}
    memo: dict = {}
    for sid in ids:
        start = M.block_scripts("\n".join(block_text.get(sid, [])))
        if sid.startswith("sharc:"):
            start.append(M5)
        rec = records.own.get(sid) if records else None
        if rec:                                 # the record's own scripts (not the broad ones)
            start += [p for p in rel_inputs(rec["inputs"]) if p.startswith("scripts/") and p.endswith(".py")
                      and p not in broad]
        scripts, mods = M.harness_closure(start, tree.read, tree.exists, memo)
        scripts.discard(SHIP_GATE)
        harness[sid], modules[sid] = scripts, mods
    # a step's own text: its block and the scripts of its harness that few steps share (a script in the harness of many
    # steps, emulib's machine among them, names half the firmware: it would name every step)
    share = collections.Counter(f for scripts in harness.values() for f in scripts)
    for sid in ids:
        own = sorted(f for f in harness[sid] - {M5} if share[f] <= OWN_SCRIPT_SHARE * len(ids))
        text[sid] = "\n".join(block_text.get(sid, []) + [tree.read(f) or "" for f in own])
    return StepMap(ids, blocks, emu_rows, parts, harness, modules, text)


# ---------------------------------------------------------------------------------------------------------------- tiers

def ship_gate_hits(hs: list[Hunk], smap: StepMap) -> tuple[dict[str, set[str]], int]:
    """ship_gate.py's hunks -> ({step: {'block'}}, how many changed lines lie outside every step's block)"""
    hit: dict[str, set[str]] = collections.defaultdict(set)
    shared = 0
    for h in hs:
        for ln in hunk_lines(h):
            if ln in smap.emu_rows:
                hit[smap.emu_rows[ln]].add("block")
                continue
            sids = next((b for s, e, b in smap.blocks if s <= ln <= e), None)
            if sids:
                for sid in sids:
                    hit[sid].add("block")
            else:
                shared += 1
    return hit, shared


def m5_hits(hs: list[Hunk], base_src: str, head_src: str, smap: StepMap) -> tuple[dict[str, set[str]], int]:
    """sharc_waverider_m5.py's hunks -> ({gate step: {'block'}}, changed lines in the runner's shared core)"""
    blocks = M.m5_blocks(head_src)
    names: set[str] = set()
    shared = 0
    default_line = next((k + 1 for k, ln in enumerate(head_src.splitlines()) if 'add_argument("--steps", default=' in ln),
                        None)
    for h in hs:
        for ln in hunk_lines(h):
            if ln == default_line:              # the step list: the steps added or taken away
                names |= set(M.runner_default(head_src)) ^ set(M.runner_default(base_src))
                continue
            got = [b for s, e, b in blocks if s <= ln <= e]
            if got:
                for b in got:
                    names |= b
            else:
                shared += 1
    hit: dict[str, set[str]] = collections.defaultdict(set)
    for sid, steps in smap.parts.items():
        if names & set(steps):
            hit[sid].add("block")
    return hit, shared


def firmware_hits(files: list[str], base: str | None, head: str | None,
                  smap: StepMap) -> tuple[dict[str, dict[str, set]], list[str]]:
    """({step: {tier: {what}}}, loud lines) for the csrc/ files of the range. A file, symbol or folder that the text of
    more than FIRMWARE_SHARE of the steps names, names none of them (it is loud instead)"""
    found: dict[tuple[str, str], set[str]] = collections.defaultdict(set)    # (tier, what) -> steps
    for f in (x for x in files if x.startswith("csrc/")):
        syms: set[str] = set()
        if base is not None:
            hs = hunks(base, head, f)
            syms = M.changed_symbols(f, [h.context for h in hs], [ln for h in hs for ln in h.lines])
        stem, dot, ext = f.rpartition(".")
        pair = {f} | ({f"{stem}.h", f"{stem}.c"} if dot and ext in ("c", "h") else set())
        folder = f.rsplit("/", 1)[0] + "/"
        sym_rx = re.compile(r"\b(" + "|".join(map(re.escape, sorted(syms))) + r")\b") if syms else None
        for sid, text in smap.text.items():
            for sym in (set(sym_rx.findall(text)) if sym_rx else ()):
                found[("symbol", f"{f} {sym}")].add(sid)
            if any(p in text for p in pair):
                found[("file", f)].add(sid)
            elif folder in text:
                found[("area", folder)].add(sid)
    out: dict[str, dict[str, set]] = collections.defaultdict(lambda: collections.defaultdict(set))
    loud = []
    limit = FIRMWARE_SHARE * max(1, len(smap.ids))
    for (tier, what), sids in sorted(found.items()):
        if len(sids) > limit:
            loud.append(f"{what} ({tier}) is named by the harness of {len(sids)} steps: it names none alone")
            continue
        for sid in sids:
            out[sid][tier].add(what)
    return out, loud


@dataclasses.dataclass
class Result:
    steps: dict[str, dict[str, set]]                # step -> tier -> what
    loud: list[str]
    notes: list[str]


def affected(files: list[str], base: str | None, head: str | None, records: Records | None,
             tree: Tree | None = None) -> Result:
    tree = tree or Tree(head)
    loud, notes = [], list(records.notes if records else [])
    reads: dict[str, set[str]] = collections.defaultdict(set)   # tree path -> steps whose own record has it
    for sid, rec in (records.own.items() if records else ()):
        for p in rel_inputs(rec["inputs"]):
            reads[p].add(sid)
    n_rec = len(records.own) if records else 0
    broad = {p for p, s in reads.items() if n_rec and len(s) > BROAD_SHARE * n_rec}
    broad |= {SHIP_GATE, M5, "scripts/gate_cache.py", "scripts/gate_trace/sitecustomize.py", *GENERATED}
    smap = build_map(tree, records, broad)
    out: dict[str, dict[str, set]] = collections.defaultdict(lambda: collections.defaultdict(set))
    n_ids = max(1, len(smap.ids))
    imported = collections.Counter(m for mods in smap.modules.values() for m in mods)
    in_harness = collections.Counter(f for scripts in smap.harness.values() for f in scripts)
    for f in files:
        if f in reads and f not in broad:
            for sid in reads[f]:
                out[sid]["record"].add(f)
        if f in broad and f not in (SHIP_GATE, M5):
            n = len(reads.get(f, ()))
            loud.append(f"{f} is an input of {n} of {n_rec} steps' records" if n_rec else
                        f"{f} is an input of nearly every step")
        if f.startswith("src/") and f.endswith(".py"):
            if imported[f] > IMPORT_SHARE * n_ids:
                loud.append(f"{f} is imported by the harness of {imported[f]} of {n_ids} steps: it names none alone")
            else:
                for sid, mods in smap.modules.items():
                    if f in mods:
                        out[sid]["import"].add(f)
        if not records and f.startswith("scripts/") and f not in (SHIP_GATE, M5):
            if in_harness[f] > BROAD_SHARE * n_ids:     # the static map: the step's scripts
                loud.append(f"{f} is in the harness of {in_harness[f]} of {n_ids} steps (static map)")
            else:
                for sid, scripts in smap.harness.items():
                    if f in scripts:
                        out[sid]["record"].add(f + " (static map)")
    if records is None:
        notes.append("no reuse records: the static map (the scripts each step's block names, and what they import); "
                     "it knows no file a step opens at run time")
    tests = set(re.findall(r'"(test/[\w/]+\.py)"', tree.read(SHIP_GATE) or ""))
    for f in files:
        if f in tests:
            out["unit"]["record"].add(f)
    if base is not None and SHIP_GATE in files:
        hit, shared = ship_gate_hits(hunks(base, head, SHIP_GATE), smap)
        for sid in hit:
            out[sid]["block"].add(SHIP_GATE)
        n = len(reads.get(SHIP_GATE, ())) or sum(1 for i in smap.ids if not i.startswith("sharc:"))
        loud.append(f"{SHIP_GATE} CHANGED: an input of {n} steps, every one of their passes is void; its changes lie "
                    f"in the blocks of {len(hit)} steps" + (f", and {shared} changed lines are shared code (every step "
                                                            "reads them: only the full gate checks them)" if shared else ""))
    if base is not None and M5 in files:
        hit, shared = m5_hits(hunks(base, head, M5), git_try("show", f"{base}:{M5}") or "",
                              tree.read(M5) or "", smap)
        for sid in hit:
            out[sid]["block"].add(M5)
        loud.append(f"{M5} CHANGED: an input of all {len(smap.parts)} SHARC runner steps, every one of their passes "
                    f"is void; its changes lie in {len(hit)} runner steps' own code"
                    + (f", and {shared} changed lines are the runner's shared core" if shared else ""))
    fw = [f for f in files if f.startswith("csrc/")]
    if fw:
        fw_hits, fw_loud = firmware_hits(files, base, head, smap)
        for sid, tiers in fw_hits.items():
            for t, what in tiers.items():
                out[sid][t] |= what
        loud.append(f"FIRMWARE CHANGED ({len(fw)} files under csrc/): the build differs, so every emulator step's pass is "
                    "void; the steps below are those whose harness names what changed (symbol / file / area)")
        loud += [f"  {x}" for x in fw_loud]
    known = set(smap.ids)
    for sid in [s for s in out if s not in known]:
        notes.append(f"step {sid} (in a record) is not a step of {head or 'the working tree'}: left out")
        del out[sid]
    return Result({k: dict(v) for k, v in out.items() if v}, loud, notes)


def chosen(res: Result, area: bool) -> list[str]:
    tiers = set(TIER_ORDER) - (set() if area else {"area"})
    return [s for s, t in res.steps.items() if set(t) & tiers]


def report(res: Result, order: list[str], area: bool) -> str:
    rank = {s: k for k, s in enumerate(order)}
    lines = [f"!! {x}" for x in res.loud] + [f"   ({x})" for x in res.notes]
    pick = sorted(chosen(res, area), key=lambda s: rank.get(s, len(rank)))
    lines.append(f"\nsteps to run ({len(pick)}):")
    for s in pick:
        t = res.steps[s]
        why = "; ".join(f"{k}: {', '.join(sorted(t[k])[:3])}" + (" ..." if len(t[k]) > 3 else "")
                        for k in TIER_ORDER if k in t)
        lines.append(f"  {s:24s} {why}")
    rest = sorted((s for s in res.steps if s not in pick), key=lambda s: rank.get(s, len(rank)))
    if rest:
        lines.append(f"\nnamed by their folder only (area; --all runs them too) ({len(rest)}): {', '.join(rest)}")
    lines.append("\ncommand:\n  DT2_SECTIONS=../sec112 python scripts/ship_gate.py ../Digitone_II_OS1.12.syx BUILD.syx "
                 f"--only {PREFLIGHT}" + "".join("," + s for s in pick))
    return "\n".join(lines)


def default_records() -> list[pathlib.Path]:
    d = ROOT / "out" / "gate_cache"
    return [d] if d.is_dir() and any(d.glob("*.json")) else []


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("range", nargs="?", help="A..B, A...B, or one commit (against its first parent)")
    p.add_argument("--files", nargs="+", help="these tree paths instead of a range (the working tree's map)")
    p.add_argument("--records", type=pathlib.Path, action="extend", nargs="+", default=None,
                   help="a reuse-record folder: a tree's out/gate_cache, or a gate_parallel run's records/ "
                        "(repeatable; default: this tree's out/gate_cache)")
    p.add_argument("--no-records", action="store_true", help="the static map only")
    p.add_argument("--all", action="store_true", help="run the area tier too")
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if bool(a.range) == bool(a.files):
        p.error("give a range or --files")
    base: str | None = None
    head: str | None = None
    if a.range:
        base, head = resolve_range(a.range)
        files = changed_files(base, head)
    else:
        files = list(a.files)
    tree = Tree(head)
    sg = tree.read(SHIP_GATE) or ""
    parts = M.sharc_parts(tree.read(GATE_SHARC) or "", tree.read(M5) or "")
    ids = set(M.emu_ids(sg)) | set(parts) | {"unit"}
    dirs = [] if a.no_records else (a.records if a.records is not None else default_records())
    records = load_records(dirs, M.ship_gate_names(sg), ids) if dirs else None
    if records is not None and not records.own:
        records.notes.append("the record folders hold no record of a step: the static map instead")
        records = None
    res = affected(files, base, head, records, tree)
    tree.close()
    if a.json:
        print(json.dumps({"steps": {s: {k: sorted(v) for k, v in t.items()} for s, t in res.steps.items()},
                          "run": chosen(res, a.all), "loud": res.loud, "notes": res.notes}, indent=1))
        return 0
    src = f"{len(records.own)} steps' own records from {', '.join(records.sources)}" if records else "the static map"
    print(f"gate_affected: {a.range or 'files'}: {len(files)} files; {src}")
    order = list(dict.fromkeys(M.emu_ids(sg) + ["unit"] + list(parts)))
    print(report(res, order, a.all))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
