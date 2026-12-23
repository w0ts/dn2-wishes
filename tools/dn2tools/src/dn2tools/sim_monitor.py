"""The debug monitor (command 80, csrc/devtest/monitor.c, dumps.c) in the simulator: the same sub-commands, statuses, arming,
region selector, never-writable list and self-describing dumps, over a model memory, so `dn2test shell` can be driven
without a unit. A MODEL: the memory reads as a pattern until it is poked, the 'stock functions' are a few Python callables, the
DSP is a dictionary; what the firmware proves about the real ColdFire is `scripts/emu_monitor.py`'s, and
`tests/test_sim_monitor.py` holds this model to the same rules (the tables here are checked against the firmware's source).

Faults (ChannelSim.faults): `no_mon` (a build without command 80: status 2), `no_dsp` (no DSP mailbox in this build).
"""

from __future__ import annotations

import struct
from typing import Callable

from . import protocol as P

SDRAM, SRAM, TDM, MBAR = (0x40000000, 0x48000000), (0x80000000, 0x80010000), (0x4E6E7100, 0x4E6E8100), (0xFC000000, 0xFC100000)
STOCK_LO, STOCK_HI, BSS_HI = 0x40000400, 0x402FC000, 0x466B74D0
SDHC_DATA, IACK0, IACK1, IACK_LEN = 0xFC0CC020, 0xFC0480E0, 0xFC04C0E0, 0x20
SAFE_MBAR = ((0xFC070000, 0xFC080000), (0xFC044000, 0xFC046000), (0xFC0B0000, 0xFC0B1000), (0xFC048000, IACK0), (0xFC04C000, IACK1))
MON_RAM = 0x47700000 + 0xC1000
SCRATCH_LO, SCRATCH_HI = MON_RAM + 0x4000 - 256, MON_RAM + 0x4000
CHUNK_LO, CHUNK_HI = 0x46A40000, 0x46A80000            # the sim's 'our chunk' (never writable)
P0, KIT0, KITS_END, PRJ_LO, PRJ_HI = 0x4121998C, 0x4210D08C, 0x423F890C, 0x42432A00, 0x42432C00
# (id, flags, name, ranges): flags 1 saved by the next SAVE, 2 reboot risk, 4 may hold other saved objects
REGIONS = ((1, 0, "SCRATCH", ((SCRATCH_LO, SCRATCH_HI),)),
           (2, 6, "STOCKRAM", ((STOCK_HI, P0), (KITS_END, PRJ_LO), (PRJ_HI, BSS_HI))),
           (3, 2, "SRAM", ((SRAM[0], SRAM[1]),)),
           (4, 1, "KITS", ((KIT0, KITS_END),)),
           (5, 1, "PATTERNS", ((P0, KIT0),)),
           (6, 1, "PROJECT", ((PRJ_LO, PRJ_HI),)))
NEVERS = ((0x0, 0x40000000), (0x40000000, STOCK_HI), (CHUNK_LO, CHUNK_HI), (BSS_HI, SCRATCH_LO), (SCRATCH_HI, SDRAM[1]),
          (SDRAM[1], SRAM[0]), (SRAM[1], 0xFFFFFFFF))
SEL_SECONDS = 60
DUMPS = ("DIR", "STATE", "LINK", "TASKS", "STACK", "FAULT")
KIT_PTR, FRAMES = 0x42000000, 0x4058F8D4
FUNCS_BASE = 0x40200000


def within(a: int, n: int, lo: int, hi: int) -> bool:
    return lo <= a < hi and n <= hi - a


def overlaps(a: int, n: int, lo: int, hi: int) -> bool:
    return a < hi and a + n > lo


class MonitorSim:
    """one per ChannelSim; `functions` maps a stock-range address to a Python callable(*args) -> d0 (or (d0, a0))"""

    def __init__(self) -> None:
        self.mem: dict[int, int] = {0x800052A0 + k: b for k, b in enumerate(struct.pack(">I", KIT_PTR))}
        self.mem.update({KIT_PTR + 52 + 1163 * t + 0xDE: t + 1 for t in range(16)})        # the kit's sound types 1..16
        self.dsp_mem: dict[int, int] = {}
        self.functions: dict[int, Callable[..., object]] = {FUNCS_BASE: lambda: 42, FUNCS_BASE + 0x10: lambda a, b: a + b,
                                                            FUNCS_BASE + 0x20: lambda: (0x41000000, 0x41000000)}
        self.call = {"state": 0, "seq": 0, "fn": 0, "args": (), "d0": 0, "a0": 0, "at": 0.0}
        self.log: list[tuple[int, int, int, int]] = []
        self.sel_id = 0
        self.sel_gen = 0
        self.sel_at = 0.0
        self.dsp_seq = 0
        self.dsp_req: tuple[int, int, int] | None = None        # served at the next block (poll)
        self.dsp_reply: list[int] = [0] * 8
        self.dump_blob = b""
        self.dump_key: tuple[int, int] | None = None

    # --- memory model --------------------------------------------------------------------------
    def byte(self, a: int) -> int:
        if a in self.mem:
            return self.mem[a]
        if a == FRAMES + 3:
            return 0x34
        return (a + (a >> 8)) & 0xFF

    def read(self, a: int, n: int) -> bytes:
        return bytes(self.byte(a + k) for k in range(n))

    def rd_class(self, a: int, n: int) -> str:
        if n == 0 or a + n > 0xFFFFFFFF:
            return "out"
        if within(a, n, *SDRAM) or within(a, n, *SRAM) or within(a, n, *TDM):
            return "ok"
        if not within(a, n, *MBAR):
            return "out"
        if overlaps(a, n, SDHC_DATA, SDHC_DATA + 4) or overlaps(a, n, IACK0, IACK0 + IACK_LEN) or overlaps(a, n, IACK1, IACK1 + IACK_LEN):
            return "never"
        return "ok" if any(within(a, n, lo, hi) for lo, hi in SAFE_MBAR) else "sens"

    # --- one command ---------------------------------------------------------------------------
    def handle(self, ch, a: bytes) -> tuple[int, bytes]:
        sub = a[0] if a else 0xFF
        now = ch.clock()
        if sub == P.MON_INFO:
            return P.OK, (b"MON1" + struct.pack(">BBHBBII", 1, P.MON_PEEK_MAX, 0x2F | (0 if "no_dsp" in ch.faults else 0x10) | 0x40,
                                                len(DUMPS), int("no_dsp" not in ch.faults), self.call["state"], self.call["seq"])
                          + bytes([len(REGIONS)]) + b"".join(bytes([i, f]) + n.encode().ljust(8, b"\0") for i, f, n, _ in REGIONS))
        if sub == P.MON_PEEK:
            return self._peek(a)
        if sub in (P.MON_POKE, P.MON_CALL, P.MON_SELECT):
            if len(a) < 2 and sub != P.MON_POKE:
                return P.ARGS, b""
            return self._write_side(ch, sub, a, now)
        if sub == P.MON_CALLRES:
            c = self.call
            return P.OK, bytes([c["state"]]) + struct.pack(">IIIII", c["seq"], c["d0"], c["a0"], 1000 if c["state"] == 3 else 0,
                                                           int((now - c["at"]) * 1000) & 0xFFFFFFFF)
        if sub == P.MON_DUMP:
            return self._dump(ch, a)
        if sub == P.MON_DSP:
            return self._dsp(ch, a)
        if sub == P.MON_LOG:
            since = struct.unpack(">I", a[1:5])[0] if len(a) >= 5 else 0
            total = len(self.log)
            if total - since > 32 or since > total:
                since = max(0, total - 32)
            ent = self.log[since:since + 8]
            return P.OK, struct.pack(">IIB", total, since, len(ent)) + b"".join(struct.pack(">IBII", t, k, ad, v) for t, k, ad, v in ent)
        return P.ARGS, b""

    def _peek(self, a: bytes) -> tuple[int, bytes]:
        if len(a) < 3:
            return P.ARGS, b""
        flags, cnt = a[1], a[2]
        if not 1 <= cnt <= P.MON_PEEK_RANGES or len(a) < 3 + 5 * cnt or flags & ~1:
            return P.ARGS, b""
        rs = [struct.unpack(">IB", a[3 + 5 * j:8 + 5 * j]) for j in range(cnt)]
        if any(not 1 <= n <= P.MON_PEEK_MAX for _, n in rs) or 1 + sum(2 + n for _, n in rs) > 151:
            return P.ARGS, b""
        out = bytes([cnt])
        for ad, n in rs:
            c = self.rd_class(ad, n)
            s = 0 if c == "ok" or (c == "sens" and flags & 1) else 4 if c == "never" else 9 if c == "sens" else 6
            out += bytes([s, 0 if s else n]) + (b"" if s else self.read(ad, n))
        return P.OK, out

    def _write_side(self, ch, sub: int, a: bytes, now: float) -> tuple[int, bytes]:
        if sub == P.MON_POKE:
            n = a[1] if len(a) > 1 else 0
            if len(a) < 7 + n or not 1 <= n <= P.MON_POKE_MAX or a[2] != 0:
                return P.ARGS, b""
        elif sub == P.MON_CALL:
            na = a[1]
            if na > 4 or len(a) < 6 + 4 * na:
                return P.ARGS, b""
        elif sub == P.MON_SELECT and (a[1] != 0 and a[1] not in {r[0] for r in REGIONS}):
            return P.ARGS, b""
        if not ch.armed:
            return P.UNARMED, b""
        if not ch.destructive:
            return P.REFUSED, b""
        if sub == P.MON_SELECT:
            ch.last_cmd = now
            self.sel_id, self.sel_gen, self.sel_at = a[1], ch.arm_gen, now
            ch._trace(14, a[1])
            g = next((r for r in REGIONS if r[0] == a[1]), None)
            return P.OK, bytes([a[1], g[1] if g else 0, len(g[3]) if g else 0]) + b"".join(struct.pack(">II", lo, hi) for lo, hi in (g[3] if g else ()))
        if sub == P.MON_POKE:
            n, ad, data = a[1], struct.unpack(">I", a[3:7])[0], a[7:7 + a[1]]
            w = self._wr_class(ch, ad, n, now)
            if w != "ok":
                return {"never": P.REFUSED, "nosel": P.NOREGION, "out": P.RANGE}[w], b""
            self.sel_at = now
            ch.last_cmd = now
            old = self.read(ad, n)
            for k, b in enumerate(data):
                self.mem[ad + k] = b
            self.log.append((ch.tick(), 10, ad, struct.unpack(">I", (data + bytes(4))[:4])[0]))
            ch._trace(10, n, ad & 0xFFFF)
            return P.OK, struct.pack(">IB", ad, n) + old
        f = struct.unpack(">I", a[2:6])[0]
        if f & 1 or not (within(f, 2, STOCK_LO, STOCK_HI) or within(f, 2, CHUNK_LO, CHUNK_HI)):
            return P.RANGE, b""
        if self.call["state"] in (1, 2):
            return P.BUSY, b""
        ch.last_cmd = now
        c = self.call
        c.update(state=1, seq=c["seq"] + 1, fn=f, args=tuple(struct.unpack(">I", a[6 + 4 * k:10 + 4 * k])[0] for k in range(a[1])), at=now)
        self.log.append((ch.tick(), 11, f, c["args"][0] if c["args"] else 0))
        ch._trace(11, a[1], f & 0xFFFF)
        return P.OK, bytes([1]) + struct.pack(">I", c["seq"])

    def _wr_class(self, ch, a: int, n: int, now: float) -> str:
        if n == 0 or n > P.MON_POKE_MAX or a + n >= 0xFFFFFFFF or any(overlaps(a, n, lo, hi) for lo, hi in NEVERS):
            return "never"
        g = next((r for r in REGIONS if r[0] == self.sel_id), None)
        if not g or self.sel_gen != ch.arm_gen or not ch.armed or now - self.sel_at > SEL_SECONDS:
            self.sel_id = 0
            return "nosel"
        return "ok" if any(within(a, n, lo, hi) for lo, hi in g[3]) else "out"

    def poll(self, ch) -> None:
        """the UI pass: run a queued CALL; the DSP's block: serve a request"""
        c = self.call
        if c["state"] == 1:
            if not ch.armed:
                c["state"] = 4
                ch._trace(12, 1, 0)
            else:
                fn = self.functions.get(c["fn"])
                r = fn(*c["args"][:fn.__code__.co_argcount]) if fn else 0
                c["d0"], c["a0"] = (r if isinstance(r, tuple) else (r, 0))
                c["state"] = 3
                self.log.append((ch.tick(), 12, c["fn"], c["d0"] & 0xFFFFFFFF))
                ch._trace(12, 0, c["d0"] & 0xFFFF)
        if self.dsp_req is not None and "no_dsp" not in ch.faults:
            seq, addr, n, kind = self.dsp_req
            if kind == 2:                                          # the registers: PCSTKP PCSTK I6 I7 I12 LADDR CURLCNTR
                words, n = [2, 0x1C9FC2, 0x2C0100, 0x2C00F0, 0x1C9FBC, 0, 0], 7
            elif kind == 1:                                        # the stack from I7 up: a frame pointer, a return word, data
                words = [(0x2C0100 + 4 * (addr // 4 + j)) if (addr // 4 + j) % 3 == 0 else (0x1C9FC2 if (addr // 4 + j) % 3 == 1 else 0x3F800000)
                         for j in range(n)]
            else:
                words = [struct.unpack(">I", bytes(self.dsp_byte(addr + 4 * j + k) for k in range(4)))[0] for j in range(n)]
            self.dsp_reply = [seq] + words + [0] * (7 - n)
            self.dsp_req = None

    def dsp_byte(self, a: int) -> int:
        return self.dsp_mem.get(a, (a * 3 + 1) & 0xFF)

    def _dsp(self, ch, a: bytes) -> tuple[int, bytes]:
        op = a[1] if len(a) > 1 else 99
        if "no_dsp" in ch.faults or op > 2:
            return P.ARGS, b""
        if op == 1:
            if len(a) < 8 or a[2] > 15 or not 1 <= a[7] <= 7:
                return P.ARGS, b""
            self.dsp_seq = (self.dsp_seq + 1) & 0x7FFF or 1     # below 0x8000, as monitor.c (MBX_SEQ_MASK)
            if a[2] > 2:
                return P.ARGS, b""
            self.dsp_req = (self.dsp_seq, struct.unpack(">I", a[3:7])[0], a[7], a[2])
        d = struct.pack(">I", self.dsp_seq)
        if op == 2:
            if self.dsp_reply[0] != self.dsp_seq or not self.dsp_seq:
                return P.BUSY, d
            d += struct.pack(">8I", *self.dsp_reply)
        return P.OK, d

    # --- DUMP: the same self-describing block as dumps.c -----------------------------------------
    def _dump(self, ch, a: bytes) -> tuple[int, bytes]:
        if len(a) < 5 or a[1] >= len(DUMPS):
            return P.ARGS, b""
        did, arg, chunk, fresh = a[1], a[2], a[3], a[4]
        if chunk == 0 or fresh & 1 or self.dump_key != (did, arg):
            self.dump_blob = self._build(ch, did, arg)
            self.dump_key = (did, arg)
        blob = self.dump_blob
        chunks = (len(blob) + 127) // 128
        if chunk >= chunks:
            return P.ARGS, b""
        piece = blob[chunk * 128:chunk * 128 + 128]
        return P.OK, struct.pack(">BBHBBI", did, chunks, len(blob), chunk, len(piece), P.fnv1a(blob)) + piece

    def _build(self, ch, did: int, arg: int) -> bytes:
        f: list[tuple[str, int, int, int, int, int, bytes]] = []     # name, type, width, count, address, stride, values

        def mem(name, typ, width, count, addr, stride=0):
            step = stride or width
            f.append((name, typ, width, count, addr, stride, b"".join(self.read(addr + i * step, width) for i in range(count))))

        def val(name, typ, width, vals, addr=0, stride=0):
            f.append((name, typ | 0x80, width, len(vals), addr, stride, b"".join(int(v).to_bytes(width, "big") for v in vals)))
        if did == 0:
            val("id", 0, 1, list(range(len(DUMPS))))
            f.append(("name", 0x83, 1, len(DUMPS) * 8, 0, 8, b"".join(n.encode().ljust(8, b"\0") for n in DUMPS)))
        elif did == 1:
            mem("frames", 0, 4, 1, FRAMES)
            val("tick", 0, 4, [ch.tick()])
            mem("kit", 4, 4, 1, 0x800052A0)
            mem("mtype", 1, 1, 16, KIT_PTR + 52 + 0xDE, 1163)
            mem("insert", 0, 1, 32, 0x42C00000)
            mem("panel", 2, 1, 7, 0x445A2E30)
            val("armed", 0, 1, [(2 | int(ch.destructive)) if ch.armed else 0])
            val("cstate", 0, 1, [self.call["state"]])
        elif did == 2:
            mem("frames", 0, 4, 1, FRAMES)
            mem("holdoff", 0, 4, 1, 0x40287C38)
            mem("linklen", 0, 4, 1, 0x42441958)
            mem("reply", 2, 4, 8, 0x800053A4)
            mem("framehd", 2, 4, 16, 0x80005E60)
            mem("tdmrx", 2, 4, 16, 0x4E6E7100)
        elif did == 3:
            val("running", 4, 4, [0x445E7764])
            val("tcb", 4, 4, [0x4058E604 + 16 * k for k in range(14)])
            val("sp", 4, 4, [0x4058E700 + 16 * k for k in range(14)], 72)
            val("sr", 2, 2, [0x2000] * 14)
            val("pc", 4, 4, [0x40200004] * 14)
            val("stacklo", 4, 4, [0x44000000 + 0x10000 * k for k in range(14)])
            val("stacksz", 0, 4, [16384] * 14)
            val("used", 0, 4, [1024 * (k + 1) for k in range(14)])
        elif did == 5:
            val("present", 0, 1, [0])                                  # the sim never faults
        else:
            if arg >= 14:
                return self._pack(did, arg, 0x40, [])
            val("tcb", 4, 4, [0x4058E604 + 16 * arg])
            val("running", 0, 1, [int(arg == 3)])
            val("regs", 2, 4, [0] * 16, 0x4058E604 + 16 * arg + 12)
            val("sr", 2, 2, [0x2000])
            val("pc", 4, 4, [0x40200004])
            val("btpc", 4, 4, [0x40200004, 0x40200106])
            val("btkind", 0, 1, [0, 1])
        return self._pack(did, arg, 0, f)

    @staticmethod
    def _pack(did: int, arg: int, bad: int, f: list) -> bytes:
        table = b"".join(n.encode().ljust(8, b"\0") + struct.pack(">BBHIH", t, w, c, ad, s) for n, t, w, c, ad, s, _ in f)
        vals = b"".join(v for *_, v in f)
        return b"DMP1" + struct.pack(">BBBBHH", did, arg, len(f), bad, len(table), len(vals)) + table + vals
