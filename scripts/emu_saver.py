"""Nothing of ours over stock's screen saver (page.c wr_saver_up, 2026-11-25): the gate step `saver`.

    emu_saver.py --build BUILD.syx --snapshot SNAP --work DIR [--cases fltr,amp,fx,scope]

The User: "some of our page resist the screen saver. the paging dots remained while the rest of the screen was off.
sometime other parts."

Stock 1.12's saver: the UI loop (0x4002e322) counts idle passes at UI+228 (UI = the screen - 64, the screen = the main
view's +44); when the count reaches UI+240 x 30 it pushes a TimeoutView(0) (vtable 0x40205c94) onto the screen's
views, which fills the whole glass black; the first key takes it away. Here the count is set just short of the limit
and stock's own loop does the rest. For each page that carries a drawing of ours (FLTR's, AMP's and FX's page dots,
and the scope over TRIG):
 1. the page is up and lit;
 2. the saver comes: the TimeoutView is in the screen's views, and the glass is black, every pixel;
 3. it stays black while the loop runs on (nothing of ours drawn alone over it);
 4. a key takes it away: the view gone, the glass lit again.
Exit 0 and "SAVER OK" when every fact holds (WORK/saver.json, PNGs).
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_mix_overview as MO  # noqa: E402  (its Rig)
import emu_safemode_question as Q  # noqa: E402  (MAIN_VIEW, views)

TRIG, SYN, FLTR, AMP, FX, NO = (0, 0), (0, 1), (0, 2), (0, 3), (0, 4), Q.NO
HOLD = 160                                # panel ticks (121 a second): a second's hold and some
SAVER_VT = 0x40205C94                     # TimeoutView's vtable (stock 1.12)
IDLE, LIMIT = 228, 240                    # UI+: the idle passes, the saver's limit (x 30 passes)
STATE = 232                               # UI+: 0 none, 1 dimmed, 2 the TimeoutView pushed
LIMIT_SET = 2                             # the limit written when the snapshot's is 0 (the saver off)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def tap(r, key, after=40):
    r.p.press_for(key, 8)
    r.p.release_for(key, after)


def open_page(key):
    def go(r):
        tap(r, key, 120)
        return True
    return go


def open_scope(r):
    tap(r, TRIG, 60)
    r.p.press_for(TRIG, HOLD)
    r.p.release_for(TRIG, 60)
    return r.long("scope_up") == 1


CASES = {"fltr": open_page(FLTR), "amp": open_page(AMP), "fx": open_page(FX), "scope": open_scope}


def lit(g) -> int:
    return sum(sum(row) for row in g)


def ui_of(m) -> int:
    mv = m.long(Q.MAIN_VIEW)
    s = m.long(mv + 44) if Q._ram(mv) else 0
    return s - 64 if Q._ram(s) else 0


def run_case(name, work, a, lay) -> dict:
    r = MO.Rig(a.build, a.snapshot, work)   # (no lay: the Rig's every-instruction counter would slow it 10x)
    r.lay = lay
    tap(r, SYN, 40)
    r.ticks(300)
    fact(f"{name}: the page up", CASES[name](r))
    r.ticks(120)
    out = {"before": lit(r.shot(f"{name}_0_page"))}
    fact(f"{name}: the page lit before the saver", out["before"] > 0, str(out["before"]))
    ui = ui_of(r.m)
    fact(f"{name}: the UI loop found", ui != 0)
    if not ui:
        return out
    limit = r.m.long(ui + LIMIT)
    if limit <= 0 or limit > 100_000:
        r.wlong(ui + LIMIT, LIMIT_SET)
        limit = LIMIT_SET
    r.wlong(ui + IDLE, limit * 30 - 4)      # stock's own loop counts the rest and pushes the view
    r.m.flush()
    r.ticks(60)
    out["state"] = r.m.long(ui + STATE)
    out["views"] = [hex(v) for v in Q.views(r.m)]
    out["saver"] = lit(r.shot(f"{name}_1_saver"))
    fact(f"{name}: stock's TimeoutView pushed", SAVER_VT in Q.views(r.m), f"state {out['state']}, {out['views']}")
    fact(f"{name}: the glass black under the saver", out["saver"] == 0, f"{out['saver']} px lit")
    r.ticks(600)                            # five seconds on: nothing of ours drawn alone over it
    out["later"] = lit(r.shot(f"{name}_2_later"))
    fact(f"{name}: still black five seconds on", out["later"] == 0, f"{out['later']} px lit")
    tap(r, NO, 120)
    out["views_after"] = [hex(v) for v in Q.views(r.m)]
    out["after"] = lit(r.shot(f"{name}_3_woken"))
    fact(f"{name}: a key takes the saver away", SAVER_VT not in Q.views(r.m), str(out["views_after"]))
    fact(f"{name}: the glass lit again", out["after"] > 0, str(out["after"]))
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--cases", default=",".join(CASES))
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    if "scope_up" not in lay:
        print("SAVER FAILED: scope_up not in the layout")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    res = {}
    for n in [c for c in a.cases.split(",") if c]:
        try:
            res[n] = run_case(n, work, a, lay)
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
        gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "saver.json").write_text(json.dumps({"facts": FACTS, "cases": res}, indent=1))
    print("SAVER OK" if good else "SAVER FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    os.environ.setdefault("DNFW_EMU_FLAGS", '{"weakptr": false}')
    sys.exit(main())
