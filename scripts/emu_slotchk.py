"""2026-11-26, Multitone's shared data rule on a slot project, and the two new erases, under digikit's ColdFire
emulator (csrc/mtdata/slotchk*, csrc/sampler/eraseall.c; docs/design/multitone/shared-data-plan.md section 14).

    DT2_SECTIONS=../sec112 DT2_MAIN_IMG=../sec112/section_3_MAIN_OS.bin DNFW_EMU_FLAGS='{"weakptr": false}' \\
        python -u scripts/emu_slotchk.py --build BDIR --snapshot SNAP --scenario load|erase|all --json OUT
    stage 1: ... --scenario load --layout src/dnfw/mods/multitone_code.json --member mt1_mem (no erases in stock)

The build installed over the stock-booted 1.12 UI snapshot (ui1200M) and the +Drive played by Python, as emu_erase.py does (its
harness: every block read, write and TRIM logged), the DDR's uncached alias the same memory from the start
(emulib.machine Machine with DNFW_DDR_ALIAS=1: a Wishes guest's first UI pass reads Multitone's areas through it).

- **load**: slot 5 holds a project stamped by a firmware Wishes does not list (MTWS at 0x4D8007, tied to its header),
  slot 6 one stamped by Wishes, slot 7 one unstamped, slot 8 a stamp whose tie is not its header. Stock's interactive
  load 0x4009dd8c is entered as the project menu enters it (slot, an empty std::function, 0, 1); its body past the
  hook (0x4009dd94) is turned, for this run, into its own epilogue, so "the load began" is a hit there and nothing
  else of stock's load runs. 6, 7, 8: the load begins at once, nothing asked. 5: it does not begin; stock's
  ConfirmWindow is up (its class last on the screen) with "MADE WITH OTHER 2.1" / "OPEN READ-ONLY? Y/N"; NO (the
  panel's key): it never begins, slot 5 not read-only; asked again, YES: the load begins at the next UI pass, with
  slot 5 and the kept arguments, slot 5 read-only. Then isWriteProtected 0x4012d888(MmcFs, slot): 1 for slot 5, stock's
  own answer for 6 (as before the YES), and stock's SAVE ALL refusal path (0x4005eb56, the window's YES) shows its
  "WRITE PROTECTED" for slot 5, not for 6; stock's slot writer 0x40040190 refuses slot 5, writing nothing there.
- **erase**: link 70 "ERASEALL" on a +Drive filled everywhere: every TRIM inside one of the registry's spans
  (dnfw.multitone.mtfw.erase_all), the spans covered exactly; Multitone's root, stamps and slots, Wishes' move record,
  stock's store and the factory buffer byte for byte as they were; every check read back erased; ERASED. Link 71
  "REMOVE" on a build whose Multitone receiver is absent (smp_er_forget set to 0: since the shared-data merge every
  Wishes build links guestrx.c's mt_forget): refused (error 7), nothing written or erased. With a FORGET
  stub (smp_er_forget pointed at `moveq #0,%d0 ; rts`, its calls logged) and a booted-slot stub answering 9: slot 9
  refused (error 9, FORGET not called); slot 3: FORGET called with 3, then exactly slot 3's 16,384 sectors erased
  and read back, everything else as it was; nothing of ours locked.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import struct
import sys
import zipfile
import zlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_erase as E                                           # noqa: E402

LOAD, LOAD_BODY, LOAD_EPILOGUE = 0x4009DD8C, 0x4009DD94, 0x4009E05C
WP, MMCFS = 0x4012D888, 0x4018E0A8
PROJECT, SLOT_WRITE = 0x4018AC5A, 0x40040190                   # the live project; stock's slot writer
SAVEALL_YES, WP_BRANCH = 0x4005EB56, 0x4005EB8C               # SAVE ALL's YES invoker; its pea "WRITE PROTECTED"
QUESTION_CLASS, MAIN_VIEW = 0x4020671C, 0x44648980
MT_TYPES, TYPES_AT = 3, 52                                  # mtdata.h: why it asks; stamp.c mt_desc_self: types_run in a descriptor
UNDECLARED = 45                                             # RIFT's block, but no engine's: no build declares it
STAMP0 = 0x4D8002                                               # MT_STAMP_SLOT(0)
MT_PART0, MT_PART = 0x4D8000, 0x4000
ACTIVE_SLOT = 0x405CE899                                        # the live project's slot, a signed byte
FRAMES_AT, TUNE_AT = 0x4058F8D4, 0x6E0400                       # stock's frame counter; csrc/sampler/tune.c TN_AT
DEVICE = 0xA00000                                               # the ceiling at 0x800000 (emu_erase's link devices)

failures: list[str] = []
report: dict = {"checks": {}}


def check(name, ok, detail=""):
    report["checks"][name] = {"ok": bool(ok), "detail": detail}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def ident(number, version, brand, name):
    p = [int(x) for x in version.split(".")] + [0, 0, 0]
    v = p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]
    return struct.pack(">HHI", number, 0, v) + brand.encode().ljust(16, b"\0") + name.encode().ljust(16, b"\0")


def made_line(last):
    """the question's line for the identity LAST (40 bytes: version at 4, name at 24), as mt_slot_line writes it (the
    kit's slotchk.c): "MADE WITH " + the name, cut to what leaves room for " " + the version, in stock's 21 a line.
    The version drops its third number when it is 0 ("2.0"), so 2.0.1 cuts WISHES to WISHE (2026-12-24, 2.0.1's gate:
    a test that wanted "MADE WITH WISHES" held only for versions such as 2.0)"""
    v = struct.unpack(">I", last[4:8])[0]
    ver = f"{v >> 24}.{v >> 16 & 0xFF}" + (f".{v >> 8 & 0xFF}" if v >> 8 & 0xFF else "")
    room, head = 21, "MADE WITH "
    name_room = room - len(head) - len(ver) - 1 if room - len(head) > len(ver) + 1 else 0
    name = "".join(chr(c - 32) if 0x61 <= c <= 0x7A else (chr(c) if 0x20 <= c < 0x7F else "?")
                   for c in last[24:40].split(b"\0")[0][:min(16, name_room)])
    line = head + name
    if len(line) < room:
        line += " "
    return (line + ver)[:room]


def ksec(last, types=(0, 1)):
    t = bytearray(16)
    for x in types:
        t[x >> 3] |= 0x80 >> (x & 7)
    f = {1: bytes(8), 2: last, 3: last, 4: bytes(t)}
    return b"".join(struct.pack(">HH", k, len(v)) + v for k, v in sorted(f.items()))


def stamp(k, tie):
    body = struct.pack(">IHHI", 0x4D545753, 1, len(k), tie) + k
    return (body + struct.pack(">I", zlib.crc32(body))).ljust(512, b"\0")


def head(name):
    return (struct.pack(">II", 0xBEEFBACE, 90000) + name.ljust(16, b"\0")).ljust(512, b"\x22")


def slot_sector(n):
    return (n + 11) * 0x8000


def views(machine):
    def ram(a):
        return 0x40000000 <= a < 0x48000000 and not a & 3
    mv = machine.long(MAIN_VIEW)
    if not ram(mv) or not ram(machine.long(mv + 44)):
        return []
    s = machine.long(mv + 44)
    node, out = machine.long(s + 28), []
    for _ in range(32):
        if node == s + 20 or not ram(node):
            break
        v = machine.long(node + 8)
        out.append(machine.long(v) if ram(v) else 0)
        node = machine.long(node)
    return out


def watch_exceptions(machine):
    """stock's exception report 0x4011ed4a(frame): its frame recorded (the run stops at its halt)"""
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    uc = machine.uc

    def at(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        f = struct.unpack('>I', bytes(uc.mem_read(sp + 4, 4)))[0]
        words = struct.unpack('>24I', bytes(uc.mem_read(f, 96)))
        report.setdefault('exceptions', []).append([hex(w) for w in words])
        print('  EXCEPTION frame', [hex(w) for w in words], flush=True)
    uc.hook_add(UC_HOOK_CODE, at, begin=0x4011ED4A, end=0x4011ED4A)


def mtfw_number():
    from dnfw.multitone import mtfw
    return mtfw.WISHES


def lamp_types():
    """the fixed types our lamps' machines have: declared by every build of ours, lamp in or not"""
    from dnfw.engines.machines import FIXED_LAMP_TYPES
    from dnfw.waverider import syngenie
    return sorted({*FIXED_LAMP_TYPES, *syngenie.TYPES})


def undeclare(m, at, types):
    """the build's descriptor at AT made one that does not declare TYPES, as 1.1.1's -> its bytes before"""
    now = bytes(m.read(at, struct.unpack(">H", m.read(at + 6, 2))[0]))
    old = bytearray(now)
    for t in types:
        old[TYPES_AT + (t >> 3)] &= 0xFF ^ 0x80 >> (t & 7)
    old[-4:] = struct.pack(">I", zlib.crc32(bytes(old[:-4])))
    m.write(at, bytes(old))
    return now


def lamp_songs(machine, panel, disk, lay, wishes, load, began, i32):
    """(2026-12-19) projects of this build whose tracks have a lamp's machine: the build declares those types, lamp in or not
    (dnfw.multitone.mtfw types_run), so nothing is asked; a type nobody declares, and the same project on a build that does not
    declare them (1.1.1's descriptor), are asked about"""
    from emulib.panel import NO
    from dnfw.engines.machines import RIFT_TYPES
    lamps = lamp_types()
    for n, nm, types in ((9, b"LAMPS", lamps), (10, b"TYPE45", (0, UNDECLARED)), (11, b"RIFT", sorted(RIFT_TYPES))):
        disk.put(slot_sector(n), head(nm))
        disk.put(STAMP0 + n, stamp(ksec(wishes, types), zlib.crc32(head(nm))))

    def asked(slot):
        """a LOAD of SLOT, the question answered with NO -> (the load began at once, why it asked, the question's line)"""
        asks, ok = i32("mt_sc_asks"), load(slot)
        why = i32("mt_sc_why") if i32("mt_sc_asks") > asks else 0
        line = machine.read(lay["mt_sc_line"], 22).split(b"\0")[0].decode(errors="replace") if why else ""
        if why:
            panel.settle(6_000_000)
            panel.tap(NO, after=8_000_000)
        return ok, why, line

    for n, types in ((9, lamps), (11, sorted(RIFT_TYPES))):
        ok, why, line = asked(n)
        check(f"a project of this build with lamps' machines (types {types}): it loads, nothing asked", ok and not why and began[-1][0] == n,
              f"began {ok}, why {why}, line {line!r}")
    made = made_line(wishes)
    ok, why, line = asked(10)
    check(f"a project with type {UNDECLARED}, which no build declares: asked", not ok and why == MT_TYPES and line == made,
          f"began {ok}, why {why}, line {line!r}, wanted {made!r}")
    at = lay["wish_mt_desc"]
    now = undeclare(machine, at, lamps)
    changed = bytes(machine.read(at, len(now))) != now
    ok, why, line = asked(11)
    machine.write(at, now)
    check("the same RIFT project on a build that does not declare its machines (as 1.1.1): asked",
          changed and not ok and why == MT_TYPES and line == made, f"began {ok}, why {why}, line {line!r}, wanted {made!r}")


def run_load(a, lay):
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    from emulib.panel import NO, YES, Panel
    # "ours": the build's own identity, from its MTFW descriptor (Wishes' line 3; stage 1's stock 1.12 line 0)
    image = (pathlib.Path(a.build) / "section_3_MAIN_OS.bin").read_bytes()
    at = image.find(b"MTFW\x00\x01")
    wishes = image[at + 8:at + 48] if at >= 0 else ident(3, "0.72", "w0ts", "Wishes")
    other = ident(9, "2.1", "Someone", "Other")
    disk = E.Disk(DEVICE)
    for n, nm in ((5, b"FOREIGN"), (6, b"OURS"), (7, b"STOCK"), (8, b"UNTIED")):
        disk.put(slot_sector(n), head(nm))
    disk.put(STAMP0 + 5, stamp(ksec(other), zlib.crc32(head(b"FOREIGN"))))
    disk.put(STAMP0 + 6, stamp(ksec(wishes), zlib.crc32(head(b"OURS"))))
    disk.put(STAMP0 + 8, stamp(ksec(other), zlib.crc32(head(b"UNTIED")) ^ 1))
    machine, st = E.harness(a, disk)
    if a.member:                                # stage 1: a member boot (mt1_late's mt1_member_boot), as wsguard
        machine.write(lay[a.member], struct.pack(">I", 1))
        machine.flush()
    watch_exceptions(machine)
    uc = machine.uc
    panel = Panel(machine, png_dir=a.png_dir or "out/slotchk")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    f0 = len(E.faults(machine))
    print("  first settle ran", panel.settle(20_000_000), hex(panel.m.pc), E.faults(machine)[:3], flush=True)
    machine.write(LOAD_BODY, bytes.fromhex("4ef9") + struct.pack(">I", LOAD_EPILOGUE))   # the load's body: its end
    machine.flush()
    began: list[tuple[int, int, int, int]] = []

    def at_body(uc_, address, size, user):
        fp = uc.reg_read(K.UC_M68K_REG_A6)
        began.append(struct.unpack(">4I", bytes(uc.mem_read(fp + 8, 16))))
    uc.hook_add(UC_HOOK_CODE, at_body, begin=LOAD_BODY, end=LOAD_BODY)
    fn = machine.alloc(16)                                      # an empty std::function, as 0x4009e0a8 passes

    def load(slot):
        n = len(began)
        E.guest_call(machine, LOAD, slot, fn, 0, 1)
        return len(began) > n

    for n, what in ((6, "stamped by this build"), (7, "unstamped"), (8, "a stamp not tied to its header")):
        ok = load(n)
        check(f"slot {n}, {what}: the load begins at once, nothing asked",
              ok and i32("mt_sc_state") == 0 and i32("mt_sc_asks") == 0 and began[-1][0] == n,
              f"began {began[-1:] if ok else 'no'}, state {i32('mt_sc_state')}, asks {i32('mt_sc_asks')}")
    ok = load(5)
    panel.settle(6_000_000)
    v1 = views(machine)
    line = machine.read(lay["mt_sc_line"], 22).split(b"\0")[0].decode(errors="replace")
    shot = panel.screen("slotchk_question")
    check("slot 5, made by a firmware not listed: the load does not begin; stock's ConfirmWindow asks",
          not ok and i32("mt_sc_state") == 1 and i32("mt_sc_asks") == 1 and v1[-1:] == [QUESTION_CLASS]
          and line == "MADE WITH OTHER 2.1" and i32("mt_sc_why") == 1,
          f"began {ok}, state {i32('mt_sc_state')}, line {line!r}, views {[hex(v) for v in v1]}, png {shot}")
    ran_no = panel.tap(NO, after=8_000_000)
    ro = machine.read(lay["mt_ro_bits"], 4)
    report["after_no"] = {k: i32(k) for k in ("mt_sc_state", "mt_sc_no", "mt_sc_yes", "mt_sc_asks", "mt_sc_checks")}
    report["after_no"].update(ran=ran_no, views=[hex(v) for v in views(machine)])
    print("  after NO:", report["after_no"], flush=True)
    check("NO: nothing loads, slot 5 not read-only, the window gone",
          len(began) == 3 and i32("mt_sc_state") == 0 and i32("mt_sc_no") == 1 and ro == bytes(4)
          and QUESTION_CLASS not in views(machine), f"began {len(began)}, ro {ro.hex()}")
    fs = E.guest_call(machine, MMCFS)
    wp6 = E.guest_call(machine, WP, fs, 6)
    wp5_before = E.guest_call(machine, WP, fs, 5)
    load(5)
    panel.settle(6_000_000)
    panel.tap(YES, after=8_000_000)
    panel.settle(6_000_000)
    ro = struct.unpack(">I", machine.read(lay["mt_ro_bits"], 4))[0]
    check("asked again, YES: the load begins at the next UI pass with slot 5 and the kept arguments; read-only",
          len(began) == 4 and began[-1][0] == 5 and began[-1][2:] == (0, 1) and i32("mt_sc_yes") == 1 and i32("mt_sc_loads") == 1
          and ro == 1 << 5 and i32("mt_sc_state") == 0,
          f"began {began[-1:]}, ro {ro:#x}, loads {i32('mt_sc_loads')}")
    wp5, wp6b = E.guest_call(machine, WP, fs, 5), E.guest_call(machine, WP, fs, 6)
    check("isWriteProtected: 1 for slot 5 (read-only), stock's own answer for slot 6",
          wp5 & 0xFF == 1 and wp5_before & 0xFF == 0 and wp6b & 0xFF == wp6 & 0xFF and i32("mt_ro_refusals") >= 1,
          f"slot 5 {wp5 & 0xFF} (before {wp5_before & 0xFF}), slot 6 {wp6b & 0xFF} (before {wp6 & 0xFF})")
    # SAVE ALL's YES (0x4005eb56(&functor, yes)): its functor's first word the slot; WRITE PROTECTED is its message
    msgs: list[int] = []
    uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: msgs.append(1), begin=WP_BRANCH, end=WP_BRANCH)
    out = {}
    for slot in (5, 6):
        closure = machine.alloc(16)
        machine.write(closure, struct.pack(">I", slot))
        holder = machine.alloc(16)
        machine.write(holder, struct.pack(">I", closure))
        n = len(msgs)
        E.guest_call(machine, SAVEALL_YES, holder, 1, limit=30_000_000)
        out[slot] = len(msgs) > n
    check("SAVE ALL over slot 5: stock's WRITE PROTECTED message; over slot 6: not",
          out[5] and not out[6], str(out))
    # the slot writer itself (SAVE's and SAVE AS's): 0x40040190(project, 5, cb) refuses, nothing reaches slot 5
    project = E.guest_call(machine, PROJECT)
    mark = len(disk.log)
    r5 = E.guest_call(machine, SLOT_WRITE, project, 5, fn, limit=60_000_000)
    w5 = [x for x in disk.log[mark:] if x[0] == "W" and slot_sector(5) <= x[1] < slot_sector(5) + 0x8000]
    check("the slot writer over slot 5: refused (0), not one sector of slot 5 written",
          r5 & 0xFF == 0 and not w5, f"returned {r5 & 0xFF}, {len(w5)} writes")
    if struct.unpack(">H", wishes[:2])[0] == mtfw_number():
        lamp_songs(machine, panel, disk, lay, wishes, load, began, i32)
    report["screens"] = {"question": shot, "after": panel.screen("slotchk_after")}
    check("no fault", len(E.faults(machine)) == f0, str(len(E.faults(machine)) - f0))


KIT, KIT_TRACK, KIT_STRIDE, LIVE_TYPE = 0x800052A0, 52, 1163, 0xDE
SOUND_LOAD, SOUND_SAVE, STORED_BYTES, STORED_TYPE = 0x400DD34E, 0x400DD80A, 359, 244
SLOT_TUNE, SLOT_ENGN, VALUES = 38, 29, 0x14                 # our TUNE's and ENGN's words in a live sound (csrc/wishes/mk2.c)
INS_RECORD = 0x5FF000                                       # csrc/inserts/store.c: slot n's two copies


def run_mk2(a, lay):
    """dn2mk2's project (2026-12-26, csrc/wishes/mk2.c): a slot nobody stamped with a track on one of its machines is read-only
    and stock's window asks to save it as a new project, at the LOAD; ours, stock's and an old Wishes' are not; stock's own
    sound loader turns its Monomachine machines into MONOMACHINE"""
    from emulib.panel import YES, Panel
    disk = E.Disk(DEVICE)
    for n, nm in ((12, b"MK2"), (13, b"OURS"), (14, b"STOCK"), (15, b"OLDWISH"), (16, b"MK2LIST"), (17, b"RESAVED")):
        disk.put(slot_sector(n), head(nm))
    image = (pathlib.Path(a.build) / "section_3_MAIN_OS.bin").read_bytes()
    at = image.find(b"MTFW\x00\x01")
    k = ksec(image[at + 8:at + 48])
    disk.put(STAMP0 + 13, stamp(k, zlib.crc32(head(b"OURS"))))
    disk.put(STAMP0 + 17, stamp(k, 1))                          # stamped, saved since by a firmware that does not stamp
    disk.put(INS_RECORD + 2 * 15, struct.pack(">I", 0x444E3249).ljust(512, b"\0"))
    machine, _st = E.harness(a, disk)
    watch_exceptions(machine)
    panel = Panel(machine, png_dir=a.png_dir or "out/slotchk")
    u32 = lambda n: struct.unpack(">I", machine.read(lay[n], 4))[0]          # noqa: E731
    f0 = len(E.faults(machine))
    panel.settle(20_000_000)
    kit = machine.long(KIT)

    def sound(t):
        return kit + KIT_TRACK + KIT_STRIDE * t

    kept = [machine.read(sound(t) + LIVE_TYPE, 1) for t in range(16)]
    marks = []                                                  # (faults so far after each check)

    def on_tracks(types):
        for t in range(16):
            machine.write(sound(t) + LIVE_TYPE, bytes([types[t] if t < len(types) else 0]))

    def opened(slot, types, boot=0, before=None):
        """slot's LOAD (BOOT: power-on) has ended with TYPES on its first tracks (BEFORE: the last kit's, still there at that
        moment) -> (found, windows opened, its bit in the read-only set)"""
        on_tracks(types if before is None else before)
        n, said = u32("mk2_found"), u32("mk2_said")
        E.guest_call(machine, lay["mk2_opened"], slot, boot)
        on_tracks(types)
        machine.write(FRAMES_AT, struct.pack(">I", machine.long(FRAMES_AT) + 1600))     # a second later
        panel.settle(6_000_000)
        ro = struct.unpack(">5I", machine.read(lay["mt_ro_bits"], 20))
        marks.append((slot, len(E.faults(machine)) - f0))
        return u32("mk2_found") - n, u32("mk2_said") - said, ro[slot >> 5] >> (slot & 31) & 1

    for slot, types, what in ((13, (6, 5, 17), "ours, stamped"), (14, (0, 1, 2, 3, 4), "stock's, unstamped, stock's machines"),
                              (15, (5, 17), "a Wishes' older than the stamps (its inserts' record)")):
        got = opened(slot, types)
        check(f"dn2mk2: slot {slot}, {what}: nothing said, not read-only", got == (0, 0, 0) and QUESTION_CLASS not in views(machine), str(got))
    got = opened(14, (0, 1), before=(6, 17))
    check("dn2mk2: the last project's machines, still there as the LOAD ends, tell nothing", got == (0, 0, 0), str(got))
    shot = None
    for slot, types, what in ((12, (0, 5), "unstamped, a track on PERC"), (17, (0, 6), "stamped once, its stamp not tied to it any more")):
        got = opened(slot, types)
        v = views(machine)
        shot = panel.screen(f"mk2_window_{slot}")
        check(f"dn2mk2: slot {slot}, {what}: read-only, stock's window up at the LOAD", got == (1, 1, 1) and v[-1:] == [QUESTION_CLASS],
              f"{got}, views {[hex(x) for x in v]}, png {shot}")
        panel.tap(YES, after=8_000_000)
        panel.settle(6_000_000)
        check(f"dn2mk2: slot {slot}: YES closes the window, once", QUESTION_CLASS not in views(machine) and u32("mk2_said") == (1 if slot == 12 else 2))
    fs = E.guest_call(machine, MMCFS)
    wp = [E.guest_call(machine, WP, fs, n) & 0xFF for n in (12, 14)]
    check("dn2mk2: stock's isWriteProtected: 1 for the project's slot, 0 for stock's", wp == [1, 0], str(wp))
    got = opened(17, (0,))
    check("dn2mk2: slot 17 loaded again: the window again", got[1:] == (1, 1) and views(machine)[-1:] == [QUESTION_CLASS], str(got))
    panel.tap(YES, after=8_000_000)
    machine.write(lay["mt_ro_bits"], bytes(20))                 # a power cycle: the session's set is empty
    got = opened(17, (0,), boot=1)
    check("dn2mk2: after a power cycle the open project is read-only again, and the window says so", got == (1, 1, 1), str(got))
    panel.tap(YES, after=8_000_000)
    ro = struct.unpack(">I", machine.read(lay["mt_ro_bits"], 4))[0]
    machine.write(lay["mt_ro_bits"], struct.pack(">I", ro | 1 << 12))
    # the tuning's record of a read-only slot: an edit is not written there
    mark = len(disk.log)
    machine.write(lay["tn_owner"], struct.pack(">i", 12))
    E.guest_call(machine, lay["tn_set"], 1, 0, 1)
    machine.write(FRAMES_AT, struct.pack(">I", machine.long(FRAMES_AT) + 9000))
    panel.settle(8_000_000)
    wrote = [x[1] for x in disk.log[mark:] if x[0] == "W" and TUNE_AT + 24 <= x[1] < TUNE_AT + 26]
    check("dn2mk2: an edited tuning is not written over the project's own", not wrote, str(wrote[:4]))
    # stock's sound loader: a stored sound's machine byte made each of dn2mk2's
    buf = machine.alloc(1024)
    src = machine.alloc(1024)
    from dnfw.perc.program import MONO_THRESHOLDS

    def words(t):
        return tuple(struct.unpack(">H", machine.read(sound(t) + VALUES + 2 * n, 2))[0] for n in (SLOT_ENGN, SLOT_TUNE))

    # the sounds dn2mk2 v1.16 saved itself, on a project of ours (a preset on its own is converted too)
    E.guest_call(machine, lay["mk2_opened"], 13, 0)
    for name, raw in json.loads((ROOT / "test/data/mk2/sounds.json").read_text())["sounds"].items():
        base = bytes.fromhex(raw)
        theirs, engine = base[STORED_TYPE], {6: 0, 7: 1, 14: 2, 15: 3, 16: 4}[base[STORED_TYPE]]
        machine.write(buf, base)
        E.guest_call(machine, SOUND_LOAD, sound(1), buf)
        engn, tune = words(1)
        got = machine.read(sound(1) + LIVE_TYPE, 1)[0], sum(engn >> 8 >= v for v in MONO_THRESHOLDS)
        want = (base[44 + 2 * SLOT_ENGN] * 127 + 50) // 100 << 8
        check(f"dn2mk2: stock's loader: {name} (type {theirs}) is MONOMACHINE on engine {engine}, its stored sound as it was",
              got == (6, engine) and tune == want and machine.read(buf, STORED_BYTES) == base, f"{got}, ENGN {engn:#x}, TUNE {tune:#x}")
        if theirs == 6:                                         # saved as ours with TUNE all the way down, loaded again
            machine.write(sound(1) + VALUES + 2 * SLOT_TUNE, bytes(2))
            E.guest_call(machine, SOUND_SAVE, src, sound(1), 0)
            E.guest_call(machine, SOUND_LOAD, sound(2), src)
            check(f"dn2mk2: {name} converted, TUNE turned to 0, saved and loaded: as it was", words(2) == (engn, 0), str(words(2)))
    # ours: the shipped DDRW preset with TUNE all the way down
    from dnfw.wishes import pst
    with zipfile.ZipFile(ROOT / "presets/MNM/MNM 08 DDRW PAD.dn2pst") as z:
        ours = bytearray(pst.body_of(z.read(next(n for n in z.namelist() if n not in ("manifest.json", pst.ENTRY))))[pst.PREFIX:])
    ours[44 + 2 * SLOT_TUNE:46 + 2 * SLOT_TUNE] = bytes(2)
    ours[4:8] = struct.pack(">I", 3)                           # (the file's 2: stock makes it 3 before this loader)
    for slot, how in ((13, "a project of ours"), (17, "a dn2mk2 project")):
        E.guest_call(machine, lay["mk2_opened"], slot, 0)
        machine.write(buf, bytes(ours))
        E.guest_call(machine, SOUND_LOAD, sound(1), buf)
        check(f"dn2mk2: in {how} our DDRW with TUNE at 0 stays DDRW", words(1) == (0x3200, 0), str([hex(x) for x in words(1)]))
    opened(17, (0, 0, 6))
    panel.tap(YES, after=8_000_000)
    slot = struct.unpack(">b", machine.read(ACTIVE_SLOT, 1))[0]
    machine.write(ACTIVE_SLOT, bytes([20]))                     # SAVE AS into slot 20
    panel.settle(6_000_000)
    bits = struct.unpack(">4I", machine.read(lay["set_mk2"], 16))
    check("dn2mk2: saved as another project, that slot is known to come from dn2mk2, and is not read-only",
          bits[0] >> 20 & 1 == 1 and not machine.read(lay["mt_ro_bits"], 4)[1] & 0x10, f"{bits[0]:#x}")
    machine.write(ACTIVE_SLOT, struct.pack(">b", slot))
    for t in range(16):
        machine.write(sound(t) + LIVE_TYPE, kept[t])
    report.setdefault("screens", {})["mk2"] = shot
    check("dn2mk2: no fault", len(E.faults(machine)) == f0, f"{E.faults(machine)[f0:][:4]}, after each LOAD {marks}")


def spans_resolved(dev):
    from dnfw.multitone import mtfw, registry as R
    out = []
    for s in mtfw.erase_all():
        def at(b, o):
            return (R.ceiling(dev) if b == 1 else dev if b == 2 else 0) + o
        out.append((at(s[0], s[1]), at(s[2], s[3])))
    return out


def covered(trims, spans):
    got = sorted([s, s + n] for s, n in trims)
    merged: list[list[int]] = []
    for s, e in got:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    want: list[list[int]] = []
    for s, e in sorted(spans):
        if want and want[-1][1] == s:
            want[-1][1] = e
        else:
            want.append([s, e])
    return merged == want, merged


def filled(seed):
    rng = random.Random(seed)
    disk = E.Disk(DEVICE)
    E.fill(disk, rng)
    mt = [MT_PART0, MT_PART0 + 1, STAMP0 + 5, MT_PART0 + 3 * MT_PART, MT_PART0 + 3 * MT_PART + 77,
          MT_PART0 + 4 * MT_PART - 1, MT_PART0 + 9 * MT_PART, 0x5D7FFF, 0x5FFC00]
    for s in mt:
        disk.put(s, bytes(rng.randrange(1, 255) for _ in range(512)))
    return disk


def run_erase(a, lay):
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    from emulib.panel import Panel
    spans = spans_resolved(DEVICE)
    # ERASE ALL MOD DATA
    disk = filled(70)
    keep = {s: disk.get(s) for s in list(disk.s) if not any(a_ <= s < b for a_, b in spans)}
    machine, st = E.harness(a, disk)
    if a.member:                                # stage 1: a member boot (mt1_late's mt1_member_boot), as wsguard
        machine.write(lay[a.member], struct.pack(">I", 1))
        machine.flush()
    watch_exceptions(machine)
    panel = Panel(machine, png_dir=a.png_dir or "out/slotchk")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    f0 = len(E.faults(machine))
    print("  first settle ran", panel.settle(20_000_000), hex(panel.m.pc), E.faults(machine)[:3], flush=True)
    mark = len(disk.log)
    r = E.sysex(machine, machine.uc, K, 70, b"ERASEALX")
    panel.settle(6_000_000)
    check("link 70 with a wrong word: refused, nothing done",
          r is not None and r[3] == 1 and i32("smp_er_state") == 0 and not [x for x in disk.log[mark:] if x[0] != "R"])
    r = E.sysex(machine, machine.uc, K, 70, b"ERASEALL")
    req = i32("smp_er_req")
    machine.write(lay["smp_fb_open"], struct.pack(">I", 1))
    ran = 0
    for _ in range(800):
        if i32("smp_er_state") in (3, 4):
            break
        ran += panel.settle(10_000_000)
    report["erase_all_run"] = {"reply": list(r[:6]) if r else None, "req_after_sysex": req, "ran": ran,
                                "req_now": i32("smp_er_req")}
    print("  erase all:", report["erase_all_run"], flush=True)
    panel.settle(6_000_000)
    shot = panel.screen("eraseall_done")
    trims = [(s, n) for k, s, n in disk.log[mark:] if k == "T"]
    inside = all(any(a_ <= s and s + n <= b for a_, b in spans) for s, n in trims)
    cov, merged = covered(trims, spans)
    same = all(disk.get(s) == b for s, b in keep.items())
    writes = [x for x in disk.log[mark:] if x[0] == "W"]
    check("ERASE ALL MOD DATA: ERASED, every TRIM inside a registry span, the spans covered exactly",
          r is not None and r[3] == 0 and i32("smp_er_state") == 3 and i32("smp_er_mode") == 1 and inside and cov,
          f"state {i32('smp_er_state')} err {i32('smp_er_err')}, {len(trims)} TRIMs, covered {[(hex(x), hex(y)) for x, y in merged]}, png {shot}")
    check("... Multitone's root, stamps and slots, the move record, stock's store: as they were; nothing written",
          same and not writes, f"{len(keep)} sectors kept, {len(writes)} writes")
    check("... every check read back erased, every writer of ours locked",
          i32("smp_er_checks") == i32("smp_er_nchecks") > 0 and i32("smp_er_lock") == 1,
          f"{i32('smp_er_checks')}/{i32('smp_er_nchecks')}")
    check("ERASE ALL: no fault", len(E.faults(machine)) == f0)

    # REMOVE FIRMWARE
    disk = filled(71)
    machine, st = E.harness(a, disk)
    if a.member:                                # stage 1: a member boot (mt1_late's mt1_member_boot), as wsguard
        machine.write(lay[a.member], struct.pack(">I", 1))
        machine.flush()
    watch_exceptions(machine)
    panel = Panel(machine, png_dir=a.png_dir or "out/slotchk")
    i32 = lambda n: struct.unpack(">i", machine.read(lay[n], 4))[0]          # noqa: E731
    f0 = len(E.faults(machine))
    print("  first settle ran", panel.settle(20_000_000), hex(panel.m.pc), E.faults(machine)[:3], flush=True)
    machine.write(lay["smp_fb_open"], struct.pack(">I", 1))
    # a build without Multitone's receiver: smp_er_forget is the weak mt_forget, 0 (eraseall.c). Since the shared
    # data merge every Wishes build links guestrx.c's mt_forget, so that build is made here: the pointer set to 0
    receiver = i32("smp_er_forget")
    if receiver:
        machine.write(lay["smp_er_forget"], struct.pack(">I", 0))
        machine.flush()
    report["remove_receiver_linked"] = hex(receiver & 0xFFFFFFFF)
    before = dict(disk.s)
    mark = len(disk.log)
    r = E.sysex(machine, machine.uc, K, 71, b"REMOVE\x03")
    panel.settle(10_000_000)
    check("REMOVE FIRMWARE without Multitone's receiver: refused (7), nothing written or erased",
          i32("smp_er_state") == 4 and i32("smp_er_err") == 7 and not [x for x in disk.log[mark:] if x[0] != "R"]
          and i32("smp_er_forget") == 0,
          f"state {i32('smp_er_state')} err {i32('smp_er_err')} (the build's own pointer {receiver & 0xFFFFFFFF:#x})")
    stub_forget, stub_booted = machine.alloc(16), machine.alloc(16)
    machine.write(stub_forget, bytes.fromhex("70004e75"))      # moveq #0,%d0 ; rts
    machine.write(stub_booted, bytes.fromhex("70094e75"))      # moveq #9,%d0 ; rts
    machine.flush()
    calls: list[int] = []
    machine.uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: calls.append(
        struct.unpack(">I", bytes(u.mem_read(u.reg_read(K.UC_M68K_REG_A7) + 4, 4)))[0]),
        begin=stub_forget, end=stub_forget)
    machine.write(lay["smp_er_forget"], struct.pack(">I", stub_forget))
    machine.write(lay["smp_er_booted"], struct.pack(">I", stub_booted))
    machine.write(lay["smp_er_state"], struct.pack(">I", 0))
    mark = len(disk.log)
    E.sysex(machine, machine.uc, K, 71, b"REMOVE\x09")
    panel.settle(10_000_000)
    check("REMOVE FIRMWARE 9, the slot this firmware runs from: refused (9), FORGET not called, nothing erased",
          i32("smp_er_err") == 9 and not calls and not [x for x in disk.log[mark:] if x[0] != "R"])
    machine.write(lay["smp_er_state"], struct.pack(">I", 0))
    mark = len(disk.log)
    E.sysex(machine, machine.uc, K, 71, b"REMOVE\x03")
    for _ in range(200):
        panel.settle(10_000_000)
        if i32("smp_er_state") in (3, 4):
            break
    panel.settle(6_000_000)
    shot2 = panel.screen("remove_done")
    trims = [(s, n) for k, s, n in disk.log[mark:] if k == "T"]
    lo = MT_PART0 + 3 * MT_PART
    cov, merged = covered(trims, [(lo, lo + MT_PART)])
    others = all(disk.get(s) == b for s, b in before.items() if not lo <= s < lo + MT_PART)
    check("REMOVE FIRMWARE 3: FORGET(3) first, then exactly slot 3's 16,384 sectors erased and read back; REMOVED",
          calls == [3] and cov and i32("smp_er_state") == 3 and i32("smp_er_mode") == 2
          and i32("smp_er_checks") == i32("smp_er_nchecks") == 64 and disk.get(lo + 77) == bytes(512),
          f"calls {calls}, covered {[(hex(x), hex(y)) for x, y in merged]}, state {i32('smp_er_state')}, png {shot2}")
    check("... everything else as it was, nothing written, nothing of ours locked",
          others and not [x for x in disk.log[mark:] if x[0] == "W"] and i32("smp_er_lock") == 0)
    check("REMOVE FIRMWARE: no fault", len(E.faults(machine)) == f0)
    report.setdefault("screens", {}).update({"eraseall": shot, "remove": shot2})


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--scenario", choices=("load", "erase", "mk2", "all"), default="all")
    p.add_argument("--json", default=None)
    p.add_argument("--png-dir", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--member", default=None, help="stage 1 (--layout src/dnfw/mods/multitone_code.json, --scenario "
                   "load): the symbol of mt1_mem, its first word set to 1 (the UI snapshot never ran mt1_late)")
    a = p.parse_args()
    j = json.loads(pathlib.Path(a.layout).read_text())
    lay = j.get("layout") or j["symbols"]                       # (Wishes' waverider_code.json; stage 1's own JSON)
    if a.scenario in ("load", "all"):
        run_load(a, lay)
    if a.scenario in ("erase", "all"):
        run_erase(a, lay)
    if a.scenario in ("mk2", "all") and "mk2_opened" in lay:    # (Wishes' own; stage 1 has none)
        run_mk2(a, lay)
    report["failures"] = failures
    report["ok"] = not failures
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str) + "\n")
    print(f"slotchk ({a.scenario}): {'PASS' if not failures else 'FAIL ' + ', '.join(failures)}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
