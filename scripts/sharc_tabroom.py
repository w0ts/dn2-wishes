"""(2026-12-19) scripts/sharc_loader_step.py's case "tables": stock's WAVETONE / SWARMER tables' room in L2 (dnfw.waverider.lou
TAB, ldtables) lent to a lamp and given back while 14 voices of the two machines sound and their knobs turn, against the same
frames with nothing asked of the loader (case "tabref"). The loader's own code does all of it: the copies at power-on, the nine
words of stock's lookup, the kept rows, MDMA1's copy back and its sum.

Every block is compared: the main mix, the FX returns, TDM slots 0-13, the Overbridge records, every track's stereo blocks and
mono buffer, the 14 voices' slots (a row address counted from the place it names), and the voice code's instructions. While the
room is lent every word of it outside the lamp is loud garbage (0x7FFF7FFF: a NaN, and full scale in both halves)."""
from __future__ import annotations

import os
import random
import zlib

LOUD = 0x7FFF7FFF
SWARMER, WAVETONE = 3, 1
TRACKS = {**{t: SWARMER for t in range(7)}, **{t: WAVETONE for t in range(7, 14)}}
WITNESS = {14: 0, 15: 2}                    # FM TONE, FM DRUM: they read none of these tables
AHEAD = 1000                                # calls of wr_ld in one block while it only indexes, compares or sums
HELD = 6                                    # blocks the room stays lent with the garbage in it
NOTES_N = 64                                # blocks the notes are drawn for
CASES = ("tables", "tabref")
SEED = int(os.environ.get("TAB_SEED", "0"))             # (by hand) another page for every voice
ONLY_TYPE = int(os.environ.get("TAB_TYPE", "0"))        # (by hand) all 14 voices on one of the two


def script(LD, lou) -> list[tuple]:
    """lend the room and place a lamp there in one request; the rest of it loud; the lamp out, all of it loud; the tables back"""
    lamp, unit = lou.TAB[0], len(LD.all_units())
    end = lamp + lou.span(LD.unit_record(0)[3])
    return [("wait", 4),
            ("req", [lou.Op(lou.UNLOAD, lou.TAB_SLOT, unit), lou.Op(lou.LOAD, 0, 0, lamp)]),
            ("poke", dict.fromkeys(range(end, lou.TAB[1], 4), LOUD)), ("wait", HELD),
            ("req", [lou.Op(lou.UNLOAD, 0, 0)]), ("poke", dict.fromkeys(range(*lou.TAB, 4), LOUD)), ("wait", 2),
            ("req", [lou.Op(lou.LOAD, lou.TAB_SLOT, unit, lou.TAB[0])])]


def tracks() -> dict[int, int]:
    return {t: ONLY_TYPE or ty for t, ty in TRACKS.items()}


def frames(sound, machines, seed: int = SEED):
    """frame(b): B counts from the block the loader is ready in. Random pages, notes at random blocks, two of each voice's own
    knobs at a new place every other block (new rows are looked up), random filters and send levels"""
    import sharc_stockout_step as O
    from dnfw.waverider import frame as FR
    rnd, own = random.Random(seed), tracks()
    pages = {t: {i: rnd.randrange(0 if i < 80 else 0x3000, 0x7F01) for i in O.INDICES} for t in range(16)}
    for t, ty in own.items():
        if ty == WAVETONE:                                  # stock's own page, both choices of each oscillator's table (a
            pages[t] = {27: (t & 1) << 8, 33: (t >> 1 & 1) << 8, 83: pages[t][83]}     # random page hides the tables: measured)
        pages[t].update({81: 0, 82: 0x7F00, 84: 0x7F00, 91: (seed & 1) << 8, 92: (seed >> 1 & 1) << 8})
    glob = {o: rnd.randrange(0x2000, 0x7F01) for o in O.TAIL_FREE} | {o: rnd.randrange(4, 0x80) << 8 for o in O.FX_TYPE_OFFSETS}
    notes = {t: {1, *rnd.sample(range(2, NOTES_N), 10)} for t in own}
    pitch = {(t, b): rnd.randrange(24, 100) << 8 for t in range(16) for b in range(-1, NOTES_N)}

    def turned(t: int, b: int) -> dict[int, int]:
        q = random.Random(f"{seed} {t} {(b + t) // 2}")
        ids = [26, 28, 29, 30, 31, 32] + ([27, 33] if own[t] == SWARMER else [])
        return {i: q.randrange(0, 0x7F01) for i in q.sample(ids, 2)}

    def fb(b: int) -> bytes:
        f = FR.Frame()
        for o, v in glob.items():
            f.put(o, v)
        for t in range(16):
            ty = own.get(t, WITNESS.get(t))
            on = [x for x in notes.get(t, {1}) if x <= b]
            f.header(FR.MACHINE, t, ty)
            f.header(FR.FILTER, t, (t + seed) % 6)
            f.header(FR.NOTE, t, pitch[t, max(on, default=-1)])
            f.header(FR.LEVEL, t, 0x6400)
            f.put(0xA5A + 2 * t, t)
            f.sound(t, {**sound, **machines.get(ty, {}), **pages[t], **(turned(t, b) if t in own and b > 0 else {})})
            if b in notes.get(t, {1}):
                f.trigger(t, masks=(34, 38))
        return f.to_bytes()
    return fb


def lookup(m2, st) -> str:
    """where the nine words of stock's lookup name the tables: L2, DDR or MIXED"""
    from dnfw.waverider import ldtables as T
    words = [((m2.word(st, a) or 0) & 0xFFFFFFFF, m, v) for a, m, v in T.patches()]
    if all(w & ~m & 0xFFFFFFFF == v for w, m, v in words):
        return "L2"
    return "DDR" if all(w == T.lent(w & m | v, m) for w, m, v in words) else "MIXED"


def same_in_both(m2, st) -> bool:
    """every word stock's lookup can name is the same in L2 and in the copy: whatever mixture of the nine words, old and new,
    an interrupt between two of their writes could meet, it reads the right tables"""
    from dnfw.waverider import ldtables as T, lou
    return all(m2.word(st, a) == m2.word(st, a + T.delta()) for a in range(*lou.TAB_LINES, 4))


def voices(m2, st) -> tuple[tuple[int, ...], int]:
    """the 14 voices' slots of both machines, each kept row address as L2's, and how many of them name the copy"""
    from dnfw.waverider import ldtables as T
    d, (lo, hi), away = T.delta(), T.STOCK, 0
    out = []
    for base, size, *_rest in T.KEPT:
        for a in range(base, base + T.KEPT_SLOTS * size, 4):
            w = (m2.word(st, a) or 0) & 0xFFFFFFFF
            if lo + d <= w < hi + d:
                w, away = w - d, away + 1
            out.append(w)
    return tuple(out), away


class Watch:
    """one run's hooks: wr_ld called ahead through its long reads, the code image made again at once after the cache steps (the
    block's voices run the new words, as on the DSP), and what the loader did in the block. The reference calls it as often in
    each block as the run before it did: the block's frame is unpacked again each time, which alone changes 429 instructions of
    the block after it (measured 2026-12-19, the same on 17 pages, in the one block with 145 calls; no output word)"""

    def __init__(self, env: dict, case: str) -> None:
        self.env, self.row, self.reply = env, {}, None
        self.calls = env.setdefault("tab_calls", {}) if case == "tables" else None
        self.same = env.get("tab_calls", {}) if case == "tabref" else {}

    def ahead(self, r, inv: int) -> bool:
        LD, word = self.env["LD"], self.word(r)
        s = LD.S
        if word(s["INV"]) != inv or word(s["BOOT"]) != LD.BOOT_OK or word(s["ST"]) in (LD.ST_WAIT, LD.ST_BADLIB, LD.ST_L1, LD.ST_X2):
            return False
        return word(s["ST"]) != LD.ST_DONE or word(s["PH"]) == 3

    def word(self, r):
        return lambda a: (self.env["m2"].word(r.state, a) or 0) & 0xFFFFFFFF

    def handler(self, r, b: int) -> None:
        m2, LD, model = self.env["m2"], self.env["LD"], self.env["mdma"]
        was, copies, inv, boot = lookup(m2, r.state), len(model.log), self.word(r)(LD.S["INV"]), self.word(r)(LD.S["BOOT"])
        calls = 0
        while True:
            self.env["handler_path"](r, b)
            calls += 1
            if self.env["why"] or calls >= AHEAD or not (calls < self.same.get(b, 0) or self.ahead(r, inv)):
                break
        if self.calls is not None:
            self.calls[b] = calls
        now, word = lookup(m2, r.state), self.word(r)
        self.row = {"lookup": now, "calls": calls, "both": same_in_both(m2, r.state) if now != was else None,
                    "landed": [int(dst, 16) for _src, dst, _n in model.log[copies:]]}
        if (word(LD.S["INV"]), word(LD.S["BOOT"])) != (inv, boot):
            img = self.env["code_image"](r.state)
            r.data, r.state.concrete, r._cache = img.memory, img.memory, {}

    def hooks(self, b: int) -> dict:
        import sharc_stockout_step as O
        M, m2 = self.env["M"], self.env["m2"]

        def mix(r) -> None:
            self.reply = m2.word_reg(r, "R12")
            O.mark_tx(m2, r.state)
        return {M.m4.UNPACK: lambda r: self.handler(r, b), O.OUTPUT_CALL_SW: mix}

    def block(self, res: dict) -> dict:
        """the block's row: what is compared, as one number a name"""
        import sharc_stockout_step as O
        m2, st = self.env["m2"], res["state"].state
        slots, away = voices(m2, st)
        out = {**O.outputs(m2, st, self.reply), "mono": tuple(v for buf in res["buffer_bits"][0] for v in buf), "slots": slots,
               "instructions": res["instructions"]}
        return {**self.row, "away": away, "peak": peaks(res),
                "sums": {k: v if isinstance(v, int) else zlib.crc32(b"".join((x or 0).to_bytes(4, "little") for x in v or ()))
                         for k, v in out.items()}}


def peaks(res: dict) -> dict[int, float]:
    """the loudest sample of each of the two machines' voices"""
    import numpy as np
    return {ty: max((float(np.abs(np.array(res["buffer_bits"][0][t], np.uint32).view(np.float32)).max())
                     for t, x in tracks().items() if x == ty), default=0.0) for ty in set(tracks().values())}


def judge(LD, lou, run: dict, ref: list[dict]) -> dict[str, bool]:
    """the run against case tabref's ROWS"""
    rows, log = run["rows"], run["log"]
    where = [r["tab"]["lookup"] for r in rows]
    turns = [b for b in range(1, len(rows)) if where[b] != where[b - 1]]
    out = {"three requests, nothing refused": len(log) == 3 and all(e["REFUSED"] == 0 for e in log),
           "the nine words change twice, all of them in one block: the copy's, then L2's": (
               [where[b] for b in turns] == ["DDR", "L2"] and "MIXED" not in where)}
    if not all(out.values()):
        return out
    lend, back = turns
    landed = [(b, at) for b, r in enumerate(rows) for at in r["tab"]["landed"] if lou.TAB[0] <= at < lou.TAB[1]]
    out["at both, L2's tables and the copy hold the same words: any mixture of the nine reads right"] = all(
        rows[b]["tab"]["both"] for b in turns)
    out["no lamp's byte in the room before a whole block has passed on the copy; the tables' copy back before the second"] = (
        len(landed) == 2 and landed[0] == (landed[0][0], lou.TAB[0]) and lend < landed[0][0] < landed[1][0] <= back)
    out["the tables' slot LIVE, out while lent, LIVE again"] = [rows[b]["TAB"] for b in (lend - 1, lend, back - 1, back)] == [1, 0, 0, 1]
    out["every kept row address goes with the words: none names the other place"] = all(
        (r["tab"]["away"] > 0) == (w == "DDR") for r, w in zip(rows, where))
    out["both machines sound (a peak over 0.001) while lent"] = all(
        max(r["tab"]["peak"][ty] for r in rows[lend:back]) > 0.001 for ty in set(tracks().values()))
    n = min(len(rows), len(ref))
    bad: dict[str, list[int]] = {}
    for b in range(n):
        for k, v in rows[b]["tab"]["sums"].items():
            if ref[b]["tab"]["sums"][k] != v:
                bad.setdefault(k, []).append(b)
    print(f"[tables] lent at block {lend}, given back at {back}, {n} blocks; differing: {bad or 'nothing'}", flush=True)
    steps = [(b, rows[b]["tab"]["sums"]["instructions"] - ref[b]["tab"]["sums"]["instructions"]) for b in bad.get("instructions", [])]
    print(f"[tables] instructions, lent less not: {steps or 'the same in every block'}", flush=True)
    out["every block's outputs, voice slots and instructions are the run's with nothing lent"] = n == len(rows) and not bad
    return out
