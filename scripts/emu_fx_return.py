"""[FX] after leaving a page of ours with another page key (the User, 2026-12-01: "Leaving a page with a page key (e.g.
from modulation): pressing [FX] goes to the NEXT FX page; it must open FX as stock does"), in the ColdFire emulator.

    python scripts/emu_fx_return.py --build BUILD.syx --snapshot SNAP --json OUT [--stock-snapshot SNAP] [--probe]

SNAP is the build's own snapshot (scripts/emu_install_snapshot.py). Keys are pressed as a person presses them
(emu_updown_pages.Rig). The references: [FX] from TRIG (FX 1/2, stock's page) and [FX] tapped again (FX 2/2, INSERT 1).
For each page or overlay of ours (as scripts/emu_no_exits.py opens them) and each stock page as a control: it is
opened, left with a page key (SYN, then also TRIG, AMP and MOD), then [FX] is tapped: the glass under the title bar
must be FX 1/2's, as [FX] from any stock page gives. With --stock-snapshot the control on stock 1.12: [FX] from SYN,
from SYN 2/3 and from LFO 1 gives the same glass (stock's FX page). --probe prints and checks nothing.
"FX RETURN OK" ends a pass.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_updown_pages as U  # noqa: E402

K = U.KEYS
NO, FUNC, UP, DOWN, TEMPO, PUSH_A, PUSH_D, YES = 12, 17, 11, 14, 9, 41, 44, 10
VOICE_KEY = (6, 0)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def body(r: U.Rig) -> list[str]:
    return r.P.ascii_art(r.settled())[U.TITLE_ROWS:]


def diff(a: list[str], b: list[str]) -> int:
    return sum(1 for ra, rb in zip(a, b) for x, y in zip(ra, rb) if x != y)


def openers(r: U.Rig) -> list[tuple[str, object]]:
    """(name, a gesture that brings the page from anywhere)"""
    def on(key: str, *more):
        def go():
            U.enter(r, key)
            for m in more:
                m()
        return go

    def tap(code: int, hold: int = 8, after: int = 60):
        return lambda: r.tap(code, hold, after)

    def rec():
        r.down(FUNC, 4)
        r.p.press_for(VOICE_KEY, 8)
        r.p.release_for(VOICE_KEY, 30)
        r.up(FUNC, 30)

    def send2():
        U.enter(r, "SEND")
        r.tap(UP)
        r.tap(UP)
        for _ in range(3):
            r.turn(6, 20)
        r.p.run_ticks(250)
        r.tap(FUNC, 8, 60)

    def macros():
        r.down(FUNC, 4)
        r.tap(K["FLTR"], 8, 10)
        r.tap(K["FLTR"], 8, 30)
        r.up(FUNC, 60)

    return [
        ("SYN 1 (stock)", on("SYN")),
        ("SYN 2 (stock)", on("SYN", tap(DOWN))),
        ("LFO1 (stock)", on("MOD")),
        ("LFO3 (stock)", on("MOD", tap(DOWN), tap(DOWN))),
        ("FX 1 (stock)", on("FX")),
        ("AMP 1 (stock)", on("AMP")),
        ("FLTR 1 (stock)", on("FLTR")),
        ("FLTR 2 (stock)", on("FLTR", tap(K["FLTR"]))),
        ("routes on SYN", on("SYN", tap(PUSH_A))),
        ("routes on FX", on("FX", tap(PUSH_A))),
        ("routes on AMP", on("AMP", tap(PUSH_A))),
        ("routes on LFO1", on("MOD", tap(PUSH_A))),
        ("DEST on LFO1", on("MOD", tap(PUSH_D))),
        ("INSERT (FX 2/2)", on("FX", tap(K["FX"]))),
        ("routes on INSERT", on("FX", tap(K["FX"]), tap(PUSH_A))),
        ("AMP 2/2", on("AMP", tap(K["AMP"]))),
        ("FLTR 3/4", on("FLTR", tap(K["FLTR"]), tap(K["FLTR"]))),
        ("FLTR 4/4", on("FLTR", tap(K["FLTR"]), tap(K["FLTR"]), tap(K["FLTR"]))),
        ("scope", on("TRIG", lambda: r.hold_for(K["TRIG"], 140, 60))),
        ("send 2/2", send2),
        ("meter", on("SYN", tap(TEMPO, 8, 10), tap(TEMPO, 8, 60))),
        ("recorder", on("SYN", rec)),
        ("macros", on("SYN", macros)),
    ]


def run(a, rep: dict) -> None:
    r = U.Rig(a)
    from emu_encoder_trace import guest         # (2026-12-11) FILTER 2's 3/4 and 4/4 only with a FILTER 2 type: TYPE 1
    guest(r.m, r.lay["f2_sel_pick"], r.m.read(U.UI_TRACK, 1)[0] & 15, 1)
    U.enter(r, "FX")
    fx1 = body(r)
    r.tap(K["FX"])
    fx2 = body(r)
    r.png(r.glass(), "ref_fx2")
    U.enter(r, "FX")
    r.png(r.glass(), "ref_fx1")
    rep["fx1_vs_fx2_px"] = diff(fx1, fx2)
    fact("the references: FX 1/2 and FX 2/2 differ", diff(fx1, fx2) > 0)
    out = {}
    for name, go in openers(r):
        for leave in ("SYN", "TRIG", "AMP", "MOD"):
            if name.startswith(leave):
                continue
            go()
            r.tap(K[leave])
            r.tap(K["FX"])
            b = body(r)
            d1, d2 = diff(b, fx1), diff(b, fx2)
            got = "FX1" if d1 == 0 else "FX2" if d2 == 0 else f"other({d1}/{d2})"
            out[f"{name} -> {leave} -> FX"] = got
            print(f"    {name:22s} -> {leave:4s} -> FX : {got}", flush=True)
            if got != "FX1":
                r.png(r.glass(), f"bad_{len(out)}")
            fact(f"{name}, left with [{leave}]: [FX] opens FX 1/2", got == "FX1", got)
            r.tap(NO)                            # (anything of ours still up: closed)
    rep["ours"] = out


def stock(a, rep: dict) -> None:
    sa = argparse.Namespace(snapshot=a.stock_snapshot, build=None,
                            json=str(pathlib.Path(a.json).with_name("fxret_stock.json")))
    r = U.Rig(sa)
    U.enter(r, "FX")
    fx = body(r)
    out = {}
    for name, go in (("SYN", lambda: U.enter(r, "SYN")),
                     ("SYN 2", lambda: (U.enter(r, "SYN"), r.tap(DOWN))),
                     ("LFO1", lambda: U.enter(r, "MOD")),
                     ("FX again", lambda: U.enter(r, "FX"))):
        go()
        r.tap(K["TRIG"])
        r.tap(K["FX"])
        out[name] = diff(body(r), fx)
    r.tap(K["FX"])                               # [FX] on stock's own FX page: one page, nothing moves
    out["FX on FX"] = diff(body(r), fx)
    rep["stock"] = out
    fact("the control, stock 1.12: [FX] from another page always opens its FX page, [FX] on it changes nothing",
         all(v == 0 for v in out.values()), str(out))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock-snapshot", default=None)
    p.add_argument("--json", required=True)
    p.add_argument("--probe", action="store_true")
    a = p.parse_args()
    rep: dict = {}
    try:
        run(a, rep)
    except Exception as e:  # noqa: BLE001 -- a guest fault or a harness error: the step fails with it
        fact(f"ours ran to the end ({type(e).__name__}: {e})", False)
    if a.stock_snapshot:
        try:
            stock(a, rep)
        except Exception as e:  # noqa: BLE001 -- as above
            fact(f"stock ran to the end ({type(e).__name__}: {e})", False)
    good = bool(FACTS) and all(FACTS.values())
    pathlib.Path(a.json).write_text(json.dumps({"facts": FACTS, "report": rep}, indent=1))
    print("FX RETURN OK" if good else "FX RETURN FAILED")
    return 0 if good or a.probe else 1


if __name__ == "__main__":
    sys.exit(main())
