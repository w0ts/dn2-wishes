"""The Machinedrum machines (docs/design/md-mnm/md.md): each held to the reference output.

The reference is the golden vectors in test/data/md_golden (2026-12-02: upstream's validated
port with its bit-for-bit switches on, scripts/make_md_golden.py; the first vectors, DSP2's own
code in a DSP56300 emulator, are lost), run on the firmware's tables read from the owner's
Machinedrum OS file (dnfw.md.rom, MD_OS_BIN; Elektron's, never in this repository). Without
that file these tests skip (NO_GOLDEN)."""

import pytest

from dnfw.md import bench as B
from dnfw.md import machines as MM

# how close a case must be: the signal-to-error ratio over the case, or an error so
# small it is below the 24-bit floor anyway
MIN_SNR_DB = 60.0
QUIET_RMS = 2.0 ** -20
LOWER = {}                                    # name -> a looser bound, with its reason
NO_GOLDEN = ("needs the golden vectors (MD_GOLDEN, default test/data/md_golden: upstream's port, "
             "scripts/make_md_golden.py) and the Machinedrum OS file for its tables (MD_OS_BIN); "
             "docs/design/md-mnm/md.md")


def test_the_reference_is_there():
    if not B.golden_available():
        pytest.skip(NO_GOLDEN)


@pytest.mark.parametrize("name", MM.NAMES)
def test_machine_matches_the_machinedrum(name):
    if not B.golden_available():
        pytest.skip(NO_GOLDEN)
    M = MM.BY_NAME[name]
    bad = []
    for case in B.golden(name)["cases"]:
        if case.get("reads_unloaded_memory"):   # P-IRC: its pointer leaves the sine (runtime data on the MD)
            continue
        ours, theirs = B.run_case(M, case)
        r = B.compare(ours, theirs)
        if r["snr_db"] < LOWER.get(name, MIN_SNR_DB) and r["rms_err"] > QUIET_RMS:
            if _float_filters(name):
                # v0.51: TRX's hp1/res2 in float (trx2.EXACT): a noise-driven machine (hats,
                # maracas) decorrelates sample for sample through its resonant filters, so it is
                # held to the Machinedrum by level and octave-band shape instead (dnfw.mnm.bench's
                # likeness at 44.1 kHz; measured 0.0 dB on every case)
                lk = _likeness(ours, theirs)
                if lk["ok"]:
                    continue
                bad.append((case["name"], "likeness", round(lk["level_db"], 2), round(lk["band_dev_db"], 1)))
                continue
            bad.append((case["name"], round(r["snr_db"], 1), r["rms_err"]))
    assert not bad, f"{name}: {bad}"


_float_filters = B.float_filters
_likeness = B.likeness


def test_float_filter_likeness_has_teeth():
    """the negative control: the likeness bound refuses a hat 2 dB down"""
    if not B.golden_available():
        pytest.skip(NO_GOLDEN)
    case = B.golden("TRX-CH")["cases"][0]
    ours, theirs = B.run_case(MM.BY_NAME["TRX-CH"], case)
    assert _likeness(ours, theirs)["ok"]
    assert not _likeness([v * 0.79 for v in ours], theirs)["ok"]


def _catmull(a, b, c, d, f):
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def test_the_voice_resamples_the_machine_to_48k():
    """A slot through dnfw.md.voice: GND-SN's default case, at 48 kHz, is the Machinedrum's
    own 44.1 kHz output read by the same Catmull-Rom at 0.91875 samples a sample, within
    the machine's own error."""
    if not B.golden_available():
        pytest.skip(NO_GOLDEN)
    import struct
    from dnfw.md import core as K, voice as V
    from dnfw.perc.dsl import Mem, Prog
    case = B.golden("GND-SN")["cases"][0]
    inputs, _trig = case["events"][0][1], case["events"][0][2]
    L = B.layout()
    tm = B.table_mem(L)
    mem = Mem(lambda a: tm.get(a, 0))
    knobs = [0x2DF800 + 4 * k for k in range(8)]
    out_at = 0x2DF900
    mem.put(L.C["mdb"], L.state)
    ours = []
    want_i = MM.NAMES.index("GND-SN")
    for blk in range(40):
        p = Prog("run", mem=mem)
        p.i[3] = L.state
        if blk == 0:
            V.reset(p, L)
        for k, x in enumerate(inputs):
            p.fconst(0, x / V.KNOB_SCALE)
            p.st(knobs[k], 0)
        p.iconst(2, 1 if blk == 0 else 0)
        p.iconst(3, want_i)
        p.iconst(0, out_at)
        p.seti(4, 0)
        V.block(p, L, knobs, 2, 3)
        ours += [struct.unpack("<f", struct.pack("<I", mem.get(out_at + 4 * k)))[0] for k in range(32)]
    md = B.unpack(case["out"])
    stream = [0.0] * 35 + md                 # the first block arrives after one of silence
    want, pos = [], 3.0
    for _ in range(len(ours)):
        i = int(pos)
        want.append(_catmull(*stream[i - 1:i + 3], pos - i))
        pos += K.STEP
    r = B.compare(ours, want)
    assert r["snr_db"] > 60, r


def test_efm_feedback_likeness_has_teeth():
    """v0.72's negative control for EFM's float feedback machines: EFM-CY 2 dB down is refused"""
    if not B.golden_available():
        pytest.skip(NO_GOLDEN)
    case = B.golden("EFM-CY")["cases"][0]
    ours, theirs = B.run_case(MM.BY_NAME["EFM-CY"], case)
    assert _likeness(ours, theirs)["ok"]
    assert not _likeness([v * 0.79 for v in ours], theirs)["ok"]
