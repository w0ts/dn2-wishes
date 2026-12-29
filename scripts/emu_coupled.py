"""The coupled emulator (v0.48, for FLEX; docs/design/sampling/flex-design.md): the ColdFire and the DSP run
together, block by block, as the unit runs them.

Each audio period:
  1. the ColdFire's UI runs a slice (Panel.settle), then its audio ISR (0x40025e36 to its rte),
     which builds the DSP's frame (0x80005e60, 16-bit big-endian) and writes the fast link's
     transmit page (slots 8..15, TDM_TX's half);
  2. the DSP runs one block of its per-block routine (sw 0x1c2712, sharc_waverider_m5's
     runner) on that frame; at its dispatch the ColdFire's packet is put in the DSP's receive
     page (the page TDM_PAGE names, word for word: the two pages share their layout,
     docs/research/sharc/link-research.md); after the sample machines its transmit page (slots 14..15) is read;
  3. the DSP's reply (its status tail, SM.REPLY_PAGES[0] + REPLY_TAIL) goes to the ColdFire's
     SPI reply tail (0x80005e40), and its transmit slots to both halves of the ColdFire's TDM
     receive page, as the ISR finds them next period.

Before this, each side was tested against a stand-in for the other (emu_waverider_menu's
link16 DSP, the runner's poked frames), which is how BOUNCE passed every check and played
nothing on the unit. Here nothing stands in: the frame, every packet and every status word are
the other side's own.

As a library: Coupled(build_syx, snapshot, ...) then .period(), .periods(n), .tap(code),
.press/.release, .poke/.long, .track_out(t) (each track's buffer at the dispatch's end, the
last block), .smp_out(t) (a sample voice's own output)."""

from __future__ import annotations

import importlib
import os
import pathlib
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
from emulib import bounded                                      # noqa: E402

ISR, ISR_RTE = 0x40025E36, 0x40027BC6
CF_FRAME = 0x80005E60                   # the frame as the ColdFire builds it (16-bit BE)
CF_REPLY_TAIL = 0x80005E40              # the SPI reply's tail: the DSP's status, 16 BE halfwords
CF_TDM_TX, CF_TDM_RX = 0x4E6E0100, 0x4E6DF100   # (1.11's; 1.12's from the tree's link.c, below)


def _tdm_pages() -> tuple[int, int]:
    """2026-11-13: the ColdFire's TDM transmit and receive pages as this tree's link.c has them (TDM_TX, TDM_RX):
    1.12 moved them 0x8000 up (0x4E6E8100, 0x4E6E7100). Until now the harness used 1.11's on 1.12, so neither side's
    packets reached the other (the DSP's idle packet never decoded: no telemetry, no room on the ColdFire)."""
    import re
    src = (ROOT / "csrc/sampler/link.c").read_text()
    tx = re.search(r"#define TDM_TX\(h\) \(\(volatile u32 \*\)\((0x[0-9A-Fa-f]+)u", src)
    rx = re.search(r"#define TDM_RX\(h\) \(\(volatile u32 \*\)\((0x[0-9A-Fa-f]+)u", src)
    if not (tx and rx):
        return CF_TDM_TX, CF_TDM_RX
    return int(tx.group(1), 16), int(rx.group(1), 16)


CF_TDM_TX, CF_TDM_RX = _tdm_pages()
STACK_TOP, SENTINEL = 0x46A20000, 0x46A20400
SEQ_ISR, SEQ_VECTOR = 0x400D99DE, 121   # the sequencer's timer ISR (emu_jump.py, emu_waverider_menu.py)
SEQ_ENTRIES_A_STEP = 24                 # 4 entries a tick, 6 ticks a sixteenth (measured, emu_jump.py)
UI_SLICE = 1_000_000                    # ColdFire instructions a period between ISRs (the UI loop's pass needs about this here)
# v0.48, the timing-faithful mode (docs/guides/tools/coupled-emulator.md): on the unit the audio ISR takes
# 56 % of the ColdFire's time with the sequencer stopped (docs/research/coldfire/coldfire-tasks.md, the USB
# probe's protocol 3), so a frame is the ISR's own cost / 0.56, measured here in the same units
# the UI's slice and the timers count (the fast stepper's blocks x per_block)
ISR_SHARE_STOPPED = 0.56
AUDIO_HZ = 1500
TICK = 0x466768B0                       # the panel task's 60 Hz tick (the timer wheel's, every PIT2)
IDLE_SPIN = 0x400CF246                  # the idle task's bra.s * (docs/research/coldfire/coldfire-tasks.md)
# (2026-11-20) the playing kit and the parameter smoother (1.12; emu_coupled_stocknote.py): Coupled._store_kit
KIT_PTR, SOUND_STRIDE, VSOUND = 0x800052A0, 1163, 0x800052A8
SM_STATE, SM_SRC, SM_OUT = 0x8000DE60, 0x80003AF0, 0x800068E4
# struct mx_state (csrc/matrix/matrix.c, OS 1.12's m68k layout): kit +8, sound[16] +28, live[16] +92; the tables'
# offsets and env_out's from its magic (emulib/mxlayout.py: DN2_ROUTE8 and DN2_LFO4 change them; env_out checked against
# mx_eow before use)
MX_KIT, MX_SOUND, MX_LIVE = 8, 28, 92


def _compat(depth: int, a: int) -> int:
    """atten.c mxa_compat: the DEP a stock unit plays (C) for a first route of DEPTH under the attenuverter A"""
    q = 16384 if a >= 0x7F00 else a - 0x4000
    return max(0, min(0x7FFE, 0x4000 + (((depth - 0x4000) * q) >> 14)))


def _bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


class _FrameClock:
    """an event source for digikit's spin: its deadline is where the UI's share of the frame
    ends, so the deadline stepping stops the UI there (faithful mode only); it raises nothing"""
    def __init__(self):
        self.ui_end = None

    def step(self, done, remaining=None):
        if self.ui_end is None:
            return None
        return max(1, int(self.ui_end - done + 0.999))

    def service(self, done):
        pass


class Coupled:
    def __init__(self, build_syx: str, snapshot: str, stock_syx: str, digikit_sharc: str | None = None,
                 png_dir: str | None = None, verbose: bool = False, dsp: bool = True):
        self.verbose = verbose
        t0 = time.perf_counter()
        self._load_images(build_syx, stock_syx)
        self._cf_setup(snapshot, png_dir)
        # dsp=False: the ColdFire alone (the ISR, the sequencer, the frame it builds, the UI),
        # no DSP block: its status and replies stay as they were (category 2, not 1)
        self.dsp = dsp
        if dsp:
            self._dsp_setup(digikit_sharc)
        self.blocks = 0
        self.last_seq = {0: None, 1: None}
        self.delivered = 0
        self.last_packet = None                 # the ColdFire's packet this period (512 words), or None
        self.dsp_packets = 0
        self.halt = None
        self.taps: dict = {}
        self.post_block = []                    # fn(self, res) after each DSP block (dsp_clock's AFTER)
        self.clock = None                       # dsp_clock(): the DSP's time, as the runner's insdl step models it
        self.input = None                       # block -> ([32 floats L], [32 floats R]): the inputs
        # negative controls only (a test breaking one link on purpose, to show it is caught):
        # frame_filter(bytes) -> bytes, the frame as the DSP gets it (big-endian, as built);
        # packet_filter(words) -> words or None, the ColdFire's packet before delivery
        self.frame_filter = None
        self.packet_filter = None
        # the scheduling: "fast" (UI_SLICE a period: the UI about 80 x the audio's pace) or
        # "faithful" (set_timing: a frame's worth of instructions shared as on the unit)
        self.timing = "fast"
        self.frame_units = None
        self.isr_units = []
        self.ui_units = 0.0
        self._clock = _FrameClock()
        self._frame_t0 = None
        self.last_call_units = 0.0
        # progress (periods(..., label=)) and the watchdog
        self.phase = "setup"
        self.period_wall = []
        self._last_done = time.perf_counter()
        self.shortcut_probe = True
        self.seq_acc = 0.0                      # the sequencer's timer, kept in step with the frames
        self.probes_shortcut = 0
        from dnfw.sampler import live as SL     # noqa: PLC0415
        self.SL_C = SL.layout().C
        if verbose:
            print(f"  coupled: ready in {time.perf_counter() - t0:.0f} s", flush=True)

    # -- images ----------------------------------------------------------------------------
    def _load_images(self, build_syx, stock_syx):
        from dnfw.cli.files import read_image                  # noqa: PLC0415
        from dnfw.firmware.load import load                    # noqa: PLC0415
        built = load(read_image(pathlib.Path(build_syx)))
        stock = load(read_image(pathlib.Path(stock_syx)))
        self.sec3 = built.container.find(3).unpack()
        self.sec7 = built.container.find(7).unpack()
        self.stock3 = stock.container.find(3).unpack()
        self.stock7 = stock.container.find(7).unpack()
        self.stock_syx = stock_syx

    # -- the ColdFire ----------------------------------------------------------------------
    def _cf_setup(self, snapshot, png_dir):
        from emulib.image import differences                   # noqa: PLC0415
        from emulib.machine import Machine                     # noqa: PLC0415
        from unicorn import UC_PROT_ALL, UcError                # noqa: PLC0415
        from unicorn import m68k_const as K                    # noqa: PLC0415
        from dnfw.mods import platform                         # noqa: PLC0415
        from dnfw.sampler import machines as SM                # noqa: PLC0415
        self.K, self.SM = K, SM
        m = Machine(snapshot)
        self.machine, self.uc = m, m.uc
        snap_image = pathlib.Path(snapshot + ".section_3_MAIN_OS.bin")
        stock = self.stock3
        own = False
        self.kit_stored = None                  # (2026-11-20) _store_kit's report, on the build's own snapshot
        if snap_image.exists():
            snap3 = snap_image.read_bytes()
            own = snap3 == self.sec3
            back = [(va, stock[va - 0x40000400:va - 0x40000400 + len(b)]) for va, b in
                    differences(stock, snap3) if va + len(b) <= 0x40000400 + len(stock)]
            m.apply(back)
        m.apply(differences(stock, self.sec3))
        # the build's runtime (code, .data, zeroed BSS) as the loader leaves it at boot: our state starts afresh
        for va, blob in platform.emu_runtime(self.sec3):
            m.write(va, blob)
        if own:
            self.kit_stored = self._store_kit(m, snapshot)
        for page in range(SM.MIRROR, SM.MIRROR + SM.MIRROR_BYTES, 0x100000):
            try:
                self.uc.mem_map(page, 0x100000, UC_PROT_ALL)
            except UcError:
                pass
        m.flush()
        self.regs = [getattr(K, f"UC_M68K_REG_{r}{i}") for r in "DA" for i in range(8)]
        from emulib.panel import Panel                         # noqa: PLC0415
        self.panel = Panel(m, png_dir=png_dir or "out/coupled")
        self.faults0 = len(getattr(m.m, "faults", []))

    def _store_kit(self, m, snapshot: str = "") -> dict | None:
        """(2026-11-20) the build's own snapshot was made by this build: its UI pass converted the playing kit (the DEP
        attenuverter, csrc/matrix/atten.c: an old sound's DEP moved into its LFOs' first routes' depths D, DEP set to
        100 %). The runtime written over the snapshot starts our code as at boot (.data, BSS: no wishes, nothing converted; the
        wishes' table is not in the snapshot either), while stock's kit stays converted: a state no unit reaches (at
        boot stock loads the kit stored, DEP = C), and the next UI pass converts again, D = 100 %: every LFO at full
        depth (parachord's PARA OFF voices smeared, v0.62.2 .. v0.62.5). So each converted kit sound is stored first,
        as the saver stores it (atten.c mxa_save: DEP = mxa_compat(D, A)), in the sound, the rows of the voices
        playing it and the parameter smoother (settled): what a boot has. D is read where the snapshot keeps it, the
        matrix's tables (MX_RAM, struct mx_state: each track's table's first-route words nx1 = -2 x (D - 0x4000)).
        Called after the runtime is written (mx_eow read from it; MX_RAM, the kit and the smoother are not in it).
        -> {"sounds": n, "deps": [[t, l, A, D, C], ...]}, {"skipped": why}, or None (no attenuverter in this build)"""
        try:
            import json                                         # noqa: PLC0415
            lay = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
            from dnfw.waverider import pages as PG              # noqa: PLC0415
        except (OSError, ValueError, KeyError, ImportError) as e:
            return {"skipped": f"no layout ({e})"}
        if "mx_eow" not in lay:
            return None
        env_out = (m.long(lay["mx_eow"]) - 8) & 0xFFFFFFFF          # matrix.c mx_eow: env_out + 4 W_OUT(0)
        from emulib import mxlayout                             # noqa: PLC0415
        try:
            L = mxlayout.of_magic(m.long(PG.MX_RAM))
        except ValueError as e:
            if m.long(PG.MX_RAM) == 0 and snapshot:
                return self._store_kit_from_stock(m, snapshot)
            return {"skipped": f"struct mx_state not as this harness reads it ({e})"}
        if env_out != mxlayout.env_out_at(L, PG.MX_RAM):
            return {"skipped": f"struct mx_state not as this harness reads it (env_out {env_out:#x}, magic "
                               f"{m.long(PG.MX_RAM):#x})"}
        kit = m.long(KIT_PTR)
        if m.long(PG.MX_RAM + MX_KIT) != kit:
            return {"skipped": "the matrix's tables were laid out for another kit"}
        out = {"sounds": 0, "deps": []}
        for t in range(16):
            snd = kit + 52 + SOUND_STRIDE * t
            if m.long(PG.MX_RAM + MX_SOUND + 4 * t) != snd:
                continue
            tab = PG.MX_RAM + L.tab + L.tab_b * (2 * t + (m.long(PG.MX_RAM + MX_LIVE + 4 * t) & 1))
            stored = 0
            for lfo in range(3):
                x1 = struct.unpack(">i", bytes(m.read(tab + L.nx1 + 4 * lfo, 4)))[0]
                if x1 & 1:                                      # MX_PASS: not converted, DEP is the depth already
                    continue
                slot = 8 + 8 * lfo                              # LFO1-3 DEP (atten.c mxr_dep_rec)
                a = struct.unpack(">H", bytes(m.read(snd + 20 + 2 * slot, 2)))[0]
                d = 0x4000 - x1 // 2
                c = _compat(d, a)
                m.write(snd + 20 + 2 * slot, struct.pack(">H", c))
                for v in range(16):
                    if m.long(VSOUND + 4 * v) != snd:
                        continue
                    i = 17 + 101 * v + slot                     # the voice row's cell, as the smoother indexes it
                    m.write(SM_SRC + 2 * i, struct.pack(">H", c))
                    m.write(SM_STATE + 4 * i, struct.pack(">i", c << 16))
                    m.write(SM_OUT + 2 * i, struct.pack(">H", c))
                out["deps"].append([t, lfo + 1, a, d, c])
                stored = 1
            out["sounds"] += stored
        return out

    @staticmethod
    def _store_dep(m, snd: int, slot: int, c: int) -> None:
        """DEP C into the sound's cell SLOT, the rows of the voices playing it and the smoother (settled)"""
        m.write(snd + 20 + 2 * slot, struct.pack(">H", c))
        for v in range(16):
            if m.long(VSOUND + 4 * v) != snd:
                continue
            i = 17 + 101 * v + slot                     # the voice row's cell, as the smoother indexes it
            m.write(SM_SRC + 2 * i, struct.pack(">H", c))
            m.write(SM_STATE + 4 * i, struct.pack(">i", c << 16))
            m.write(SM_OUT + 2 * i, struct.pack(">H", c))

    def _store_kit_from_stock(self, m, snapshot: str) -> dict:
        """(2026-11-23, the v0.70 merge) the build's own snapshot made by emu_install_snapshot (the build written into a
        running stock boot, no project load of ours): its UI pass converted the playing kit (every old sound's LFO DEP at
        the attenuverter's 100 %, 0x7FFE) but the matrix's tables are empty (MX_RAM zero, mx_loaded 0), so D cannot be
        read back and the resume converts a second time (D = 100 %: parachord's PARA OFF leader smeared, note 65 at
        2.3 x its leak, v0.69.2-all and v0.70.1 alike). The stored form is the kit stock holds: the stock snapshot of the
        same boot (ui1200M.snap beside it, the factory project's kit) gives each sound's DEP C; a converted cell
        (0x7FFE) of a sound of the same machine at the same kit address gets stock's C back, as a boot has it."""
        stock = pathlib.Path(snapshot).with_name("ui1200M.snap")
        if not stock.exists():
            return {"skipped": f"no matrix state (magic 0) and no stock snapshot {stock.name} beside the snapshot"}
        probe = ("import json, struct, sys; sys.path.insert(0, 'scripts'); from emulib.machine import Machine; "
                 f"m = Machine({str(stock)!r}); k = m.long({KIT_PTR:#x}); "
                 f"print(json.dumps({{'kit': k, 'sounds': [[m.read(k + 52 + {SOUND_STRIDE} * t + 249, 1)[0]] + "
                 f"[struct.unpack('>H', bytes(m.read(k + 52 + {SOUND_STRIDE} * t + 20 + 2 * s, 2)))[0] "
                 "for s in (8, 16, 24)] for t in range(16)]}))")
        import json                                             # noqa: PLC0415
        import subprocess                                       # noqa: PLC0415
        r = subprocess.run([sys.executable, "-c", probe], cwd=str(ROOT), capture_output=True, text=True)
        try:
            ref = json.loads(r.stdout.strip().splitlines()[-1])
        except (IndexError, ValueError):
            return {"skipped": f"no matrix state (magic 0); the stock snapshot's kit unreadable: {r.stderr[-300:]}"}
        kit = m.long(KIT_PTR)
        if ref["kit"] != kit:
            return {"skipped": f"no matrix state (magic 0); the stock kit at {ref['kit']:#x}, ours at {kit:#x}"}
        out = {"sounds": 0, "deps": [], "from": stock.name}
        for t, (typ, *cs) in enumerate(ref["sounds"]):
            snd = kit + 52 + SOUND_STRIDE * t
            if m.read(snd + 249, 1)[0] != typ:
                continue
            stored = 0
            for lfo, c in enumerate(cs):
                slot = 8 + 8 * lfo                              # LFO1-3 DEP (atten.c mxr_dep_rec)
                a = struct.unpack(">H", bytes(m.read(snd + 20 + 2 * slot, 2)))[0]
                if a != 0x7FFE or c == a:                       # not converted (or stored at 100 % already)
                    continue
                self._store_dep(m, snd, slot, c)
                out["deps"].append([t, lfo + 1, a, 0, c])         # D not known here: 0
                stored = 1
            out["sounds"] += stored
        return out

    def call(self, fn, *args, until=None, limit=50_000_000):
        """FN(ARGS) on the ColdFire, its registers kept -> (d0, the pc it stopped at)"""
        uc, K, m = self.uc, self.K, self.machine
        saved = [uc.reg_read(r) for r in self.regs]
        pc0, sr0 = uc.reg_read(K.UC_M68K_REG_PC), uc.reg_read(K.UC_M68K_REG_SR)   # the UI's, put back
        sp = STACK_TOP - 0x200
        m.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
        m.write(SENTINEL, bytes.fromhex("4e714e71"))
        uc.reg_write(K.UC_M68K_REG_A7, sp)
        stepper = getattr(m.m, "_fast_stepper_obj", None)
        blocks = bounded.run(uc, m.m, fn, until if until is not None else SENTINEL, limit)
        if stepper is not None:
            self.last_call_units = blocks * stepper.per_block
        d0 = uc.reg_read(K.UC_M68K_REG_D0)
        pc = uc.reg_read(K.UC_M68K_REG_PC)
        for r, v in zip(self.regs, saved):
            uc.reg_write(r, v)
        uc.reg_write(K.UC_M68K_REG_PC, pc0)
        uc.reg_write(K.UC_M68K_REG_SR, sr0)
        m.pc = pc0
        return d0, pc

    def long(self, va) -> int:
        return self.machine.long(va)

    def read(self, va, n) -> bytes:
        return bytes(self.machine.read(va, n))

    def poke(self, va, data: bytes):
        self.machine.write(va, data)

    def put32(self, va, v):
        self.machine.write(va, struct.pack(">I", v & 0xFFFFFFFF))

    # -- the DSP ---------------------------------------------------------------------------
    def _dsp_setup(self, digikit_sharc):
        import sharc_waverider_m5 as M                         # noqa: PLC0415
        self.M = M
        dk_path = pathlib.Path(digikit_sharc or os.environ.get("DNFW_DIGIKIT_SHARC",
                                                                str(ROOT.parent / "digikit-wt-sharcemu")))
        dk = M.m1.Digikit(dk_path)
        M.fx.bind(str(dk_path / "tools"))
        M.m4.IMAGE = pathlib.Path(self.stock_syx)
        # (2.0 stage 4) the base holds no engine: as every SHARC step, the DSP runs on the build's image with the lamps'
        # genies as load on use leaves them LIVE (dnfw.waverider.loader.preloaded); stock's own image stays as it is
        from dnfw.waverider import loader as LD                # noqa: PLC0415
        img = M.Image(dk, LD.preloaded(self.sec7) if self.sec7 != self.stock7 else self.sec7)
        import tempfile                                         # noqa: PLC0415
        M.OUT.mkdir(parents=True, exist_ok=True)
        self._tmp = tempfile.TemporaryDirectory(dir=M.OUT)
        snap, m2mach = M.snapshot_path(dk, self.stock7, pathlib.Path(self._tmp.name))
        self.dsp_state = M.init_on(snap, m2mach, img, warm=True)
        self.dsp_i7 = M.m2.word_reg(self.dsp_state, "I7")    # v0.51: every block called with it (m4.unpack_call)
        self.dsp_instructions = 0

    def dsp_clock(self, P: int = 666_667, extra: int = 0, scale: float = 0.9) -> dict:
        """2026-11-13: give the DSP a clock, as the SHARC runner's insdl step does (scripts/sharc_insdl_step.py), so the
        guard's deadline, its voice skips, the inserts' refusals and the rooms the DSP reports are exercised. Every
        `R8 = EMUCLK;` in our code reads the block's start plus the cost so far (instructions + SCALE x (4 L2 + 10 DDR)
        accesses, docs/design/dsp-load/dsp-cost.md's scale), MARK0 the block's start, MARK our entry, frames P apart; after each block
        idle_load's AFTER moves by the block's busy stretch from MARK plus EXTRA, the stock work the runner does not
        model (the unit's heavier stock: calibrate EXTRA so an idle frame reads the unit's D). Without it (the default)
        the DSP's clock stands still: no deadline is known, every voice and insert runs, the rooms read none.
        -> the clock's state (blocks, the last block's 'end' and 'd' = (end + EXTRA) / P)."""
        from dnfw.perc import guard as G       # noqa: PLC0415
        M = self.M
        counts, undo = M._count_memory()
        ck = {"P": P, "extra": extra, "S": scale, "counts": counts, "undo": undo, "after": 0, "mark": 0,
              "end": 0, "d": 0.0, "blocks": 0}
        self.clock = ck

        def cycles(r):
            return int(getattr(r, "steps_n", 0) + ck["S"] * (4 * counts["L2"] + 10 * counts["DDR"]))

        def base():
            return (ck["blocks"] + 1) * ck["P"]

        def clock(r, _c):
            r.state.uregs[M.fx.UREG_CODES["R8"]] = M.fx.Const((base() + cycles(r)) & 0xFFFFFFFF)

        def at_dispatch(r, _c):
            for x in ("L1", "L2", "DDR"):
                counts[x] = 0
            counts["on"] = True

        def at_perc(r, _c):
            ck["mark"] = cycles(r)
            M.m2.poke(r.state, G.MARK0, base() & 0xFFFFFFFF)
            M.m2.poke(r.state, G.MARK, (base() + ck["mark"]) & 0xFFFFFFFF)

        def after(c, res):
            end = int(res[2] + ck["S"] * (4 * counts["L2"] + 10 * counts["DDR"]))
            ck["end"] = end
            ck["d"] = (end + ck["extra"]) / ck["P"]
            ck["after"] += end - ck["mark"] + ck["extra"]
            c.dsp_poke(G.AFTER, ck["after"] & 0xFFFFFFFF)
            ck["blocks"] += 1
        sites = set()
        for name in (*M.voice_parts(), "inserts", "inspost", "insbus", "a2f"):   # (2.0: rift.asm, the end mark)
            try:
                sites |= set(M._after_emuclk(name))
            except FileNotFoundError:           # (a part this build does not have)
                pass
        for x in sites:
            self.taps[x] = clock
        self.taps[M.m3.DISPATCH] = at_dispatch
        self.taps[M.dsp.PERC_SW] = at_perc
        self.post_block.append(after)
        ck["sites"] = len(sites)
        return ck

    def clock_calibrate(self, target_idle: float = 0.69, measure: int = 6, extra: int | None = None) -> float:
        """2026-11-14: after dsp_clock(): EXTRA set so an idle frame reads TARGET_IDLE (its end measured over the
        last MEASURE - 2 of MEASURE periods), then the guard's learned stock tail (TAIL, REST_OUT: held at their peak,
        eased by 1/4096 a frame) cleared, so it learns them from calibrated frames as a unit does from power-on. Left
        as the uncalibrated frames set them (EXTRA 0: ~373k cycles of tail on r5), the limit left our voices ~45k
        cycles, under the guard's 60k FLOOR: every voice of ours was refused, and stolen, under the clock.
        EXTRA given: that instead of the calibrated one. -> the idle end measured."""
        G = importlib.import_module("dnfw.perc.guard")
        ck = self.clock
        ends = []
        for _ in range(measure):
            self.period()
            ends.append(ck["end"])
        idle_end = sum(ends[2:]) / len(ends[2:])
        ck["extra"] = extra if extra is not None else int(target_idle * ck["P"] - idle_end)
        self.periods(2)                         # (a block reads the frame before it: the last uncalibrated one first)
        for w in (G.TAIL, G.REST_OUT):
            self.dsp_poke(w, 0)
        return idle_end

    def dsp_word(self, a) -> int:
        return (self.M.m2.word(self.dsp_state.state, a) or 0) & 0xFFFFFFFF

    def dsp_floats(self, a, n):
        return self.M.m2.floats(self.dsp_state.state, a, n)

    def dsp_poke(self, a, w):
        self.M.m2.poke(self.dsp_state.state, a, w)

    # -- the link --------------------------------------------------------------------------
    def _cf_packet(self):
        """the newest ColdFire transmit half holding a packet not yet delivered -> its 0x800
        bytes as words, or None (stock's zeros go over then)"""
        SM = self.SM
        best = None
        for half in (0, 1):
            raw = self.read(CF_TDM_TX + (half << 11), 0x800)
            x = struct.unpack_from(">I", raw, 4 * 8)[0]
            if x >> 16 != SM.TDM_TAG or x & 0xFFFF != SM.RX_MAGIC:
                continue
            seq = struct.unpack_from(">I", raw, 4 * 9)[0] & 0xFFFF
            if seq == self.last_seq[half]:
                continue
            self.last_seq[half] = seq
            best = struct.unpack(">512I", raw)
        return best

    def period(self, ui=UI_SLICE):
        """one audio period: the UI's slice, the ColdFire's ISR, the DSP's block, the replies"""
        if self.halt:
            return False
        t_start = time.perf_counter()
        timers = self.panel.timers
        if self.timing == "faithful":
            # the UI runs to the frame's end less the ISR's last cost, stopped exactly there by
            # the frame clock (the timers' deadline stepping would otherwise run on to the next
            # PIT deadline, a whole timer period: measured, 23 x the frame)
            last = self.isr_units[-1] if self.isr_units else self.frame_units * ISR_SHARE_STOPPED
            if self._frame_t0 is None or timers.now > self._frame_t0 + self.frame_units:
                self._frame_t0 = timers.now
            self._clock.ui_end = self._frame_t0 + self.frame_units - last
            ui = max(1, int(self._clock.ui_end - timers.now))
        if ui:
            self.ui_units += self.panel.settle(ui)
        self._seq_tick()
        _, pc = self.call(ISR, until=ISR_RTE)
        self.isr_units.append(self.last_call_units)
        if self.timing == "faithful":
            timers.now += self.last_call_units       # the ISR's time is the frame's too
            self._frame_t0 += self.frame_units
        if len(self.isr_units) > 4096:
            del self.isr_units[:2048]
        if pc != ISR_RTE:
            self.halt = f"the ColdFire's ISR stopped at {pc:#x}"
            return False
        frame_be = self.read(CF_FRAME, 2688)
        if self.frame_filter is not None:
            frame_be = self.frame_filter(frame_be)
        self.last_frame = frame_be
        if not self.dsp:
            self.last_packet = self._cf_packet()
            self.blocks += 1
            now = time.perf_counter()
            self.period_wall.append(now - t_start)
            self._last_done = now
            return True
        frame = self.M.swap16(frame_be)
        packet = self._cf_packet()
        if packet is not None and self.packet_filter is not None:
            packet = self.packet_filter(packet)
        self.last_packet = packet
        M, SM = self.M, self.SM
        tap = {}

        def at_dispatch(r):
            pg = (M.m2.word(r.state, SM.TDM_PAGE) or 0) & 1
            tap["pg"] = pg
            rx = SM.TDM_RX + (pg << 11)
            for frm in range(32):
                for k in range(8):
                    w = packet[16 * frm + 8 + k] if packet is not None else 0
                    M.m2.poke(r.state, rx + 64 * frm + 32 + 4 * k, w)
            tap["bufs"] = [M.m2.word(r.state, M.V.TRACK_BUFFERS + 4 * t) for t in range(16)]
            if self.input is not None:          # the inputs (L, R), as the per-block driver converts them
                left, right = self.input(self.blocks)
                for k in range(32):
                    M.m2.poke(r.state, SM.IN_BUF + 4 * k, _bits(left[k]))
                    M.m2.poke(r.state, SM.IN_BUF + 0x80 + 4 * k, _bits(right[k]))

        def after_smp(r):
            # 2026-12-06: the engine buffers as the sampler leaves them (its voices have rendered into
            # them by now); at the block's end they have been used and moved on (FINDING-flex-take-...)
            if "bufs" in tap:
                tap["smp"] = [M.m2.floats(r.state, tap["bufs"][t], 32) for t in range(16)]
            tx = SM.TDM_TX + (tap.get("pg", 0) << 11)
            tap["tx"] = [(M.m2.word(r.state, tx + 64 * frm + 56 + 4 * k) or 0) & 0xFFFFFFFF
                         for frm in range(32) for k in range(2)]
        hooks = {M.m3.DISPATCH: at_dispatch, M.dsp.PING_SW: after_smp}
        for k, fn in self.taps.items():
            hooks[k] = (lambda f0, f1: lambda r: (f0(r), f1(r, self)))(hooks[k], fn) if k in hooks \
                else (lambda f1: lambda r: f1(r, self))(fn)
        f = M.fixups(hooks)
        r = M.m4.unpack_call(self.dsp_state, frame, i7=self.dsp_i7)
        res = M.fx.run(r, 8_000_000, f)
        if not (res[0] == "halt" and res[1].pc_sw == M.m4.UNPACK_RETURN):
            self.halt = (f"the DSP's block {self.blocks}: {res[1].reason} at {res[1].pc_sw:#x}"
                         if res[0] == "halt" else f"the DSP's block {self.blocks}: {res[0]} at {res[1]:#x}")
            return False
        self.dsp_instructions += res[2]
        self.dsp_state = r
        for fn in self.post_block:
            fn(self, res)
        self.last_bufs = [M.m2.floats(r.state, tap["bufs"][t], 32) for t in range(16)]
        self.last_bufs_smp = tap.get("smp")
        if packet is not None:
            self.delivered += 1
        # the DSP's status -> the ColdFire's reply tail (both of the DSP's pages hold the same)
        h = []
        for k in range(8):
            w = self.dsp_word(SM.REPLY_PAGES[0] + SM.REPLY_TAIL + 4 * k)
            h += [w & 0xFFFF, w >> 16]
        self.poke(CF_REPLY_TAIL, struct.pack(">16H", *h))
        self.last_status = h
        # its transmit slots -> both halves of the ColdFire's receive page
        tx = tap.get("tx", [0] * 64)
        if any(tx):
            self.dsp_packets += 1
        for half in (0, 1):
            for i, w in enumerate(tx):
                frm, k = i >> 1, i & 1
                self.poke(CF_TDM_RX + (half << 11) + 4 * (16 * frm + 14 + k), struct.pack(">I", w))
        self._shortcut_probe()
        self.blocks += 1
        now = time.perf_counter()
        self.period_wall.append(now - t_start)
        self._last_done = now
        return True

    def _seq_tick(self):
        """The sequencer's timer ISR (it never fires on its own here: the timers are deferred),
        entered as the interrupt would be, at the rate the tempo gives: the frame's word 108 is
        BPM x 120, a sixteenth SEQ_ENTRIES_A_STEP entries, 1,500 periods a second"""
        bpm = struct.unpack(">H", self.read(CF_FRAME + 2 * 108, 2))[0] / 120.0
        if bpm <= 0:
            return
        self.seq_acc += SEQ_ENTRIES_A_STEP * (bpm / 15.0) / 1500.0
        uc, K, m = self.uc, self.K, self.machine
        while self.seq_acc >= 1.0:
            self.seq_acc -= 1.0
            saved = [uc.reg_read(r) for r in self.regs]
            pc0, sr0 = uc.reg_read(K.UC_M68K_REG_PC), uc.reg_read(K.UC_M68K_REG_SR)
            sp = STACK_TOP - 0x100
            m.write(sp, struct.pack(">HHI", 0x4000 | (SEQ_VECTOR << 2), 0x2000, SENTINEL))
            m.write(SENTINEL, bytes.fromhex("4e714e71"))
            uc.reg_write(K.UC_M68K_REG_A7, sp)
            bounded.run(uc, m.m, SEQ_ISR, SENTINEL, 3_000_000)
            for r, v in zip(self.regs, saved):
                uc.reg_write(r, v)
            uc.reg_write(K.UC_M68K_REG_PC, pc0)
            uc.reg_write(K.UC_M68K_REG_SR, sr0)
            m.pc = pc0

    def _shortcut_probe(self):
        """The one shortcut: the DSP's power-on RAM check (CMD_PROBE, sampler program.probe:
        PROBE_STEP words a block over 4 x 256 KB, about 1,000 blocks: hours here) is finished
        the moment it starts, with the verdict a whole part gives (pres 1), as if its blocks had
        run. Everything after it is the two sides' own. (probe() itself is held to its model
        by the SHARC runner's link part.)"""
        if self.shortcut_probe and self.dsp_word(self.SL_C["pres"]) == 3:
            self.dsp_poke(self.SL_C["pph"], 0)
            self.dsp_poke(self.SL_C["pres"], 1)
            self.probes_shortcut += 1

    def periods(self, n, ui=UI_SLICE, each=None, label=None, every=60.0):
        """N periods. With LABEL, a progress line at least every EVERY seconds of wall time:
        the phase, periods done of N, the audio time they make, the wall time, the measured
        throughput and the time left at it."""
        if label:
            self.phase = label
        t0, shown = time.perf_counter(), time.perf_counter()
        for k in range(n):
            if not self.period(ui):
                return False
            if each is not None:
                each(self)
            now = time.perf_counter()
            if label and (now - shown >= every or k == n - 1):
                shown = now
                rate = (k + 1) / (now - t0)
                print(f"  [{label}] {k + 1}/{n} periods, {(k + 1) / AUDIO_HZ * 1000:.1f} ms of audio "
                      f"(block {self.blocks}), {now - t0:.0f} s, {1 / rate:.1f} s a period, "
                      f"about {(n - k - 1) / rate / 60:.1f} min left ({self.timing})", flush=True)
        return True

    def set_timing(self, mode, calibrate=24):
        """"fast" or "faithful". Faithful: a frame is ISR_SHARE_STOPPED of the ISR's cost measured
        over CALIBRATE periods now (call it with the sequencer stopped and nothing recording,
        once; the frame stays fixed after, as the unit's clock does), the UI gets what the ISR
        leaves of it, and every timer counts that frame rate's instructions a second."""
        if mode == "faithful" and self.frame_units is None:
            self.timing = "fast"
            self.periods(calibrate, label="calibrating the frame")
            w = sorted(self.isr_units[-calibrate:])
            self.frame_units = w[len(w) // 2] / ISR_SHARE_STOPPED
        self.timing = mode
        if mode == "faithful":
            self._frame_t0 = None
            if self._clock not in self.panel.events:
                self.panel.events = tuple(self.panel.events) + (self._clock,)
        else:
            self.panel.events = tuple(e for e in self.panel.events if e is not self._clock)
        ips = (self.frame_units * AUDIO_HZ) if mode == "faithful" else None
        for src in getattr(self.panel.timers, "sources", (self.panel.timers,)):
            if not hasattr(src, "ips"):
                continue
            if not hasattr(src, "_ips_fast"):
                src._ips_fast = src.ips
            src.ips = ips if ips else src._ips_fast
        return self.frame_units

    def timing_report(self, n=AUDIO_HZ // 2):
        """N periods measured: the clocks against the audio (the 60 Hz tick, the frame counter,
        the timers' interrupts) and the UI's share that the idle task spent spinning"""
        from unicorn import UC_HOOK_CODE                     # noqa: PLC0415
        spins = {"n": 0}

        def on_spin(uc_, ad, sz, us):
            spins["n"] += 1
        h = self.uc.hook_add(UC_HOOK_CODE, on_spin, begin=IDLE_SPIN, end=IDLE_SPIN)
        t0, f0 = self.long(TICK), self.long(0x4058F8D4)
        fired0 = dict(self.panel.timers.fired)
        ui0, isr0 = self.ui_units, len(self.isr_units)
        self.periods(n, label=f"timing report ({self.timing})")
        self.uc.hook_del(h)
        per = getattr(getattr(self.machine.m, "_fast_stepper_obj", None), "per_block", 1.0)
        fired = {k: v - fired0.get(k, 0) for k, v in dict(self.panel.timers.fired).items()}
        isr = self.isr_units[isr0:]
        ui = self.ui_units - ui0
        out = {"mode": self.timing, "periods": n, "audio_s": n / AUDIO_HZ,
               "tick_60hz": self.long(TICK) - t0, "tick_want": round(60 * n / AUDIO_HZ, 1),
               "frames": self.long(0x4058F8D4) - f0, "timers_fired": fired,
               "isr_units_median": sorted(isr)[len(isr) // 2] if isr else None,
               "ui_units_a_period": ui / n, "frame_units": self.frame_units,
               "idle_spin_share_of_ui": (spins["n"] * per / ui) if ui else None}
        return out

    def watchdog(self, quiet=600.0):
        """A thread that says so when no period has completed for QUIET seconds (and after
        every further QUIET): the phase, the last block. It stops nothing."""
        import threading                                       # noqa: PLC0415

        def run():
            while True:
                time.sleep(30)
                idle = time.perf_counter() - self._last_done
                if idle >= quiet:
                    print(f"  WATCHDOG: no period completed for {idle:.0f} s (phase '{self.phase}', "
                          f"last block {self.blocks}, halt {self.halt})", flush=True)
                    self._last_done = time.perf_counter()
        threading.Thread(target=run, daemon=True).start()

    # -- the panel -------------------------------------------------------------------------
    def press(self, code):
        self.panel.panelin.press(self.machine, code) if hasattr(self.panel.panelin, "press") else None

    def faults(self):
        return getattr(self.machine.m, "faults", [])[self.faults0:]


def main() -> int:
    """a smoke run: N periods, the link's numbers"""
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="the build's .syx")
    p.add_argument("--stock", default=str(ROOT.parent / "Digitone_II_OS1.11.syx"))
    p.add_argument("--snapshot", default=str(ROOT.parent / "digikit/out/snapshots/dn2-1.11/ui800M-v014.snap"))
    p.add_argument("--periods", type=int, default=40)
    a = p.parse_args()
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    t0 = time.perf_counter()
    ok = c.periods(a.periods)
    print(f"  {c.blocks} periods in {time.perf_counter() - t0:.0f} s; halt: {c.halt}; packets to the DSP "
          f"{c.delivered}, from it {c.dsp_packets}; status {[hex(x) for x in c.last_status[:4]]}; "
          f"DSP instructions {c.dsp_instructions}; faults {len(c.faults())}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
