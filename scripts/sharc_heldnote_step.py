"""A held note is not stopped when its track goes quiet, and a finished one still frees its time (2026-12-19, the User's
DN2; dnfw.perc.program.mnm_ages, docs/design/dsp-load/rest-rule.md): the SHARC runner's `heldnote` step, this build's
DSP under Elektron's own AMP envelope and VOL. test/test_perc_rest_rule.py holds the rule in the model.

One run of BLOCKS blocks, each voice slot on its own track, every note struck at block 1 (PLAN):
  held notes turned down, the envelope open: VOL at 0 for 100 blocks (DPRO-WAVE, TB303, a MACHINEDRUM with AMP ON), a
    square on VOL, 75 blocks low and 10 high, twice (PLAITS). Until this rule each rested after 64 quiet blocks;
  finished notes: let go (DPRO-DENS), decayed to SUS 0 with the key held (DPRO-DDRW): they rest, at no cost;
  a short drum with AMP OFF (stock's envelope runs on beside it), held and let go: they rest too;
  the notes that rested are struck again: each sounds.

PASS when every block returns and each slot did what its kind says (checks()). Run by scripts/sharc_waverider_m5.py
(--steps heldnote).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

BLOCKS, AGAIN = 190, 176
DOWN = (10, 110)                                # VOL at 0: 100 blocks, 67 ms
LOWS = ((10, 85), (95, 170))                    # the square's low halves: 75 blocks, 50 ms
OFF_AT = 12                                     # the note-off of the notes let go
REST_BY = 150                                   # a finished note rests by here (measured 2026-12-19: 98 .. 128)
VOL, ATK, HOLD, DEC, SUS, REL, MODE, RSET = 90, 81, 82, 83, 84, 85, 91, 92   # frame slots (stock's AMP page)
# the envelope open and steady, no filter movement: the init sound's AMP page at these
OPEN = {80: 0, ATK: 0, HOLD: 0x7F00, DEC: 0x7F00, SUS: 0x7F00, REL: 0x0400, VOL: 0x7F00, MODE: 0x0100, RSET: 0x0100,
        95: 0, 96: 0, 98: 0}
NO_FILTER = 6                                   # the frame's filter type of no filter
SILENT = 2.0 ** -16                             # -96 dB, the rule's level


@dataclass(frozen=True)
class Voice:
    name: str                                   # a Monomachine-style machine's name, or MD:<machine>
    kind: str                                   # held | over
    words: Callable[[int], dict]                # the AMP page's words at a block
    off: bool = False                           # let go at OFF_AT
    amp_off: bool = False                       # a drum with AMP OFF
    params: tuple | None = None


def _vol(lows) -> Callable[[int], dict]:
    return lambda b: {VOL: 0 if any(lo <= b < hi for lo, hi in lows) else 0x7F00}


def _still(b: int) -> dict:
    return {}


SHORT_XT = (0.5, 0.0, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5)   # EFM-XT, its decay at 0: over in 40 blocks, a tail at -109 dB for good
PLAN = (Voice("DPRO-WAVE", "held", _vol((DOWN,))),
        Voice("TB303", "held", _vol((DOWN,))),
        Voice("PLAITS", "held", _vol(LOWS)),
        Voice("MD:GND-SN", "held", _vol((DOWN,)), params=(1.0,) * 8),
        Voice("DPRO-DENS", "over", _still, off=True),
        Voice("DPRO-DDRW", "over", lambda b: {DEC: 0x0600, SUS: 0}),
        Voice("MD:EFM-XT", "over", _still, amp_off=True, params=SHORT_XT),
        Voice("MD:EFM-XT", "over", _still, off=True, amp_off=True, params=SHORT_XT))


def frames(M, sound, machines):
    from dnfw.mnm import machines as MM
    from dnfw.perc import machines as PM
    own = []
    for v in PLAN:
        if v.name.startswith("MD:"):
            own.append((5, M.perc_words(PM.NAMES.index(v.name[3:]), list(v.params))))
        else:
            k = MM.NAMES.index(v.name)
            own.append((MM.TYPES[k], M.mnm_words(k)))

    def frame(b: int) -> bytes:
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(0xA5A + 2 * s, s)             # the slot map: slot s plays track s
        for s, (v, (typ, words)) in enumerate(zip(PLAN, own)):
            f.header(M.FR.MACHINE, s, typ)
            f.header(M.FR.NOTE, s, 0x3C00)
            f.header(M.FR.FILTER, s, NO_FILTER)
            f.header(M.FR.LEVEL, s, 0x6400)
            for slot, w in {**words, **OPEN, **v.words(b)}.items():
                f.param(s, slot, w)
            if b == 1 or (b == AGAIN and v.kind == "over"):
                f.trigger(s, masks=(34, 38))
            if b == OFF_AT and v.off:
                f.trigger(s, masks=(36, 40))
        return f.to_bytes()
    return frame


def checks(rows: list[dict]) -> dict[str, bool]:
    """ROWS: a block's {"amp", "rest", "env"} lists, one entry a slot of PLAN"""
    from dnfw.perc import program as PP
    out = {}
    for s, v in enumerate(PLAN):
        amp = [r["amp"][s] for r in rows]
        rested = [b for b, r in enumerate(rows) if r["rest"][s] >= PP.MNM_REST_AT]
        who = f"slot {s} {v.name}" + (" AMP OFF" if v.amp_off else "") + (" let go" if v.off else " key held")
        if v.kind == "held":
            lows = LOWS if v.name == "PLAITS" else (DOWN,)
            quiet = all(max(amp[lo + 2:hi]) < SILENT for lo, hi in lows)
            back = all(max(amp[hi + 2:hi + 10]) > 1e-3 for _lo, hi in lows)
            out[f"{who}, turned down {len(lows)} x {lows[0][1] - lows[0][0]} blocks: silent then, never resting, "
                "sounding again"] = quiet and back and not rested
            out[f"{who}: its envelope's level stays open"] = all(r["env"][s] > 0.9 for r in rows[4:])
        else:
            first = rested[0] if rested else None
            out[f"{who}, its note over: sounded, rests by block {REST_BY}, silent until the next note"] = (
                max(amp[2:OFF_AT]) > 1e-3 and first is not None and first <= REST_BY
                and all(rows[b]["rest"][s] >= PP.MNM_REST_AT and amp[b] < SILENT for b in range(first, AGAIN)))
            out[f"{who}: struck again at block {AGAIN}, it sounds"] = max(amp[AGAIN + 1:]) > 1e-3
            out[f"{who}: no cost while it rests"] = first is not None and all(rows[b]["cost"][s] == 0 for b in range(first + 1, AGAIN))
    return out


def step(M, init, sound, machines) -> dict:
    """M: sharc_waverider_m5; INIT: the runner's warm start on this build's DSP"""
    from dnfw.perc import program as PP
    from dnfw.sampler import machines as SM
    from dnfw.waverider import ampsw as AS, dsp
    m2, V = M.m2, M.V
    scratch, n = M.PERC_L.md.mnm.scratch, range(len(PLAN))
    m2.poke(init.state, dsp.SMP_POOL_DDR + AS.pool_off(), AS.MAGIC | sum(1 << s for s, v in enumerate(PLAN) if v.amp_off))
    assert AS.pool_off() == SM.LV_WANT_OFF + 4
    frame, state, rows, halt = frames(M, sound, machines), init, [], None

    def words(r, at, stride=4):
        return [m2.word(r.state, at + stride * s) or 0 for s in n]
    for b in range(BLOCKS):
        cur = {}

        def after_perc(r):
            cur["rest"], cur["cost"] = words(r, scratch + PP.RESTS_OFF), words(r, scratch + PP.MNM_COSTS_OFF)

        def after_vol(r):
            cur["amp"] = [max(abs(x) for x in m2.floats(r.state, m2.word(r.state, V.TRACK_BUFFERS + 4 * s), M.BLOCK)) for s in n]
            cur["env"] = [-V.bits_f32(w) for w in words(r, PP.AMP_LEVEL, PP.AMP_STRIDE)]
        r = M.m4.unpack_call(state, frame(b))
        res = M.fx.run(r, 8_000_000, M.fixups({dsp.SMP_SW: after_perc, AS.SITE_B_RESUME: after_vol}))
        if not (res[0] == "halt" and res[1].pc_sw == M.m4.UNPACK_RETURN) or len(cur) != 4:
            halt = f"block {b}: {res[:2]}"
            break
        rows.append(cur)
        state = r
    out = {"every block returns": halt is None}
    if halt is None:
        out.update(checks(rows))
    rest_from = [next((b for b, r in enumerate(rows) if r["rest"][s] >= PP.MNM_REST_AT), None) for s in n]
    return {"ok": all(out.values()), "checks": out,
            "numbers": {"halt": halt, "rests from": dict(zip((f"{s} {v.name}" for s, v in enumerate(PLAN)), rest_from)),
                        "after AMP and VOL, every 10th block": [[float(f"{x:.2g}") for x in r["amp"]] for r in rows[::10]]}}
