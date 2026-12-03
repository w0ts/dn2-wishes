"""The bus inserts (FDN8, XDLY per track), the reference: float32 throughout, every operation in the
order the DSP code (dnfw.inserts.bus) does it, so the two agree bit for bit.

    r = BusRef()
    r.block(par_bytes, left, right)   # par_bytes: the 64 records (dnfw.inserts.ref); left / right: the
                                      # 16 tracks' bus blocks, 32 floats each, changed in place

For each track t's INSERT 1 record i = 4 t (2026-11-28; 2 t + j, both slots, until then) whose type is FDN8 or XDLY with an
instance in range (field 0 >> 4): the instance's engine (dnfw.fdn8.ref, dnfw.xdly.ref: the send FX's
reference, TYPE 0) on the track's block x G_IN, its parameters from K1..K6 (bus.FDN8_PAR, XDLY_PAR), then
x' = x + (wet x G_OUT - x) MIX. An instance whose record or type differs from the last that ran it, or that
no record claimed in the pass before (2026-11-14: it went away and came back; bus.LAST), starts
fresh: a new engine switched to its type (FDN8: its ring cleared, 32 silent blocks; XDLY: nothing of its
lines read).
"""

from __future__ import annotations

from ..fdn8 import lite as LT
from ..fdn8.ref import F
from ..xdly import ref as XR
from . import bus as B
from . import design as D


class BusRef:
    def __init__(self):
        self.fd = [LT.BusRef() for _ in range(D.FDN8_INSTANCES)]
        self.xd = [XR.Ref() for _ in range(D.XDLY_INSTANCES)]
        self.owner = [0] * (D.FDN8_INSTANCES + D.XDLY_INSTANCES)
        self.last = [0] * (D.FDN8_INSTANCES + D.XDLY_INSTANCES)   # the pass that last claimed it (bus.LAST)
        self.n = 0                                                # this pass (bus.PASSN)

    def block(self, par: bytes, left, right, tempo: int = 0, clk: int = 0) -> None:
        """TEMPO, CLK: unused since the moved slot 2s went (2026-11-28); kept for the callers"""
        self.n = (self.n - 1) & 0xFFFFFFFF          # (bus.PASSN counts down)
        for t in range(D.TRACKS):                    # (2026-11-28) INSERT 1's records 4 t alone
            i = D.rec(t, 0)
            v = par[8 * i:8 * i + 8]
            sel, inst = v[0] & ((1 << D.TYPE_BITS) - 1), v[0] >> D.TYPE_BITS
            if sel == D.FDN8 and inst < D.FDN8_INSTANCES:
                eng, slot, scales = self.fd[inst], inst, B.FDN8_PAR
            elif sel == D.XDLY and inst < D.XDLY_INSTANCES:
                eng, slot, scales = self.xd[inst], D.FDN8_INSTANCES + inst, B.XDLY_PAR
            else:
                continue
            if self.last[slot] != (self.n + 1) & 0xFFFFFFFF:   # not claimed last pass: it went away, so fresh
                self.owner[slot] = 0
            self.last[slot] = self.n
            key = (i + 1) | sel << 8
            if self.owner[slot] != key:           # fresh: a new engine (its switch to its type comes next)
                self.owner[slot] = key
                eng = (LT.BusRef if sel == D.FDN8 else XR.Ref)()   # (HALF, 2026-11-22)
                if sel == D.FDN8:
                    self.fd[inst] = eng
                else:
                    self.xd[inst] = eng
            pf = [F(0.0) if f is None else F(v[2 + f]) * F(sc) for f, sc in scales]
            mix = F(v[1]) * F(1 / 127)
            xl = [F(x) * F(B.G_IN) for x in left[t]]
            xr = [F(x) * F(B.G_IN) for x in right[t]]
            wl, wr = eng.block(0, xl, xr, pf)
            for buf, wet in ((left[t], wl), (right[t], wr)):
                for k in range(D.BLOCK):
                    x = F(buf[k])
                    w = F(wet[k]) * F(B.G_OUT)
                    w = w - x
                    w = w * mix
                    buf[k] = x + w
