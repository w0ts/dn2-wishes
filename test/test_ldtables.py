"""(2026-12-19) the tables' room, the DSP's half (dnfw.waverider.ldtables), in the small interpreter (test/ldserve_run.py): the
copies made at power-on, good and failed in every way; the room lent and brought back through the loader's whole serving code,
every write of it in order. Needs the MD ROM (the layout)."""
from __future__ import annotations

import functools
import os
import pathlib
import random
import struct
import unittest

from dnfw.image import bootstream
from dnfw.waverider import dsp, ldserve, ldtables as T, loader as LD, lou, mdma

from .ldserve_run import run, x2

S = LD.S
STAT, CFG = mdma.reg(mdma.DST_CH, "STAT"), mdma.reg(mdma.DST_CH, "CFG")
SLOT = lou.slot_ddr(lou.TAB_SLOT)
COPY = lou.TAB_REC + 4 * LD.UNIT_HDR
UNITS = 43
SERVE = [*ldserve.serve_program(), ("ld_out", "RTS;", None), ("ld_l1bad", "R9 = 0x7;", None), (None, "RTS;", None),
         ("ld_sm", "JUMP {t};", "x_sm"), *ldserve.x2_program()]
BOOT = [*T.boot_program(), *x2(ldserve._x_small, ldserve._x_dma)[:-5]]        # (x_small holds x_inrange's answers)


@functools.cache
def stock_words(seed: int = 1) -> dict[int, int]:
    """L2's tables, and the nine words of stock's lookup (the halfword beside each a random one). Not to be written in"""
    rnd = random.Random(seed)
    words = {a: rnd.getrandbits(32) for a in range(*lou.TAB_LINES, 4)}
    return words | {a: rnd.getrandbits(32) & m | v for a, m, v in T.patches()}


class Writes(dict):
    """the memory, with the words written since the last look, in order"""

    def __missing__(self, _at: int) -> int:
        return 0

    def __init__(self, *a) -> None:
        super().__init__(*a)
        self.log: list[int] = []

    def __setitem__(self, k: int, v: int) -> None:
        self.log.append(k)
        super().__setitem__(k, v)


class Dsp:
    """the words, MDMA1 (it copies when both channels are enabled; CORRUPT: copy number -> the word it spoils; DROP: it says
    done and copies nothing) and the cache steps (counted)"""

    def __init__(self, mem: dict[int, int]) -> None:
        self.mem, self.caches, self.hold, self.error, self.drop, self.copies = Writes(mem), 0, 0, False, False, 0
        self.corrupt: dict[int, int] = {}
        for k, w in enumerate(LD._words(LD.l1_image())):
            self.mem[LD.X_DM + 4 * k] = w
        for k, w in enumerate(LD._words(LD.x2_image())):                        # (the pools' and ranges' words ldr2 reads)
            self.mem[lou.POOL_A[0] + 4 * k] = w

    def cache(self, r: dict) -> None:
        self.caches += 1
        keep = {k: v for k, v in r.items() if k not in ("R9", "R10", "R11", "I0")}
        out = run(T.kept_lines(), "kr_go", {**r, "M6": 1}, self.mem)
        assert {k: out[k] for k in keep} == keep, "the L1 part changes a register its callers keep"

    def run(self, lines: list, label: str) -> None:
        run(lines, label, {"M6": 1}, self.mem, 200000, {LD.X_SW: self.cache})
        m, src, dst = self.mem, mdma.SRC_CH, mdma.DST_CH
        for ch in (src, dst):
            if m.get(mdma.reg(ch, "STAT"), 0) == mdma.STAT_W1C:             # (its bits are written 1 to clear)
                m[mdma.reg(ch, "STAT")] = 0
        if not (m.get(mdma.reg(src, "CFG"), 0) & 1 and m.get(CFG, 0) & 1) or m.get(STAT, 0) & mdma.STAT_IRQDONE:
            return
        if self.error:
            m[STAT] = mdma.STAT_IRQERR
        elif self.hold:
            self.hold -= 1
            m[STAT] = mdma.STAT_RUN & 0x200
        else:
            a, b = m[mdma.reg(src, "ADDRSTART")], m[mdma.reg(dst, "ADDRSTART")]
            for k in range(0 if self.drop else m[mdma.reg(src, "XCNT")] * mdma.BURST // 4):
                m[b + 4 * k] = m.get(a + 4 * k, 0)
            if self.copies in self.corrupt:
                m[b + 4 * self.corrupt[self.copies]] ^= 1
            self.copies += 1
            m[STAT] = mdma.STAT_IRQDONE


def booted(before: dict[int, int] | None = None, **how) -> tuple[Dsp, int]:
    """the boot part from ST_TABS to ST 5 -> the DSP, the blocks it took. BEFORE: what the memory held besides. The words of the
    loader's the library's sum used come in as it leaves them (the runner, 2026-12-19: the compare began past the tables)"""
    left = {S["POS"]: 0x19437, S["SUM"]: 0x6D969418, S["WAITB"]: 7}
    d = Dsp({**stock_words(), S["ST"]: LD.ST_TABS, S["SEEN_UNITS"]: UNITS, **left, **(before or {})})
    for k, v in how.items():
        setattr(d, k, v)
    for n in range(1, 200):
        d.run(BOOT, "x_tabs")
        if d.mem[S["ST"]] == LD.ST_DONE:
            return d, n
    raise AssertionError("the boot part does not end")


def same_in_both(mem: dict[int, int]) -> bool:
    """every word of stock's tables is the same in L2 and where the copy is"""
    return all(mem.get(a) == mem.get(a + T.delta(), -1) for a in range(*T.STOCK, 4))


LENT = {a: T.lent(v | 0x5A5A5A5A & m, m) for a, m, v in T.patches()}


def has_imm32(first: int) -> bool:
    """FIRST, a 48-bit instruction's first halfword, is of a form with 32 bits of data or address: ureg = data32 (type 17),
    DM(addr32) (14, whole words and bytes or half words),
    DM(data32, I) (15), DM(I, M) = data32 (16), a bit operation (18), MODIFY(I, data32) (19)"""
    return first >> 8 in (0x0F, 0x14, 0x16) or first >> 10 in (0x04, 0x06) or first >> 13 == 0b101 or first >> 12 == 0x9


class LookupTest(unittest.TestCase):
    def test_the_patches_are_stocks_lookup_and_all_of_it(self) -> None:
        """every instruction in stock's loaded L1 code with a 32-bit immediate or address in T1..T3 (its two halfwords, high
        then low, after a first halfword of one of those forms): the lookup's nine, and the five of the builders, which run
        once at power-on before the loader"""
        stream = next(pathlib.Path(os.environ["DT2_SECTIONS"]).glob("section_7*")).read_bytes()
        found = {}
        for base, data in bootstream.load_regions(stream):
            for k in range(2, len(data) - 3, 2) if base & 0x0FF00000 == 0x08300000 else ():
                hi, lo = struct.unpack_from("<2H", data, k)
                if T.STOCK[0] <= hi << 16 | lo < T.STOCK[1] and has_imm32(struct.unpack_from("<H", data, k - 2)[0]):
                    found[base + k] = hi << 16 | lo
        builders = {0x1C46C5, 0x1C46F8, 0x1C46FE, 0x1C4839, 0x1C495D}
        self.assertEqual({a: w for a, w in found.items() if a not in {dsp.sw_to_load(sw) + 2 for sw in builders}},
                         {dsp.sw_to_load(sw) + 2: at for sw, at in T.LOOKUP.items()})
        self.assertEqual(len(found), len(T.LOOKUP) + len(builders))

    def test_a_patch_changes_the_high_halfword_alone(self) -> None:
        for (a, m, v), at in zip(T.patches(), T.LOOKUP.values()):
            lane = 16 if m == 0xFFFF else 0
            self.assertEqual(v >> lane, at >> 16)
            got = T.lent(0x12345678 & m | v, m)
            self.assertEqual((got & m, (got >> lane & 0xFFFF) << 16 | at & 0xFFFF), (0x12345678 & m, at + T.delta()), hex(a))


class BootTest(unittest.TestCase):
    def test_the_copies_the_record_and_the_slot(self) -> None:
        d, n = booted()
        m, words = d.mem, [stock_words()[a] for a in range(*lou.TAB, 4)]
        self.assertLess(n, 45)
        self.assertTrue(same_in_both(m))
        self.assertEqual([m[COPY + 4 * k] for k in range(lou.TAB_WORDS)], words)
        self.assertEqual({off: m[lou.TAB_REC + off] for off, _w in T.record_head()}, dict(T.record_head(LD.sum_words(words))))
        self.assertEqual((m[S["SEEN_UNITS"]], m[lou.uidx_ddr() + 4 * UNITS]), (UNITS + 1, lou.TAB_REC))
        self.assertEqual([m[SLOT + 4 * k] for k in range(8)],
                         [lou.S_LIVE, UNITS, lou.TAB[0], 4 * lou.TAB_WORDS, lou.TAB_REC, lou.TAB_KEY, 9, 1])
        self.assertEqual([m[SLOT + 32 + 4 * k] for k in range(9)], [T.lent(stock_words()[a], mk) for a, mk, _v in T.patches()])
        self.assertEqual(m[S["LIVE"]], 1 << lou.TAB_SLOT)
        self.assertEqual([m[S[k]] for k in ("PH", "POS", "SUM", "WAITB")], [0] * 4)
        self.assertEqual({a: m[a] for a in LENT}, {a: stock_words()[a] for a in LENT}, "stock's lookup is not touched")
        self.assertEqual(d.caches, 2)

    def test_a_failed_copy_never_lends_the_room(self) -> None:
        """MDMA1 busy, an error, no end, one bit wrong in either copy (the first word, a middle one, the last), a lookup word
        that is not stock's: ST 5, and no unit, no slot"""
        look, rec = (lou.TAB_LINES[1] - lou.TAB_LINES[0]) // 4 - 1, lou.TAB_WORDS - 1
        site = T.patches()[5][0]
        bad = [{"before": {CFG: 1}}, {"error": True}, {"hold": 10 ** 6}, {"before": {site: 0x80608060}},
               *({"corrupt": {c: w}} for c, last in ((0, look), (1, rec)) for w in (0, 16, 30000, last))]
        for how in bad:
            d, _n = booted(**how)
            self.assertEqual((d.mem.get(S["LIVE"], 0), d.mem[S["SEEN_UNITS"]], d.mem.get(SLOT, 0)), (0, UNITS, 0), how)
            self.assertEqual([d.mem[S[k]] for k in ("PH", "POS", "SUM", "WAITB")], [0] * 4, how)

    def test_what_the_boot_before_left_in_ddr_is_not_trusted(self) -> None:
        """DDR keeps its words over a restart: a copy that is another build's, and an MDMA1 that copies nothing"""
        old = {a + T.delta(): w ^ 1 for a, w in stock_words().items() if a < lou.TAB_LINES[1]}
        self.assertEqual(booted(before=old)[0].mem[S["LIVE"]], 1 << lou.TAB_SLOT)
        self.assertEqual(booted(before=old, drop=True)[0].mem.get(S["LIVE"], 0), 0)


class LendTest(unittest.TestCase):
    """the loader's serving code, a request at a time"""

    def ask(self, d: Dsp, ops: list[lou.Op], seq: int) -> list[list[int]]:
        """the words written in each block until the request is done"""
        for k, w in enumerate(lou.pack(seq, ops)):
            d.mem[lou.req_ddr() + 4 * k] = w
        out = []
        for _n in range(400):
            d.mem.log = []
            d.run(SERVE, "ld_serve")
            out.append(list(d.mem.log))
            if d.mem[S["DONE"]] == seq:
                return out
        raise AssertionError("the request is not done")

    def lend(self) -> Dsp:
        d, _n = booted()
        self.ask(d, [lou.Op(lou.UNLOAD, lou.TAB_SLOT, UNITS)], 1)
        return d

    def test_lending_writes_the_nine_words_in_one_block_and_no_table(self) -> None:
        d, _n = booted()
        before = dict(d.mem)
        wrote = self.ask(d, [lou.Op(lou.UNLOAD, lou.TAB_SLOT, UNITS)], 1)
        at = [k for k, w in enumerate(wrote) if set(w) & set(LENT)]
        self.assertEqual((len(at), set(LENT) <= set(wrote[at[0]])), (1, True))
        self.assertEqual({a: d.mem[a] for a in LENT}, {a: T.lent(before[a], m) for a, m, _v in T.patches()})
        self.assertEqual((d.mem[S["REFUSED"]], d.mem[S["LIVE"]]), (0, 0))
        self.assertTrue(same_in_both(d.mem), "any mixture of the nine words, old and new, reads the same tables")

    def test_lending_is_never_refused_and_a_lamps_load_waits_a_block(self) -> None:
        """asked for in the same request, the lamp's copy starts in a later block than the nine words"""
        d, _n = booted()
        rec = 0x80A00100
        head = [LD.UNIT_MAGIC, lou.MACH_ID + 58, LD.POOL_DM, 64, 0, LD.sum_words(list(range(64))), 0, 0]
        for k, w in enumerate([*head, *range(64)]):
            d.mem[rec + 4 * k] = w
        d.mem[lou.uidx_ddr()] = rec
        wrote = self.ask(d, [lou.Op(lou.UNLOAD, lou.TAB_SLOT, UNITS), lou.Op(lou.LOAD, 0, 0, lou.TAB[0])], 1)
        words = next(k for k, w in enumerate(wrote) if set(w) & set(LENT))
        lamp = next(k for k, w in enumerate(wrote) if any(lou.TAB[0] <= a < lou.TAB[1] for a in w) or CFG in w)
        self.assertEqual((d.mem[S["REFUSED"]], d.mem[S["LIVE"]]), (0, 1))
        self.assertGreater(lamp, words)
        back = self.ask(d, [lou.Op(lou.LOAD, lou.TAB_SLOT, UNITS, lou.TAB[0])], 2)
        self.assertEqual(d.mem[S["WHY"]], lou.W_OVER << 8, "a lamp is in the room: the tables' LOAD refused")
        self.assertFalse(any(set(w) & set(LENT) or CFG in w for w in back))

    def test_the_return_sums_every_word_before_the_first_of_the_nine(self) -> None:
        d = self.lend()
        for a in range(*lou.TAB, 4):
            d.mem[a] = 0x7FC00001
        want = stock_words()
        wrote = self.ask(d, [lou.Op(lou.LOAD, lou.TAB_SLOT, UNITS, lou.TAB[0])], 2)
        self.assertEqual((d.mem[S["REFUSED"]], d.mem[S["LIVE"]]), (0, 1 << lou.TAB_SLOT))
        self.assertEqual({a: d.mem[a] for a in (*LENT, *range(*lou.TAB_LINES, 4))},
                         {a: want[a] for a in (*LENT, *range(*lou.TAB_LINES, 4))}, "every word as at power-on")
        at = [k for k, w in enumerate(wrote) if set(w) & set(LENT)]
        sums = sum(S["SUM"] in w for w in wrote[:at[0]])
        self.assertEqual(len(at), 1)
        self.assertGreaterEqual(sums, lou.TAB_WORDS // LD.CHUNK)
        copy = range(lou.TAB_LOOK, lou.TAB_REC + 4 * (8 + lou.TAB_WORDS))
        self.assertFalse(any(a in copy for w in wrote for a in w), "the copies are never written again")

    def test_a_return_that_does_not_sum_leaves_the_lookup_on_the_copy(self) -> None:
        for word in (0, 40000, lou.TAB_WORDS - 1):
            d = self.lend()
            d.corrupt = {d.copies: word}
            lent = {a: d.mem[a] for a in LENT}
            wrote = self.ask(d, [lou.Op(lou.LOAD, lou.TAB_SLOT, UNITS, lou.TAB[0])], 2)
            self.assertEqual((d.mem[S["WHY"]], d.mem[S["LIVE"]], d.mem[SLOT]), (lou.W_SUM << 8, 0, lou.S_FREE))
            self.assertFalse(any(set(w) & set(LENT) for w in wrote))
            self.assertEqual({a: d.mem[a] for a in LENT}, lent)
            self.ask(d, [lou.Op(lou.LOAD, lou.TAB_SLOT, UNITS, lou.TAB[0])], 3)
            self.assertEqual(d.mem[S["LIVE"]], 1 << lou.TAB_SLOT, "the next try")
            self.assertEqual({a: d.mem[a] for a in LENT}, {a: stock_words()[a] for a in LENT})


class KeptRowsTest(unittest.TestCase):
    """the row addresses the voices keep go with the nine words, in the same block (without it the sound differs with the knobs
    turning, measured in the runner 2026-12-19: seven of eight SWARMER pages)"""

    KEPT = [base + s * size + first + g * step + 4 * k for base, size, first, groups, step in T.KEPT
            for s in range(T.KEPT_SLOTS) for g in range(groups) for k in range(T.KEPT_ROWS)]
    SLOTS = [a for base, size, *_rest in T.KEPT for a in range(base, base + T.KEPT_SLOTS * size, 4)]

    def slots(self, seed: int) -> dict[int, int]:
        """both machines' slots: rows, words that are none (a slot never played, the tables' end), and everywhere else words
        that look like rows and are not"""
        rnd = random.Random(seed)
        kept = set(self.KEPT)
        odd = (0, T.STOCK[0], T.STOCK[1], T.STOCK[1] - 4, T.STOCK[0] - 4, 0x3F800000, 0xFFFFFFFF)
        return {a: rnd.randrange(*T.STOCK, 4) if a not in kept or rnd.random() < 0.8 else rnd.choice(odd) for a in self.SLOTS}

    def test_they_move_with_the_words_and_back(self) -> None:
        ask = LendTest().ask
        for seed in range(4):
            d, _n = booted()
            slots = self.slots(seed)
            d.mem.update(slots)
            in_t = {a for a in self.KEPT if T.STOCK[0] <= slots[a] < T.STOCK[1]}
            wrote = ask(d, [lou.Op(lou.UNLOAD, lou.TAB_SLOT, UNITS)], 1)
            words, rows = ({k for k, w in enumerate(wrote) if set(w) & at} for at in (set(LENT), set(self.KEPT)))
            self.assertEqual((len(words), words), (1, rows), "not in the block of the nine words")
            self.assertEqual({a: d.mem[a] for a in slots}, {a: v + T.delta() * (a in in_t) for a, v in slots.items()})
            ask(d, [lou.Op(lou.LOAD, lou.TAB_SLOT, UNITS, lou.TAB[0])], 2)
            self.assertEqual({a: d.mem[a] for a in slots}, slots, "the return gives every word back")

    def test_another_units_cache_steps_touch_no_slot(self) -> None:
        d, _n = booted()
        d.mem.update(self.slots(9))
        d.mem[LD.KEPT_SEEN] = d.mem[T.patches()[0][0]] & (0xFFFFFFFF ^ T.patches()[0][1])
        d.mem.log = []
        d.cache({**{f"R{n}": n for n in range(9, 16)}, **{f"I{n}": 0 for n in range(5)}, "I3": LD.I3_BASE})
        self.assertEqual(d.mem.log, [])


class LayoutTest(unittest.TestCase):
    def test_the_room_is_stocks_tables_and_no_one_elses(self) -> None:
        lo, hi = lou.TAB
        self.assertTrue(T.STOCK[0] <= lo and hi <= T.STOCK[1])
        self.assertTrue(all(hi <= a or b <= lo for a, b in lou.blocks()))
        self.assertLessEqual(T.boot_sw() + LD.TAB_BOOT // 2, 0xB80000 + (lou.blocks()[0][1] - 0x20000000) // 2)

    def test_the_copies_overlap_nothing(self) -> None:
        mine = [(a, b) for what, a, b, _in in dsp.regions() if "WAVETONE" in what or "the record of their unit" in what]
        self.assertEqual(len(mine), 2)
        rest = [(a, b) for what, a, b, _in in dsp.regions() if (a, b) not in mine]
        self.assertTrue(all(b <= c or d <= a for a, b in mine for c, d in [*rest, *lou.DDR_POOL, *(m for m in mine if m != (a, b))]))
        self.assertTrue(all(dsp.DDR_FLOOR <= a and b <= LD.POOL_DM for a, b in mine))

    def test_the_loader_may_write_the_nine_words_and_no_lamp_may_name_them(self) -> None:
        for a, _m, _v in T.patches():
            self.assertEqual([any(lo <= a < hi for lo, hi in rng) for rng in (LD.x2_ranges(), LD.table_ranges())],
                             [True, False], hex(a))


if __name__ == "__main__":
    unittest.main()
