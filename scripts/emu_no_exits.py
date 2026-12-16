"""NO exits every page and overlay of ours (the User, 2026-12-01: "All our own pages/overlays: NO always exits"), in the
ColdFire emulator, OS 1.12: the gate step `noexits`.

    python scripts/emu_no_exits.py --build BUILD.syx --snapshot SNAP (--json OUT | --work DIR) [--stock-snapshot SNAP]

SNAP is the build's own snapshot (scripts/emu_install_snapshot.py from boot400M; ui800M-v014 holds an old build's
screen object, where our page tests read no view). Keys are pressed as a person presses them (emu_updown_pages.Rig).
For each page or overlay of ours: it is opened from the stock page it sits on, NO is tapped, and then it must be closed
(its own state) and the glass under the title bar must be the stock page's as it was before it opened (for the
INSERT page, AMP 2/2, FILTER 2's page and the send page 2: the key's stock page, reached as the key reaches it):

  meter      [TEMPO] tapped twice on SYN (csrc/meter/meter.c; NO turns it off since 2026-12-01)
  routes     a plain push of A on SYN: the routes popup (csrc/matrix/routes_pop.c; NO closes since 2026-12-01); the
             reference: the glass its own close (A pushed again) leaves, stock's page after a push
  dest       D pushed on LFO1: the DEST popup (csrc/matrix/dest_pop.c; NO closes since 2026-12-01)
  insert     [FX] twice: INSERT 1 (csrc/inserts/ins.c) -> FX 1/3
  amp2       [AMP] twice: ENV2 (csrc/scope/scope.c) -> AMP 1/2
  fltr3      [FLTR] three times: FILTER 2 (csrc/filter2) -> stock's FLTR page
  scope      [TRIG] held a second: the scope (csrc/scope) -> TRIG
  send2      the send Delay page, TYPE XDLY, a FUNC tap: its page 2 (csrc/fxpage; NO closes to page 1 since 2026-12-01)
  recorder   FUNC + VOICE: the RECORDER (csrc/sampler/rec.c)
  jank       [SETTINGS], DOWN to its last row JANK, YES: the JANK page (csrc/livectl/jank.c; NO closes it with live
             control on too since 2026-12-01, emu_live_ctl9.py checks that case and its OPEN push) -> the SETTINGS list
  macros     FUNC + [FLTR] twice on SYN: MACROS (csrc/macros/mac.c) -> SYN
  lfo4       (2026-12-10) ENV2's E turned to OFF on AMP 2/2 (LFO 4 on), [MOD] to MOD (4/4): LFO 4's page
             (csrc/matrix/l4mod.c) -> MOD (3/4), LFO3's page under it; the track's ENV2 turned back afterwards
A NO's repeats and release go with it: the page under does not move after its release either.
With --stock-snapshot (stock 1.12's own ui1200M, no build), the control: NO on stock's SYN, LFO1, FX, AMP, FLTR, TRIG
and send Delay pages changes nothing (so closing to that page is all NO does). "NO EXITS OK" ends a pass.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_modulation as EM  # noqa: E402
import emu_updown_pages as U  # noqa: E402

K = U.KEYS
UI_TRACK = 0x42432A6C                           # the UI's track byte (low 4 bits; emu_f2_page.py)
NO, FUNC, UP, DOWN, TEMPO, PUSH_A, PUSH_D, YES, SETTINGS = 12, 17, 11, 14, 9, 41, 44, 10, 8
VOICE_KEY = (6, 0)                      # [VOICE] (code 50): the panel's channel 6, bit 0 (csrc/inserts/ovw.c K_VOICE)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def body(r: U.Rig) -> list[str]:
    """the glass under the title bar, settled"""
    return r.P.ascii_art(r.settled())[U.TITLE_ROWS:]


def diff(a: list[str], b: list[str]) -> int:
    return sum(1 for ra, rb in zip(a, b) for x, y in zip(ra, rb) if x != y)


def no(r: U.Rig) -> None:
    r.tap(NO, 8, 60)


class Ours:
    def __init__(self, r: U.Rig):
        self.r = r

    def long(self, name: str) -> int:
        return self.r.m.long(self.r.lay[name])

    def byte(self, name: str) -> int:
        return self.r.m.read(self.r.lay[name], 1)[0]

    def call(self, name: str) -> int:
        return EM.guest(self.r.m, self.r.lay[name]) & 0xFFFFFFFF

    def delay(self) -> None:                    # FUNC + FX, then UP to the first send page: Delay (stock stops there)
        U.enter(self.r, "SEND")
        self.r.tap(UP)
        self.r.tap(UP)

    def xdly(self) -> None:                     # TYPE (G) right of STOCK: XDLY (emu_updown_pages.sets' way)
        for _ in range(3):
            self.r.turn(6, 20)
        self.r.p.run_ticks(250)


def case(r: U.Rig, name: str, base, opener, is_up, closer=None) -> None:
    """BASE() brings the stock page; its glass; OPENER() opens ours on it; NO; closed and the glass as before (CLOSER:
    the page's own close before NO came, its glass the reference: what stock's page shows after the opening gesture)"""
    base()
    if closer:
        opener()
        closer()
    before = body(r)
    opener()
    up = is_up()
    opened = body(r)
    no(r)
    gone = not is_up()
    after = body(r)
    fact(f"{name}: opened (its state up, the glass changed)", up and diff(opened, before) > 0,
         f"up {up}, {diff(opened, before)} px")
    fact(f"{name}: NO closes it, the stock page under it exactly as before", gone and diff(after, before) == 0,
         f"closed {gone}, {diff(after, before)} px from before")


def ours(a, rep: dict) -> None:
    r = U.Rig(a)
    code = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    r.lay = {**code.get("c_text_symbols", {}), **r.lay}     # (the C chunk's functions too: l4m_visible)
    o = Ours(r)
    t0 = o.long("mtr_toggles")
    case(r, "meter", lambda: U.enter(r, "SYN"), lambda: (r.tap(TEMPO, 8, 10), r.tap(TEMPO, 8, 60)),
         lambda: o.long("mtr_on") == 1)
    rep["meter_toggles"] = o.long("mtr_toggles") - t0
    case(r, "routes", lambda: U.enter(r, "SYN"), lambda: r.tap(PUSH_A, 8, 60), lambda: o.call("mxp_visible") == 1,
         closer=lambda: r.tap(PUSH_A, 8, 60))   # (its own close, the knob pushed again: stock's page after a push)
    case(r, "dest", lambda: U.enter(r, "MOD"), lambda: r.tap(PUSH_D, 8, 60), lambda: o.long("ldp_p") == 1)
    case(r, "insert", lambda: U.enter(r, "FX"), lambda: r.tap(K["FX"]), lambda: o.long("ins_up") != 0)
    case(r, "amp2", lambda: U.enter(r, "AMP"), lambda: r.tap(K["AMP"]), lambda: o.long("amp_sub") != 0)

    def fltr_base():                            # FLTR's stock page 2/4, under FILTER 2's 3/4
        # (2026-12-11: FILTER 2 OFF has only stock's 2 pages, so the UI track gets a FILTER 2 type first: TYPE 1)
        EM.guest(r.m, r.lay["f2_sel_pick"], r.m.read(UI_TRACK, 1)[0] & 15, 1)
        U.enter(r, "FLTR")
        r.tap(K["FLTR"])
    case(r, "fltr3", fltr_base, lambda: r.tap(K["FLTR"]), lambda: o.long("f2_up") != 0)
    case(r, "scope", lambda: U.enter(r, "TRIG"), lambda: r.hold_for(K["TRIG"], 140, 60),
         lambda: o.long("scope_up") != 0)

    def send_base():
        o.delay()
        o.xdly()
        o.delay()
    case(r, "send2", send_base, lambda: r.tap(FUNC, 8, 60), lambda: o.long("fxp_up") != 0)
    rep["xdly"] = o.long("dlt_seen")

    def rec_open():
        r.down(FUNC, 4)
        r.p.press_for(VOICE_KEY, 8)             # (VOICE: the panel's channel 6, bit 0; not key_of's mapping)
        r.p.release_for(VOICE_KEY, 30)
        r.up(FUNC, 30)
    case(r, "recorder", lambda: U.enter(r, "SYN"), rec_open, lambda: o.long("rec_overlay") != 0)

    def jank_base():                            # SETTINGS, its cursor on the last row: JANK
        U.enter(r, "SYN")
        r.tap(SETTINGS, 8, 120)
        for _ in range(12):
            r.tap(DOWN, 8, 16)
        r.p.run_ticks(60)
    case(r, "jank", jank_base, lambda: r.tap(YES, 8, 60), lambda: o.byte("jk_open") == 1)
    rep["jank_reason"] = o.byte("jk_reason")
    fact("jank: closed by a key (reason 1)", rep["jank_reason"] == 1, str(rep["jank_reason"]))

    def macros_open():                          # FUNC held, [FLTR] tapped twice (csrc/macros/mac.c)
        r.down(FUNC, 4)
        r.tap(K["FLTR"], 8, 10)
        r.tap(K["FLTR"], 8, 30)
        r.up(FUNC, 60)
    case(r, "macros", lambda: U.enter(r, "SYN"), macros_open, lambda: o.long("mac_up") != 0)
    lfo4(r, o, rep)
    faults = list(getattr(r.m, "faults", []))
    fact("no fault (no guest exception)", not faults, str(faults[:3]))


def lfo4(r: U.Rig, o: Ours, rep: dict) -> None:
    """LFO 4's page, MOD (4/4) of a track whose ENV2 is OFF: NO back to MOD (3/4), LFO3's page under it"""
    def env2_e(turns: int) -> None:             # AMP 2/2, ENV2's page: E turned (up: RESET, OFF)
        U.enter(r, "AMP")
        r.tap(K["AMP"])
        for _ in range(abs(turns)):
            r.turn(4, 20 if turns > 0 else -20)
        r.p.run_ticks(60)
    env2_e(3)

    def base():                                 # MOD (3/4): LFO3's page
        U.enter(r, "MOD")
        r.tap(K["MOD"])
        r.tap(K["MOD"])
    case(r, "lfo4", base, lambda: r.tap(K["MOD"]), lambda: o.call("l4m_visible") & 0xFF == 1)
    env2_e(-3)
    U.enter(r, "MOD")
    for _ in range(3):
        r.tap(K["MOD"])
    rep["lfo4_after_off"] = o.call("l4m_visible") & 0xFF
    fact("lfo4: ENV2 back from OFF, MOD's 4th page gone", rep["lfo4_after_off"] == 0, str(rep["lfo4_after_off"]))


def stock(a, rep: dict) -> None:
    sa = argparse.Namespace(snapshot=a.stock_snapshot, build=None, json=str(pathlib.Path(a.json).with_name("stock.json")))
    r = U.Rig(sa)
    o = Ours(r)
    out = {}
    for name, base in (("SYN", lambda: U.enter(r, "SYN")), ("LFO1", lambda: U.enter(r, "MOD")),
                       ("FX", lambda: U.enter(r, "FX")), ("AMP", lambda: U.enter(r, "AMP")),
                       ("FLTR", lambda: U.enter(r, "FLTR")), ("TRIG", lambda: U.enter(r, "TRIG")),
                       ("send Delay", o.delay)):
        base()
        before = body(r)
        no(r)
        out[name] = diff(body(r), before)
    rep["stock"] = out
    fact("the control, stock 1.12: NO on its SYN, LFO1, FX, AMP, FLTR, TRIG and send Delay pages changes nothing",
         all(v == 0 for v in out.values()), str(out))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock-snapshot", default=None)
    p.add_argument("--json", default=None)
    p.add_argument("--work", default=None)
    a = p.parse_args()
    if not a.json:
        if not a.work:
            p.error("--json or --work")
        pathlib.Path(a.work).mkdir(parents=True, exist_ok=True)
        a.json = str(pathlib.Path(a.work) / "noexits.json")
    code = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    lay = {**code.get("c_text_symbols", {}), **code["layout"]}
    need = [n for n in ("mac_up", "l4m_visible", "mtr_on", "mtr_toggles", "mxp_visible", "ldp_p", "ins_up", "amp_sub", "f2_up", "scope_up",
                        "fxp_up", "dlt_seen", "rec_overlay", "jk_open", "jk_reason") if n not in lay]
    rep: dict = {}
    if need:
        fact("the build's layout names the states read", False, str(need))
    else:
        try:
            ours(a, rep)
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            fact(f"ours ran to the end ({type(e).__name__}: {e})", False)
        if a.stock_snapshot:
            try:
                stock(a, rep)
            except Exception as e:  # noqa: BLE001 -- as above
                fact(f"stock ran to the end ({type(e).__name__}: {e})", False)
    good = bool(FACTS) and all(FACTS.values())
    pathlib.Path(a.json).write_text(json.dumps({"facts": FACTS, "report": rep}, indent=1))
    print("NO EXITS OK" if good else "NO EXITS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
