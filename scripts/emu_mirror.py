"""The working project's mirror: every machine type survives SAVE then LOAD (v0.81).

    DT2_SECTIONS=../sec112 ../digikit/.venv/bin/python -u scripts/emu_mirror.py \\
        --build out/mirror-build --snapshot SNAP --scenario roundtrip [--stock] [--json out.json]

up085: OS 1.12's addresses (scripts/port_os112.py from upstream's 1.11, A() unwrapped: this tree has no dnfw.osport);
the gate runs it from the stock-booted ui1200M snapshot, as the jump step.

**Why** (QA, 2026-12-02, docs/research/storage/poweron-restore.md): a tester's active project came back from
power-on with its machines reset to FM TONE and its patterns intact. Power-on never reads the
+Drive: it restores the working project from the MIRROR, a RAM image (`0x405ce96c`, 0xc4b114
bytes with its header) that the power-fail routine dumps to one of two eMMC banks. The image is
written by the serialiser `0x400e15f8(image, project, 0, -1, progress)` and read back by
`0x400e2be6(project, image, &converted)` (checks, then the deserialiser `0x400e18e6`). A sound
whose stored version is not 3, a kit whose version is not 4 or whose tail magic is missing, or a
type outside the LOAD bound comes back as a default FM TONE sound. The emulator has no eMMC, so
the dump and the bank read are out of reach; what the mod could break -- SAVE and LOAD
disagreeing about a sound -- is here.

**roundtrip.** On the booted snapshot with the build installed:

1. serialise the live project into the mirror (a valid image to start from);
2. in the image, give the 32 track sounds of kits 0 and 1 the types -1, 0..TYPES_LAST (stock: -1,
   0..4), cycling (1.12, up085: as many kits of 16 sounds as the types need, 64 sounds for ours' -1..57);
   2026-12-18: and, for ours, the wide types' bytes WIDE (no link: another firmware's or a lamp's machine, kept as it is);
3. restore it into the live project with `0x400e2be6`, counting the default constructors
   (`0x400e7fca` kit sound, `0x400e71a8` kit, `0x400e7eb0` sound): there must be none;
4. clear those type bytes in the image and serialise again: each must hold its type once more,
   with its version long 3, and the kits' version 4 and tail magic `bacef00c`.

The stock image is the control: the same steps with types -1..4.

2026-12-27 (2.1): a build whose LOAD converts dn2mk2's Monomachine sounds (csrc/wishes/mk2.c `mk2_type`,
docs/design/system/dn2mk2-projects.md) restores types 7, 14, 15 and 16 (dn2mk2's DPRO WAVE, DDRW, DENS and VO-6; RETIRED
here since 2026-11-11) as MONOMACHINE (6) on that engine, by design: step 4 wants 6 for them, with ENGN on their engine
in the re-serialised record. Every other type must still come back as itself.

**type.** A machine change reaches the mirror only through a queued job (`Sound::updateMirror`
with no info: the setter `0x4004cc08` writes the live type, then queues `SAVE(mirror, sound)`,
body `0x4004af2c`); a parameter edit is written at once. Here: MACHINE SEL's own commit
`0x40031880(app + 0xF4, track, type, 1, 1)` on track 0 (a stock type) and track 1 (one of ours),
then the UI run on: the active kit's record in the mirror must hold each type, version 3, and no
other kit record may change. `--block-save` makes the job's body return at once: the negative
control, which must fail.
"""

from __future__ import annotations


import argparse
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from emulib.image import differences                    # noqa: E402
from emulib.machine import Machine                      # noqa: E402
from emu_project_load import call                       # noqa: E402
from emulib import bounded                              # noqa: E402

PROJECT = 0x41219970              # the live project (the boot's, 0x400bb428)
IMAGE = 0x405CE96C                # the mirror
SERIALISE = 0x400E15F8            # (image, project, 0, -1, progress)
RESTORE = 0x400E2BE6              # (project, image, &converted) -> ok
FAULT_REPORTER = 0x4011ED4A
APP = 0x4018AC5A                  # the app singleton (built on first use)
COMMIT = 0x40031880               # MACHINE SEL's commit (model, track, type, 1, 1)
MIRROR_SAVE_JOB = 0x4004AF2C      # the queued job's body: SAVE(mirror record, sound)
STACK_TOP, SENTINEL = 0x46A20000, 0x46A20400
DEFAULTS = {0x400E7FCA: "kit sound default", 0x400E71A8: "kit default",
            0x400E7EB0: "sound default", 0x400E78A4: "pattern default"}

KITS_AT, KIT_BYTES = 0xAE0200, 0x2A00
SOUND_AT, SOUND_BYTES = 0x3C, 0x167
TYPE_AT, SVER_AT = 244, 4
KIT_MAGIC_AT = 0x28AB
TRAILER_AT = 0xC4B000
WIDE = (0x80, 0xBF, 0xC0, 0xC1, 0xFE)      # wide machine types' bytes (csrc/wishes/wish.h WT_UNKNOWN)
WISH_RAM, WISH_MAP = 0x47280000, 0x500000   # the wishes record's table (a sound kept on such a byte has an entry)
MONOMACHINE = 6                             # dnfw.mnm.machines MONO_TYPE
MK2_ENGINES = {7: 1, 14: 2, 15: 3, 16: 4}   # dn2mk2's types LOAD turns into MONOMACHINE -> its engine (mk2.c mk2_type)
ENGN_AT = 102                               # ENGN's value (0..100) in a stored record: page 1 H, the live slot 29 (measured
                                            # 2026-12-27 on the four converted records: 30, 50, 70, 90, each its engine's middle)


def sound_off(kit, track):
    return KITS_AT + KIT_BYTES * kit + SOUND_AT + SOUND_BYTES * track


def guest(m, fn, *args, limit=60_000_000):
    """FN(ARGS) from the harness, the interrupted context's registers kept -> d0"""
    from unicorn import m68k_const as K
    uc = m.uc
    regs = [getattr(K, f"UC_M68K_REG_{r}{i}") for r in "DA" for i in range(8)]
    saved = [uc.reg_read(r) for r in regs]
    pc0, sr0 = uc.reg_read(K.UC_M68K_REG_PC), uc.reg_read(K.UC_M68K_REG_SR)
    sp = STACK_TOP - 0x200
    m.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x & 0xFFFFFFFF) for x in args))
    m.write(SENTINEL, bytes.fromhex("4e714e71"))
    uc.reg_write(K.UC_M68K_REG_A7, sp)
    bounded.run(uc, m.m, fn, SENTINEL, limit)
    d0 = uc.reg_read(K.UC_M68K_REG_D0)
    for r, v in zip(regs, saved):
        uc.reg_write(r, v)
    uc.reg_write(K.UC_M68K_REG_PC, pc0)
    uc.reg_write(K.UC_M68K_REG_SR, sr0)
    m.pc = pc0
    return d0


def kit_types(m):
    """{(kit, track): (type byte, version)} for all 129 kit records of the mirror"""
    blob = m.read(IMAGE + KITS_AT, KIT_BYTES * 129)
    out = {}
    for k in range(129):
        for t in range(16):
            o = KIT_BYTES * k + SOUND_AT + SOUND_BYTES * t
            out[(k, t)] = (blob[o + TYPE_AT], struct.unpack(">I", blob[o + SVER_AT:o + SVER_AT + 4])[0])
    return out


def scenario_type(m, a, last):
    from emulib.panel import Panel          # noqa: PLC0415
    if a.block_save:
        m.write(MIRROR_SAVE_JOB, bytes.fromhex("4e75"))     # rts: the job does nothing
        m.flush()
    panel = Panel(m, png_dir=a.png_dir or "out/mirror-screens")
    panel.settle(20_000_000)
    before = kit_types(m)
    app = guest(m, APP)
    panel.settle(5_000_000)
    plan = [(0, 3), (1, 2 if a.stock else last)]
    res = {"plan": plan, "app": app}
    for tr, ty in plan:
        guest(m, COMMIT, app + 0xF4, tr, ty, 1, 1)
        panel.settle(20_000_000)
    after = kit_types(m)
    changed = {k: (before[k], after[k]) for k in after if after[k] != before[k]}
    res["changed"] = [[k[0], k[1], list(v[0]), list(v[1])] for k, v in sorted(changed.items())]
    kits = sorted({k for k, _ in changed})
    held = {}
    for tr, ty in plan:
        hits = [k for k in range(129) if after[(k, tr)] == (ty & 0xFF, 3) and before[(k, tr)][0] != ty & 0xFF]
        held[tr] = hits
    res["held"] = {str(t): h for t, h in held.items()}
    res["kits_changed"] = kits
    res["ok"] = (len(kits) == 1 and all(held[tr] == kits for tr, _ in plan)
                 and len(changed) == len(plan))
    return res


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--scenario", default="roundtrip", choices=("roundtrip", "type"))
    p.add_argument("--stock", action="store_true", help="install nothing: the control")
    p.add_argument("--types-last", type=int, default=None, help="the build's last type (default: dnfw's)")
    p.add_argument("--json", default=None)
    p.add_argument("--block-save", action="store_true", help="type: the mirror's SAVE job does nothing (negative)")
    p.add_argument("--png-dir", default=None)
    a = p.parse_args()

    m = Machine(a.snapshot)
    uc = m.uc
    from unicorn import UC_HOOK_CODE, UcError
    stock = open(os.path.join(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin"), "rb").read()
    snap_img = pathlib.Path(a.snapshot + ".section_3_MAIN_OS.bin")
    if snap_img.exists():                  # the snapshot was booted on a build of its own: back to stock
        m.apply([(va, stock[va - 0x40000400:va - 0x40000400 + len(b)])
                 for va, b in differences(stock, snap_img.read_bytes()) if va + len(b) <= 0x40000400 + len(stock)])
    as_mono: dict[int, int] = {}
    if a.stock:
        last = 4 if a.types_last is None else a.types_last   # a larger one: the negative control
    else:
        lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
        if "mk2_type" in lay:               # (the tree's code is the build's: code-fresh, rebuild)
            as_mono = dict(MK2_ENGINES)
            from dnfw.perc.program import MONO_THRESHOLDS as thresholds
        image = (pathlib.Path(a.build) / "section_3_MAIN_OS.bin").read_bytes()
        m.apply(differences(stock, image))
        if len(image) > len(stock):
            from dnfw.mods import platform      # noqa: PLC0415
            for va, blob in platform.emu_runtime(image):
                m.write(va, blob)
        if a.types_last is not None:
            last = a.types_last
        else:
            from dnfw.waverider import coldfire  # noqa: PLC0415
            last = coldfire.STORED_LAST
    for page in range(WISH_RAM & ~0xFFFFF, WISH_RAM + WISH_MAP, 0x100000):
        try:
            uc.mem_map(page, 0x100000)
        except UcError:                     # (the snapshot holds it already)
            pass
    m.flush()

    counts: dict[str, int] = {}
    faults: list[str] = []

    def dflt(addr, name):
        def hit(u, address, size, user):
            counts[name] = counts.get(name, 0) + 1
        uc.hook_add(UC_HOOK_CODE, hit, begin=addr, end=addr)
    for addr, name in DEFAULTS.items():
        dflt(addr, name)

    def fault(u, address, size, user):
        faults.append("EXCEPTION")
        u.emu_stop()
    uc.hook_add(UC_HOOK_CODE, fault, begin=FAULT_REPORTER, end=FAULT_REPORTER)

    def rd(off, n):
        return m.read(IMAGE + off, n)

    res: dict = {"scenario": a.scenario, "stock": a.stock, "types_last": last}
    if a.scenario == "type":
        try:
            res.update(scenario_type(m, a, last))
        except UcError as exc:
            faults.append(f"UcError {exc}")
            res["ok"] = False
        res["ok"] = res.get("ok", False) and not faults
        res["faults"] = faults
        line = json.dumps(res)
        print(f"emu_mirror {a.scenario}: {line}")
        if a.json:
            pathlib.Path(a.json).write_text(line)
        return 0 if res["ok"] else 1
    progress = m.alloc(64)
    convp = m.alloc(16)
    try:
        call(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress)
        res["image_ok"] = (rd(0, 4).hex() == "beefbace" and rd(TRAILER_AT, 4).hex() == "bacef00c")
        types = [-1] + list(range(0, last + 1)) + ([] if a.stock else list(WIDE))
        # up085 (1.12): ours has more types than 32 sounds (-1..TYPES_LAST, 59 at 1.0.1): as many kits of 16 sounds
        # as every type needs, at least kits 0 and 1 (upstream's 32 sounds, types cycling)
        n_snd = max(32, -(-len(types) // 16) * 16)
        want = {}
        for i in range(n_snd):
            kit, tr = divmod(i, 16)
            t = types[i % len(types)]
            want[(kit, tr)] = t
            m.write(IMAGE + sound_off(kit, tr) + TYPE_AT, bytes([t & 0xFF]))
        res["types"] = sorted(set(want.values()))
        res["sounds"] = n_snd
        m.write(convp, bytes(16))
        m.flush()
        ok = call(m, RESTORE, PROJECT, IMAGE, convp)
        res["restore_ok"] = ok & 0xFF
        res["converted"] = m.read(convp, 1)[0]
        res["defaults_after_restore"] = dict(counts)
        for (kit, tr) in want:
            m.write(IMAGE + sound_off(kit, tr) + TYPE_AT, b"\x55")
        m.flush()
        call(m, SERIALISE, IMAGE, PROJECT, 0, 0xFFFFFFFF, progress)
        bad = []
        res["as_mono"] = sorted(as_mono)
        for (kit, tr), t in want.items():
            back = MONOMACHINE if t in as_mono else t
            got = rd(sound_off(kit, tr) + TYPE_AT, 1)[0]
            ver = struct.unpack(">I", rd(sound_off(kit, tr) + SVER_AT, 4))[0]
            if got != (back & 0xFF) or ver != 3:
                bad.append({"kit": kit, "track": tr, "want": back, "got": got - 256 if got > 127 else got, "ver": ver})
            elif t in as_mono:                  # MONOMACHINE on dn2mk2's engine (dnfw.perc.program MONO_THRESHOLDS)
                engn = rd(sound_off(kit, tr) + ENGN_AT, 1)[0]
                engine = sum(engn >= th for th in thresholds)
                if engine != as_mono[t]:
                    bad.append({"kit": kit, "track": tr, "want": back, "got": got, "ver": ver,
                                "engine": engine, "want_engine": as_mono[t], "engn": engn})
        kits = []
        for kit in range(n_snd // 16):
            kv = struct.unpack(">I", rd(KITS_AT + KIT_BYTES * kit + 4, 4))[0]
            mg = rd(KITS_AT + KIT_BYTES * kit + KIT_MAGIC_AT, 4).hex()
            kits.append({"version": kv, "magic": mg})
        res.update(bad=bad, kits=kits, defaults=dict(counts))
        res["ok"] = (res["image_ok"] and res["restore_ok"] == 1 and res["converted"] == 0
                     and not counts and not bad and not faults
                     and all(k["version"] == 4 and k["magic"] == "bacef00c" for k in kits))
    except UcError as exc:
        faults.append(f"UcError {exc}")
        res["ok"] = False
    res["faults"] = faults
    line = json.dumps(res)
    print(f"emu_mirror {a.scenario}: {line}")
    if a.json:
        pathlib.Path(a.json).write_text(line)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
