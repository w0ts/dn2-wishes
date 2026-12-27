"""(2026-12-18) wr_ld's UNLOAD check for the filter units, FILTER 2 and the send effects (ldserve x_inuse), run by a small
interpreter (test/ldserve_run.py) and held to dnfw.waverider.lou.filter_in_use: a filter unit is in use while a voice slot
runs it (filter 1's model by a2f's TAG, or FILTER 2's TYPE) and sounds (its last block's peak after the AMP); a send effect's
unit while the send runs it. And x_room, whose blocks are x_inpool's table. Needs the MD ROM (the layout)."""
from __future__ import annotations

import random
import struct
import unittest

from dnfw.engines.analog2.filters import program as AP
from dnfw.filter2 import design as F2
from dnfw.inserts import design as D
from dnfw.perc import program as PP
from dnfw.rift import walk as RW
from dnfw.waverider import ldareas, ldserve, loader as LD, lou, reloc as RL

from .ldserve_run import run, x2

BUF = 0x2C0000                              # (the test's: 16 buffers of 32 floats)
LEVEL = 2.0 ** -16


def bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def memory(tags: list[int], f2: list[int], peaks: list[float], at: int = 17) -> dict[int, int]:
    """each slot's TAG, FILTER 2 TYPE (w1 bits 28..31, its other fields full) and buffer (one sample, sign by slot)"""
    mem: dict[int, int] = {}
    for s in range(16):
        mem[AP.STATE + 64 * s + 4 * AP.TAG] = tags[s]
        mem[F2.slots_ddr() + 16 * s + 4] = f2[s] << 28 | 0x0FFFFFFF
        mem[AP.BUFFERS + 4 * s] = BUF + 128 * s
        mem[BUF + 128 * s + 4 * ((at + s) % 32)] = bits(-peaks[s] if s % 2 else peaks[s])
    return mem


def in_use(key: int, mem: dict[int, int]) -> dict[str, int]:
    return run(x2(ldserve._x_inuse, ldserve._x_key), "x_inuse", {"R12": key, "I4": lou.slot_ddr(0)}, mem)


FILT_KEYS = [lou.FILT_KEY + y for y in range(7, 12)] + [lou.F2_KEY]


class FilterInUseTest(unittest.TestCase):
    def test_a_sounding_slot_holds_its_filters(self) -> None:
        none, quiet = [0] * 16, [0.0] * 16
        for s in (0, 7, 15):
            tags = [2 if u == s else 0 for u in range(16)]          # LADR
            loud = [0.25 if u == s else 0.0 for u in range(16)]
            self.assertEqual(in_use(0x408, memory(tags, none, loud))["R10"], 1)
            self.assertEqual(in_use(0x408, memory(tags, none, quiet))["R10"], 0, "a silent voice lets go")
            self.assertEqual(in_use(0x407, memory(tags, none, loud))["R10"], 0, "another model")
            self.assertEqual(in_use(lou.F2_KEY, memory(tags, none, loud))["R10"], 0)
            f2 = [8 if u == s else 0 for u in range(16)]            # FILTER 2 TYPE LADR: the model's unit and FILTER 2's
            self.assertEqual(in_use(0x408, memory(none, f2, loud))["R10"], 1)
            self.assertEqual(in_use(lou.F2_KEY, memory(none, f2, loud))["R10"], 1)
            other = [0.25 if u != s else 0.0 for u in range(16)]    # only the others sound
            self.assertEqual(in_use(lou.F2_KEY, memory(none, f2, other))["R10"], 0)

    def test_as_the_reference(self) -> None:
        rnd = random.Random(0x1218)
        seen = {0: 0, 1: 0}
        for _ in range(1500):
            tags = [rnd.choice((0, 0, 0, 1, 2, 3, 4, 5)) for _ in range(16)]
            f2 = [rnd.choice((0, 0, 0, *range(12))) for _ in range(16)]
            peaks = [rnd.choice((0.0, 0.0, 0.0, LEVEL * 0.99, LEVEL, 1.5, 1e-38)) if rnd.random() < 0.3 else 0.0 for _ in range(16)]
            key = rnd.choice(FILT_KEYS)
            got = in_use(key, memory(tags, f2, peaks, rnd.randrange(32)))["R10"]
            self.assertEqual(got, int(lou.filter_in_use(key, tags, f2, peaks)), (hex(key), tags, f2, peaks))
            seen[got] += 1
        self.assertGreater(min(seen.values()), 200, "both answers")

    def test_the_level_is_percs(self) -> None:
        self.assertEqual(ldserve.INUSE_LEVEL, bits(PP.MNM_QUIET_LEVEL))

    def test_its_cost_is_bounded(self) -> None:
        """the dearest: every slot runs the filter through FILTER 2, every buffer silent to its last word"""
        steps = in_use(lou.F2_KEY, memory([0] * 16, [11] * 16, [0.0] * 16))["steps"]
        self.assertLess(steps, 4000)


class MachineInUseTest(unittest.TestCase):
    """a machine genie's key, its type: PERC's own types by PERC's rest count, the RIFT walk's (RIFT's and the wide machines'
    runtime slots, which PERC counts no rests for) by the slot's last block"""

    def machines(self, types: list[int], rests: list[int], peaks: list[float], at: int = 17) -> dict[int, int]:
        mem = memory([0] * 16, [0] * 16, peaks, at)
        for s in range(16):
            mem[PP.MNM_SCRATCH + PP.TYPES_OFF + 4 * s] = types[s]
            mem[PP.MNM_SCRATCH + PP.RESTS_OFF + 4 * s] = rests[s]
        return mem

    def test_the_walks_types_are_the_masks(self) -> None:
        for t in range(128):
            self.assertEqual(bool(ldserve.walk_mask() << t // 4 & 1 << 31), t in RW.ENTRY_TYPES, t)

    def test_a_wide_machine_sounds_whatever_the_rests_say(self) -> None:
        for t in (36, 41, 47, 64, 95):
            for s in (0, 7, 15):
                types, loud = ([x if u == s else 0 for u in range(16)] for x in (t, 0.25))
                for rests in ([PP.MNM_REST_AT] * 16, [0] * 16):
                    self.assertEqual(in_use(t, self.machines(types, rests, loud))["R10"], 1, (t, s))
                    self.assertEqual(in_use(t, self.machines(types, rests, [0.0] * 16))["R10"], 0, "a silent voice lets go")

    def test_as_the_references(self) -> None:
        rnd = random.Random(0x1219)
        seen = {(w, r): 0 for w in (False, True) for r in (0, 1)}
        own = (5, 8, 11, 17, 20, 48, 58, 62)               # (PERC counts their rests; 8, 11, 17: 2.1 the sample types)
        for _ in range(1500):
            near = (*rnd.sample(own, 2), *rnd.sample(RW.ENTRY_TYPES, 2))
            types = [rnd.choice((0, 2, *near)) for _ in range(16)]
            rests = [rnd.choice((0, 64, 2047, 2048, 2048)) if rnd.random() < 0.5 else 2048 for _ in range(16)]
            peaks = [rnd.choice((0.0, LEVEL * 0.99, LEVEL, 1.5)) if rnd.random() < 0.2 else 0.0 for _ in range(16)]
            key = rnd.choice(near)
            walk = key in RW.ENTRY_TYPES
            want = lou.walk_in_use(key, types, peaks) if walk else lou.in_use(key, types, rests, PP.MNM_REST_AT)
            got = in_use(key, self.machines(types, rests, peaks, rnd.randrange(32)))["R10"]
            self.assertEqual(got, int(want), (key, types, rests, peaks))
            seen[walk, got] += 1
        self.assertGreater(min(seen.values()), 50, "both answers, both kinds")

    def test_the_sample_types_hold_the_engines_genie(self) -> None:
        """(2.1, the dt2 lamp) the type alias: a sounding voice of any sample type (8..13, 17) holds the one genie, key 8;
        a key of another sample type is held by nothing (no genie has it), the other types are not aliased"""
        from dnfw.sampler import dt2lamp, machines as SM
        if not dt2lamp.ENABLED:
            self.skipTest("the sample engines are the base's")
        for t in SM.TYPES:
            for s in (0, 9, 15):
                types = [t if u == s else 0 for u in range(16)]
                for rests, want in (([0] * 16, 1), ([PP.MNM_REST_AT] * 16, 0)):
                    mem = self.machines(types, rests, [0.0] * 16)
                    self.assertEqual(in_use(dt2lamp.KEY_TYPE, mem)["R10"], want, (t, s))
                    self.assertEqual(int(lou.in_use(dt2lamp.KEY_TYPE, types, rests, PP.MNM_REST_AT)), want)
                    if t != dt2lamp.KEY_TYPE:
                        self.assertEqual(in_use(t, mem)["R10"], 0, (t, s))
        for t in (7, 14, 16, 18, 40, 127):
            types = [t] * 16
            self.assertEqual(in_use(dt2lamp.KEY_TYPE, self.machines(types, [0] * 16, [0.0] * 16))["R10"], 0, t)
            self.assertEqual(dt2lamp.key_type(t), t)

    def test_its_cost_is_bounded(self) -> None:
        """the dearest: every slot on a wide machine, every buffer silent to its last word"""
        self.assertLess(in_use(95, self.machines([95] * 16, [0] * 16, [0.0] * 16))["steps"], 4000)


class SendInUseTest(unittest.TestCase):
    def test_a_send_that_runs_holds_its_unit(self) -> None:
        words = dict(ldserve.send_words())
        self.assertEqual(set(words), {lou.INS_KEY + t for t in (D.FDN8, D.XDLY, D.JUNO)})
        for key, at in words.items():
            self.assertEqual(in_use(key, {})["R10"], 0)
            self.assertEqual(in_use(key, {at: 1})["R10"], 1)
            for other in set(words) - {key}:
                self.assertEqual(in_use(other, {at: 1})["R10"], 0)
            self.assertEqual(in_use(lou.INS_KEY + D.RECT, {at: 1})["R10"], 0)

    def test_an_insert_record_still_holds_its_unit(self) -> None:
        for t in (D.FDN8, D.XDLY, D.JUNO, D.RECT):
            for rec in (0, 17, D.RECORDS - 1):
                at = D.TABLE + 4 * D.FIELDS * rec
                word = t if t < 1 << D.TYPE_BITS else (t - D.EXT_BASE) << D.TYPE_BITS
                self.assertEqual(in_use(lou.INS_KEY + t, {at: word})["R10"], 1)
                self.assertEqual(in_use(lou.INS_KEY + D.FUZZ, {at: word})["R10"], 0)

    def test_the_bus_pass_gives_the_sends_words_back(self) -> None:
        """cur is among the words an instance swaps (PERSIST): between two blocks it is the send's"""
        from dnfw.fdn8 import program as FP
        self.assertIn("cur", FP._PERSIST)


class RoomTest(unittest.TestCase):
    def room(self, place: int, span: int, mem: dict[int, int] | None = None, unit: int = 3) -> dict[str, int]:
        pools = {LD.x2_pools_dm() + 4 * k: w for k, w in enumerate(w for e in ldareas.pool_table() for w in e)}
        r = run(x2(ldserve._x_room, ldareas._x_inpool), "x_room", {"R12": unit, "R13": place, "R15": 0x123},
                {**pools, LD.S["POS"]: span, **(mem or {})})
        self.assertEqual((r["R12"], r["R13"], r["R15"]), (unit, place, 0x123))
        return r

    def test_a_place_inside_one_block_alone(self) -> None:
        for lo, hi in lou.blocks():
            self.assertEqual(self.room(lo, hi - lo)["R9"], 0)
            self.assertEqual(self.room(hi - 0x100, 0x100)["R9"], 0)
            self.assertEqual(self.room(hi - 0x100, 0x120)["R9"], lou.W_PLACE)
            self.assertEqual(self.room(lo + 0x20, 0x20)["R9"], lou.W_PLACE)
        for lo, _hi in (*lou.DDR_POOL, *lou.L1_POOL, (0x20000000, 0)):
            self.assertEqual(self.room(-(-lo // 0x100) * 0x100, 0x100)["R9"], lou.W_PLACE)

    def test_over_a_slot_and_twice(self) -> None:
        lo = lou.blocks()[1][0]
        held = {lou.slot_ddr(4) + 4 * k: w for k, w in enumerate((lou.S_LIVE, 9, lo + 0x400, 0x200))}
        self.assertEqual(self.room(lo + 0x300, 0x100, held)["R9"], 0)
        self.assertEqual(self.room(lo + 0x300, 0x120, held)["R9"], lou.W_OVER)
        self.assertEqual(self.room(lo + 0x600, 0x100, held)["R9"], 0)
        self.assertEqual(self.room(lo, 0x100, held, unit=9)["R9"], lou.W_DUP)
        self.assertEqual(RL.A_L2, 1)


class FieldTest(unittest.TestCase):
    """x_rel and x_drel (one copy of the field's two lanes since 2026-12-18) against reloc's byte-wise reference"""

    CODE = 0x200A0000

    def code(self, seed: int) -> bytearray:
        rnd = random.Random(seed)
        return bytearray(rnd.randrange(256) for _ in range(64))

    def mem(self, b: bytes) -> dict[int, int]:
        return {self.CODE + i: int.from_bytes(b[i:i + 4], "little") for i in range(0, len(b), 4)}

    def back(self, mem: dict[int, int]) -> bytes:
        return b"".join(mem[self.CODE + i].to_bytes(4, "little") for i in range(0, 64, 4))

    def test_x_rel_both_lanes(self) -> None:
        lines = x2(ldserve._x_reloc)
        lo, hi = 0x80D7FF, 0x80F000
        for seed in range(60):
            b = self.code(seed)
            off = 2 * (seed % 24)
            v = random.Random(seed ^ 99).choice((lo - 1, lo, lo + 1, hi, hi + 1, (lo + hi) // 2))
            RL.field_put(b, off, v)
            move = random.Random(seed ^ 7).choice((-0x200000, 0x3B0000, 1, -1))
            mem = self.mem(b)
            r = run(lines, "x_rel", {"R12": self.CODE + off, "R13": lo, "R14": hi, "R15": move & 0xFFFFFFFF}, mem)
            ok = lo < v <= hi
            if ok:
                RL.field_put(b, off, v + move)
            self.assertEqual((r["R10"], self.back(mem)), (int(ok), bytes(b)), (seed, hex(v)))
            self.assertEqual([r[f"R{k}"] for k in (12, 13, 14)], [self.CODE + off, lo, hi])

    def test_x_drel_both_lanes(self) -> None:
        lines = x2(ldserve._x_reloc, ldareas._x_drel, ldareas._x_apair)
        size, place = 0x300, 0x200C1000
        for seed in range(120):
            b = self.code(seed)
            off, j = 2 * (seed % 30), seed % 3
            ref = random.Random(seed ^ 5).choice((0, 4, size - 4, size, -4))
            for k, at in enumerate(RL.FIELD32):
                if off + at < 64:
                    b[off + at] = (RL.area_link(j) + ref) >> 8 * k & 0xFF
            mem = self.mem(b)
            mem |= {LD.S["AN"]: 3, LD.S["CN"]: 16, LD.S["CSLOT"]: 2, LD.S["CPLACE"]: self.CODE}
            mem |= {lou.apair_ddr(2) + 16 * j: place, lou.apair_ddr(2) + 16 * j + 4: place + size}
            r = run(lines, "x_drel", {"R12": RL.data_reloc(j, off)}, mem)
            ok = 0 <= ref < size and off + 6 <= 64
            if ok:
                for k, at in enumerate(RL.FIELD32):
                    b[off + at] = (place + ref) >> 8 * k & 0xFF
            self.assertEqual((r["R10"], self.back(mem)), (int(ok), bytes(b)), (seed, hex(ref)))
        self.assertEqual(run(lines, "x_drel", {"R12": RL.data_reloc(3, 0)}, dict(mem))["R10"], 0, "no area 3")


if __name__ == "__main__":
    unittest.main()
