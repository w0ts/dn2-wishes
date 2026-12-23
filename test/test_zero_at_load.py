"""v1.00 (audit F18): every DSP word the code assumes is 0 at power-on lies inside a span the image loads, and
its bytes there are 0. The DSP load writes our L1 region end to end (each span zero-padded to the next) and our
L2 spans the same way, so this is what "0 at power-on" means on a unit; a word outside every span would hold
whatever was there before.

Wishes' port (upstream v1.00 merge): upstream's words at our addresses (our Monomachine-scratch offsets are not in
upstream's order: LASTS/AT/RUN at +0x2F00, GKEYS/GPEAKS/GKEY_NOW at +0x2E00, so each table is listed by its own
size), and the words our own code documents as zero at load or at power-on: PARA's area (POOLP, the pool's FREE),
PERC's block clock and the hats' choke words, the velocity attenuations, the recorder's GAIN words, the inserts'
skip counts and the debug monitor's staging block."""
from dnfw.engines.analog2 import para as PARA
from dnfw.perc import guard as G
from dnfw.perc import live
from dnfw.perc import program as PP
from dnfw.waverider import dsp


def _image() -> dict[int, int]:
    mem = {}
    for _what, at, payload in list(dsp.spans()) + list(dsp.l2_spans()):
        if at & 0xFF000000 == 0x28000000:    # L1 spans are given at their bus address; the code uses DM addresses
            at -= 0x28000000
        for k, b in enumerate(payload):
            mem[at + k] = b
    return mem


def _table(w: dict[str, int], name: str, at: int, n_bytes: int) -> None:
    for a in range(0, n_bytes, 4):
        w[f"{name}+{a:#x}"] = at + a


def _words() -> dict[str, int]:
    L = live.layout()
    w = {f"DG.{k}": v for k, v in L.md.mnm.DG.items()}                  # the DIGIPRO build's cursor
    w.update({f"C.{k}": L.md.C[k] for k in ("fill", "cw", "cs", "cv", "ufill")})   # the table fill
    _table(w, "GUARD", G.GUARD, 0x140)                                  # the frame guard's words
    s = dsp.MNM_SCRATCH_L2
    for name, off, n in (("RESTS", PP.RESTS_OFF, 0x40), ("STRIKES", PP.STRIKES_OFF, 0x40),
                         ("LASTS/AT/RUN", PP.LASTS_OFF, 0xC0), ("GKEYS", PP.GKEYS_OFF, 0x40),
                         ("GPEAKS", PP.GPEAKS_OFF, 0x40), ("GKEY_NOW", PP.GKEY_NOW_OFF, 4),
                         # ours
                         ("CLOCK", PP.CLOCK_OFF, 4), ("CHOKE", PP.CHOKE_OFF, 0x40), ("VEL", PP.VEL_OFF, 0x40),
                         # upstream v1.02 (audit F21), v1.03 (F24)
                         ("TRIG_EFF/OWED", PP.TRIG_EFF_OFF, 8), ("OWED_AGES", PP.OWED_AGES_OFF, 0x40),
                         # upstream v1.06 (audit F31): each slot's own record
                         ("GRECS", PP.GRECS_OFF, 0x40)):
        _table(w, name, s + off, n)
    _table(w, "LINK", dsp.SMP_LINK_DM, 0x500)                           # the fast link's scratch and packet
    # ours
    _table(w, "PARA", PARA.AREA, 4 * PARA.WORDS)                        # ROLE, CSEQ, OWN, RROLE, POOLP, FREE, ...
    _table(w, "REC_GAIN", dsp.REC_GAIN_DM, 8)
    _table(w, "INS_TSKIP", G.INS_TSKIP, 4 * G.INS_TSKIP_WORDS)
    _table(w, "MBX_DATA", dsp.MBX_DATA_DM, dsp.MBX_DATA_BYTES)
    return w


def test_zero_at_load():
    mem = _image()
    missing = {n: hex(a) for n, a in _words().items() if any(a + i not in mem for i in range(4))}
    assert not missing, f"not loaded at all (power-on holds old contents): {dict(list(missing.items())[:8])}"
    nonzero = {n: hex(a) for n, a in _words().items() if any(mem[a + i] for i in range(4))}
    assert not nonzero, f"loaded, but not as zeros: {dict(list(nonzero.items())[:8])}"
