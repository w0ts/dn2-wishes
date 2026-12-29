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
import re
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
        assert not (0x300000 <= lo < 0x320000), what            # nothing left in block 2: what goes there is in dsp.l1b2_spans
        for b in stock_blocks:
            assert not (b.target < at + len(payload) and at < b.target + b.count), what


def test_l1_block_2_holds_the_readers_coefficients_first_and_nothing_twice(stock7):
    # 2026-12-24: the coefficients at its start, then a part that is nobody's (the sampler model's buffer), then the rest
    spans = sorted((at - dsp.LOAD_ALIAS, at - dsp.LOAD_ALIAS + len(p)) for _, at, p in dsp.l1b2_spans())
    assert spans[0] == (dsp.SMP_TABLES_DM, dsp.SMP_TABLES_DM + dsp.SMP_TABLES_BYTES) == (0x300000, dsp.L1B2_FREE[0])
    assert all(hi <= lo for (_, hi), (lo, _) in zip(spans, spans[1:]))
    assert all(dsp.L1B2_FREE[1] <= lo and hi <= 0x31C000 for lo, hi in spans[1:])
    dsp._check_l1b2(stock7, dsp.l1b2_spans())
    table, rest = dsp.l1b2_spans()[0], dsp.l1b2_spans()[1:]
    for wrong in (rest, [("moved", table[1] + 4, table[2]), *rest], [*dsp.l1b2_spans(), ("in the free part", dsp.dm_to_load(dsp.L1B2_FREE[0]), bytes(4))],
                  [*dsp.l1b2_spans(), ("on another", rest[0][1], bytes(4))]):
        with pytest.raises(dsp.DspError):
            dsp._check_l1b2(stock7, wrong)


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
    from dnfw.waverider import mdgenie as MG                      # (2.0 stage 4) type 5 silent until MD-R patches it
    assert lookup[1:7] == (0, 1, 2, 3, 4, dsp.MIDI_ENGINE_SLOT if MG.ENABLED else 5)
    # the sample machines (8..13) and the Monomachine's (6, 7, 14..) borrow PERC's engine
    # slot; nothing reads past slot 7
    assert dsp.SMP_ENGINE_SLOT == 5
    # (2.0 stage 4) the wishes lamp's engines read the MIDI machine's slot (silent) until their units go LIVE (the loader's
    # last patch sets PERC's slot: dnfw.waverider.loader)
    from dnfw.waverider import syngenie as SG
    assert all(lookup[1 + t] == 5 for t in (*dsp.SMP_TYPES, *dsp.MNM_TYPES) if t not in SG.TYPES)
    assert all(lookup[1 + t] == dsp.MIDI_ENGINE_SLOT for t in SG.TYPES)
    # 2026-11-08: a removed machine's reserved type reads the MIDI machine's slot (silent; lookup16)
    assert all(lookup[1 + t] == dsp.MIDI_ENGINE_SLOT for t in dsp.RESERVED_TYPES)
    # 2026-12-18: the wide machines' slots 64..95 read 5 for good, 63 (no machine's) reads 4 (lookup16)
    from dnfw.engines.machines import WIDE_SLOTS
    assert all(lookup[1 + t] == 5 for t in WIDE_SLOTS) and lookup[1 + 63] == dsp.MIDI_ENGINE_SLOT
    assert all(v in (0, k) for k, v in enumerate(lookup[1:])
               if k not in (*WIDE_SLOTS, 63)
               and k not in dsp.SMP_TYPES and k not in dsp.MNM_TYPES and k not in dsp.RESERVED_TYPES
               and not (MG.ENABLED and k == MG.TYPE)) and max(lookup) <= 7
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
    # 2026-12-25 (7d9c8822: the voice chain and DN2_STOCKOPT's savings on by default): the chain's way in
    # (dnfw.voicechain.live.patches) and the savings' in-place rewrites of stock machine code (dnfw.waverider.stockopt;
    # their output word for word stock's: scripts/stockopt_proof.py, CLAUDE.md "Elektron's own DSP code"), each where
    # stock has the bytes it replaces
    from dnfw.voicechain import live as VC
    from dnfw.waverider import stockopt as SO
    rewrites = [(dsp.sw_to_load(sw), old, new) for sw, old, new in (VC.patches() if VC.chain_on() else [])]
    rewrites += [(SO.load_address(p.sw), p.stock, p.new) for p in SO.patches()]
    for at, old, new in rewrites:
        assert bootstream.read_span(stock7, at, len(old)) == old and bootstream.read_span(built, at, len(new)) == new
    amp += [(at, len(new)) for at, _old, new in rewrites]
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
    from dnfw.filter2 import sides                         # 2026-12-24: its right sides, with the stereo samples (zeros)
    right = [d for d in ddr if d in sides.ddr_spans()]
    assert len(right) == int(sides.on()) and all(not any(p) and sides.DDR <= a and a + len(p) <= sides.VC.DDR_LOW for _, a, p in right)
    ddr = [d for d in ddr if d not in right]
    # 2026-12-25: the voice chain's right combs' delays: loaded as zeros, or a stereo voice on a comb plays what the memory held
    # (the same day, voice-chain.md section 25: with voice 15's left delay below them, VC.DDR_LOW .. VC.RINGS_END)
    from dnfw.voicechain import live as VC
    combs = [d for d in ddr if VC.DDR_LOW <= d[1] < VC.RINGS_END]
    assert [(at, len(p), any(p)) for _, at, p in combs] == ([(VC.DDR_LOW, VC.RING_BYTES, False)] if VC.chain_on() else [])
    ddr = [d for d in ddr if d not in combs]
    from dnfw.waverider import ldprobe
    probe = [d for d in ddr if d[0].endswith("(ldprobe)")]                     # (2.0 on-demand probe: its stub, its sled)
    assert [a for _, a, _ in probe] == ([ldprobe.DDR_DEST] if ldprobe.ENABLED else [])
    assert all(0x80A00000 <= a and a + len(p) <= 0x81000000 for _, a, p in probe)   # (the VISA code window)
    ddr = [d for d in ddr if d not in probe]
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
    if dsp.CHAIN_ROOM:                                    # 2026-12-24: the voice chain's lanes, with their first values, at its end
        from dnfw.voicechain import live as VC
        lo, hi = VC.LANES - dsp.MNM_SCRATCH_L2, VC.LANES_END - dsp.MNM_SCRATCH_L2
        lanes = VC.lanes_bytes()
        assert len(lanes) <= hi - lo and scratch[lo:hi] == lanes + bytes(hi - lo - len(lanes))
        scratch[lo:hi] = bytes(hi - lo)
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
    # 2026-12-24: the interpolator's rows at the start of L1 block 2 (L2 0x200A0000 since 2026-11-12), the decimator's four and the gain
    # in L1 after the voices' decimators
    from dnfw.sampler import live as SLv
    from dnfw.sampler import program as SP
    L, tb = SLv.layout(), SP.tables_bytes()
    assert L.T["poly"] == dsp.SMP_TABLES_DM and L.T["decim"] == dsp.SMP_DTAB_DM and L.T["gain"] == dsp.SMP_DTAB_DM + 16
    l2 = {a: p for _, a, p in dsp.l2_spans()}
    assert {a: p for _, a, p in dsp.l1b2_spans()}[dsp.dm_to_load(dsp.SMP_TABLES_DM)] == tb[:SP.POLY_BYTES]
    assert SP.POLY_BYTES == dsp.SMP_TABLES_BYTES and tb[:SP.POLY_BYTES] not in l2.values()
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
    # 2026-12-25 (7d9c8822: the stereo samples and the voice chain on by default): their L2 rooms are cut from the top of
    # PERC's old span, the stereo reader's (dsp.STEREO_ROOM) first, then the chain's (dsp.CHAIN_ROOM), the loader's boot
    # part above them (dsp._ldprobe_l2_spans); not from the room below PERC
    from dnfw.sampler import stereo as ST
    from dnfw.voicechain import live as VC
    top = dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN
    rooms = {}
    if dsp.STEREO_ROOM:
        rooms[ST.l2_span(dsp.objects().get(ST.SPAN, b""))] = (top, top + dsp.STEREO_ROOM)   # (2.1: the dt2 lamp: no reader)
    if dsp.CHAIN_ROOM:
        rooms.update(dict.fromkeys(VC.l2_spans(dsp.objects()["voicechain"]),
                                   (top + dsp.STEREO_ROOM, top + dsp.STEREO_ROOM + dsp.CHAIN_ROOM)))
    assert set(rooms) <= set(data)
    for _w, at, payload in data:
        if (_w, at, payload) in low:
            assert dsp.L2_LOW[0] <= at and at + len(payload) <= dsp.L2_LOW[1]
        elif (_w, at, payload) in rooms:
            lo, hi = rooms[(_w, at, payload)]
            assert lo <= at and at + len(payload) <= hi, _w
        elif _w.endswith("(ldprobe)") or _w.startswith(("ldboot.asm", "ldrb.asm")):   # 2.0 probe, then the loader: PERC's old top 4 KB
            assert dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN <= at and at + len(payload) <= 0x200EA000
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
    assert dsp.SMP_SW == 0xBDAF00 + dsp.SMP_FREED // 2 and dsp.l2_sw_to_load(dsp.SMP_SW) == dsp.SMP_L2_LOAD   # (2.1: SMP_FREED)
    from dnfw.waverider import mdgenie
    spans = {"perc2b": 0xBD1400} if mdgenie.ENABLED else {"perc2a": 0xBCDA00, "perc2b": 0xBD1400}   # (2.0 stage 4)
    assert {n: sw for n, (_a, _s, sw) in dsp.PERC_SPANS.items()} == spans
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
    # audit F48, trial AB: entry_mark jumps on to park.asm, which does the displaced load and jumps back to the cjump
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
    if _mbx.PARK:                                                   # upstream v1.12 (audit F48): wr_mbx -> wr_park -> on
        assert ret.hex() == "063e00" + f"{dsp.PARK_SW:06x}"
        park = json.loads((SHARC / "park.json").read_text(encoding="utf-8"))
        assert int(park["load_sw"], 16) == dsp.PARK_SW
        pbe = bytes.fromhex(park["object_parcels_be"])
        po = park["instruction_offsets"]
        assert sharc_object.load_bytes(pbe[po[-2]:po[-1]]) == dsp.CALL_SITE_STOCK  # r4 = 0x268438, as stock
        ret = pbe[po[-1]:]
    from dnfw.waverider import ldprobe as _ldp, loader as _ldr
    if _ldp.ENABLED:                                                # 2.0 on-demand probe: wr_mbx -> its gate, wr_ldb -> the cjump
        assert ret.hex() == "063e00" + f"{_ldp.LDB_SW:06x}"
        lb = json.loads((SHARC / "ldboot.json").read_text(encoding="utf-8"))
        lbe = bytes.fromhex(lb["object_parcels_be"])
        lk = [k for k, (lab, _t, _g) in enumerate(_ldp.boot_program(_mbx.RETURN_SW)) if lab == "wr_ldb_sum"][0]
        assert lbe[lb["instruction_offsets"][lk - 1]:lb["instruction_offsets"][lk]].hex() == "063e001c9fbc"
    elif _ldr.ENABLED:                                              # 2.0 loader (stage 2): wr_mbx -> wr_ldrb (-> wr_ld) -> the cjump
        assert ret.hex() == "063e00" + f"{_ldr.LDR_SW:06x}"
        lb = json.loads((SHARC / "ldrb.json").read_text(encoding="utf-8"))
        lbe = bytes.fromhex(lb["object_parcels_be"])
        lk = _ldp.labels(_ldr.boot_program(_mbx.RETURN_SW))["lb_cp"]   # the boot part's out path, before its subroutines
        assert lbe[lb["instruction_offsets"][lk - 1]:lb["instruction_offsets"][lk]].hex() == "063e001c9fbc"
        lr = json.loads((SHARC / "ldr.json").read_text(encoding="utf-8"))
        lre = bytes.fromhex(lr["object_parcels_be"])
        lk = _ldp.labels(_ldr.program(_mbx.RETURN_SW))["ld_hdr"]   # the out path's last instruction, before the subroutines
        assert lre[lr["instruction_offsets"][lk - 1]:lr["instruction_offsets"][lk]].hex() == "063e001c9fbc"
    else:
        assert ret.hex() == "063e001c9fbc"                          # wr_mbx (or wr_park) ends with JUMP 0x1c9fbc, the cjump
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


def test_park_saves_what_it_writes_and_writes_only_its_state_and_the_frame_words():
    # upstream v1.12 (audit F48, trial AB): R4 (the displaced load) aside, every register park.asm writes is saved first and
    # restored; its stores go to its own L2 state or, through I0 (R12, the frame source), to the frame's machine words 37..44
    import re
    lines = _code_lines("park")
    saved = {m.group(1) for ln in lines for m in [re.match(r"DM\(0x[0-9a-f]+\) = (R\d+);", ln)] if m}
    written = {m.group(1) for ln in lines for m in [re.match(r"([RFI]\d+) =", ln)] if m}
    written = {("R" + w[1:]) if w[0] == "F" else w for w in written} - {"R4"}
    assert written - {"I0", "I4"} <= saved and {"I0", "I4"} <= written
    assert "R8 =" not in " ".join(lines) and "R12 =" not in " ".join(lines)
    lo, hi = dsp.PARK_STATE_L2, dsp.PARK_STATE_L2 + dsp.PARK_STATE_BYTES
    for ln in lines:
        m = re.match(r"DM\((0x[0-9a-f]+)\) =", ln)
        if m:
            assert lo <= int(m.group(1), 16) < hi, ln
        m = re.match(r"DM\((\d+), I0\) =", ln)
        if m:
            assert 37 <= int(m.group(1)) <= 44, ln
    # 2.0: its place is JSEND's old span (jsend.asm is at block C's top), and it acts only on R12 in the SPI2 receive ring
    assert dsp.PARK_STATE_L2 + dsp.PARK_STATE_BYTES <= dsp.PERC2B_L2_LOAD
    assert dsp.POOL_C_HI <= dsp.JSEND_L2_LOAD and dsp.JSEND_L2_LOAD + dsp.JSEND_L2_SPAN <= dsp.PI_CURVE_L2
    assert f"R0 = {dsp.PARK_R12_LO:#x};" in lines and f"R0 = {dsp.PARK_R12_HI:#x};" in lines


def _code_lines(name):
    lines = [ln.split("//", 1)[0].strip() for ln in (SHARC / f"{name}.asm").read_text().splitlines()]
    return [ln for ln in lines if ln and not ln.startswith(".") and not ln.endswith(":")]


_SMP_LOOP = r"LCNTR = R\d+, DO (wr_sm_hwend_\d+)\. UNTIL LCE;"


def _smp_names() -> tuple[str, ...]:
    """the sample machines' code: smp.asm, and (2.1) the dt2 lamp's unit, whose voice ran inline in smp.asm before"""
    from dnfw.sampler import dt2lamp as DT
    return ("smp", DT.SPAN) if DT.on() else ("smp",)


def _smp_lines() -> list[str]:
    return [ln for n in _smp_names() for ln in _code_lines(n)]


def _smp_source() -> str:
    return "".join((SHARC / f"{n}.asm").read_text(encoding="utf-8") for n in _smp_names())


_SIMD = ("BIT SET MODE1 0xA00000;", "BIT CLR MODE1 0xA00000;")


def _smp_loops() -> int:
    """the hardware loops of the sample machines' code: smp.asm's seven before 2.1; (2.1) with the dt2 lamp the engines'
    code is the lamp's unit, smp.asm keeps none, and the unit holds the seven, STRETCH's 25 (smpsr's before) and the
    stereo reader's 6 (smpst's), which this check reads now too"""
    from dnfw.sampler import dt2lamp as DT
    return 7 + 25 + 6 if DT.on() else 7


def _smp_check(lines: list[str], source: str, restored: set[str]) -> None:
    """smp.asm's LINES (SOURCE with its labels) write only what PING's tail puts back (RESTORED). Its loops: seven hardware loops, the
    sample reader's five (2026-12-24, dnfw.sampler.packed: the frames, the ticks, the decimator, a fade, a retrigger's sum) and STRETCH's
    two (2026-12-25, wr_sm_sub_st_beats, ALGO BEATS: a tick's peak and largest step, then the hit's place in it), in the firmware's own form, as PERC's before it and A2F's after it"""
    ends = [m.group(1) for ln in lines if (m := re.fullmatch(_SMP_LOOP, ln))]
    assert len(ends) == _smp_loops() == len(set(ends)), ends
    for end in ends:
        assert len(re.findall(rf"^\s*{end}\.:\s*$", source, re.M)) == 1, end
    # (2.1) the dt2 lamp's unit holds STRETCH's and the stereo reader's code too (smpsr, smpst, which this check did not
    # read before): their SIMD stretches, each BIT SET MODE1 0xA00000 (PEYEN, BDCST1) closed by its BIT CLR before the next
    simd = [ln for ln in lines if ln in _SIMD]
    assert simd == [*_SIMD] * (len(simd) // 2), simd
    for ln in (ln for ln in lines if not re.fullmatch(_SMP_LOOP, ln) and ln not in _SIMD):
        # v0.18: I0 (the DT2 decimator's coefficients), I3 (its interpolator's row) and I5 (its state): saved by PERC.
        # 2026-12-19 (af017225, the sample reader a block at a time): I0 and I3 post-modified too, which L0 = L3 = 0 allows, as
        # for the inserts (test_inserts_hand_on_to_ping_and_write_only_saved_registers); I5 stays pre-modified only, DM(k, I5),
        # which no circular buffer (L) touches. Nothing here writes an L or B register.
        # 2026-12-24: M4 too (the packed reader's step); a write beside a compute counts as one at the line's start
        for reg in re.findall(r"\b([IMLB]\d+) = ", ln):
            assert reg in restored, ln
        assert not re.search(r"\b(R1[6-9]|R[2-9]\d|F1[6-9]|USTAT|MODE1|MODE2|LCNTR)\b", ln), ln
        assert not re.search(r"DM\(I5, M", ln), ln
        assert not re.search(r"\b[LB]\d+ = ", ln), ln
        assert not re.search(r"\bCALL\b|\bDO\b|\bRTS\b", ln), ln


def test_smp_hands_on_to_the_inserts_and_writes_only_saved_registers():
    # v0.13: PERC -> the sample machines -> (2026-11-09) the inserts -> (v0.26) PING, whose tail
    # restores what PERC saved
    lines = _code_lines("smp")
    from dnfw.waverider import loader as LD
    if LD.RIFT_UNITS:                                   # (2.0, the rift lamps) through RIFT's walk, which hands on to the inserts
        assert f"JUMP {dsp.RIFT_SW:#x};" in lines and f"JUMP {dsp.INS_SW:#x};" in _code_lines("rift")
    else:
        assert f"JUMP {dsp.INS_SW:#x};" in lines
    _smp_check(_smp_lines(), _smp_source(), _ping_restores())


@pytest.mark.parametrize("planted", (
    "F12 = FLOAT R7, M5 = R0;", "M5 = R0;", "F12 = FLOAT R7, I6 = R0;", "F12 = FLOAT R7, L0 = R0;", "F0 = DM(I5, M6);",
    "LCNTR = R2, DO wr_sm_hwend_99999. UNTIL LCE;", "LCNTR = 0x20, DO wr_sm_hwend_1. UNTIL LCE;", "LCNTR = R2;", "CALL 0x1c2712;",
    "RTS;", "BIT SET MODE1 0x200000;"))
def test_smp_check_finds_a_planted_line(planted):
    source = _smp_source()
    label = "\nwr_sm_hwend_99999.:\n"                       # (the eighth loop has its end, so only their number is wrong)
    with pytest.raises(AssertionError):
        _smp_check([*_smp_lines(), planted], source + label, _ping_restores())


def test_smp_check_wants_each_loops_end_once():
    source = _smp_source()
    end = re.search(_SMP_LOOP, source).group(1)
    for wrong in (source.replace(f"\n{end}.:", "\n"), source + f"\n{end}.:\n"):
        assert wrong != source
        with pytest.raises(AssertionError):
            _smp_check(_smp_lines(), wrong, _ping_restores())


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


def _without_dual_mode(lines, loop):
    """2026-12-24 (FILTER 2 with our voice chain): LINES less the dual-data mode's switches and the hardware loops named LOOP, the firmware's
    own form (held by scripts/gate_hwrules.py and gate_hwrules_units.py). The mode is off at the start and the end, each switch is
    followed by the NOP it needs (the combs' `M3 = R7`, a register without a second lane, counts as one: the voice chain's own code, as it
    ran on the DN2 2026-12-24)"""
    import re
    on, out = False, []
    for ln, after in zip(lines, [*lines[1:], ""]):
        if ln in ("BIT SET MODE1 0x200000;", "BIT CLR MODE1 0x200000;"):
            assert (ln.split()[1] == "SET") != on and after in ("NOP;", *(("M3 = R7;",) if on else ())), (ln, after)
            on = not on
            continue
        if not re.fullmatch(rf"LCNTR = (R\d+|0x[0-9a-f]+), DO {loop}_\d+\. UNTIL LCE;", ln):
            out.append(ln)
    assert not on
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
    # 2026-12-26 (abcfast): the inserts' straight-line loops too (the input scan, the squares, the copies, the unpack)
    hw = re.compile(r"LCNTR = R\d+, DO wr_(a2f|in)_hwend_\d+\. UNTIL LCE;")
    for name in chain:
        lines = [ln for ln in _code_lines(name) if not (name in ("a2f", "inserts") and hw.fullmatch(ln))]
        if name == "f2cap" and dsp.STEREO_ROOM:             # 2026-12-24: it copies the right renders too
            lines = _without_dual_mode(lines, "wr_f2c_hwend")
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
    from dnfw.waverider import loader as LD                 # (2.0 stage 4 family 5) the pass is a unit, after the host's saves:
    unit = _code_lines(LD.span_name(LD.F2_UNITS[0])) if LD.F2_UNITS else []     # held as one text (the entry, the pass, out)
    if unit:
        out = raw.index(next(ln for ln in raw if ln.startswith("JUMP 0x")))     # the genie table's one entry
        raw = raw[:out] + [ln for ln in unit if not ln.startswith(f"JUMP {LD._label_sw('f2', LD.host_sw('f2'))['wr_f2_gnone']:#x};")] + raw[out + 1:]
    moves = {"M0", "M1", "M2", "M3", "I5"} if dsp.CHAIN_ROOM else set()     # 2026-12-24: two voices or two sides at once (filter2.sides)
    if moves:
        raw = _without_dual_mode(raw, "wr_f2_hwend")
        for m in range(4):                                  # M0..M3: kept before the pairs and before the stereo voices, put back after each
            n = 2 if dsp.STEREO_ROOM else 1
            assert raw.count(f"R0 = M{m};") == raw.count(f"M{m} = R0;") == n, m
    else:
        assert sum(1 for ln in raw if hw.fullmatch(ln)) == 1       # (2 until 2026-12-10: the comb ring's clear)
    lines = [absolute(ln) for ln in raw if not hw.fullmatch(ln)]
    set_i5 = f"I5 = {F2.BASE:#x};"
    saved = {f"R{k}" for k in range(16)} | {f"I{i}" for i in F2.SAVED_I} | {"M4"}
    head = [set_i5, f"DM({F2.SAVE_ASTAT:#x}) = ASTAT;", f"DM({F2.SAVE_M4:#x}) = M4;"] \
        + [f"DM({F2.SAVE_R + 4 * k:#x}) = R{k};" for k in range(15)] \
        + [f"DM({F2.SAVE_I + 4 * j:#x}) = I{i};" for j, i in enumerate(F2.SAVED_I)]
    assert lines[:len(head)] == head
    assert moves or lines.count(set_i5) == 1                # I5 = BASE at the entry only (with the pairs: again after a filter that uses I5)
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
            assert f"{m.group(1)}{m.group(2)}" in saved | moves, ln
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
    # (2026-12-26, abcfast) inspost.asm itself still holds no DO; the post units (CHOR, JUNO, WIDE: lamps) loop in hardware
    # since: the SHARC runner (scripts/prof_abc_runner.py, post_entry_loops_calls / post_static) finds the loop stack empty
    # and the PC stack 2 deep at every entry of the pass (20 cases x 7 blocks), the engine's CJUMP at SENDS_SITE_SW its one
    # way in, and no stock hardware loop spanning that site or the two return addresses; a unit's loop is one level, ended
    # before the pass jumps on to the sends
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
    # 2026-12-19 (b18abf6c, opt16-syn): PLAITS' SD, a mode of its shell at a time: one more, the same form, in u_plaits, a genie's
    # unit (held by scripts/gate_hwrules_units.py, as every genie's code). (2.0 stage 4) FM+'s own loops are in the dn2mk2 lamp's
    # units now. 2026-12-25 (v16, 16 voices, bit exact): FM+'s decimator (PERC's fm_decimate) as a paired pass and its sum, one
    # more; v16-b's PLAITS re-codes (ADD, SD, MDAL) three more in u_plaits; DRUM's metal (hats, cymbal) two in u_drum, the same form.
    # Those 30 only, each where it is counted here: any other DO, CALL or RTS still fails.
    from dnfw.waverider import syngenie as SG
    units = {n: _code_lines(n) for n in map(SG.span, SG.UNITS)}
    # (2.0 stage 4) MACHINEDRUM's own loops moved with its render code into MD-R's unit (u_mdr): counted with PERC's
    from dnfw.waverider import mdgenie as MG
    units = {"perc": lines, **units, **({n: _code_lines(n) for n in ("u_mdr", "u_mde")} if MG.ENABLED else {})}
    loops = {n: [ln for ln in code if re.search(r"\bDO\b", ln)] for n, code in units.items()}
    assert {n: len(at) for n, at in loops.items() if at} == {"perc": 11, "u_mdr": 11, "u_fmpar": 2, "u_plaits": 4, "u_drum": 2}, loops
    assert all(re.fullmatch(r"LCNTR = R\d+, DO wr_pk_hwend_\d+\. UNTIL LCE;", ln) for at in loops.values() for ln in at), loops
    assert not any(re.search(r"\bCALL\b|\bRTS\b", ln) for code in units.values() for ln in code)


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
    from dnfw.sampler import dt2lamp      # (2.1) with the engines' lamp, STRETCH and the stereo reader are its unit's
    smp = ("smp",) if dt2lamp.on() else ("smp", "smpsr", *(("smpst",) if dsp.STEREO_ROOM else ()))      # STRETCH; 2026-12-24: the stereo sample reader (dnfw.sampler.stereo)
    for name in (*perc, *smp, "ping", "pvmix", "block_count"):
        ranges = [span(n) for n in (perc if name in perc else smp if name in smp else (name,))]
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


def test_the_voice_order_words_stay_in_the_l2_scratch_on_this_line():
    """upstream v1.13 (audit pass 19) moves KEYS .. SMP_I to L1 (perc.program.ORD_L1, dsp.ORD_DM 0x2e0600). This line
    keeps them in the Monomachine L2 scratch (the merge of v1.13, 2026-12-21): its mnm_ages reaches the CUM sums and the
    RESTS by offset from the keys and costs, and 0x2e0600.. is PERC's exp2 table here. Every address the program uses
    for them is the scratch's own word"""
    from dnfw.perc import program as PP
    from dnfw.perc import live as PL
    assert not PP.ORD_L1 and PP.ORD_DM == dsp.ORD_DM
    L = PL.layout()
    for off in (PP.MNM_KEYS_OFF, PP.MNM_COSTS_OFF, PP.ORDER_OFF, PP.RANK_U, PP.RANK_N, PP.PERC_I, PP.SMP_I):
        assert PP.ordw(L, off) == dsp.MNM_SCRATCH_L2 + off
    assert PP.ORDER == PP.ordw(L, PP.ORDER_OFF) and PP.SMP_I_ADDR == PP.ordw(L, PP.SMP_I)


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
    shipped, base = MDK.tables_bytes_base(), L.md.T[MDK.SHIPPED]    # (2.0 probe: its payload ships after the tables)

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


def test_ldprobe_loops_store_and_count():
    """2.0 load probe (probe 3, 2026-12-12): main's copy and zero loops store and count. Until probe 3 a comment at the end of
    m_copy's line swallowed its store and its count, and the DSP stopped on the DN2 at the first copy (scripts/sharc_ldprobe_step.py
    runs main in the SHARC runner too)"""
    from dnfw.waverider import ldprobe as _ldp
    if not _ldp.ENABLED:
        return
    prog = _ldp.main_program()
    at = {lab: k for k, (lab, _t, _g) in enumerate(prog) if lab}
    assert [t for _l, t, _g in prog[at["m_copy"]:at["m_copy"] + 4]] == [
        "R0 = DM(I0, M6);", "DM(I4, M6) = R0;", "R2 = R2 - 1;", "IF NE JUMP {t};"]
    assert [t for _l, t, _g in prog[at["m_zl"]:at["m_zl"] + 3]] == ["DM(I4, M6) = R0;", "R2 = R2 - 1;", "IF NE JUMP {t};"]
    src = [ln.strip() for ln in (SHARC / "ldmain.asm").read_text().splitlines()]
    k = src.index("m_copy.:")
    assert src[k + 1:k + 3] == ["R0 = DM(I0, M6);", "DM(I4, M6) = R0;"]


def test_ldprobe_calls_are_direct():
    """2.0 load probe (probe 4, 2026-12-12): main calls each place with a direct CALL, never `CALL (Mx, Iy)`: selas writes
    that line's 32-bit form as a JUMP (LA) on the SHARC+ (it pops the PC stack), so probe 3's places returned two levels up
    and no result row was stored, on the DN2 and in the runner alike. The routine leaves R2 alone (main's least warm time)."""
    from dnfw.waverider import ldprobe as _ldp
    if not _ldp.ENABLED:
        return
    prog = _ldp.main_program()
    texts = [t for _l, t, _g in prog]
    assert not [t for t in texts if _ldp.INDIRECT_CALL.search(t)]
    assert _ldp.check_branches([(None, "CALL (M14, I12);", None)], [0], 4) == ["INDIRECT-CALL: CALL (M14, I12);"]
    for sw in _ldp.call_places():
        assert f"CALL {sw:#x};" in texts
    src = [ln.strip() for ln in (SHARC / "ldmain.asm").read_text().splitlines()]
    assert not [ln for ln in src if _ldp.INDIRECT_CALL.search(ln)]
    routine = [ln.strip() for ln in _ldp.routine_text().splitlines()]
    assert not [ln for ln in routine if ln.startswith("R2") or "R2;" in ln]


def test_loader_library_format():
    """2.0 loader (dnfw.waverider.loader): the library as wr_ld reads it (format 3, load on use): its header and sum; each
    record on 32 B in DDR (zero words before it); each unit's header (its genie word, its code = the assembled unit, word
    for word, and that code's sum, its relocation count); each patch a whole word inside a dispatch table; the record is
    the lamp's (lamp_record)"""
    from dnfw.waverider import loader as LD
    from dnfw.waverider import lou
    if not LD.ENABLED:
        return
    from dnfw.inserts import design as D
    ws = LD.library_words()
    assert ws[:3] == [LD.LIB_MAGIC, LD.VERSION, len(LD.all_units())] and ws[3] == len(ws) - LD.LIB_HDR
    assert ws[4] == sum(ws[LD.LIB_HDR:]) & 0xFFFFFFFF and 0 < ws[3] <= LD.max_body_words()
    assert LD.library() == struct.pack(f"<{len(ws)}I", *ws)
    from dnfw.waverider import syngenie as SG
    types = {t: SG.unit(u) for u, t in {**LD.MACHINE_GENIES, **SG.ENGINES,   # (2.0 stage 4) and the wishes lamp's engines
                               **{n: LD.RIFT_TYPE[n] for n in LD.RIFT_UNITS}}.items()}   # and the rift lamp's
    at = LD.LIB_HDR
    for k, name in enumerate(LD.all_units()):
        pad = LD.pad_words(LD.lib_ddr() + 4 * at)
        assert ws[at:at + pad] == [0] * pad
        at += pad
        magic, mach, _place, n, p, csum, r = ws[at:at + 7]
        code = LD._words(LD._w4(LD._obj(LD.span_name(name))))
        # an insert genie's header names INS_GENIE_ID + its type; a machine genie's its genie word (lou.genie_word:
        # MACH_ID + its type, its part), whose type is the unit's in MACHINE_GENIES
        from dnfw.waverider import mdgenie as MG
        types[MG.TYPE] = MG.UNITS[mach >> lou.PART_SHIFT] if LD.is_md(k) else None   # (2.0 stage 4) a part's unit
        if LD.is_dt2(k):                                # (2.1) the sample engines' lamp: ONESHOT's type (dt2lamp.KEY_TYPE)
            types[lou.key_of(mach)] = name
        # (stage 4 family 4) an A2 model's lou.FILT_KEY + its ColdFire filter type
        from dnfw.engines.analog2.filters import design as AD
        who = (LD.F2_UNITS[0] if LD.is_f2(k) and mach == lou.genie_word(lou.F2_KEY)   # (family 5) FILTER 2: lou.F2_KEY
               else LD.CMP3_UNITS[0] if LD.is_cmp3(k) and mach == lou.genie_word(lou.CMP3_KEY)   # (2.2.0) CMP3: lou.CMP3_KEY
               else AD.TYPES.get(mach - lou.FILT_KEY) if LD.is_filter(k) else D.NAMES[mach - LD.INS_GENIE_ID] if LD.is_insert(k)
               else types.get(lou.key_of(mach)))
        assert (magic, who, mach) == (LD.UNIT_MAGIC, name, LD.genie_id(k))
        assert ws[at + LD.UNIT_HDR:at + LD.UNIT_HDR + n] == code and csum == sum(code) & 0xFFFFFFFF
        lookup = (not LD.is_insert(k) and not LD.is_rift(k) and not LD.is_dt2(k)        # a type's lookup word, last (2.1: the
                  and (not LD.is_md(k) or name == MG.RENDER))                             # dt2 lamp: smp.asm's site only)
        assert len(LD.unit_steps(k)) + lookup <= p <= LD.MAX_PATCHES
        pts = ws[at + LD.UNIT_HDR + n:at + LD.UNIT_HDR + n + 3 * p]
        for j in range(p):
            addr, mask, value = pts[3 * j:3 * j + 3]
            assert any(lo <= addr < hi for lo, hi in LD.table_ranges()) and addr % 4 == 0
            assert value & mask == 0 and mask != 0xFFFFFFFF
        rec = LD.lamp_record(k)
        # (plugins.md 10.9) a unit with areas: its record carries its data references among the relocations, then its areas' words
        from dnfw.waverider import reloc
        areas, refs = LD.unit_areas(k)
        assert r == len(LD.relocs(k)) + len(refs)
        assert len(rec) == LD.UNIT_HDR + n + 3 * p + r + len(reloc.areas_words(areas)) and ws[at:at + len(rec)] == rec
        at += len(rec)
    assert at == len(ws)


def test_loader_patches_point_the_tables_at_the_units():
    """the patches, applied to the dispatch tables as assembled, turn exactly the unit's machine's entry of each of the four
    tables into a 48-bit JUMP to the unit's entry for that step; nothing else changes"""
    from dnfw.image import sharc_object
    from dnfw.md import voice as V
    from dnfw.waverider import loader as LD
    if not LD.ENABLED:
        return
    sws = {"perc": dsp.PERC_SW, **{n: sw for n, (_a, _s, sw) in dsp.PERC_SPANS.items()}}
    for k, name in enumerate(LD.UNITS):
        mach = V.genie_index(LD.MACHINE_GENIES[name])   # (item 7) its genie slot's entries, not the built-in's
        assert V.ALL[mach].UNIT == name and mach != [M.NAME for M in V.ALL].index(name)
        ents = LD.unit_entries(k)
        assert all(LD.ddr_sw(LD.unit_places()[k][0]) <= sw < LD.ddr_sw(LD.unit_places()[k][1]) for sw in ents.values())
        mem = {}
        for span in {s for _sw, s in LD.table_entries().values()}:
            obj = sharc_object.load_bytes(bytes.fromhex(json.loads((SHARC / f"{span}.json").read_text())["object_parcels_be"]))
            base = LD.l2_dm(sws[span])
            mem.update({base + 4 * w: struct.unpack_from("<I", obj, 4 * w)[0] for w in range(len(obj) // 4)})
        new = dict(mem)
        *jumps, look = LD.patches(k)                    # (item 7) the last: its type's word in the machine lookup
        assert look == (LD.lookup_dm(LD.MACHINE_GENIES[name]), 0, LD.LOOKUP_ON)
        for addr, mask, value in jumps:
            new[addr] = new[addr] & mask | value
        changed = {a for a in mem if mem[a] != new[a]}
        for step, (tsw, span) in LD.table_entries().items():
            at = LD.l2_dm(tsw + 3 * mach)               # the entry's 6 bytes in memory order (parcels swapped)
            window = range(at & ~3, (at & ~3) + 8, 4)
            got = b"".join(struct.pack("<I", new[a]) for a in window)[at % 4:at % 4 + 6]
            old = b"".join(struct.pack("<I", mem[a]) for a in window)[at % 4:at % 4 + 6]
            assert sharc_object.load_bytes(old)[:2] == b"\x06\x3e", step           # an absolute JUMP was there
            assert got == sharc_object.load_bytes(bytes.fromhex(f"063e00{ents[step]:06x}")), step
            changed -= set(window)
        assert not changed


def test_unit_link_ranges_are_packed_inside_the_pool_window():
    """(2.0, 2026-12-16) every unit's link range inside the pool's window [POOL_DM, POOL_DM + POOL_BYTES), none over
    another, each unit's code inside its room (the merged build's 17th unit, MD-R, was linked at POOL_DM + 16 x 64 KB,
    outside: wr_ld's index refused the library); and the check itself refuses a range outside or over another"""
    from dnfw.waverider import loader as LD
    if not LD.ENABLED:
        return
    ranges = LD.unit_places()
    assert ranges[0][0] == LD.POOL_DM and all(a[1] == b[0] for a, b in zip(ranges, ranges[1:]))
    assert ranges[-1][1] <= LD.POOL_DM + LD.POOL_BYTES and LD.pool_room_left() >= 0
    for k, name in enumerate(LD.all_units()):
        lo, hi = ranges[k]
        assert lo % LD.UNIT_ALIGN == 0 and LD.unit_record(k)[2] == lo
        assert 4 * LD.unit_record(k)[3] <= hi - lo, name
    outside = [*ranges[:-1], (LD.POOL_DM + LD.POOL_BYTES, LD.POOL_DM + LD.POOL_BYTES + LD.UNIT_ALIGN)]
    with pytest.raises(LD.PlaceError):
        LD.check_places(outside)
    if len(ranges) > 1:
        over = [ranges[0], (ranges[0][0], ranges[0][1]), *ranges[2:]]
        with pytest.raises(LD.PlaceError):
            LD.check_places(over)


def test_insert_genie_table():
    """(2.0 stage 3) inserts.asm's genie table: for each insert genie (design.GENIE = loader.INS_UNITS) and step, a 48-bit
    JUMP to wr_in_gnone (back through C['gl']) as assembled; the pre pass jumps to each entry once, its return address
    in C['gl'] (no CALL: the chain keeps off the PC stack), and nothing else jumps into the table; RECT's patches turn exactly its two entries into JUMPs to its unit's entries (inside its place), and the
    loader's last dispatch range is the table, whole words. (Stage 4 family 2) the same for inspost.asm's table (CHOR, WIDE,
    JUNO: wr_ip_gnone returns through I12), the range before the last; (family 4) a2f.asm's (the A2 models: wr_a2f_gnone
    returns through HALF_RET), the range before that"""
    from dnfw.inserts import design as D
    from dnfw.waverider import loader as LD
    if not (LD.ENABLED and D.GENIE):
        return
    assert tuple(D.NAMES[t] for t in D.GENIE) == LD.INS_UNITS == LD.VOICE_UNITS + LD.POST_UNITS + LD.BUS_UNITS
    ranges = LD.table_ranges()
    i0 = LD.ins_range_at()                               # (the hosts' tables end with the insert pass's; RIFT's walk follows)
    for host, rng in (("inserts", ranges[i0]), ("inspost", ranges[i0 - 1]), ("a2f", ranges[i0 - 2]), ("f2", ranges[i0 - 3]),
                      *((n.lower(), ranges[i0 - 4 - i]) for i, n in enumerate(LD.BUS_UNITS))):
        if LD.HOSTS[host][1]:
            _genie_table(host, rng)
    from dnfw.inserts import program as P
    src = (SHARC / "inserts.asm").read_text()
    back = [ln.split("//")[0].strip() for ln in src.split("wr_in_gnone.:", 1)[1].splitlines()[1:4]]
    assert back == [f"R12 = DM({P.C['gl']:#x});", "I12 = R12;", "JUMP (M14, I12);"]
    if LD.POST_UNITS:
        post = (SHARC / "inspost.asm").read_text()
        assert post.split("wr_ip_gnone.:", 1)[1].splitlines()[1].split("//")[0].strip() == "JUMP (M14, I12);"
    import re as _re
    for name in LD.VOICE_UNITS:                          # (item 6) every genie's unit: RECT, FLNG, FILT
        unit = (SHARC / f"{LD.span_name(name)}.asm").read_text()
        steps = LD.ins_steps(name)
        assert "CALL" not in unit and "RTS" not in unit and unit.count("JUMP (M14, I12);") >= len(steps), name
        # (item 2) the unit reaches the base's code only through the ABI table (design.ABI_DSP), each entry a JUMP to its
        # service: every jump of the unit goes to a label of the unit itself or to a wr_in_abi_* entry
        targets = set(_re.findall(r"JUMP 0x[0-9a-f]+;\s*// -> (\w+)\.", unit))
        own = set(_re.findall(r"^(\w+)\.:", unit, _re.M))
        assert any(x.startswith("wr_in_abi_") for x in targets), name
        assert all(x in own or x.startswith("wr_in_abi_") for x in targets), (name, targets - own)
        if LD.COUNT and name in LD.COUNTED:              # (D5) its run count at the head of its "run" step (the first 8)
            head = unit.split(f"{LD.ins_entry_label(name, 'run')}.:", 1)[1].splitlines()[1:4]
            assert [ln.split("//")[0].strip() for ln in head] == LD.genie_count_lines(name), name
    for name in LD.POST_UNITS:                           # (stage 4) a post genie's unit: its own labels, or the base's leaves
        unit = (SHARC / f"{LD.span_name(name)}.asm").read_text()
        assert "CALL" not in unit and "RTS" not in unit and unit.count("JUMP (M14, I12);") >= 1, name
        targets = set(_re.findall(r"JUMP 0x[0-9a-f]+;\s*// -> (\w+)\.", unit))
        own = set(_re.findall(r"^(\w+)\.:", unit, _re.M))
        assert all(x in own or x.startswith("wr_ip_sub_") for x in targets), (name, targets - own)
    if LD.FILT_UNITS:                                    # (family 4) the A2 models: none returns through HALF_RET
        from dnfw.engines.analog2.filters import program as AP
        a2f = (SHARC / "a2f.asm").read_text()
        back = [ln.split("//")[0].strip() for ln in a2f.split("wr_a2f_gnone.:", 1)[1].splitlines()[1:4]]
        assert back == [f"I12 = DM({AP.HALF_RET:#x});", "NOP;", "JUMP (M14, I12);"], back
        for name in LD.FILT_UNITS:                       # a model's unit: its own labels only, back through HALF_RET
            unit = (SHARC / f"{LD.span_name(name)}.asm").read_text()
            assert "CALL" not in unit and "RTS" not in unit and f"I12 = DM({AP.HALF_RET:#x});" in unit, name
            targets = set(_re.findall(r"JUMP 0x[0-9a-f]+;\s*// -> (\w+)\.", unit))
            own = set(_re.findall(r"^(\w+)\.:", unit, _re.M))
            assert targets <= own, (name, targets - own)
    if LD.F2_UNITS:                                      # (family 5) FILTER 2's unit: its own labels, back to wr_f2_gnone
        from dnfw.filter2 import program as FP
        f2h = (SHARC / "f2.asm").read_text()
        gnone = LD._label_sw("f2", LD.host_sw("f2"))[FP.GNONE]
        unit = (SHARC / f"{LD.span_name(LD.F2_UNITS[0])}.asm").read_text()
        assert "CALL" not in unit and "RTS" not in unit and f"JUMP {gnone:#x};" in unit
        assert f2h.split(f".GLOBAL {FP.GNONE}.;", 1)[0].rstrip().endswith(f"// -> {FP.GNONE}.")   # (the table's one entry)
        targets = set(_re.findall(r"JUMP 0x[0-9a-f]+;\s*// -> (\w+)\.", unit))
        own = set(_re.findall(r"^(\w+)\.:", unit, _re.M))
        assert targets <= own, targets - own
    for svc in D.ABI_DSP:
        body = src.split(f"wr_in_abi_{svc}.:", 1)[1].splitlines()[1]
        assert body.split("//")[1].strip() == ("-> wr_in_gnone." if svc == "none" else f"-> wr_in_sub_{svc}."), svc


def _genie_table(host: str, rng: tuple[int, int]) -> None:
    """HOST's genie table as assembled, and each of its genies' patches inside RNG, turning only its entries"""
    from dnfw.image import sharc_object
    from dnfw.waverider import loader as LD
    pre, names = LD.HOSTS[host]
    src = (SHARC / f"{host}.asm").read_text()
    at0 = LD.host_sw(host)
    labs = LD._label_sw(host, at0)
    at, n = LD.gtab_sw(host)
    assert n == sum(len(LD.ins_steps(x)) for x in names) and rng == (LD.l2_dm(at) & ~3, (LD.l2_dm(at + 3 * n) + 3) & ~3)
    be = bytes.fromhex(json.loads((SHARC / f"{host}.json").read_text())["object_parcels_be"])
    for name in names:
        k = LD.unit_index(name)
        ents = LD.unit_entries(k)
        assert all(LD.ddr_sw(LD.unit_places()[k][0]) <= sw < LD.ddr_sw(LD.unit_places()[k][1]) for sw in ents.values())
        for step in LD.ins_steps(name):
            sw = labs[LD.gtab_label(name, step)]
            off = 2 * (sw - at0)
            assert be[off:off + 6] == bytes.fromhex(f"063e00{labs[f'wr_{pre}_gnone']:06x}"), (name, step)
            # (family 5) f2.asm's one entry is reached by falling through from wr_f2's saves, not by a JUMP
            assert src.count(f"JUMP {sw:#x};") == (0 if host in LD.FALL_HOSTS else 1)
        obj = sharc_object.load_bytes(be)
        base = LD.l2_dm(at0)
        new = bytearray(obj)
        for addr, mask, value in LD.patches(k):
            w = struct.unpack_from("<I", obj, addr - base)[0]
            struct.pack_into("<I", new, addr - base, w & mask | value)
        changed = [i for i in range(0, len(obj), 4) if obj[i:i + 4] != new[i:i + 4]]
        lo, hi = rng
        assert changed and all(lo <= base + i < hi for i in changed)
        swapped = sharc_object.load_bytes(bytes(new))       # back to parcels: each entry a JUMP to the unit's entry
        for step in LD.ins_steps(name):
            off = 2 * (labs[LD.gtab_label(name, step)] - at0)
            assert swapped[off:off + 6] == bytes.fromhex(f"063e00{ents[step]:06x}"), step


def test_loader_in_the_image():
    """the boot part alone in the probe's L2 span (zeros after it, where it copies wr_ld); the L1 part, wr_ld and the library ship
    in the tables, in that order; mbx.asm's exit jumps to the boot part; the units are in no boot-stream span; no register-indirect
    CALL and no immediate add (SHARC compute takes no 32-bit operand)"""
    from dnfw.waverider import ldprobe, loader as LD
    if not LD.ENABLED:
        return
    assert not ldprobe.ENABLED
    spans = [s for s in dsp.l2_spans() if s[1] == LD.LDR_DM]
    assert len(spans) == 1 and len(spans[0][2]) == LD.LDR_SPAN
    from dnfw.md import core as md_core
    base = len(md_core.tables_bytes_base())
    # (the library: the ColdFire's, after them; M2 lamps.c). Item 2: the base id last, so the key covers the bound spans
    shipped = LD.l1_image() + LD.body_image() + LD.x2_image() + LD.base_id()   # (x2: ldr2, load on use)
    assert md_core.tables_bytes()[base:] == shipped
    from dnfw.sampler import machines as SM                # the tables end there; (2026-12-20) the library has its own store
    assert LD.tables_end_ddr() == dsp.SMP_POOL_DDR + SM.TABLE_AREA + len(md_core.tables_bytes())
    assert LD.lib_ddr() == dsp.SMP_POOL_DDR + SM.LIB_AREA
    assert LD.base_id()[:4] == LD.BASE_ID_MAGIC.to_bytes(4, "little") and len(LD.base_id()) == LD.BASE_ID_BYTES
    boot = LD._w4(LD._obj("ldrb"))
    assert spans[0][2] == boot + bytes(LD.LDR_SPAN - len(boot)) and len(boot) + LD.LDR_TAIL <= LD.BOOT_ROOM
    from dnfw.waverider import mbx as _mbx                 # (upstream v1.12: mbx.asm -> park.asm -> the boot part)
    if _mbx.PARK:
        assert f"JUMP {dsp.PARK_SW:#x};" in (SHARC / "mbx.asm").read_text()
        assert f"JUMP {LD.LDR_SW:#x};" in (SHARC / "park.asm").read_text()
    else:
        assert f"JUMP {LD.LDR_SW:#x};" in (SHARC / "mbx.asm").read_text()
    assert not [d for d in dsp.ddr_spans() if LD.POOL_DM <= d[1] < LD.POOL_DM + LD.POOL_BYTES]
    for prog in (LD.program(0x1C0000), LD.l1_program(), LD.boot_program(0x1C0000)):
        texts = [t for _l, t, _g in prog]
        assert not [t for t in texts if ldprobe.INDIRECT_CALL.search(t)]
        assert not [t for t in texts if re.search(r"R\d+ = R\d+ [-+] (0x)?\d", t) and not t.endswith("+ 1;")
                    and not t.endswith("- 1;")]


def test_base_id_masks_the_key():
    """(item 2) the base id hashes the bound spans with exactly one line masked, PERC's READY check holding the base key
    (else the key would cover itself), and that line holds this build's key"""
    from dnfw.md import core as md_core
    from dnfw.waverider import loader as LD
    if not LD.ENABLED:
        return
    hits = [(n, ln) for n in LD.bound_spans() for ln in (SHARC / f"{n}.asm").read_text().splitlines()
            if md_core.BASE_KEY_NOTE in ln]
    assert len(hits) == 1 and hits[0][0] == "perc", hits
    from dnfw.perc.dsl import imm
    assert hits[0][1].split("//")[0].strip() == f"R12 = {imm(md_core.table_sum())};", hits[0][1]
