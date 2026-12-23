"""2.0 load on use under the UI fuzz (scripts/emu_fuzz_ui.py --lamps): wr_ld played by Python at the audio interrupt's
real rate, so csrc/sampler/lou.c's genies go LIVE while the UI is driven at random.

At every return from the audio interrupt (emu_waverider_menu.py --lou-dsp hooks its rte) the model
  1. reads the link's packets the interrupt just put in the TDM transmit buffer (csrc/sampler/link.c, as link16's
     tdm_in reads them) and keeps their pool words;
  2. takes a new request page at lou.REQ_OFF as wr_ld takes it (lou.unpack), places and frees the slots as wr_ld does:
     a place that overlaps a LIVE slot or leaves the pool's blocks refused (W_OVER), a later part of a genie with no
     part of it LIVE refused (x_key), an UNLOAD of a part while a later part of its genie is LIVE refused (x_inuse);
  3. writes wr_ld's page 1 (ST 5, DONE, LIVE, the refused ops) as the DSP's mailbox packet in the TDM receive slots
     14..15, which link.c hands to lou_in at the next interrupt.
It never calls into the firmware (memory reads and writes in the hook only). What it counts, the fuzz judges: a slot
ever overlapping another or outside the blocks, an op refused by the x_key / x_inuse rules (the ColdFire's plan must
never ask for one), and that genies did go LIVE (else the run proved nothing).

The units (put into lamps.c's table by the fuzz's pokes) are emu_lou's: TRX-SD on type 58, RECT and FLNG (insert genies),
POOLFILL (FILT's unit grown), and MACHINEDRUM's two parts on type 5 (events, then render).
"""
from __future__ import annotations

import struct

from dnfw.inserts import design as D
from dnfw.sampler import machines as SM
from dnfw.waverider import loader as LD
from dnfw.waverider import lou

GENIE_TYPE = 58                              # TRX-SD's machine type
MD_TYPE = 5                                  # MACHINEDRUM (engines.machines.LAMP_TYPES)
POOLFILL_WORDS = 2366
UNITS = (lou.genie_word(lou.MACH_ID + GENIE_TYPE), lou.INS_KEY + D.RECT, lou.INS_KEY + D.FLNG, lou.INS_KEY + D.FILT,
         lou.genie_word(lou.MACH_ID + MD_TYPE, 0), lou.genie_word(lou.MACH_ID + MD_TYPE, 1))
CODE_WORDS = (509, 111, 125, POOLFILL_WORDS, 600, 1000)
INSERTS = (D.RECT, D.FLNG, D.FILT)           # the insert types the fuzz picks (their units above)


def unit_pokes(lay: dict) -> list[str]:
    """the fuzz's steps that put the units into lamps.c's table (as emu_lou puts them), and the tables marked sent
    (smp_tables 2: the snapshot's +Drive holds no image, so link.c never sends them; lou.c plans only once they are in, as
    on the unit, where READY comes before any request)"""
    st = [f"poke:{lay['smp_tables']:#x}:00000002"]
    for k, (g, n) in enumerate(zip(UNITS, CODE_WORDS)):
        st += [f"poke:{lay['smp_lamps_umach'] + 4 * k:#x}:{g:08x}", f"poke:{lay['smp_lamps_ucode'] + 4 * k:#x}:{n:08x}"]
    return st + [f"poke:{lay['smp_lamps_units']:#x}:{len(UNITS):08x}"]


class LouDsp:
    def __init__(self, machine, tdm_tx: int, tdm_rx: int):
        self.m, self.tx, self.rx = machine, tdm_tx, tdm_rx
        self.pool: dict[int, int] = {}
        self.slots: dict[int, lou.Slot] = {}
        self.spans = {k: lou.span(n) for k, n in enumerate(CODE_WORDS)}
        self.blocks = lou.blocks()
        self.done = 0
        self.last_pkt: dict[int, int] = {}
        self.page = [0] * 7
        self.n = {"frames": 0, "packets": 0, "requests": 0, "ops": 0, "loads": 0, "unloads": 0, "refused_over": 0,
                  "refused_key": 0, "refused_inuse": 0, "bad_unit": 0, "overlap": 0, "outside": 0, "max_live": 0}
        self.ever_live = 0                   # units ever LIVE (bit k: UNITS[k])

    # -- 1. the link's packets
    def _packets(self) -> None:
        for half in (0, 1):
            raw = bytes(self.m.read(self.tx + (half << 11), 0x800))
            units = []
            for i in range(SM.RX_UNITS):
                x = struct.unpack_from(">I", raw, 4 * (16 * (i >> 3) + 8 + (i & 7)))[0]
                if x >> 16 != SM.TDM_TAG:
                    break
                units.append(x & 0xFFFF)
            if len(units) != SM.RX_UNITS or units[0] != SM.RX_MAGIC:
                continue
            if units[255] != (SM.LINK_SEED + sum(units[:255])) & 0xFFFF or self.last_pkt.get(half) == units[1]:
                continue
            self.last_pkt[half] = units[1]
            self.n["packets"] += 1
            off, n = units[2] | units[3] << 16, units[252]
            if 4 * off == SM.CMD_OFFSET:
                continue                     # (a command to the sample engine: no pool words)
            for j in range(min(n, SM.RX_WORDS)):
                self.pool[off + j] = units[4 + 2 * j] | units[5 + 2 * j] << 16

    # -- 2. wr_ld
    def _key_live(self, unit: int) -> bool:
        key = lou.key_of(UNITS[unit])
        return any(lou.key_of(UNITS[s.unit]) == key for s in self.slots.values())

    def _later_live(self, unit: int) -> bool:
        key, part = lou.key_of(UNITS[unit]), lou.part_of(UNITS[unit])
        return any(lou.key_of(UNITS[s.unit]) == key and lou.part_of(UNITS[s.unit]) > part for s in self.slots.values())

    def _op(self, o: lou.Op) -> bool:
        """one op as wr_ld does it -> refused"""
        if o.unit >= len(UNITS) or o.slot >= lou.SLOTS:
            self.n["bad_unit"] += 1
            return True
        if o.kind == lou.UNLOAD:
            if o.slot not in self.slots or self.slots[o.slot].unit != o.unit:
                return True
            if self._later_live(o.unit):
                self.n["refused_inuse"] += 1
                return True
            del self.slots[o.slot]
            self.n["unloads"] += 1
            return False
        span = self.spans[o.unit]
        inside = any(lo <= o.place and o.place + span <= hi for lo, hi in self.blocks)
        if (o.slot in self.slots or not inside or o.place % lou.PLACE_ALIGN
                or any(o.place < s.place + s.span and o.place + span > s.place for s in self.slots.values())):
            self.n["refused_over"] += 1
            return True
        if lou.part_of(UNITS[o.unit]) and not self._key_live(o.unit):
            self.n["refused_key"] += 1
            return True
        self.slots[o.slot] = lou.Slot(o.unit, o.place, span)
        self.n["loads"] += 1
        return False

    def _serve(self) -> None:
        base = lou.REQ_OFF // 4
        head = [self.pool.get(base + k, 0) for k in range(4)]
        m = min(head[2], lou.OPS_MAX)
        got = lou.unpack([self.pool.get(base + k, 0) for k in range(4 + 2 * m)])
        if got is None or got[0] == self.done:
            return
        seq, ops = got
        refused = 0
        for j, o in enumerate(ops):
            if self._op(o):
                refused |= 1 << min(j, 31)
        self.done = seq
        self.n["requests"] += 1
        self.n["ops"] += len(ops)
        live = sum(1 << s for s in self.slots)
        self.page = [seq, seq, 0, (lou.W_INUSE << 8) if refused else 0, 0, live, refused]

    def _check(self) -> None:
        ss = list(self.slots.values())
        self.n["outside"] += sum(1 for s in ss if not any(lo <= s.place and s.place + s.span <= hi for lo, hi in self.blocks))
        self.n["overlap"] += sum(1 for i, a in enumerate(ss) for b in ss[i + 1:]
                                 if a.place < b.place + b.span and b.place < a.place + a.span)
        self.n["max_live"] = max(self.n["max_live"], len(ss))
        for s in ss:
            self.ever_live |= 1 << s.unit

    # -- 3. wr_ld's page 1, as the DSP's mailbox packet
    def _answer(self) -> None:
        u = [SM.MBX_MAGIC, LD.OUT_TAG | 1 << 8 | LD.ST_DONE] + [h for w in self.page for h in (w & 0xFFFF, w >> 16)]
        u += [0] * (63 - len(u))
        u.append((SM.LINK_SEED + sum(u)) & 0xFFFF)
        data = b"".join(struct.pack(">I", SM.TDM_TAG << 16 | v) for v in u)
        for half in (0, 1):
            base = self.rx + (half << 11)
            for i in range(64):
                self.m.write(base + 4 * (16 * (i >> 1) + 14 + (i & 1)), data[4 * i:4 * i + 4])

    def frame(self) -> None:
        """at the audio interrupt's rte"""
        self.n["frames"] += 1
        self._packets()
        self._serve()
        self._check()
        self._answer()

    def report(self) -> dict:
        return {**self.n, "ever_live": self.ever_live, "live_now": sorted(s.unit for s in self.slots.values())}
