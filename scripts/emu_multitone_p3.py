"""Multitone stage 2b (docs/design/multitone/multiboot.md 1.6, "Stage 2b"): the TEST kernel in C (csrc/multitone, emulator
only, never shipped) runs the handover, and the guest boots under its flash-read redirect. Emulator only: nothing is
flashed.

    (in the dn2mk2-bench container) python scripts/emu_multitone_p3.py HOST.syx GUEST.syx --runs RUN[,RUN...]
        [--limit N] [--kernel-out FILE] [--json OUT]

The kernel is compiled at run time (dnfw.patch.cbuild, the repo's C toolchain) and refused unless
scripts/check_coldfire.py's check passes on its code. Each kernel run ends with named checks and PASS or FAIL.

The unit's flash is the HOST's (its container at NOR 0x80000). The kernel run is the boot after the host's soft
reset: the RAM under it is 0xA5 everywhere (any power-on or host may leave anything), the bootstrap's writes on top
(the host's MAIN OS at 0x40000400, its packed section 3 at 0x40400000, the flags word the host's entry keeps at
0x40287a60), and the host's staging (the guest's unpacked MAIN OS and the guest's container ranges in the window
0x47800000.., the MBHO mark, the kernel at 0x47F00000). The emulator starts at mt_init, as the host's start-up calls
it (0x4000053e). digikit's flash model (dspboot's read routine played in Python) is moved from the guest's read
routine to the kernel's trampoline: the kernel's R1 patch is what the guest calls, and only what the kernel passes on
reaches "the chip".

Runs (each compared with `direct`: the guest booted from its entry on zeroed RAM with its own container as the
flash, the same flags word):
  direct      the reference
  kernel      the handover (P3: every container read served staged, none refused, only the three 4 B COKi probes
              reach the chip; P8: no NOR program/erase; equal to direct at main, the decision point and the end)
  maint       as kernel, the host's flags word with bit 5 (MAINTENANCE) set: the guest must get it clear
  rbw         as kernel, every read of a DDR byte nobody wrote in this boot is logged (the read-before-write trace;
              its positive control: the kernel's own read of the host's flags word, left unmarked)
  coki        as kernel, a COKi at NOR 0x400000: the kernel answers erased flash, no NOR write
  cokidirect  direct with a COKi at NOR 0x400000 (stock's own per-boot move: the NOR logger's positive control)
Every run answers the NOR chip's JEDEC ID as a real chip would (play_jedec): stock erases nothing without it.
  hostile     P4: hostile marks, images and sites; mt_init alone, each must return to the host untouched
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

import emu_multitone_p1 as P1
from dnfw.patch import cbuild
from emu import dspboot
from emulib import quickboot
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UcError
from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_PC

MT_WIN, MT_LOAD, MT_MARK, MT_TOP = 0x47800000, 0x47F00000, 0x47F0FF00, 0x47F10000
FLAGS_VA, HOST_RET = 0x40287A60, 0x40000542             # the host's flags copy; the instruction after its init call
SENT = 0x47F0FFF0                                       # the boot runs' return address (no code runs there)
FLAGS = 0x80008404                                      # the bootstrap's word, read on 1.12 (U1)
BUILD_ID = 0x4D543301
NOR = 0x80000
COKI_AT = 0x400000
WHY = ["none", "booted", "magic", "crc", "build", "slot", "img_range", "img_crc", "ranges", "range_crc", "entry",
       "base", "site", "version"]
VERS = {0x0112: (0x401353AE, 0x4012681C), 0x0111: (0x401350CE, 0x4012653C)}
# the decision point (the DSP upload's pin check) per base: 1.11's 0x164 lower (MT111, 2026-12-28, measured on stock
# 1.11: the same bytes but its absolute addresses); main (0x40000568) is at the same address in both
DECISION_VA = {0x0112: P1.DECISION, 0x0111: 0x400CEF8E}
# The NOR chip's JEDEC ID read (buf, len): every erase and program path asks it first (0x40135a7c on 1.12: the
# geometry; an unknown maker -> -1, nothing erased). digikit models no chip there, so without an answer no erase can
# ever be seen and "no NOR write" proves nothing. Played as a Winbond W25Q128 (EF 40 18): a maker stock knows.
JEDEC_VA = {0x0112: 0x40135994, 0x0111: 0x401356B4}
JEDEC_STOCK = bytes.fromhex("4feffff448d7040c246f0010242f0014")
JEDEC_ID = bytes.fromhex("ef401800000000")


def play_jedec(uc, base: int, log: list) -> None:
    """Answer the guest's JEDEC ID reads as the chip would (see JEDEC_VA); `log` gets one entry per read."""
    from unicorn.m68k_const import UC_M68K_REG_D0
    va = JEDEC_VA[base]

    def on(u, a, s, d):
        if bytes(u.mem_read(va, len(JEDEC_STOCK))) != JEDEC_STOCK:     # (checked when called: on a kernel run the
            log.append("not stock")                                    # guest's image is in place only then)
            u.emu_stop()
            return
        sp = u.reg_read(UC_M68K_REG_A7)
        ret, buf, n = struct.unpack(">III", bytes(u.mem_read(sp, 12)))
        u.mem_write(buf, JEDEC_ID[:min(n, len(JEDEC_ID))])
        log.append(hex(buf))
        u.reg_write(UC_M68K_REG_D0, 0)
        u.reg_write(UC_M68K_REG_A7, sp + 4)
        u.reg_write(UC_M68K_REG_PC, ret)
    uc.hook_add(UC_HOOK_CODE, on, begin=va, end=va)


MT_HEAD = 16                                    # mt.h struct mt_head: magic, build id, &mt_state, spare (data)


def coldfire_check(code: bytes, base: int = MT_LOAD + MT_HEAD) -> int:
    """scripts/check_coldfire.py's check on the kernel's code (.text, after its 16-byte head: data, which a scan
    reads as instructions; as the gate's coldfire step, gate_stage1.py code_start): every instruction the ColdFire V4e
    cannot run (a scaled index of 8) refuses the kernel. A check that cannot run refuses it too. -> the bytes
    checked. (2026-11-26: after the fast-menu merge &mt_state is 0x47f01e54 in this link, read as a scale-8 lea.)"""
    import tempfile
    import check_coldfire
    tool = cbuild.find_toolchain()
    if tool is None or not tool.objdump:
        raise SystemExit("no m68k objdump: the kernel cannot be checked, so it is refused")
    with tempfile.TemporaryDirectory(prefix="mt_cf_") as d:
        p = pathlib.Path(d) / "mt_text.bin"
        p.write_bytes(code)
        bad = check_coldfire.offenders(p, base, tool)
    if bad:
        raise SystemExit("the kernel holds instructions the ColdFire cannot run:\n  " + "\n  ".join(bad.values()))
    return len(code)


def build_kernel(defines=None) -> cbuild.Linked:
    # (msg.c: the progress record's helpers mt_init calls, progress.h; its drawing is left out by the link; fgstate.c:
    # the format guard's mt_fg_state, which the guest patch FG calls)
    k = cbuild.build([ROOT / "csrc/multitone/kernel.c", ROOT / "csrc/multitone/msg.c",
                      ROOT / "csrc/multitone/fgstate.c"], base=MT_LOAD,
                     include=[ROOT / "csrc/multitone"],
                     entries=["mt_init", "mt_read", "mt_patch_live"], defines=defines)
    img = bytearray(k.image)
    assert struct.unpack(">I", img[0:4])[0] == 0x4D544B54, "mt_head is not at MT_LOAD"
    img[4:8] = struct.pack(">I", BUILD_ID)
    if MT_LOAD + len(img) + k.bss > MT_MARK:
        raise SystemExit(f"the kernel ({len(img) + k.bss} B) runs into the mark")
    coldfire_check(bytes(img[MT_HEAD:k.symbols["__text_end"] - MT_LOAD]))
    return cbuild.Linked(k.base, bytes(img), k.bss, k.symbols, k.kinds, k.abs32)


def guest_parts(syx: pathlib.Path):
    """-> (unpacked MAIN OS, container bytes, [(nor_off, bytes)] the guest's own code reads: header + table, 7, 8)"""
    fw, img, stored = P1.sections(syx)
    c = dspboot.container(str(syx))
    offs = {sid: c.find(stored[sid]) for sid in (3, 7, 8)}
    assert all(o > 0 for o in offs.values())
    head = min(offs.values())
    return img, c, [(NOR, c[:head]), (NOR + offs[7], stored[7]), (NOR + offs[8], stored[8])]


def stage(img: bytes, ranges, base: int, **bad):
    """-> (window bytes at MT_WIN, the 112 B mark). `bad` makes a hostile one."""
    win = bytearray(img)
    rr = []
    for nor_off, data in ranges:
        win += bytes(-len(win) % 16)
        rr.append([nor_off, len(data), MT_WIN + len(win), zlib.crc32(data)])
        win += data
    assert MT_WIN + len(win) <= MT_LOAD, "the staging does not fit the window"
    img_addr, img_len, img_crc = MT_WIN, len(img), zlib.crc32(img)
    if "win_patch" in bad:                       # a modded guest: bytes changed in the staged image, CRCs redone
        for va, b in bad["win_patch"]:
            win[va - 0x40000400:va - 0x40000400 + len(b)] = b
        img_crc = zlib.crc32(bytes(win[:img_len]))
    if "flip_img" in bad:                        # the staged image changed after its CRC was taken
        win[0x1000] ^= 0xFF
    if "flip_range" in bad:
        win[rr[1][2] - MT_WIN + 5] ^= 0xFF
    for k, v in bad.get("range", {}).items():    # (index, field) -> value
        rr[k[0]][k[1]] = v
    if "nranges" in bad:
        rr = rr[:bad["nranges"]] if bad["nranges"] <= len(rr) else rr + [rr[0]] * (bad["nranges"] - len(rr))
    head = [bad.get("magic", 0x4D42484F), bad.get("version", 1), bad.get("build", BUILD_ID), bad.get("slot", 3),
            bad.get("mbase", base), bad.get("img_addr", img_addr), bad.get("img_len", img_len),
            bad.get("img_crc", img_crc), bad.get("nranges_field", min(len(rr), 4))]
    body = struct.pack(">9I", *head)
    for r in (rr + [[0, 0, 0, 0]] * 4)[:4]:
        body += struct.pack(">4I", *r)
    body += bytes(8)
    crc = zlib.crc32(body)
    if "flip_crc" in bad:
        crc ^= 1
    return bytes(win), body + struct.pack(">I", crc)


def base_of(img: bytes) -> int:
    """the stock base whose every site and anchor IMG holds (the kit's mtkit/bases.py, as the receiver and the kernel
    check them; MT111, 2026-12-28: by the code, not the image's length, so dn2mk2 and RIFT, built on 1.11, are 1.11)"""
    sys.path.insert(0, str(ROOT / "third_party/multitone/conformance"))
    from mtkit import bases
    b = bases.by_sites(img)
    if b is None:
        raise SystemExit("unknown stock base: no stock OS's sites hold")
    return b.version


class _Swap:
    """dspboot's flash model on the kernel's trampoline (the chip behind R1), and the flash it serves"""
    def __init__(self, flash: bytes, tramp: int | None):
        self.flash, self.tramp = flash, tramp

    def __enter__(self):
        self.bf, self.res = dspboot.build_flash, dspboot.symbols.resolve
        dspboot.build_flash = lambda p, size=0x1000000: self.flash
        if self.tramp is not None:
            res, tramp = self.res, self.tramp

            def resolve(*a, **k):
                p = copy.copy(res(*a, **k))
                p.flash_read = tramp
                return p
            dspboot.symbols.resolve = resolve
        return self

    def __exit__(self, *exc):
        dspboot.build_flash, dspboot.symbols.resolve = self.bf, self.res


def prepare_handover(host: pathlib.Path, host_img: bytes, g_img: bytes, **kw):
    """dspboot.prepare for a boot that starts in HOST_IMG (stage 1, from reset) and that the kernel hands over to G_IMG
    -> (m, st, start). dspboot finds its hooks in the image it is given and loads that image (emu/symbols.py: the
    scheduler tick at the idle spins, the completion semaphore, FF1 / MOVEC, the eSDHC model's status word and
    semaphores); after the handover the code that runs is the guest's, before it only the host's start-up (no task, no
    +Drive). A guest on stock 1.12, the host's base, keeps the host's image as before. One on another base (MT111,
    2026-12-28: a 1.11 guest, whose RAM addresses all differ) gets its own image's hooks, the host's MAIN OS written over
    it (zeros to the guest image's end) and the start at the host's entry"""
    if base_of(g_img) == 0x0112:
        return dspboot.prepare(str(host), host_img, **kw)
    m, st, _ = dspboot.prepare(str(host), g_img, **kw)
    for p in range(0, max(len(host_img), len(g_img)) + 0x100000, 0x100000):
        m.ensure(dspboot.MAIN_LOAD + p)
    m.uc.mem_write(dspboot.MAIN_LOAD, host_img + bytes(max(0, len(g_img) - len(host_img))))
    return m, st, dspboot.symbols.resolve(host_img, load_addr=dspboot.MAIN_LOAD).entry


def flash_of(syx: pathlib.Path, coki: bool) -> bytes:
    f = bytearray(dspboot.build_flash(str(syx)))
    if coki:
        f[COKI_AT:COKI_AT + 16] = b"COKi" + bytes(range(12))
    return bytes(f)


WATCH: list = []                                         # --watch: code addresses counted in every run
WATCHW: list = []                                        # --watchw: RAM bytes whose writes are logged in every run


def run(kind, host, guest, limit, kernel=None, flags_host=FLAGS, coki=False, rbw=False, card=None):
    """One boot of GUEST. kind 'direct' (from its entry, zero RAM, its own flash) or 'kernel' (the handover). CARD: a
    +Drive image to boot with (2026-11-27: emu_multitone_s1.py --drive2 compares a guest booted with run 1's +Drive
    against its direct boot on the same card); None: no +Drive, as before"""
    g_img, g_c, g_ranges = guest_parts(guest)
    base = base_of(g_img)
    read_va = VERS[base][0]
    is_k = kind == "kernel"
    flash = flash_of(host if is_k else guest, coki)
    tramp = kernel["mt_tramp"] if is_k else None
    rec = {"blocks": hashlib.sha256(), "mmio": hashlib.sha256(), "mmio_n": 0, "sharc": bytearray(), "nor": [],
           "requests": [], "request_sps": [], "chip": [], "checkpoints": {}, "kn": 0, "rbw": {}}
    kn = [0]
    holder = {}
    lo_k, hi_k = MT_LOAD, MT_TOP

    def extra(uc, a, size, st):
        if lo_k <= a < hi_k:
            kn[0] += 1
        elif st["n"] - kn[0] >= limit:
            uc.emu_stop()

    restore, keep = quickboot._alias_ddr()
    try:
        with _Swap(flash, tramp):
            m, st, start = dspboot.prepare(str(guest), g_img, extra_hook=extra,
                                           **({"card_image": str(card)} if card is not None else {}))
    except Exception:
        restore()
        raise
    holder["st"] = st
    uc = m.uc
    def gn() -> int:                            # the guest's own instructions
        return st["n"] - kn[0]
    if is_k:
        h_img, _, h_ranges = guest_parts(host)
        _, _, h_st = P1.sections(host)
        under = {quickboot.DDR: bytes([0xA5]) * quickboot.DDR_BYTES}
        win, mark = stage(g_img, g_ranges, base)
        rec["overlay"] = P1.overlay(m, under, h_img, win, h_st[3])
        uc.mem_write(MT_LOAD, kernel.image)
        uc.mem_write(MT_LOAD + len(kernel.image), bytes(kernel.bss))
        uc.mem_write(MT_MARK, mark)
        uc.mem_write(FLAGS_VA, struct.pack(">I", flags_host))
        sp = 0x47FFFFC0
        uc.mem_write(sp, struct.pack(">I", SENT))     # (0x40000542 is the guest's own start-up too)
        uc.reg_write(UC_M68K_REG_A7, sp)
        start = kernel["mt_init"]
        uc.hook_add(UC_HOOK_CODE, lambda u, a, s, d: (rec.__setitem__("returned_to_host", True), u.emu_stop()),
                    begin=SENT, end=SENT)
        rec["window"] = (MT_WIN, len(win))
        win_sha = hashlib.sha256(win).hexdigest()
        g_entry = struct.unpack(">I", g_img[:4])[0]   # the guest's vector at 0x40000400, as the kernel jumps

        def on_entry(u, a, s, d):              # the flags word the guest is handed: 4(sp) at its entry (any version)
            if "flags_at_entry" not in rec:
                sp_ = u.reg_read(UC_M68K_REG_A7)
                rec["flags_at_entry"] = struct.unpack(">I", bytes(u.mem_read(sp_ + 4, 4)))[0]
        uc.hook_add(UC_HOOK_CODE, on_entry, begin=g_entry, end=g_entry)
    else:
        uc.mem_write(0x40800004, struct.pack(">I", flags_host))   # dspboot's SP 0x40800000: the entry's 4(sp)

    def on_block(u, a, size, d):
        if not lo_k <= a < hi_k:
            rec["blocks"].update(a.to_bytes(4, "big"))

    def on_mmio(u, access, a, size, value, d):
        rec["mmio"].update(struct.pack(">IBI", a, size, value & 0xFFFFFFFF))
        rec["mmio_n"] += 1
        if a == P1.SHARC_PUSHR and (value >> 16) & 0xFFFF == 0x9001:
            rec["sharc"].append(value & 0xFF)
        elif a == P1.NOR_PUSHR and (value >> 16) & 0xFFFF == 0x8402 and (value & 0xFF) in P1.NOR_WRITES:
            rec["nor"].append((gn(), hex(value)))

    def checkpoint(name):
        def hook(u, a, s, d):
            if name not in rec["checkpoints"]:
                rec["checkpoints"][name] = {"n": gn(), "blocks": rec["blocks"].hexdigest(),
                                            "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]}
        return hook

    def on_request(u, a, s, d):                 # the guest's call of its read routine (what R1 is asked)
        sp_ = u.reg_read(UC_M68K_REG_A7)
        off, ln = struct.unpack(">II", bytes(u.mem_read(sp_ + 4, 8)))
        rec["requests"].append((off, ln))
        rec["request_sps"].append(sp_)

    rec["jedec"] = []
    play_jedec(uc, base, rec["jedec"])
    if not os.environ.get("P1_NO_BLOCKS"):
        uc.hook_add(UC_HOOK_BLOCK, on_block)
    for lo, hi in P1.MMIO:
        uc.hook_add(UC_HOOK_MEM_WRITE, on_mmio, begin=lo, end=hi)
    uc.hook_add(UC_HOOK_CODE, checkpoint("main"), begin=P1.MAIN, end=P1.MAIN)
    uc.hook_add(UC_HOOK_CODE, checkpoint("decision"), begin=DECISION_VA[base], end=DECISION_VA[base])
    if is_k:                                    # (on a direct boot dspboot's own hook answers there first)
        uc.hook_add(UC_HOOK_CODE, on_request, begin=read_va, end=read_va)
    if rbw:
        _rbw(uc, rec, gn, kernel, win)
    rec["watch"] = {}
    for w in WATCH:
        rec["watch"][hex(w)] = []
        uc.hook_add(UC_HOOK_CODE, lambda u, a, s_, d: rec["watch"][hex(a)].append(gn()), begin=w, end=w)
    rec["watchw"] = []                          # --watchw: every write to these RAM bytes (n, pc, address, size, value)
    for lo in WATCHW:
        def on_ww(u, acc, a, size, v, d):
            if len(rec["watchw"]) < 200:
                rec["watchw"].append((gn(), hex(u.reg_read(UC_M68K_REG_PC)), hex(a), size, hex(v & 0xFFFFFFFF)))
        uc.hook_add(UC_HOOK_MEM_WRITE, on_ww, begin=lo - 3, end=lo)
    try:
        uc.emu_start(start, 0, count=limit * 3)
        stop = "limit"
    except UcError as e:                       # an emulator stop: recorded, compared
        stop = str(e)
    finally:
        restore()
    m.ddr_alias = keep
    rec["checkpoints"]["end"] = {"n": gn(), "blocks": rec["blocks"].hexdigest(), "mmio": rec["mmio"].hexdigest(),
                                 "mmio_n": rec["mmio_n"]}
    rec["stop"], rec["kn"], rec["base"] = stop, kn[0], hex(base)
    rec["chip" if is_k else "requests"] = [(o, n) for o, n, _ in st["reads"]]   # what dspboot's chip served
    rec["sharc_sha"], rec["sharc_n"] = hashlib.sha256(rec["sharc"]).hexdigest(), len(rec["sharc"])
    if is_k:
        rec["state"] = state(uc, kernel)
        rec["window_intact"] = hashlib.sha256(bytes(uc.mem_read(MT_WIN, len(win)))).hexdigest() == win_sha
        te = kernel["__rodata_end"] - MT_LOAD           # code and constants (the data: the trampoline, the state)
        rec["kernel_text_intact"] = bytes(uc.mem_read(MT_LOAD, te)) == kernel.image[:te]
        fe = rec.get("flags_at_entry")             # (FLAGS_VA is stock 1.12's copy: wrong on a 1.11 guest)
        rec["flags_seen_by_guest"] = hex(fe) if fe is not None else None
        rec["host_container_reads"] = [(hex(o), n) for o, n in rec["chip"] if o < 0x400000 and o + n > NOR]
    rec["ram"] = P1.ram_pages(uc)
    return rec


def values(addrs, a: dict, b: dict) -> list:
    """-> [(address, direct byte, kernel byte)] for a few divergent addresses"""
    out = []
    for x in addrs:
        x = int(x, 16)
        for base, d in a.items():
            if base <= x < base + len(d):
                out.append((hex(x), d[x - base], b.get(base, bytes(len(d)))[x - base]))
    return out


def state(uc, k) -> dict:
    v = struct.unpack(">9I", bytes(uc.mem_read(k["mt_state"], 36)))
    names = ["why", "base", "slot", "staged_reads", "pass_reads", "refused_reads", "coki_masked", "flags_in",
             "flags_out"]
    out = dict(zip(names, v))
    out["why"] = WHY[out["why"]] if out["why"] < len(WHY) else out["why"]
    for f in ("base", "flags_in", "flags_out"):
        out[f] = hex(out[f])
    return out


def _rbw(uc, rec, gn, kernel, win):
    """every read of a DDR byte nobody wrote in this boot. Only the kernel and its staged window count as written
    beforehand; everything else (the 0xA5 under them, the bootstrap's packed section 3 at 0x40400000) does not.
    The host's flags word at 0x40287a60 is left unmarked on purpose: mt_init reads it before anything writes it,
    so a working trace must report exactly those 4 bytes, from a kernel PC (the trace's positive control)."""
    wb = bytearray(quickboot.DDR_BYTES)
    D = quickboot.DDR

    def mark(lo, n):
        wb[lo - D:lo - D + n] = b"\x01" * n
    mark(MT_WIN, len(win))
    mark(MT_LOAD, MT_TOP - MT_LOAD)
    hits = rec["rbw"]

    def on_w(u, acc, a, size, v, d):
        o = (a - D) & 0x07FFFFFF
        wb[o:o + size] = b"\x01" * size

    def on_r(u, acc, a, size, v, d):
        o = (a - D) & 0x07FFFFFF
        if wb[o] and wb[o + size - 1]:
            return
        pc = u.reg_read(UC_M68K_REG_PC)
        for i in range(size):
            if not wb[o + i]:
                hits[D + o + i] = (pc, gn())
                wb[o + i] = 1                    # each byte reported once

    orig = uc.mem_write                          # the emulator's own models write from Python (the eSDHC's and the

    def host_side(a, data):                      # flash model's DMA): no write hook sees them, so they mark here
        if D <= a < D + 2 * quickboot.DDR_BYTES:
            o = (a - D) & 0x07FFFFFF
            wb[o:o + len(data)] = b"\x01" * len(data)
        return orig(a, data)
    uc.mem_write = host_side
    for lo in (quickboot.DDR, quickboot.UNCACHED):
        uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=lo, end=lo + quickboot.DDR_BYTES - 1)
        uc.hook_add(UC_HOOK_MEM_READ, on_r, begin=lo, end=lo + quickboot.DDR_BYTES - 1)


def spans(hits: dict) -> list:
    out = []
    for a in sorted(hits):
        pc, n = hits[a]
        if out and a == out[-1][1]:
            out[-1][1] += 1
        else:
            out.append([a, a + 1, pc, n])
    return [{"lo": hex(a), "len": b - a, "first_pc": hex(pc), "at_n": n} for a, b, pc, n in out]


def hostile(host, guest, kernel) -> dict:
    """P4: each case runs mt_init alone; it must return to the host with the host's image untouched, the mark wiped,
    and no write outside the kernel's RAM and its stack."""
    g_img, _, g_ranges = guest_parts(guest)
    base = base_of(g_img)
    read_va, upg_va = VERS[base]
    other = 0x0111 if base == 0x0112 else 0x0112
    cases = {
        "good (control: must boot)": {},
        "no mark": None,
        "magic": {"magic": 0x4D42484E}, "version": {"version": 2}, "mark crc": {"flip_crc": 1},
        "another build": {"build": BUILD_ID + 1}, "slot 63": {"slot": 63}, "slot huge": {"slot": 0xFFFFFFFF},
        "image below the window": {"img_addr": MT_WIN - 0x100000},
        "image over the kernel": {"img_addr": MT_LOAD - 0x100000},
        "image odd address": {"img_addr": MT_WIN + 2}, "image too short": {"img_len": 0x1000},
        "image length wraps": {"img_len": 0xFFFFFF00},
        "image crc": {"flip_img": 1},
        "no ranges": {"nranges_field": 0}, "5 ranges": {"nranges_field": 5},
        "range in the host's RAM": {"range": {(1, 2): 0x40400000}},
        "range over the image": {"range": {(1, 2): MT_WIN + 0x100}},
        "range at the COKi probe": {"range": {(1, 0): COKI_AT}},
        "range below the container": {"range": {(0, 0): 0x7FFF0}},
        "range crosses 0x400000": {"range": {(2, 0): 0x400000 - 0x10}},
        "range length wraps": {"range": {(1, 1): 0xFFFFFFF0}},
        "range crc": {"flip_range": 1},
        "unknown base": {"mbase": 0x0110},
        "wrong base (image of the other version)": {"mbase": other},
        "read site not stock": {"win_patch": [(read_va, b"\x4e\x71")]},
        "upgrade site not stock": {"win_patch": [(upg_va + 2, b"\x40\x13")]},
        "entry outside the image": {"win_patch": [(0x40000400, struct.pack(">I", 0x40000400))]},
    }
    h_img = guest_parts(host)[0]
    out = {}
    for name, bad in cases.items():
        restore, keep = quickboot._alias_ddr()
        try:
            with _Swap(flash_of(host, False), None):
                m, st, _ = dspboot.prepare(str(host), h_img)
            uc = m.uc
            if bad is None:
                win, mk = stage(g_img, g_ranges, base)
                mk = bytes(len(mk))
            else:
                win, mk = stage(g_img, g_ranges, base, **bad)
            uc.mem_write(MT_WIN, win)
            uc.mem_write(MT_LOAD, kernel.image)
            uc.mem_write(MT_MARK, mk)
            uc.mem_write(FLAGS_VA, struct.pack(">I", FLAGS))
            sp = 0x47FFFFC0
            uc.mem_write(sp, struct.pack(">I", HOST_RET))
            uc.reg_write(UC_M68K_REG_A7, sp)
            before = hashlib.sha256(bytes(uc.mem_read(0x40000400, len(h_img)))).hexdigest()
            writes = []

            def on_w(u, acc, a, size, v, d):
                if not (MT_LOAD <= a < MT_TOP or 0x47FFF000 <= a < 0x48000000):
                    writes.append(hex(a))

            uc.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=0x40000000, end=0x47FFFFFF)
            ret = {"r": False}
            uc.hook_add(UC_HOOK_CODE, lambda u, a, s, d: (ret.__setitem__("r", True), u.emu_stop()),
                        begin=HOST_RET, end=HOST_RET)
            ent = struct.unpack(">I", g_img[:4])[0]
            uc.hook_add(UC_HOOK_CODE, lambda u, a, s, d: (ret.__setitem__("guest", True), u.emu_stop()),
                        begin=ent, end=ent)
            try:
                uc.emu_start(kernel["mt_init"], 0, count=200_000_000)
                stop = "limit"
            except UcError as e:               # an emulator stop: recorded
                stop = str(e)
            after = hashlib.sha256(bytes(uc.mem_read(0x40000400, len(h_img)))).hexdigest()
            s = state(uc, kernel)
            out[name] = {"why": s["why"], "returned_to_host": ret["r"], "reached_guest": ret.get("guest", False),
                         "host_image_untouched": before == after, "mark_wiped": not any(uc.mem_read(MT_MARK, 112)),
                         "writes_outside_kernel": len(writes), "first_writes": writes[:4], "stop": stop}
        finally:
            restore()
        m.ddr_alias = keep
        good = name.startswith("good")
        r = out[name]
        r["pass"] = (r["reached_guest"] and r["why"] == "booted") if good else \
            (r["returned_to_host"] and r["host_image_untouched"] and r["mark_wiped"]
             and not r["writes_outside_kernel"] and r["why"] != "booted")
        print(f"  P4 {name}: {'PASS' if r['pass'] else 'FAIL'} why={r['why']}", flush=True)
    return out


FRAME = 0x400                                            # how far below a read call's SP mt_read's frame may reach


def classify(direct: dict, other: dict, host: dict, exclude, sps, sites) -> dict:
    """Every divergent byte (the kernel run's RAM differs from the direct run's AND from the RAM under it, `host`:
    P1.ram_diff's rule) outside `exclude`, by kind:
      patch       the kernel's two site patches (R1: 8 B, the update RPC: 6 B), expected;
      read_frame  dead stack just below the SP of a guest call of its NOR read routine: mt_read's own frame (on a
                  direct boot dspboot plays the read routine without touching the stack; on the unit the stock
                  routine uses that stack too);
      other       anything else: must be 0."""
    import numpy as np
    read_va, upg_va = sites
    patch = [(read_va, read_va + 8), (upg_va, upg_va + 6)]
    out = {"patch": 0, "read_frame": 0, "other": 0, "other_first": [], "frame_depth_max": 0}
    for base, d in direct.items():
        o = other.get(base)
        if o is None or o == d:
            continue
        n = min(len(d), len(o))
        h = host.get(base, b"")[:n]
        dv, ov = np.frombuffer(d, np.uint8, n), np.frombuffer(o, np.uint8, n)
        hv = np.frombuffer(h + bytes(n - len(h)), np.uint8)
        idx = np.flatnonzero((dv != ov) & (ov != hv))
        for i in idx:
            a = base + int(i)
            if any(lo <= a < hi for lo, hi in exclude):
                continue
            if any(lo <= a < hi for lo, hi in patch):
                out["patch"] += 1
                continue
            depth = [sp - a for sp in sps if 0 < sp - a <= FRAME]
            if depth:
                out["read_frame"] += 1
                out["frame_depth_max"] = max(out["frame_depth_max"], min(depth))
                continue
            out["other"] += 1
            if len(out["other_first"]) < 20:
                out["other_first"].append(hex(a))
    return out


PROBES = [("0x400000", 4), ("0x800000", 4), ("0xc00000", 4)]


def verdict(name: str, res: dict, requests: list, direct_requests: list) -> dict:
    """The expectations of a kernel-variant run (docs/design/multitone/multiboot.md, Stage 2b), each a named check. What may
    reach the chip is what the direct boot read outside the container, and that must be COKi probes only."""
    st, vs = res["state"], res["vs_direct"]
    cont = [(o, n) for o, n in requests if o < 0x400000 and o + n > NOR]
    outside = [(hex(o), n) for o, n in direct_requests if not (o < 0x400000 and o + n > NOR)]
    c = {
        "ran to the limit": res["stop"] == "limit",
        "kernel booted the guest": st["why"] == "booted",
        "equal to direct (main, decision, end, SHARC, read requests)": all(v == "equal" for v in vs.values()),
        "every container read served staged": st["staged_reads"] == len(cont) and len(cont) > 0,
        "no read refused": st["refused_reads"] == 0,
        "only the 4 B COKi probes reach the chip": res["chip"] == outside and all(x in PROBES for x in outside),
        "no NOR program/erase": res["nor"] == [],
        "no host container read": res["host_container_reads"] == [],
        "RAM: no divergent byte but the patches and mt_read's frame": res["divergent_kinds"]["other"] == 0,
        "window and kernel code intact": res["window_intact"] and res["kernel_text_intact"],
        "guest got the flags with bit 5 clear": int(st["flags_out"], 16) & 0x20 == 0
        and res["flags_seen_by_guest"] == st["flags_out"],
    }
    if name == "maint":
        c["the host's flags had bit 5 set"] = int(st["flags_in"], 16) & 0x20 == 0x20
    c["COKi answered as erased flash"] = st["coki_masked"] == (1 if name == "coki" and PROBES[0] in outside else 0)
    res["probes_reached"] = len(outside)
    return c


def summary(r: dict) -> dict:
    return {k: v for k, v in r.items() if k not in ("ram", "sharc", "blocks", "mmio", "rbw", "requests", "chip",
                                                    "request_sps")}


def compare(d: dict, k: dict) -> dict:
    out = {}
    for c in ("main", "decision", "end"):
        x, y = d["checkpoints"].get(c), k["checkpoints"].get(c)
        out[c] = "equal" if x == y else {"direct": x, "other": y}
    out["sharc"] = "equal" if (d["sharc_sha"], d["sharc_n"]) == (k["sharc_sha"], k["sharc_n"]) else \
        {"direct": d["sharc_n"], "other": k["sharc_n"]}
    out["requests"] = "equal" if d["requests"] == k["requests"] else \
        {"direct": d["requests"][:12], "other": k["requests"][:12]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("host", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--runs", default="direct,kernel")
    ap.add_argument("--limit", type=int, default=150_000_000)
    ap.add_argument("--clears", default="", help="lo:len,... the kernel clears before the jump (MT_CLEARS)")
    ap.add_argument("--json", type=pathlib.Path)
    ap.add_argument("--watch", default="")
    ap.add_argument("--watchw", default="", help="RAM addresses: every write to them is logged (n, pc, value)")
    ap.add_argument("--kernel-out", type=pathlib.Path, help="write the linked kernel (raw, at 0x47F00000) here")
    a = ap.parse_args()
    WATCH.extend(int(x, 0) for x in a.watch.split(",") if x)
    WATCHW.extend(int(x, 0) for x in a.watchw.split(",") if x)
    defines = None
    if a.clears:
        pairs = [x.split(":") for x in a.clears.split(",")]
        defines = {"MT_CLEARS": ",".join(f"{{{int(lo, 0):#x},{int(n, 0):#x}}}" for lo, n in pairs)}
    kernel = build_kernel(defines)
    print(f"kernel: {len(kernel.image)} B + {kernel.bss} B bss at {MT_LOAD:#x}; mt_init {kernel['mt_init']:#x}, "
          f"mt_read {kernel['mt_read']:#x}, mt_tramp {kernel['mt_tramp']:#x}", flush=True)
    out = {"host": a.host.name, "guest": a.guest.name, "limit": a.limit, "kernel_bytes": len(kernel.image),
           "kernel_bss": kernel.bss, "kernel_text": kernel["__text_end"] - MT_LOAD, "clears": a.clears,
           "kernel_sha256": hashlib.sha256(kernel.image).hexdigest()}
    print(f"kernel: ColdFire check passed on {out['kernel_text']} B of code; sha256 {out['kernel_sha256']}",
          flush=True)
    if a.kernel_out:
        a.kernel_out.write_bytes(kernel.image)
    runs = a.runs.split(",")
    if "hostile" in runs:
        out["P4"] = hostile(a.host, a.guest, kernel)
        out["P4_pass"] = all(v["pass"] for v in out["P4"].values())
    direct = None
    if any(r in runs for r in ("direct", "kernel", "maint", "rbw", "coki", "flagsA5")):
        direct = run("direct", a.host, a.guest, a.limit)
        out["direct"] = summary(direct)
        print(f"direct: {direct['stop']} n={direct['checkpoints']['end']['n']:,} nor={direct['nor']}", flush=True)
    variants = {"kernel": {}, "maint": {"flags_host": FLAGS | 0x20}, "rbw": {"rbw": True}, "coki": {"coki": True}}
    for name, kw in variants.items():
        if name not in runs:
            continue
        r = run("kernel", a.host, a.guest, a.limit, kernel=kernel, **kw)
        res = summary(r)
        res["vs_direct"] = compare(direct, r)
        excl = [(MT_WIN, MT_TOP), (P1.BOOT_BUF, P1.BOOT_BUF + 0x300000), (0x47FFF000, 0x48000000)]
        res["ram_vs_direct"] = P1.ram_diff(direct["ram"], r["ram"],
                                           {quickboot.DDR: bytes([0xA5]) * quickboot.DDR_BYTES}, excl)
        res["divergent_values"] = values(res["ram_vs_direct"]["first_divergent"], direct["ram"], r["ram"])
        res["divergent_kinds"] = classify(direct["ram"], r["ram"], {quickboot.DDR: bytes([0xA5]) * quickboot.DDR_BYTES},
                                          excl, sorted(set(r["request_sps"])), VERS[int(r["base"], 16)])
        r.pop("ram")                             # (each run's RAM copy is 128 MiB: one at a time beside direct's)
        res["requests_n"], res["chip"] = len(r["requests"]), [(hex(o), n) for o, n in r["chip"]]
        res["checks"] = verdict(name, res, r["requests"], direct["requests"])
        if name == "rbw":
            mine = {a: v for a, v in r["rbw"].items() if MT_LOAD <= v[0] < MT_TOP}
            guest = {a: v for a, v in r["rbw"].items() if not MT_LOAD <= v[0] < MT_TOP}
            res["rbw_kernel_spans"], res["rbw_spans"], res["rbw_bytes"] = spans(mine), spans(guest)[:400], len(guest)
            res["checks"]["rbw positive control: the kernel's read of the unmarked flags word, 4 B"] = \
                sorted(mine) == list(range(FLAGS_VA, FLAGS_VA + 4))
            res["checks"]["rbw: no guest read of RAM nobody wrote"] = not guest
        res["pass"] = all(res["checks"].values())
        out[name] = res
        print(f"{name}: {json.dumps({k: res[k] for k in ('stop', 'state', 'vs_direct', 'nor', 'chip')}, default=str)}"
              , flush=True)
        print(f"{name}: {'PASS' if res['pass'] else 'FAIL'} {[c for c, ok in res['checks'].items() if not ok]}",
              flush=True)
    if "flagsA5" in runs:                        # stage 2's poison run left the flags argument itself 0xA5
        r = run("direct", a.host, a.guest, a.limit, flags_host=0xA5A5A5A5)
        out["flagsA5"] = {"stop": r["stop"], "checkpoints": r["checkpoints"], "vs_direct": compare(direct, r)}
        print(f"flagsA5: mmio_n at the end {r['checkpoints']['end']['mmio_n']:,}", flush=True)
    if "cokidirect" in runs:
        r = run("direct", a.guest, a.guest, a.limit, coki=True)
        out["cokidirect"] = {"stop": r["stop"], "nor": r["nor"][:40], "nor_n": len(r["nor"]), "watch": r["watch"],
                             "requests": r["requests"][:12], "jedec_reads": len(r["jedec"]), "pass": len(r["nor"]) > 0}
        print(f"cokidirect: nor writes {len(r['nor'])} {r['nor'][:6]}", flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
