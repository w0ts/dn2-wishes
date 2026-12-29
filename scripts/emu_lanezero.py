"""emu_lanezero.py BUILD.syx SNAPSHOT --part lockcache|lanezero --json OUT [--layout JSON]: the wishes table's lock on the
DN2's cache, and saves and loads that find the lock taken (2026-12-17, docs/design/system/wishes-lock.md).

**lockcache.** On the DN2 (MCF5441x) a tas on DDR is "non-cacheable and precise" and leaves a matching cache line as
it is, while stock's ACR0 makes DDR copyback: 1.1.0..2.0 took the table's lock with tas.b and freed it with a plain
store, so the lock stayed taken in DDR from boot (measured on the DN2: wish_busy read 0, wish_reentered +400 a second,
every save's lane empty). Unicorn has no cache, so this models one for the lock byte: each tas on wish_busy found in
our code sees and sets a separate DDR byte; plain accesses see RAM (the cache line). Checks:
  - control: 1.1.1's try_take bytes, planted and run twice with a plain release between, fail the second time under
    the model while a plain read says free (the model reproduces the DN2's state);
  - the build: no tas on wish_busy in our code; after a route edit and 60 M instructions of UI, no take failed
    (wish_reentered, mx_take_fails), and three Overbridge kit reads (stock's kit saver) link all 16 lanes.
The build before (8b33cd9e) fails it: 223 failures at mx_poll, every lane zero.

**lanezero.** The lock held by another caller (wish_busy set, as a preempted holder leaves it):
  - a sound saved through stock's converter is byte for byte the save with the lock free (link and DEP = C),
    counted in wish_save_busy; the holder's queued settle runs at its release;
  - the table mid-change (wish_wseq odd): no link, counted in wish_save_lost (the bound: no read of a torn index);
  - the kit (stock's kit saver, the project SAVE's and the 0e read's): every lane linked, the buffer byte for byte
    the free save's; loaded back (stock's kit loader): T1's routes and T2's LFO1 field {A, D = 0x4000} kept;
  - a sound loaded while the lock is held is queued, not dropped: its record there after the holder lets go.
Exit 0 with every check passing."""
from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

SAVER, LOADER, KITSAVER, KITLOADER = 0x400DD80A, 0x400DD34E, 0x400DDFA8, 0x400DDDB6
KITBYTES = 0x2A00
STRIDE_LIVE, STRIDE_STORED, KIT_HEAD = 1163, 359, 60
LANE = [b for at in (36, 44, 52, 60, 68, 76, 84) for b in (at, at + 1)]
T_ROUTES, T_LFO = 0x0010, 0x0013
ROUTES = [(0, 67, 0x6000), (1, 70, 0x5000), (4, 80, 0x3000)]
TRY_TAKE_111 = "4af9{:08x}56c049c04e75"            # 1.1.1's try_take: tas.b wish_busy; sne %d0; extb.l %d0; rts


class Report:
    def __init__(self) -> None:
        self.checks: dict[str, dict] = {}
        self.data: dict = {}

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.checks[name] = {"ok": bool(ok), "detail": str(detail)[:400]}
        print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)


class Rig:
    def __init__(self, build: str, snapshot: str, layout: str, png_dir: str) -> None:
        import emu_matrix as EM
        import emu_modulation as MO
        from emulib.panel import Panel
        self.MO = MO
        self.sym = json.loads(pathlib.Path(layout).read_text())["layout"]
        EM.LFO_SYM.update(self.sym)
        self.m = EM.setup(build, snapshot)
        self.panel = Panel(self.m, png_dir=png_dir)
        self.panel.settle(5_000_000)
        self.kit = self.m.long(MO.KIT)
        self.snd = [self.kit + 52 + STRIDE_LIVE * t for t in range(16)]
        self.out = self.m.alloc(512)

    def g(self, fn: int, *args: int) -> int:
        return self.MO.guest(self.m, fn, *args) & 0xFFFFFFFF

    def u32(self, name: str) -> int:
        return struct.unpack(">I", self.m.read(self.sym[name], 4))[0] if name in self.sym else -1

    def busy(self, on: bool) -> None:
        self.m.write(self.sym["wish_busy"], b"\x80" if on else b"\x00")
        self.m.flush()

    def field(self, s: int, tag: int) -> str | None:
        n = self.g(self.sym["wish_get"], s, tag, self.out, 256)
        n = n - (1 << 32) if n & 0x80000000 else n
        return None if n < 0 else self.m.read(self.out, n).hex()

    def kitread(self, buf: int) -> bytes:
        self.g(KITSAVER, buf, self.kit, 1)
        return self.m.read(buf, KITBYTES)

    @staticmethod
    def lanes(b: bytes) -> str:
        return "".join("." if all(b[KIT_HEAD + STRIDE_STORED * t + i] == 0 for i in LANE) else "L" for t in range(16))

    def put_routes(self) -> None:
        buf = self.m.alloc(4 * len(ROUTES))
        self.m.write(buf, b"".join(struct.pack(">BBH", *r) for r in ROUTES))
        self.m.flush()
        self.g(self.sym["wish_put"], self.snd[0], T_ROUTES, buf, 4 * len(ROUTES))


def tas_sites(r: Rig) -> list[int]:
    """(2026-12-29) our C's code only (the renderer's chunk and its cold half, waverider.c_code_ranges): the span from the
    first wish_/mx_ symbol to wish_n took in the gap between them too, where the emulator's own call stack and scratch
    (emulib/machine.py STACK, SCRATCH) sit, and the control writes 1.1.1's try_take there (0x46a10210 on mod22)"""
    from dnfw.mods import waverider as W
    pat = b"\x4a\xf9" + struct.pack(">I", r.sym["wish_busy"])
    out = []
    for lo, hi in W.c_code_ranges(r.sym):
        code = r.m.read(lo, hi - lo)
        out += [lo + i for i in range(0, len(code) - 6, 2) if code[i:i + 6] == pat]
    return out


def cache_model(r: Rig, sites: list[int]) -> dict:
    """each tas at SITES sees and sets a DDR byte of its own (st["ddr"]); RAM keeps the cache line's byte"""
    from unicorn import UC_HOOK_CODE
    uc, busy = r.m.uc, r.sym["wish_busy"]
    st = {"ddr": 0, "line": 0, "on": True, "tas": 0, "stuck": 0}

    def pre(uc_, address, size, _):
        if st["on"]:
            st["line"] = bytes(uc.mem_read(busy, 1))[0]
            uc.mem_write(busy, bytes([st["ddr"]]))

    def post(uc_, address, size, _):
        if st["on"]:
            st["tas"] += 1
            st["stuck"] += st["ddr"] != 0
            st["ddr"] = bytes(uc.mem_read(busy, 1))[0]
            uc.mem_write(busy, bytes([st["line"]]))

    for s in sites:
        uc.hook_add(UC_HOOK_CODE, pre, None, begin=s, end=s)
        uc.hook_add(UC_HOOK_CODE, post, None, begin=s + 6, end=s + 6)
    r.m.flush()
    return st


def part_lockcache(r: Rig, rep: Report) -> None:
    # control: 1.1.1's try_take planted, under the model
    at = r.m.alloc(16)
    r.m.write(at, bytes.fromhex(TRY_TAKE_111.format(r.sym["wish_busy"])))
    r.m.flush()
    st = cache_model(r, [at])
    first = r.g(at)
    r.busy(False)                                         # wish_give's plain release
    second = r.g(at)
    seen = r.m.read(r.sym["wish_busy"], 1)[0]
    rep.check("control: 1.1.1's try_take under the model: taken, released, then refused while a plain read says free",
              first == 0 and second != 0 and seen == 0, f"first {first:#x}, second {second:#x}, plain read {seen:#x}")
    st["on"] = False
    r.busy(False)
    sites = tas_sites(r)
    rep.check("no tas on wish_busy in our code", not sites, [hex(s) for s in sites])
    st2 = cache_model(r, sites)
    st2["ddr"] = 0
    r0, f0 = r.u32("wish_reentered"), r.u32("mx_take_fails")
    r.put_routes()
    r.panel.settle(60_000_000)
    rd, fd = r.u32("wish_reentered") - r0, r.u32("mx_take_fails") - f0
    rep.check("a route edit and 60 M instructions of UI: no take refused (wish_reentered, mx_take_fails)",
              rd == 0 and fd <= 0, f"wish_reentered +{rd}, mx_take_fails +{fd}, tas run {st2['tas']}")
    buf = r.m.alloc(KITBYTES + 64)
    s0, b0 = r.u32("wish_saves"), r.u32("wish_save_busy")
    reads = [r.lanes(r.kitread(buf)) for _ in range(3)]
    rep.check("three Overbridge kit reads (stock's kit saver): all 16 lanes linked each time",
              all(x == "L" * 16 for x in reads), f"{reads}; wish_saves +{r.u32('wish_saves') - s0}, "
              f"wish_save_busy +{r.u32('wish_save_busy') - b0 if b0 >= 0 else '?'}")
    rep.data["lockcache"] = {"reentered": rd, "mx_take_fails": fd, "reads": reads, "model_tas": st2["tas"],
                             "model_stuck": st2["stuck"]}


def stored_dep(b: bytes) -> list[str]:
    return [b[28 + 2 * (29 + k):30 + 2 * (29 + k)].hex() for k in range(3)]


def part_lanezero(r: Rig, rep: Report) -> None:
    sym, snd = r.sym, r.snd
    r.put_routes()
    r.g(sym["wish_drop"], snd[1])                         # T2 as a stock sound: LFO1 DEP 0x4000 before it is converted
    r.MO.w16(r.m, snd[1] + 20 + 2 * 8, 0x4000)
    r.m.flush()
    r.panel.settle(20_000_000)
    before = {"routes": r.field(snd[0], T_ROUTES), "t2_lfo": r.field(snd[1], T_LFO)}
    rep.data["before"] = before
    rep.check("set up: T1 has its routes, T2 is converted (LFO1 field D 0x4000)",
              before["routes"] is not None and (before["t2_lfo"] or "")[4:8] == "4000", json.dumps(before))
    # 1. one sound, lock free / lock held / table mid-change
    free, held, torn = r.m.alloc(512), r.m.alloc(512), r.m.alloc(512)
    r.g(SAVER, free, snd[0], 1)
    c0 = {k: r.u32(k) for k in ("wish_save_busy", "wish_save_lost", "wish_queued", "wish_links_out")}
    r.busy(True)
    r.g(SAVER, held, snd[0], 1)
    c1 = {k: r.u32(k) - c0[k] for k in c0}
    fb, hb = r.m.read(free, STRIDE_STORED), r.m.read(held, STRIDE_STORED)
    diff = [k for k in range(STRIDE_STORED) if fb[k] != hb[k]]
    rep.check("T1 saved with the lock held: byte for byte the free save (link and DEP)",
              not diff and any(hb[k] for k in LANE), f"differ at {diff[:12]}; {c1}")
    rep.check("... counted: wish_save_busy +1, wish_save_lost +0", c1["wish_save_busy"] == 1 and c1["wish_save_lost"] == 0,
              json.dumps(c1))
    if "wish_wseq" not in sym:                            # (the build before: no busy save, no sequence)
        rep.check("the table mid-change (wish_wseq odd): no link, counted in wish_save_lost", False,
                  "this build has no wish_wseq")
    else:
        seq = r.u32("wish_wseq")
        r.m.write(sym["wish_wseq"], struct.pack(">I", seq | 1))
        r.m.flush()
        l0 = r.u32("wish_save_lost")
        r.g(SAVER, torn, snd[0], 1)
        r.m.write(sym["wish_wseq"], struct.pack(">I", seq))
        r.m.flush()
        tb = r.m.read(torn, STRIDE_STORED)
        rep.check("the table mid-change (wish_wseq odd): no link, counted in wish_save_lost",
                  all(tb[k] == 0 for k in LANE) and r.u32("wish_save_lost") == l0 + 1)
    # 2. a sound loaded while the lock is held: queued for the holder
    q0 = r.u32("wish_queued")
    r.g(LOADER, snd[6], held)
    waiting = r.field(snd[6], T_ROUTES)
    r.g(sym["wish_give"])                                 # the holder lets go: its queue runs
    r.m.flush()
    got = r.field(snd[6], T_ROUTES)
    rep.check("T7 loaded from the held save while the lock is held: queued, then T1's routes once the holder lets go",
              waiting is None and got == before["routes"] and r.u32("wish_queued") > q0,
              f"while held {waiting}, after {got}, queued +{r.u32('wish_queued') - q0}")
    rep.check("the queue emptied and the lock free after the holder's release",
              r.u32("wish_q_head") == r.u32("wish_q_tail") and r.m.read(sym["wish_busy"], 1)[0] == 0)
    r.panel.settle(10_000_000)
    # 3. the kit, saved with the lock free and held, loaded back
    kf, kh = r.m.alloc(KITBYTES + 64), r.m.alloc(KITBYTES + 64)
    kfree = r.kitread(kf)
    r.busy(True)
    kheld = r.kitread(kh)
    r.g(sym["wish_give"])
    r.m.flush()
    kd = [k for k in range(KITBYTES) if kfree[k] != kheld[k]]
    rep.check("the kit saved with the lock held: every lane linked, byte for byte the free save",
              r.lanes(kheld) == "L" * 16 and not kd, f"lanes {r.lanes(kheld)}, differ at {kd[:12]}")
    t2 = stored_dep(kheld[KIT_HEAD + STRIDE_STORED:KIT_HEAD + 2 * STRIDE_STORED])
    rep.check("... T2's stored LFO1 DEP is C (0x4000), as a stock unit reads it", t2[0] == "4000", str(t2))
    r.g(KITLOADER, r.kit, kh)
    r.panel.settle(30_000_000)
    after = {"routes": r.field(snd[0], T_ROUTES), "t2_lfo": r.field(snd[1], T_LFO)}
    rep.data["kit_load"] = after
    rep.check("loaded back (stock's kit loader): T1's routes and T2's LFO1 field (D 0x4000) as before",
              after["routes"] == before["routes"] and (after["t2_lfo"] or "")[4:8] == "4000", json.dumps(after))
    rep.data["counters"] = {k: r.u32(k) for k in ("wish_n", "wish_reentered", "wish_saves", "wish_links_out",
                                                  "wish_save_busy", "wish_save_lost", "wish_save_stale", "wish_queued",
                                                  "wish_loads", "wish_links_in", "wish_full", "mx_take_fails")}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("build")
    p.add_argument("snapshot")
    p.add_argument("--part", choices=("lockcache", "lanezero"), required=True)
    p.add_argument("--json", type=pathlib.Path, required=True)
    p.add_argument("--layout", default=str(ROOT / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    rep = Report()
    r = Rig(a.build, a.snapshot, a.layout, str(a.json.with_suffix("")) + "_png")
    (part_lockcache if a.part == "lockcache" else part_lanezero)(r, rep)
    ok = bool(rep.checks) and all(c["ok"] for c in rep.checks.values())
    a.json.write_text(json.dumps({"ok": ok, "part": a.part, "checks": rep.checks, **rep.data}, indent=1))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
