"""A preset loaded into a track sets the whole track, in the ColdFire emulator: the gate step `presetload`.

    emu_preset_load.py --build BUILD.syx --snapshot SNAP --work DIR

The User (2026-12-22): "a preset, unless i am wrong, load/set the whole track". What a sound carries beside stock's bytes
lives in its wishes record (csrc/wishes/wish.h): ENV2 (WT_MX_ENV), FX 1/3's swaps (WT_FX1, FX page 1's A/B/C) and, since
2026-12-22, the track's INSERT 1/2 (WT_INS, csrc/inserts/snd.c). A preset load must set them from the preset, and clear
them when the preset carries none.

Stock's way, measured here: PRESET, YES (the menu's LOAD), DOWN, YES. The list loads the highlighted preset into a preview
sound of its own (0x4012f422 -> the stored -> live loader 0x400dd34e, our wish_load: the preview gets the preset's record),
and its YES copies that sound's 1,163 bytes over the track's through stock's memcpy (our wish_copy: the track gets the
preview's record, or none). The step logs both (the loader's live sounds, the stub's copies onto the track's sound).

The emulated +Drive holds stock's presets only (no record). For the preset that carries fields, the stored sound the
loader reads is given a link to a record of ours as it is read (its lane, stored bytes 36..85, as our SAVE writes it for a
donor sound with those fields): a preset saved by Wishes, as the list reads it.

On the build and its own snapshot, from a SYN page, track T the UI track (D a donor track):
 0. control: T given ENV2, the swaps (FUZZ, -, TAPE) and the inserts (INSERT 1 DIST, MIX 90, K1 70; INSERT 2 OFF);
    600 ticks with no load: all unchanged (the record, fxs_pick, ins_sel and the knobs);
 1. a stock preset (no record) loaded over it: ENV2 and the swaps gone from T's record, fxs_pick all stock, both inserts
    OFF (ins_sel 0) and T's record holds no inserts field;
 2. a preset carrying ENV2', the swaps (-, HARM, SUB) and INSERT 1 TAPE MIX 100: T's record holds them, fxs_pick and
    ins_sel / the knobs follow;
 3. (inserts) T's inserts edited by hand after the load (INSERT 1 to FUZZ): the field follows the track once the knobs
    settle; SAVE of T's sound carries it (LOADed into another track O: O's record and track hold it);
 4. (inserts) an old project (store.c's record without the 'SND1' mark: store.c hands its inserts to ins_snd_import):
    track U's INSERT 1 DIST goes into every kit's sound U that has no field (129 kits), kit 5's own field (FUZZ) kept,
    a track with no insert left alone; the live track U takes DIST;
 and no fault. Exit 0 and "PRESET LOAD OK" when every fact holds (WORK/presetload.json, PNGs).
"""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_long_keys as LK  # noqa: E402  (its taps, keys and rig)
import emu_mix_overview as MO  # noqa: E402
import emu_preset_double as PD  # noqa: E402  (stock's PRESET / KIT menu)

PRESET, YES, NO, DOWN = LK.PRESET, LK.YES, LK.NO, (1, 5)
SOUND = 1163
LOADER = 0x400DD34E                      # stock 1.12: the stored -> live sound loader (live, stored)
SAVE = 0x400DD80A                        # ... and live -> stored (stored, live, 0)
STORED = 359
LANE0, LANE1 = 36, 86                    # the lane our link lives in (wish.h WL_STORED(4) .. WL_STORED(28) + 2)
BUF = 0x46FFF000                         # scratch: the sample mirror's last bytes (unused in this run)
ST_DONOR, ST_T, FBUF = BUF, BUF + 0x200, BUF + 0x400
WT_MX_ENV, WT_FX1, WT_INS = 0x0011, 0x0016, 0x001C
SETTLE = 1000
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


class Track:
    def __init__(self, r, lay: dict):
        self.r, self.m, self.lay = r, r.m, lay

    def sound(self, t: int) -> int:
        return self.m.long(LK.KIT_PTR) + 52 + SOUND * t

    def call(self, name_or_va, *args) -> int:
        fn = self.lay[name_or_va] if isinstance(name_or_va, str) else name_or_va
        return MO.EM.guest(self.m, fn, *args) & 0xFFFFFFFF

    def get(self, t: int, tag: int, n: int = 32):
        k = self.call("wish_get", self.sound(t), tag, FBUF, n)
        k = k - (1 << 32) if k & 0x80000000 else k
        return tuple(self.m.read(FBUF, k)) if k >= 0 else None

    def put(self, t: int, tag: int, v: bytes) -> int:
        self.m.write(FBUF, bytes(v))
        self.m.flush()
        k = self.call("wish_put", self.sound(t), tag, FBUF, len(v))
        return k - (1 << 32) if k & 0x80000000 else k

    def picks(self, t: int):
        return tuple(self.m.read(self.lay["fxs_pick"] + 3 * t, 3))

    def ins(self, t: int):
        """(INSERT 1's record, INSERT 2's): type, MIX, K1..K6 as ins_record gives them; None without ins_record"""
        if "ins_record" not in self.lay:
            return None
        out = []
        for j in (0, 1):
            self.call("ins_record", t, j, FBUF)
            out.append(tuple(self.m.read(FBUF, 8)))
        return tuple(out)

    def set_ins(self, t: int, j: int, rec: bytes) -> None:
        """slot (T, J) set as a project load would (ins_set_record), then ins_loaded; the knobs' edit count moved, as
        the UI's would be"""
        self.m.write(FBUF, bytes(rec))
        self.m.flush()
        self.call("ins_set_record", t, j, FBUF)
        self.call("ins_loaded")
        e = self.lay["ins_edits"]
        self.m.write(e, struct.pack(">I", (self.m.long(e) + 1) & 0xFFFFFFFF))
        self.m.flush()


def stock_load(r) -> None:
    """PRESET, YES (the menu's LOAD), DOWN, YES: the next row's preset into the UI track"""
    LK.tap(r, PRESET, 60)
    r.ticks(SETTLE)
    PD.menu_cursor(r, 0)
    r.ticks(SETTLE)
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    LK.tap(r, DOWN, 40)
    r.ticks(300)
    LK.tap(r, YES, 60)
    r.ticks(SETTLE)
    LK.tap(r, NO, 60)                    # the menu closed
    r.ticks(SETTLE)


def run(a, work: pathlib.Path, lay: dict) -> None:
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7
    r = LK.rig(a.build, a.snapshot, work, lay)
    m, uc = r.m, r.m.uc
    X = Track(r, lay)
    seen = {"loads": [], "copies": [], "lane": None}

    def at_loader(uc_, ad, sz, us):
        sp = uc.reg_read(UC_M68K_REG_A7)
        live, stored = struct.unpack(">II", bytes(uc.mem_read(sp + 4, 8)))
        seen["loads"].append(live)
        if seen["lane"] is not None and stored != ST_DONOR and stored != ST_T:
            uc.mem_write(stored + LANE0, seen["lane"])          # a preset saved by Wishes, as the list reads it

    def at_copy(uc_, ad, sz, us):
        sp = uc.reg_read(UC_M68K_REG_A7)
        dst, src, n = struct.unpack(">III", bytes(uc.mem_read(sp + 4, 12)))
        if n == SOUND:
            seen["copies"].append((dst, src))
    uc.hook_add(UC_HOOK_CODE, at_loader, begin=LOADER, end=LOADER)
    uc.hook_add(UC_HOOK_CODE, at_copy, begin=lay["wish_memcpy_stub"], end=lay["wish_memcpy_stub"])
    m.flush()
    LK.to_syn(r)
    t = m.read(LK.UI_TRACK, 1)[0] & 15
    d = (t + 1) & 15
    has_ins = "ins_record" in lay and "ins_snd_poll" in lay

    # the donor: a sound with ENV2', the swaps (-, HARM, SUB) and INSERT 1 TAPE: SAVEd, its lane is the preset's link
    env_d, fx_d = bytes([5, 6, 7, 100, 9, 0, 1, 0]), bytes([0, 6, 9])
    ins_d = bytes([2, 100, 70, 64, 64, 64, 64, 64] + [0, 127] + [0] * 6)
    rc = [X.put(d, WT_MX_ENV, env_d), X.put(d, WT_FX1, fx_d)]
    if has_ins:
        rc.append(X.put(d, WT_INS, bytes([1]) + ins_d))
    m.write(ST_DONOR, bytes(STORED))
    m.flush()
    X.call(SAVE, ST_DONOR, X.sound(d), 0)
    lane = bytes(m.read(ST_DONOR + LANE0, LANE1 - LANE0))
    fact("the donor's fields put and SAVEd: its stored sound holds a link ('W')", rc == [0] * len(rc) and lane[0] == 0x57,
         f"puts {rc} lane {lane[:4].hex()}")

    # 0. T given ENV2, the swaps, the inserts; the control: nothing changes with no load
    env_t, fx_t = bytes([20, 30, 40, 50, 60, 1, 1, 0]), bytes([1, 0, 2])
    ins_t = bytes([10, 90, 70, 64, 64, 64, 64, 64])
    rc = [X.put(t, WT_MX_ENV, env_t), X.put(t, WT_FX1, fx_t)]
    if has_ins:
        X.set_ins(t, 0, ins_t)
        X.set_ins(t, 1, bytes([0, 127, 0, 0, 0, 0, 0, 0]))
    r.ticks(600)
    before = (X.get(t, WT_MX_ENV), X.get(t, WT_FX1), X.picks(t), X.ins(t))
    fact("0. T set: ENV2 and the swaps in its record, fxs_pick (FUZZ, -, TAPE)",
         rc == [0, 0] and before[0] == tuple(env_t) and before[1] == tuple(fx_t) and before[2] == (1, 0, 2),
         f"puts {rc} {before}")
    if has_ins:
        fact("0. T's INSERT 1 DIST MIX 90 K1 70, INSERT 2 OFF; the record's inserts field follows the track",
             before[3][0][:3] == (10, 90, 70) and before[3][1][0] == 0
             and (X.get(t, WT_INS) or (0,))[1:9] == tuple(before[3][0]), f"{before[3]} field {X.get(t, WT_INS)}")
    r.ticks(600)
    after = (X.get(t, WT_MX_ENV), X.get(t, WT_FX1), X.picks(t), X.ins(t))
    fact("0. control: 600 ticks with no load, all unchanged", after == before, f"{before} -> {after}")

    # 1. a stock preset over it
    n_l, n_c = len(seen["loads"]), len(seen["copies"])
    stock_load(r)
    r.shot("stock_loaded")
    snd = X.sound(t)
    loads, copies = seen["loads"][n_l:], seen["copies"][n_c:]
    onto = [s for (dd, s) in copies if dd == snd]
    print(f"  path: loader into {[hex(x) for x in loads]}; 1,163-byte copies onto T's sound from {[hex(x) for x in onto]}"
          f" (T's sound {snd:#x})", flush=True)
    fact("1. the list's YES: stock's memcpy of the preview sound over T's (the loader never writes T's sound itself)",
         bool(onto) and onto[-1] in loads and snd not in loads, f"loads {loads} onto {onto}")
    got = (X.get(t, WT_MX_ENV), X.get(t, WT_FX1), X.picks(t), X.ins(t))
    fact("1. a stock preset (no record) loaded: ENV2 gone from T's record", got[0] is None, f"{got[0]}")
    fact("1. ... the swaps gone (no field), fxs_pick all stock", got[1] is None and got[2] == (0, 0, 0), f"{got[1]} {got[2]}")
    if has_ins:
        fact("1. ... both inserts OFF, no inserts field", got[3][0][0] == 0 and got[3][1][0] == 0 and X.get(t, WT_INS) is None,
             f"{got[3]} field {X.get(t, WT_INS)}")

    # 2. a preset carrying ENV2', the swaps and INSERT 1 TAPE
    seen["lane"] = lane
    stock_load(r)
    seen["lane"] = None
    r.shot("wishes_loaded")
    got = (X.get(t, WT_MX_ENV), X.get(t, WT_FX1), X.picks(t), X.ins(t))
    fact("2. a preset with ENV2' loaded: T's record holds it", got[0] == tuple(env_d), f"{got[0]}")
    fact("2. ... the swaps (-, HARM, SUB): the field and fxs_pick", got[1] == tuple(fx_d) and got[2] == tuple(fx_d),
         f"{got[1]} {got[2]}")
    if has_ins:
        fact("2. ... INSERT 1 TAPE MIX 100 K1 70, INSERT 2 OFF: the track's inserts set from the preset",
             got[3][0] == tuple(ins_d[:8]) and got[3][1][0] == 0, f"{got[3]}")

    # 3. (inserts) edited by hand: the field follows; SAVE carries it
    if has_ins:
        X.set_ins(t, 0, bytes([1, 80, 33, 64, 64, 64, 64, 64]))
        r.ticks(SETTLE)
        f = X.get(t, WT_INS)
        fact("3. INSERT 1 turned to FUZZ by hand: T's record's field follows once the knobs settle",
             f is not None and f[1:4] == (1, 80, 33), f"{f}")
        m.write(ST_T, bytes(STORED))
        m.flush()
        X.call(SAVE, ST_T, X.sound(t), 0)
        o = (t + 5) & 15                                        # (T keeps its record: the load finds it by its hash, as
        X.call(LOADER, X.sound(o), ST_T)                        # emu_fx1_swap.py's step 6, with no +Drive read)
        r.ticks(SETTLE)
        g = X.get(o, WT_INS)
        fact("3. SAVE of T's sound carries the field: LOADed into track O, its record and the track hold FUZZ",
             g is not None and g[1:4] == (1, 80, 33) and (X.ins(o) or ((0,),))[0][:3] == (1, 80, 33), f"{g} {X.ins(o)}")
        old_project(X, r, lay, t)


def old_project(X: Track, r, lay: dict, t: int) -> None:
    """4. store.c's import of an old project's record (ins_snd_import), into the kits in RAM"""
    m = X.m
    kit0, kit_bytes = 0x4210D08C, 23921                 # wish.h WISH_KIT0, WISH_KIT_BYTES
    k_live = (m.long(LK.KIT_PTR) - kit0) // kit_bytes
    u, v = (t + 2) & 15, (t + 3) & 15
    k_own = 5 if k_live != 5 else 6

    def at(k, tr):
        return kit0 + kit_bytes * k + 52 + SOUND * tr

    def fld(s):
        n = X.call("wish_get", s, WT_INS, FBUF, 32)
        n = n - (1 << 32) if n & 0x80000000 else n
        return tuple(m.read(FBUF, n)) if n >= 0 else None
    fuzz = bytes([1, 1, 80, 33, 64, 64, 64, 64, 64]) + bytes(8)
    m.write(FBUF, fuzz)
    m.flush()
    X.call("wish_put", at(k_own, u), WT_INS, FBUF, len(fuzz))
    dist = bytes([10, 90, 70, 64, 64, 64, 64, 64]) + bytes(8)
    rec = bytearray(256)
    rec[16 * u:16 * u + 16] = dist
    n0 = m.long(lay["ins_snd_imported"])
    m.write(FBUF + 0x100, bytes(rec))
    m.flush()
    X.call("ins_snd_import", FBUF + 0x100)
    r.ticks(SETTLE)
    got = [fld(at(k, u)) for k in range(129)]
    want = (1,) + tuple(dist)
    others = [k for k in range(129) if k != k_own and got[k] != want]
    fact("4. an old project's INSERT 1 DIST on track U: in every kit's sound U without a field (128 of 129)",
         not others and m.long(lay["ins_snd_imported"]) - n0 == 128, f"not imported in kits {others[:8]}; "
         f"imported {m.long(lay['ins_snd_imported']) - n0}")
    fact("4. ... kit 5's own field (FUZZ) kept; track V (no insert) left without a field",
         got[k_own] == tuple(fuzz) and fld(at(k_live, v)) is None, f"{got[k_own]} {fld(at(k_live, v))}")
    fact("4. ... the live track U takes DIST", (X.ins(u) or ((0,),))[0][:3] == (10, 90, 70), f"{X.ins(u)}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    missing = [k for k in ("wish_get", "wish_put", "wish_memcpy_stub", "fxs_pick", "wr_screen_obj") if k not in lay]
    if missing:
        print(f"PRESET LOAD FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        run(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
    gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "presetload.json").write_text(json.dumps({"facts": FACTS}, indent=1))
    print("PRESET LOAD OK" if good else "PRESET LOAD FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
