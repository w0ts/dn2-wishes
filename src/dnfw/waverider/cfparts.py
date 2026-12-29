"""Our lamps' ColdFire parts (2.2.0, POOL22; docs/design/system/cf-lamps-migration.md, cf-pool.md): which of the C link's
sources leave the base for a lamp's kind 3 module (dnfw.waverider.cflamp), and the routines of theirs the base calls.

The User, 2026-12-27: "all our lamps must be using this pool, otherwise it makes no sense". Each Part names a lamp
(tools/dn2lamps.py's packer of it), the C sources its module is built from, and its HOOKS: the routines of those sources
that the rest of the base calls. For each one the base links a trampoline of the same name (cpage: 8 bytes,
`move.l cf_hook+4*id,%a0; jmp (%a0)`), so every caller stays as it was: the arguments and the result pass untouched, and
while the lamp is absent or refused the hook word holds cfmods.c's stub, which answers 0. A routine is a hook only where
0 is a safe answer for the base (the stock page: "not handled", nothing drawn, no record of ours on the page), or where
its Part names the safe answer (`absent`: RIFT's rift_quant answers -1, "not a record of the machine's"); that
trampoline compares its word with the stub first (cmpa.l, beq.s: 6 bytes more) and answers it there.

What stays resident: the state the base or the gate reads (a lamp's `state.c`: the hot frame, the load budget, the READY
page and the checks read it by the C link's symbols), and anything the audio interrupt or the sequencer tick runs
(cf-pool.md 2: never a module hook there).

A module is keyed (cf-pool.md 3): built against this build's C link, all of whose global symbols it may call or read
(waverider_code.json `c_symbols`), with the same defines (cpage.page_defines) and the same generated wr_gen.h
(`c_header`), and no sibling calls (a tail call to the base is a PC-relative branch the move would break).
"""

from __future__ import annotations

import dataclasses
import functools
import json
import pathlib
import tempfile

CSRC = pathlib.Path(__file__).resolve().parents[3] / "csrc"


@dataclasses.dataclass(frozen=True)
class Part:
    lamp: str                                   # the lamp that carries the module (tools/dn2lamps.py)
    sources: tuple[str, ...]                    # its C sources, from csrc/ (each leaves the base's link)
    hooks: tuple[str, ...]                      # its routines the base calls (one hook id, one trampoline each)
    fixed: tuple[tuple[str, str], ...] = ()     # (cflamp's hook name, entry) of the named hooks it takes
    stays: tuple[str, ...] = ()                 # (documentation) what of it stays in the base, and why
    absent: tuple[tuple[str, int], ...] = ()    # (hook, answer) where the stub's 0 is no safe answer: its trampoline
                                                # answers this (-128..127) while the hook word is the stub


PARTS: tuple[Part, ...] = (
    # step 1 (proof): the send FX pages, and CMP3's pages (its module of 2026-12-28, csrc/cmp3/module.c, merged in: a lamp
    # carries one kind 3 entry, lamp.py _cf_part)
    Part("wish-fx", ("cmp3/module.c", "xdly/ui.c", "fdn8/ui.c", "fxswap/fxs.c"),
         ("dlt_poll", "dlt_cell", "dlt_step", "rvt_poll", "rvt_cell", "rvt_step",
          "fxs_poll", "fxs_pop", "fxs_fx_key", "fxs_draw"),
         fixed=(("HOOK_CMP3", "cmp3_mod"),),
         stays=("csrc/xdly/state.c, csrc/fdn8/state.c: dlt_*/rvt_* state (load.c, ready.c, fxp.c and the checks read "
                "it)", "csrc/cmp3/cmp3.c: the record and the hook's door (cmp3_ptr)",
                "csrc/fxswap/core.c: FX 1/3's picks, the frame (fxs_frame), fxs_get / fxs_set / fxs_migrate (lou.c, "
                "lmiss.c, ins.c at a load), the host's pick (wedit.c), the checks' counters")),
    # step 2: RIFT's pages, one module in every RIFT lamp (tools/dn2lamps.py pack_rift, pack_split): the first lamp in
    # brings it, the others find it in (cfmods.c cf_same), so any set of RIFT lamps has its pages
    Part("rift", ("rift/page.c",),
         ("rift_page_draw", "rift_quant", "rift_label", "rift_names_sel", "rift_swap", "rift_wants_redraw"),
         absent=(("rift_quant", -1),),         # (fmt.c smp_quant: -1 "not a record of the machine's"; 0 would write 0)
         stays=("csrc/rift/core.c: the machine's lookup (rift_rp_of, rift_page_of), the wide machines' value texts "
                "(Voyce's, Waverider's: cf_ask) and rift_formats around them, the knobs' steps (rift_steps, rec.c: "
                "every knob item)",)),
    # step 3: PERC's pages as the Machinedrum's screen (md_draw.c). The rest of md_page.c is the MNM machines' pages and
    # the unit texts every page uses (the wishes lamp's, step 5); PERC's names (page.c perc_*) go with page.c's split
    Part("md", ("waverider/md_draw.c",), ("md_page_draw",),
         stays=("csrc/waverider/md_page.c: wg_label, the unit texts (mu_*, stu_*), the MNM pages; md_util.h: the MD "
                "screen's helpers, a copy each",)),
    # step 4: the page keys' overviews, drawn (csrc/inserts/ovw_draw.c: drawing only, no state); without the lamp none
    # opens (ovw_drawn). The rest of inserts/ stays for now: store.c and snd.c keep the inserts saved with the project
    # and the sound (a lamp refused must not lose them), ovw.c routes keys for the meter, the presets and the MIXER too,
    # genies.c serves wish-fx's genies as well, and ins.c's page shares its helpers and state with the insert machinery
    # (it needs a split by function first, as page.c's)
    Part("wish-ins", ("inserts/ovw_draw.c",), ("ovw_paint", "ovw_drawn"),
         stays=("csrc/inserts/ovw.c: when an overview is up, and the keys it routes (ovw_up and the checks' counters)",)),
)


def sources_of(part: Part) -> list[pathlib.Path]:
    return [CSRC / s for s in part.sources]


def moved_sources() -> set[pathlib.Path]:
    """every source that is in a lamp's module, not in the base"""
    return {p for part in PARTS for p in sources_of(part)}


def moved_hooks() -> tuple[str, ...]:
    """every hook routine, in id order (cflamp.HOOK_FIXED + its index)"""
    out = tuple(h for part in PARTS for h in part.hooks)
    if len(set(out)) != len(out):
        raise ValueError("a hook routine named by two parts")
    return out


def hook_id(name: str) -> int:
    from . import cflamp
    return cflamp.HOOK_FIXED + moved_hooks().index(name)


def part(lamp: str) -> Part:
    for p in PARTS:
        if p.lamp == lamp:
            return p
    raise KeyError(lamp)


def tramps_source() -> str:
    """the base's trampolines (cpage links it resident): one routine per hook, each in a section of its own"""
    lines = ["| (2.2.0, POOL22) the base's doors into our lamps' ColdFire modules (dnfw.waverider.cfparts): each routine",
             "| jumps through its hook word (csrc/sampler/cfmods.c cf_hook), the stub's 0 until its lamp is in. Generated.", ""]
    answers = {h: v for p in PARTS for h, v in p.absent}
    for name in moved_hooks():
        lines += [f"        .section .text.{name},\"ax\",@progbits", "        .align  2", f"        .globl  {name}",
                  f"        .type   {name},@function", f"{name}:", f"        move.l  cf_hook+{4 * hook_id(name)},%a0"]
        if name in answers:                     # (its lamp absent: its own answer, not the stub's 0)
            v = answers[name]
            if not -128 <= v <= 127:
                raise ValueError(f"{name}: an absent answer must fit moveq ({v})")
            lines += ["        cmpa.l  #cf_stub,%a0", "        beq.s   1f", "        jmp     (%a0)",
                      f"1:      moveq   #{v},%d0", "        rts"]
        else:
            lines += ["        jmp     (%a0)"]
        lines += [f"        .size   {name},.-{name}", ""]
    return "\n".join(lines)


def base_symbols(spec: dict) -> dict[str, int]:
    """the base's global symbols a keyed module may use (waverider_code.json c_symbols, the C link's both halves)"""
    if "c_symbols" not in spec:
        raise ValueError("this waverider_code.json has no c_symbols: regenerate it (scripts/gen_waverider_code.py)")
    return dict(spec["c_symbols"])


def _hooks(p: Part) -> dict[int, str]:
    from . import cflamp
    out = {getattr(cflamp, n): e for n, e in p.fixed}
    out.update({hook_id(h): h for h in p.hooks})
    return out


CFLAGS = ("-fno-optimize-sibling-calls",)


def part_defines(p: Part, base_defines: dict) -> dict:
    """the base's defines and the part's own (wish-fx: CMP3's tables, dnfw.cmp3.cfmod)"""
    out = dict(base_defines)
    if p.lamp == "wish-fx":
        from ..cmp3 import cfmod
        out.update(cfmod.defines())
    return out


def base_needs(include: pathlib.Path, base_defines: dict) -> set[str]:
    """(cpage.compile_page) every symbol a part's sources use and do not define: the base's link keeps each (its entries),
    so a module never finds a routine of the base gone because only the module called it"""
    from ..patch import cbuild
    need: set[str] = set()
    for p in PARTS:
        need |= cbuild.undefined(sources_of(p), include=[include], defines=part_defines(p, base_defines), cflags=CFLAGS)
    return need


def _defines_as_base(cpage, spec: dict) -> dict:
    """cpage.page_defines() as the base was compiled: under the base's own source date (spec mod_date), which some
    defines carry, whatever date this process would take"""
    import os
    from .. import modversion
    old = os.environ.get(modversion.DATE_ENV)
    os.environ[modversion.DATE_ENV] = spec["mod_date"]
    try:
        return dict(cpage.page_defines())
    finally:
        if old is None:
            del os.environ[modversion.DATE_ENV]
        else:
            os.environ[modversion.DATE_ENV] = old


def build(lamp: str, spec: dict | None = None):
    """the module of LAMP for the base of SPEC (default: this tree's waverider_code.json) -> (cflamp.Module, its link)"""
    from . import cflamp, cpage
    spec = spec or json.loads(cflamp.SPEC.read_text())
    p = part(lamp)
    defines = part_defines(p, _defines_as_base(cpage, spec))
    with tempfile.TemporaryDirectory(prefix="cfpart_") as tmp:
        if "c_header" not in spec:
            raise ValueError("this waverider_code.json has no c_header: regenerate it (scripts/gen_waverider_code.py)")
        (pathlib.Path(tmp) / "wr_gen.h").write_text(spec["c_header"])
        return cflamp.build(sources_of(p), _hooks(p), cflamp.base_key(spec), defines, base_symbols(spec),
                            include=[pathlib.Path(tmp)], cflags=CFLAGS)


CACHE = pathlib.Path(__file__).resolve().parents[3] / "out" / "cfparts"


def _inputs_key(lamp: str, spec_text: str) -> str:
    """what a module is built from, hashed: the spec, this file, cpage, cflamp, every C header and the part's sources"""
    import hashlib
    h = hashlib.sha256(spec_text.encode())
    here = pathlib.Path(__file__).resolve().parent
    files = [here / "cfparts.py", here / "cpage.py", here / "cflamp.py", *sources_of(part(lamp)),
             *sorted(CSRC.rglob("*.h"))]
    for f in files:
        h.update(str(f.relative_to(CSRC.parent)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()[:32]


@functools.lru_cache(maxsize=None)
def _packed(lamp: str, spec_text: str) -> bytes:
    from . import cflamp
    key = _inputs_key(lamp, spec_text)
    hit = CACHE / f"{lamp}-{key}.wcfm"
    if hit.is_file():
        return hit.read_bytes()
    out = cflamp.pack(build(lamp, json.loads(spec_text))[0])
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = hit.with_suffix(f".{__import__('os').getpid()}.tmp")
    tmp.write_bytes(out)
    tmp.replace(hit)                             # (atomic: steps side by side may build the same module)
    return out


def packed(lamp: str, spec: dict | None = None) -> bytes:
    """LAMP's module as its kind 3 entry's data (cflamp.pack), for the base of SPEC (default: this tree's); built once
    for the same inputs (out/cfparts, keyed by what it is built from)"""
    from . import cflamp
    return _packed(lamp, json.dumps(spec) if spec is not None else cflamp.SPEC.read_text())


def _chunk_key(writes: list[tuple[int, bytes]], spec: dict) -> int | None:
    """the CF base key of the content whose runtime writes are WRITES (cflamp.base_key over its two C chunks as they are
    placed), None when it has no C chunk where SPEC says"""
    import zlib
    lay = spec["layout"]
    at = {va: b for va, b in writes}
    key = 0
    for lo, hi in (("c_load", "c_rodata_end"), ("c_cold_load", "c_cold_rodata_end")):
        b = at.get(lay.get(lo))
        if b is None or len(b) < lay[hi] - lay[lo]:
            return None
        key = zlib.crc32(b[:lay[hi] - lay[lo]], key)
    return key or 1


def emu_runtime(writes: list[tuple[int, bytes]], absent: tuple[str, ...] | None = None) -> list[tuple[int, bytes]]:
    """(for the emulator) the RAM writes after power-on with every Wishes lamp's module in, as cfmods.c leaves it: each
    part's module placed one after another from the pool's start (PARTS order: cf_commit's next free byte), the hook table
    (stubs, then the entries), the chain, cf_mods_in, cf_pool_used, cf_mod_at / cf_mod_cend and the key. WRITES: the
    platform loader's (dnfw.mods.platform.runtime); returned with these appended. Placed only when the content is this
    tree's build (its C chunks give this tree's CF base key): another build's modules are refused on the DN2 too
    (W_CF_KEY), so nothing is placed for it. ABSENT: lamps left out (default: env DNFW_EMU_CF_ABSENT, comma separated;
    "all" leaves every one out): the absent-lamp checks"""
    import os
    import struct
    from . import cflamp
    spec = json.loads(cflamp.SPEC.read_text())
    lay = spec.get("layout", {})
    if "cf_chain" not in lay or _chunk_key(writes, spec) != cflamp.base_key(spec):
        return list(writes)
    if absent is None:
        absent = tuple(x for x in os.environ.get("DNFW_EMU_CF_ABSENT", "").split(",") if x)
    parts = [] if "all" in absent else [p for p in PARTS if p.lamp not in absent]
    pool, _n = lay["cf_pool"]
    table: dict[int, int] = {}
    chain: list[tuple[int, int]] = []
    out = list(writes)
    at, places, cends, ids = pool, [], [], []
    for p in parts:
        rec = packed(p.lamp, spec)
        why, m = cflamp.check(rec, cflamp.base_key(spec), cflamp.HOOK_N)
        if why:
            raise ValueError(f"{p.lamp}'s module does not check against this build ({cflamp.WHY_TEXT.get(why, why)})")
        out.append((at, cflamp.placed(m, at)))
        cflamp.take(m, at, table, chain)
        places.append(at)
        cends.append(at + m.const)
        ids.append(cflamp.rec_id(rec))
        at += cflamp.span(m)
    hooks = [table.get(h, lay["cf_stub"]) for h in range(cflamp.HOOK_N)]
    out.append((lay["cf_hook"], struct.pack(f">{len(hooks)}I", *hooks)))
    n_at, id_at, fn_at, _cmax = lay["cf_chain"]
    out.append((n_at, struct.pack(">I", len(chain))))
    if chain:
        out.append((id_at, struct.pack(f">{len(chain)}I", *(i for i, _e in chain))))
        out.append((fn_at, struct.pack(f">{len(chain)}I", *(e for _i, e in chain))))
    mod_at, mod_cend = lay["cf_mods"]
    if places:
        out.append((mod_at, struct.pack(f">{len(places)}I", *places)))
        out.append((mod_cend, struct.pack(f">{len(cends)}I", *cends)))
        if "cf_mod_ids" in lay:               # (cf_same: a lamp carrying a module in already takes it as it is)
            crc_at, len_at = lay["cf_mod_ids"]
            out.append((crc_at, struct.pack(f">{len(ids)}I", *(c for _n, c in ids))))
            out.append((len_at, struct.pack(f">{len(ids)}I", *(n for n, _c in ids))))
    out.append((lay["cf_mods_in"], struct.pack(">I", len(places))))
    out.append((lay["cf_pool_used"], struct.pack(">I", at - pool)))
    out.append((lay["cf_key"], struct.pack(">I", cflamp.base_key(spec))))
    return out


def link_of(lamp: str, spec: dict | None = None):
    """(for the checks) LAMP's module's link (symbols at cflamp.LINK) and where emu_runtime places it -> (link, place)"""
    from . import cflamp
    spec = spec or json.loads(cflamp.SPEC.read_text())
    at = spec["layout"]["cf_pool"][0]
    for p in PARTS:
        m, link = build(p.lamp, spec)
        if p.lamp == lamp:
            return link, at
        at += cflamp.span(m)
    raise KeyError(lamp)
