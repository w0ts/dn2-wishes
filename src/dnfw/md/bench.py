"""Running a Machinedrum machine's DSL in run mode against the Machinedrum's own output
(test/test_md.py, scripts/md_compare.py).

The reference is the golden vectors (`MD_GOLDEN`, default test/data/md_golden): since
2026-12-02 upstream's validated port in run mode with its bit-for-bit switches on
(scripts/make_md_golden.py; the first ones, DSP2's own code in a DSP56300 emulator, are lost).
They hold our port to upstream's, not to the Machinedrum itself (docs/design/md-mnm/md.md).
A case is a list of events (block, eight 14-bit inputs, trigger) and the 44.1 kHz output in
2^-23 units, every block; a file is NAME.json, or NAME.json.gz with each case's output as
`outz` (base64 of zlib of the int32 words).
"""

from __future__ import annotations

import base64
import gzip
import json
import os
import pathlib
import struct
import zlib

from . import core as K
from . import rom
from ..perc.dsl import Mem, Prog, bits

ROOT = pathlib.Path(__file__).resolve().parents[3]
GOLDEN = pathlib.Path(os.environ.get("MD_GOLDEN", str(ROOT / "test" / "data" / "md_golden")))
STATE = 0x82100000                     # the bench's own slot 0 (the build's, until v0.31; v0.32 puts it in L2)
SCRATCH = 0x2DF000
TABLES = 0x82000000                    # dnfw.waverider.dsp.MD_TABLES_DDR


def layout() -> K.Layout:
    return K.Layout(STATE, SCRATCH, TABLES)


def golden_available() -> bool:
    return GOLDEN.is_dir() and rom.available()


def golden(name: str) -> dict:
    """machine NAME's golden file; a case's `outz` comes back as `out` (base64 of the int32 words)"""
    stem = GOLDEN / name.replace('-', '')
    plain = stem.with_name(stem.name + ".json")
    if plain.is_file():
        return json.loads(plain.read_text())
    doc = json.loads(gzip.decompress(stem.with_name(stem.name + ".json.gz").read_bytes()))
    return {**doc, "cases": [_with_out(c) for c in doc["cases"]]}


def _with_out(case: dict) -> dict:
    if "outz" not in case:
        return case
    raw = zlib.decompress(base64.b64decode(case["outz"]))
    return {**{k: v for k, v in case.items() if k != "outz"}, "out": base64.b64encode(raw).decode("ascii")}


def unpack(s: str) -> list[float]:
    raw = base64.b64decode(s)
    return [x * K.Q23 for x in struct.unpack(f"<{len(raw) // 4}i", raw)]


_TABLE_MEM: dict[tuple, dict[int, int]] = {}    # by (tables, the shipped part's base, the ready word, the L2 copies)


def table_mem(L: K.Layout) -> dict[int, int]:
    """The tables as the DSP holds them: the ROM's from the firmware, and the sine as the
    DSP's own fill computes it (run once here, through the DSL). Kept per layout: two layouts
    may share the tables' address with the shipped part elsewhere, a ready word or tables copied
    to L2 (the bench's and PERC's live harness do), and each must get its own."""
    # (the 2.0 + upstream v1.12 merge: and where hostP and zpack are, upstream's key for the same order effect)
    key = (L.tables, L.T[K.SHIPPED], L.T.get("hostP"), L.T.get("zpack"), L.ready, tuple(sorted(L.T_src.items())),
           tuple(sorted(L.T_fix.items())))
    if key not in _TABLE_MEM:
        m: dict[int, int] = {}
        data = K.tables_bytes()
        base = L.T[K.SHIPPED]
        for k in range(0, len(data), 4):
            m[base + k] = struct.unpack_from("<I", data, k)[0]
        if L.ready is not None:                # v0.26: as the ColdFire leaves it once sent
            from ..sampler.machines import TABLE_MAGIC, TABLE_SUM_AT
            m[L.ready] = TABLE_MAGIC
            m[L.ready + TABLE_SUM_AT] = K.table_sum()     # 2026-11-12: READY carries this build's checksum
        mem = Mem(lambda a: m.get(a, 0))
        p = Prog("run", mem=mem)
        for _ in range(K.Z_N // K.Z_PER_BLOCK):
            K.table_fill(p, L)
        l2 = K.l2_copy_spans(L)                                                # (and the L2 copies)
        m.update({a: v for a, v in mem.w.items()
                  if L.tables <= a < L.T[K.SHIPPED] or any(lo <= a < hi for lo, hi in l2)})
        _TABLE_MEM[key] = m
    return _TABLE_MEM[key]


class Bench:
    """One slot running machine M in run mode, block by block, at 44.1 kHz."""

    def __init__(self, M):
        self.M, self.L = M, layout()
        tm = table_mem(self.L)
        self.mem = Mem(lambda a: tm.get(a, 0))
        self.first = True

    def _prog(self) -> Prog:
        p = Prog("run", mem=self.mem)
        p.i[3] = self.L.state
        self.mem.put(self.L.C["mdb"], self.L.state)
        return p

    def block(self, inputs=None, trig=False) -> list[float]:
        p = self._prog()
        if inputs is not None:
            for k, x in enumerate(inputs):
                p.iconst(0, x)
                p.sti(K.INP0 + k, 3, 0)
            p.iconst(0, 1 if trig else 0)
            K.vws(p, "trg", 0)
            self.M.host(p, self.L)
        if self.first:
            self.M.init(p, self.L)
            self.first = False
        if trig:
            self.M.trig(p, self.L)
        self.M.render(p, self.L)
        self.steps = p.steps
        return [struct.unpack("<f", struct.pack("<I", self.mem.get(self.L.state + 4 * (K.OUT0 + k))))[0]
                for k in range(32)]


def run_case(M, case: dict) -> tuple[list[float], list[float]]:
    """-> (ours, the Machinedrum's), every sample of the case."""
    ev = {b: (inputs, trig) for b, inputs, trig in case["events"]}
    b = Bench(M)
    ours = []
    for k in range(case["nblocks"]):
        if k in ev:
            ours += b.block(ev[k][0], ev[k][1])
        else:
            ours += b.block()
    return ours, unpack(case["out"])


def compare(ours: list[float], theirs: list[float]) -> dict:
    """The error against the Machinedrum: its peak, its RMS, and the signal-to-error ratio
    (dB) over the case."""
    import math
    err = [a - b for a, b in zip(ours, theirs)]
    pe = max((abs(e) for e in err), default=0.0)
    sig = math.sqrt(sum(x * x for x in theirs) / max(1, len(theirs)))
    rms = math.sqrt(sum(e * e for e in err) / max(1, len(err)))
    snr = 200.0 if rms == 0 else (20 * math.log10(sig / rms) if sig > 0 else -200.0)
    return {"peak_err": pe, "rms_err": rms, "signal_rms": sig, "snr_db": snr}


# v0.51: TRX's hp1/res2 in float (trx2.EXACT False; TRX-CP kept exact). A noise-driven machine (hats,
# maracas) decorrelates sample for sample through its resonant filters, so it is held to the
# Machinedrum by level and octave-band shape instead (test_md.py, test_perc_live.py).
LIKE_LEVEL_DB, LIKE_BAND_DB = 1.0, 3.0


# v0.72: EFM's operators with feedback (CB, HH, CY) in float (efm.EXACT): the feedback loop turns
# a one-LSB difference into a different phase within a few hundred samples, so, like the float TRX
# hats, they are held by level and octave-band shape; EFM's other machines still by 60 dB SNR
EFM_FEEDBACK = ("EFM-CB", "EFM-HH", "EFM-CY")
# v0.72: P-I's metal (RC, CC, HH: pi_rc.py), whose resonators run on trx2.wmul, float since v0.72
PI_METAL = ("PI-RC", "PI-CC", "PI-HH")
# 2026-11-25 (float-engines; the User's decision: "Yes, likeness test"): P-I MA in float (pi_ma.EXACT False), a
# noise-driven maraca whose grain envelope decorrelates (4 of its 45 cases at 55-60 dB SNR, level and bands within
# 0.01 dB), held by level and octave-band shape; every other machine keeps the 60 dB rule
PI_MAR = ("PI-MA",)


def float_filters(name: str) -> bool:
    """a machine whose arithmetic runs in float and decorrelates sample for sample: a TRX machine
    with float filters (v0.51), an EFM machine with operator feedback, P-I's metal (v0.72) or P-I MA (2026-11-25)"""
    from . import efm, pi_ma, trx2
    if name in PI_MAR:
        return not pi_ma.EXACT
    if name in EFM_FEEDBACK:
        return not efm.EXACT
    if name in PI_METAL:
        return not trx2.WMUL_EXACT
    return (not trx2.EXACT or not trx2.WMUL_EXACT) and name.startswith("TRX-") and name != "TRX-CP"


def likeness(ours, theirs, rate: float = 44100.0) -> dict:
    """level within LIKE_LEVEL_DB and every octave band within 20 dB of the reference's loudest within
    LIKE_BAND_DB (Hann window over the whole case)"""
    import math
    import numpy as np

    def bands(x):
        a = np.asarray(x, dtype=float)
        X = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2
        f = np.fft.rfftfreq(len(a), 1 / rate)
        e = (0, 250, 500, 1000, 2000, 4000, 8000, 16000, rate / 2 + 1)
        return [10 * math.log10(X[(f >= lo) & (f < hi)].sum() + 1e-20) for lo, hi in zip(e, e[1:])]
    lo = sum(v * v for v in ours) / max(1, len(ours))
    lt = sum(v * v for v in theirs) / max(1, len(theirs))
    level = 10 * math.log10((lo + 1e-30) / (lt + 1e-30))
    bo, bt = bands(ours), bands(theirs)
    dev = max(abs(a - b) for a, b in zip(bo, bt) if b > max(bt) - 20.0)
    return {"ok": abs(level) <= LIKE_LEVEL_DB and dev <= LIKE_BAND_DB, "level_db": level, "band_dev_db": dev}
