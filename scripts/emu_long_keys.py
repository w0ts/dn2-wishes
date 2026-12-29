"""[TEMPO] tapped twice and held 6 s, [PRESET] held a second (csrc/inserts/ovw.c) in the ColdFire emulator: the gate step
`longkeys`.

    emu_long_keys.py --build BUILD.syx --snapshot SNAP --work DIR [--stock-snapshot SNAP]

The User: "put the CPU/RAM overview on a long press of the METRONOME button and not FUNC click-and-hold" (the DN2's
metronome is METRO on the [TEMPO] screen) and "SAMPLE BROWSER on a long press of PRESET". Stock 1.12 (measured,
2026-11-21): [TEMPO] and [PRESET] act on the RELEASE only (the TEMPO screen, the PRESET / KIT menu; the same after a
1.4 s hold); their press and hold change nothing; FUNC + [TEMPO] is tap tempo, FUNC + [PRESET] PERFORM KIT.

On the build and its own snapshot, from a SYN page, and stock 1.12 on its own snapshot (ui1200M beside SNAP):
 1. [TEMPO] tapped, and held 0.5 s: nothing while held; the release opens the TEMPO screen, pixel for pixel stock's
    (the same steps on stock); a tap closes it: the screen before;
 2. (2026-11-28, the User: "[TEMPO] double tap toggles the CPU meter") [TEMPO] tapped twice (the second press 10
    ticks after the first release, inside stock's own double-press window): the meter on (mtr_on, mtr_toggles) over the
    page, the title bar as before (the TEMPO screen the first tap opened, closed by the second); tapped twice again:
    off, the screen before; a slow double tap (40 ticks apart, past stock's window):
    no toggle, the screen before (the TEMPO screen opened and closed); FUNC + [TEMPO] twice fast (tap tempo): no toggle;
    [TEMPO] held 1.3 s (2026-12-01, restored): the meter while held, let go: gone, the screen before (no TEMPO screen);
    held 6 s: the USB black box (mtr_box, ubx_draws), let go: gone, the screen before (no TEMPO screen: the release
    dropped); held 6 s with the meter on: the meter still on after; (2026-12-01, the User: "NO exits; while it is up,
    knobs and keys do nothing"; 2026-12-16 the keys stock's again) a knob turned: dropped, YES and C's push: not dropped, still up; NO: off, the page exactly as before
    the meter; the control: the same turn without the meter changes the page; (2026-11-28, the User: "pressing any pages should exit it")
    [FLTR] pressed with the meter on: the meter off (mtr_page_offs) and FLTR's page pixel for pixel as [FLTR] gives
    without the meter (the control: that page differs from SYN's); tapped twice there: on, twice again: off; FUNC
    tapped then held (an old gesture): no meter;
 3. FUNC + [TEMPO]: tap tempo, pixel for pixel stock's; no meter;
 4. [PRESET] tapped, and held 0.5 s: the PRESET / KIT menu on the release, pixel for pixel stock's; a tap closes it;
 5. [PRESET] held 1.3 s on a track with a sample machine (sound+0xDE 8): the sample browser open (smp_fb_open) for the
    track (LOAD TRK offered: 5 actions on a sample in PROJECT RAM); let go: the browser still up, the screen unchanged
    (no PRESET menu); NO closes it, the screen before;
 6. the same on a track with no sample machine (FM TONE): browse only (smp_fb_browse), no LOAD TRK in either store's
    action list; NO closes it;
 7. FUNC + [PRESET]: PERFORM KIT toggled, pixel for pixel stock's, no browser (and again: back as it was);
 8. negative control, stock 1.12: [TEMPO] and [PRESET] held 1.3 s: no meter, no browser (the screen unchanged while
    held), their release the TEMPO screen and the PRESET menu, pixel for pixel ours; [TEMPO] tapped twice: the screen
    before, no meter (ours draws the meter there);
 9. (2.2.0) every UI pass held 20 ticks (a full CPU): a person's double tap turns the meter on and it is drawn; the
    control: its items were handed over more than 48 ticks apart, so the ticks alone (2.1.0) would not have counted it;
 and no fault. Exit 0 and "LONG KEYS OK" when every fact holds (WORK/longkeys.json, PNGs).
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
import emu_mix_overview as MO  # noqa: E402  (its Rig, rows, diff)
from emulib.panel import NO  # noqa: E402

FUNC, SYN, FLTR, TEMPO, PRESET = (2, 0), (0, 1), (0, 2), (1, 0), (0, 6)
YES, PUSH_C = (1, 1), (5, 2)            # codes 10 and 43 (C's push): channel (code - 1) >> 3, bit (code - 1) & 7
KIT_PTR, UI_TRACK = 0x800052A0, 0x42432A6C
HOLD, HALF, SETTLE = 160, 60, 1000      # panel ticks (121 a second)
FUNC_SETTLE = 100                       # ticks after FUNC's release: stock's title message has stopped sliding
BOX_HOLD = 760                          # past ovw.c's BOX_TICKS (726, 6 s)
DTAP_TICKS_OURS = 48                    # ovw.c DTAP_TICKS
DTAP_GAP, SLOW_GAP = 10, 70             # ticks from the first release (an 8-tick press) to the second press: ours counts a
                                        # double within 48 ticks (0.4 s) of the first release (ovw.c DTAP_TICKS); stock's
                                        # own 0x04 mark needs the second press within about 30 ticks of the first PRESS
                                        # (measured 2026-11-28: 8 + 22 double, 8 + 24 single, 20 + 15 single)
HUMAN = ((12, 25), (15, 40))            # (2026-12-01, the User: "double press on tempo button does not work") a person's
                                        # double press: press ticks, gap ticks (305 ms and 454 ms press to press: past
                                        # stock's window; main 227de46d toggled nothing on 12 + 25)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def rig(build, snapshot, work, lay=None):
    r = MO.Rig(build, snapshot, work)
    r.lay = lay
    return r


def tap(r, key, after=40):
    r.p.press_for(key, 8)
    r.p.release_for(key, after)


def dtap(r, gap=DTAP_GAP):
    """[TEMPO] tapped twice, GAP ticks from the first release to the second press"""
    r.p.press_for(TEMPO, 8)
    r.p.release_for(TEMPO, gap)
    r.p.press_for(TEMPO, 8)
    r.p.release_for(TEMPO, 60)


def dtap_at(r, press, gap):
    """[TEMPO] tapped twice as a person does: PRESS ticks down, GAP ticks up between"""
    r.p.press_for(TEMPO, press)
    r.p.release_for(TEMPO, gap)
    r.p.press_for(TEMPO, press)
    r.p.release_for(TEMPO, 60)


def no_dots(a):
    """the screen without the page dots' column (x 123..127 under the title bar), as emu_voice_overview.py's"""
    return None if a is None else a[:10] + [row[:123] + [0] * (len(row) - 123) for row in a[10:]]


def title(g):
    """the title bar's rows (the glass's top 10)"""
    return [row[:] for row in g[:10]]


def to_syn(r):
    tap(r, SYN, 40)
    r.ticks(SETTLE)


def stock_like_steps(r, tag) -> dict:
    """the steps run alike on ours and on stock: taps, half-second holds, FUNC + key"""
    out = {}
    to_syn(r)
    out["pre"] = r.shot(f"{tag}_pre")
    for name, key in (("tempo", TEMPO), ("preset", PRESET)):
        tap(r, key, 60)
        out[f"{name}_tap"] = r.shot(f"{tag}_{name}_tap")
        tap(r, key, 60)
        r.ticks(SETTLE)
        out[f"{name}_tap_closed"] = r.shot(f"{tag}_{name}_tap_closed")
        r.p.press_for(key, HALF)
        out[f"{name}_h05_held"] = r.shot(f"{tag}_{name}_h05_held")
        r.p.release_for(key, 60)
        out[f"{name}_h05"] = r.shot(f"{tag}_{name}_h05")
        tap(r, key, 60)
        r.ticks(SETTLE)
        out[f"{name}_h05_closed"] = r.shot(f"{tag}_{name}_h05_closed")
    # the FUNC shots wait for stock's message ("Tap tempo", "Perform Kit=ON") to finish sliding into the title bar:
    # measured 2026-12-17 (stock 1.12 and two builds, the title traced tick by tick), the slide ends about 50 ticks
    # after the key's press and its frames on the way depend on the tick the key lands on (stock itself draws other
    # frames with the key one tick later), so a shot inside the slide compared the tick phase, not the screen
    r.p.press_for(FUNC, 10)
    tap(r, TEMPO, 20)
    r.p.release_for(FUNC, FUNC_SETTLE)
    out["func_tempo"] = r.shot(f"{tag}_func_tempo")
    to_syn(r)
    r.p.press_for(FUNC, 10)
    tap(r, PRESET, 20)
    r.p.release_for(FUNC, FUNC_SETTLE)
    out["func_preset"] = r.shot(f"{tag}_func_preset")
    r.p.press_for(FUNC, 10)
    tap(r, PRESET, 20)
    r.p.release_for(FUNC, 20)
    to_syn(r)
    out["end"] = r.shot(f"{tag}_end")
    return out


def held_steps(r, tag) -> dict:
    """[TEMPO] and [PRESET] held 1.3 s, from the SYN page"""
    out = {}
    to_syn(r)
    out["pre"] = r.shot(f"{tag}_hpre")
    r.p.press_for(TEMPO, HOLD)
    out["tempo_held"] = r.shot(f"{tag}_tempo_held")
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    out["tempo_after"] = r.shot(f"{tag}_tempo_after")
    tap(r, NO, 40)                       # (stock: its TEMPO screen closed by NO)
    to_syn(r)
    out["pre2"] = r.shot(f"{tag}_hpre2")
    r.p.press_for(PRESET, HOLD)
    out["preset_held"] = r.shot(f"{tag}_preset_held")
    r.p.release_for(PRESET, 60)
    out["preset_after"] = r.shot(f"{tag}_preset_after")
    return out


def set_type(r, ty: int) -> int:
    kit = r.m.long(KIT_PTR)
    t = r.m.read(UI_TRACK, 1)[0] & 15
    va = kit + 52 + 1163 * t + 0xDE
    old = r.m.read(va, 1)[0]
    r.m.write(va, bytes([ty & 0xFF]))
    r.m.flush()
    return old


def actions(r, store: int) -> list[int]:
    lay = r.lay
    keep = r.m.long(lay["smp_fb_store"])
    r.wlong(lay["smp_fb_store"], store)
    n = MO.EM.guest(r.m, lay["smp_fb_nactions"], 0) & 0xFFFFFFFF
    acts = [MO.EM.guest(r.m, lay["smp_fb_action"], 0, a) & 0xFF for a in range(n)]
    r.wlong(lay["smp_fb_store"], keep)
    return acts


def close_browser(r) -> bool:
    for _ in range(6):
        if not r.m.long(r.lay["smp_fb_open"]):
            return True
        tap(r, NO, 40)
    return not r.m.long(r.lay["smp_fb_open"])


def ours(a, work, lay) -> dict:
    r = rig(a.build, a.snapshot, work / "ours", lay)
    r.m.write(lay["mtr_start_done"], (1).to_bytes(4, "big"))
    sh = stock_like_steps(r, "o")
    D = MO.diff
    fact("[TEMPO] tapped: the TEMPO screen on the release; a tap closes it, the screen before",
         D(sh["tempo_tap"], sh["pre"]) > 300 and D(sh["tempo_tap_closed"], sh["pre"]) == 0)
    fact("[TEMPO] held 0.5 s: nothing while held; its release the TEMPO screen",
         D(sh["tempo_h05_held"], sh["pre"]) == 0 and D(sh["tempo_h05"], sh["tempo_tap"]) == 0)
    fact("[PRESET] tapped: the PRESET / KIT menu on the release; a tap closes it, the screen before",
         D(sh["preset_tap"], sh["pre"]) > 300 and D(sh["preset_tap_closed"], sh["pre"]) == 0)
    fact("[PRESET] held 0.5 s: nothing while held; its release the menu",
         D(sh["preset_h05_held"], sh["pre"]) == 0 and D(sh["preset_h05"], sh["preset_tap"]) == 0)
    up0 = r.long("mtr_big")
    fact("FUNC + [TEMPO] (tap tempo), FUNC + [PRESET] (PERFORM KIT): no meter, no browser",
         up0 == 0 and r.long("smp_fb_open") == 0)

    # 2. the meter: [TEMPO] tapped twice (2026-11-28)
    to_syn(r)
    pre = r.shot("o_m_pre")
    t0, s0 = r.long("mtr_toggles"), r.long("mtr_big_shows")
    dtap(r)
    r.ticks(SETTLE)
    on = r.shot("o_m_on")
    fact("[TEMPO] tapped twice: the meter on over the page (mtr_on, toggled once)",
         r.long("mtr_on") == 1 and r.long("mtr_big") == 1 and r.long("mtr_toggles") == t0 + 1
         and r.long("mtr_big_shows") == s0 + 1 and D(on, pre) > 300,
         f"on {r.long('mtr_on')} big {r.long('mtr_big')} toggles {r.long('mtr_toggles') - t0} {D(on, pre)} px")
    fact("... the title bar as before (the TEMPO screen the first tap opened, closed by the second)",
         title(on) == title(pre))
    pre_k = pre
    # 2026-12-01 (the User: "NO exits; while it is up, knobs and keys do nothing (today they change the page under
    # it)"): a knob turned with the meter up: dropped; YES and an encoder push: stock's since 2026-12-16 (the User: "like
    # on other pages"; they change nothing on the SYN page); the meter stays; NO: the meter off and the page exactly as
    # before the meter (nothing under it changed)
    d0, n0 = r.long("mtr_dropped"), r.long("mtr_no_offs")
    r.m.pc = r.p.panelin.encoder(r.m.m, r.p.profile, 2, 1)   # (as emu_line_redraw.py's turn)
    r.ticks(200)
    turned = (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_dropped") - d0)
    tap(r, YES, 40)
    tap(r, PUSH_C, 40)
    keyed = (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_dropped") - d0)
    fact("... a knob turned: dropped; YES and a push: stock's (2026-12-16: not dropped); the meter still up",
         turned[:2] == (1, 1) and turned[2] >= 1 and keyed[:2] == (1, 1) and keyed[2] == turned[2],
         f"after the turn {turned}, after the keys {keyed}")
    tap(r, NO, 40)
    r.ticks(SETTLE)
    after_no = r.shot("o_m_after_no")
    fact("... NO: the meter off (mtr_no_offs), the page exactly as before the meter (the turn and keys changed nothing)",
         r.long("mtr_on") == 0 and r.long("mtr_big") == 0 and r.long("mtr_no_offs") == n0 + 1
         and D(after_no, pre_k) == 0, f"on {r.long('mtr_on')} offs {r.long('mtr_no_offs') - n0} {D(after_no, pre_k)} px")
    for _ in range(3):                   # the control: a turn without the meter (three of 20 counts, as
        r.m.pc = r.p.panelin.encoder(r.m.m, r.p.profile, 2, 20)   # emu_updown_pages' TYPE turns: the knob notches)
        r.ticks(60)
    r.ticks(SETTLE)
    ctl = r.shot("o_m_turn_ctl")
    fact("... the control: a turn with the meter off changes the page", D(ctl, pre_k) > 0, f"{D(ctl, pre_k)} px")
    for _ in range(3):
        r.m.pc = r.p.panelin.encoder(r.m.m, r.p.profile, 2, -20)  # (the value back, near enough: the knob
        r.ticks(60)                                               # notches; the page shot again below)
    r.ticks(SETTLE)
    pre = r.shot("o_m_pre2")             # (the page as the control turn left it: the next facts' "before")
    dtap(r)                              # (on again, for the next fact)
    r.ticks(SETTLE)
    dtap(r)
    r.ticks(SETTLE)
    off = r.shot("o_m_off")
    fact("[TEMPO] tapped twice again: the meter off, the screen before", r.long("mtr_on") == 0
         and r.long("mtr_big") == 0 and r.long("mtr_toggles") == t0 + 3 and D(off, pre) == 0, f"{D(off, pre)} px")
    dtap(r, SLOW_GAP)
    r.ticks(SETTLE)
    fact("a slow double tap (70 ticks apart, past ours, 0.4 s): no toggle, the screen before (TEMPO screen opened "
         "and closed)",
         r.long("mtr_toggles") == t0 + 3 and r.long("mtr_big") == 0 and D(r.shot("o_m_slow"), pre) == 0)
    r.p.press_for(FUNC, 10)
    tap(r, TEMPO, 10)
    tap(r, TEMPO, 20)
    r.p.release_for(FUNC, 20)
    fact("FUNC + [TEMPO] twice fast (tap tempo): no toggle", r.long("mtr_toggles") == t0 + 3 and r.long("mtr_big") == 0)
    to_syn(r)
    pre_h = r.shot("o_m_pre_h")
    h0 = r.long("ovw_tempo_holds")
    r.p.press_for(TEMPO, HOLD)
    held = r.shot("o_m_held")
    held_big = (r.long("mtr_big"), r.long("mtr_hold"), r.long("ovw_tempo_holds"))
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    h13 = r.shot("o_m_h13")
    fact("[TEMPO] held 1.3 s: the meter while held (2026-12-01, restored); let go: gone, the screen before (no TEMPO "
         "screen: the release dropped)", held_big == (1, 1, h0 + 1) and D(held, pre_h) > 300
         and title(held) == title(pre_h) and r.long("mtr_big") == 0 and r.long("mtr_hold") == 0
         and r.long("mtr_on") == 0 and D(h13, pre_h) == 0,
         f"while held {held_big}, after: big {r.long('mtr_big')} hold {r.long('mtr_hold')}, held {D(held, pre_h)} px, "
         f"release {D(h13, pre_h)} px")
    pre = r.shot("o_m_pre_box")
    b0, u0 = r.long("ovw_tempo_opens"), r.long("ubx_draws")
    r.p.press_for(TEMPO, BOX_HOLD)
    box = r.shot("o_m_box")
    fact("[TEMPO] held 6 s: the USB black box over the page (mtr_box, drawn)",
         r.long("mtr_box") == 1 and r.long("mtr_big") == 1 and r.long("ovw_tempo_opens") == b0 + 1
         and r.long("ubx_draws") > u0 and D(box, pre) > 300, f"box {r.long('mtr_box')} draws {r.long('ubx_draws') - u0}")
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    fact("... let go: the box gone, the screen before (no TEMPO screen: the release dropped)",
         r.long("mtr_box") == 0 and r.long("mtr_big") == 0 and D(r.shot("o_m_box_after"), pre) == 0)
    numbers_page(r, pre)
    # 2026-11-28 (the User, on the DN2: "pressing any pages should exit it"): a page key turns the meter off and goes
    # on to stock, whose page opens as without the meter (the FLTR page shot first with the meter off: the control)
    dtap(r)
    r.ticks(SETTLE)
    to_syn(r)
    tap(r, FLTR, 40)
    r.ticks(SETTLE)
    fltr_plain = r.shot("o_m_fltr_plain")
    to_syn(r)
    syn_back = r.shot("o_m_syn_back")
    dtap(r)
    r.ticks(SETTLE)
    po = r.long("mtr_page_offs")
    up_syn = r.long("mtr_big")
    tap(r, FLTR, 40)
    r.ticks(SETTLE)
    fltr_m = r.shot("o_m_fltr")
    fact("... the control: [FLTR] alone changes the page (its page differs from SYN's)",
         D(fltr_plain, syn_back) > 300, f"{D(fltr_plain, syn_back)} px")
    fact("... [FLTR] pressed with the meter on: the meter off, FLTR's page as without it",
         up_syn == 1 and r.long("mtr_on") == 0 and r.long("mtr_big") == 0 and r.long("mtr_page_offs") == po + 1
         and D(fltr_m, fltr_plain) == 0,
         f"up {up_syn} on {r.long('mtr_on')} big {r.long('mtr_big')} offs {r.long('mtr_page_offs') - po} "
         f"{D(fltr_m, fltr_plain)} px")
    dtap(r)
    r.ticks(SETTLE)
    fact("... tapped twice there: on again", r.long("mtr_on") == 1 and r.long("mtr_big") == 1)
    dtap(r)
    r.ticks(SETTLE)
    fact("... and twice again: off", r.long("mtr_on") == 0 and r.long("mtr_big") == 0)
    r.p.press_for(FUNC, 8)
    r.p.release_for(FUNC, 15)
    r.p.press_for(FUNC, 40)
    old = r.long("mtr_big")
    r.p.release_for(FUNC, 40)
    fact("FUNC tapped then held (an old gesture): no meter", old == 0 and r.long("mtr_on") == 0)
    human_taps(r)

    # 5. the browser on a sample track
    keep_ty = set_type(r, 8)
    to_syn(r)
    pre5 = r.shot("o_b_pre")
    p0 = r.long("ovw_preset_opens")
    r.p.press_for(PRESET, HOLD)
    bheld = r.shot("o_b_held")
    opened = r.long("smp_fb_open") == 1 and r.long("smp_fb_browse") == 0 and r.long("ovw_preset_opens") == p0 + 1
    r.p.release_for(PRESET, 60)
    bafter = r.shot("o_b_after")
    acts_ram = actions(r, 0)                    # (6 actions with LOAD TRK, 5 browse only: upstream v0.80's AUTO-PREVIEW,
                                                # smp_page.c smp_fb_action's 9, last in PROJECT RAM's SAMPLE ACTION menu)
    fact("[PRESET] held 1.3 s on a sample track: the browser for the track (LOAD TRK offered)",
         opened and D(bheld, pre5) > 300 and 0 in acts_ram and len(acts_ram) == 6, f"{acts_ram}")
    fact("... let go: the browser still up, the screen unchanged (no PRESET menu)",
         r.long("smp_fb_open") == 1 and D(bafter, bheld) == 0, f"{D(bafter, bheld)} px")
    closed = close_browser(r)
    r.ticks(SETTLE)
    fact("... NO closes it: the screen before", closed and D(r.shot("o_b_closed"), pre5) == 0)

    # 6. browse only
    set_type(r, 0)
    to_syn(r)
    r.p.press_for(PRESET, HOLD)
    r.p.release_for(PRESET, 60)
    r.shot("o_bb_after")
    acts_ram, acts_lib = actions(r, 0), actions(r, 1)
    fact("[PRESET] held 1.3 s on an FM TONE track: browse only (no LOAD TRK in either store)",
         r.long("smp_fb_open") == 1 and r.long("smp_fb_browse") == 1 and 0 not in acts_ram and 0 not in acts_lib
         and len(acts_ram) == 5, f"ram {acts_ram} lib {acts_lib}")
    fact("... NO closes it", close_browser(r))
    set_type(r, keep_ty)
    faults = list(getattr(r.m, "faults", []))
    fact("no fault (no guest exception)", not faults, str(faults[:3]))
    r.m = r.p = None
    sh["m_on"] = on
    return sh


def human_taps(r) -> None:
    """2026-12-01 (the User: "double press on tempo button does not work"): a person's slower double press, past
    stock's own double-press window, turns the meter on and off; the screen as before (the TEMPO screen opened and
    closed)"""
    to_syn(r)
    pre = r.shot("o_hu_pre")
    for press, gap in HUMAN:
        t0 = r.long("mtr_toggles")
        dtap_at(r, press, gap)
        r.ticks(SETTLE)
        on = (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_toggles") - t0)
        shot_on = r.shot(f"o_hu_on_{press}_{gap}")
        dtap_at(r, press, gap)
        r.ticks(SETTLE)
        off = r.shot(f"o_hu_off_{press}_{gap}")
        fact(f"a person's double press ({press}-tick presses, {gap} ticks apart, {(2 * press + gap) * 1000 // 121} ms "
             "first press to last release): the meter on, the title bar as before; again: off, the screen before",
             on == (1, 1, 1) and title(shot_on) == title(pre) and r.long("mtr_on") == 0 and r.long("mtr_big") == 0
             and D_(off, pre) == 0, f"on {on}, after {r.long('mtr_on')} {D_(off, pre)} px")


STARVE_SPIN = 0x47FFFF00                 # (starved_taps) bra.s * (0x60FE) at the top of the DDR, the check's own
STARVE_TICKS = 20                        # each UI pass held 20 ticks (165 ms): the UI task with a full CPU's leftovers


class Starve:
    """every UI pass (ovw_poll's entry) held STARVE_TICKS panel ticks in a spin, while the panel's key task goes on
    queueing the items; the key items ovw_key is handed, with the tick each is handed over at"""

    def __init__(self, r, lay):
        from unicorn import UC_HOOK_CODE
        self.r, self.entry, self.on, self.until, self.through, self.items = r, lay["ovw_poll"], False, -1, False, []
        r.m.write(STARVE_SPIN, bytes([0x60, 0xFE]))
        r.m.uc.hook_add(UC_HOOK_CODE, self.at_entry, begin=self.entry, end=self.entry)
        r.m.uc.hook_add(UC_HOOK_CODE, self.at_spin, begin=STARVE_SPIN, end=STARVE_SPIN)
        r.m.uc.hook_add(UC_HOOK_CODE, self.at_key, begin=lay["ovw_key"], end=lay["ovw_key"])
        r.m.flush()

    def tick(self, uc) -> int:
        return int.from_bytes(uc.mem_read(0x466768B0, 4), "big")

    def at_entry(self, uc, ad, sz, us):
        from unicorn.m68k_const import UC_M68K_REG_PC
        if not self.on:
            return
        if self.through:                 # (the pass the spin let go runs whole)
            self.through = False
            return
        self.until = self.tick(uc) + STARVE_TICKS
        uc.reg_write(UC_M68K_REG_PC, STARVE_SPIN)

    def at_spin(self, uc, ad, sz, us):
        from unicorn.m68k_const import UC_M68K_REG_PC
        if not self.on or self.tick(uc) >= self.until:
            self.through = True
            uc.reg_write(UC_M68K_REG_PC, self.entry)

    def at_key(self, uc, ad, sz, us):
        from unicorn.m68k_const import UC_M68K_REG_A7
        it = int.from_bytes(uc.mem_read(uc.reg_read(UC_M68K_REG_A7) + 4, 4), "big")
        b = bytes(uc.mem_read(it, 12))
        if b[0] == 0 and int.from_bytes(b[4:8], "big") == 9:
            self.items.append((self.tick(uc), b[11]))


def starved_taps(a, work, lay) -> None:
    """2.2.0 (2.1.0's known issue "the system meter is not drawn at 100 % CPU"; the User, 2026-12-20: "double tap on tempo
    button does not bring the load monitor anymore. but long press does", the CPU at 100 %): with every UI pass held
    STARVE_TICKS, a person's double tap (12-tick presses 25 ticks apart) turns the meter on and draws it; the control in the
    same run: the items were handed over further apart than DTAP_TICKS (the ticks alone, 2.1.0's rule, would not have
    counted it), and the panel byte's edges counted it (ovw_dtap_late)"""
    r = rig(a.build, a.snapshot, work / "starved", lay)
    r.m.write(lay["mtr_start_done"], (1).to_bytes(4, "big"))
    s = Starve(r, lay)
    to_syn(r)
    pre = r.shot("s_pre")
    t0, b0 = r.long("mtr_toggles"), r.long("ovw_dtap_late")
    s.on = True
    press, gap = HUMAN[0]
    dtap_at(r, press, gap)
    r.p.run_ticks(400)
    on_loaded = (r.long("mtr_on"), r.long("mtr_big"), r.long("mtr_toggles") - t0)
    s.on = False
    r.ticks(SETTLE)
    shot = r.shot("s_on")
    rel = [t for t, f in s.items if f & 0x10]
    prs = [t for t, f in s.items if f & 0x01 and not f & 0x10]
    handed = (prs[1] - rel[0]) & 0xFFF if len(rel) >= 1 and len(prs) >= 2 else -1
    fact(f"each UI pass held {STARVE_TICKS} ticks (a full CPU): a person's double tap ({press} + {gap} ticks) turns the "
         "meter on while starved, and it is drawn", on_loaded == (1, 1, 1) and r.long("mtr_big") == 1
         and MO.diff(shot, pre) > 300 and title(shot) == title(pre), f"on {on_loaded}, {MO.diff(shot, pre)} px")
    fact(f"... the control: its first release and second press were handed over more than {DTAP_TICKS_OURS} ticks "
         "apart (the ticks alone would not count it), the panel byte's edges did (ovw_dtap_late)",
         handed > DTAP_TICKS_OURS and r.long("ovw_dtap_late") == b0 + 1,
         f"handed {handed} ticks apart, by the edges {r.long('ovw_dtap_late') - b0}, items {s.items}")
    r.m = r.p = None


def D_(a, b):
    return MO.diff(a, b)


def numbers_page(r, pre) -> None:
    """2026-12-01 (the User: "double press on tempo should bring the cpu meter page and leave it on. WHILE on that
    page, long press on tempo should bring the page we had before with all the numbers"): the meter on, [TEMPO] held
    1.3 s: its numbers page (the USB black box's lines: mtr_nums, mtr_box) in the meter's place, still up after the
    release (no TEMPO screen); held again: the meter back; held again and NO: both off, the screen before; held again
    and a double tap: both off"""
    dtap(r)
    r.ticks(SETTLE)
    meter = r.shot("o_np_meter")
    g0, u0 = r.long("ovw_tempo_pages"), r.long("ubx_draws")
    r.p.press_for(TEMPO, HOLD)
    held = (r.long("mtr_nums"), r.long("mtr_box"), r.long("mtr_big"))
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    nums = r.shot("o_np_numbers")
    fact("the meter on, [TEMPO] held 1.3 s: its numbers page (the USB black box's lines) in its place, the title bar "
         "as before", held == (1, 1, 1) and r.long("ovw_tempo_pages") == g0 + 1 and r.long("ubx_draws") > u0
         and D_(nums, meter) > 300 and title(nums) == title(pre), f"held {held} {D_(nums, meter)} px")
    r.ticks(BOX_HOLD)
    later = r.shot("o_np_later")
    fact("... let go: the numbers page stays (mtr_on, mtr_nums), 6 s later too; no TEMPO screen (the release dropped)",
         r.long("mtr_on") == 1 and r.long("mtr_nums") == 1 and r.long("mtr_box") == 1 and r.long("mtr_big") == 1
         and title(later) == title(pre))
    tap(r, YES, 40)
    r.ticks(SETTLE)
    fact("... YES with the numbers page up (stock's, 2026-12-16): the page stays", r.long("mtr_nums") == 1 and r.long("mtr_box") == 1)
    r.p.press_for(TEMPO, HOLD)
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    back = r.shot("o_np_back")
    fact("... [TEMPO] held again: the meter back (mtr_nums 0), still on",
         r.long("mtr_on") == 1 and r.long("mtr_nums") == 0 and r.long("mtr_box") == 0 and r.long("mtr_big") == 1
         and D_(back, nums) > 300 and r.long("ovw_tempo_pages") == g0 + 2, f"{D_(back, nums)} px")
    r.p.press_for(TEMPO, HOLD)
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    tap(r, NO, 40)
    r.ticks(SETTLE)
    fact("... held again (numbers), then NO: meter and numbers page off, the screen before",
         r.long("mtr_on") == 0 and r.long("mtr_nums") == 0 and r.long("mtr_box") == 0 and r.long("mtr_big") == 0
         and D_(r.shot("o_np_no"), pre) == 0)
    dtap(r)
    r.ticks(SETTLE)
    r.p.press_for(TEMPO, HOLD)
    r.p.release_for(TEMPO, 60)
    r.ticks(SETTLE)
    nums2 = r.long("mtr_nums")
    dtap(r)
    r.ticks(SETTLE)
    fact("... on, held (numbers), then tapped twice: both off, the screen before", nums2 == 1
         and r.long("mtr_on") == 0 and r.long("mtr_nums") == 0 and r.long("mtr_box") == 0 and r.long("mtr_big") == 0
         and D_(r.shot("o_np_dtap_off"), pre) == 0)
    dtap(r)
    r.ticks(SETTLE)
    fact("... tapped twice again: the meter page first (not the numbers)", r.long("mtr_on") == 1
         and r.long("mtr_nums") == 0 and r.long("mtr_box") == 0)
    dtap(r)
    r.ticks(SETTLE)


def stock(a, work, o) -> None:
    snap = a.stock_snapshot or str(pathlib.Path(a.snapshot).parent / "ui1200M.snap")
    r = rig(None, snap, work / "stock")
    sh = stock_like_steps(r, "s")
    D = MO.diff
    keys = [k for k in sh if k not in ("pre", "end", "m_on")]

    def cmp(k):                          # FUNC held: our load labels in the title bar's right end (meter.c, as ever);
        # the page dots' column x 123..127 under the title bar left out: ours adds the overview's star there on SYN's,
        # FLTR's, AMP's, FX's and MOD's pages (2026-12-01, csrc/waverider/dots.c), stock has none
        a, b = no_dots(sh[k]), no_dots(o[k])
        if not k.startswith("func_"):
            return D(a, b)
        return sum(1 for y in range(64) for x in range(128) if (y >= 10 or x < 96) and a[y][x] != b[y][x])
    fact("stock 1.12: the same taps, half-second holds, FUNC + [TEMPO] and FUNC + [PRESET]: every screen pixel for "
         "pixel ours (with FUNC held, but for our load labels' corner; but the dots' column: the star)",
         all(cmp(k) == 0 for k in keys), str({k: (cmp(k), D(sh[k], o[k])) for k in keys}))
    h = held_steps(r, "s")
    fact("negative control, stock 1.12: [TEMPO] held 1.3 s changes nothing while held (no meter); its release the "
         "TEMPO screen", D(h["tempo_held"], h["pre"]) == 0 and D(h["tempo_after"], sh["tempo_tap"]) == 0)
    to_syn(r)
    pre = r.shot("s_d_pre")
    dtap(r)
    r.ticks(SETTLE)
    fact("negative control, stock 1.12: [TEMPO] tapped twice: the screen before (the TEMPO screen opened and closed), "
         "no meter", D(r.shot("s_d_after"), pre) == 0 and D(o["m_on"], pre) > 300)
    for press, gap in HUMAN:
        dtap_at(r, press, gap)
        r.ticks(SETTLE)
        fact(f"negative control, stock 1.12: a person's double press ({press} + {gap} ticks): the screen before, no "
             "meter", D(r.shot(f"s_hu_{press}_{gap}"), pre) == 0)
    fact("negative control, stock 1.12: [PRESET] held 1.3 s changes nothing while held (no browser); its release the "
         "PRESET / KIT menu", D(h["preset_held"], h["pre2"]) == 0 and D(h["preset_after"], sh["preset_tap"]) == 0)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock-snapshot", default=None)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = [k for k in ("ovw_tempo_opens", "ovw_preset_opens", "mtr_big", "mtr_big_shows", "mtr_start_done",
                        "mtr_on", "mtr_box", "mtr_toggles", "mtr_page_offs", "ubx_draws",
                        "mtr_hold", "mtr_no_offs", "mtr_dropped", "ovw_tempo_holds", "mtr_nums", "ovw_tempo_pages",
                        "smp_fb_open", "smp_fb_browse", "smp_fb_store", "smp_fb_nactions", "smp_fb_action",
                        "ovw_poll", "ovw_key", "ovw_dtap_late")
            if k not in lay]
    if need:
        print(f"LONG KEYS FAILED: not in the layout: {need}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        o = ours(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ours ran to the end ({type(e).__name__}: {e})", False)
        o = None
    gc.collect()
    try:
        starved_taps(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"the starved double tap ran to the end ({type(e).__name__}: {e})", False)
    gc.collect()
    if o:
        stock(a, work, o)
    good = bool(FACTS) and all(FACTS.values())
    (work / "longkeys.json").write_text(json.dumps({"facts": FACTS}, indent=1))
    print("LONG KEYS OK" if good else "LONG KEYS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
