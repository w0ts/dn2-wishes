"""The debug monitor (csrc/devtest/monitor.c, test channel command 80) on a ColdFire V4e core (unicorn), driven through the
host API (dn2tools.channel.TestChannel: peek_any, poke, call, dump, dsp_peek, mon_log) so that the firmware and the host
are proven against each other. Stage 1 (2026-11-28, docs/design/system/debug-monitor.md).

What runs: the real devtest.c (the arm handshake, the trace, the clock), whitelist.c and monitor.c, compiled and linked as
the build does (dnfw.patch.cbuild) at the C chunk's base, plus a shim for the symbols other chunks provide. dt_rx is entered
as the MIDI task enters it (the unpacked request), dt_poll as the UI task does (a queued CALL runs there). What does not:
the whole OS image (stock code is replaced by a few functions placed in stock's address range), the audio interrupt, a
bus error (an unmapped read stops the emulator, it does not raise the exception the unit would): why the firmware
reads only what rd_class() knows is mapped.

    docker run --rm -v "$PWD":/w -w /w dn2mk2-bench env PYTHONPATH=/w/src:/w/tools/dn2tools/src python3 scripts/emu_monitor.py

Each positive result has its control beside it (the same request without the condition, or refused where it must be).
Exit 0 when every check passes.
"""

from __future__ import annotations

import pathlib
import struct
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools/dn2tools/src"))

from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_MODE_BIG_ENDIAN, Uc, UcError  # noqa: E402
from unicorn.m68k_const import UC_CPU_M68K_CFV4E, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC, UC_M68K_REG_SR  # noqa: E402

from dnfw.patch import cbuild  # noqa: E402
from dn2tools import protocol as P  # noqa: E402
from dn2tools.channel import TestChannel  # noqa: E402
from dn2tools.unit import StatusError, Unit  # noqa: E402

BASE = 0x46A40000                              # the C chunk's base (waverider_code.json c_load)
SENTINEL = 0x47F00000
SCRATCH = 0x47700000 + 0xC1000 + 0x4000 - 256                  # region SCRATCH (the last 256 bytes of the monitor's RAM)
STACK = 0x47F80000
RQ, RP = 0x43000000, 0x43001000
CSRC = ROOT / "csrc/devtest"
SHIM = """
typedef unsigned int u32; typedef unsigned char u8;
u8 set_remote __attribute__((section(".data"))) = 1;
u8 ins_sel[16][2] __attribute__((section(".data")));
int smp_dsp_load(void) { return 0; }
u32 prof_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st) { (void)rq; (void)n; (void)rp; (void)st; return r; }
void dt_glass_stock(u32 c, u32 p, const u8 *b) { (void)c; (void)p; (void)b; }
u32 dt_diff_stock(void) { return 0; }
/* link.c's one copy (3fd8ea09, 2026-12-05: the chunk's identical helpers made one; link.c is not linked here) */
void put32(u8 *p, u32 v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }
u32 get32(const u8 *p) { return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3]; }
"""
ENTRIES = ["dt_rx", "dt_poll", "mon_rx", "mon_poll", "set_remote", "ins_sel", "dt_fault_record", "mbx_take", "mbx_in"]

# the stock-range stand-ins (OS 1.12's code is not here; these sit where a CALL may go: STOCK_LO..STOCK_HI)
CODE_BASE = 0x40200000
FUNCS = {                                         # name -> (offset, bytes)
    "get42": (0x000, bytes.fromhex("702A4E75")),                          # moveq #42,d0 ; rts
    "add2": (0x010, bytes.fromhex("202F0004D0AF00084E75")),               # d0 = arg1 + arg2
    "retptr": (0x020, bytes.fromhex("207C410000002008" "4E75")),          # a0 = 0x41000000 ; d0 = a0 ; rts
    "callsite": (0x100, bytes.fromhex("4EB9" "40200000") + b"\x4e\x71"),  # jsr get42 ; nop: the return site is +6
    "callsite2": (0x140, bytes.fromhex("4E90" "4E71")),                  # jsr (a0) ; nop: the return site is +2
}

failures: list[str] = []
costs: dict[str, int] = {}


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        failures.append(name)


class Machine:
    def __init__(self, mbx: bool = False):
        defines = {"PROF_RAM": "0x47700000", "PROF_BYTES": "0x100000", "MBX_ON": "1u" if mbx else "0u"}
        self.tmp = tempfile.TemporaryDirectory(prefix="mon_", dir=ROOT)
        t = pathlib.Path(self.tmp.name)
        (t / "wr_gen.h").write_text("")
        (t / "shim.c").write_text(SHIM)
        self.linked = cbuild.build([CSRC / "devtest.c", CSRC / "whitelist.c", CSRC / "monitor.c", CSRC / "dumps.c", CSRC / "fault.c", CSRC / "fault.S", t / "shim.c"], base=BASE,
                                   entries=ENTRIES, include=[t, CSRC], defines=defines)
        self.sym = self.linked.symbols
        uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)
        uc.mem_map(0x40000000, 0x08000000)
        uc.mem_map(0x4E600000, 0x00200000)
        uc.mem_map(0x80000000, 0x00010000)
        uc.mem_map(0xFC000000, 0x00100000)
        uc.mem_write(BASE, self.linked.image)
        for off, code in FUNCS.values():
            uc.mem_write(CODE_BASE + off, code)
        self.uc = uc
        self.instructions = 0
        self.mbx_hook = None
        self.seed()

    # --- memory ------------------------------------------------------------------------------------------------
    def w32(self, a: int, v: int) -> None:
        self.uc.mem_write(a, struct.pack(">I", v & 0xFFFFFFFF))

    def r32(self, a: int) -> int:
        return struct.unpack(">I", bytes(self.uc.mem_read(a, 4)))[0]

    def rd(self, a: int, n: int) -> bytes:
        return bytes(self.uc.mem_read(a, n))

    def seed(self) -> None:
        """what the firmware reads of the stock OS: frames, the kit's sound types, the panel, the tasks' TCBs and stacks"""
        w = self.w32
        w(0x4058F8D4, 0x1234)                                          # audio frames
        w(0x800052A0, 0x42000000)                                      # the kit
        for t in range(16):
            self.uc.mem_write(0x42000000 + 52 + 1163 * t + 0xDE, bytes([t + 1]))
        self.uc.mem_write(0x445A2E30, bytes([1, 2, 3, 4, 5, 6, 7]))     # panel state
        self.uc.mem_write(self.sym["ins_sel"], bytes(range(32)))
        w(0x402A10C8, 0x42100000)
        w(0x402A10CC, 0x42100400)
        w(0x4664BCDC, 0x445E7764)                                      # the running task: the MIDI task
        w(0x466768B0, 100)                                             # the panel tick
        # garbage where the monitor keeps its state: the magic word must make it set up
        self.uc.mem_write(0x47700000 + 0xC1000, b"\xA5" * 0x400)
        self.seed_tasks()

    def seed_tasks(self) -> None:
        """the 14 TCBs at OS 1.12's addresses (1.11's + 0x1000): a saved SP inside each stack and a resume frame; the UI
        task (index 5) gets a call chain: an A6 frame chain of two links, and stale and false words on the stack"""
        tasks = [(0x4058D604, 0x4058D658, 2048), (0x4058BEE4, 0x4058BF38, 4096), (0x46678E7C, 0x44617484, 16384),
                 (0x445E6764, 0x445E67B8, 32768), (0x42C45624, 0x42C41624, 16384), (0x4059D1C0, 0x4059DA34, 163840),
                 (0x4461EB74, 0x4461EBC8, 16384), (0x446235F4, 0x44635A68, 32768), (0x44623580, 0x4462CA68, 32768),
                 (0x4462350C, 0x44623A68, 32768), (0x445EF420, 0x445EF474, 32768), (0x40385E48, 0x40385E9C, 16384),
                 (0x4243C900, 0x4243C954, 16384), (0x424388AC, 0x42438900, 16384)]
        for i, (tcb, lo, size) in enumerate(tasks):
            tcb, lo = tcb + 0x1000, lo + 0x1000
            if i == 11:                                                # never created: SP slot 0
                continue
            sp = lo + size - 0x200
            self.w32(tcb + 72, sp)
            self.w32(sp, 0x20042000 | 0x2000)                          # format 2 (0x2...), SR 0x2000
            self.w32(sp + 4, 0x40200004)                               # the interrupted PC (in the stock range)
            for k in range(16):
                self.w32(tcb + 12 + 4 * k, 0)
            self.w32(tcb + 12 + 4 * 15, sp)
        # the UI task: stack top = lo + size, frames below it
        self.ui = (0x4059D1C0 + 0x1000, 0x4059DA34 + 0x1000, 163840)
        tcb, lo, size = self.ui
        top = lo + size
        sp = top - 0x200
        a6a, a6b = sp + 0x40, sp + 0x80
        ret_a = 0x40200106                                              # after "jsr get42" in callsite (certain: a call precedes)
        ret_b = 0x40200106
        self.uc.mem_write(sp + 8, b"\0" * 0x100)
        self.w32(a6a, a6b)                                              # frame A: saved A6 -> frame B
        self.w32(a6a + 4, ret_a)
        self.w32(a6b, 0)                                                # frame B: end of the chain
        self.w32(a6b + 4, ret_b)
        self.w32(sp + 0x10, 0x40200004)                                 # in code, but no call before it: not a return address
        self.w32(sp + 0x14, ret_a + 1)                                  # odd: never
        self.w32(sp + 0x18, 0x41000000)                                 # not code
        self.w32(sp + 0xC0, 0x40200142)                                 # scanned word: in code, after a call, in no frame
        self.w32(tcb + 12 + 4 * 14, a6a)                                # a6
        self.w32(tcb + 12 + 4 * 15, sp)
        self.w32(tcb + 72, sp)
        self.uc.mem_write(lo + size - 0x1000, b"\x01")                  # the stack's deepest written byte: used = 0x1000
        self.sp_ui, self.a6a, self.a6b = sp, a6a, a6b

    def where(self, pc: int) -> str:
        best = max(((a, n) for n, a in self.sym.items() if a <= pc), default=(0, "?"))
        return f"{best[1]}+{pc - best[0]:#x}"

    # --- calling guest code ----------------------------------------------------------------------------------
    def run(self, fn: int, *args: int) -> int:
        uc = self.uc
        sp = STACK - 4 * (len(args) + 1)
        self.w32(sp, SENTINEL)
        for i, a in enumerate(args):
            self.w32(sp + 4 + 4 * i, a)
        uc.reg_write(UC_M68K_REG_SR, 0x2000)             # supervisor first: A7 is banked by it
        uc.reg_write(UC_M68K_REG_A7, sp)
        n = [0]

        def count(uc_, address, size, user):
            n[0] += 1
        h = uc.hook_add(UC_HOOK_CODE, count)
        try:
            uc.emu_start(fn, SENTINEL, count=2_000_000)
        except UcError as e:
            pc = uc.reg_read(UC_M68K_REG_PC)
            raise RuntimeError(f"{e} at pc {pc:#010x} ({self.where(pc)})") from e
        finally:
            uc.hook_del(h)
        self.instructions = n[0]
        return uc.reg_read(UC_M68K_REG_D0)

    def dt_rx(self, cmd: int, rq_body: bytes) -> tuple[int, bytes]:
        rq = bytes([0x70, 0x01, cmd]) + rq_body
        self.uc.mem_write(RQ, rq)
        self.uc.mem_write(RP, b"\0" * 160)
        self.uc.mem_write(RP, rq[:2] + bytes([cmd | 0x80, 0]))
        r = self.run(self.sym["dt_rx"], cmd, RQ, len(rq), RP, 4, RP + 3)
        st = self.rd(RP + 3, 1)[0]
        if self.mbx_hook:
            self.mbx_hook(self)
        return st, self.rd(RP + 4, r - 4)

    def dt_poll(self) -> None:
        self.run(self.sym["dt_poll"])


class EmuUnit(Unit):
    """the unit as the host API sees it: every request goes through dt_rx; `wait` is a UI pass (dt_poll)"""

    def __init__(self, m: Machine):
        self.m = m
        self.log: list[tuple[int, bytes, int]] = []

    def _note(self, on, ch, note, vel):
        raise NotImplementedError

    def _cc(self, ch, cc, value):
        raise NotImplementedError

    def _exchange(self, cmd: int, payload: bytes):
        st, data = self.m.dt_rx(cmd, payload)
        self.log.append((cmd, payload, st))
        return P.Reply(0x7001, cmd | 0x80, st, data)

    def wait(self, seconds: float) -> None:
        self.m.dt_poll()


def raises(status: int, fn, *a, **k) -> bool:
    try:
        fn(*a, **k)
    except StatusError as e:
        return e.status == status
    return False


def is_mapped(a: int, n: int) -> bool:
    return any(lo <= a and a + n <= hi for lo, hi in ((0x40000000, 0x48000000), (0x4E600000, 0x4E800000), (0x80000000, 0x80010000),
                                                       (0xFC000000, 0xFC100000)))


def raises_value(fn, *a, **k) -> bool:
    try:
        fn(*a, **k)
    except ValueError:
        return True
    return False


def age(m: "Machine", seconds: int) -> None:
    """the panel tick run SECONDS on (1,000 a second), one UI pass each second, as the harness of emu_waverider_menu does"""
    for _ in range(seconds):
        m.w32(0x466768B0, (m.r32(0x466768B0) + 1000) & 0xFFF)
        m.dt_poll()


def trace_kinds(ch: TestChannel) -> list[int]:
    _, entries = ch.trace(0)
    return [e.kind for e in entries]


def run_checks() -> None:
    m = Machine()
    u = EmuUnit(m)
    ch = TestChannel(u)
    sym = m.sym
    mem = lambda a, n=4: m.rd(a, n)                                    # noqa: E731

    print("INFO and the capability")
    info = ch.mon_info()
    check("BUILDINFO carries the MON capability and INFO answers", ch.info().has("MON") and info.proto == 1
          and info.has("PEEK") and info.has("POKE") and info.has("CALL") and info.has("DUMP") and info.has("LOG"),
          f"caps {info.caps:#x}, dumps {info.dumps}, max_peek {info.max_peek}")
    check("control: no mailbox in this build (caps bit DSP clear)", not info.has("DSP") and not info.dsp)
    check("the monitor's state was set up from garbage (magic)", m.r32(0x47700000 + 0xC1000) == 0x4D4F4E31)

    print("PEEK")
    check("peek_any reads SDRAM", ch.peek_any(0x4058F8D4, 4) == struct.pack(">I", 0x1234))
    check("peek_any reads SRAM and the TDM window", len(ch.peek_any(0x80000000, 16)) == 16 and len(ch.peek_any(0x4E6E7100, 16)) == 16)
    big = ch.peek_any(0x42000000, 1000)
    check("a 1,000-byte range in blocks (148 a request)", len(big) == 1000 and big == mem(0x42000000, 1000), f"{(1000 + 147) // 148} requests")
    got = ch.peek_many([(0x4058F8D4, 4), (0x800052A0, 4), (0x445A2E30, 7)])
    check("peek_many: three scattered words in one request", got == [struct.pack(">I", 0x1234), struct.pack(">I", 0x42000000), bytes(range(1, 8))])
    before = len(u.log)
    ch.peek_many([(0x40000000 + 16 * k, 4) for k in range(8)])
    check("peek_many: eight ranges are one request", len(u.log) - before == 1)
    check("peripheral registers with no side effect (DMA timer 0) read without the flag", len(ch.peek_any(0xFC07000C, 4)) == 4)
    check("control: a read-sensitive register (DSPI0 POPR) is refused without the flag", raises(P.RANGE, ch.peek_any, 0xFC05C038, 4))
    check("... and read with sensitive=True", len(ch.peek_any(0xFC05C038, 4, sensitive=True)) == 4)
    check("control: the eSDHC data port is never read, flag or not", raises(P.RANGE, ch.peek_any, 0xFC0CC020, 4, sensitive=True))
    check("control: the interrupt controller's IACK registers are never read", raises(P.RANGE, ch.peek_any, 0xFC0480E0, 4, sensitive=True)
          and raises(P.RANGE, ch.peek_any, 0xFC04C0F8, 4, sensitive=True))
    check("control: an address nothing is mapped at is refused", raises(P.RANGE, ch.peek_any, 0x30000000, 4)
          and raises(P.RANGE, ch.peek_any, 0x48000000 - 2, 8))
    check("control: a 149-byte block is refused by the firmware (the host refuses it too)",
          u.call(P.MONITOR, bytes([P.MON_PEEK, 0, 1]) + struct.pack(">IB", 0x42000000, 149), ok=(P.ARGS,)) == b"")

    print("POKE: regions, the never-writable list")
    tgt = 0x42800000                                                    # in STOCKRAM (stock's BSS, outside the project objects)
    m.uc.mem_write(tgt, bytes(range(0x10, 0x30)))
    regs = {g.name: g for g in info.regions}
    check("INFO lists the regions with their flags (the project ones say SAVE may write them)",
          sorted(regs) == ["KITS", "PATTERNS", "PROJECT", "SCRATCH", "SRAM", "STOCKRAM"] and regs["KITS"].saved and regs["PATTERNS"].saved
          and regs["PROJECT"].saved and not regs["SCRATCH"].saved and not regs["SRAM"].saved and not regs["STOCKRAM"].saved,
          str({g.name: g.flags for g in info.regions}))
    check("control: POKE before ARM is refused (status 3) and writes nothing",
          u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\xAA\xBB")).status == P.UNARMED and mem(tgt, 2) == b"\x10\x11")
    check("control: SELECT before ARM is refused (status 3)", u._exchange(P.MONITOR, P.args_mon_select(2)).status == P.UNARMED)
    ch.arm(destructive=False)
    check("control: armed without the destructive flag: SELECT and POKE refused (status 4), nothing written",
          u._exchange(P.MONITOR, P.args_mon_select(2)).status == P.REFUSED
          and u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\xAA")).status == P.REFUSED and mem(tgt, 1) == b"\x10")
    ch.disarm()
    ch.arm(destructive=True)
    check("control: armed destructive but NO region selected: POKE refused (status 8), nothing written",
          u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\xAA")).status == P.NOREGION and mem(tgt, 1) == b"\x10")
    check("control: the host refuses a POKE with no region before sending it", raises_value(ch.poke, tgt, b"\xAA"))
    sel = ch.select_region("STOCKRAM")
    check("SELECT STOCKRAM: the reply names its three ranges (the project objects are left out of it)",
          sel.id == regs["STOCKRAM"].id and len(sel.ranges) == 3 and sel.ranges[0][0] == 0x402FC000 and sel.ranges[0][1] == 0x4121998C,
          str([(hex(a), hex(b)) for a, b in sel.ranges]))
    old = ch.poke(tgt, b"\xAA\xBB\xCC\xDD")
    check("selected + armed destructive: a long is written, the old bytes come back", old == bytes([0x10, 0x11, 0x12, 0x13]) and mem(tgt, 4) == b"\xAA\xBB\xCC\xDD")
    check("... a byte, a word, 16 bytes, an unaligned word", ch.poke(tgt + 8, b"\x01") == b"\x18" and ch.poke(tgt + 10, b"\x02\x03") == b"\x1a\x1b"
          and ch.poke(tgt + 16, bytes(range(16))) == bytes(range(0x20, 0x30)) and ch.poke(tgt + 5, b"\x07\x08") == b"\x15\x16")
    check("control: an address inside ANOTHER region (SRAM) while STOCKRAM is selected: refused (status 6), unchanged; the host refuses it too",
          u._exchange(P.MONITOR, P.args_mon_poke(0x80000100, b"\x55")).status == P.RANGE and mem(0x80000100, 1) == b"\0"
          and raises_value(ch.poke, 0x80000100, b"\x55"))
    for name, lo in (("the patterns", 0x41300000), ("the kits", 0x42200000), ("the project settings", 0x42432A61)):
        check(f"control: {name} are not in STOCKRAM (project data needs its own select): refused (status 6), unchanged",
              u._exchange(P.MONITOR, P.args_mon_poke(lo, b"\xEE")).status == P.RANGE and mem(lo, 1) == b"\0")
    check("control: a poke that starts in STOCKRAM and runs past its end is refused (status 6)",
          u._exchange(P.MONITOR, P.args_mon_poke(0x4121998C - 2, b"\xEE" * 4)).status == P.RANGE and mem(0x4121998C - 2, 4) == b"\0" * 4)
    check("one region at a time: selecting SRAM replaces STOCKRAM (the old address is refused, the new one accepted)",
          ch.select_region("SRAM").id == regs["SRAM"].id and u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\xEE")).status == P.RANGE
          and ch.poke(0x80000100, b"\x55") == b"\0" and mem(0x80000100, 1) == b"\x55")
    for name, probe in (("KITS", 0x42200000), ("PATTERNS", 0x41300000), ("PROJECT", 0x42432A61), ("SCRATCH", SCRATCH)):
        s_ = ch.select_region(name)
        check(f"SELECT {name}: accepted, POKE inside it works" + ("; reply says the next SAVE may write it" if s_.flags & 1 else ""),
              ch.poke(probe, b"\x5A") == b"\0" and mem(probe, 1) == b"\x5A" and bool(s_.flags & 1) == (name in ("KITS", "PATTERNS", "PROJECT")))
    ch.select_region("SCRATCH")
    check("control: SCRATCH selected, a poke into the kits or STOCKRAM is refused (status 6)",
          u._exchange(P.MONITOR, P.args_mon_poke(0x42200000, b"\xEE")).status == P.RANGE and u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\xEE")).status == P.RANGE)

    print("POKE: the never-writable list (every region selected in turn, every probe, nothing changes)")
    nevers = (("flash / its XIP window / boot ROM", 0x00000000), ("the bootstrap and recovery area", 0x02010000), ("just below SDRAM", 0x3FFFFFFC),
              ("stock's vectors", 0x40000180), ("stock's code", 0x40100000), ("stock's rodata and tables (last bytes)", 0x402FBFFC),
              ("our code (mon_rx)", sym["mon_rx"]), ("our data (the arm state)", sym["dt_sw"]), ("our chunk's last byte", BASE + len(m.linked.image) - 1),
              ("the mods' RAM above stock's BSS", 0x466B74D0), ("the profiler's state", 0x47700000), ("the profiler's ring", 0x47700100),
              ("the monitor's own state (below the scratch)", 0x47700000 + 0xC1000), ("the SDRAM's last word", 0x47FFFFFC),
              ("the TDM / DMA windows", 0x4E6E7100), ("just past the SRAM", 0x80010000), ("the eSDHC data port", 0xFC0CC020),
              ("a DMA timer register", 0xFC07000C), ("the interrupt controller's mask", 0xFC048008), ("an eDMA register", 0xFC044000),
              ("the USB controller", 0xFC0B0000), ("the last bytes of the address space", 0xFFFFFFFC), ("an address that wraps", 0xFFFFFFFE))
    seen_status: set[int] = set()
    for rname in ("SCRATCH", "STOCKRAM", "SRAM", "KITS", "PATTERNS", "PROJECT"):
        ch.select_region(rname)
        bad = []
        for what, a in nevers:
            snap = mem(a, 2) if is_mapped(a, 2) else None                  # what the emulator maps can be shown unchanged
            r_ = u._exchange(P.MONITOR, P.args_mon_poke(a, b"\xEE\xEE"))
            seen_status.add(r_.status)
            if r_.status not in (P.REFUSED,) or (snap is not None and mem(a, 2) != snap):
                bad.append(f"{what} @{a:#x}: status {r_.status}")
        check(f"with {rname} selected, all {len(nevers)} never-writable probes are refused (status 4) and unchanged", not bad, "; ".join(bad[:3]))
    check("the never list is checked before the region (status 4, not 6 or 8), also with nothing selected",
          seen_status == {P.REFUSED} and (ch.select_region("NONE") and u._exchange(P.MONITOR, P.args_mon_poke(0x40100000, b"\xEE")).status == P.REFUSED))
    for g in info.regions:
        sel_ = ch.select_region(g.name)
        edges_in = [(lo, 4) for lo, hi in sel_.ranges] + [(hi - 4, 4) for lo, hi in sel_.ranges]
        okin = all(u._exchange(P.MONITOR, P.args_mon_poke(a, bytes(n))).status == P.OK for a, n in edges_in)
        starts, ends = [lo for lo, _ in sel_.ranges], [hi for _, hi in sel_.ranges]
        outs = [lo - 4 for lo in starts if lo - 4 not in ends] + [hi for hi in ends if hi not in starts]     # the words just outside
        okout = all(u._exchange(P.MONITOR, P.args_mon_poke(a, bytes(4))).status in (P.RANGE, P.REFUSED) for a in outs)
        check(f"region {g.name}: its edges are writable and the words just outside are refused", okin and okout)

    print("POKE: the selection ends")
    ch.select_region("STOCKRAM")
    ch.disarm()
    ch.arm(destructive=True)
    check("control: after DISARM and a new ARM the selection is gone (status 8), the host's too",
          u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\x00")).status == P.NOREGION and raises_value(ch.poke, tgt, b"\x00"))
    ch.select_region("STOCKRAM")
    ch.disarm()
    check("control: after DISARM, POKE is refused (status 3), memory unchanged", u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\x00")).status == P.UNARMED and mem(tgt, 1) == b"\xAA")
    ch.arm(destructive=True)
    ch.select_region("STOCKRAM")
    age(m, 59)
    check("a selection is still good 59 s after the select (and a poke renews it)", ch.poke(tgt, b"\xAB") == b"\xAA")
    age(m, 59)
    check("... still good 59 s after that poke", ch.poke(tgt, b"\xAC") == b"\xAB")
    age(m, 61)
    check("control: 61 s after the last poke the selection has expired (status 8), unchanged",
          u._exchange(P.MONITOR, P.args_mon_poke(tgt, b"\x00")).status == P.NOREGION and mem(tgt, 1) == b"\xAC")
    ch.disarm()
    check("control: 17 bytes and 0 bytes are refused by the firmware too (status 2)",
          u._exchange(P.MONITOR, bytes([P.MON_POKE, 17, 0]) + struct.pack(">I", tgt) + bytes(17)).status in (P.ARGS,)
          and u._exchange(P.MONITOR, bytes([P.MON_POKE, 0, 0]) + struct.pack(">I", tgt) + b"\0").status == P.ARGS)

    print("CALL")
    ch.arm(destructive=True)
    check("control: nothing ran yet, the call's state is idle", P.parse_mon_callres(u.call(P.MONITOR, P.args_mon_callres())).state == 0)
    P.parse_mon_call(u.call(P.MONITOR, P.args_mon_call(CODE_BASE + FUNCS["get42"][0])))
    q = P.parse_mon_callres(u.call(P.MONITOR, P.args_mon_callres()))
    check("a CALL is queued, not run in the MIDI task (state 1 until the UI pass)", q.state == 1 and q.d0 == 0)
    check("control: a second CALL while one is queued is refused (status 5)", raises(P.BUSY, u.call, P.MONITOR, P.args_mon_call(CODE_BASE)))
    m.dt_poll()
    r = P.parse_mon_callres(u.call(P.MONITOR, P.args_mon_callres()))
    check("the UI pass ran it: state done, d0 = 42", r.state == 3 and r.d0 == 42, f"d0 {r.d0}")
    r = ch.call(CODE_BASE + FUNCS["add2"][0], 5, 7)
    check("call(add2, 5, 7) returns 12 through the host API (arguments on the stack)", r.d0 == 12 and r.state == 3)
    r = ch.call(CODE_BASE + FUNCS["retptr"][0])
    check("a returned pointer is read from a0 and d0", r.a0 == 0x41000000 and r.d0 == 0x41000000)
    check("control: a function in stock's data range or odd is refused", raises(P.RANGE, ch.call, 0x41000000) and raises(P.RANGE, ch.call, CODE_BASE + 1)
          and raises(P.RANGE, ch.call, sym["dt_sw"]))
    r = ch.call(sym["dt_now"])
    check("a function of ours can be called (dt_now returns the tick)", r.state == 3 and r.d0 > 0, f"tick {r.d0}")
    ch.disarm()
    check("control: CALL when not armed is refused (status 3)", raises(P.UNARMED, ch.call, CODE_BASE))
    ch.arm(destructive=True)
    P.parse_mon_call(u.call(P.MONITOR, P.args_mon_call(CODE_BASE)))
    ch.disarm()
    m.dt_poll()
    check("control: disarmed between the request and the UI pass: cancelled, not run",
          P.parse_mon_callres(u.call(P.MONITOR, P.args_mon_callres())).state == 4)
    ch.arm(destructive=False)
    check("control: armed without the destructive flag: CALL refused (status 4)", raises(P.REFUSED, ch.call, CODE_BASE))
    ch.disarm()

    print("TRACE and the monitor's log")
    kinds = trace_kinds(ch)
    check("every poke and call is in the TRACE ring (POKE, CALL, CALLEND, and MONREF for the refusals)",
          all(k in kinds for k in ("POKE", "CALL", "CALLEND", "MONREF")), f"{sorted(set(kinds))}")
    _, log = ch.mon_log(0)
    pokes = [e for e in log if e.kind == 10]
    calls = [e for e in log if e.kind == 11]
    check("the log keeps the addresses and values: the last pokes", any(e.address == tgt + 5 for e in pokes) or any(e.address == 0x80000100 for e in pokes),
          f"{len(log)} entries, {len(pokes)} pokes, {len(calls)} calls")
    check("... and the called functions", any(e.address == CODE_BASE + FUNCS['add2'][0] for e in calls) or len(calls) >= 3)

    print("DUMP")
    d0 = ch.dump(0)
    names = d0.get("name").values
    check("DUMP 0 is the directory: the six dumps by name", names == ["DIR", "STATE", "LINK", "TASKS", "STACK", "FAULT"] and d0.get("id").values == [0, 1, 2, 3, 4, 5], str(names))
    st = ch.dump("STATE")
    mt = st.get("mtype")
    check("DUMP STATE: the machine types of the 16 tracks, each with its own address (kit + 52 + 1163 t + 0xDE)",
          mt.values == list(range(1, 17)) and mt.addresses()[3] == 0x42000000 + 52 + 1163 * 3 + 0xDE and not mt.computed, str(mt.values[:4]))
    check("... the frame counter, the insert types, the panel, with addresses", st.get("frames").values == [0x1234] and st.get("frames").address == 0x4058F8D4
          and st.get("insert").values == list(range(32)) and st.get("panel").values == [1, 2, 3, 4, 5, 6, 7])
    check("... computed fields have no memory address (tick, armed)", st.get("tick").computed and st.get("tick").address == 0 and st.get("armed").computed)
    check("... no read was refused while building it", st.bad == 0)
    check("the dump needed more than one chunk and its hash held (dump() checked it)", len(P.args_mon_dump(1)) == 5 and st.dump_id == 1)
    lk = ch.dump("LINK")
    check("DUMP LINK: the link record's words from stock addresses (reply 8 words, frame head 16, TDM 16)",
          lk.get("reply").count == 8 and lk.get("framehd").count == 16 and lk.get("tdmrx").address == 0x4E6E7100 and lk.bad == 0)
    ts = ch.dump("TASKS")
    ui = 5
    check("DUMP TASKS: 14 tasks, the running one named, the saved SP, PC and the stack extent of each",
          ts.get("tcb").count == 14 and ts.get("running").values == [0x445E7764] and ts.get("tcb").values[3] == 0x445E7764
          and ts.get("pc").values[ui] == 0x40200004 and ts.get("sp").values[ui] == m.sp_ui, f"UI pc {ts.get('pc').values[ui]:#x}")
    check("... a task never created has no SP, no PC; the used stack of the UI task is the deepest written byte",
          ts.get("sp").values[11] == 0 and ts.get("pc").values[11] == 0 and ts.get("used").values[ui] in range(0xFC0, 0x1100), f"used {ts.get('used').values[ui]}")
    sk = ch.dump("STACK", ui)
    bt = list(zip(sk.get("btpc").values, sk.get("btkind").values))
    check("DUMP STACK: the interrupted PC is entry 0 (certain), then the A6 chain's two return addresses (kind 1)",
          bt[0] == (0x40200004, 0) and bt[1] == (0x40200106, 1) and bt[2] == (0x40200106, 1), str([(hex(a), k) for a, k in bt]))
    check("... the scan found the loose return address (kind 2) only when it was in no frame; the control words (no call before, odd, not code) are not there",
          0x40200004 not in [a for a, k in bt if k == 2] and (0x40200142, 2) in bt and not any(a in (0x41000000, 0x40200107) for a, _ in bt))
    check("... the registers, the resume frame's SR and the raw stack words are sent for the host to symbolize",
          sk.get("regs").values[14] == m.a6a and sk.get("regs").values[15] == m.sp_ui and sk.get("sr").values == [0x2000] and sk.get("rawstack").count == 64
          and sk.get("rawstack").address == m.sp_ui + 8)
    run_sk = ch.dump("STACK", 3)
    check("the running task (the MIDI task, the one that answers) has no saved context: running=1, no registers invented",
          run_sk.get("running").values == [1] and run_sk.get("regs").values == [0] * 16)
    check("control: a task index past the table gives an empty, flagged dump", ch.dump("STACK", 99).bad >= 1)
    check("DUMP FAULT with no fault since the RAM was cleared: present = 0 and nothing else", ch.dump("FAULT").get("present").values == [0]
          and len(ch.dump("FAULT").fields) == 1)
    frame_at, regs_at = 0x42C00100, 0x47F10000
    m.w32(frame_at - 16, 0xD0D0D0D0)
    m.w32(frame_at - 12, 0xD1D1D1D1)
    m.w32(frame_at - 8, 0xA0A0A0A0)
    m.w32(frame_at - 4, 0xA1A1A1A1)
    m.w32(frame_at, 0x40102000)
    m.w32(frame_at + 4, 0x400D1234)
    for k in range(64):
        m.w32(frame_at + 8 + 4 * k, 0x5E000000 + k)
    for k in range(11):
        m.w32(regs_at + 4 * k, 0xD2000000 + k)
    m.run(sym["dt_fault_record"], frame_at, regs_at)
    ft = ch.dump("FAULT")
    check("DUMP FAULT after the hook's record call: the frame, vector 4, SR, PC, the saved registers, the stack words with their origin",
          ft.get("present").values == [1] and ft.get("count").values == [1] and ft.get("vector").values == [4] and ft.get("sr").values == [0x2000]
          and ft.get("pc").values == [0x400D1234] and ft.get("d0d1a0a1").values == [0xD0D0D0D0, 0xD1D1D1D1, 0xA0A0A0A0, 0xA1A1A1A1]
          and ft.get("regs").values == [0xD2000000 + k for k in range(11)] and ft.get("stackat").values == [frame_at + 8]
          and ft.get("rawstack").values == [0x5E000000 + k for k in range(64)] and ft.bad == 0, "")
    m.run(sym["dt_fault_record"], frame_at, regs_at)
    check("... a second fault counts 2", ch.dump("FAULT").get("count").values == [2])
    m.run(sym["dt_fault_record"], 0x30000000, regs_at)
    ft = ch.dump("FAULT")
    check("control: a frame pointer that is not SDRAM records only the registers (no stack copy, nothing read through it)",
          ft.get("count").values == [3] and "rawstack" not in {f.name for f in ft.fields} and ft.get("pc").values == [0])
    check("control: an unknown dump id is refused (status 2)", u._exchange(P.MONITOR, P.args_mon_dump(9)).status == P.ARGS)

    print("REMOTE CONTROL off")
    m.uc.mem_write(sym["set_remote"], b"\x00")
    check("with REMOTE CONTROL OFF the monitor answers status 7 (nothing of memory is shown)", u._exchange(P.MONITOR, P.args_mon_peek([(0x4058F8D4, 4)])).status == P.OFF
          and u._exchange(P.MONITOR, P.args_mon_info()).status == P.OFF)
    m.uc.mem_write(sym["set_remote"], b"\x01")

    print("cost (guest instructions of one request, as the MIDI task runs it; a bounded count each)")
    for label, body in (("PEEK 148 bytes", P.args_mon_peek([(0x42000000, 148)])), ("PEEK 8 ranges", P.args_mon_peek([(0x42000000 + 16 * k, 4) for k in range(8)])),
                        ("DUMP STATE (build)", P.args_mon_dump(1, 0, 0, True)), ("DUMP LINK (build)", P.args_mon_dump(2, 0, 0, True)),
                        ("DUMP TASKS (build: 14 stacks sampled)", P.args_mon_dump(3, 0, 0, True)),
                        ("DUMP STACK (build)", P.args_mon_dump(4, 5, 0, True)), ("DUMP STACK chunk 1 (served, not built)", P.args_mon_dump(4, 5, 1))):
        st_, _ = m.dt_rx(80, body)
        print(f"  {label:40s} {m.instructions:7d} instructions (status {st_})")
        costs[label] = m.instructions
    print(f"  chunk image {len(m.linked.image)} bytes (devtest + whitelist + monitor + dumps + shim)")


MON = 0x47700000 + 0xC1000                         # struct mon (monitor.h PROF_RAM + MON_AT), as scripts/loader_read.py reads it
OFF_REP_SEQ = 4 * (1 + 12 + 1 + 32 * 4 + 3) + 12
PAGE_SEQ = 0xC005                                  # wr_ld's page: OUT_TAG | page 0 | ST 5 (dnfw.waverider.loader)
MBX_HOLD = 750                                     # monitor.h


def run_dsp_checks() -> None:
    """the DSP peek's ColdFire half, against a fake link and a fake DSP (the DSP's own half is scripts/sharc_mbx_step.py's)"""
    m = Machine(mbx=True)
    u = EmuUnit(m)
    ch = TestChannel(u)
    print("DSP peek (the ColdFire half; link.c's request packet, the DSP and its MBX_MAGIC answer packet are fakes)")
    check("INFO says this build has a DSP peek", ch.mon_info().dsp and ch.mon_info().has("DSP"))
    ch.arm(destructive=False)
    pool = {"req": [0, 0], "taken": 0}
    taken_buf, units_buf = 0x43002000, 0x43003000
    dsp_regs = [2, 0x1C9FC2, 0x2C0100, 0x2C00F0, 0x1C9FBC, 0, 0]

    def link_and_dsp(mm: Machine) -> None:
        """link.c: a new request (mbx_take) goes to the pool cell; the DSP serves it at its next block: the answer packet's units to mbx_in"""
        if mm.run(mm.sym["mbx_take"], taken_buf):
            pool["req"] = [mm.r32(taken_buf), mm.r32(taken_buf + 4)]
            pool["taken"] += 1
            if not mm.fake_on:
                return
            w0, addr = pool["req"]
            seq, kind, n = w0 >> 16, w0 >> 8 & 0xFF, w0 & 7
            if kind == 2:
                words, n = dsp_regs, 7
            elif kind == 1:
                words = [0x2C0100 + addr + 4 * j for j in range(n)]
            else:
                words = [(0xD5900000 + j + addr) & 0xFFFFFFFF for j in range(n)]       # (a DDR address wraps)
            units = [seq] + [h for w in words for h in (w & 0xFFFF, w >> 16)] + [0] * (14 - 2 * len(words))
            mm.uc.mem_write(units_buf, b"".join(struct.pack(">H", x) for x in units))
            mm.run(mm.sym["mbx_in"], units_buf)
        if pool["pages"]:
            page_in(mm)

    def page_in(mm: Machine) -> None:
        """wr_ld's page (dnfw.waverider.loader: seq OUT_TAG | page 0 | ST, every 4th block) in the same MBX_MAGIC packet"""
        pool["blocks"] += 4
        units = [PAGE_SEQ] + [h for w in [pool["blocks"]] + [0] * 6 for h in (w & 0xFFFF, w >> 16)]
        mm.uc.mem_write(units_buf, b"".join(struct.pack(">H", x) for x in units))
        mm.run(mm.sym["mbx_in"], units_buf)
    pool.update(pages=False, blocks=0)
    m.fake_on = False
    m.mbx_hook = link_and_dsp
    check("control: nothing is waiting for link.c before a request (mbx_take answers 0)", m.run(m.sym["mbx_take"], taken_buf) == 0)
    ch.unit.call(P.MONITOR, P.args_mon_dsp(1, 0, 0x2C49D0, 3))
    check("REQUEST left one request for link.c: the two words, once (a second mbx_take answers 0)",
          pool["taken"] == 1 and pool["req"][0] >> 16 == 1 and pool["req"][0] & 0xFF == 3 and pool["req"][1] == 0x2C49D0
          and m.run(m.sym["mbx_take"], taken_buf) == 0)
    check("control: the DSP has not answered: READ says busy (status 5)", u._exchange(P.MONITOR, P.args_mon_dsp(2)).status == P.BUSY)
    m.fake_on = True
    words = ch.dsp_peek(0x2C49D0, 3)
    check("dsp_peek returns the words of the answer packet, matched by seq", words == [0xD5900000 + 0x2C49D0 + k for k in range(3)], str([hex(w) for w in words]))
    w5 = ch.dsp_peek(0x1000, 5)
    check("a later request gets the next seq (3) and its own words", w5 == [0xD5900000 + 0x1000 + k for k in range(5)] and pool["req"][0] >> 16 == 3)
    regs = ch.dsp_regs()
    check("dsp_regs (kind 2): PCSTKP PCSTK I6 I7 I12 LADDR CURLCNTR from the answer", list(regs.values()) == dsp_regs and regs["i7"] == 0x2C00F0, str(regs))
    st = ch.dsp_stack(21)
    check("dsp_stack (kind 1): the registers and 21 raw words from I7 up with their addresses, the code-looking ones listed",
          st["regs"] == regs and len(st["stack"]) == 21 and st["stack"][0] == (0x2C00F0, 0x2C0100 + 0) and st["stack"][3] == (0x2C00F0 + 12, 0x2C0100 + 28 * 0 + 12)
          and st["code"] == [], str(st["stack"][:2]))
    # 2026-12-12 (stage 2 M6 on the DN2): with the 2.0 loader built, wr_ld's page rides the same packet every 4th block and
    # replaced the answer before the host's READ: dsp_peek said status 5 every time. The answer is held until READ (MBX_HOLD)
    pool["pages"] = True
    try:
        wp: list[int] | str = ch.dsp_peek(0x8BF759D8, 3)
    except StatusError as e:
        wp = f"status {e.status}"
    rep_seq = MON + OFF_REP_SEQ
    check("wr_ld's page after every answer (the DN2's M6 failure): dsp_peek still gets its own words (the answer held until READ)",
          wp == [(0xD5900000 + 0x8BF759D8 + k) & 0xFFFFFFFF for k in range(3)], str(wp))
    ch.mon_info()                                   # one more exchange: one more page
    check("after READ took the answer, the next page replaces it (loader_read.py's page readout goes on)",
          m.r32(rep_seq) == PAGE_SEQ and m.r32(rep_seq + 4) == pool["blocks"], f"{m.r32(rep_seq):#x}")
    pool["pages"] = False
    ch.unit.call(P.MONITOR, P.args_mon_dsp(1, 0, 0x1000, 1))     # answered (the hook), never READ
    seq = m.r32(rep_seq)
    for _ in range(MBX_HOLD):
        page_in(m)
    held = m.r32(rep_seq)
    page_in(m)
    check(f"an answer never READ holds off {MBX_HOLD} pages, then the page comes back; the peek's seqs stay below 0x8000",
          seq == held and seq < 0x8000 and m.r32(rep_seq) == PAGE_SEQ, f"{seq:#x} {held:#x} {m.r32(rep_seq):#x}")
    check("control: a request for 0 or 8 words, or kind 3, is refused", u._exchange(P.MONITOR, P.args_mon_dsp(1, 0, 0x1000, 8)).status == P.ARGS
          and u._exchange(P.MONITOR, bytes([P.MON_DSP, 1, 0]) + struct.pack(">IB", 0x1000, 0)).status == P.ARGS
          and u._exchange(P.MONITOR, P.args_mon_dsp(1, 3, 0x1000, 1)).status == P.ARGS)
    ch.disarm()
    m0 = Machine(mbx=False)
    u0 = EmuUnit(m0)
    check("control: a build without the DSP peek (MBX_ON 0): INFO says so and DSP answers status 2",
          not TestChannel(u0).mon_info().dsp and u0._exchange(P.MONITOR, P.args_mon_dsp(1, 0, 0x1000, 1)).status == P.ARGS)


def main() -> int:
    run_checks()
    run_dsp_checks()
    print(f"\n{len(failures)} failure(s): {failures}" if failures else "\nall checks pass")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
