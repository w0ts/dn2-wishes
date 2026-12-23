"""Shim (ours, not vendored): DN2-Rift's `dnfw.route.program` as RIFT's FX machines (CONTACT, CHORUS) use it.

DN2-Rift's base has its own track routing: a record of routes from the ColdFire, and a routine that zeroes the routed
tracks' lanes. Our base has none, so no track is ever routed to an FX track: `fx_side` adds nothing (RIFT's adds
nothing either without a route) and `fx_model` is its model without one.

What stays is RIFT's loop rule: an FX track does not read a track whose sound depends on it (two FX tracks taking each
other as SRC feed back without bound). RIFT's routing routine computes UP[s] (every track that track s depends on) for
all sixteen tracks, every block. Here the FX voice finds out about its own source alone, when its source is a track
(dnfw.rift.genie GenieCG.fx_loop), and leaves the answer in UP[s], where RIFT's render reads it. CS[mine] (what RIFT's
render asked for) is written by the render before it reads UP[s], and is not read here: it shares UP's words.

`_addr`, `_sh` and `_bit` are DN2-Rift's (2fd901ac, AGPL-3.0, RIFT by De-Pattern), as they are."""
from __future__ import annotations

from .. import walk as W
from ..perc.dsl import Prog, s32


class Layout:
    def __init__(self, up: int):
        self.D = {"cs0": up, "up0": up}


def layout() -> Layout:
    return Layout(W.FX_UP)


def _sh(p: Prog, d: int, a: int, rn: int) -> None:
    """Rd = Ra LSHIFT by Rn (signed: a negative count shifts right)"""
    p.e(f"R{d} = LSHIFT R{a} BY R{rn};")
    if p.run:
        n = s32(p.r[rn])
        x = p.r[a]
        p.setR(d, 0 if abs(n) > 31 else (x << n) & 0xFFFFFFFF if n >= 0 else (x >> -n))


def _addr(p: Prog, i: int, name0: str, rx: int, D) -> None:
    """I_i = &D[name0] + 4 Rx. Clobbers R12, R13"""
    p.lsh(13, rx, 2)
    p.iconst(12, D[name0])
    p.iop(13, 12, "+", 13)
    p.seti(i, 13)


def _bit(p: Prog, d: int, a: int, rx: int) -> None:
    """Rd = Ra >> Rx & 1 (D not R12). Clobbers R12"""
    assert d != 12
    p.iconst(12, 0)
    p.iop(12, 12, "-", rx)
    _sh(p, d, a, 12)
    p.iconst(12, 1)
    p.iop(d, d, "AND", 12)


def fx_side(p: Prog, L: Layout, mine_word: int, outp_word: int, g_word: int) -> None:
    """no routes in our base: nothing to add"""


def fx_model(out, routed, g):
    """fx_side in Python"""
    import numpy as np
    assert not routed, "our base has no routes"
    return np.array(out, np.float32)
