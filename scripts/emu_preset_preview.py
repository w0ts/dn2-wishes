"""2.0 load on use and stock's preset preview, in the ColdFire emulator: the gate step `pvlamp`.

    emu_preset_preview.py --build BUILD.syx --snapshot SNAP --work DIR [--expect-bug]

The User (2026-12-16, on the DN2): browsing presets on 2.0 played nothing. Measured first (a probe's
runs, docs/design/dsp-load/plugins.md 10.10): stock's LOAD PRESET list loads the highlighted preset into a sound of its
own at each cursor move (0x400f742c, into 0x400db5b0's double buffer at 0x42c64cd0) and plays it on the active track's
voices; the kit's sound, so lou.c's wanted set (the kit's 16 machine types), never changes. A preset whose machine is a
genie not in the pool played the silent stub. lou.c now wants the previewed preset's type while the list is on the
screen.

The emulated +Drive holds stock's presets only (FM machines), so the test makes one of them a MACHINEDRUM preset: once
the list has loaded library index MD_INDEX into its preview sound, that sound's machine byte (+0xDE) is set to 5, as a
MACHINEDRUM preset's would be (the step checks first that the sound written last is that preset). The units are emulib.loudsp's
(TRX-SD on 58, RECT, FLNG, POOLFILL, MACHINEDRUM's two parts on 5), and wr_ld is played by Python as there, from
lou.c's request page (lou_req) straight, the answer through lou_in, the link's periods advanced by hand.

On the build and its own snapshot, from a SYN page with every track on a stock FM machine:
 1. the list opened (PRESET, YES) and moved onto a stock preset: no request, the kit's 16 types unchanged;
 2. the cursor onto the MACHINEDRUM preset: lou_pv_type 5, one request LOADs MACHINEDRUM's part 0 then part 1, both
    LIVE; the kit's types unchanged (the preview is not the track's sound);
 3. the cursor onto the next (stock) preset: MACHINEDRUM no longer wanted: its parts UNLOADed, the pool empty;
 4. back onto it: LOADed again; then NO closes the list: UNLOADed, the pool empty, lou_pv_type -1;
 5. (2026-12-16; two lines since 2026-12-17, DSP RAM and LAMPS) the system meter's DSP RAM rows ([TEMPO] tapped twice): the pool empty: the
    lamp space 0 %, no bar, the whole memory the build's own use (dnfw.waverider.dspmem); the active track made a
    MACHINEDRUM one: both parts LIVE, the lamp figure and its bar the parts' bytes over the pool's blocks, rounded up, the
    whole memory's with them; the loader not serving: the lamp space "--", the whole memory the build's own use;
 and no fault. Exit 0 and "PRESET PREVIEW OK" when every fact holds (WORK/pvlamp.json, PNGs).
--expect-bug (a build without the fix): step 2 must make NO request (the bug as the User met it); "PRESET PREVIEW
BUG SHOWN" then.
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

PRESET, YES, NO = LK.PRESET, LK.YES, LK.NO
DOWN, UP = (1, 5), (1, 2)
KIT_PTR = 0x800052A0
LIB_LOAD = 0x4012F422                    # stock 1.12: the preset library's load (vtable + 12): (lib, index) on the stack
LIB_SINGLE = 0x44648940                  # the preset library (its index: 2048 entries of 36 B at +3628, the name at +8)
PV_BUF, PV_IDX = 0x42C64CD0, 0x42C64CCC  # stock 1.12: the two preview sounds, the index of the one written next
SOUND_TYPE = 0xDE
MD_TYPE, MD_INDEX = 5, 2                 # MACHINEDRUM (loudsp.MD_TYPE); the library index the test makes an MD preset
PAGE_AT = 0x46FFFF00                     # (the answer's scratch: the sample mirror's last bytes, unused in this run)
SETTLE = 400
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


class Dsp:
    """wr_ld played by Python (emulib.loudsp's checks), fed from lou.c's request page, answering through lou_in"""

    def __init__(self, r, lay: dict):
        from emulib import loudsp
        from dnfw.waverider import lou
        self.r, self.lay, self.lou = r, lay, lou
        self.d = loudsp.LouDsp(r.m, 0, 0)
        self.requests: list[list[tuple[int, int, int]]] = []
        self.periods = 0

    def _w(self, name: str, v: int) -> None:
        self.r.m.write(self.lay[name], struct.pack(">I", v & 0xFFFFFFFF))

    def answer(self) -> None:
        from dnfw.waverider import loader as LD
        u = [LD.OUT_TAG | 1 << 8 | LD.ST_DONE] + [h for w in self.d.page for h in (w & 0xFFFF, w >> 16)]
        self.r.m.write(PAGE_AT, struct.pack(f">{len(u)}H", *u))
        MO.EM.guest(self.r.m, self.lay["lou_in"], PAGE_AT)

    def serve(self) -> None:
        m, lay = self.r.m, self.lay
        if "lou_new" not in lay or not m.long(lay["lou_new"]):
            return
        n = m.long(lay["lou_req_n"])
        words = [m.long(lay["lou_req"] + 4 * k) for k in range(n)]
        self._w("lou_new", 0)                                   # (link.c's lou_take)
        base = self.lou.REQ_OFF // 4
        for k, w in enumerate(words):
            self.d.pool[base + k] = w
        got = self.lou.unpack(words)
        if got is not None and got[0] != self.d.done:
            self.requests.append([(o.kind, o.slot, o.unit) for o in got[1]])
        self.d._serve()
        self.d._check()
        self.answer()

    def pump(self, n: int) -> None:
        """N rounds: the UI 2 ticks, the link's clock 12 periods on, wr_ld served"""
        for _ in range(n):
            self.r.ticks(2)
            self.periods += 12
            self._w("smp_periods", self.r.m.long(self.lay["smp_periods"]) + 12)
            self.serve()

    def live(self) -> list[int]:
        return sorted(s.unit for s in self.d.slots.values())


def kit_types(r) -> list[int]:
    kit = r.m.long(KIT_PTR)
    return [struct.unpack(">b", bytes(r.m.read(kit + 52 + 1163 * t + SOUND_TYPE, 1)))[0] for t in range(16)]


def run(a, work: pathlib.Path, lay: dict) -> None:
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7
    from emulib import loudsp
    r = LK.rig(a.build, a.snapshot, work, lay)
    m, uc = r.m, r.m.uc
    seen = {"loads": []}

    def at_load(uc_, ad, sz, us):
        sp = uc.reg_read(UC_M68K_REG_A7)
        seen["loads"].append(struct.unpack(">I", bytes(uc.mem_read(sp + 8, 4)))[0])
    uc.hook_add(UC_HOOK_CODE, at_load, begin=LIB_LOAD, end=LIB_LOAD)
    m.flush()

    def pv_now() -> int:
        """the preview sound the list wrote last (lou.c pv_type's rule: the buffer the index no longer names)"""
        return PV_BUF + 1163 * (1 - (m.long(PV_IDX) & 1))

    def pv_name() -> bytes:
        return bytes(m.read(pv_now() + 4, 16)).split(b"\0")[0]
    # the units in (emulib.loudsp's), every track on a stock FM machine already (the snapshot's kit: types 0..2)
    for st in loudsp.unit_pokes(lay):
        _, va, hx = st.split(":")
        m.write(int(va, 16), bytes.fromhex(hx))
    m.flush()
    dsp = Dsp(r, lay)
    dsp.answer()                                 # wr_ld serving (ST 5), nothing LIVE
    LK.to_syn(r)
    dsp.pump(40)
    types0 = kit_types(r)
    fact("every track on a stock machine (no genie wanted by the kit)", all(0 <= t <= 4 for t in types0), f"{types0}")
    n0 = len(dsp.requests)
    reqs0 = m.long(lay["lou_reqs"])
    fact("nothing asked before the list (no genie wanted)", n0 == 0 and dsp.live() == [], f"{dsp.requests}")
    # 1. the list, onto a stock preset
    LK.tap(r, PRESET, 60)
    dsp.pump(SETTLE // 2)
    LK.tap(r, YES, 60)
    dsp.pump(SETTLE // 2)
    r.shot("list0")
    LK.tap(r, DOWN, 40)
    dsp.pump(SETTLE // 2)
    fact("1. the list opened and moved onto a stock preset: the list's loads seen (index 0 then 1)",
         seen["loads"][-2:] == [0, 1] or seen["loads"][-1:] == [1], f"loads {seen['loads']}")
    fact("1. a stock preset previewed: no request, the kit unchanged",
         len(dsp.requests) == n0 and kit_types(r) == types0, f"{dsp.requests[n0:]} {kit_types(r)}")
    # 2. onto the MACHINEDRUM preset
    LK.tap(r, DOWN, 40)
    dsp.pump(SETTLE // 2)
    r.shot("list_md")
    lib = m.long(LIB_SINGLE)
    want = bytes(m.read(lib + 3628 + 36 * MD_INDEX + 8, 16)).split(b"\0")[0]
    fact("2. the cursor onto library index 2: the preview sound written last is that preset (the rule lou.c reads by)",
         seen["loads"][-1:] == [MD_INDEX] and pv_name() == want, f"loads {seen['loads']} {pv_name()} {want}")
    m.write(pv_now() + SOUND_TYPE, bytes([MD_TYPE]))      # the test makes it a MACHINEDRUM preset
    m.flush()
    dsp.pump(SETTLE // 2)
    new = dsp.requests[n0:]
    md_units = [k for k, g in enumerate(loudsp.UNITS) if dsp.lou.key_of(g) == MD_TYPE]
    if a.expect_bug:
        fact("2. (no fix) the MACHINEDRUM preview asks for nothing: its genie never comes (the User's silence)",
             m.long(lay["lou_reqs"]) == reqs0 and dsp.live() == [], f"lou_reqs {reqs0} -> {m.long(lay['lou_reqs'])}")
        return
    loads = [(u) for req in new for (k, s, u) in req if k == dsp.lou.LOAD]
    fact("2. lou_pv_type is the previewed MACHINEDRUM", m.long(lay["lou_pv_type"]) == MD_TYPE and m.long(lay["lou_pv_wants"]) > 0,
         f"{m.long(lay['lou_pv_type']):#x}")
    fact("2. MACHINEDRUM's parts LOADed, part 0 first, both LIVE", loads == md_units and dsp.live() == md_units,
         f"requests {new} live {dsp.live()} md units {md_units}")
    fact("2. the kit's types unchanged (the preview is not the track's sound)", kit_types(r) == types0, f"{kit_types(r)}")
    # 3. the next (stock) preset: MACHINEDRUM let go
    n1 = len(dsp.requests)
    LK.tap(r, DOWN, 40)
    dsp.pump(SETTLE // 2)
    gone = [u for req in dsp.requests[n1:] for (k, s, u) in req if k == dsp.lou.UNLOAD]
    fact("3. the cursor onto a stock preset: MACHINEDRUM's parts UNLOADed (later part first), the pool empty",
         gone == md_units[::-1] and dsp.live() == [], f"{dsp.requests[n1:]} live {dsp.live()}")
    # 4. back onto it, then NO
    n2 = len(dsp.requests)
    LK.tap(r, UP, 40)
    dsp.pump(SETTLE // 2)
    fact("4. back onto library index 2: loaded again into the preview sound", seen["loads"][-1:] == [MD_INDEX]
         and pv_name() == want, f"loads {seen['loads']} {pv_name()}")
    m.write(pv_now() + SOUND_TYPE, bytes([MD_TYPE]))      # (the list loaded it from the +Drive again: made MD again)
    m.flush()
    dsp.pump(SETTLE // 2)
    back = [u for req in dsp.requests[n2:] for (k, s, u) in req if k == dsp.lou.LOAD]
    fact("4. back onto the MACHINEDRUM preset: LOADed again, LIVE", back == md_units and dsp.live() == md_units,
         f"{dsp.requests[n2:]} live {dsp.live()}")
    n3 = len(dsp.requests)
    LK.tap(r, NO, 60)
    dsp.pump(SETTLE // 2)
    LK.tap(r, NO, 60)
    dsp.pump(SETTLE // 2)
    r.shot("closed")
    gone = [u for req in dsp.requests[n3:] for (k, s, u) in req if k == dsp.lou.UNLOAD]
    fact("4. NO closes the list: MACHINEDRUM UNLOADed, the pool empty, lou_pv_type -1",
         gone == md_units[::-1] and dsp.live() == [] and m.long(lay["lou_pv_type"]) == 0xFFFFFFFF,
         f"{dsp.requests[n3:]} live {dsp.live()} pv {m.long(lay['lou_pv_type']):#x}")
    fact("the kit's types unchanged at the end", kit_types(r) == types0, f"{kit_types(r)}")
    # 5. the meter's " RAM" row (csrc/meter/meter.c, lou.c lou_pool_pct and lou_fast_bytes; 2026-12-17 two lines: the DSP's
    # fast memory in use, glass rows 41-1..41-3 its bar; the lamp space, 41-7..41-9 its bar)
    from dnfw.waverider import dspmem
    total, static, _pool = dspmem.figures()

    def bar(g, t0: int, t1: int) -> int:
        """the full columns of the " RAM" row's bar over rows T0..T1 from the band's top (glass row 41 - t; the shot's rows
        from the top: 22 + t)"""
        return sum(all(g[22 + t][x] for t in range(t0, t1 + 1)) for x in range(61, 127))

    def ram(name: str) -> tuple[int, int, int, int]:
        """-> (the lamp figure lou.c gives, the whole memory's figure as meter.c computes it, the two bars' columns)"""
        g = r.shot(name)
        fast = MO.EM.guest(r.m, lay["lou_fast_bytes"])
        whole = (100 * min(static + fast, total) + total // 2) // total
        return (struct.unpack(">i", struct.pack(">I", MO.EM.guest(r.m, lay["lou_pool_pct"]) & 0xFFFFFFFF))[0], whole,
                bar(g, 1, 3), bar(g, 7, 9))

    def cols(pct: int) -> int:
        return 0 if pct < 0 else (min(pct, 100) * 66 + 50) // 100

    LK.dtap(r)
    dsp.pump(SETTLE // 4)
    got = ram(f"meter2_{len(dsp.live())}")
    fact("5. the meter up, the pool empty: the lamp space 0 %, no bar; the whole memory the build's own use",
         m.long(lay["mtr_big"]) != 0 and got[0] == 0 and got[3] == 0 and got[2] == cols(got[1])
         and got[1] == (100 * static + total // 2) // total, f"{got}")
    LK.set_type(r, MD_TYPE)
    dsp.pump(SETTLE)
    room = sum(hi - lo for lo, hi in dsp.d.blocks)
    used = sum(dsp.d.spans[u] for u in dsp.live())
    pct = -(-100 * used // room)
    got = ram(f"meter2_{len(dsp.live())}")
    fact("5. the active track a MACHINEDRUM: both parts LIVE, the lamp space their bytes over the pool's, its bar as long; "
         "the whole memory the build's use and theirs",
         dsp.live() == md_units and 0 < pct <= 100 and got[0] == pct and got[3] == cols(pct) and got[2] == cols(got[1])
         and MO.EM.guest(r.m, lay["lou_fast_bytes"]) >= used, f"live {dsp.live()} {used} of {room} B = {pct} %, the meter {got}")
    print(f"  lamp space: {used} of {room} B = {pct} %; the whole memory {got[1]} % ({static} B + "
          f"{MO.EM.guest(r.m, lay['lou_fast_bytes'])} B of {total} B)", flush=True)
    m.write(lay["lou_st"], struct.pack(">I", 0))          # the DSP's loader not serving (as BOOT_BAD leaves it)
    m.flush()
    r.ticks(2 * SETTLE // 4)
    got = ram("meter2_noserve")
    fact("5. the loader not serving: the lamp space --, no bar; the whole memory the build's own use",
         got[0] == -1 and got[3] == 0 and got[1] == (100 * static + total // 2) // total and got[2] == cols(got[1]),
         f"{got}")
    fact("wr_ld's checks: no op refused, no overlap, nothing outside the blocks",
         not any(dsp.d.n[k] for k in ("refused_over", "refused_key", "bad_unit", "overlap", "outside")), f"{dsp.d.n}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--expect-bug", action="store_true")
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = ["lou_in", "lou_req", "lou_req_n", "lou_reqs", "smp_periods", "smp_tables", "smp_lamps_units"]
    need += [] if a.expect_bug else ["lou_pv_type", "lou_pv_wants", "lou_new", "lou_pool_pct", "lou_fast_bytes", "mtr_big"]
    missing = [k for k in need if k not in lay]
    if missing:
        print(f"PRESET PREVIEW FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        run(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
    gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "pvlamp.json").write_text(json.dumps({"facts": FACTS}, indent=1))
    print(("PRESET PREVIEW BUG SHOWN" if a.expect_bug else "PRESET PREVIEW OK") if good else "PRESET PREVIEW FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
