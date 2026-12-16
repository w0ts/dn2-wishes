"""The SHARC's L1 / L2 claims (docs/research/coldfire/memory-map.md "DSP optimisation claims 2026-11-12") as data, and three checks:
every claim disjoint from every other; every module-level L1 / L2 address constant of dnfw inside a claim that names
its module (or the constant itself, for dnfw.waverider.dsp); every span dsp.py loads starting inside a claim that takes
spans. A new area, or one placed inside another owner's room, fails here until its claim is added.

2026-11-12: the L1 "hole" F3 was allotted although inserts.bus.FD_L1 (the bus FDN8 stores, a run-time area outside
dsp.py) filled it; this file is what would have caught it."""

from __future__ import annotations

import importlib
import pkgutil

import pytest

import dnfw
from dnfw.waverider import dsp

ALIAS = 0x28000000
L1 = (dsp.REGION[0], dsp.DM_CACHE_16K)            # our L1 room: REGION and the gap below the DM cache
L2 = (dsp.L2_IMAGE_END, dsp.L2_NOCACHE)           # L2 above the stock image, below the non-cacheable window
L1B2 = (0x300000, 0x31C000)                       # 2026-11-16: L1 block 2 below its PM cache (nothing stock's loaded)

# (name, lo, hi, owners, spans): owners are module names (any constant of theirs may lie inside) or, for
# dnfw.waverider.dsp, "dnfw.waverider.dsp.NAME" (that constant only); spans: dsp.py may load a span starting here
CLAIMS = [
    # L1 block 2 (2026-11-16; 0x300000..0x301A80 is the SHARC runner harness's frame, never in a build)
    ("the P-I delay lines (and VO-6's ring), 16 slots x 6 KB", 0x302000, 0x31A000,
     ("dnfw.waverider.dsp.MD_DELAY_L1", "dnfw.waverider.dsp.MD_DELAY_L1_END"), False),
    # 2026-11-22: FILTER 2 (dnfw.filter2): its state, PAR input, scratch and save area (2026-11-23: its code left for
    # L2, below; 0x31A000..0x31B000 free)
    # 2026-11-28 (four slots): the inserts' per-record state; 2026-11-29 (swap-fast): a slot's block in L1 and PRE_TAB
    ("the inserts' state, a slot's block, PRE_TAB", 0x31A000, 0x31A8C0, ("dnfw.inserts.program",), True),
    # 2026-12-07 (fix5auto): a fresh instance's first pass: a copy of the block (32 floats)
    ("the inserts' fresh-pass scratch, XBUF", 0x31A8C0, 0x31A940, ("dnfw.inserts.program",), True),
    ("FILTER 2's data", 0x31B000, 0x31C000, ("dnfw.filter2.design", "dnfw.filter2.program"), True),
    # L1 block 1, REGION
    ("a2f state", 0x2DD600, 0x2DDE00, ("dnfw.engines.analog2.filters.program", "dnfw.waverider.dsp.A2F_STATE_DM"), True),
    ("save area, PERC scratch, guard, idle", 0x2DDE00, 0x2DE180,
     ("dnfw.perc.program", "dnfw.perc.guard", "dnfw.waverider.dsp.STATE_DM", "dnfw.waverider.dsp.PERC_SCRATCH_DM",
      "dnfw.waverider.dsp.IDLE_STATE_DM", "dnfw.waverider.dsp.TWIN_FLAG_DM",
      # 2026-11-21: block_count.asm's block count (its own word, 0x2de118, written there each block); the MD voices
      # read it (dnfw.md.voice, live note-start knobs 7155f643)
      "dnfw.md.core.BLOCKS_WORD",
      # 2026-11-28: the debug monitor's DSP mailbox keeps its saves and the last request served in 0x2de150..0x2de164 (dnfw.waverider.mbx)
      "dnfw.waverider.mbx.SAVE_R9", "dnfw.waverider.mbx.SAVE_R10", "dnfw.waverider.mbx.SAVE_I0", "dnfw.waverider.mbx.SAVE_I1",
      "dnfw.waverider.mbx.SAVE_R11", "dnfw.waverider.mbx.LAST"), True),
    ("PERC state", 0x2DE180, 0x2DEA00, ("dnfw.waverider.dsp.PERC_STATE_DM",), True),
    ("idle_load code", 0x2DEA00, 0x2DEB80, ("dnfw.waverider.dsp.IDLE_DM",), True),
    # 1.1.1 (upstream v1.05, audit F28): page_slip.asm in idle_load's old padding (upstream's 0x2ded80 is entry_mark's)
    ("page_slip code", 0x2DEB80, 0x2DEC00, ("dnfw.waverider.dsp.SLIP_DM",), True),
    ("block_count code", 0x2DEC00, 0x2DED00, ("dnfw.waverider.dsp.COUNT_DM",), True),
    ("entry_mark code", 0x2DED00, 0x2DEE00, ("dnfw.waverider.dsp.EMARK_DM",), True),
    ("machine lookup", 0x2DEE00, 0x2DEF00, ("dnfw.waverider.dsp.LOOKUP16_DM",), True),
    ("sample machines' state", 0x2DEF00, 0x2DF700, ("dnfw.waverider.dsp.SMP_STATE_DM",), True),
    ("sample machines' scratch", 0x2DF700, 0x2DF800,     # v0.52 merge: the recorder's GAIN words rgain/rgfac too
     ("dnfw.waverider.dsp.SMP_SCRATCH_DM", "dnfw.waverider.dsp.REC_GAIN_DM", "dnfw.sampler.machines"), True),
    ("recorder staging", 0x2DF800, 0x2DF880, ("dnfw.sampler.machines", "dnfw.waverider.dsp.SMP_STAGE_DM"), True),
    ("fast link", 0x2DF880, 0x2DFD80, ("dnfw.sampler.machines", "dnfw.waverider.dsp.SMP_LINK_DM"), True),
    ("decimators", 0x2DFD80, 0x2E0080, ("dnfw.waverider.dsp.SMP_DEC_DM",), True),
    # opt-samples: the decimator + LEV gain table (0x2E0080..0x2E0094), the taps line (switch 0x2E0098, tag 0x2E009C,
    # its words to 0x2E0100)
    ("opt-samples' sample reader", 0x2E0080, 0x2E0100,
     ("dnfw.sampler", "dnfw.waverider.dsp.SMP_DTAB_DM", "dnfw.waverider.dsp.SMP_LINE_DM"), False),
    ("SLICE / GRID relatch", 0x2E0100, 0x2E0200, ("dnfw.sampler.program", "dnfw.waverider.dsp.W2_RND_DM"), False),
    # 2026-11-28 (the debug monitor's DSP peek): L1's unclaimed 768 B before ping.asm
    ("mbx.asm (the debug monitor's DSP peek)", 0x2E0200, 0x2E0500,
     ("dnfw.waverider.mbx", "dnfw.waverider.dsp.MBX_DM",
      # 2026-12-12: the answer's units, DUE and register staging, out of the link's receive buffer (sampler.machines)
      "dnfw.waverider.dsp.MBX_DATA_DM", "dnfw.sampler.machines.MBX_UNITS", "dnfw.sampler.machines.MBX_DUE",
      "dnfw.sampler.machines.MBX_RAW"), True),
    ("ping code (the shared tail) + its 128 B", 0x2E0500, 0x2E0640, ("dnfw.waverider.dsp.PING_CODE_DM",), True),
    ("F1: opt-synths' PERC exp2 copy", 0x2E0640, 0x2E0E44, ("dnfw.waverider.dsp.PERC_EXP2_DM",), True),
    ("F1: ANALOG 2's PARA chords (plaits16; main, the arbiter, 2026-11-15; one voice, F1's tail, 2026-11-16)",
     0x2E0E44, 0x2E1000,
     ("dnfw.engines.analog2.para", "dnfw.waverider.dsp.PARA_DM"), False),
    ("trackbuf code + its 128 B", 0x2E1000, 0x2E1200, ("dnfw.waverider.dsp.TRACKBUF_CODE_DM",), True),
    ("F2: opt-mnm's DPRO interp table", 0x2E1200, 0x2E1700, ("dnfw.mnm", "dnfw.waverider.dsp"), True),
    ("F2: the inserts' per-type skip counts, each pass's room (opt-host, round 13)", 0x2E1700, 0x2E1750,
     ("dnfw.perc.guard", "dnfw.waverider.dsp.INS_TSKIP_DM"), True),
    ("F2: the bus XDLY instances' stores (opt-inserts, lever 5, 2026-11-13)", 0x2E1750, 0x2E1980,
     ("dnfw.inserts.bus",), True),
    ("F2: PERC's constant pool, I6 at its middle while PERC runs (dsp-room, 2026-11-21; 112 words at the combined-67 merge)", 0x2E1980, 0x2E1B40,
     ("dnfw.perc.cpool", "dnfw.waverider.dsp.PERC_POOL_DM"), True),
    # 2026-11-20 (claude/drum-ampsw; F2's tail, unclaimed until then): AMP ON/OFF's words, scratch buffer, kept pointers
    ("F2: AMP ON/OFF's data (dnfw.waverider.ampsw)", 0x2E1B40, 0x2E1C00,
     ("dnfw.waverider.ampsw", "dnfw.waverider.dsp.AMPSW_DATA_DM"), False),
    ("the stock track buffers in L1", 0x2E1C00, 0x2E2500,
     ("dnfw.waverider.dsp.TRACKAUX_DM", "dnfw.waverider.dsp.TRACKBUF_DM"), True),
    ("F4: SIMD voice pairs' words and snapshots (the arbiter, 2026-11-12)", 0x2E2500, 0x2E3000,
     ("dnfw.perc.pairs",), True),
    ("the inserts' state", 0x2E3000, 0x2E3A40, ("dnfw.inserts.program", "dnfw.inserts.design",
                                                 "dnfw.waverider.dsp.INS_STATE_DM"), True),
    ("the stereo inserts' state", 0x2E3A40, 0x2E4050, ("dnfw.inserts.post", "dnfw.waverider.dsp.POST_STATE_DM"), True),
    ("the bus FDN8 instances' stores (run time)", 0x2E4050, 0x2E4C70, ("dnfw.inserts.bus",), False),
    # 2026-11-22 (HALF): TRANSIENT, FDN8's block only, written before read (dnfw.fdn8.stages: X S F, program.BUF_L1;
    # XDLY's x / xb, xdly.program._xx, borrow them while XDLY runs; HALF's decimator sums and output in F / S)
    ("FDN8's block buffers (transient)", 0x2E4C70, 0x2E5170, ("dnfw.fdn8", "dnfw.xdly"), False),
    ("the Monomachine render scratch (opt-inserts: IN transient in the post pass)", 0x2E5400, 0x2E6100,
     ("dnfw.waverider.dsp.MNM_RENDER_DM", "dnfw.inserts.post", "dnfw.inserts.bus", "dnfw.sampler.program"), False),   # post.LINE, bus.UNIT_L1, the circular-buffer probe's PROBE_BUF (read only)
    ("TB303's constants table KTAB (opt-synths, 2026-11-12)", 0x2E6100, 0x2E6300,
     ("dnfw.engines.tb303.tb303_sched", "dnfw.waverider.dsp.TB303_KTAB_DM"), True),
    ("FDN8 state", 0x2E6400, 0x2E6B2C, ("dnfw.fdn8.program", "dnfw.waverider.dsp.FDN8_STATE_DM"), True),
    ("FDN8 state (spare)", 0x2E6B2C, 0x2E6E00, ("dnfw.fdn8.program",), False),
    ("XDLY state", 0x2E6E00, 0x2E6F00, ("dnfw.xdly.program", "dnfw.waverider.dsp.XDLY_STATE_DM"), True),
    ("FDN8's L / R sums (transient, FDN8's block only; XDLY's unused tail)", 0x2E6F00, 0x2E7000, ("dnfw.fdn8",), False),
    ("Machinedrum / Monomachine voice slots", 0x2E7000, 0x2EB000, ("dnfw.waverider.dsp.MD_STATE_DM",), True),
    # L2 above the stock image
    # 2026-11-23 (the User): FILTER 2's code, below dsp.py's floor (dsp.L2_LOW: FILTER 2's code alone may sit there)
    ("FILTER 2's code: f2cap.asm, f2.asm (below the floor)", 0x20088400, 0x20089E00,
     ("dnfw.filter2.design", "dnfw.waverider.dsp.L2_LOW"), True),
    # opt-stock: the stock delay's control words and the chorus's state, moved from DDR 0x80459130 (5,532 B, FX_L2;
    # CHORUS_L2 inside it); the rest of the allotment reserved for the reverb's hot words
    ("opt-stock: the send FX' hot state", 0x20098400, 0x2009B400,
     ("dnfw.waverider.dsp", "dnfw.waverider.stockfx", "dnfw.fx"), True),
    ("perc-layout 2a: PERC's event-only code", 0x2009B400, 0x200A0000, ("dnfw.waverider.dsp", "dnfw.perc"), True),
    ("opt-samples", 0x200A0000, 0x200A1800, ("dnfw.sampler", "dnfw.waverider.dsp"), True),
    ("juno-chorus: jsend.asm", 0x200A1800, 0x200A2800, ("dnfw.waverider.dsp", "dnfw.inserts"), True),
    ("perc-layout 2b: init bodies", 0x200A2800, 0x200A4000, ("dnfw.waverider.dsp", "dnfw.perc"), True),
    # 2026-11-14: lever 5's FDN8 diffusers (send + bus 0, persistent delay state) are the Monomachine scratch's first
    # 0x2550 bytes: a claim of their own, so nothing else lands there (opt-md's P-I tables once did); the scratch's
    # base constants name the span, its words start at +0x2FC0
    ("lever 5: the FDN8 diffusers (send, bus 0), in the Monomachine L2 scratch's span", 0x200A4000, 0x200A6550,
     ("dnfw.fdn8.program", "dnfw.waverider.dsp.MNM_SCRATCH_L2", "dnfw.perc.program.MNM_SCRATCH",
      "dnfw.perc.fresh.SCRATCH"), True),        # (2026-11-26: the frame guard names the scratch's base too)
    ("the Monomachine L2 scratch (the voices' bookkeeping, the inserts' aux words)", 0x200A6550, 0x200A8000,
     ("dnfw.perc.program", "dnfw.inserts.design.POST_AUX_L2",
      "dnfw.inserts.design.POST_GW_L2", "dnfw.inserts.design.POST_AUX_END",
      "dnfw.perc.fresh"), False),               # (2026-11-26: the frame guard's words, FRESH_OFF: dsp.regions holds them)
    ("the DPRO tables", 0x200A8000, 0x200A9000, ("dnfw.waverider.dsp.MNM_DT_L2",), True),
    ("the main mix's tap", 0x200A9000, 0x200A9200, ("dnfw.sampler.machines", "dnfw.waverider.dsp.MAIN_TAP_L2"), True),
    ("opt-md: PI-RS's strike table (copied at power-on)", 0x200A9200, 0x200A9C88,
     ("dnfw.waverider.dsp.PIRS_TAB_L2",), False),
    # 2026-11-20 (claude/drum-ampsw): the gap after PI-RS's table (unclaimed until then)
    ("ampsw.asm (AMP ON/OFF's hooks)", 0x200A9C90, 0x200AA000,
     ("dnfw.waverider.ampsw", "dnfw.waverider.dsp.AMPSW_L2_LOAD"), True),
    ("fdn8.asm", 0x200AA000, 0x200AD600, ("dnfw.waverider.dsp.FDN8_L2_LOAD",), True),   # (2026-11-22: + XDLY's old span)
    ("inserts.asm", 0x200AD600, 0x200AFE90, ("dnfw.waverider.dsp.INS_L2_LOAD",), True),
    ("inspost.asm", 0x200AFE90, 0x200B1B00, ("dnfw.waverider.dsp.POST_L2_LOAD",), True),
    # DRONE's BEAT and ANALOG 2's WDTH write the slot's side block (one machine a slot at a time)
    ("the side blocks (DRONE's BEAT, ANALOG 2's WDTH)", 0x200B1B00, 0x200B2400,
     ("dnfw.inserts.post", "dnfw.engines.drone.drone", "dnfw.engines.analog2.analog2"), True),
    ("a2f.asm", 0x200B2400, 0x200B3E00, ("dnfw.engines.analog2.filters.program", "dnfw.waverider.dsp.A2F_L2_LOAD"), True),
    ("xdly.asm (2026-11-22: A2F's free tail)", 0x200B3E00, 0x200B5800, ("dnfw.waverider.dsp.XDLY_L2_LOAD",), True),
    ("opt-md: the P-I modes' curve table (copied at power-on)", 0x200B5800, 0x200B6000,
     ("dnfw.waverider.dsp.PI_CURVE_L2",), False),
    ("smp.asm and pvmix", 0x200B6000, 0x200BC300,
     ("dnfw.waverider.dsp.SMP_L2_LOAD", "dnfw.waverider.dsp.PVMIX_L2_LOAD"), True),
    ("insbus.asm", 0x200BC300, 0x200BD180, ("dnfw.waverider.dsp.INSBUS_L2_LOAD",), True),
    ("the bus inserts' state", 0x200BD180, 0x200BE100, ("dnfw.inserts", "dnfw.waverider.dsp.INSBUS_STATE_L2"), True),
    ("perc.asm", dsp.PERC_L2_LOAD, dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN, ("dnfw.waverider.dsp.PERC_L2_LOAD",), True),
    # 2026-11-16 (the User's Q5: "16 KB pool in L2 (Recommended)"): PARA as one voice's shadow pool, from the User's 64 KB reserve
    ("PARA as one voice: the shadow pool (the User's reserve above PERC)", 0x200EA000, 0x200EE000,
     ("dnfw.engines.analog2.para", "dnfw.waverider.dsp.PARA_POOL_L2"), False),
    # 2026-11-21 (fx-fast; the User: 28 KB of the reserve, 20 KB of it left free): the bus FDN8 instances 1..7's
    # diffusers, persistent delay state, 4 KB each (zeroed by the engine's switch when an instance starts)
    ("fx-fast: the bus FDN8 instances 1..7's diffusers (the User's reserve)", 0x200EE000, 0x200F5000,
     ("dnfw.fdn8.program",), False),
    # 2026-11-25 (the User, PARA with UNISON: "we run what fits on cpu"): the shadow pool's second bank, 16 x 1 KB of the
    # reserve's last 20 KB (0x200F9000..0x200FA000 stays free)
    ("PARA as one voice: the shadow pool's second bank (the User's reserve)", 0x200F5000, 0x200F9000,
     ("dnfw.engines.analog2.para", "dnfw.waverider.dsp.PARA_POOL2_L2"), False),
]

# constants that are bounds, retired names or harness layouts, not areas (with why)
NOT_AREAS = {
    "dnfw.fdn8.program.BUF_L1_END": "a bound: the room for FDN8's block buffers ends where the Monomachine render scratch starts",
    "dnfw.waverider.dsp.L2_IMAGE_END": "a bound: the stock image's end",
    "dnfw.perc.guard.INS_TEL_END": "a bound: the inserts' telemetry's end (the XDLY stores, lever 5, start there)",
    "dnfw.waverider.dsp.L2_NOCACHE": "a bound: the non-cacheable window",
    "dnfw.waverider.dsp.DM_CACHE_32K": "a bound: a 32 KB DM cache's floor",
    "dnfw.waverider.dsp.MD_STATE_L2": "retired 2026-11-10 (the room is left unused)",
    "dnfw.waverider.dsp.GRAN_CODE_DM": "GRAN: not loaded since v0.27",
    "dnfw.waverider.dsp.GRAN_SCRATCH_DM": "GRAN: not loaded",
    "dnfw.waverider.dsp.GRAN_STATE_DM": "GRAN: not loaded",
    "dnfw.waverider.dsp.SHFT_STATE_DM": "SHFT: not loaded (only its tables travel)",
    "dnfw.waverider.dsp.PING_STATE_DM": "PING: removed v0.45 (its name kept)",
    "dnfw.waverider.dsp.PING_T_DM": "PING: removed v0.45",
    "dnfw.inserts.design.BUS_STATE_END": "a bound",
    "dnfw.waverider.ampsw.END": "a bound: AMP ON/OFF's data's end (the track buffers start there)",
    "dnfw.waverider.dsp.AMPSW_DATA_END": "a bound: AMP ON/OFF's data's end",
    # 2026-11-16: numbers that fall in L1 block 2's range (L1B2), not DSP areas
    "dnfw.perc.live.BUF": "the model harness's slot buffer (the runner's frame area, 0x300000; never in a build)",
    "dnfw.sampler.live.BUF": "the model harness's slot buffer (as perc.live's)",
    "dnfw.sampler.machines.REC_FRAMES": "a count: 66 s of frames",
    "dnfw.mods.platform.STOCK_LENGTH": "a length: MAIN OS's bytes",
    "dnfw.safemode.STOCK_LEN": "a length: stock 1.12's MAIN OS bytes (SAFE MODE's restore table), a ColdFire size",
    "dnfw.mods.multitone.STOCK_LEN": "a length: stock 1.12's MAIN OS bytes, unpacked (Multitone's stock-base check), a ColdFire size",
}
HARNESS = ("dnfw.md.bench", "dnfw.mnm.bench")      # the model's bench layouts, not the DSP's


def _claim_of(a: int):
    return [c for c in CLAIMS if c[1] <= a < c[2]]


def _constants():
    out = set()
    for m in pkgutil.walk_packages(dnfw.__path__, "dnfw."):
        if m.name.startswith(HARNESS):
            continue
        try:
            mod = importlib.import_module(m.name)
        except Exception:                          # (modules that need the owner's ROMs or tools to import)
            continue
        for n, v in vars(mod).items():
            if isinstance(v, int) and not isinstance(v, bool):
                a = v - ALIAS if L1[0] <= v - ALIAS < L1[1] else v
                if L1[0] <= a < L1[1] or L2[0] <= a < L2[1] or L1B2[0] <= a < L1B2[1]:
                    out.add((a, getattr(mod, "__name__", m.name), n))
    return sorted(out)


def _owns(claim, module: str, name: str) -> bool:
    q = f"{module}.{name}"
    return any(q == o or (not o.startswith("dnfw.waverider.dsp.") and module.startswith(o)) for o in claim[3])


def test_claims_are_disjoint():
    s = sorted(CLAIMS, key=lambda c: c[1])
    for a, b in zip(s, s[1:]):
        assert a[2] <= b[1], f"{a[0]} ({a[1]:#x}..{a[2]:#x}) overlaps {b[0]} ({b[1]:#x}..{b[2]:#x})"
    for c in s:
        assert c[1] < c[2] and (L1[0] <= c[1] and c[2] <= L1[1] or L2[0] <= c[1] and c[2] <= L2[1]
                                or L1B2[0] <= c[1] and c[2] <= L1B2[1]), c[0]


def test_real_extents_fit_their_claims():
    """what the code really takes stays inside its claim (the spans are padded, so their lengths say nothing)"""
    from dnfw.inserts import bus, design, post
    obj = dsp.objects()
    assert dsp.PING_CODE_DM + len(obj["ping"]) + dsp.L2_TAIL <= 0x2E0640
    assert dsp.TRACKBUF_CODE_DM + len(obj["trackbuf"]) + dsp.L2_TAIL <= 0x2E1200
    assert bus.FD_L1 + design.FDN8_INSTANCES * bus.FD_L1_BYTES <= 0x2E4C70
    assert post.SCRATCH + post.SCRATCH_BYTES <= 0x2E4050
    assert dsp.SMP_DEC_DM + 16 * 48 <= 0x2E0080
    assert dsp.MD_STATE_DM + 16 * 1024 <= 0x2EB000
    from dnfw.md import core as MDK                   # 2026-11-16: the P-I lines in L1 block 2
    assert dsp.MD_DELAY_STRIDE == MDK.PI_LINES_STRIDE and dsp.MD_DELAY_L1 + 16 * dsp.MD_DELAY_STRIDE <= 0x31A000
    assert dsp.MNM_RENDER_DM + dsp.MNM_RENDER_BYTES <= 0x2E6100   # (TB303's KTAB from 0x2E6100)
    from dnfw.fdn8 import program as fp, stages      # 2026-11-14: FDN8's transient block buffers
    from dnfw.xdly import program as xp
    x, _s, _f = stages.bufs()
    lo, hi = stages.lr_bufs()
    assert fp.VT3 + 4 * fp.NV <= 0x2E6B2C and x == fp.BUF_L1 == 0x2E4C70 and x + stages.BUF_BYTES <= 0x2E5170
    assert xp.STATE + 4 * len(xp._NAMES) <= 0x2E6F00 <= lo and hi + 4 * 32 <= 0x2E7000
    if hasattr(dsp, "FX_DM"):                      # opt-stock's block (dnfw.waverider.stockfx)
        assert 0x20098400 <= dsp.FX_DM and dsp.FX_DM + dsp.FX_BYTES <= 0x2009B400


@pytest.mark.parametrize("addr,module,name", _constants())
def test_every_address_constant_is_inside_its_owners_claim(addr, module, name):
    q = f"{module}.{name}"
    if q in NOT_AREAS:
        return
    claims = _claim_of(addr)
    if name.endswith("END") and _claim_of(addr - 1):   # an end marker sits at its claim's top (2026-11-25: the next
        claims = _claim_of(addr - 1)                   # claim may start right there: FDN8's diffusers, PARA's bank 2)
    assert claims, f"{q} = {addr:#x} is in no claim: add it to CLAIMS (and docs/research/coldfire/memory-map.md)"
    assert any(_owns(c, module, name) for c in claims), \
        f"{q} = {addr:#x} lies in {claims[0][0]!r}, which does not list it: another owner's room"


def test_every_span_starts_inside_a_claim_that_takes_spans():
    for what, at, _payload in list(dsp.spans()) + list(dsp.l2_spans()):
        a = at - ALIAS if at >= ALIAS else at
        if not (L1[0] <= a < L1[1] or L2[0] <= a < L2[1]):
            continue
        claims = _claim_of(a)
        assert claims and any(c[4] for c in claims), f"span {what!r} at {a:#x} starts in {claims or 'no claim'}"


def test_no_code_of_ours_in_l1_block_2():
    """2026-11-23 (the User): L1 block 2 holds the DSP's PM data cache, and ADI's SHARC+ manual says code should not be
    placed in blocks 1 or 2 with data caches on there; the DN2 stopped its DSP soon after FILTER 2's code, then in block
    2, first ran its slots (v0.69.2-f2). Every object of ours that is code loads outside 0x300000..0x320000"""
    from dnfw.filter2 import design as F2
    for name, sw in dsp.f2_objects().items():
        assert not 0x300000 <= 2 * sw < 0x320000 or sw >= dsp.L2_SW, (name, hex(sw))
    for what, at, _payload in list(dsp.l1b2_spans()):
        assert ".asm" not in what, what
    assert F2.CAP_L2 >= dsp.L2_LOW[0] and F2.CODE_L2_END <= dsp.L2_LOW[1]


def test_paras_words_load_as_zeros_every_time_the_dsp_loads():
    """2026-11-15 (main, the arbiter): ANALOG 2's PARA chords (dnfw.engines.analog2.para) live across blocks in L1 F1
    and must start clear after any DSP load, not only the first: the upload writes the REGION end to end (each span
    padded with zeros to the next), so PARA's words are inside a span's zero padding and nothing loads code or data
    there (entry_mark's first-time flag TWIN relies on the same)"""
    from dnfw.engines.analog2 import para
    assert (para.AREA, 4 * para.WORDS) == (dsp.PARA_DM, dsp.PARA_BYTES)
    lo, hi = dsp.PARA_DM, dsp.PARA_DM + dsp.PARA_BYTES
    covered = 0
    for _what, at, payload in dsp.spans():
        a = at - dsp.LOAD_ALIAS
        if a < hi and a + len(payload) > lo:
            assert not lo < a < hi, f"a span starts inside PARA's words at {a:#x}"
            part = payload[max(lo - a, 0):min(hi - a, len(payload))]
            assert part == bytes(len(part)), "PARA's words are not zeros in the upload"
            covered += len(part)
    assert covered == dsp.PARA_BYTES


def test_paras_pool_is_its_claim():
    """2026-11-16 (the User's Q5): the pool the DSP code uses is the claimed one, whole"""
    from dnfw.engines.analog2 import para
    assert (para.POOL, para.POOL_BANK * para.BLOCK) == (dsp.PARA_POOL_L2, dsp.PARA_POOL_BYTES)
    assert (para.POOL2, para.POOL_BANK * para.BLOCK) == (dsp.PARA_POOL2_L2, dsp.PARA_POOL2_BYTES)   # (2026-11-25)
    assert {para.block_at(b) for b in range(para.POOL_N)} == (
        {dsp.PARA_POOL_L2 + para.BLOCK * k for k in range(para.POOL_BANK)}
        | {dsp.PARA_POOL2_L2 + para.BLOCK * k for k in range(para.POOL_BANK)})
