"""(2.2, docs/design/sampling/loop.md "CUST") the CUST picker (csrc/srcsel/pick.c) on the ColdFire emulator: the gate's
`custpick` step.

On emu_rift_pick.py's world (the build over its UI snapshot, the UI running), LOOP's description (dnfw.loop.lamp desc3) on
the first wide slot, as csrc/sampler/lamps.c leaves it at power-on, and the active track picked onto it. Its SYN page 1
holds SRC on knob A; page 2 its four CST knobs (dnfw.srcsel CUST_LABELS, tops CUST_TOPS: the CUST mask). Checks:
  off      SRC at OFF: A pushed and let go opens no picker;
  open     SRC at CUST: A pushed and let go opens it, the glass redrawn, the mask the CST knobs' (0);
  keys     RIGHT twice and YES: T3 on, CST1's word 4 << 8; RIGHT to MAIN and YES: CST3's 16 << 8; on to REV and YES:
           CST4's 8 << 8 (bit 21); the mask all three;
  knobs    C up: the active track's switch on; D up: every switch on (the three words 63 << 8); D down: all off;
  close    YES at MAIN, then NO: closed, the CST words kept (MAIN alone);
  turn     A pushed, turned and let go: no picker (a turn), SRC moved;
  away     opened again: another track (TRK + a trig) closes it; opened again: a page key (AMP) closes it;
  stock    the 18 other words of the sound and every other track's sound unchanged by the picker.
Every check prints PASS or FAIL; exit 0 when every one passes (the last line CUST PICKER OK).

Usage (bench): python -u scripts/emu_cust_pick.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct

import emu_rift_pick as RP                  # (beside this script, as emu_wide40.py; it adds src/)
import emu_wide40 as W40
from dnfw import srcsel as SS              # (src/ on the path: emu_rift_pick adds it)

HERE = pathlib.Path(__file__).resolve().parent

PUSH_A = (5, 0)                             # emulib.panel ENCODER_PUSH[0] (code 41)
YES, NO, LEFT, RIGHT = (1, 1), (1, 3), (1, 4), (1, 6)
OFF_WORD, CUST_WORD = 0x0000, 0x6800        # SRC's knob at 0 (OFF) and at 104 (choice 19, CUST: 104 x 24 >> 7)
assert SS.CUST == 19 and min(104 * len(SS.CHOICES) >> 7, len(SS.CHOICES) - 1) == SS.CUST
TAP = 6_000_000


def put_loop(m, lay: dict, guest) -> tuple[int, object]:
    """LOOP's description after the RIFT ones world() put in, on the first wide slot -> (its type, the description)"""
    from dnfw.engines.machines import WIDE_FIRST
    try:
        from dnfw.loop import lamp
    except ModuleNotFoundError:                 # (a tree without LOOP: THRU, the selector's other machine, SRC on knob A)
        from dnfw.thru import lamp
    from dnfw.waverider import lampdesc as LDS
    d = lamp.desc3()
    n = m.long(lay["smp_lamps_ndesc3"])
    at = struct.unpack(">H", bytes(m.read(lay["smp_lamps_d3at"] + 2 * (n - 1), 2)))[0]
    end = at + W40._desc_len(bytes(m.read(lay["smp_lamps_d3pool"] + at, 1024)))
    m.write(lay["smp_lamps_d3pool"] + end, LDS.pack_machine3(d))
    m.write(lay["smp_wide_d3"], struct.pack(">H", end + 1))
    m.write(lay["smp_wide"], struct.pack(">I", LDS.wide_word(lamp.OWNER, lamp.MACHINE)))
    m.write(lay["smp_wide_n"], struct.pack(">I", 1))
    m.write(lay["smp_wide_gen"], struct.pack(">I", 1))
    guest(m, lay["mg_ready"])
    return WIDE_FIRST, d


class Pick:
    def __init__(self, w: W40.WideTurns, lay: dict, t: int, d):
        from dnfw import srcsel as SS
        from dnfw.waverider import lampdesc as LDS
        self.w, self.lay, self.t = w, lay, t
        slot = {k.label: LDS.WIDE_RECORD_SLOT[k.record] for k in d.knobs}
        self.src = slot["SRC"]
        self.cst = [slot[n] for n in SS.CUST_LABELS]

    def int_(self, name: str, size: int = 4) -> int:
        return int.from_bytes(bytes(self.w.m.read(self.lay[name], size)), "big", signed=True)

    def up(self) -> bool:
        return self.int_("ssp_ui") != 0

    def mask(self) -> int:
        return self.int_("ssp_mask") & SS.CUST_MASK

    def cst_words(self) -> list[int]:
        return [self.w.words(self.t)[s] for s in self.cst]

    def frame(self) -> bytes:
        cap = self.w.panel.capture
        return bytes(cap.frames[-1]) if cap and cap.frames else b""

    def syn(self, src_word: int) -> None:
        """SRC set to SRC_WORD, the SYN page 1 drawn anew"""
        self.w.put(self.t, self.src, src_word)
        self.w.page(0)
        self.w.panel.settle(8_000_000)

    def push(self) -> None:
        self.w.panel.tap(PUSH_A, TAP)
        self.w.panel.settle(6_000_000)

    def key(self, k, n: int = 1) -> None:
        for _ in range(n):
            self.w.panel.tap(k, TAP)
        self.w.panel.settle(4_000_000)


def checks(p: Pick, report: dict) -> dict[str, list[str]]:
    w, t = p.w, p.t
    out: dict[str, list[str]] = {}
    others = {u: w.words(u) for u in range(16) if u != t}

    p.syn(OFF_WORD)
    opens = p.int_("ssp_opens")
    p.push()
    out["off: SRC at OFF, A pushed: no picker"] = [] if not p.up() and p.int_("ssp_opens") == opens else \
        [f"the picker up {p.up()}, opens {opens} -> {p.int_('ssp_opens')}"]
    p.key(NO)                                                   # (a routes popup the push may have opened)

    p.syn(CUST_WORD)
    before = p.frame()
    w.panel.screen("syn_cust")
    p.push()
    w.panel.screen("picker")
    bad = [] if p.up() and p.int_("ssp_opens") == opens + 1 else [f"not opened: up {p.up()}, opens {p.int_('ssp_opens')}"]
    bad += [] if p.frame() and p.frame() != before else ["the glass not redrawn"]
    bad += [] if p.mask() == 0 else [f"the mask {p.mask():#x}, not 0"]
    out["open: SRC at CUST, A pushed: the picker"] = bad

    p.key(RIGHT, 2)
    p.key(YES)
    got1 = (p.int_("ssp_cur"), p.cst_words())
    p.key(RIGHT, 14)
    p.key(YES)
    got2 = (p.int_("ssp_cur"), p.cst_words(), p.mask())
    p.key(RIGHT, 6)                             # (one past REV: the cursor stops there)
    p.key(YES)
    got3 = (p.int_("ssp_cur"), p.cst_words(), p.mask())
    p.key(LEFT, 5)
    back = p.int_("ssp_cur")
    report["keys"] = {"T3": got1, "MAIN": got2, "REV": got3, "back": back}
    bad = [] if got1 == (2, [0x0400, 0, 0, 0]) else [f"after RIGHT RIGHT YES: cursor, words {got1}, not (2, [0x400, 0, 0, 0])"]
    bad += [] if got2 == (16, [0x0400, 0, 0x1000, 0], 1 << 2 | 1 << 16) else \
        [f"after RIGHT x14 YES: cursor, words, mask {got2}, not (16, [0x400, 0, 0x1000, 0], 0x10004)"]
    bad += [] if got3 == (21, [0x0400, 0, 0x1000, 0x0800], 1 << 2 | 1 << 16 | 1 << 21) else \
        [f"after RIGHT x6 YES: cursor, words, mask {got3}, not (21, [0x400, 0, 0x1000, 0x800], 0x210004)"]
    bad += [] if back == 16 else [f"LEFT x5: the cursor {back}, not 16 (MAIN)"]
    out["keys: RIGHT and YES set T3, MAIN and REV"] = bad

    trk = w.turn([2], RP.COUNTS)
    m_trk = p.mask()
    w.turn([3], RP.COUNTS)
    all_on = (p.mask(), p.cst_words())
    w.turn([3], -RP.COUNTS)
    all_off = (p.mask(), p.cst_words())
    report["knobs"] = {"C": [m_trk, {str(k): v for k, v in trk.items()}], "D+": all_on, "D-": all_off}
    want = 1 << 2 | 1 << 16 | 1 << 21 | 1 << t
    bad = [] if m_trk == want else [f"C up: the mask {m_trk:#x}, not {want:#x}"]
    bad += [] if all_on == (SS.CUST_MASK, [0x3F00] * 3 + [0x0F00]) else [f"D up: {all_on}"]
    bad += [] if all_off == (0, [0, 0, 0, 0]) else [f"D down: {all_off}"]
    out["knobs: C the active track, D all"] = bad

    p.key(YES)
    p.key(NO)
    got = (p.up(), p.cst_words())
    out["close: YES at MAIN, NO: closed, kept"] = [] if got == (False, [0, 0, 0x1000, 0]) else [f"up, words {got}"]

    p.syn(CUST_WORD)
    opens = p.int_("ssp_opens")
    w.guard_out([0])
    w.panel.push_and_turn(0, -RP.COUNTS)
    w.panel.settle(6_000_000)
    src = w.words(t)[p.src]
    out["turn: A pushed and turned: a turn, no picker"] = [] if not p.up() and p.int_("ssp_opens") == opens \
        and src != CUST_WORD else [f"up {p.up()}, opens {opens} -> {p.int_('ssp_opens')}, SRC {src:#06x}"]

    bad = []
    p.syn(CUST_WORD)
    p.push()
    was = p.up()
    w.track((t + 1) % 16)
    bad += [] if was and not p.up() else [f"another track: up before {was}, after {p.up()}"]
    w.track(t)
    p.syn(CUST_WORD)
    p.push()
    was = p.up()
    p.key(RP.AMP)
    bad += [] if was and not p.up() else [f"AMP: up before {was}, after {p.up()}"]
    out["away: another track or a page key closes it"] = bad

    mine = [s for s in range(80) if s not in (p.src, *p.cst)]
    now = w.words(t)
    changed = {u: [s for s in range(80) if v[s] != w.words(u)[s]] for u, v in others.items()}
    bad = [f"track {u}: slots {s} changed" for u, s in changed.items() if s]
    bad += [f"slot {s} of the track: {now[s]:#06x}, not {p.base[s]:#06x}" for s in mine if now[s] != p.base[s]]
    out["stock: no other word written"] = bad
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--json", default=None)
    ap.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = ap.parse_args()
    from emu_encoder_trace import guest
    m, panel, lay, descs, kit, commit = RP.world(a, "custpick")
    ty, d = put_loop(m, lay, guest)
    w = W40.WideTurns(m, panel, lay, kit, commit)
    w.rift, w.wide = {x.type for x in descs}, {ty}
    t = w.ui()
    commit(t, ty)
    good = w.type_of(t) == ty
    print(f"{'PASS' if good else 'FAIL'} track {t} picked onto LOOP: type {w.type_of(t)} (want {ty})", flush=True)
    p = Pick(w, lay, t, d)
    p.base = w.words(t)
    report: dict = {"type": ty, "track": t, "src slot": p.src, "cst slots": p.cst}
    bads = checks(p, report) if good else {}
    for name, bad in bads.items():
        good = good and not bad
        print(f"{'PASS' if not bad else 'FAIL'} {name}" + "".join(f"\n     BAD {x}" for x in bad[:20]), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": bads, "report": report}, indent=1))
    print("CUST PICKER OK" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
