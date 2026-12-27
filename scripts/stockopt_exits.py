"""The machine state at each exit of a DN2_STOCKOPT rewrite, compared with stock's at the same exit (stockopt_proof.py).

An exit is a stock address outside every rewrite where both images are at the same point of the program: by default
each rewrite's end (stock code after it, which both run), or the saving's own `exits`. The proof runs the two images
in lockstep, stopping each at its next exit, and compares there:

- every universal register (R, S, I, M, L, B, the loop counters, MODE1/MODE2, ASTATX/Y, STKYX/Y, USTAT, ...), but the
  ones that only count time or hold the sequencer's own addresses (PC, PCSTK, PCSTKP, FADDR, DADDR, EMUCLK, EMUCLK2,
  TCOUNT);
- the multiplier accumulators (MRF, MRB, MSF, MSB) and the other registers the runner keeps by name;
- the depth of the loop, status and call stacks, and a pending delayed branch;
- the memory-mapped registers written;
- memory: every byte either image wrote since the last exit is compared, as the byte memory holds (the runner keeps
  written memory as a byte overlay on the loaded image; `Tracked` notes the bytes written), so the differing set is
  exact at each exit and a store of the value already there is no difference.

A difference fails the case unless every saving it could come from declares it: `Saving.declared`, a name (a register,
"MRF", or "mem below I7" for the stack's free words under the stack pointer, "mem" for any other byte) and the reason.
A declared difference is still counted and printed.
"""
from __future__ import annotations

from typing import Any

SKIP = frozenset({"PC", "PCSTK", "PCSTKP", "FADDR", "DADDR", "EMUCLK", "EMUCLK2", "TCOUNT", "UREG_RESERVED_62"})


class Tracked(dict):
    """a dict that notes every key written (the runner's memory overlay: byte address -> byte)"""

    def __init__(self, *args: object) -> None:
        super().__init__(*args)
        self.dirty: set[int] = set()

    def __setitem__(self, key: int, value: int) -> None:
        dict.__setitem__(self, key, value)
        self.dirty.add(key)

    def __delitem__(self, key: int) -> None:
        dict.__delitem__(self, key)
        self.dirty.add(key)

    def update(self, other: Any = (), **kw: int) -> None:
        items = list(other.items() if hasattr(other, "items") else other)
        dict.update(self, items)
        self.dirty.update(k for k, _ in items)
        if kw:
            raise TypeError("Tracked.update takes no keywords")

    def pop(self, key: int, *default: int) -> int:
        self.dirty.add(key)
        return dict.pop(self, key, *default)

    def setdefault(self, key: int, default: int = 0) -> int:
        if key not in self:
            self.dirty.add(key)
        return dict.setdefault(self, key, default)

    def clear(self) -> None:
        self.dirty.update(self.keys())
        dict.clear(self)


def byte(state: Any, at: int) -> int | None:
    """the byte memory holds at AT: the overlay's, or the loaded image's where this run has not written it (a store of
    the value already there is no difference)"""
    if at in state.overlay:
        return state.overlay[at]
    base = state.concrete.read(at, 1) if state.concrete is not None else None
    return None if base is None else base[0]


def norm(v: Any) -> object:
    """a register value as something comparable: a constant's value, a partly known value's (mask, bits), else repr"""
    if v is None:
        return None
    if hasattr(v, "value") and isinstance(v.value, int):
        return ("c", v.value)
    if hasattr(v, "mask") and hasattr(v, "bits"):
        return ("p", v.mask, v.bits)
    return ("r", repr(v))


class Pair:
    """stock's and the rewrite's runners at the same exits: the registers compared, the memory difference kept exact"""

    def __init__(self, names: dict[str, int]) -> None:
        self.names = {n: c for n, c in names.items() if n not in SKIP}
        self.mem: set[int] = set()          # byte addresses that differ now
        self.overlays: tuple[int, int] = (0, 0)

    def _track(self, ss: Any, sd: Any) -> None:
        """wrap the overlays in Tracked; a new overlay object (a fresh call copies it) is compared whole once"""
        ids = (id(ss.overlay), id(sd.overlay))
        if ids == self.overlays:
            return
        for s in (ss, sd):
            if not isinstance(s.overlay, Tracked):
                s.overlay = Tracked(s.overlay)
        a, b = ss.overlay, sd.overlay
        self.mem = set() if dict.__eq__(a, b) else {k for k, _ in (a.items() ^ b.items())
                                                     if byte(ss, k) != byte(sd, k)}
        a.dirty.clear()
        b.dirty.clear()
        self.overlays = (id(a), id(b))

    def start(self, ss: Any, sd: Any) -> None:
        self._track(ss, sd)

    def compare(self, ss: Any, sd: Any) -> dict[str, object]:
        """-> {name: (stock, rewrite)} for every difference now ("mem": the differing byte addresses)"""
        self._track(ss, sd)
        a, b = ss.overlay, sd.overlay
        for k in a.dirty | b.dirty:
            if byte(ss, k) == byte(sd, k):
                self.mem.discard(k)
            else:
                self.mem.add(k)
        a.dirty.clear()
        b.dirty.clear()
        out: dict[str, object] = {}
        ua, ub = ss.uregs, sd.uregs
        for n, c in self.names.items():
            x, y = norm(ua.get(c)), norm(ub.get(c))
            if x != y:
                out[n] = (x, y)
        sa, sb = ss.special, sd.special
        for n in sorted(set(sa) | set(sb), key=str):
            x, y = norm(sa.get(n)), norm(sb.get(n))
            if x != y:
                out[str(n)] = (x, y)
        for n in ("loops", "status_stack", "call_stack"):
            if len(getattr(ss, n)) != len(getattr(sd, n)):
                out[f"{n} depth"] = (len(getattr(ss, n)), len(getattr(sd, n)))
        if repr(ss.pending) != repr(sd.pending):
            out["pending branch"] = (repr(ss.pending), repr(sd.pending))
        ma, mb = ss.mmrs, sd.mmrs
        for k in set(ma) | set(mb):
            if norm(ma.get(k)) != norm(mb.get(k)):
                out[f"mmr {k:#x}"] = (norm(ma.get(k)), norm(mb.get(k)))
        if self.mem:
            sp = stack_pointer(ss, ua.get(self.names["I7"]))
            below = {k for k in self.mem if sp is not None and sp - STACK_FREE <= k < sp}
            if below:
                out["mem below I7"] = words(below)
            if rest := self.mem - below:
                out["mem"] = words(rest)
        return out


STACK_FREE = 0x2000 * 4                 # how far under the stack pointer "mem below I7" reaches (bytes)


def stack_pointer(state: Any, i7: Any) -> int | None:
    """I7 (the stack pointer, both images' are compared equal first) as the byte address the overlay keys its memory by"""
    sp = getattr(i7, "value", None)
    if sp is None:
        return None
    # digikit's, on the path once sharc_dn2_fixups binds it
    from sharc_core.memory import _canonical_dm_address
    return _canonical_dm_address(state, sp, 4)


def words(addrs: set[int]) -> tuple[int, ...]:
    """the word addresses (byte address & ~3) of ADDRS, sorted"""
    return tuple(sorted({a & ~3 for a in addrs}))


def ranges(ws: tuple[int, ...], limit: int = 6) -> str:
    """word addresses as runs: 0x...-0x... (n words)"""
    runs: list[list[int]] = []
    for w in ws:
        if runs and w == runs[-1][1] + 4:
            runs[-1][1] = w
        else:
            runs.append([w, w])
    text = ", ".join(f"{a:#x}" + (f"-{b:#x}" if b != a else "") for a, b in runs[:limit])
    return text + (f" (+{len(runs) - limit} more runs)" if len(runs) > limit else "")
