"""The lamp ABI from 1.0 on (docs/design/dsp-load/plugins.md 12): lamp_abi.json's 1.x entries and their checks.

A 1.x entry holds no base key. It holds what a lamp of that ABI may use of the base, every list append-only:
  imports       ABI_IMPORTS (dnfw.waverider.imports): name, kind (code / block), what it is, in index order
  blocks        each block's fields lamps use: [offset, how] ("w" a word by its address, "p" a pointer the unit loads:
                the words from there as the base lays them out); a stock block (imports.STOCK_BLOCKS) lists none:
                stock 1.12 lays it out
                a block's "kept" (2026-12-25): [offset, how, why], fields an earlier entry of the major has and this tree's
                units no longer use; the base still lays them out, for the lamps built with them. WHY says what holds that
  pool          PERC's constant pool words lamps read (DM(k, I6)): [k, value], pinned by dnfw.perc.cpool
  sites         the patch sites a lamp names (dnfw.waverider.sites): name, stride, what it is
  dsp_services  the DSP service table's names (as 0.x's)
  formats       the file's limits and versions
  contract      the registers' rules a unit keeps (its text and the text's sha256)
Rules (`problems`): within a major, each entry extends the one before (an import, a field, a pool word, a site appended:
minor + 1), or a format's limit in GROW_FORMATS raised (1.2: reloc_max 1,024 -> 4,096; a lamp within the old limit is within
the new one, and a base of the old minor never takes a lamp of the new one: lamps.c's exact-ABI rule); a change or a removal
is a major. The tree's lists must be the last entry's: a tree that uses something the
last entry lacks needs a new entry; a tree that lost an entry's import, field or pool word changed the ABI, but for a field the
entry keeps, with its reason.
"""
from __future__ import annotations

import hashlib

CONTRACT = """\
A unit's step is entered with the registers its host gives it and leaves through the host's way back:
- PERC's steps (init, trig, render, host): PERC saved R0-R15, I0-I5, I12, M0-M4 and I6 before the step; the step ends by
  a JUMP to its step end (imports wr_pk_md_<step>_end). I6 points into PERC's constant pool (DM(k, I6), k -56..55;
  lamp_abi.json pool), I3 to the voice's state, M5 = 0, M6 = 1, M7 = -1, M13 = 0, M14 = 1, M15 = -1, every L register 0.
- PERC's helpers (wr_pk_sub_*), the post inserts' (wr_ip_sub_*) and the DSP services (wr_in_abi_*) are leaf calls: the
  caller sets I12 to its return address - 1; each keeps its own registers' list (dnfw.perc.outline, inserts.design).
- The RIFT walk's genies return through the walk's RET word (imports walk +0x8); the hosts' genies (inserts, post, a2f,
  FILTER 2, FDN8, XDLY) return with JUMP (M14, I12) unless their host names another way (wr_f2_gnone, stock's entries).
- A unit writes no base word but the fields lamp_abi.json lists, its own areas and its voice's state.
"""


def contract_entry() -> dict:
    return {"text": CONTRACT, "sha256": hashlib.sha256(CONTRACT.encode("utf-8")).hexdigest()}


def formats() -> dict:
    from . import imports as IM, loader as LD, reloc
    return {"lamp_header": 2, "unit_entry": [2, 3], "reloc_max": reloc.RELOC_MAX, "max_patches": LD.MAX_PATCHES,
            "max_units": LD.MAX_UNITS, "imports_max_per_unit": IMPORTS_MAX, "idx_shift": IM.IDX_SHIFT,
            "code_link": IM.CODE_LINK, "data_link": IM.DATA_LINK, "data_shift": IM.DATA_SHIFT}


IMPORTS_MAX = 1024                          # a unit's import words at most (lamps.c LD_IMPORTS_MAX)
# (lamp ABI 1.2, the User 2026-12-27) the formats' limits a minor may raise, never lower: every lamp of the minor before still fits
GROW_FORMATS = ("reloc_max",)


def formats_problems(a: dict, b: dict) -> list[str]:
    """why entry B's formats (the later, same major) do not extend A's: every format the same, but a GROW_FORMATS limit,
    which may only rise"""
    fa, fb = a["formats"], b["formats"]
    if set(fa) != set(fb) or any(fa[k] != fb[k] for k in fa if k not in GROW_FORMATS):
        return [f"{b['version']} changes the formats: a new major"]
    return [f"{b['version']} lowers the format limit {k} ({fa[k]} -> {fb[k]}): a new major"
            for k in GROW_FORMATS if k in fa and int(fb[k]) < int(fa[k])]


def tree_lists() -> dict:
    """what this tree's lamps use, as a 1.x entry lists it (no version, no why)"""
    from ..inserts import design as D
    from . import imports as IM
    used = IM.used_fields()
    blocks = {}
    for b in IM.BLOCKS:
        f = used.get(b.name, {})
        fields = [] if b.name in IM.STOCK_BLOCKS else sorted([off, how] for off, how in f)
        blocks[b.name] = {"fields": fields}
    imports = [{"name": x.name, "kind": "block" if IM.is_block(i) else "code", "about": x.about} for i, x in enumerate(IM.IMPORTS)]
    from . import sites as ST
    return {"imports": imports, "blocks": blocks, "pool": sorted([k, v] for k, v in IM.pool_reads().items()),
            "sites": ST.entry_sites(), "dsp_services": list(D.ABI_DSP), "formats": formats(),
            "contract": contract_entry()}


def _major_minor(v: str) -> tuple[int, int]:
    a, b = (int(x) for x in str(v).split("."))
    return a, b


def _fields(e: dict) -> dict[str, set[tuple[int, str]]]:
    return {n: {(int(o), h) for o, h in b["fields"]} for n, b in e.get("blocks", {}).items()}


def _kept(e: dict) -> dict[str, set[tuple[int, str]]]:
    return {n: {(int(o), h) for o, h, _why in b.get("kept", [])} for n, b in e.get("blocks", {}).items()}


def kept_problems(e: dict) -> list[str]:
    """entry E's kept fields: each one of its fields, inside its block, with a reason"""
    from . import imports as IM
    size, fields, bad = {b.name: b.extent for b in IM.BLOCKS}, _fields(e), []
    for n, b in e.get("blocks", {}).items():
        for off, how, why in b.get("kept", []):
            if (int(off), how) not in fields[n]:
                bad.append(f"{e['version']} keeps block {n}'s ({off}, {how}), which is not one of its fields")
            if not 0 <= int(off) < size.get(n, 0):
                bad.append(f"{e['version']} keeps block {n}'s ({off}, {how}), outside the block")
            if not str(why).strip():
                bad.append(f"{e['version']} keeps block {n}'s ({off}, {how}) without a reason")
    return bad


def extends(a: dict, b: dict) -> list[str]:
    """why entry B (the later, same major) does not extend A"""
    bad = []
    na, nb = [(x["name"], x["kind"]) for x in a["imports"]], [(x["name"], x["kind"]) for x in b["imports"]]
    if nb[:len(na)] != na:
        bad.append(f"{b['version']}'s imports do not begin with {a['version']}'s")
    fa, fb = _fields(a), _fields(b)
    for n, f in fa.items():
        if not f <= fb.get(n, set()):
            bad.append(f"{b['version']} drops block {n}'s fields {sorted(f - fb.get(n, set()))[:4]}")
    pa, pb = {int(k): int(v) for k, v in a["pool"]}, {int(k): int(v) for k, v in b["pool"]}
    if any(pb.get(k) != v for k, v in pa.items()):
        bad.append(f"{b['version']} changes a pool word {a['version']} has")
    sa, sb = [x["name"] for x in a["sites"]], [x["name"] for x in b["sites"]]
    if sb[:len(sa)] != sa:
        bad.append(f"{b['version']}'s sites do not begin with {a['version']}'s")
    if b["dsp_services"][:len(a["dsp_services"])] != a["dsp_services"]:
        bad.append(f"{b['version']}'s DSP services do not extend {a['version']}'s")
    if a["contract"]["sha256"] != b["contract"]["sha256"]:
        bad.append(f"{b['version']} changes the contract: a new major")
    return bad + formats_problems(a, b)


def problems(versions: list[dict], tree: dict | None = None, pool_words: list[int] | None = None) -> list[str]:
    """the abi step from 1.0 on: the 1.x entries in order, each extending the one before in its major; TREE (tree_lists())
    equal to the last entry's lists; POOL_WORDS (the base's pool, dnfw.perc.cpool) holding every word the last entry pins"""
    ones = [e for e in versions if _major_minor(e["version"])[0] >= 1]
    bad = []
    for a, b in zip(ones, ones[1:]):
        if _major_minor(b["version"])[0] == _major_minor(a["version"])[0]:
            bad += extends(a, b)
    if not ones:
        return ["no 1.x entry"]
    last = ones[-1]
    bad += kept_problems(last)
    if tree is not None:
        if [(x["name"], x["kind"]) for x in tree["imports"]] != [(x["name"], x["kind"]) for x in last["imports"]]:
            bad.append(f"the tree's imports are not {last['version']}'s: append an entry (a new import is a minor, a "
                       "changed or removed one a major)")
        ft, fl, fk = _fields(tree), _fields(last), _kept(last)
        for n, f in ft.items():
            if f - fl.get(n, set()):
                bad.append(f"block {n}: the tree's units use fields {sorted(f - fl.get(n, set()))[:6]} {last['version']} "
                           "lacks: a new field is a minor; a moved one a major")
        for n, f in fl.items():
            lost = f - ft.get(n, set()) - fk.get(n, set())
            if lost:
                bad.append(f"block {n}: {last['version']}'s fields {sorted(lost)[:6]} no longer used by "
                           "the tree's units: a field that moved breaks every lamp of the ABI (one the base still lays out: "
                           "scripts/abi_entry.py --keep)")
        pt, pl = {int(k): int(v) for k, v in tree["pool"]}, {int(k): int(v) for k, v in last["pool"]}
        if any(pl.get(k) != v for k, v in pt.items()):
            bad.append(f"the units read pool words {last['version']} does not pin")
        if [x["name"] for x in tree["sites"]] != [x["name"] for x in last["sites"]]:
            bad.append(f"the tree's sites are not {last['version']}'s")
        for key in ("dsp_services", "formats", "contract"):
            if tree[key] != last[key]:
                bad.append(f"the tree's {key} are not {last['version']}'s")
    if pool_words is not None:
        for k, v in last["pool"]:
            if pool_words[int(k) + len(pool_words) // 2] != int(v):
                bad.append(f"PERC's pool word {k} is {pool_words[int(k) + len(pool_words) // 2]:#x}, "
                           f"{last['version']} pins {int(v):#x}")
    return bad


def entry(version: str, why: str, before: dict | None = None, keep: dict[tuple[str, int, str], str] | None = None,
          tree: dict | None = None) -> dict:
    """the tree's lists as entry VERSION. BEFORE: the entry it extends; its fields the tree no longer uses must each be in KEEP
    (block, offset, how) -> why the base still lays it out, and stay listed; one that is not raises ValueError"""
    lists, keep = tree_lists() if tree is None else tree, dict(keep or {})
    ft = _fields(lists)
    lost = {(n, *f) for n, fs in _fields(before or {}).items() for f in fs - ft.get(n, set())}
    if lost != set(keep):
        raise ValueError(f"fields of {(before or {}).get('version')} this tree no longer uses: {sorted(lost)}; kept with a reason: "
                         f"{sorted(keep)}")
    blocks = {n: {**b, "fields": sorted([list(x) for x in b["fields"]] + [[o, h] for m, o, h in keep if m == n]),
                  **({"kept": sorted([o, h, why] for (m, o, h), why in keep.items() if m == n)} if any(m == n for m, _o, _h in keep) else {})}
              for n, b in lists["blocks"].items()}
    return {"version": version, "why": why, **lists, "blocks": blocks}
