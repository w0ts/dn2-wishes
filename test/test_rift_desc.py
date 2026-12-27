"""dnfw.rift.desc: RIFT's ten engines as class 3 data (labels of 4, records RIFT's, defaults RIFT's words)."""
import importlib

from dnfw.rift import desc as D
from dnfw.rift.fascia import machines as FM

MACHINE_RECORDS = set(range(238, 263)) | set(range(208, 212)) | set(range(227, 238))   # lampdesc's (claude/lamp-cf)


def test_every_engine():
    ds = D.all_descs()
    assert [d.type for d in ds] == [36, 37, 38, 39, 40, 41, 42, 43, 44, 47]
    for d in ds:
        M = importlib.import_module(f"dnfw.rift.{d.engine}.machines")
        assert 1 <= len(d.name) <= 6 and 1 <= len(d.short) <= 3
        assert len(d.knobs) == len(M.CONTROLS) <= 32
        assert all(1 <= len(k.label) <= 4 and 0 <= k.default <= 127 for k in d.knobs)
        assert {k.record for k in d.knobs} <= MACHINE_RECORDS
        assert len({k.record for k in d.knobs}) == len(d.knobs)
        rides = getattr(M, "RIDES", None) or {c: c for c in M.CONTROLS}
        words = M.default_words()
        for c, k in zip(M.CONTROLS, d.knobs):
            assert k.record == FM.SLOTS[rides[c]][0]
            assert M.word_of(c, k.default) == words[c], (d.engine, c)
            assert k.choices == () or 2 <= len(k.choices) <= 32
        assert sum(len(k.choices) for k in d.knobs) <= 64
        assert 24 + 10 * len(d.knobs) + 8 * sum(len(k.choices) for k in d.knobs) <= 856


def test_contour_page():
    d = D.describe("contour")
    assert [k.label for k in d.knobs][:4] == ["TUNE", "RATO", "SIZX", "SIZY"]
    assert d.knobs[15].label == "LEV" and d.knobs[15].default == 100


def test_rift_types_are_kept_for_genies():
    """RIFT_TYPES (dnfw.engines.machines) is the descriptions' types and the walk's engines, a set apart from GENIE_TYPES,
    and the base keeps them for machine genies (MACH_GENIE_HI: lamps.c takes their class 3 descriptions)"""
    from dnfw.engines.machines import GENIE_TYPES, RIFT_TYPES
    from dnfw.rift import walk
    from dnfw.waverider import cpage
    assert sorted(RIFT_TYPES) == [d.type for d in D.all_descs()] == list(walk.ENGINES)
    assert {RIFT_TYPES[d.type] for d in D.all_descs()} == {d.engine.upper() for d in D.all_descs()}
    assert not set(RIFT_TYPES) & set(GENIE_TYPES)
    hi = int(cpage.page_defines()["MACH_GENIE_HI"].rstrip("u"), 16)
    assert all(hi >> (t - 32) & 1 for t in (*RIFT_TYPES, *GENIE_TYPES))


def _mg3_word(knob: int, top: int) -> int:
    """csrc/msel/mgenie.c mg3_word, as written there: the record word a knob 0..127 picks on a record shown 0..top"""
    top = top or 127
    best, dist = 0, 1000
    for v in range(top + 1):
        k = (254 * v + top) // (2 * top)
        if abs(k - knob) < dist:
            dist, best = abs(k - knob), v
    return best << 8


def test_class3_defaults_are_rifts_words():
    """a class 3 machine picked in MACHINE SEL starts on RIFT's own words (rec.c, mgenie.c mg3_word from each knob's
    default and top): every engine's knob words equal its machines.word_of (no record of RIFT's has a low offset)"""
    for d in D.all_descs():
        M = importlib.import_module(f"dnfw.rift.{d.engine}.machines")
        rides = getattr(M, "RIDES", None) or {c: c for c in M.CONTROLS}
        for c, k in zip(M.CONTROLS, d.knobs):
            assert FM.SLOTS[rides[c]][2] == 0, (d.engine, c)
            assert _mg3_word(k.default, k.top) == M.word_of(c, k.default), (d.engine, c)


def test_class3_constants():
    """msel.mgenie3_c: RIFT's types, their Removed places, and the records the knobs ride: FM Tone's (FM_OWNED), the wide machines'"""
    from dnfw.engines.machines import WIDE_RECORD_MAP
    from dnfw.waverider import msel
    out = "\n".join(msel.mgenie3_c())
    assert "#define MG3_N 10" in out and "MG3_LAMP" not in out          # (RIFT's lamp row: mgenie.c new_lamp)
    fm = [r for lo, hi in FM.FM_OWNED for r in range(lo, hi + 1)]
    ids = list(map(int, out.split("mg3_fm_ids[MG3_FM_N] = {")[1].split("}")[0].split(",")))
    assert f"#define MG3_FM_N {len(ids)}\n" in out and len(set(ids)) == len(ids)
    assert ids[:len(fm)] == fm                                          # then what a wide machine's knobs ride (wide-40.md):
    wide = {r for m, r in WIDE_RECORD_MAP.values() if m != 1}           # other machines' records, but WaveTone's (1)
    assert wide and set(ids[len(fm):]) == wide - set(fm)
    assert all(k.record in fm or 238 <= k.record < 263 for d in D.all_descs() for k in d.knobs)


def test_class3_shims_name_rift_types():
    """coldfire's slot_shim / canon_valid test every RIFT type and no other"""
    from dnfw.engines.machines import RIFT_TYPES
    from dnfw.waverider import coldfire as C
    lo_hi = C._runs(RIFT_TYPES)
    assert sum(b - a + 1 for a, b in lo_hi) == len(RIFT_TYPES)
    assert all(t in RIFT_TYPES for a, b in lo_hi for t in range(a, b + 1))
    assert C.SHIMS.count(f"cmpi.l  #{lo_hi[0][0]},%d0") == 1 and C.SHIMS2.count(f"cmpi.l  #{lo_hi[0][0]},%d3") == 1
