"""KIT (link command 92) and PRESET STORE (93) on the emulator (csrc/kitcmd/kitcmd.c, app/design/kit-preset-commands.md):
a host's kit saves and loads (the project's pattern kits and the kit library) and preset saves, run by the UI pass through
stock's own routines, with the +Drive played by a sector store whose every write is logged.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot livectl uses. The requests go
to kc_rx / ps_rx as link.c calls them, the UI passes run as the unit's (kc_poll in wr_poll).

    state      STATE before the first UI pass: status 5 (ask again); after it: version 1, the project not saved (0xFF)
    lists      LIST of the library, the project's kits and a preset bank: what stock's directory and the live kits hold
    refusals   bad arguments (status 2); a second job while one is pending (status 6); the project not saved (1), a
               write-protected kit / preset (2), a used one without OVERWRITE (3), an empty source (6), the pattern
               changed (7), a MIDI track (9); the DN2 busy (a 72 preview) 10 s: dropped (10). None writes a sector
    menu       kc_menu_up finds a stock kit or preset menu on the screen's view list (the KIT MANAGER's vtable put in)
    library    SAVE to a free library slot: only that kit's sectors and stock's directory change; LIST shows it; LOAD of it
               into the active pattern gives the kit as saved; the notice box says so
    preset     SAVE of the active track's sound to a free preset slot, named: only that preset's sectors change; the name
               is in the stored preset and in LIST, the live sound's name unchanged
    project    (the project modelled as saved in slot 1: the slot getter answers 1, slot 1 ready) SAVE of the own kit:
               21 sectors at the pattern's place in the slot; SAVE AS another pattern: refused without OVERWRITE, with it
               the target's live kit is the own kit's; LOAD of that pattern's stored kit into the active one; RELOAD
    powercut   two kits saved to the library, then a third SAVE cut after k of its sectors (the +Drive holding only the first
               k, the directory as before): the two load as saved, the cut slot loads or refuses (5 / 6), nothing crashes
    wire2      (2026-12-20) LIST pages of 99 answered at once by the MIDI task: a whole kit bank, a whole preset bank and
               the project's kits in pages equal stock's directories (stock's own used / write-protected answers) and the
               live kits; a v1 page is the big page's first bytes; STATE v1 stays 53 bytes, v2 adds the serials; the
               serials stay put over UI passes and change after a library SAVE (kits), a preset SAVE (presets), a kit
               renamed (the project's), each only its own; instructions per LIST of 99 and per STATE counted, no stock
               code, no +Drive access and no lock inside them; none of our 92 / 93 code nor the serial shims in the audio
               interrupt

Usage (bench): python -u scripts/emu_kitcmd.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")
pages = importlib.import_module("dnfw.waverider.pages")
FRAMES, SCRATCH = L1.FRAMES, L1.SCRATCH
UI_TRACK = 0x42432A6C
BLK_READ, BLK_WRITE = 0x4012C87A, 0x4012CA60
APP, LIB, SEQ, CUR_PAT = 0x4018AC5A, 0x4018E0A8, 0x4018AD00, 0x400F6FC4
PROJ_SLOT, MACHINE = 0x4003EB8A, 0x4003134E
LKIT_WP, PRE_WP, LKIT_LOAD = 0x401311AC, 0x4012D05A, 0x4013151C
KDIR, PDIR = 77356, 3628
KIT_BYTES, KIT_STORED = 23921, 0x2A00
KIT_SECT0, PRE_SECT0 = 0x2000, 0x1000
VT_KITMGR = 0x401E6700
SAY = 0x4005628C                                        # stock's notice (never ours)
MUTEX_TAKE = 0x4018E83A                                 # the library's mutex (never taken by a LIST or STATE)
KIT_LIVE = 0x4210D08C                                   # KitActive's kit k at + 23,921 k (kitcmd.c KIT_LIVE)
PAGE_MAX = 99
STATE2_BYTES = 66
RP_BYTES = 2048                                         # the reply buffer here (link.c RP_MAX 1,992)
C_LO, C_HI = pages.C_LOAD, pages.C_LOAD + pages.C_SPAN  # our C chunk
WAIT = 15000
OWN, NO_BASE = 0xFFFF, 0xFF
NAMES = {0: "done", 1: "unsaved", 2: "write-protected", 3: "used", 4: "view", 5: "drive", 6: "empty", 7: "pattern",
         8: "busy", 9: "midi", 10: "dropped", 11: "one kit", 0xFF: "pending"}


class Checks:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.fails: list[str] = []
        self.info: dict = {}

    def expect(self, label: str, cond: bool, detail: str = "") -> None:
        self.rows.append({"label": label, "ok": bool(cond), "detail": detail})
        print(f"  {'ok  ' if cond else 'FAIL'} {label} {detail}", flush=True)
        if not cond:
            self.fails.append(f"{label} {detail}".strip())


class Host:
    """92 / 93 as link.c calls kc_rx / ps_rx, the UI passes, the +Drive's write log"""

    def __init__(self, r) -> None:
        self.r, self.c, self.lay = r, r.c, r.lay
        self.writes: list[tuple[int, int]] = []          # (sector, sectors), every BLK_WRITE in order
        self.reads: list[tuple[int, int]] = []
        self.callers: list[tuple[int, str]] = []          # (sector, the return address)
        self.data: list[tuple[int, bytes]] = []           # (sector, its 512 bytes), in write order
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K

        def blk(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            sector, n, buf = struct.unpack(">3I", bytes(uc_.mem_read(sp + 4, 12)))
            k = -(-n // 512)
            if address == BLK_WRITE:
                self.callers.append((sector, uc_.mem_read(sp, 4).hex()))
                self.writes.append((sector, k))
                raw = bytes(uc_.mem_read(buf, n)).ljust(512 * k, b"\0")
                self.data += [(sector + j, raw[512 * j:512 * j + 512]) for j in range(k)]
            else:
                self.reads.append((sector, k))
        for va in (BLK_READ, BLK_WRITE):
            r.uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
        self.preview = False                              # pt_track answers track 0 (a 72 preview pending) while set

        def on_pt(uc_, address, size, user):
            if self.preview:
                sp = uc_.reg_read(K.UC_M68K_REG_A7)
                uc_.reg_write(K.UC_M68K_REG_D0, 0)
                uc_.reg_write(K.UC_M68K_REG_PC, struct.unpack(">I", bytes(uc_.mem_read(sp, 4)))[0])
                uc_.reg_write(K.UC_M68K_REG_A7, sp + 4)
        pt = r.lay["pt_track"]
        r.uc.hook_add(UC_HOOK_CODE, on_pt, begin=pt, end=pt)
        self.slot = None                                  # the project slot getter answers this while set

        def on_slot(uc_, address, size, user):
            if self.slot is not None:
                sp = uc_.reg_read(K.UC_M68K_REG_A7)
                uc_.reg_write(K.UC_M68K_REG_D0, self.slot)
                uc_.reg_write(K.UC_M68K_REG_PC, struct.unpack(">I", bytes(uc_.mem_read(sp, 4)))[0])
                uc_.reg_write(K.UC_M68K_REG_A7, sp + 4)
        r.uc.hook_add(UC_HOOK_CODE, on_slot, begin=PROJ_SLOT, end=PROJ_SLOT)
        self.notices: list[bytes] = []                    # our notice box's texts (lc_msg_local)
        self.says = 0                                     # stock's SAY (never for a host's job)

        def on_msg(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            t = struct.unpack(">I", bytes(uc_.mem_read(sp + 4, 4)))[0]
            self.notices.append(bytes(uc_.mem_read(t, 24)).split(b"\0")[0])

        def on_say(uc_, address, size, user):
            self.says += 1
        r.uc.hook_add(UC_HOOK_CODE, on_msg, begin=r.lay["lc_msg_local"], end=r.lay["lc_msg_local"])
        r.uc.hook_add(UC_HOOK_CODE, on_say, begin=SAY, end=SAY)
        self.app = self.f(APP)
        self.lib = self.f(LIB)

    def f(self, fn: int, *args: int) -> int:
        return self.c.call(fn, *args)[0] & 0xFFFFFFFF

    def rx(self, cmd: int, op: int, args: bytes = b"", raw: bytes | None = None) -> tuple[int, bytes]:
        c = self.c
        rq = raw if raw is not None else bytes([0x12, 0x34, cmd, op]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(RP_BYTES))
        fn = self.lay["kc_rx" if cmd == 92 else "ps_rx"]
        n, _pc = c.call(fn, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, n & 0xFFFF)
        return out[3], bytes(out[4:])

    def passes(self, n: int = 6) -> None:
        self.c.periods(n)

    def asked(self, cmd: int, op: int, args: bytes = b"") -> tuple[int, bytes]:
        st, d = self.rx(cmd, op, args)
        for _ in range(6):
            if st != 5:
                break
            self.passes()
            st, d = self.rx(cmd, op, args)
        return st, d

    def state(self, cmd: int) -> dict:
        st, d = self.asked(cmd, 0)
        if st != 0 or len(d) != 53:
            return {"status": st, "len": len(d), "results": []}
        res = [d[21 + 8 * k:29 + 8 * k] for k in range(4)]
        return {"status": st, "ver": d[0], "slot": d[2], "flags": d[3], "index": d[4], "name": d[5:21].split(b"\0")[0],
                "results": [(e[0], e[6], e[7]) for e in res]}

    def outcome(self, cmd: int, ticket: int, passes: int = 40) -> tuple[int, int]:
        for _ in range(passes):
            self.passes(2)
            for tk, out, code in self.state(cmd)["results"]:
                if tk == ticket:
                    return out, code
        return -1, -1

    def job(self, cmd: int, op: int, args: bytes) -> tuple[int, int, int, list]:
        """-> (status, outcome, code, the writes it made)"""
        w0 = len(self.writes)
        st, d = self.rx(cmd, op, args)
        if st != 0 or len(d) != 3:
            return st, -1, -1, []
        out, code = self.outcome(cmd, d[2])
        return st, out, code, self.writes[w0:]

    def state2(self, cmd: int) -> dict:
        """STATE asked with version 2: -> {status, ver, len, serials (presets, library kits, project kits), page}"""
        st, d = self.asked(cmd, 0, bytes([2]))
        if st != 0 or len(d) != STATE2_BYTES:
            return {"status": st, "len": len(d)}
        return {"status": st, "ver": d[0], "len": len(d), "serials": struct.unpack(">3I", d[53:65]), "page": d[65]}

    def lst(self, cmd: int, where: int, first: int, count: int) -> tuple[int, list]:
        st, d = self.asked(cmd, 1, bytes([where, first >> 8, first & 0xFF, count]))
        size = 19 if cmd == 92 else 20
        if st != 0:
            return st, []
        return st, [d[6 + size * k:6 + size * (k + 1)] for k in range(d[5])]

    def model(self) -> int:
        return self.app + 244

    def kit_of(self, k: int) -> int:
        m = self.model()
        vt = self.c.long(m)
        return self.f(self.c.long(vt + 48), m, k)

    def pattern(self) -> int:
        return self.f(CUR_PAT, self.f(SEQ))

    def kname(self, i: int) -> bytes:
        return self.c.read(self.lib + KDIR + 32 * i + 8, 16).split(b"\0")[0]

    def kused(self, i: int) -> int:
        return self.c.read(self.lib + KDIR + 32 * i, 1)[0]

    def pused(self, i: int) -> int:
        return self.c.read(self.lib + PDIR + 36 * i, 1)[0]


def name16(s: bytes) -> bytes:
    return s.ljust(16, b"\0")


def kit_save(where: int, target: int, flags: int = 0, base: int = NO_BASE, name: bytes = b"") -> bytes:
    return bytes([where, target >> 8, target & 0xFF, flags, base]) + name16(name)


def kit_load(where: int, source: int, base: int = NO_BASE) -> bytes:
    return bytes([where, source >> 8, source & 0xFF, base])


def pre_save(track: int, bank: int, slot: int, flags: int = 0, name: bytes = b"") -> bytes:
    return bytes([track, bank, slot >> 8, slot & 0xFF, flags]) + name16(name)


def run_state_lists(h: Host, k: Checks) -> None:
    st, _d = h.rx(92, 0)
    k.expect("STATE before the first UI pass: ask again (5)", st == 5, f"status {st}")
    s = h.state(92)
    k.expect("STATE: version 1, the project not saved (0xFF), the active pattern and kit name",
             s.get("ver") == 1 and s.get("slot") == 0xFF and s.get("index") == h.pattern()
             and s.get("name") == h.c.read(h.kit_of(h.pattern()), 16).split(b"\0")[0], f"{s}")
    st, ents = h.lst(92, 1, 0, 7)
    ok = st == 0 and len(ents) == 7 and all(
        (e[0] << 8 | e[1]) == i and (e[2] & 1) == (1 if h.kused(i) else 0) and e[3:19].split(b"\0")[0] == h.kname(i)
        for i, e in enumerate(ents))
    k.expect("LIST library 0..6: stock's directory (used, names)", ok, f"status {st}, {[e[3:19].split(bytes(1))[0] for e in ents]}")
    st, ents = h.lst(92, 0, 0, 7)
    ok = st == 0 and len(ents) == 7 and all(e[3:19].split(b"\0")[0] == h.c.read(h.kit_of(i), 16).split(b"\0")[0]
                                            for i, e in enumerate(ents))
    k.expect("LIST project 0..6: the live kits' names, the active one marked", ok and ents[0][2] & 2 == 2,
             f"status {st}, {[(e[2], e[3:19].split(bytes(1))[0]) for e in ents]}")
    st, ents = h.lst(93, 0, 1, 7)
    ok = st == 0 and len(ents) == 7 and all(
        e[4:20].split(b"\0")[0] == h.c.read(h.lib + PDIR + 36 * i + 8, 16).split(b"\0")[0] for i, e in enumerate(ents))
    k.expect("LIST presets A:001..007: stock's directory (names, machines)", ok,
             f"status {st}, {[(e[3], e[4:20].split(bytes(1))[0]) for e in ents]}")
    for cmd, args in ((92, bytes([1, 0, 0, PAGE_MAX + 1])), (92, bytes([2, 0, 0, 1])), (92, bytes([1, 4, 0, 1])), (93, bytes([0, 0, 0, 1])),
                      (93, bytes([8, 0, 1, 1]))):
        st, _d = h.rx(cmd, 1, args)
        k.expect(f"LIST {cmd} {args.hex()}: bad arguments (2)", st == 2, f"status {st}")


def free_index(h: Host, n: int, used, wp: int, skip: tuple = ()) -> int:
    for i in range(n - 1, -1, -1):
        if i not in skip and not used(i) and not h.f(wp, h.lib, i) & 0xFF:
            return i
    return -1


def run_refusals(h: Host, k: Checks) -> dict:
    w0 = len(h.writes)
    bad = [(92, 2, kit_save(2, 0)), (92, 2, kit_save(0, 128)), (92, 2, kit_save(1, 1024)), (92, 2, kit_save(0, 0, base=200)),
           (92, 3, kit_load(1, 1024)), (92, 4, b""), (93, 2, pre_save(16, 0, 1)), (93, 2, pre_save(0, 8, 1)),
           (93, 2, pre_save(0, 0, 0)), (93, 2, pre_save(0, 0, 257)), (93, 3, b"")]
    for cmd, op, args in bad:
        st, _d = h.rx(cmd, op, args)
        k.expect(f"{cmd} op {op} {args[:5].hex()}: bad arguments (2)", st == 2, f"status {st}")
    st, _d = h.rx(92, 2, raw=bytes([0x12, 0x34, 92, 2]) + kit_save(1, 5)[:-1])
    k.expect("SAVE one byte short: bad arguments (2)", st == 2, f"status {st}")
    st, out, code, w = h.job(92, 2, kit_save(0, OWN))
    k.expect("project SAVE, the project not saved: outcome 1, no write", (st, out, w) == (0, 1, []), f"{st} {out} {code} {w}")
    wp_used = next((i for i in range(1024) if h.kused(i) and h.f(LKIT_WP, h.lib, i) & 0xFF), -1)
    used_free = next((i for i in range(1024) if h.kused(i) and not h.f(LKIT_WP, h.lib, i) & 0xFF), -1)
    fr = free_index(h, 1024, h.kused, LKIT_WP)
    pfr = free_index(h, 2048, h.pused, PRE_WP)
    pused = next((i for i in range(2048) if h.pused(i) and not h.f(PRE_WP, h.lib, i) & 0xFF), -1)
    pwp = next((i for i in range(2048) if h.f(PRE_WP, h.lib, i) & 0xFF), -1)
    k.info["indexes"] = {"kit_wp_used": wp_used, "kit_used_free": used_free, "kit_free": fr, "preset_free": pfr,
                         "preset_used": pused, "preset_wp": pwp}
    print("  indexes", k.info["indexes"], flush=True)
    if wp_used >= 0:
        st, out, code, w = h.job(92, 2, kit_save(1, wp_used, 1))
        k.expect("library SAVE to a write-protected kit (OVERWRITE): outcome 2, no write", (out, w) == (2, []), f"{out} {w}")
    if used_free >= 0:
        st, out, code, w = h.job(92, 2, kit_save(1, used_free))
        k.expect("library SAVE to a used kit without OVERWRITE: outcome 3, no write", (out, w) == (3, []), f"{out} {w}")
    st, out, code, w = h.job(92, 3, kit_load(1, fr))
    k.expect("library LOAD of an empty kit: outcome 6, no write", (out, w) == (6, []), f"{out} {w}")
    st, out, code, w = h.job(92, 3, kit_load(1, max(used_free, 0), base=(h.pattern() + 1) % 128))
    k.expect("LOAD with another base pattern: outcome 7, no write", (out, w) == (7, []), f"{out} {w}")
    if pused >= 0:
        st, out, code, w = h.job(93, 2, pre_save(0xFF, pused // 256, pused % 256 + 1))
        k.expect("preset SAVE to a used preset without OVERWRITE: outcome 3, no write", (out, w) == (3, []), f"{out} {w}")
    if pwp >= 0:
        st, out, code, w = h.job(93, 2, pre_save(0xFF, pwp // 256, pwp % 256 + 1, 1))
        k.expect("preset SAVE to a write-protected preset: outcome 2, no write", (out, w) == (2, []), f"{out} {w}")
    midi = next((t for t in range(16) if h.f(MACHINE, h.model(), t) == 4), -1)
    k.info["midi_track"] = midi
    if midi >= 0:
        st, out, code, w = h.job(93, 2, pre_save(midi, pfr // 256, pfr % 256 + 1, 1))
        k.expect("preset SAVE of a MIDI track: outcome 9, no write", (out, w) == (9, []), f"{out} {w}")
    # busy (a 72 preview pending): the job waits, a second one is refused with the first's ticket, 10 s on it is dropped
    h.preview = True
    st, d = h.rx(92, 2, kit_save(1, fr, 1, name=b"NEVER"))
    t1 = d[2] if st == 0 and len(d) == 3 else -1
    h.passes(6)
    st2, d2 = h.rx(93, 2, pre_save(0xFF, 0, 1, 1))
    k.expect("a second job while one waits: not now (6), the first's ticket", st2 == 6 and d2[:1] == bytes([t1]),
             f"status {st2} {d2.hex()} ticket {t1}")
    waits = h.c.long(h.lay["kc_waits"])
    wait0 = h.c.long(h.lay["kc_wait"])
    h.c.poke(h.lay["kc_wait"], struct.pack(">I", 30))           # 10 s shortened to 30 frames (the clock left alone)
    out, code = h.outcome(92, t1)
    h.c.poke(h.lay["kc_wait"], struct.pack(">I", wait0))
    h.preview = False
    k.expect("the DN2 busy (a 72 preview pending) 10 s: dropped (10, held by 8), waited, no write",
             (out, code) == (10, 8) and waits > 0 and len(h.writes) == w0 and wait0 == WAIT, f"{out} {code} waits {waits} writes {h.writes[w0:]}")
    k.expect("no refusal wrote a sector", len(h.writes) == w0, f"{h.writes[w0:]} from {h.callers[w0:]}")
    return k.info["indexes"]


def run_menu(h: Host, k: Checks) -> None:
    c, so = h.c, h.lay["wr_screen_obj"]
    s = c.long(so)
    nd = c.long(s + 28)
    v = c.long(nd + 8)
    vt0 = c.long(v)
    before = h.f(h.lay["kc_menu_up"])
    c.poke(v, struct.pack(">I", VT_KITMGR))
    during = h.f(h.lay["kc_menu_up"])
    c.poke(v, struct.pack(">I", vt0))
    k.expect("kc_menu_up: none on the idle page, the KIT MANAGER's view found", (before, during) == (0, 1),
             f"{before} {during} (view {v:#x} vtable {vt0:#x})")


def sectors(w: list) -> list[int]:
    return sorted({s + j for s, n in w for j in range(n)})


def run_library(h: Host, k: Checks, fr: int) -> None:
    c, pat = h.c, h.pattern()
    lo, hi = KIT_SECT0 + 64 * fr, KIT_SECT0 + 64 * fr + 64
    n0 = len(h.notices)
    st, out, code, w = h.job(92, 2, kit_save(1, fr, name=b"KC TEST"))
    k.expect("the notice box: KIT SAVED H:128", h.notices[n0:] == [b"KIT SAVED H:128"], f"{h.notices[n0:]}")
    secs = sectors(w)
    inside = [x for x in secs if lo <= x < hi]
    outside = [x for x in secs if not lo <= x < hi]
    k.info["library_save"] = {"writes": w, "inside": len(inside), "outside": outside}
    k.expect("library SAVE to a free kit: done, its own sectors written", st == 0 and out == 0 and inside, f"{out} {code} {w}")
    k.expect("library SAVE: no sector of another kit or preset written", all(not (0x1000 <= x < 0x12000) for x in outside),
             f"outside the kit: {[hex(x) for x in outside]}")
    st, ents = h.lst(92, 1, fr, 1)
    k.expect("LIST: the kit used, named KC TEST", st == 0 and ents and ents[0][2] & 1 and ents[0][3:10] == b"KC TEST",
             f"{st} {[e.hex() for e in ents]}")
    live = c.read(h.kit_of(pat), KIT_BYTES)
    k.expect("the pattern's live kit is named KC TEST (stock's SAVE KIT names it)", live[:7] == b"KC TEST", f"{live[:16]}")
    c.poke(h.kit_of(pat), name16(b"CHANGED"))
    st, out, code, w = h.job(92, 3, kit_load(1, fr, base=pat))
    after = c.read(h.kit_of(pat), KIT_BYTES)
    diff = [i for i in range(KIT_BYTES) if after[i] != live[i]]
    k.info["library_load_diff"] = diff[:20]
    k.expect("library LOAD into the active pattern: done, no write, the kit as saved", out == 0 and w == [] and after[:7] == b"KC TEST",
             f"{out} {code} {w}; {len(diff)} bytes differ from the saved live kit (first {diff[:8]})")


def run_preset(h: Host, k: Checks, pfr: int) -> None:
    c = h.c
    t = c.read(UI_TRACK, 1)[0] & 15
    bank, slot = pfr // 256, pfr % 256 + 1
    lo, hi = PRE_SECT0 + 2 * pfr, PRE_SECT0 + 2 * pfr + 2
    m = h.model() + 0x6C + 960 * t
    snd = h.f(c.long(c.long(m) + 40), m)
    name0 = c.read(snd + 4, 16)
    n0 = len(h.notices)
    st, out, code, w = h.job(93, 2, pre_save(0xFF, bank, slot, name=b"KC PRESET"))
    want = b"PRESET SAVED " + bytes([65 + bank]) + b":%03d" % slot
    k.expect(f"the notice box: {want.decode()}", h.notices[n0:] == [want], f"{h.notices[n0:]}")
    secs = sectors(w)
    outside = [x for x in secs if not lo <= x < hi]
    k.info["preset_save"] = {"writes": w, "outside": outside}
    k.expect("preset SAVE of the active track to a free slot: done, its sectors written",
             out == 0 and any(lo <= x < hi for x in secs), f"{out} {code} {w}")
    k.expect("preset SAVE: no sector of another preset or kit written", all(not (0x1000 <= x < 0x12000) for x in outside),
             f"{[hex(x) for x in outside]}")
    stored = b"".join(d for s, d in h.data if lo <= s < hi)
    k.expect("the stored preset carries the name", b"KC PRESET" in stored[:64], f"{stored[:32].hex()}")
    st, ents = h.lst(93, bank, slot, 1)
    k.expect("LIST: the preset used, named KC PRESET", st == 0 and ents and ents[0][2] & 1 and ents[0][4:13] == b"KC PRESET",
             f"{st} {[e.hex() for e in ents]}")
    k.expect("the live sound's name is unchanged", c.read(snd + 4, 16) == name0, f"{c.read(snd + 4, 16)} vs {name0}")


def model_saved_project(h: Host, slot: int = 1) -> None:
    """the project as saved in SLOT: the slot getter answers it, the slot's entry present and ready, its tag the project's"""
    c = h.c
    h.slot = slot
    e = h.lib + 28 * slot
    tag = h.f(0x4003E35C, h.app)
    c.poke(e + 16, b"\x01")
    c.poke(e + 20, struct.pack(">I", 5))
    c.poke(e + 40, struct.pack(">I", tag))                   # 0x4012da3e: the slot's tag at + 40


def run_project(h: Host, k: Checks) -> None:
    c = h.c
    model_saved_project(h)
    h.passes(4)
    s = h.state(92)
    k.expect("STATE: the modelled project slot 1, saved", s.get("slot") == 1 and s.get("flags", 0) & 1, f"{s}")
    pat = h.pattern()
    d0 = len(h.data)
    st, out, code, w = h.job(92, 2, kit_save(0, OWN, base=pat))
    own_img = b"".join(d for _s, d in h.data[d0:])
    secs = sectors(w)
    k.info["project_save"] = {"writes": w}
    k.expect("project SAVE of the own kit: done, 21 sectors in one run", out == 0 and len(secs) == 21
             and secs[-1] - secs[0] == 20, f"{out} {code} {w}")
    first_own = secs[0] if secs else -1
    tgt = (pat + 5) % 128
    st, out, code, w = h.job(92, 2, kit_save(0, tgt, base=pat))
    k.expect("project SAVE AS another pattern without OVERWRITE: outcome 3, no write", (out, w) == (3, []), f"{out} {w}")
    own = c.read(h.kit_of(pat), KIT_BYTES)
    d0 = len(h.data)
    st, out, code, w = h.job(92, 2, kit_save(0, tgt, 1, base=pat))
    tgt_img = b"".join(d for _s, d in h.data[d0:])
    secs = sectors(w)
    step = (secs[0] - first_own) if secs else None
    tk = c.read(h.kit_of(tgt), KIT_BYTES)
    dif = [(i, own[i], tk[i]) for i in range(KIT_BYTES) if tk[i] != own[i]]
    k.info["save_as_diff"] = dif[:24]
    print("  save-as differing bytes", len(dif), dif[:24], flush=True)
    k.expect("project SAVE AS with OVERWRITE: done, 21 sectors at the target's place (21 a pattern), stored as the own kit",
             out == 0 and len(secs) == 21 and step == 21 * (tgt - pat) and tgt_img == own_img and len(own_img) == 21 * 512,
             f"{out} {code} {w}; sector step from the own kit {step} for {tgt - pat} patterns; images equal {tgt_img == own_img}")
    k.expect("SAVE AS: the target's live kit is the own kit's (its name; the derived words stock's notice refills differ)",
             tk[:16] == own[:16], f"{len(dif)} bytes differ, first {dif[:6]}")
    c.poke(h.kit_of(pat), name16(b"CHANGED"))
    st, out, code, w = h.job(92, 3, kit_load(0, tgt, base=pat))
    after = c.read(h.kit_of(pat), KIT_BYTES)
    diff = sum(1 for i in range(KIT_BYTES) if after[i] != own[i])
    k.expect("project LOAD of that pattern's stored kit into the active pattern: done, no write, the name back",
             out == 0 and w == [] and after[:16] == own[:16], f"{out} {code}; {diff} bytes differ from the saved kit")
    c.poke(h.kit_of(pat), name16(b"CHANGED"))
    st, out, code, w = h.job(92, 3, kit_load(0, OWN, base=pat))
    k.expect("project RELOAD of the own kit: done, no write, the name back", out == 0 and w == [] and
             c.read(h.kit_of(pat), 16) == own[:16], f"{out} {code} {c.read(h.kit_of(pat), 16)}")


def run_powercut(h: Host, k: Checks) -> None:
    c, drive = h.c, h.c.drive
    others = []
    for nm in (b"KC ONE", b"KC TWO"):                    # two kits on the drive first (the snapshot's are in RAM only)
        i = free_index(h, 1024, h.kused, LKIT_WP)
        st, out, code, w = h.job(92, 2, kit_save(1, i, name=nm))
        if out == 0:
            others.append(i)
    fr = free_index(h, 1024, h.kused, LKIT_WP)
    before = dict(drive)
    used_before = c.read(h.lib + KDIR, 32 * 1024)
    d0 = len(h.data)
    st, out, code, w = h.job(92, 2, kit_save(1, fr, name=b"KC CUT"))
    order = h.data[d0:]
    n = len(order)
    after = dict(drive)
    cuts = sorted({1, n // 2, n - 1}) if n > 2 else [1]
    ok, rows = True, []
    for cut in cuts:
        drive.clear()
        drive.update(before)
        for s, d in order[:cut]:
            drive[s] = d
        c.poke(h.lib + KDIR, used_before)                    # the directory in RAM as before (a power cut: rebuilt at boot)
        res = []
        for i in others:
            st2, out2, code2, w2 = h.job(92, 3, kit_load(1, i))
            res.append(out2)
        st3, out3, code3, w3 = h.job(92, 3, kit_load(1, fr))
        rows.append((cut, res, out3))
        ok = ok and len(res) == 2 and all(r == 0 for r in res) and out3 in (0, 5, 6) and not w3
    drive.clear()
    drive.update(after)
    k.info["powercut"] = {"sectors": n, "rows": rows}
    k.expect("power cut after k of the save's sectors: the other kits load, the cut one loads or refuses, no crash",
             out == 0 and ok, f"save {out}, {n} sectors; (cut, other kits' outcomes, cut kit's) {rows}")


def watch_isr(h: Host) -> dict:
    """our 92 / 93 entries and the serial shims, each run noted with whether the audio interrupt was running"""
    from unicorn import UC_HOOK_CODE
    import emu_coupled as EC
    st = {"in": False, "entries": 0, "inside": [], "shims": 0}
    plain = h.c.call

    def call(fn, *args, **kw):                              # the period runs the audio interrupt as call(ISR, until=its rte)
        if fn != EC.ISR:
            return plain(fn, *args, **kw)
        st["in"] = True
        st["entries"] += 1
        try:
            return plain(fn, *args, **kw)
        finally:
            st["in"] = False
    h.c.call = call
    shims = {h.lay["kc_kdir_hook"], h.lay["kc_pdir_hook"]}
    for name in ("kc_rx", "ps_rx", "kc_poll", "kc_kdir_hook", "kc_pdir_hook"):
        va = h.lay[name]

        def ours(uc_, address, size, user, name=name):
            if address in shims:
                st["shims"] += 1
            if st["in"]:
                st["inside"].append(name)
        h.r.uc.hook_add(UC_HOOK_CODE, ours, begin=va, end=va)
    h.r.uc.ctl_flush_tb()                                   # blocks translated before the hooks would run unhooked
    return st


def entry_ok(e: bytes, i: int, used: int, wp: int, name: bytes) -> bool:
    return (e[0] << 8 | e[1]) == i and (e[2] & 1) == (used & 1) and (e[2] >> 2 & 1) == (wp & 1) \
        and e[3:19] == name


def pages(h: Host, cmd: int, where: int, first: int, total: int) -> tuple[list, list]:
    """LIST in pages of PAGE_MAX from FIRST, TOTAL entries -> (statuses, entries)"""
    sts, ents = [], []
    while len(ents) < total:
        n = min(PAGE_MAX, total - len(ents))
        st, e = h.lst(cmd, where, first + len(ents), n)
        sts.append(st)
        if st != 0 or not e:
            break
        ents += e
    return sts, ents


class Counted:
    """every instruction of one call: ours (the C chunk), anything else, the +Drive and the library's mutex"""

    def __init__(self, h: Host) -> None:
        self.h, self.ours, self.other, self.mutex = h, 0, {}, 0

    def run(self, fn):
        from unicorn import UC_HOOK_CODE
        import emu_coupled as EC

        def on(uc_, address, size, user):
            if C_LO <= address < C_HI:
                self.ours += 1
            elif address != EC.SENTINEL:
                self.other[address] = self.other.get(address, 0) + 1
            if address == MUTEX_TAKE:
                self.mutex += 1
        w0, r0 = len(self.h.writes), len(self.h.reads)
        hk = self.h.r.uc.hook_add(UC_HOOK_CODE, on)
        self.h.r.uc.ctl_flush_tb()                          # blocks translated before the hook would run unhooked
        try:
            out = fn()
        finally:
            self.h.r.uc.hook_del(hk)
        self.drive = (len(self.h.writes) - w0) + (len(self.h.reads) - r0)
        return out

    def clean(self) -> bool:
        return not self.other and not self.mutex and not self.drive


def run_wire2(h: Host, k: Checks) -> None:
    c = h.c
    bad = [b for b in range(129) if h.kit_of(b) != KIT_LIVE + KIT_BYTES * b]
    k.expect("KitActive's live kits at 0x4210d08c + 23,921 k (the model's vtable + 48), k = 0..128", not bad, f"differ: {bad[:6]}")
    s1 = h.state(92)
    st, d1 = h.rx(92, 0)
    k.expect("STATE v1 (the op alone): 53 bytes, version 1", st == 0 and len(d1) == 53 and d1[0] == 1, f"status {st}, {len(d1)} B")
    s2 = h.state2(92)
    s3 = h.state2(93)
    k.expect("STATE v2 (92 and 93): 66 bytes, version 2, page max 99, the same serials",
             s2.get("ver") == 2 and s3.get("ver") == 2 and s2.get("page") == PAGE_MAX and s2.get("serials") == s3.get("serials"),
             f"{s2} {s3}")
    st, d = h.rx(92, 0, bytes([2]))
    k.expect("STATE v2: the v1 bytes first", st == 0 and d[1:53] == d1[1:53], f"status {st}")
    for cmd, args in ((92, bytes([1, 0, 0, PAGE_MAX + 1])), (93, bytes([0, 0, 1, PAGE_MAX + 1]))):
        st, _d = h.rx(cmd, 1, args)
        k.expect(f"LIST {cmd} count {PAGE_MAX + 1}: bad arguments (2)", st == 2, f"status {st}")
    # a big page at once (no ask again), the v1 page its first bytes
    st, big = h.rx(92, 1, bytes([1, 0, 0, PAGE_MAX]))
    st7, small = h.rx(92, 1, bytes([1, 0, 0, 7]))
    k.expect("LIST library 99 answered at once; a v1 page of 7 is its first bytes", st == 0 and st7 == 0
             and big[5] == PAGE_MAX and len(big) == 6 + 19 * PAGE_MAX and small[5] == 7 and small[6:] == big[6:6 + 7 * 19],
             f"status {st} / {st7}, {len(big)} B, n {big[5] if len(big) > 5 else None}")
    # whole banks against stock's own answers
    for bank in (0, 7):
        sts, ents = pages(h, 92, 1, 128 * bank, 128)
        ok = len(ents) == 128 and all(entry_ok(e, 128 * bank + j, h.kused(128 * bank + j), h.f(LKIT_WP, h.lib, 128 * bank + j),
                                               c.read(h.lib + KDIR + 32 * (128 * bank + j) + 8, 16)) for j, e in enumerate(ents))
        k.expect(f"kit bank {'AH'[bank // 7]} (128) in {len(sts)} pages = stock's directory, used and write-protected",
                 ok and len(sts) == 2, f"statuses {sts}, {len(ents)} entries")
    for bank in (0, 7):
        sts, ents = pages(h, 93, bank, 1, 256)
        ok = len(ents) == 256
        for j, e in enumerate(ents):
            i = 256 * bank + j
            de = c.read(h.lib + PDIR + 36 * i, 36)
            ok = ok and (e[0] << 8 | e[1]) == j + 1 and (e[2] & 1) == (de[0] & 1) \
                and (e[2] >> 2 & 1) == (h.f(PRE_WP, h.lib, i) & 1) and e[3] == de[32] and e[4:20] == de[8:24]
        k.expect(f"preset bank {'AH'[bank // 7]} (256) in {len(sts)} pages = stock's directory, machines, used, write-protected",
                 ok and len(sts) == 3, f"statuses {sts}, {len(ents)} entries")
    at, tagged, sts = 1, [], []                             # 2026-12-25: with the tags
    while at <= 256 and len(sts) < 8:
        st, d = h.rx(93, 1, bytes([0, at >> 8, at & 255, PAGE_MAX, 2]))
        sts.append((st, d[0], d[5], len(d)))
        tagged += [d[6 + 24 * j:30 + 24 * j] for j in range(d[5])]
        at += d[5] or 256
    want = [c.read(h.lib + PDIR + 36 * i, 36) for i in range(256)]
    k.expect(f"preset bank A with tags in {len(sts)} pages: names, machines and tags of stock's directory",
             len(sts) == 4 and all(s[0] == 0 and s[1] == 2 and s[3] <= 1988 for s in sts) and len(tagged) == 256
             and all(e[3] == w[32] and e[4:20] == w[8:24] and e[20:24] == w[24:28] for e, w in zip(tagged, want, strict=True)), f"{sts}")
    k.info["presets_with_tags"] = sum(any(e[20:24]) for e in tagged)
    sts, ents = pages(h, 92, 0, 0, 128)
    pat = h.pattern()
    ok = len(ents) == 128 and all((e[0] << 8 | e[1]) == j and e[3:19] == c.read(h.kit_of(j), 16)
                                  and (e[2] & 2) == (2 if j == pat else 0) for j, e in enumerate(ents))
    k.expect("the project's 128 kits in 2 pages = the live kits' names, the active pattern's marked", ok and len(sts) == 2,
             f"statuses {sts}, {len(ents)} entries")
    # the cost, measured: every instruction of one request
    cost = {}
    for label, fn in (("list_kits_99", lambda: h.rx(92, 1, bytes([1, 0, 0, PAGE_MAX]))),
                      ("list_presets_99", lambda: h.rx(93, 1, bytes([0, 0, 1, PAGE_MAX]))),
                      ("list_project_99", lambda: h.rx(92, 1, bytes([0, 0, 0, PAGE_MAX]))),
                      ("state_v1", lambda: h.rx(92, 0)),
                      ("state_v2", lambda: h.rx(92, 0, bytes([2])))):
        h.passes(2)                                         # a fresh snapshot for STATE and the project's page
        m = Counted(h)
        st, d = m.run(fn)
        cost[label] = {"status": st, "bytes": len(d) + 4, "instructions": m.ours, "stock": sum(m.other.values()),
                       "mutex": m.mutex, "drive": m.drive}
        k.expect(f"{label}: answered (0) in our code alone ({m.ours} instructions): no stock code, no +Drive, no lock",
                 st == 0 and m.clean(), f"{cost[label]}; stock addresses {sorted(hex(a) for a in m.other)[:6]}")
    k.info["wire2_cost"] = cost
    print("  wire 2 cost", cost, flush=True)


def serial_steady(h: Host, k: Checks, label: str) -> tuple:
    a = h.state2(92).get("serials")
    h.passes(30)
    b = h.state2(93).get("serials")
    k.expect(f"serials steady over 30 UI passes ({label})", a is not None and a == b, f"{a} {b}")
    return b


def serial_changed(k: Checks, label: str, before: tuple, after: tuple, which: tuple) -> None:
    names = ("presets", "library kits", "project kits")
    moved = tuple(n for n, x, y in zip(names, before or (), after or ()) if x != y)
    k.expect(f"after {label}: only the {' and '.join(which)} serial changed", moved == which, f"changed {moved}: {before} -> {after}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    h, k = Host(r), Checks()
    run_state_lists(h, k)
    idx = run_refusals(h, k)
    run_menu(h, k)
    isr = watch_isr(h)
    run_wire2(h, k)
    s0 = serial_steady(h, k, "before the saves")
    if idx["kit_free"] >= 0:
        run_library(h, k, idx["kit_free"])
        s1 = h.state2(92).get("serials")
        serial_changed(k, "a library kit SAVE (it names the pattern's live kit too, as stock's SAVE KIT)", s0, s1,
                       ("library kits", "project kits"))
        s0 = serial_steady(h, k, "after the library SAVE")
    else:
        k.expect("a free library kit to save into", False, "none in the snapshot")
    if idx["preset_free"] >= 0:
        run_preset(h, k, idx["preset_free"])
        s1 = h.state2(93).get("serials")
        serial_changed(k, "a preset SAVE (named; the live sound keeps its name)", s0, s1, ("presets",))
        s0 = serial_steady(h, k, "after the preset SAVE")
    else:
        k.expect("a free preset to save into", False, "none in the snapshot")
    pat = h.pattern()
    keep = h.c.read(h.kit_of(pat), 16)
    h.c.poke(h.kit_of(pat), name16(b"KC RENAMED"))
    s1 = h.state2(92).get("serials")
    serial_changed(k, "the active kit renamed", s0, s1, ("project kits",))
    h.c.poke(h.kit_of(pat), keep)
    run_powercut(h, k)
    run_project(h, k)
    k.expect("never in the audio interrupt: kc_rx, ps_rx, kc_poll, the two serial shims",
             isr["entries"] > 0 and not isr["inside"] and isr["shims"] > 0,
             f"audio interrupts {isr['entries']}, our entries inside one {isr['inside'][:6]}, shim runs {isr['shims']}")
    k.info["isr_watch"] = {"entries": isr["entries"], "shims": isr["shims"]}
    k.expect("stock's SAY never shown; every job's notice through our box", h.says == 0 and len(h.notices) >= h.c.long(h.lay["kc_done"]),
             f"SAY {h.says}, notices {len(h.notices)}: {h.notices[-6:]}")
    counters = {n: h.c.long(h.lay[n]) for n in ("kc_reqs", "kc_jobs", "kc_done", "kc_refused", "kc_waits", "kc_lists")}
    print("counters", counters)
    print("info", json.dumps(k.info, default=str)[:3000])
    rep = {"rows": k.rows, "fails": k.fails, "counters": counters, "info": k.info}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    for f in k.fails:
        print("FAIL", f)
    print("PASS" if not k.fails else "FAIL")
    return 1 if k.fails else 0


if __name__ == "__main__":
    sys.exit(main())
