"""The READY page's arithmetic, as csrc/meter/ready.c does it, in integers (docs/design/ui/ready-page.md; 2.1.1).

The gate step `ready` (scripts/emu_ready.py) reads what the firmware computed (rdy_st, rdy_v, rdy_n, rdy_k, rdy_p) and
what it read (load_fx, the send states, ins_sel, f2_type, f2_on), and checks every figure and every gain against this.
The calibration is dnfw.load.points.CALIB (the card's too), each item the higher of the model's x CALIB and the DN2's
price (2.2.0, dnfw.load.points.dn2_tables); the sum is dnfw.load.points.worst / left_out in cycles.
"""

from __future__ import annotations

import dataclasses

from . import points as P

UNKNOWN = 255                   # msel_mstar: the star, no DN2 count
GAIN_MAX = 0xFFF                # a gain's tenths field
G_F2, G_INS, G_ABC, G_BUS, G_FDN8, G_XDLY, G_JUNO, G_VOICES = range(1, 9)
SENDS = ("FDN8", "XDLY", "JUNO")
NO_CHANGE = -1


def avail() -> int:
    return int(P._table()["avail"])


def pct(c: int, kind: str) -> int:
    return c * P.CALIB[kind] // 100


def tenths(c: int) -> int:
    """points x 10, rounded up (ready.c tenths)"""
    c = min(c, 26_000_000)
    return (c * 160 + avail() - 1) // avail()


NO_DN2 = (0, 0, 0, 0, 0)


def dn2_parts(items: tuple[int, ...]) -> tuple[int, ...]:
    """(2.2.0) a voice's DN2 parts, cycles (ready.c dn2_parts), from load.c load_items's ITEMS (its type, the FLTR
    filter, INSERT 1, the three swaps, FILTER 2's TYPE): the machine's, the filter's, the insert's, the swaps' (each swap
    the higher of the model's and the DN2's, added) and FILTER 2's DN2 price (dnfw.load.points.dn2_tables; 0 none)"""
    d, tab, bus = P.dn2_tables(), P._table(), P._bus_types()
    ty, f, y1, sw, f2 = items[0], items[1], items[2], items[3:6], items[6]
    n_ins = len(d["ins"])

    def voice_ins(y: int) -> bool:
        return 0 <= y < n_ins and y not in bus

    swaps = sum(max(pct(int(tab["ins"].get(str(y), 0)), "insert"), d["abc"][y]) for y in sw if voice_ins(y))
    return (d["type"][ty] if 0 <= ty < P.DN2_TYPES else 0, d["filter"][f] if 0 <= f < 16 else 0,
            d["ins"][y1] if voice_ins(y1) else 0, swaps, d["f2"][f2] if 0 <= f2 < len(d["f2"]) else 0)


def _part(model: int, kind: str, dn2: int) -> int:
    """an item's price: the higher of the model's x CALIB and the DN2's (none when the model has no such part)"""
    m = pct(model, kind)
    return max(m, dn2) if model else 0


def voice(parts: tuple[int, ...], kind: int, star: int, dn2: tuple[int, ...] = NO_DN2) -> int:
    """a voice's cycles from load_parts's PARTS (machine, filter, insert, swaps, FILTER 2), its KIND (1 priced by its
    type: the DN2's count caps it; 2 one of ours: the count is its floor), its msel_mstar byte STAR and its DN2 parts
    (dn2_parts): each part the higher of the model's x CALIB and the DN2's"""
    m = max(pct(parts[0], "type" if kind == 1 else "machine"), dn2[0])
    n = P.unknown_count() if star == UNKNOWN else star or P.VOICES
    cap = avail() // n
    m = min(m, cap) if kind == 1 else max(m, cap)
    return (m + _part(parts[1], "filter", dn2[1]) + _part(parts[2], "insert", dn2[2])
            + _part(parts[3], "insert", dn2[3]) + _part(parts[4], "f2", dn2[4]))


def bus_extra(ins: tuple[tuple[int, int], ...]) -> int:
    """(2.2.0) what the DN2's prices add to the once-only part: each FDN8 / XDLY FX insert, its DN2 price over its
    model's x CALIB (ready.c ready_poll)"""
    d, tab, bus = P.dn2_tables(), P._table(), P._bus_types()
    return sum(max(d["bus"][y] - pct(int(tab["bus"].get(str(y), 0)), "once"), 0)
               for pair in ins for y in pair if y in bus and y < 16)


def total(v: list[int], n: list[int], once: int) -> int:
    return int(P.worst([P.Track(str(t), v[t], n[t]) for t in range(16) if v[t]], once))


def left_out(v: list[int], n: list[int], once: int) -> int:
    return P.left_out([P.Track(str(t), v[t], n[t]) for t in range(16) if v[t]], once, room=avail())


def pack(kind: int, t: int, a: int, b: int, d: int) -> int:
    return kind << 28 | t << 24 | a << 18 | b << 12 | d


@dataclasses.dataclass(frozen=True)
class Project:
    """what the page read: each track's parts, kind and star, its VOICES (DYN 16); the once-only part; the settings"""
    parts: tuple[tuple[int, ...], ...]  # 16 x (machine, filter, insert, swaps, FILTER 2), model cycles
    kinds: tuple[int, ...]
    stars: tuple[int, ...]
    voices: tuple[int, ...]
    once: int                       # load_fx, calibrated (the DN2's bus-insert prices are added by page: bus_extra)
    ins: tuple[tuple[int, int], ...]   # ins_sel
    f2_type: tuple[int, ...]
    f2_on: int
    sends: tuple[bool, bool, bool]  # FDN8, XDLY, JUNO on
    dn2: tuple[tuple[int, ...], ...] = (NO_DN2,) * 16   # each track's DN2 parts (dn2_parts)


def _gain(pr: Project, v: list[int], now: int, t: int = NO_CHANGE, v2: int = 0, n2: int = 0,
          once2: int | None = None) -> int:
    w, m = list(v), list(pr.voices)
    if t != NO_CHANGE:
        if v2:
            w[t] = v2
        m[t] = n2
    after = tenths(total(w, m, pr.once if once2 is None else once2))
    return min(max(now - after, 0), GAIN_MAX)


def _keep(best: list[int], g: int) -> None:
    d = g & GAIN_MAX
    if not d:
        return
    for i in range(3):
        if not best[i] or d > best[i] & GAIN_MAX:
            best.insert(i, g)
            del best[3:]
            return


def page(pr: Project) -> dict:
    """the page as ready.c computes it: the voices, the sum, its tenths, the voices left out, the three gains, the
    once-only part (load_fx calibrated, plus the DN2's bus-insert prices: bus_extra)"""
    pr = dataclasses.replace(pr, once=pr.once + bus_extra(pr.ins))
    v = [voice(pr.parts[t], pr.kinds[t], pr.stars[t], pr.dn2[t]) if pr.kinds[t] else 0 for t in range(16)]
    tot = total(v, list(pr.voices), pr.once)
    now = tenths(tot)
    best = [0, 0, 0]
    tab = P._table()
    bus = set(P._bus_types())
    d_bus = P.dn2_tables()["bus"]
    for t in range(16):
        for y in pr.ins[t]:
            if y in bus and y < 16:
                c = int(tab["bus"].get(str(y), 0))
                _keep(best, pack(G_BUS, t, y, 0, _gain(pr, v, now, once2=pr.once - max(pct(c, "once"), d_bus[y]))))
        if not v[t]:
            continue
        p = pr.parts[t]
        for j, (kind, idx, a) in enumerate(((G_F2, 4, pr.f2_type[t]), (G_INS, 2, pr.ins[t][0]), (G_ABC, 3, 0))):
            if not p[idx]:
                continue
            q = list(p)
            q[idx] = 0
            o2 = pr.once - pct(tab["f2_on"], "once") if j == 0 and pr.f2_on == 1 << t else None
            _keep(best, pack(kind, t, a & 63, 0, _gain(pr, v, now, t, voice(tuple(q), pr.kinds[t], pr.stars[t], pr.dn2[t]),
                                                       pr.voices[t], o2)))
        n = pr.voices[t]
        if n > 1:
            to = n // 2
            if now > 160:
                for k in range(n - 1, 0, -1):
                    if now - _gain(pr, v, now, t, 0, k) <= 160:
                        to = k
                        break
            _keep(best, pack(G_VOICES, t, 0 if n == 16 else n, to, _gain(pr, v, now, t, 0, to)))
    for k, name in enumerate(SENDS):
        if pr.sends[k]:
            _keep(best, pack(G_FDN8 + k, 0, 0, 0, _gain(pr, v, now, once2=pr.once - pct(tab["send"][name], "once"))))
    return {"v": v, "total": tot, "tenths": now, "left": left_out(v, list(pr.voices), pr.once),
            "gains": best, "shown": sum(1 for g in best if g), "once": pr.once}


def unpack(g: int) -> dict:
    return {"kind": g >> 28, "track": g >> 24 & 15, "a": g >> 18 & 63, "b": g >> 12 & 63, "tenths": g & GAIN_MAX}
