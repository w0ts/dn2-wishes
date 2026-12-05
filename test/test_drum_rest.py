"""2026-12-04 (drum-idle; docs/design/ui/live-select.md "A machine change with no note"): with AMP OFF a drum voice
leaves the chain as its machine made it, so after its own decay it must fall silent by itself. The model (the program
the SHARC runs bit for bit): each DRUM type at its start with DCAY 0 (to keep it short: KICK's start rests after about
1.3 s, measured, exactly 0 from then on) and SOPHIE at its defaults, hit once, render until their voice
rests (no render for REST_SEEN blocks: md.voice's rest after its sound died away) and from then on every output sample
of the slot is under -120 dB. The machine change with no note (perc.program.type_moved) is checked in the SHARC
runner (scripts/sharc_ampsw_step.py, R4)."""

from __future__ import annotations

import pytest

from dnfw.engines.drum import drum as DR
from dnfw.mnm import machines as MM
from dnfw.perc import live as PL
from dnfw.perc import machines as PM

MAX_BLOCKS = 2800                              # 2 s of the model's blocks (32 samples at 44.1 kHz); RIDE rests at 1997
REST_SEEN = 16                                 # blocks with no render: the voice rests
QUIET = 2.0 ** -20                             # -120 dB


def _rest_block(h: PL.Harness, M) -> tuple[int | None, float, list[float]]:
    """hit at block 0, then blocks until the voice has rested REST_SEEN blocks -> (the first block with no render,
    the peak before it, the peaks after it)"""
    render0, renders = M.render, []

    def render(p, L):
        renders.append(blk[0])
        return render0(p, L)
    blk = [0]
    M.render = render
    peaks, rest = [], None
    try:
        for b in range(MAX_BLOCKS):
            blk[0] = b
            peaks.append(max(abs(x) for x in h.block(60.0, b == 0)))
            if renders and renders[-1] < b:
                rest = renders[-1] + 1 if rest is None else rest
                if b - rest >= REST_SEEN:
                    break
            else:
                rest = None
    finally:
        M.render = render0
    if rest is None:
        return None, max(peaks), []
    return rest, max(peaks[:rest]), peaks[rest:]


@pytest.mark.parametrize("t", range(DR.N_TYPES), ids=DR.TYPES)
def test_drum_type_rests_after_its_decay(t):
    P = DR.PLACES[t]
    M = MM.MACHINES[MM.NAMES.index("DRUM")]
    h = PL.Harness()
    knobs = list(P.DEFAULTS)
    knobs[P.PNAMES.index("DCAY")] = 0
    h.set_mnm(MM.TYPES[MM.NAMES.index("DRUM")], knobs)
    for j, x in enumerate(P.DEFAULTS2):
        _rid, slot, lo, top = PM.FX_PARAMS[j] if j < 7 else PM.TYPE_REC + (0, 127)    # (test_drum._rec2)
        h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
    rest, peak, after = _rest_block(h, M)
    print(f"{DR.TYPES[t]}: rests at block {rest} ({(rest or 0) * 32 / 44100:.2f} s), peak {peak:.3f}")
    assert rest is not None, f"{DR.TYPES[t]} never rests in {MAX_BLOCKS} blocks"
    assert peak > 0.01, "the hit sounds"
    assert len(after) > REST_SEEN and max(after) < QUIET, (len(after), max(after or [0.0]))


def test_sophie_rests_after_its_decay():
    k = MM.NAMES.index("SOPHIE")
    M = MM.MACHINES[k]
    h = PL.Harness()
    h.set_mnm_voice(k, MM.DEFAULTS["SOPHIE"])
    rest, peak, after = _rest_block(h, M)
    print(f"SOPHIE: rests at block {rest}, peak {peak:.3f}")
    assert rest is not None and peak > 0.01
    assert len(after) > REST_SEEN and max(after) < QUIET, (len(after), max(after or [0.0]))
