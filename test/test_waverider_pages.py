"""Our machines' own SYN pages (Waverider's M7/M8 mechanism; PERC's since v0.11): the
committed code spec, the hooks it installs, and PERC's names."""

from __future__ import annotations

import json
import pathlib
import struct

from dnfw.waverider import coldfire as CF
from dnfw.perc import machines as PM
from dnfw.waverider import pages

SPEC = json.loads((pathlib.Path(__file__).parents[1] / "src/dnfw/mods/waverider_code.json").read_text())
CHUNK = bytes.fromhex(SPEC["chunk"]["code"])


def edit(va: int) -> bytes:
    (e,) = [e for e in SPEC["edits"] if e["va"] == va]
    return bytes.fromhex(e["new"])


def jsr_target(code: bytes) -> int:
    assert code[:2] == bytes.fromhex("4eb9")
    return struct.unpack(">I", code[2:6])[0]


def in_chunk(va: int) -> bool:
    return pages.LOAD <= va < pages.LOAD + len(CHUNK)


def test_the_chunk_runs_from_its_load_address():
    assert SPEC["chunk"]["load"] == pages.LOAD
    assert len(CHUNK) < 0x4000     # clear of the platform runtime at 0x46710000


def test_every_m7_site_calls_into_the_chunk():
    for site in (CF.COUNT_SITE, CF.PAGE_SITE, CF.LABEL_SITE, CF.ICON_SITE):
        assert in_chunk(jsr_target(edit(site))), hex(site)


def test_the_icon_site_is_a_call_and_a_nop():
    # a bne.s cannot reach the stock target (0xa0 is -96 as a byte); the routine
    # moves its own return address instead, so the displaced bne is a nop
    assert len(edit(CF.ICON_SITE)) == len(CF.ICON_STOCK) == 8
    assert edit(CF.ICON_SITE)[6:] == bytes.fromhex("4e71")


def test_the_descriptors_name_the_owners_layout():
    ids = struct.pack(">8I", *pages.PAGES[0])
    assert ids in CHUNK
    assert struct.pack(">8I", *pages.PAGES[1]) in CHUNK


def test_the_strings_carry_an_unshareable_header():
    for text in (pages.SUBTITLE, *pages.TITLES):
        raw = text.encode() + b"\0"
        at = CHUNK.find(raw)
        assert at >= 12, text
        assert struct.unpack(">IIi", CHUNK[at - 12:at]) == (len(text), len(text), -1)


def test_perc_pages_are_seven_parameters_and_type_then_the_effects_and_the_eighth():
    # 2026-11-11 (the User): the engine on page 1 knob H on every machine with engines. Page 1 the machine's
    # first seven and TYPE; page 2 the Machinedrum's FX page, AMD AMF EQF EQG / FLTF FLTW FLTQ, and the
    # machine's eighth in H (TYPE's place v0.20..2026-11-11, SRR's on the Machinedrum). The records stay theirs
    params = tuple(r for r, *_ in PM.PARAMS)
    assert pages.PAGES[0] == (*params[:7], PM.TYPE_REC[0])
    assert pages.PAGES[1] == (*(r for r, *_ in PM.FX_PARAMS), params[7])
    used = set(pages.PAGES[0]) | set(pages.PAGES[1])
    assert len(used) == 16 and not used & set(pages.UNUSED)
    assert pages.LABELS == {}                       # every label comes from the record's name
    named = {r: sh for r, _lo, sh in pages.named()}
    assert named[pages.PAGES[0][7]] == "TYPE"
    assert [named[r] for r in pages.PAGES[1][:7]] == ["AMD", "AMF", "EQF", "EQG", "FLTF", "FLTW", "FLTQ"]


def test_every_machine_names_its_eight_parameters():
    names = pages.perc_names()
    assert len(names) == PM.N
    for k, row in enumerate(names):
        assert [sh for _, sh in row] == list(PM.PNAMES[PM.NAMES[k]])
        assert all(lo and len(sh) <= 4 for lo, sh in row)
        assert all((sh == "-") == (lo == "Unused") for lo, sh in row)


def test_the_page_type_matches_the_dsp():
    # page.c's perc_of and dnfw.perc.program both: (min(v >> 8, 127) * N) >> 7
    from dnfw.perc import live as PL
    h = PL.Harness(0)
    for k in range(PM.N):
        h.set_controls(k, [0.5] * 8)
        word = h.mem.get((PM.FRAME + PM.frame_offset(PM.TYPE_REC[1])) & ~3)
        off = PM.FRAME + PM.frame_offset(PM.TYPE_REC[1])
        word = (word >> 16) & 0xFFFF if off & 2 else word & 0xFFFF
        assert pages.type_of(word) == k


def test_the_c_header_carries_perc_tables():
    h = pages.c_header()
    assert f"#define PERC_N {PM.N}" in h
    for name in PM.NAMES:
        assert f'"{name}"' in h


def test_the_grid_site_calls_wr_grid_then_two_nops():
    new = edit(CF.GRID_SITE)
    assert len(new) == len(CF.GRID_STOCK) == 10
    assert in_chunk(jsr_target(new)) and new[6:] == bytes.fromhex("4e714e71")


def test_the_renderer_sits_between_the_assembly_and_the_runtime():
    assert pages.C_LOAD - pages.LOAD >= 0x100
    assert pages.LOAD + len(CHUNK) <= pages.C_END


def test_every_mnm_table_has_a_row_for_every_place():
    # 2026-11-12: mnm_order had 10 rows for MNM_N 14, so MONOMACHINE's engines (places 10..13) drew
    # control 0 in all eight cells; a short initializer compiles silently with zeroed rows
    import re
    h = pages.c_header()
    n = int(re.search(r"#define MNM_N (\d+)", h).group(1))
    for m in re.finditer(r"static const [\w ]+ (mnm_\w+)\[MNM_N\]\[MNM_J\](?:\[\d+\])? = \{(.*?)\};", h, re.S):
        rows = re.findall(r"\{[^{}]*\}" if "[6]" not in m.group(0).split("=")[0] else r"\{(?:\s*\"[^\"]*\",?)+\s*\}",
                          m.group(2))
        assert len(rows) == n, f"{m.group(1)}: {len(rows)} rows for MNM_N {n}"


def test_the_harnesses_scratch_ends_where_the_renderer_starts():
    import ast
    src = (pathlib.Path(__file__).parents[1] / "scripts/emulib/machine.py").read_text()
    ends = [n.value.value for n in ast.parse(src).body if isinstance(n, ast.Assign)
            and any(getattr(t, "id", None) == "SCRATCH_END" for t in n.targets)]
    assert ends == [pages.C_LOAD]
    assert pages.MDUI_LOAD + pages.MDUI_ROOM <= pages.C_LOAD or pages.C_LOAD + pages.C_SPAN <= pages.MDUI_LOAD


def test_no_wave_display_chunk_since_perc():
    from dnfw.mods.waverider import SPEC
    assert "spans_chunk" not in SPEC


# -- the sample machines (v0.13, docs/design/sampling/sampler.md) -----------------------------------------

def test_each_sample_machine_has_its_descriptor_and_names():
    from dnfw.sampler import machines as SM
    assert len(pages.SMP_PAGES) == len(SM.NAMES) == 7               # v0.19: SLICE; v0.44: BOUNCE
    for k, ids in enumerate(pages.SMP_PAGES):
        at = CHUNK.find(struct.pack(">8I", *ids))
        assert at >= 8, SM.NAMES[k]
        assert struct.unpack(">I", CHUNK[at + 32:at + 36])[0] == pages.TAG
    for name in SM.NAMES:
        named = pages.smp_named(name)
        assert set(named) == set(range(238, 263))
        for rid, short, long_ in SM.PAGES.get(name, SM.PAGES["ONESHOT"]):
            if rid:
                assert named[rid] == (long_, short)
    hdr = pages.c_header()
    # a kind (is_wr: the type - 4) for every type of ours that a sound stores, 5..STORED_LAST (v0.26: 14.. too)
    assert f"#define WR_KINDS {pages.STORED_LAST - 4}" in hdr and "#define SMP_KIND0 4" in hdr
    assert '"KICK", "SNARE", "HAT", "BEAT"' in hdr


def test_the_samples_play_modes_and_grids_agree_with_the_dsp():
    # page.c draws PLAY as smp_play[v * 4 / 128] and GRID as smp_grids[v / 24]: the
    # DSP's own readings (dnfw.sampler.program: mode = v * 4 >> 7, g = v // 24)
    from dnfw.sampler import machines as SM
    assert SM.PLAY_MODES[127 * 4 // 128] == "FWD" and SM.PLAY_MODES[0] == "REV"
    assert [SM.GRIDS[min(v // 24, 4)] for v in (0, 24, 48, 72, 96, 120)] == [4, 8, 16, 32, 64, 64]


def test_every_new_type_has_our_pages():
    """v0.19 shipped with pages.TYPES_LAST at 12 while the machine list went to 13: a SLICE
    track got WaveTone's pages and stock tables read past their end. Every type the list
    offers is one the page shims claim, and every sample machine has its page."""
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import pages as P
    from dnfw.sampler import machines as SM
    assert P.TYPES_LAST == CF.TYPES_LAST == 95 and P.STORED_LAST == CF.STORED_LAST == max(CF.NEW_TYPES) == 62
    assert P.STORED_LAST == CF.STORED_LAST <= CF.TYPES_LAST <= CF.ROWS_LAST    # (2026-12-18) every type a track holds has its rows
    assert P.NEW_TYPE == CF.NEW_TYPES[0]
    assert len(P.SMP_PAGES) == CF.SAMPLER_LAST - CF.SAMPLER_FIRST + 2 == len(SM.NAMES)   # v0.44: and BOUNCE (17)
    assert all(SM.TYPE_OF[n] == CF.SAMPLER_FIRST + k for k, n in enumerate(SM.NAMES[:6]))
    assert SM.TYPE_OF["BOUNCE"] == SM.BOUNCE_TYPE == 17 and 17 in CF.NEW_TYPES and (17 in CF.LIST_NEW) == SM.BOUNCE_LISTED
    # v0.44: BOUNCE's kind (13) reaches the sample tables' seventh row through SMP_IDX
    h = P.c_header()
    assert "#define SMP_N 7" in h and "#define SMP_N0 6" in h and "#define SMP_BOUNCE_KIND 13" in h


def test_flex_has_its_one_syn_page_not_a_monomachine_count():
    """2026-11-14 (the gate's flex links 8..8d, r6): wr_count, stock's SYN page count for our tracks, sent FLEX
    (BOUNCE, kind 13) into the Monomachine's page tables (kind - 8 -> mnm_ix_tab -> mnm_npages_tab), which read 0
    pages for it: stock clamped the SYN page to -1, the empty page, and every knob of a FLEX track's SYN page
    turned record 0 (BUF never moved). FLEX is told apart first and has its one page, as before those tables"""
    from dnfw.sampler import machines as SMM                    # noqa: PLC0415
    src = pages.source(0, 0, 0)
    body = src[src.index("wr_count:"):]
    body = body[:body.index("\n1:  move.l  %sp@(8),%d0")]
    flex = body.index(f"moveq   #{SMM.BOUNCE_TYPE - 5},%d1")
    assert flex < body.index("lea     mnm_npages_tab,%a0")
    assert flex < body.index("beq.w   6f") < body.index("moveq   #2,%d1")
    assert "6:  moveq   #1,%d0" in body
