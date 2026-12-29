"""Wide machine types kept (2.0; docs/design/dsp-load/wide-types-adoption.md steps 1 and 3; Multitone's spec/envelope.md 3.1
and 5): the gate's `widetype` step, on the ColdFire emulator with the build over its own UI snapshot (emu_erase.py's
harness, the +Drive played by Python).

    DT2_SECTIONS=../sec112 DNFW_EMU_FLAGS='{"weakptr": false}' python -u scripts/emu_widetype.py \\
        --build SECTIONS_DIR --snapshot <ui800M snapshot of this build> [--json OUT] [--png-dir DIR]

A stored sound whose machine byte (244) is 0x80..0xFE names its machine by its owner, a firmware or a lamp, with WTYPE in
the sound's record. This build plays none of them yet: such a sound must load as our unknown machine (50: "?", silent) and
be saved as it was loaded. Every routine is stock's, entered directly, through our hooks:

  1. five wide sounds of five owners (two firmwares, three lamps, the first and the last number), each with its record on
     the +Drive (WTYPE, a field of ours, a section of another firmware): LOAD (0x400dd34e) gives live type 50 and
     wish_wide the byte; SAVE (0x400dd80a) at once, the record not read yet, gives the 359 bytes back; the UI pass reads
     the five cells; SAVE again: the same bytes; and the sound beside it, on ANALOG 2, its control's;
  2. a wide sound with no link: its byte back, no link, no cell;
  3. a field of ours changed on one: the byte the same, the link another, WTYPE and the other firmware's section still in
     the record, whose cell the UI pass writes;
  4. the live kit saved (0x400ddfa8) with the wide sounds on tracks 2..7 and loaded again (0x400dddb6): every sound's bytes
     as before; loaded into another kit: the same from there;
  5. with the table's lock taken by somebody else: LOAD and SAVE the same bytes, the holder finishing the load after;
  6. another machine put on a wide sound and 50 back (MACHINE SEL left with NO): the wide byte again; saved while on the
     other machine: that machine's narrow type;
  7. the project's USES (wish_project_uses, the stamp's) names no type 50 for them, and does for a narrow 50;
  8. stock's own copy of a track's sound into its voice (0x4002549c, a note's): type 50 there, which the frame sends the
     DSP, the silent slot in the DSP's lookup (test/test_genie_type.py, test/test_wishes.py);
  9. no fault, the lock never found taken but in 5., the table never full, no sound's byte lost;
 11. (2.0, stage B) three lamps' machines in (their runtime slots, as csrc/sampler/lamps.c gives them): the UI loop puts every
     sound of the project that names one on its slot (64..66), kit 1's and kit 2's, stock's voices of the playing tracks with
     it, the firmwares' own machines stay on 50; every SAVE, lock free or taken, gives the bytes the sound was loaded from; the
     project's WUSES lists all five;
 12. a machine picked on a track (ANALOG 2 -> type 65): WTYPE in its record within 16 UI passes, SAVE gives the wide byte and
     a link, never 65; that sound loaded on another track with its record known is on 65 at once; a slot no machine has (90) is
     never stored (50), and the message's counter counts it;
 13. (2.2.0) a sound whose record this +Drive does not have, a lamp's machine picked on it: saved by its number in a record of
     its own, nothing lost, MACHINE NOT SAVED not said (2.1.0 stored 50 and said it);
 10. (--png-dir) MACHINE SEL on a track of type 50: the '?' after the lamps, as genietype's (emu_genie_type.msel_question).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "test"))

from emu_erase import Disk, faults, guest_call, harness            # noqa: E402
from test_wishes_c import CELL0, CELLS, LANE, lane_link, spell, wide_parts, xxh32       # noqa: E402 -- one reference, host-tested

LOAD, SAVE, KIT_SAVE, KIT_LOAD, TRACK_SYNC = 0x400DD34E, 0x400DD80A, 0x400DDFA8, 0x400DDDB6, 0x4002549C
KIT, KIT_BYTES, KIT_STORED, KIT_SOUNDS = 0x4210D08C, 23921, 10752, 60
STRIDE, STORED, TYPE_LIVE, TYPE_STORED = 1163, 359, 0xDE, 244
VOICE_TRACK = 0x80005308                              # each voice's track (a long each; stock's 0x40025940)
VOICES, VOICE = 0x80003AF0 + 3468, 153              # each voice's copy of its sound from the machine's byte on
FRAMES = 0x4058F8D4
SCRATCH = 0x46A30000
WISH_RAM, WISH_MAP = 0x47280000, 0x500000
UNKNOWN, CONTROL = 50, 51                           # wish.h WT_UNKNOWN; ANALOG 2
OWNERS = ((0x0007, 3), (0x1FFF, 511), (0x2000, 0), (0x2001, 63), (0x3F7F, 511))
WUSES_MAX = int(re.search(r"#define MT_WUSES_MAX (\d+)", (
    HERE.parent / "third_party/multitone/kit/csrc/mtdata/mtdata.h").read_text()).group(1))   # struct mt_wuses: t[], n, more
OURS, THEIRS = 0x0101, 9                            # a field of ours no build knows, another firmware's number

failures: list[str] = []
report: dict = {"checks": {}}


def check(name: str, ok: bool, detail: str = "") -> None:
    report["checks"][name] = {"ok": bool(ok), "detail": detail[:600]}
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


class Bench:
    def __init__(self, a: argparse.Namespace) -> None:
        from unicorn import UC_PROT_ALL, UcError
        self.lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
        self.disk = Disk()
        self.machine, self.state = harness(a, self.disk)
        self.uc = self.machine.uc
        for at, n in ((WISH_RAM, WISH_MAP), (SCRATCH, 0x10000)):
            for page in range(at & ~0xFFFFF, at + n, 0x100000):
                try:
                    self.uc.mem_map(page, 0x100000, UC_PROT_ALL)
                except UcError:                     # (the snapshot holds it already)
                    pass
        self.write(self.lay["dm_bits"], struct.pack(">I", 0x3F))       # the +Drive's moves are done (dmove.c)
        base = bytearray.fromhex(json.loads((HERE.parent / "test/data/typeguard/sounds.json").read_text())
                                 ["sounds"][str(CONTROL)])
        for at in LANE.values():                    # (no link: its record is not on this +Drive)
            base[at:at + 2] = bytes(2)
        self.load(1, bytes(base))
        self.ctrl = self.save(1)                    # ANALOG 2 as this build saves it: what stock writes for it

    def write(self, va: int, b: bytes) -> None:
        self.uc.mem_write(va, bytes(b))

    def mem(self, va: int, n: int) -> bytes:
        return bytes(self.uc.mem_read(va, n))

    def call(self, fn, *args) -> int:
        return guest_call(self.machine, self.lay[fn] if isinstance(fn, str) else fn, *args)

    def u32(self, name: str) -> int:
        return struct.unpack(">I", self.mem(self.lay[name], 4))[0]

    def sound(self, track: int, kit: int = 0) -> int:
        return KIT + KIT_BYTES * kit + 52 + STRIDE * track

    def load(self, track: int, stored: bytes) -> None:
        self.write(SCRATCH, stored)
        self.call(LOAD, self.sound(track), SCRATCH)

    def save(self, track: int, kit: int = 0) -> bytes:
        self.write(SCRATCH + 0x200, b"\x91" * STORED)                  # (stock's caller may hand over a used buffer)
        self.call(SAVE, SCRATCH + 0x200, self.sound(track, kit), 0)
        return self.mem(SCRATCH + 0x200, STORED)

    def type_of(self, track: int) -> int:
        return self.mem(self.sound(track) + TYPE_LIVE, 1)[0]

    def wide(self, track: int) -> int:
        return self.call("wish_wide", self.sound(track)) & 0xFF

    def record(self, track: int) -> bytes | None:
        w = self.call("wish_find", self.sound(track)) & 0xFFFFFFFF
        if not w:
            return None
        n = struct.unpack(">H", self.mem(w + 8, 2))[0]
        return self.mem(w + 12, n)

    def ui_pass(self, n: int = 1) -> None:
        for _ in range(n):
            self.write(FRAMES, struct.pack(">I", struct.unpack(">I", self.mem(FRAMES, 4))[0] + 1000))
            self.call("wish_poll")

    def over(self, parts: bytes) -> bytes:
        """the control's bytes with PARTS' link and machine byte"""
        out = bytearray(self.ctrl)
        for at in LANE.values():
            out[at:at + 2] = parts[at:at + 2]
        out[TYPE_STORED] = parts[TYPE_STORED]
        return bytes(out)


def lamps_in(b: Bench, sounds: list[bytes], tracks: list[int]) -> None:
    """11. and 12.: the lamps' machines of OWNERS on slots 64.., as csrc/sampler/lamps.c leaves them at power-on"""
    from dnfw.engines.machines import WIDE_FIRST
    words = [0x80000000 | o << 9 | m for o, m in OWNERS if o >= 0x2000]
    for t in tracks:                                     # track t's note took voice t (stock's 0x4002591e asks this table)
        b.write(VOICE_TRACK + 4 * t, struct.pack(">I", t))
    b.write(b.lay["smp_wide"], struct.pack(f">{len(words)}I", *words))
    b.write(b.lay["smp_wide_n"], struct.pack(">I", len(words)))
    b.write(b.lay["smp_wide_gen"], struct.pack(">I", b.u32("smp_wide_gen") + 1))
    b.ui_pass(8)
    want = [WIDE_FIRST + words.index(0x80000000 | o << 9 | m) if o >= 0x2000 else UNKNOWN for o, m in OWNERS] + [UNKNOWN]
    here, there = ([b.mem(b.sound(t, kit) + TYPE_LIVE, 1)[0] for t in tracks] for kit in (0, 1))
    check("11 the lamps' machines in: their sounds on their slots, in kit 1 and kit 2; the firmwares' and the bare one on 50",
          here == there == want, f"{here} {there}, want {want}")
    voice = b.mem(VOICES, VOICE * 16)
    got = [voice[VOICE * t] for t in tracks]
    check("11 ... stock's voices of the playing tracks with them, no note needed", got == want, str(got))
    late = [b.save(t) for t in tracks]
    b.write(b.lay["wish_busy"], b"\x80")
    held = [b.save(t) for t in tracks]
    b.call("wish_give")
    check("11 SAVE: the bytes each was loaded from, never a slot's number; the same with the lock taken",
          late == held == sounds, "; ".join(filter(None, (differ(x, s) for x, s in zip(late + held, sounds * 2)))))
    b.write(SCRATCH + 0x800, bytes(0x200))
    b.call("wish_project_wuses", SCRATCH + 0x800)
    n = struct.unpack(">I", b.mem(SCRATCH + 0x800 + 4 * WUSES_MAX, 4))[0]
    listed = list(struct.unpack(f">{min(n, WUSES_MAX)}I", b.mem(SCRATCH + 0x800, 4 * min(n, WUSES_MAX))))
    check("11 the project's WUSES: the five machines", listed == sorted(o << 16 | m for o, m in OWNERS),
          str([hex(x) for x in listed]))

    t, owner, machine = 11, *OWNERS[3]
    b.write(b.sound(t), b.mem(b.sound(1), STRIDE))
    b.write(b.sound(t) + TYPE_LIVE, bytes([WIDE_FIRST + 1]))
    b.ui_pass(17)
    rec = b.record(t)
    number = struct.pack(">HHH", 0x4006, 2, (owner & 0x7F) << 9 | machine)
    check("12 a machine picked on a track: its number (WTYPE) in the record before any save", rec is not None and number in rec,
          str(rec and rec.hex()))
    picked = b.save(t)
    links = [picked[at:at + 2] for at in LANE.values()]
    check("12 ... saved as the wide byte with a link", picked[TYPE_STORED] == 0x80 | owner >> 7 and any(map(any, links)),
          f"{picked[TYPE_STORED]:#x} {[x.hex() for x in links]}")
    b.load(12, picked)
    check("12 ... loaded on another track: on its slot at once, and saved the same", b.type_of(12) == WIDE_FIRST + 1
          and b.save(12) == picked, f"{b.type_of(12)} {differ(b.save(12), picked)}")
    b.write(b.sound(t) + TYPE_LIVE, bytes([90]))
    gone = b.save(t)
    check("12 a slot no machine has: stored as 50, counted for the message", gone[TYPE_STORED] == UNKNOWN
          and b.u32("wish_wide_lost") == 1, f"{gone[TYPE_STORED]} {b.u32('wish_wide_lost')}")
    b.write(b.sound(t) + TYPE_LIVE, bytes([CONTROL]))
    missing_record(b, owner, machine)


def missing_record(b: Bench, owner: int, machine: int) -> None:
    """13. (2.2.0; 2.1.0's known issue "MACHINE NOT SAVED") a sound whose record no cell of this +Drive holds (a preset from
    another unit, a power cut before the cell): the UI pass finds it missing; a lamp's machine picked on it (ANALOG 2 -> 65)
    has its number in a record of its own within 16 UI passes, SAVE gives the wide byte and that record's link, nothing is
    counted lost and the message stays unsaid. On 2.1.0 the save stored 50 and said MACHINE NOT SAVED"""
    from dnfw.engines.machines import WIDE_FIRST
    t, lost, said = 13, b.u32("wish_wide_lost"), b.u32("wish_missing")
    gone = bytearray(lane_link(spell({OURS: b"never filed"}), 1))
    gone[TYPE_STORED] = CONTROL
    b.load(t, b.over(bytes(gone)))
    b.ui_pass(4)
    check("13 a sound whose record this +Drive does not have: found missing", b.u32("wish_missing") == said + 1,
          f"missing {b.u32('wish_missing')}, was {said}")
    b.write(b.sound(t) + TYPE_LIVE, bytes([WIDE_FIRST + 1]))
    b.ui_pass(17)
    rec = b.record(t)
    number = struct.pack(">HHH", 0x4006, 2, (owner & 0x7F) << 9 | machine)
    check("13 ... a lamp's machine picked on it: its number in a record of its own", rec is not None and number in rec,
          str(rec and rec.hex()))
    out = b.save(t)
    fresh = b.u32("wish_wide_fresh") if "wish_wide_fresh" in b.lay else -1     # (-1: a build before 2.2.0)
    links = [out[at:at + 2] for at in LANE.values()]
    check("13 ... SAVE: the wide byte and the new record's link; nothing lost, MACHINE NOT SAVED not said",
          out[TYPE_STORED] == 0x80 | owner >> 7 and any(map(any, links)) and links != [gone[at:at + 2] for at in LANE.values()]
          and b.u32("wish_wide_lost") == lost and fresh == 1,
          f"{out[TYPE_STORED]:#x} lost {b.u32('wish_wide_lost')} (was {lost}) fresh {fresh}")
    b.load(12, out)
    check("13 ... loaded on another track: on its slot at once", b.type_of(12) == WIDE_FIRST + 1, str(b.type_of(12)))
    b.write(b.sound(t) + TYPE_LIVE, bytes([CONTROL]))


def differ(a: bytes, b: bytes) -> str:
    return f"differs at {[k for k in range(len(a)) if a[k] != b[k]][:12]}" if a != b else ""


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--png-dir", default=None, help="also open MACHINE SEL on such a track (10.)")
    p.add_argument("--venv", default=sys.executable)
    a = p.parse_args()
    b = Bench(a)
    need = [n for n in ("wish_wide", "wish_wide_in", "wish_wide_out", "wish_wide_lost", "wish_find", "wish_project_uses",
                        "wish_give") if n not in b.lay]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1

    # 1. five owners
    sounds, recs = [], []
    for owner, machine in OWNERS:
        parts, rec, cell = wide_parts(owner, machine, {3: spell({OURS: b"ours %04x" % owner}),
                                                       THEIRS: spell({1: b"theirs"})})
        b.disk.put(CELL0 + xxh32(rec, 0x57495348) % CELLS, cell)
        sounds.append(b.over(parts))
        recs.append(rec)
    tracks = list(range(2, 2 + len(sounds)))
    for t, s in zip(tracks, sounds):
        b.load(t, s)
    types = [b.type_of(t) for t in tracks]
    check("1 LOAD: each wide sound is on our unknown machine (50)", types == [UNKNOWN] * len(tracks), str(types))
    wides = [b.wide(t) for t in tracks]
    check("1 ... and its entry holds its byte", wides == [s[TYPE_STORED] for s in sounds], str([hex(x) for x in wides]))
    early = [b.save(t) for t in tracks]
    check("1 SAVE at once, the records not read yet: the 359 bytes as loaded", early == sounds,
          "; ".join(filter(None, map(differ, early, sounds))))
    b.ui_pass(len(tracks) + 1)
    got = [b.record(t) for t in tracks]
    check("1 the UI pass read the five records", got == recs and b.u32("wish_missing") == 0,
          f"{[g == r for g, r in zip(got, recs)]}, missing {b.u32('wish_missing')}")
    late = [b.save(t) for t in tracks]
    check("1 SAVE with the records in: the same bytes", late == sounds, "; ".join(filter(None, map(differ, late, sounds))))
    check("1 the sound beside them, on ANALOG 2, saved as before", b.type_of(1) == CONTROL and b.save(1) == b.ctrl)

    # 2. no link
    bare = bytearray(b.ctrl)
    bare[TYPE_STORED] = 0xC5
    b.load(7, bytes(bare))
    got = b.save(7)
    check("2 a wide sound with no link: 50, and its bytes back", b.type_of(7) == UNKNOWN and got == bytes(bare),
          differ(got, bytes(bare)))

    # 3. edited
    b.write(SCRATCH + 0x400, b"new")
    r = b.call("wish_put", b.sound(3), OURS, SCRATCH + 0x400, 3)
    edited = b.save(3)
    _o, rec3, cell3 = wide_parts(*OWNERS[1], {3: spell({OURS: b"new"}), THEIRS: spell({1: b"theirs"})})
    check("3 a field of ours changed: the byte the same, another link", r == 0 and edited == b.over(_o)
          and edited != sounds[1], differ(edited, b.over(_o)))
    check("3 ... WTYPE and the other firmware's section still in its record", b.record(3) == rec3)
    b.ui_pass(2)
    check("3 ... and its cell written as the reference spells it",
          b.disk.get(CELL0 + xxh32(rec3, 0x57495348) % CELLS) == cell3)
    sounds[1] = edited
    tracks.append(7)
    sounds.append(bytes(bare))

    # 4. the kit
    kbuf = SCRATCH + 0x1000
    b.write(kbuf, bytes(KIT_STORED))
    b.call(KIT_SAVE, kbuf, KIT, 1)
    kit = b.mem(kbuf, KIT_STORED)

    def stored_in(k: bytes, t: int) -> bytes:
        return k[KIT_SOUNDS + STORED * t:KIT_SOUNDS + STORED * (t + 1)]
    # (stock's kit saver writes some bytes its sound saver alone leaves: the control on track 1 says which)
    own = [k for k in range(STORED) if stored_in(kit, 1)[k] != b.ctrl[k]]
    in_kit = [bytes(stored_in(kit, 1)[k] if k in own else s[k] for k in range(STORED)) for s in sounds]
    check("4 the kit saved by stock: the wide sounds' bytes in it", [stored_in(kit, t) for t in tracks] == in_kit
          and TYPE_STORED not in own and not {at + k for at in LANE.values() for k in (0, 1)} & set(own),
          f"the saver's own bytes {own}; " + "; ".join(filter(None, (differ(stored_in(kit, t), s)
                                                                    for t, s in zip(tracks, in_kit)))))
    b.call(KIT_LOAD, KIT, kbuf)
    again = [b.save(t) for t in tracks]
    check("4 ... loaded over itself: the same", again == sounds, "; ".join(filter(None, map(differ, again, sounds))))
    b.call(KIT_LOAD, KIT + KIT_BYTES, kbuf)
    other = [b.save(t, kit=1) for t in tracks]
    check("4 ... and loaded into kit 2: the same from there", other == sounds,
          "; ".join(filter(None, map(differ, other, sounds))))

    # 5. the lock taken
    lost0, saved0 = b.u32("wish_reentered"), b.u32("wish_save_busy")
    b.write(b.lay["wish_busy"], b"\x80")
    held = [b.save(t) for t in tracks]
    b.load(8, sounds[2])
    b.load(9, bytes(bare))
    now = [b.save(8), b.save(9)]
    b.call("wish_give")
    then = [b.save(8), b.save(9)]
    check("5 the lock taken: SAVE gives the same bytes", held == sounds, "; ".join(filter(None, map(differ, held, sounds))))
    check("5 ... a LOAD and its SAVE before the holder let go, and after", now == then == [sounds[2], bytes(bare)],
          "; ".join(filter(None, [differ(now[0], sounds[2]), differ(now[1], bytes(bare)), differ(then[0], sounds[2])])))
    busy, refused = b.u32("wish_save_busy") - saved0, b.u32("wish_reentered") - lost0
    check("5 ... each such save went the busy way (one take refused each and one for each LOAD's look at its machine's "
          "slot, no queued op dropped, none lost)",
          busy == len(tracks) + 2 and refused == busy + 2 and b.u32("wish_save_lost") == 0,
          f"busy {busy}, refused {refused}, lost {b.u32('wish_save_lost')}")

    # 6. another machine, and the first one back
    b.write(b.sound(2) + TYPE_LIVE, bytes([CONTROL]))
    on_a2 = b.save(2)
    b.write(b.sound(2) + TYPE_LIVE, bytes([UNKNOWN]))
    back = b.save(2)
    check("6 another machine on it: saved as that one; 50 back: the wide byte again",
          on_a2[TYPE_STORED] == CONTROL and back == sounds[0], f"{on_a2[TYPE_STORED]} {differ(back, sounds[0])}")

    # 7. USES
    uses = SCRATCH + 0x600

    def uses_50() -> int:
        self_ = b.mem(uses, 16)
        return self_[UNKNOWN >> 3] >> (7 - (UNKNOWN & 7)) & 1
    b.write(uses, bytes(0x200))
    b.call("wish_project_uses", uses)
    none = uses_50()
    narrow = bytearray(b.ctrl)
    narrow[TYPE_STORED] = UNKNOWN
    b.load(10, bytes(narrow))
    b.call("wish_project_uses", uses)
    check("7 USES names no type 50 for the wide sounds, and does for a sound on our retired 50", (none, uses_50()) == (0, 1),
          f"{none} {uses_50()}")
    check("7 ... whose own byte is 50 again", b.save(10) == bytes(narrow))

    # 8. the voices
    for t in (1, *tracks):
        b.call(TRACK_SYNC, b.sound(t), t)
    voice = b.mem(VOICES, VOICE * 16)
    got8 = [voice[VOICE * t] for t in (1, *tracks)]
    check("8 stock's copy of each sound into its voice: 50 on the wide tracks, 51 on the control", got8 == [CONTROL]
          + [UNKNOWN] * len(tracks), str(got8))

    lamps_in(b, sounds, tracks)

    # 9.
    fl = faults(b.machine)
    check("9 no fault", not fl, str(fl[:3]))
    check("9 the table never full, no sound's byte lost but 12.'s", b.u32("wish_full") == 0 and b.u32("wish_wide_lost") == 1)
    check("9 the driver's stubs saw no error", not b.state.get("errors"), str(b.state.get("errors"))[:200])
    report["counters"] = {k: b.u32(k) for k in ("wish_wide_in", "wish_wide_out", "wish_wide_lost", "wish_save_busy",
                                                "wish_reentered")}
    if a.png_dir:
        import emu_genie_type as GT
        GT.msel_question(a, report, UNKNOWN)
        failures.extend(GT.failures)
        for n in GT.passed + GT.failures:
            report["checks"][f"10 {n}"] = {"ok": n in GT.passed, "detail": ""}
    report["ok"], report["failures"] = not failures, failures
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    print("PASS: a wide sound is saved as it was loaded" if not failures else "FAIL: " + "; ".join(failures[:5]))
    return 0 if not failures else 1


if __name__ == "__main__":
    os.environ.setdefault("DNFW_EMU_FLAGS", json.dumps({"weakptr": False}))
    raise SystemExit(main())
