"""dnfw.waverider.dsp / live / harmonics: Milestone 5's section-7 builder and its contract.

The runner gate is scripts/sharc_waverider_m5.py; these need no runner, no WSL and
no firmware beyond the DN2 1.11 image (skipped cleanly when it is absent).
"""

from __future__ import annotations

import cmath
import hashlib
import json
import math
import pathlib
import struct

import pytest

from dnfw.image import bootstream, sharc_object
from dnfw.waverider import dsp

ROOT = pathlib.Path(__file__).resolve().parents[1]
IMAGE = ROOT / "00_Resources" / "00_Firmware" / "Digitone_II_OS1.11_dist.zip"
SHARC = ROOT / "csrc" / "waverider" / "sharc"


@pytest.fixture(scope="module")
def stock7() -> bytes:
    if not IMAGE.exists():
        pytest.skip(f"{IMAGE.name} not present")
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    sec = load(read_image(IMAGE)).container.find(7)
    return sec.unpack() or sec.raw_payload


@pytest.fixture(scope="module")
def built(stock7) -> bytes:
    return dsp.section7(stock7)


# -- the committed objects -----------------------------------------------------------------

def test_committed_objects_match_their_sources():
    spec = json.loads(dsp.CODE.read_text(encoding="utf-8"))
    for key, name in (("perc", "perc"), ("idle_load", "idle_load"), ("block_count", "block_count"),
                      ("entry_mark", "entry_mark"), ("ping", "ping")):   # (v0.26: RESONATOR and CZ gone; v0.27: GRAN)
        src = (SHARC / f"{name}.asm").read_bytes().replace(b"\r\n", b"\n")
        assert spec[key]["source_sha256"] == hashlib.sha256(src).hexdigest(), name
        csrc = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
        assert csrc["object_parcels_be"] == spec[key]["object_parcels_be"], name
    assert spec["entry_jump"]["source"] == "JUMP 0x16f600;"
    assert spec["idle_jump"]["source"] == "JUMP 0x16f500;" and spec["idle_jump"]["at_sw"] == "0xb88abb"


def test_our_sources_avoid_dag1_m0_m3_in_memory_accesses():
    """No DM(..M0..M3..) access and no pre-modify read outside a DO loop (the two
    forms selas and selmap disagree on; docs/waverider-m5-dsp.md)."""
    import re
    for name in ("perc", "idle_load", "block_count", "entry_mark"):
        in_loop = False
        for line in (SHARC / f"{name}.asm").read_text().splitlines():
            code = line.split("//", 1)[0].strip().upper()
            if "DO " in code and "UNTIL" in code:
                in_loop = True
            assert not re.search(r"DM\s*\([^)]*\bM[0-3]\b", code), (name, line)
            # the one exception is the firmware's own return idiom, byte for byte
            # its `i12=dm(m7,i6)` (3b fe4d3f0e)
            if re.search(r"DM\s*\(\s*M\d+\s*,", code) and code != "I12 = DM(M7, I6);":
                assert in_loop, (name, line)
            if code.startswith(".WR5_LOOP_END"):
                in_loop = False


# -- the builder ------------------------------------------------------------------------------

def test_refuses_anything_but_stock(stock7):
    with pytest.raises(dsp.DspError):
        dsp.section7(stock7[:100] + bytes([stock7[100] ^ 1]) + stock7[101:])


def test_is_deterministic_and_walks(stock7, built):
    assert dsp.section7(stock7) == built
    w = bootstream.walk(built)
    assert w.complete and w.stopped_at == len(built)


def test_every_added_span_is_in_block_1s_free_tail_and_outside_every_stock_block(stock7):
    # Milestone 5c: M5's L1 block 2 silenced the instrument (docs/waverider-dsp-silence.md)
    stock_blocks = [b for b in bootstream.walk(stock7).blocks if b.count]
    # 2026-11-14 (the arbiter): the startup's DM cache is 16 KB, 0x2ec000..0x2effff (size code 0, decoded in
    # docs/waverider-dsp-silence.md, "The startup cache configuration"; 0x2e8000 was a 32 KB margin). The routine
    # that sets it (sw 0xb8b93a..0xb8b9b2) is held to the bytes that decode, so any other size fails here
    lo_, hi_ = dsp.l2_sw_to_load(0xB8B93A), dsp.l2_sw_to_load(0xB8B9B3)
    assert hashlib.sha256(bootstream.read_span(stock7, lo_, hi_ - lo_)).hexdigest() == \
        "d90ef9fafc38c6f551c21bf56134263bbc352f0a856caab277f823fe13bbdfaf"
    assert bootstream.read_span(dsp.section7(stock7), lo_, hi_ - lo_) == bootstream.read_span(stock7, lo_, hi_ - lo_)
    for what, at, payload in dsp.spans():
        lo, hi = at - dsp.LOAD_ALIAS, at - dsp.LOAD_ALIAS + len(payload)
        assert 0x2DD52C <= lo and hi <= dsp.DM_CACHE_16K, what  # above stock, below the startup's 16 KB DM cache
        assert not (0x300000 <= lo < 0x320000), what            # nothing left in block 2
        for b in stock_blocks:
            assert not (b.target < at + len(payload) and at < b.target + b.count), what


def test_loaded_image_holds_our_bytes(built):
    for what, at, payload in dsp.spans():
        assert bootstream.read_span(built, at, len(payload)) == payload, what


def test_the_five_patches_and_nothing_else_in_the_stock_blocks(stock7, built):
    entry = bootstream.read_span(built, dsp.sw_to_load(dsp.ENTRY_SW), 8)
    assert entry == bytes.fromhex("3e06160000f60100")          # jump 0x16f600 (the block counter) ; nop
    # v0.13: the stock 8-entry lookup stays stock; its base pointer (sw 0x1c2958) moves to
    # a 16-entry copy with the same [-1] guard
    assert struct.unpack("<8I", bootstream.read_span(built, dsp.dm_to_load(dsp.LOOKUP_DM), 32)) == dsp.LOOKUP_STOCK
    n = dsp.MACHINE_TYPES                                        # 16 (v0.26: 17 with a type 16)
    lookup = struct.unpack(f"<{n + 1}I", bootstream.read_span(built, dsp.dm_to_load(dsp.LOOKUP16_DM - 4), 4 * n + 4))
    assert lookup[0] == struct.unpack("<I", bootstream.read_span(stock7, dsp.dm_to_load(dsp.LOOKUP_DM - 4), 4))[0] == 0
    assert lookup[1:7] == (0, 1, 2, 3, 4, 5)
    # the sample machines (8..13) and the Monomachine's (6, 7, 14..) borrow PERC's engine
    # slot; nothing reads past slot 7
    assert dsp.SMP_ENGINE_SLOT == 5
    assert all(lookup[1 + t] == 5 for t in (*dsp.SMP_TYPES, *dsp.MNM_TYPES))
    # 2026-11-08: a removed machine's reserved type reads the MIDI machine's slot (silent; lookup16)
    assert all(lookup[1 + t] == dsp.MIDI_ENGINE_SLOT for t in dsp.RESERVED_TYPES)
    assert all(v in (0, k) for k, v in enumerate(lookup[1:])
               if k not in dsp.SMP_TYPES and k not in dsp.MNM_TYPES and k not in dsp.RESERVED_TYPES) and max(lookup) <= 7
    assert bootstream.read_span(built, dsp.sw_to_load(dsp.LOOKUP_SITE_SW), 6) == dsp.objects()["lookup_ptr"]
    # the idle loop's back edge, jump (pc,-0x10) at sw 0xb88abb in L2, becomes JUMP 0x16f500
    site = dsp.l2_sw_to_load(dsp.IDLE_SITE_SW)
    assert bootstream.read_span(stock7, site, 6) == bytes.fromhex("3e07ff00f0ff")
    assert bootstream.read_span(built, site, 6) == bytes.fromhex("3e061600" "00f5")
    # the handler's call of the per-block routine: r4 = 0x268438 becomes JUMP 0x16f680
    call = dsp.sw_to_load(dsp.CALL_SITE_SW)
    assert bootstream.read_span(stock7, call, 6) == dsp.CALL_SITE_STOCK
    assert bootstream.read_span(built, call, 6) == dsp.objects()["emark_jump"]
    # the clamp min(R2, 4) stays stock: its R0 = 0x4 parcel pair at sw 0x1c294a
    clamp = dsp.sw_to_load(0x1C294A)
    assert bootstream.read_span(built, clamp, 4) == bootstream.read_span(stock7, clamp, 4) \
        == bytes.fromhex("800f0400")
    # the per-type setup table is not touched
    assert bootstream.read_span(built, 0x8052DB90, 24) == bootstream.read_span(stock7, 0x8052DB90, 24)
    # (every stock block's loaded bytes are checked at the end)
    # v0.25: the driver's call of 0x1c9d3f becomes JUMP wr_pvmix (its two delay slots stay)
    pv = dsp.sw_to_load(dsp.PVMIX_SITE_SW)
    assert bootstream.read_span(stock7, pv, 18) == dsp.PVMIX_SITE_STOCK
    assert bootstream.read_span(built, pv, 18) == dsp.objects()["pvmix_jump"] + dsp.PVMIX_SITE_STOCK[6:]
    # FDN8 and XDLY: the FX bus's reverb CJUMP and delay CALL, each with only its target changed
    rv, dl = dsp.sw_to_load(dsp.REVERB_SITE_SW), dsp.sw_to_load(dsp.DELAY_SITE_SW)
    assert bootstream.read_span(stock7, rv, 6) == dsp.REVERB_SITE_STOCK
    assert bootstream.read_span(built, rv, 6) == dsp.reverb_cjump()
    assert bootstream.read_span(stock7, dl, 6) == dsp.DELAY_SITE_STOCK
    assert bootstream.read_span(built, dl, 6) == dsp.delay_call()
    # CHOR/WIDE (b6): the engine's CJUMP to the FX sends, its target wr_inpost
    sn = dsp.sw_to_load(dsp.SENDS_SITE_SW)
    assert bootstream.read_span(stock7, sn, 6) == dsp.SENDS_SITE_STOCK
    assert bootstream.read_span(built, sn, 6) == dsp.sends_cjump()
    # the chorus send's TYPE JUNO (2026-11-12): the FX bus's CALL of the stock chorus, its target wr_jsend
    ch = dsp.sw_to_load(dsp.CHORUS_SITE_SW)
    assert bootstream.read_span(stock7, ch, 6) == dsp.CHORUS_SITE_STOCK
    assert bootstream.read_span(built, ch, 6) == dsp.chorus_call()
    # insmain (2026-11-11): the routing's read after its per-track loop becomes JUMP wr_inbus
    ro = dsp.sw_to_load(dsp.ROUTE_SITE_SW)
    assert bootstream.read_span(stock7, ro, 6) == dsp.ROUTE_SITE_STOCK
    # AMP ON/OFF (the User, 2026-11-20; cccddb6b, docs/design/ui/live-select.md "AMP ON/OFF"): the per-slot chain's two
    # hooks, A before the AMP loop (8 bytes: JUMP + NOP16), B after VOL's loop (6 bytes: JUMP); stock's AMP and VOL
    # themselves run untouched
    # upstream v1.05 (audit F28): the audio task's skip, IF NOT SZ JUMP (PC, 0xa), becomes IF NOT SZ JUMP wr_slip
    sl = dsp.sw_to_load(dsp.SLIP_SITE_SW)
    assert bootstream.read_span(stock7, sl, 6) == dsp.SLIP_SITE_STOCK
    assert bootstream.read_span(built, sl, 6) == dsp.objects()["slip_jump"] == bytes.fromhex("30061600c0f5")   # (sw 0x16f5c0: dsp.SLIP_SW)
    amp = []
    if "ampsw" in dsp.objects():
        aa, ab = dsp.sw_to_load(dsp.AMPSW_A_SW), dsp.sw_to_load(dsp.AMPSW_B_SW)
        assert bootstream.read_span(stock7, aa, 8) == dsp.AMPSW_A_STOCK
        assert bootstream.read_span(built, aa, 8) == dsp.objects()["ampsw_a_jump"] + dsp.NOP16
        assert bootstream.read_span(stock7, ab, 6) == dsp.AMPSW_B_STOCK
        assert bootstream.read_span(built, ab, 6) == dsp.objects()["ampsw_b_jump"]
        amp = [(aa, 8), (ab, 6)]
    # 2026-11-14 (the 1.12 gate): compared by the address each byte loads to, the blocks applied in order, not by
    # offset in the stream: shrink turns the twin table B's block into a fill (dsp.TWIN_B, filled from TWIN_A at
    # run time by entry_mark.asm), so the stream is shorter and every byte after B moved. The stock blocks' loaded
    # bytes differ only at the patches and in B
    sites = ((dsp.sw_to_load(dsp.ENTRY_SW), 8), (dsp.sw_to_load(dsp.LOOKUP_SITE_SW), 6), (site, 6), (call, 6),
             (pv, 6), (rv, 6), (dl, 6), (sn, 6), (ch, 6), (ro, 6), (sl, 6), *amp, (dsp.TWIN_B, dsp.TWIN_BYTES))
    allowed = set().union(*(range(a, a + n) for a, n in sites))
    s_img, b_img = _loaded(stock7), _loaded(built)
    changed = [a for a, v in s_img.items() if b_img.get(a) != v]
    assert changed and set(changed) <= allowed, sorted(set(changed) - allowed)[:8]


def _loaded(stream: bytes) -> dict[int, int]:
    """the bytes STREAM's blocks load, address -> byte, applied in order (a fill as zeros; the closing DDR fill
    of several MB, the same in stock and in every build, left out)"""
    mem: dict[int, int] = {}
    for b in bootstream.walk(stream).blocks:
        if b.has_payload:
            mem.update(zip(range(b.target, b.target + b.count), stream[b.offset + 16:b.offset + 16 + b.count]))
        elif b.flags & bootstream.FLAG_FILL and 0 < b.count < 1 << 22:
            mem.update(dict.fromkeys(range(b.target, b.target + b.count), 0))
    return mem


def test_ddr_spans_are_clear_of_the_stock_image_and_the_engine():
    from dnfw.md import core as MDK
    ddr = dsp.ddr_spans()
    ddr = [d for d in ddr if not d[0].startswith("FILTER 2's comb rings")]     # (2026-12-10: test_f2_rings)
    # the Monomachine's scratch and state (zeros; v0.26: RESONATOR's and CZ's state and
    # tables went), PING's and PERC's tables (v0.27: SHFT's and GRAN's, GRAN's buffers went);
    # Waverider's wavetables went in v0.11. v0.26: the Machinedrum's shipped tables (the
    # host's pitch table, zpack) are not in the image: the ColdFire sends them at power-on.
    # v0.45: PING's tables went with PING
    # 2026-11-10 (shrink): AMD's sine (v0.31) ships over the link now, with PERC's tan
    # 2026-11-12: the DT2 reader's coefficients (v0.18) went to L2 and L1
    # 2026-11-20 (DRUM's room): PERC's DDR exp2 went (the program and the sample machines read its L1 copy)
    # upstream v1.06 (audit F27, F29): the machines' worst blocks, first
    assert [a for _, a, _ in ddr] == [dsp.WORST_DDR, dsp.MD_TABLES_DDR,
                                      dsp.MD_DELAY_DDR,                         # v0.32: P-I's lines, zeroed
                                      dsp.FDN8_RING_DDR,                        # FDN8's ring, zeroed
                                      0x82560000,                               # the inserts' TAPE rings, zeroed (2026-11-28: 64)
                                      0x82510000,                               # the post inserts' rings, zeroed
                                      0x82550000,                               # the chorus send's JUNO: words, ring
                                      dsp.SMP_POOL_DDR, dsp.SMP_POOL_DDR + 8]   # v0.17: the MD's
    assert not any(ddr[-1][2])
    # v0.45: PING's tables went: every index one lower than b4's; 2026-11-10: the sine's, one more;
    # 2026-11-12: the DT2 reader's coefficients, one more
    # 2026-11-20: PERC's exp2, one more
    assert not any(ddr[3][2]) and len(ddr[3][2]) == dsp.FDN8_RING_BYTES       # FDN8: zeros at power-on
    assert dsp.MD_DELAY_DDR + len(ddr[2][2]) <= dsp.FDN8_RING_DDR
    assert dsp.FDN8_RING_DDR + 0x80000 <= 0x82500000                         # (FDN8 LONG's 512 KB too)
    assert not any(ddr[4][2]) and 0x82560000 + len(ddr[4][2]) <= 0x82600000     # (64 x 2 KB, to PLAITS' big buffers)
    from dnfw.engines.plaits import plk                                              # PLAITS' per-voice DDR
    assert not any(ddr[5][2]) and 0x82510000 + len(ddr[5][2]) <= plk.BIG_DDR <= dsp.SMP_POOL_DDR
    assert not any(ddr[1][2]) and not any(ddr[2][2])      # the MD's tables (the DSP fills them), P-I's lines
    assert dsp.MD_TABLES_DDR + len(ddr[1][2]) <= dsp.MD_DELAY_DDR
    # upstream v1.06 (audit F27, F29): the worst-block table, clear of the MD's tables and of the reader's old
    # coefficients' place it took
    from dnfw.perc import costs as PC
    assert ddr[0][2] == PC.table_bytes() and dsp.WORST_DDR + 4 * PC.WORDS <= dsp.MD_TABLES_DDR
    # v0.32: the voices' working state in L2 (zeros), inside the room proven on units
    from dnfw.perc import live as PL
    L = PL.layout()
    l2 = {a: p for _, a, p in dsp.l2_spans()}
    assert L.md.state == dsp.MD_STATE_DM and L.md.mnm.scratch == dsp.MNM_SCRATCH_L2
    assert L.md.delay == dsp.MD_DELAY_L1                  # not state + 1 MB; 2026-11-16: L1 block 2, 6 KB a slot
    assert L.md.delay_stride == dsp.MD_DELAY_STRIDE
    l1 = {a: p for _, a, p in dsp.spans()}                # 2026-11-10: the slots in L1 block 1 (zeros)
    at = dsp.dm_to_load(dsp.MD_STATE_DM)
    assert not any(l1[at]) and len(l1[at]) >= 16 * MDK.MD_STRIDE
    assert dsp.MD_STATE_DM + 16 * MDK.MD_STRIDE <= dsp.REGION[1] <= dsp.DM_CACHE_16K - 0x1000
    # 2026-11-21 (DSP room): all zeros; ANALOG2's filter mix tables (here 2026-11-09..11-21) are read from the A2
    # filter pass's L1 copy (analog2.tables_at), which the L1 span loads: exactly those floats
    scratch = bytearray(l2[dsp.MNM_SCRATCH_L2])
    from dnfw.mnm import machines as MMx
    if "ANALOG2" in MMx.NAMES or "JUNO" in MMx.NAMES:
        import struct as _st
        from dnfw.engines.analog2 import analog2 as A2
        words = A2.table_words()
        n = 4 * len(words)
        at = dsp.dm_to_load(A2.tables_at())
        span = next((a, p) for _w, a, p in dsp.spans() if a <= at < a + len(p))
        assert bytes(span[1][at - span[0]:at - span[0] + n]) == _st.pack(f"<{len(words)}f", *words)
    assert not any(scratch) and dsp.MD_STATE_L2 + 16 * MDK.MD_STRIDE <= dsp.MNM_SCRATCH_L2
    assert 0x20088400 <= dsp.MD_STATE_L2 and dsp.MNM_SCRATCH_L2 + dsp.MNM_SCRATCH_BYTES <= 0x200B0000
    # v0.43: the Monomachine render scratch in L1, after GRAN's state, inside the region (zeros
    # at boot: the region's tail is padding), its bookkeeping still in L2
    from dnfw.mnm import core as MNC
    m = L.md.mnm
    assert m.render == dsp.MNM_RENDER_DM and m.IN == dsp.MNM_RENDER_DM and m.scratch == dsp.MNM_SCRATCH_L2
    assert dsp.GRAN_STATE_DM + 16 * dsp.GRAN_STATE_STRIDE <= dsp.MNM_RENDER_DM
    assert MNC.RENDER_BYTES <= dsp.MNM_RENDER_BYTES and dsp.MNM_RENDER_DM + dsp.MNM_RENDER_BYTES <= dsp.REGION[1]
    assert all(dsp.MNM_RENDER_DM <= a < dsp.MNM_RENDER_DM + MNC.RENDER_BYTES
               for a in (m.IN, m.XB, m.YB, m.COEF, m.BUF, m.MIX, m.W1, m.W2, *m.W.values(), *m.DG.values()))
    tail = [(a, len(pl)) for _, a, pl in dsp.spans()]
    # 2026-11-12: the scratch's real extent (core.RENDER_BYTES); TB303's KTAB span sits in the room after it
    assert any(a <= dsp.dm_to_load(dsp.MNM_RENDER_DM) and dsp.dm_to_load(dsp.MNM_RENDER_DM + MNC.RENDER_BYTES) <= a + n
               for a, n in tail)
    assert dsp.MNM_RENDER_DM + MNC.RENDER_BYTES <= dsp.TB303_KTAB_DM
    # v0.17: the sample pool's directory begins with its magic, and holds nothing (the
    # +Drive's samples are loaded in; the test sounds are gone)
    assert struct.unpack_from("<II", ddr[-2][2]) == (0x31504D53, 0)
    # the stock stream loads DDR to 0x8052fbe0 and init writes up to 0x80530be8
    # (scripts/sharc_ddr_ceiling.py); ours start 16 MB in
    assert min(a for _, a, _ in ddr) >= dsp.DDR_FLOOR > 0x80530BE8


def test_the_sample_machines_scratch_fits_its_span():
    # 2026-11-12: 65 words had grown into a 256 B span, the last ('segnext') on the recorder's
    # staging block's first word
    from dnfw.sampler import live as SLv
    from dnfw.sampler import machines as SMm
    from dnfw.sampler import program as SP
    C = SLv.layout().C
    assert min(C.values()) == dsp.SMP_SCRATCH_DM and len(set(C.values())) == len(SP.SC_WORDS)
    assert max(C.values()) + 4 <= dsp.SMP_SCRATCH_DM + dsp.SMP_SCRATCH_BYTES == dsp.SMP_STAGE_DM == SMm.REC_STAGE
    l1 = {a: len(p) for _, a, p in dsp.spans()}
    assert l1[dsp.dm_to_load(dsp.SMP_SCRATCH_DM)] == dsp.SMP_SCRATCH_BYTES
    # v0.52 merge: the recorder's GAIN (v0.50, 0x2e0080) moved into this span: SMP_DTAB_DM has that room
    assert SMm.REC_GAIN == dsp.REC_GAIN_DM == C["rgain"] and C["rgfac"] == SMm.REC_GAIN + 4


def test_the_sample_readers_coefficients_are_loaded_where_it_reads_them():
    # 2026-11-12: the interpolator's rows in L2 (the Machinedrum slots' old room, inside the range
    # proven on units), the decimator's four and the gain in L1 after the voices' decimators
    from dnfw.sampler import live as SLv
    from dnfw.sampler import program as SP
    L, tb = SLv.layout(), SP.tables_bytes()
    assert L.T["poly"] == dsp.SMP_TABLES_L2 and L.T["decim"] == dsp.SMP_DTAB_DM and L.T["gain"] == dsp.SMP_DTAB_DM + 16
    l2 = {a: p for _, a, p in dsp.l2_spans()}
    assert l2[dsp.SMP_TABLES_L2] == tb[:SP.POLY_BYTES]
    assert 0x20088400 <= dsp.SMP_TABLES_L2 and dsp.SMP_TABLES_L2 + SP.POLY_BYTES <= dsp.MNM_SCRATCH_L2
    l2s = sorted((a, a + len(p)) for _, a, p in dsp.l2_spans())
    assert all(hi <= lo for (_, hi), (lo, _) in zip(l2s, l2s[1:]))   # no two L2 spans overlap (upstream PR 3811c0b8)
    l1 = {a: p for _, a, p in dsp.spans()}
    dec = l1[dsp.dm_to_load(dsp.SMP_DEC_DM)]
    off = dsp.SMP_DTAB_DM - dsp.SMP_DEC_DM
    assert not any(dec[:off]) and dec[off:off + SP.DTAB_BYTES] == tb[SP.POLY_BYTES:]
    assert not any(dec[off + SP.DTAB_BYTES:])               # RELATCH's words: zeros at power-on
    assert dsp.SMP_DTAB_DM + SP.DTAB_BYTES <= dsp.SMP_LINE_DM - 8                   # the line's switch, its tag
    assert L.line == dsp.SMP_LINE_DM and dsp.SMP_LINE_DM + 4 * SP.LINE_WORDS <= SP.RELATCH


def test_perc_code_is_in_l2_above_the_stock_image_and_below_the_uncached_window(stock7, built):
    # scripts/sharc_l2_ceiling.py (2026-10-20, a fresh engine init and every stock machine):
    # nothing reads or writes L2 above the image's end, 0x2008823c
    # v0.13: the sample machines' code follows PERC's span
    spans = dsp.l2_spans()
    names = ("perc", *dsp.PERC_SPANS, "smp")     # 2026-11-12 (perc-layout): PERC's event code in its own spans
    data = spans[len(names):]                    # v0.32: the voices' state, zeros, below the code
    spans = spans[:len(names)]
    assert [(at, len(pl)) for _, at, pl in spans] == [(dsp.PERC_L2_LOAD, dsp.PERC_L2_SPAN),
                                                      *((a, sp) for a, sp, _sw in dsp.PERC_SPANS.values()),
                                                      (dsp.SMP_L2_LOAD, dsp.SMP_L2_SPAN)]
    # 2026-11-23 (the User; 6ff72cf1, dnfw.filter2.design CODE_L2_LOAD): FILTER 2's two code spans, the last of
    # l2_spans, alone below the floor, inside dsp.L2_LOW (above the stock image, where complex-ping's mods ran code)
    low = dsp.f2_l2_spans()
    assert data[len(data) - len(low):] == low
    assert dsp.L2_IMAGE_END < dsp.L2_LOW[0] and dsp.L2_LOW[1] == dsp.L2_IMAGE_END + 0x10000
    for _w, at, payload in data:
        if (_w, at, payload) in low:
            assert dsp.L2_LOW[0] <= at and at + len(payload) <= dsp.L2_LOW[1]
        else:
            assert dsp.L2_IMAGE_END + 0x10000 <= at and at + len(payload) <= dsp.PERC_L2_LOAD
        assert not (at < dsp.SMP_L2_LOAD + dsp.SMP_L2_SPAN and dsp.SMP_L2_LOAD < at + len(payload))
        assert bootstream.read_span(built, at, len(payload)) == payload
    # 2026-11-09: the sample machines' code below PERC's, after FDN8's (until then after PERC's span)
    assert dsp.FDN8_L2_LOAD + dsp.FDN8_L2_SPAN <= dsp.SMP_L2_LOAD
    assert dsp.SMP_L2_LOAD + dsp.SMP_L2_SPAN <= dsp.PERC_L2_LOAD
    for (what, at, payload), name in zip(spans, names):
        code = dsp.objects()[name]
        if name == "smp":                        # v0.25: wr_pvmix in the span's last 1 KB
            pv, room = dsp.pvmix_object(), dsp.PVMIX_L2_LOAD - at
            assert payload[room:room + len(pv)] == pv and not any(payload[room + len(pv):])
            assert len(payload) - room - len(pv) >= 64
            payload_code = payload[:room]
        else:
            payload_code = payload
        assert payload_code[:len(code)] == code and not any(payload_code[len(code):])
        assert len(payload_code) - len(code) >= 64
        assert dsp.L2_IMAGE_END + 0x10000 <= at and at + len(payload) <= dsp.L2_NOCACHE - 0x10000
        assert bootstream.read_span(built, at, len(payload)) == payload
    for b in bootstream.walk(stock7).blocks:
        if b.count and 0x20000000 <= b.target < 0x20100000:
            assert b.target + b.count <= dsp.L2_IMAGE_END
    assert dsp.PERC_SW == 0xBDF100 and dsp.l2_sw_to_load(dsp.PERC_SW) == dsp.PERC_L2_LOAD
    assert dsp.SMP_SW == 0xBDB000 and dsp.l2_sw_to_load(dsp.SMP_SW) == dsp.SMP_L2_LOAD
    assert {n: sw for n, (_a, _s, sw) in dsp.PERC_SPANS.items()} == {"perc2a": 0xBCDA00, "perc2b": 0xBD1400}
    for _n, (a, _s, sw) in dsp.PERC_SPANS.items():
        assert dsp.l2_sw_to_load(sw) == a


def test_the_region_is_written_end_to_end_and_code_is_nop_padded():
    sp = dsp.spans()
    at = [a - dsp.LOAD_ALIAS for _, a, _ in sp]
    ends = [a - dsp.LOAD_ALIAS + len(p) for _, a, p in sp]
    assert at[0] == dsp.REGION[0] and ends[-1] == dsp.REGION[1]
    assert all(e == a for e, a in zip(ends, at[1:]))           # no unwritten gap
    obj = dsp.objects()
    code_spans = [x for x in sp if "asm" in x[0]]
    assert len(code_spans) == 7       # (2026-11-10: + trackbuf.asm; 2026-11-28: + mbx.asm; upstream v1.05: + page_slip.asm)  # (the type lookup is data, not code; v0.26: RESONATOR, CZ gone; v0.27: GRAN)
    # v0.11: Waverider's reader, loop and osc 2 are gone (their room is zeros); PERC is in L2
    for (what, _, payload), code in zip(code_spans, (obj["idle_load"], obj["page_slip"], obj["block_count"], obj["entry_mark"], obj["mbx"],
                                                     obj["ping"], obj["trackbuf"])):
        assert payload[:len(code)] == code
        assert len(payload) - len(code) >= 64 and not any(payload[len(code):]), what


def test_the_idle_only_stream_is_stock_but_the_stub(stock7):
    """section7_idle_only: the stock engine with the idle stub and nothing of Waverider."""
    built = dsp.section7_idle_only(stock7)
    w = bootstream.walk(built)
    assert w.complete and w.stopped_at == len(built)
    site = dsp.l2_sw_to_load(dsp.IDLE_SITE_SW)
    assert bootstream.read_span(built, site, 6) == bytes.fromhex("3e061600" "00f5")
    # idle-only: the handler's call of the per-block routine stays stock
    assert bootstream.read_span(built, dsp.sw_to_load(dsp.CALL_SITE_SW), 6) == dsp.CALL_SITE_STOCK
    code = dsp.objects()["idle_load"]
    assert bootstream.read_span(built, dsp.dm_to_load(dsp.IDLE_DM), len(code)) == code
    assert bootstream.read_span(built, dsp.dm_to_load(dsp.IDLE_STATE_DM), 0x20) == bytes(0x20)
    # none of Waverider: the entry and the lookup stay stock
    assert bootstream.read_span(built, dsp.sw_to_load(dsp.ENTRY_SW), 8) == dsp.ENTRY_STOCK
    lookup = struct.unpack("<8I", bootstream.read_span(built, dsp.dm_to_load(dsp.LOOKUP_DM), 32))
    assert lookup == dsp.LOOKUP_STOCK
    final = bootstream.walk(stock7).final
    diff = [k for k in range(final.offset) if built[k] != stock7[k]]
    idle_off = bootstream.spans(stock7, site, 6)[0][0]
    assert diff and set(diff) <= set(range(idle_off, idle_off + 6))


def test_the_idle_stub_is_placed_and_returns_where_its_source_says():
    """idle_load.asm: its skip lands on wr_idle_out, it returns to the idle loop's top,
    and its variables sit in the state block's free tail, clear of the render loop's."""
    spec = json.loads((SHARC / "idle_load.json").read_text(encoding="utf-8"))
    assert int(spec["load_sw"], 16) == dsp.IDLE_SW == 0x16F500
    be = bytes.fromhex(spec["object_parcels_be"])
    offs = spec["instruction_offsets"]
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "idle_load.asm").read_text().splitlines()]
    src = [c for c in src if c and not c.startswith(".") and not c.endswith(":")]
    at = {c: dsp.IDLE_SW + o // 2 for c, o in zip(src, offs)}
    assert at["R8 = DM(0x2de100);"] == 0x16F57B                   # wr_idle_out.
    assert at["R8 = DM(0x2de10c);"] == 0x16F55A                   # wr_idle_after.
    assert be[offs[src.index("IF GE JUMP 0x16f53d;")]:][:6].hex() == "06220016f53d"
    assert at["R11 = DM(0x2de13c);"] == 0x16F53D                  # wr_idle_busy.
    assert be[offs[-1]:].hex() == "063e00b88aab" and dsp.IDLE_RETURN_SW == 0xB88AAB
    # its DM: 0x2de100..0x2de13f, inside the state block, after PERC's scratch, before PERC's state
    from dnfw.perc import machines as PM
    assert dsp.PERC_SCRATCH_DM + 4 * len(PM.SC_WORDS) <= dsp.IDLE_STATE_DM
    # v0.52 merge: the guard's insert words below its block (perc.guard.INS_LO) lie after PERC's scratch
    from dnfw.perc import guard as PG
    assert dsp.PERC_SCRATCH_DM + 4 * len(PM.SC_WORDS) <= PG.INS_LO < PG.INS_LO_END <= PG.GUARD
    assert dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES <= dsp.STATE_DM + dsp.STATE_BYTES == dsp.PERC_STATE_DM
    stores = {c for c in src if c.startswith("DM(")}
    assert stores <= {"DM(0x2de100) = R8;", "DM(0x2de104) = R9;", "DM(0x2de108) = R10;", "DM(0x2de134) = R11;",
                      "DM(0x2de114) = R9;", "DM(0x2de10c) = R8;", "DM(0x2de110) = R9;",
                      "DM(0x2de128) = R9;", "DM(0x2de12c) = R9;",
                      "DM(0x2c49d4) = R9;", "DM(0x2c59d4) = R9;", "DM(0x2c49dc) = R9;", "DM(0x2c59dc) = R9;",
                      "DM(0x2c49e0) = R9;", "DM(0x2c59e0) = R9;"}


def test_the_block_counter_goes_on_to_perc():
    spec = json.loads((SHARC / "block_count.json").read_text(encoding="utf-8"))
    assert int(spec["load_sw"], 16) == dsp.COUNT_SW == 0x16F600
    be = bytes.fromhex(spec["object_parcels_be"])
    assert be[spec["instruction_offsets"][-1]:].hex() == "063e00bdf100"   # JUMP 0xbdf100, PERC in L2 (v0.11; 0xbe0000 until 2026-11-12)
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "block_count.asm").read_text().splitlines()]
    stores = {c for c in src if c.startswith("DM(")}
    assert stores == {"DM(0x2de11c) = R8;", "DM(0x2de120) = R9;", "DM(0x2de118) = R8;",
                      "DM(0x2c49d8) = R8;", "DM(0x2c59d8) = R8;", "DM(0x2de124) = R8;"}
    assert dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES >= 0x2DE124 and dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES <= dsp.PERC_STATE_DM


def test_the_entry_mark_does_the_displaced_load_and_returns_to_the_call():
    spec = json.loads((SHARC / "entry_mark.json").read_text(encoding="utf-8"))
    assert int(spec["load_sw"], 16) == dsp.EMARK_SW == 0x16F680
    be = bytes.fromhex(spec["object_parcels_be"])
    offs = spec["instruction_offsets"]
    assert be[offs[-1]:].hex() == "063e00" + f"{dsp.MBX_SW:06x}"  # JUMP to the debug monitor's DSP mailbox (mbx.asm), which jumps on to the cjump
    mb = json.loads((SHARC / "mbx.json").read_text(encoding="utf-8"))
    mbe = bytes.fromhex(mb["object_parcels_be"])
    assert int(mb["load_sw"], 16) == dsp.MBX_SW
    from dnfw.waverider import mbx as _mbx
    ret = mbe[mb["instruction_offsets"][_mbx.labels()["wr_mbx_pkt"] - 1]:mb["instruction_offsets"][_mbx.labels()["wr_mbx_pkt"]]]
    assert ret.hex() == "063e001c9fbc"                              # wr_mbx ends with JUMP 0x1c9fbc, the cjump
    assert sharc_object.load_bytes(be[offs[-2]:offs[-1]]) == dsp.CALL_SITE_STOCK  # r4 = 0x268438, as stock
    src = [ln.split("//", 1)[0].strip() for ln in (SHARC / "entry_mark.asm").read_text().splitlines()]
    # 2026-11-10 (shrink): and, the first time through, the twin tables' copy (A over B, dsp.TWIN_*): its flag
    # TWIN at dsp.TWIN_FLAG_DM, R10, I0 and I1 saved in the three words after it, and the copy's store through I1
    tw = dsp.TWIN_FLAG_DM
    assert {c for c in src if c.startswith("DM(")} == {
        "DM(0x2de138) = R9;", "DM(0x2de13c) = R9;", f"DM({tw:#x}) = R10;", f"DM({tw + 4:#x}) = R10;",
        f"DM({tw + 8:#x}) = I0;", f"DM({tw + 12:#x}) = I1;", "DM(I1, M6) = R9;"}
    assert dsp.IDLE_STATE_DM + dsp.IDLE_STATE_BYTES >= 0x2DE140 == tw
    # those words in the state block's tail, below PERC's state; the copy's I1 starts at B, its count B's words
    assert dsp.STATE_DM <= tw and tw + 16 <= dsp.STATE_DM + dsp.STATE_BYTES <= dsp.PERC_STATE_DM
    assert f"R9 = {dsp.TWIN_B:#x};" in src and f"R10 = {dsp.TWIN_BYTES // 4:#x};" in src


def _code_lines(name):
    lines = [ln.split("//", 1)[0].strip() for ln in (SHARC / f"{name}.asm").read_text().splitlines()]
    return [ln for ln in lines if ln and not ln.startswith(".") and not ln.endswith(":")]


def test_smp_hands_on_to_the_inserts_and_writes_only_saved_registers():
    # v0.13: PERC -> the sample machines -> (2026-11-09) the inserts -> (v0.26) PING, whose tail
    # restores what PERC saved
    lines = _code_lines("smp")
    assert f"JUMP {dsp.INS_SW:#x};" in lines
    import re
    for ln in lines:
        m = re.match(r"(I|M|L|B)(\d+) =", ln)
        if m:
            # v0.18: I0 (the DT2 decimator's coefficients), I3 (its interpolator's row) and I5
            # (its state): saved by PERC; used only pre-modified, DM(k, In), which no circular
            # buffer (L) touches
            assert f"{m.group(1)}{m.group(2)}" in ("I0", "I1", "I2", "I3", "I4", "I5", "I12"), ln
        assert not re.search(r"\b(R1[6-9]|R[2-9]\d|F1[6-9]|USTAT|MODE1|MODE2|LCNTR)\b", ln), ln
        assert not re.search(r"DM\(I[035], M", ln), ln
    assert not any(re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln) for ln in lines)


def _ping_restores() -> set[str]:
    """the registers PING's shared tail (wr_ping) reloads, each from the word PERC saved it in (PERC's first lines,
    test_perc_saves_what_ping_restores_and_hands_on_to_resonator): what our chain may write"""
    import re
    perc: dict[str, int] = {}
    for ln in _code_lines("perc"):                                         # its save block: each register's first store
        m = re.match(r"DM\((0x[0-9a-f]+)\) = (\w+);", ln)
        if m and 0x2DDE00 <= int(m.group(1), 16) < 0x2DDE70:
            perc.setdefault(m.group(2), int(m.group(1), 16))
    out = set()
    for ln in _code_lines("ping"):
        m = re.match(r"(\w+) = DM\((0x[0-9a-f]+)\);", ln)
        if m and 0x2DDE00 <= int(m.group(2), 16) < 0x2DDE70:
            assert perc.get(m.group(1)) == int(m.group(2), 16), ln          # reloaded from its own save word
            out.add(m.group(1))
    return out


def test_inserts_hand_on_to_ping_and_write_only_saved_registers():
    """the chain after SMP: the inserts (wr_ins), then A2F (wr_a2f) when built, then PING's tail, which reloads what
    PERC saved and is the chain's only way back to stock. Every index or modify register the inserts and A2F write is
    one it reloads (2026-11-15: insfx's FZ / TAPE staging reads its tables through I2 and the block through I3, A2F
    its slots through I2 / I3; both saved at 0x2dde48 / 0x2dde4c). Post-modified I0-I4 rely on L0-L4 = 0: stock's
    start-up zeroes them (docs/waverider-dsp-silence.md) and no code here writes an L or B register (checked);
    I5 stays pre-modified only, as in SMP (its L5 is not assumed)."""
    import re
    restored = _ping_restores()
    assert {"I0", "I1", "I2", "I3", "I4", "I12"} <= restored and not any(r[0] in "LB" for r in restored)
    chain = ["inserts"]
    # 2026-11-10 (the A2 filters): the inserts hand on to A2F (wr_a2f), which hands on to PING's shared tail
    assert f"JUMP {dsp.A2F_SW:#x};" in _code_lines("inserts")
    chain.append("a2f")
    if "f2cap" in dsp.objects():        # 2026-11-22: A2F hands on to FILTER 2's wr_f2cap, which hands on to PING
        from dnfw.filter2 import design as F2
        assert f"JUMP {F2.CAP_SW:#x};" in _code_lines("a2f") and f"JUMP {dsp.PING_SW:#x};" in _code_lines("f2cap")
        chain.append("f2cap")
    else:
        assert f"JUMP {dsp.PING_SW:#x};" in _code_lines("a2f")
    # 2026-11-29 (a2f-fast 0f3b5976): A2F's DIOD samples and its quiet test's buffer in hardware loops, the firmware's
    # own form (as PERC's, held by scripts/gate_hwrules.py, whose spans include a2f.asm): those loops only
    hw = re.compile(r"LCNTR = R\d+, DO wr_a2f_hwend_\d+\. UNTIL LCE;")
    for name in chain:
        lines = [ln for ln in _code_lines(name) if not (name == "a2f" and hw.fullmatch(ln))]
        for ln in lines:
            m = re.match(r"(I|M|L|B)(\d+) =", ln)
            if m:
                assert f"{m.group(1)}{m.group(2)}" in restored, (name, ln)
            assert not re.search(r"\b(R1[6-9]|R[2-9]\d|F1[6-9]|USTAT|MODE1|MODE2|LCNTR)\b", ln), (name, ln)
            assert not re.search(r"DM\(I5, M", ln), (name, ln)
        assert not any(re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln) for ln in lines), name


def test_f2_saves_what_it_uses_and_hands_back_to_the_chain():
    """2026-11-22: wr_f2 runs inside Elektron's per-slot chain (ampsw's hook A): its first instructions save ASTAT,
    R0-R14 and every I register it writes (2026-11-23: R15 is not kept: the displaced `R15 = DM(-33, I6)` after the
    restore sets it, as stock's own instruction did), its last put them back, replay the two displaced loads and JUMP back to
    sw 0x1c99b8; every other way out is a JUMP into a2f.asm's one copy of the models (wr_a2f_half), which returns
    through I12; no L, B, mode register written.
    2026-11-26 (fd31a951, 318c9235: the DSP upload's room): wr_f2 first sets I5 = BASE and reaches its own words within
    BASE +- 64 words as DM(k, I5) (dnfw.filter2.program._base_text: DM(BASE + 4k)); I5 needs no save, the displaced
    `I5 = DM(-24, I6)` sets the chain's back at the exit. I13 and M4 saved and put back too (the stock filters' calls
    clobber them). Its loops are hardware loops in the firmware's own form (wr_f2_hwend_*, held by gate_hwrules.py)"""
    import re
    if "f2" not in dsp.objects():
        return
    from dnfw.engines.analog2.filters import program as AP
    from dnfw.filter2 import design as F2

    def absolute(ln):                                       # DM(k, I5) -> DM(BASE + 4k), as _base_text wrote it
        return re.sub(r"DM\((-?\d+), I5\)", lambda m: f"DM({F2.BASE + 4 * int(m.group(1)):#x})", ln)
    hw = re.compile(r"LCNTR = R\d+, DO wr_f2_hwend_\d+\. UNTIL LCE;")
    raw = _code_lines("f2")
    assert sum(1 for ln in raw if hw.fullmatch(ln)) == 1           # (2 until 2026-12-10: the comb ring's clear)
    lines = [absolute(ln) for ln in raw if not hw.fullmatch(ln)]
    set_i5 = f"I5 = {F2.BASE:#x};"
    saved = {f"R{k}" for k in range(16)} | {f"I{i}" for i in F2.SAVED_I} | {"M4"}
    head = [set_i5, f"DM({F2.SAVE_ASTAT:#x}) = ASTAT;", f"DM({F2.SAVE_M4:#x}) = M4;"] \
        + [f"DM({F2.SAVE_R + 4 * k:#x}) = R{k};" for k in range(15)] \
        + [f"DM({F2.SAVE_I + 4 * j:#x}) = I{i};" for j, i in enumerate(F2.SAVED_I)]
    assert lines[:len(head)] == head
    assert lines.count(set_i5) == 1                         # I5 = BASE at the entry only
    assert f"JUMP {F2.RESUME_SW:#x};" in lines and all(x in lines for x in F2.DISPLACED)
    k = lines.index(f"JUMP {F2.RESUME_SW:#x};")
    assert lines[k - 2:k] == list(F2.DISPLACED) and lines[k - 3] == f"ASTAT = DM({F2.SAVE_ASTAT:#x});"
    assert F2.DISPLACED[0].startswith("R15 = ") and F2.DISPLACED[1].startswith("I5 = ")   # (R15, I5 set last)
    n_i = len(F2.SAVED_I)
    restore = lines[k - 4 - 15 - n_i:k - 3]
    assert restore == [f"I{i} = DM({F2.SAVE_I + 4 * j:#x});" for j, i in enumerate(F2.SAVED_I)] \
        + [f"R{r} = DM({F2.SAVE_R + 4 * r:#x});" for r in range(15)] + [f"M4 = DM({F2.SAVE_M4:#x});"]
    for ln in lines:
        m = re.match(r"(I|M|L|B)(\d+) =", ln)
        if m and ln not in F2.DISPLACED and ln != set_i5:
            assert f"{m.group(1)}{m.group(2)}" in saved, ln
        assert not re.search(r"\b(R1[6-9]|R[2-9]\d|F1[6-9]|USTAT|MODE1|MODE2|LCNTR)\b", ln), ln
    assert not any(re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln) for ln in lines)
    a2f = [ln for ln in _code_lines("a2f")]
    assert "JUMP (M14, I12);" in a2f and f"I12 = DM({AP.HALF_RET:#x});" in a2f


def test_inspost_saves_what_it_uses_and_hands_on_to_the_sends():
    """the post inserts run inside the engine's call of the FX sends: every register they write is
    saved first and restored before the JUMP on (dnfw.inserts.post.save / restore)"""
    import re
    from dnfw.inserts import post
    lines = _code_lines("inspost")
    assert f"JUMP {post.SENDS_SW:#x};" in lines
    saved = {f"R{k}" for k in range(16)} | {f"I{i}" for i in post.SAVE_I}
    for ln in lines:
        m = re.match(r"(I|M|L|B)(\d+) =", ln)
        if m:
            assert f"{m.group(1)}{m.group(2)}" in saved, ln
        assert not re.search(r"\b(R1[6-9]|R[2-9]\d|F1[6-9]|USTAT|MODE1|MODE2|LCNTR)\b", ln), ln
    assert not any(re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln) for ln in lines)
    assert lines[:16] == [f"DM({post.C[f'sv{k}']:#x}) = R{k};" for k in range(16)]


def test_the_sends_call_gets_wr_inpost_as_its_target():
    assert dsp.SENDS_SITE_STOCK.hex() == "04181c003817"               # CJUMP 0x1c1738 (DB)
    new = dsp.sends_cjump()
    assert new[:2] == dsp.SENDS_SITE_STOCK[:2] and len(new) == 6
    assert (int.from_bytes(new[2:4], "little") << 16 | int.from_bytes(new[4:6], "little")) == dsp.POST_SW


def test_perc_saves_what_ping_restores_and_hands_on_to_resonator():
    lines = _code_lines("perc")
    regs = [f"R{k}" for k in range(16)] + ["I0", "I1", "I2", "I3", "I4", "I5", "I12", "M0", "M1", "M2", "M3", "M4",
                                           "I6"]
    assert lines[:len(regs)] == [f"DM({0x2DDE00 + 4 * k:#x}) = {r};" for k, r in enumerate(regs)]
    assert f"JUMP {dsp.SMP_SW:#x};" in lines
    # 2026-11-21 (the constant pool, dnfw.perc.cpool): I6 is the pool's while PERC runs: set once after the saves,
    # and the caller's again (from its save word) right before the one JUMP on to smp.asm, which PING follows
    from dnfw.perc import cpool as CP
    i6 = [ln for ln in lines if ln.startswith("I6 =")]
    restore = f"I6 = DM({0x2DDE00 + 4 * regs.index('I6'):#x});"
    assert i6 == [f"I6 = {CP.POOL_I6:#x};", restore], i6
    assert lines[len(regs)] == i6[0] and lines[lines.index(f"JUMP {dsp.SMP_SW:#x};") - 1] == restore
    # only the registers saved there are written (and no M, L, B or DAG2 other than I12)
    import re
    for ln in lines:
        m = re.match(r"(I|M|L|B)(\d+) =", ln)
        if m and ln not in i6:
            # v0.17: I3 (a slot's Machinedrum words) and I5 (a machine's output), both saved
            # (v0.24: and I0, the P-I machines', saved with the rest)
            assert f"{m.group(1)}{m.group(2)}" in ("I0", "I1", "I2", "I3", "I4", "I5", "I12"), ln
    # 2026-11-12 (day2, opt-md: PI-BD and PI-ML): eleven hardware loops, the firmware's own form (12a_ureg,
    # docs/design/dsp-load/dsp-perf.md), which scripts/gate_hwrules.py holds to the PRM's loop rules; on the unit 2026-11-14
    # (r5, 16 MACHINEDRUM notes: every note sounds, guard 0). 2026-11-21 (eng-simd aaba2848, FM+'s operator,
    # feedback and carrier loops re-coded): six more in the same form, held by gate_hwrules.py as the others.
    # 2026-11-29 (fm-fast): FM+'s decimator in one more (its software loop before).
    # 2026-11-29 (engines-fast 300bba70): VO-6's pulse taps and resonators in five more, the same form.
    # Those 23 only: any other DO, CALL or RTS still fails
    loops = [ln for ln in lines if re.search(r"\bDO\b", ln)]
    assert len(loops) == 23 and all(re.fullmatch(r"LCNTR = R\d+, DO wr_pk_hwend_\d+\. UNTIL LCE;", ln) for ln in loops), loops
    assert not any(re.search(r"\bCALL\b|\bRTS\b", ln) for ln in lines)


def test_no_source_is_left_with_its_branch_targets_unresolved():
    # v0.28: ping.asm regenerated without scripts/sharc_resolve_jumps.py assembled with
    # JUMP 0x0 throughout (the SHARC runner caught it); every shipped source is resolved
    import re
    for name in ("perc", "smp", "ping", "block_count", "pvmix", "entry_mark", "idle_load"):
        src = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        assert not re.search(r"JUMP\s+0x0;|=\s*0x0;\s*// return address", src), name


def test_every_branch_to_a_label_lands_inside_its_own_code():
    # v0.28: the sample span grew, pvmix moved, and its jumps still named the old place
    # (the gate's runner caught it): a `JUMP 0x.. // -> label.` lands in its own object
    import json
    import re
    # (2026-11-12, perc-layout: PERC's three spans are one program: a jump of any of them lands in one of them)
    def span(name):
        spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
        lo = int(spec["load_sw"], 16) if isinstance(spec["load_sw"], str) else spec["load_sw"]
        return lo, lo + len(bytes.fromhex(spec["object_parcels_be"])) // 2
    perc = ("perc", *dsp.PERC_SPANS)
    for name in (*perc, "smp", "ping", "pvmix", "block_count"):
        ranges = [span(n) for n in (perc if name in perc else (name,))]
        src = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
        for m in re.finditer(r"JUMP\s+(0x[0-9a-fA-F]+);\s*//\s*->\s*\w+\.", src):
            assert any(lo <= int(m.group(1), 16) < hi for lo, hi in ranges), (name, m.group(0))


def test_the_voice_order_lives_in_the_monomachine_scratch_tail():
    # v0.29: the slots' keys, costs and order (dnfw.perc.program) in the Monomachine
    # scratch's free tail, past what dnfw.mnm.core uses, inside the scratch span
    from dnfw.perc import program as PP
    from dnfw.perc import live as PL
    L = PL.layout()
    assert PP.MNM_SCRATCH == dsp.MNM_SCRATCH_L2 == L.md.mnm.scratch
    used = max(L.md.mnm.DG.values()) + 4
    assert used <= PP.MNM_SCRATCH + PP.MNM_KEYS_OFF
    assert PP.MNM_SCRATCH + PP.SMP_I + 4 <= dsp.MNM_SCRATCH_L2 + dsp.MNM_SCRATCH_BYTES


def test_every_table_perc_reads_is_loaded_by_a_span():
    """v0.31: v0.28 dropped SHFT's tables, and with them the sine PERC's amp modulation
    reads (L.sin): AMD then read whatever the DDR held, and on the instrument any AMD above
    0 silenced everything until a reboot. Every table PERC's program reads must lie inside
    a span the image loads, byte for byte the model's."""
    from dnfw.perc import live as PL, machines as PM
    from dnfw.shft import live as SL
    L = PL.layout()
    spans = [(a, a + len(b), b) for _, a, b in dsp.ddr_spans()]

    def loaded(lo, data):
        for a, z, b in spans:
            if a <= lo and lo + len(data) <= z:
                return b[lo - a:lo - a + len(data)] == data
        return False
    # 2026-11-10 (shrink): tan and AMD's sine ship over the link with the Machinedrum's tables
    # (the voices wait for them: C['fill']); exp2 is read from its L1 copy (2026-11-20: the DDR one no longer loaded)
    from dnfw.md import core as MDK
    shipped, base = MDK.tables_bytes(), L.md.T[MDK.SHIPPED]

    def sent(lo, data):
        return base <= lo and lo + len(data) <= base + len(shipped) \
            and shipped[lo - base:lo - base + len(data)] == data
    sdata, at = SL.tables_bytes()
    pdata, pat = PM.tables_bytes()
    sine, tan, exp2 = sdata[at["sin"]:at["pow2"]], pdata[pat["tan"]:], pdata[:pat["tan"]]
    # 2026-11-12 (perf): the program reads an L1 copy of exp2 (dsp.PERC_EXP2_DM), loaded by a REGION span, and stock's own L1 sine (dsp.STOCK_SINE_DM, loaded by stock's stream); the DDR originals and the link's
    # shipping stay
    l1 = [(a, a + len(b), b) for _, a, b in dsp.spans()]

    def in_l1(lo, data):
        lo = dsp.dm_to_load(lo)
        for a, z, b in l1:
            if a <= lo and lo + len(data) <= z:
                return b[lo - a:lo - a + len(data)] == data
        return False
    base_sin = base + len(shipped) - len(sine)
    assert sent(base_sin, sine), "PERC's sine (AMD) is not shipped"
    assert sent(base_sin - len(tan), tan), "PERC's tan is not shipped"
    # 2026-11-20 (DRUM's room): the DDR original is no longer loaded: nothing reads it (the model holds no words there)
    assert not loaded(L.tables, exp2) and L.tables not in PL.table_words(L), "PERC's DDR exp2 is loaded or modelled"
    assert L.T["exp2"] == dsp.PERC_EXP2_DM != L.tables
    assert L.sin == dsp.STOCK_SINE_DM and len(dsp.stock_sine()) == 4 * 257, "PERC's sine is not stock's S1"
    s1 = struct.unpack("<257f", dsp.stock_sine())
    assert max(abs(x - math.sin(2 * math.pi * k / 256)) for k, x in enumerate(s1)) < 1e-6, "S1 is not a sine"
    assert L.T["tan"] == base_sin - len(tan), "PERC's tan is not read where it is shipped"
    assert in_l1(L.T["exp2"], exp2), "PERC's exp2 is not in its L1 copy"


def test_v037_the_recorders_main_tap_is_one_place():
    """the tap pvmix fills and the recorder's MAIN reads: one address, in the DSP's map,
    in proven L2, past the DPRO tables' room"""
    from dnfw.sampler import machines as SM
    from dnfw.waverider import dsp
    assert SM.MAIN_TAP == dsp.MAIN_TAP_L2 == dsp.MNM_DT_L2 + dsp.MNM_DT_BYTES
    assert 0x20088400 <= dsp.MAIN_TAP_L2 and dsp.MAIN_TAP_L2 + dsp.MAIN_TAP_BYTES <= 0x200B0000


def test_the_debug_monitors_dsp_peek_is_where_the_hooks_go_and_stores_only_to_its_own_words():
    """dnfw.waverider.mbx: the code is in L2's gap after jsend.asm, entry_mark's last JUMP enters wr_mbx, smp.asm's idle / link choice
    starts with a JUMP to wr_mbx_pkt (in place of its load of LK_DUE: smp.asm keeps its size), wr_mbx ends with the JUMP entry_mark used to
    make, and the code stores only to its saves, the answer's buffer and the two flags"""
    import hashlib
    from dnfw.perc import fresh as FRESH
    from dnfw.sampler import machines as SM
    from dnfw.waverider import mbx
    spec = json.loads((SHARC / "mbx.json").read_text(encoding="utf-8"))
    src = (SHARC / "mbx.asm").read_text(encoding="utf-8")
    assert spec["source_sha256"] == hashlib.sha256((SHARC / "mbx.asm").read_bytes()).hexdigest()
    assert src == mbx.asm_text(dsp.MBX_SW, spec["instruction_offsets"])
    assert dsp.MBX_DM + len(dsp.objects()["mbx"]) + 64 <= 0x2E0500
    smp = (SHARC / "smp.asm").read_text(encoding="utf-8")
    hook = f"JUMP {mbx.hook_sw():#x};"
    assert hook in smp and smp.count("wr_smp_lk_back.:") == 1 and smp.count("wr_smp_tx_done.:") == 1
    assert f"R0 = DM({FRESH.LK_DUE:#x});" in src                      # the displaced load, replayed
    assert f"R0 = DM({FRESH.LK_DUE:#x});" not in smp.split("wr_smp_lk_back.:")[0].splitlines()[-3]
    stores = {ln.split("=")[0].strip() for ln in (l.split("//")[0].strip() for l in src.splitlines()) if ln.startswith("DM(")}
    own = {f"DM({a:#x})" for a in (mbx.SAVE_R9, mbx.SAVE_R10, mbx.SAVE_R11, mbx.SAVE_I0, mbx.SAVE_I1, mbx.LAST, SM.MBX_DUE, SM.LINK_BUF)}
    own |= {f"DM({SM.MBX_RAW + 4 * k:#x})" for k in range(mbx.RAW_WORDS)}
    assert stores == own | {"DM(I1, M6)", "DM(I4, M6)"}               # I1 points at the answer's units, I4 at the packet buffer
    # 2026-12-12: the answer's words are clear of the link's receive buffer (every packet writes LINK_BUF + 4 u, u < RX_UNITS)
    # and of mbx.asm's code and its tail, inside its block
    assert SM.MBX_UNITS + 4 * 15 <= SM.MBX_DUE < SM.MBX_RAW and SM.MBX_RAW + 4 * mbx.RAW_WORDS <= dsp.MBX_DATA_DM + dsp.MBX_DATA_BYTES
    assert dsp.MBX_DATA_DM == SM.MBX_UNITS and dsp.MBX_DATA_DM + dsp.MBX_DATA_BYTES <= 0x2E0500
    assert dsp.MBX_DM + len(dsp.objects()["mbx"]) + 80 <= dsp.MBX_DATA_DM
    for a in (SM.MBX_UNITS, SM.MBX_DUE, SM.MBX_RAW):
        assert not SM.LINK_BUF <= a < SM.LINK_BUF + 4 * SM.RX_UNITS
    assert mbx.pool_ddr() == dsp.SMP_POOL_DDR + mbx.pool_off()


def test_touching_spans_are_one_block_run_and_the_loaded_image_is_the_same(stock7, built):
    # 2026-12-06 (room): spans that touch are joined before they become blocks: fewer headers, zero runs that cross a
    # span boundary filled, the image the stock stream plus ours byte for byte what one block per span loads
    spans = dsp.spans() + dsp.l1b2_spans() + dsp.ddr_spans() + dsp.l2_spans() + dsp.fx_spans(stock7)
    unmerged = bootstream.insert_before_final(stock7, b"".join(dsp._blocks(at, p) for _, at, p in spans))
    merged = bootstream.insert_before_final(
        stock7, b"".join(dsp._blocks(at, p) for _, at, p in dsp.merge_spans(spans)))
    assert bootstream.load_regions(merged) == bootstream.load_regions(unmerged)
    assert len(merged) <= len(unmerged) - 250                      # measured: 300 B
    assert len(built) == len(dsp.drop_twin(merged))                # section7 builds the merged form
    w = bootstream.walk(merged)
    assert w.complete and w.stopped_at == len(merged)


def _perc_pooled_loads() -> set[int]:
    """the values perc.asm's code loads from the constant pool (`Rn = DM(k, I6);`), read from perc_pool.json's words"""
    import re
    from dnfw.perc import cpool as CP
    words = json.loads((SHARC / "perc_pool.json").read_text())["words"]
    assert len(words) == CP.POOL_WORDS
    ks = (re.fullmatch(r"R\d+ = DM\((-?\d+), I6\);", ln) for ln in _code_lines("perc"))
    return {words[int(m.group(1)) + CP.POOL_WORDS // 2] for m in ks if m}


def test_v091_a_sample_voice_is_reserved_at_its_own_floor():
    """v0.91 (a tester: PERC went silent while a ONESHOT track played chords): each sample voice sounding is held
    back from PERC's time at max(1.5 x its last cost, SMP_FLOOR), not FLOOR; the sample voices' own check uses
    the same floor; PERC's and the Monomachine's voices keep FLOOR"""
    from dnfw.perc import guard as G
    assert G.SMP_FLOOR == 30_000 < G.FLOOR == 60_000
    smp = "\n".join(_code_lines("smp"))
    perc = "\n".join(_code_lines("perc"))
    assert f"{G.SMP_FLOOR:#x}" in smp and f"{G.SMP_FLOOR:#x}" in perc      # the sample check; the reserve
    # PERC's own check: FLOOR loaded, as an immediate or (up099, 2026-12-13: the v0.99 merge made it frequent
    # enough to be pooled) from the constant pool's word that holds it (dnfw.perc.cpool: DM(j - POOL_WORDS/2, I6))
    assert f"{G.FLOOR:#x}" in perc or G.FLOOR in _perc_pooled_loads()
    # a chord of four ONESHOT voices measured at 20,000 cycles each now holds back 120,000, not 240,000
    held = lambda cost, floor: 4 * max(cost + cost // 2, floor)          # noqa: E731
    assert held(20_000, G.SMP_FLOOR) == 120_000 and held(20_000, G.FLOOR) == 240_000
