"""The lamp ABI 1.0's patch sites (docs/design/dsp-load/plugins.md 12.2, "patches named, not addressed").

A unit's patches write the base's dispatch tables: a 48-bit JUMP in a step table, a host's genie table or the RIFT walk's
(a JUMP site: 6 bytes, its address bytes 2, 4, 5), or a machine lookup word (a word site). An ABI lamp names each one by
its site kind and index; lamps.c computes the DM address from this build's site table (LD_SITES: each kind's first
address and entry count) and writes the patches for it. In the lamp the address is the site's LINK, a window no DM
address is in: SITE_LINK + kind << KIND_SHIFT + LINK_STRIDE x index (a JUMP site 8 bytes from the next there, 6 in
the base). A JUMP site's two patches are lamp.wide_patch(link,
target) and its relocation word is the link; a word site's one patch has the link for its address.

An index's meaning is frozen with the ABI: a step table's index is the machine's place in dnfw.md.voice.ALL, a genie
table's its (genie, step) entry, the walk's a type's or a wide slot's, a lookup word's the machine type. lamp_abi.json
records each index a lamp uses with its name (entry_sites).
"""
from __future__ import annotations

import dataclasses

SITE_LINK = 0x40000000
KIND_SHIFT = 16
JUMP, WORD = 6, 4                          # a site's stride in the base: a JUMP's bytes, a word's
LINK_STRIDE = {JUMP: 8, WORD: 4}           # ... and in the link window: a JUMP site's link on a word, so no two sites'
                                           # patches share a word in the lamp (each JUMP two patches: lamp.wide_patch)


@dataclasses.dataclass(frozen=True)
class Kind:
    name: str
    stride: int
    about: str


# APPEND ONLY once 1.0 is released
KINDS = (
    Kind("perc.render", JUMP, "PERC's render step table: index = the machine's place in dnfw.md.voice.ALL"),
    Kind("perc.trig", JUMP, "PERC's trig step table"),
    Kind("perc.host", JUMP, "PERC's host step table"),
    Kind("perc.init", JUMP, "PERC's init step table"),
    Kind("lookup", WORD, "the machine lookup's word of a type (index = the type): LOOKUP_ON sends it to PERC"),
    Kind("mdstub.render", JUMP, "MACHINEDRUM's render stub (index 0)"),
    Kind("mdstub.trig", JUMP, "MACHINEDRUM's trig stub"),
    Kind("mdstub.host", JUMP, "MACHINEDRUM's host stub"),
    Kind("mdstub.init", JUMP, "MACHINEDRUM's init stub"),
    Kind("gtab.inserts", JUMP, "the insert pass's genie table: index = its (genie, step) entry (loader.gtab_order)"),
    Kind("gtab.inspost", JUMP, "the post pass's genie table"),
    Kind("gtab.a2f", JUMP, "the A2 filter pass's genie table"),
    Kind("gtab.f2", JUMP, "FILTER 2's genie table"),
    Kind("gtab.fdn8", JUMP, "FDN8's genie table"),
    Kind("gtab.xdly", JUMP, "XDLY's genie table"),
    Kind("walk", JUMP, "the RIFT walk's genie table: index = the type - 36, then the wide slots"),
    Kind("smp", JUMP, "(1.1) smp.asm's sample voice site (index 0): the sample engines' unit, dnfw.sampler.dt2lamp"),
    Kind("gtab.cmp3", JUMP, "(1.2, Wishes 2.2.0) CMP3's genie table: the master compressor's slot (dnfw.cmp3, cmp3.asm)"),
)
NAMES = tuple(k.name for k in KINDS)


def link(kind: int, index: int) -> int:
    return SITE_LINK + (kind << KIND_SHIFT) + LINK_STRIDE[KINDS[kind].stride] * index


def in_window(a: int) -> bool:
    return SITE_LINK <= a < SITE_LINK + (len(KINDS) << KIND_SHIFT)


def table() -> list[tuple[int, int]]:
    """this build's site table: each kind's (first DM address, entry count), in KINDS order (lamps.c LD_SITES)"""
    from ..md import voice as V
    from . import dsp, loader as LD, mdgenie as MG
    out = []
    te = LD.table_entries()
    for st in ("render", "trig", "host", "init"):
        out.append((LD.l2_dm(te[st][0]), V.N_ALL))
    out.append((dsp.LOOKUP16_DM, 64))
    stubs = LD.md_stubs() if MG.ENABLED and LD._stubs_built() else {}
    for st in ("render", "trig", "host", "init"):
        out.append((LD.l2_dm(stubs[st][0]), 1) if st in stubs else (0, 0))
    for host in ("inserts", "inspost", "a2f", "f2", "fdn8", "xdly"):
        sw, n = LD.gtab_sw(host) if LD.HOSTS[host][1] else (0, 0)
        out.append((LD.l2_dm(sw) if n else 0, n))
    sw, n = LD.rift_gtab_sw() if LD.RIFT_UNITS else (0, 0)
    out.append((LD.l2_dm(sw) if n else 0, n))
    out.append((LD.l2_dm(LD.dt2_site_sw()), 1) if LD.DT2_UNITS and LD.dt2_built() else (0, 0))
    sw, n = LD.gtab_sw("cmp3") if LD.CMP3_UNITS else (0, 0)          # (1.2, 2.2.0) last: the kinds are appended
    out.append((LD.l2_dm(sw) if n else 0, n))
    assert len(out) == len(KINDS)
    return out


def name_of(dm: int, tab: list[tuple[int, int]] | None = None, word: bool = False) -> tuple[int, int]:
    """a base DM address a patch writes (a JUMP's first byte, or a lookup word with WORD) -> (kind, index)"""
    tab = table() if tab is None else tab
    hit = [(k, (dm - a) // KINDS[k].stride) for k, (a, n) in enumerate(tab)
           if n and (KINDS[k].stride == WORD) == word and a <= dm < a + KINDS[k].stride * n
           and (dm - a) % KINDS[k].stride == 0]
    if len(hit) != 1:
        raise ValueError(f"{dm:#x}: no site (or two) has it")
    return hit[0]


def index_names() -> dict[str, dict[int, str]]:
    """each kind's indices and what they name in this build (the meaning lamp_abi.json freezes)"""
    from ..md import voice as V
    from . import loader as LD
    out: dict[str, dict[int, str]] = {}
    for st in ("render", "trig", "host", "init"):
        out[f"perc.{st}"] = {i: M.NAME for i, M in enumerate(V.ALL)}
    for host in ("inserts", "inspost", "a2f", "f2", "fdn8", "xdly", *(("cmp3",) if LD.CMP3_UNITS else ())):
        out[f"gtab.{host}"] = {i: f"{g}.{s}" for i, (g, s) in enumerate(LD.gtab_order(host))}
    return out


def entry_sites(used: dict[str, set[int]] | None = None) -> list[dict]:
    """lamp_abi.json "sites": each kind with its stride and, for USED's indices (kind -> indices the lamps use), their
    names"""
    names = index_names()
    out = []
    for k in KINDS:
        d = {"name": k.name, "stride": k.stride, "about": k.about}
        if used and k.name in used and k.name in names:
            d["index"] = {str(i): names[k.name].get(i, "?") for i in sorted(used[k.name])}
        out.append(d)
    return out
