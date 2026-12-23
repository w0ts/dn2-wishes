"""PERC (docs/design/machines/perc.md, docs/design/md-mnm/md.md): the model -- dnfw.perc.program run in Python, the same
program the SHARC runs (the runner holds the DSP to it bit for bit). Since v0.17 its
machines are the Machinedrum's (dnfw.md): test/test_md.py holds each machine to the
Machinedrum's own output; here the whole PERC voice is held to it, at 48 kHz, through the
frame's controls."""

from __future__ import annotations

import math
import struct

import pytest

from dnfw.md import bench as MDB
from dnfw.md import core as MDK
from dnfw.md import machines as MM
from dnfw.perc import live as PL
from dnfw.perc import machines as PM
from dnfw.perc import program as PP


def _catmull(a, b, c, d, f):
    return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


def _resampled(md: list[float], n: int) -> list[float]:
    """The Machinedrum's 44.1 kHz output as the voice reads it: its position is a float32
    (dnfw.md.voice), 35 down to 3 as each block of the stream moves on, so this keeps it
    the same way rather than as an exact count."""
    from dnfw.perc.dsl import f32
    stream = [0.0] * 35 + md + [0.0] * 64
    out, pos, base, step = [], f32(35.0), 0, f32(MDK.STEP)
    while len(out) < n:
        if pos >= 35.0:
            pos, base = f32(pos - 32.0), base + 32
        for _ in range(32):
            i = int(pos)
            j = base + i - 32                  # the stream as B holds it after the move
            out.append(PP.MD_LEVEL * _catmull(*stream[j - 1:j + 3], pos - i))
            pos = f32(pos + step)
    return out[:n]


def _record_value(knob: int, top: int) -> float | None:
    """the 0..1 control on a record of TOP steps that lands on the Machinedrum KNOB, if any"""
    for k in range(top + 1):
        if int(k / top * 127.0 + 0.5) == knob:
            return k / top
    return None


def test_every_machine_is_the_machinedrums():
    assert PM.NAMES == MM.NAMES and PM.N == 34          # v0.24: and the nine P-I machines
    assert set(PM.NAMES) == set(MM.DEFAULTS)


NO_GOLDEN = ("needs the golden vectors (MD_GOLDEN, default test/data/md_golden: upstream's port, "
             "scripts/make_md_golden.py) and the Machinedrum OS file for its tables (MD_OS_BIN); "
             "docs/design/md-mnm/md.md")


@pytest.mark.parametrize("name", PM.NAMES)
def test_the_voice_plays_the_machinedrums_default_hit_at_48k(name):
    """Each machine's 'default' golden case (the MD's own output at its default knobs), read
    through the voice's Catmull-Rom at 0.91875 samples a sample, x the level: the PERC
    voice, from the frame's records, gives the same."""
    if not MDB.golden_available():
        pytest.skip(NO_GOLDEN)
    case = MDB.golden(name)["cases"][0]
    assert case["name"] == "default"
    inputs, start = case["events"][0][1], 0
    if getattr(MM.MACHINES[MM.NAMES.index(name)], "INIT_FIRST", False):
        # v0.24: its first note after the machine is chosen is silent on the MD; the voice
        # runs its init first, so that note is the MD's second (golden 'second_hit')
        case = next(c for c in MDB.golden(name)["cases"] if c["name"] == "second_hit")
        start, inputs = case["events"][1][0], case["events"][1][1]
    params = []
    for (_rid, _slot, _lo, top), x in zip(PM.PARAMS, inputs):
        v = _record_value(x >> 7, top)
        if v is None:
            pytest.skip(f"knob {x >> 7} is not on a {top}-step record")
        params.append(v)
    h = PL.Harness()
    h.set_controls(PM.NAMES.index(name), params)
    ours = []
    for b in range(case["nblocks"] - start - 4):
        ours += h.block(60.0, b == 0)
    if _init_writes_host(name) and start == 0:
        # v0.42: the voice runs the host again after a new machine's init (dnfw.md.voice), so
        # a note plays its knobs: the Machinedrum with its machine chosen before the note,
        # where its golden 'default' (chosen at the note) has init's words (P-I's DEC at 127;
        # no golden case has another). Held instead: the words the first note's trig plays
        # from are those a later note's trig plays from (the machine's own host as a note,
        # held to every golden case by test_md.py), and the first note at the Machinedrum's
        # rate matches a later one from silence where the machine has no noise (PI-BD)
        first, later, s_first, s_later = _first_and_later(name, params)
        assert first == later
        if name in ("PI-BD",):
            r = MDB.compare(s_first, s_later)
            assert r["snr_db"] > 60, r
        return
    want = _resampled(MDB.unpack(case["out"])[32 * start:], len(ours))
    r = MDB.compare(ours, want)
    if MDB.float_filters(name) and not (r["snr_db"] > 60 or r["rms_err"] < 2 ** -20):
        # v0.51: TRX's filters in float (dnfw.md.bench.likeness): held by level and spectrum
        lk = MDB.likeness(ours, want, 48000.0)
        assert lk["ok"], (r, lk)
        return
    assert r["snr_db"] > 60 or r["rms_err"] < 2 ** -20, r


# v0.42: the machines whose init overwrites a host word (W2, DEC: pi_rc.py, pi_sd.py, pi_bd.py)
INIT_WRITES_HOST = ("PI-BD", "PI-SD", "PI-RS", "PI-RC", "PI-CC", "PI-HH")


def _init_writes_host(name):
    return name in INIT_WRITES_HOST


def _first_and_later(name, params):
    """-> the host words at the first note's trig and at a later note's (after 3,000
    blocks), and the machine's own 44.1 kHz output for 50 blocks after each"""
    M = MM.MACHINES[MM.NAMES.index(name)]
    trig0, render0 = M.trig, M.render
    seen, rendered = [], []

    def trig(p, L):
        seen.append([p.mem.get(p.i[3] - 4 * PP.I3_BIAS + 4 * k) for k in range(MDK.NW)])
        return trig0(p, L)

    def render(p, L):
        x = render0(p, L)
        rendered.append([struct.unpack("<f", struct.pack("<I", p.mem.get(p.i[3] - 4 * PP.I3_BIAS + 4 * (MDK.OUT0 + j))))[0]
                         for j in range(32)])
        return x
    M.trig, M.render = trig, render
    try:
        h = PL.Harness()
        h.set_controls(PM.NAMES.index(name), params)
        for b in range(60):
            h.block(60.0, b == 0)
        s_first = sum(rendered[:50], [])
        for _ in range(3000):
            h.block(60.0, False)
        rendered.clear()
        for b in range(60):
            h.block(60.0, b == 0)
        s_later = sum(rendered[:50], [])
    finally:
        M.trig, M.render = trig0, render0
    return seen[0], seen[1], s_first, s_later


def test_the_model_is_finite_and_silent_without_a_note():
    h = PL.Harness()
    h.set_controls(0, PL.defaults(PM.NAMES[0]))
    assert all(x == 0.0 for _ in range(4) for x in h.block(60.0, False))


def test_two_slots_keep_their_own_state():
    a, b = PL.Harness(0), PL.Harness(5)
    a.set_controls(PM.NAMES.index("TRX-SD"), PL.defaults("TRX-SD"))
    b.set_controls(PM.NAMES.index("TRX-BD"), PL.defaults("TRX-BD"))
    b.mem = a.mem                              # one memory, two slots
    xa, xb = [], []
    for k in range(4):
        xa += a.block(60.0, k == 0)
        xb += b.block(60.0, k == 0)
    ref = PL.Harness(0)
    ref.set_controls(PM.NAMES.index("TRX-SD"), PL.defaults("TRX-SD"))
    alone = []
    for k in range(4):
        alone += ref.block(60.0, k == 0)
    assert xa == alone and xa != xb and all(math.isfinite(v) for v in xa + xb)


def test_the_program_assembles_from_the_model():
    from dnfw.waverider import dsp
    text = PP.program(PL.layout(), dsp.SMP_SW)
    lines = [ln for ln in text.splitlines() if ln.startswith("      ") and not ln.strip().startswith("//")]
    assert 5000 < len(lines) < 42000          # (v0.29: the voice order and resting took it past 30,000; 2026-11-11: 38,821 with SID, the DPRO machines and VO-6 back, + ANALOG 2's glide; the L2 span is the real bound, test_waverider_dsp)
    assert f"JUMP {dsp.SMP_SW:#x};" in text


def _ravel_fx(x, q, fs=48000.0):
    """rv_perc.c perc_render's track effects in float64 with libm's tan and sin"""
    e = [v * 127 for v in q]
    amd, amf, eqf = q[0], 0.1 * 2 ** (e[1] * 14.5 / 127), 40 * 2 ** (e[2] * 8.9 / 127)
    eqg = (q[3] - 0.5) * 36
    flo = 0 if e[4] < 0.5 else 20 * 2 ** (e[4] * 10 / 127)
    fhi = 0 if e[5] > 126.5 else 20 * 2 ** (min(max(e[4] + e[5], 0), 127) * 10 / 127)
    fq = 0.5 + e[6] ** 2 * 12 / 16129

    def mk(hz, qq):
        hz = min(max(hz, 10), fs / 2 * 0.9)
        g, k = math.tan(math.pi * hz / fs), 1 / max(qq, 0.05)
        a1 = 1 / (1 + g * (g + k))
        return {"k": k, "a1": a1, "a2": g * a1, "a3": g * g * a1, "ic1": 0.0, "ic2": 0.0}

    def tick(f, v):
        v3 = v - f["ic2"]
        v1 = f["a1"] * f["ic1"] + f["a2"] * v3
        v2 = f["ic2"] + f["a2"] * f["ic1"] + f["a3"] * v3
        f["ic1"], f["ic2"] = 2 * v1 - f["ic1"], 2 * v2 - f["ic2"]
        return v2, v1, v - f["k"] * v1 - v2
    eq, hp, lp = mk(eqf, 1.2), mk(flo, fq) if flo else None, mk(fhi, fq) if fhi else None
    ph, out = 0.0, []
    for y in x:
        if amd > 0:
            ph += amf / fs
            ph -= math.floor(ph)
            y *= 1 - amd * (0.5 - 0.5 * math.sin(2 * math.pi * ph))
        if abs(eqg) > 0.2:
            y += tick(eq, y)[1] * eq["k"] * (2 ** (eqg * 0.1661) - 1)
        if hp:
            y = tick(hp, y)[2]
        if lp:
            y = tick(lp, y)[0]
        out.append(y)
    return out


@pytest.mark.parametrize("name,fx", [("TRX-SD", (0.8, 0.6, 0.5, 0.9, 0.3, 0.4, 0.7)),
                                     ("EFM-HH", (0.0, 0.5, 0.7, 0.1, 0.0, 0.5, 0.2)),
                                     ("TRX-BD", (0.5, 0.9, 0.5, 0.5, 0.0, 1.0, 0.0)),
                                     ("GND-NS", (0.0, 0.5, 0.5, 0.5, 0.6, 1.0, 0.9))])
# (v0.17: the voices are the Machinedrum's; the effects are still Ravel's, after the voice)
def test_the_track_effects_follow_ravels(name, fx):
    """v0.12: AMD AMF EQF EQG FLTF FLTW FLTQ, as rv_perc.c applies them to a voice"""
    k = PM.NAMES.index(name)
    off = PL.Harness().render(k, PL.defaults(name), 0.05)
    on = PL.Harness().render(k, PL.defaults(name), 0.05, fx=fx)
    ref = _ravel_fx(off, fx)
    peak = max(map(abs, ref))
    assert on != off
    assert max(abs(a - b) for a, b in zip(on, ref)) < 0.08 * peak


def test_the_effects_are_off_at_the_records_defaults():
    k = PM.NAMES.index("TRX-SD")
    assert PL.Harness().render(k, PL.defaults("TRX-SD"), 0.01, fx=PL.FX_OFF) == \
        PL.Harness().render(k, PL.defaults("TRX-SD"), 0.01)


def test_v026_the_monomachine_costs_cover_what_each_voice_takes():
    """each Monomachine machine's MNM_COST is at least the instructions its voice takes in a
    DN2 block (the model's steps), at its defaults, every knob up, every knob down and a few
    random settings, over notes an octave apart"""
    import random
    from dnfw.md import core as MDK
    from dnfw.mnm import dpro, machines as MM
    from dnfw.mnm import rom as MROM
    if not MROM.available():
        pytest.skip("needs the owner's Monomachine OS")
    rnd = random.Random(1)
    for k, name in enumerate(MM.NAMES):     # each voice (2026-11-11: MONOMACHINE's engines by ENGN)
        worst = 0
        for knobs in [list(MM.DEFAULTS[name]), [127] * 8, [0] * 8] + [[rnd.randrange(128) for _ in range(8)]
                                                                     for _ in range(3)]:
            h = PL.Harness()
            h.words.update(dpro.bench_words(h.L.md.mnm))
            h.words[h.L.md.C["fill"]] = MDK.Z_N
            h.set_mnm_voice(k, knobs)
            for b in range(6):
                h.steps = 0
                h.block(note=60 + 12 * (b % 3), trig=b == 0)
                worst = max(worst, h.steps)
        assert worst <= PP.MNM_COST[name], (name, worst)
    assert PP.MNM_BUDGET >= max(PP.MNM_COST[n] for n in MM.NAMES)    # any one of them alone plays


def _f0(x, rate):
    """the fundamental by autocorrelation: the best lag past the first dip"""
    import numpy as np
    x = np.asarray(x, dtype=float)
    x = x - x.mean()
    ac = np.correlate(x, x, "full")[len(x) - 1:]
    lo = int(rate / 2000)
    dip = lo + int(np.argmax(ac[lo:] < 0)) if (ac[lo:] < 0).any() else lo
    lag = dip + int(np.argmax(ac[dip:len(x) // 2]))
    return rate / lag


def test_v026_the_monomachine_machines_play_the_dn2s_note():
    """on PERC's program (the model the runner holds the DSP to): each Monomachine machine
    at note 60 near 261.6 Hz (DPRO-WAVE: an octave up, machines.TRANSPOSE) and note 72 an
    octave over it, within 3 %"""
    from dnfw.md import core as MDK
    from dnfw.mnm import dpro, machines as MNM
    from dnfw.engines.plaits import plaits as PLT
    from dnfw.engines.analog2 import analog2 as A2
    from dnfw.engines.drone import drone as DR
    from dnfw.engines.juno import juno as J
    from dnfw.mnm import rom as MROM
    if not MROM.available():
        pytest.skip("needs the owner's Monomachine OS")
    # plain settings: SID's TRI, WAVE's first wave, DDRW one wave, DENS one oscillator, VO-6's
    # vowel with no consonant; TUNE 64
    knobs = {"SID 6581": (64, 0, 0, 0, 0, 0, 64, 64), "DPRO-WAVE": (0, 0, 0, 0, 0, 0, 0, 64),
             "DPRO-DDRW": (0, 0, 0, 0, 0, 0, 0, 64), "DPRO-DENS": (63, 63, 63, 0, 0, 0, 0, 64),
             "VO-6": (64, 64, 127, 0, 0, 0, 0, 64),
             # FUSE, no metal, no sweep: the carrier alone; TUNE (G) 64, MODL (H) 0 -- since 2026-11-11 the knobs are
             # DCAY COLR METL FBK SWEP CRSH TUNE MODL (the old order here played SHRD at TUNE -24: 247 Hz for C4)
             "SOPHIE": (127, 0, 0, 0, 64, 0, 64, 0),
             "PLAITS": (64, 0, 64, 0, 0, 64, 64, PLT.knob_of(PLT.MODELS.index("WS"))),   # WS, linear shape, the
                                                        # least fold; FINE (2026-11-09) at its centre: 0 is -64 cents;
                                                        # TUNE G, MODL H (2026-11-11: plaits.MODL_K)
             "TB303": (127, 0, 0, 64, 0, 0, 0, 64),    # the filter open, no resonance or env mod: the saw
             # 2026-11-14 (the 1.12 gate: three engines had no case, so the loop stopped at DRONE's KeyError and
             # never measured them): their own defaults, DRONE's drift, beat and detune 0 (one clear pitch)
             "DRONE": (0, 12, 0, 18, 0, 76, 0, 0), "ANALOG2": A2.DEFAULTS, "JUNO": J.DEFAULTS,
             # v0.59 FM+ (upstream): the carrier alone (every operator's level 0)
             "FM+STAT": (0, 64, 0, 0, 0, 0, 64, 64), "FM+PAR": (0, 0, 0, 0, 0, 0, 64, 64),
             "FM+DYN": (0, 64, 0, 64, 0, 0, 0, 64),
             # 2026-11-20: DRUM's KICK held, no sweep, click or drive; TUNE +29 st (knob 112): 50 x 2^(29/12) = 266.9 Hz
             # for C4 (a kick is tuned about 50 Hz; +2 % here), TYPE KICK
             "DRUM": (112, 127, 0, 0, 0, 0, 0, 12)}
    # and their page 2 at its start (0..127): DRONE's OCT 0 (q2 0.5: the note itself, dnfw.engines.drone.drone._target),
    # ANALOG2's SEMI 0, JUNO's RNGE 8'
    knobs2 = {"DRONE": tuple(round(127 * q) for q in DR.DEFAULTS2) + (0,), "ANALOG2": A2.DEFAULTS2,
              "JUNO": J.DEFAULTS2 + (0,),
              "DRUM": (0, 127, 0, 64, 0, 64)}         # DRUM: SHAP 0, HOLD 127 (250 ms), SIGH 0, NOIS 0
    for k, name in enumerate(MNM.NAMES):    # each voice (2026-11-11: MONOMACHINE's engines by ENGN)
        f = []
        for note in (60, 72):
            h = PL.Harness()
            h.words.update(dpro.bench_words(h.L.md.mnm))
            h.words[h.L.md.C["fill"]] = MDK.Z_N
            for j, v in enumerate(A2.table_words()):      # the coordinator loads the A2 filters' mix tables
                h.words[A2.tables_at() + 4 * j] = PL.bits(v)
            h.set_mnm_voice(k, knobs[name])
            for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, knobs2.get(name, ())):
                h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
            out = []
            for b in range(48):
                out += h.block(note=float(note), trig=b == 0)
            f.append(_f0(out[32 * 16:], PM.RATE))
        want = 50.0 * 2.0 ** (29.0 / 12.0) if name == "DRUM" else 261.63   # DRUM: its kick's own C4 (TUNE +29)
        assert abs(f[0] / want - 1) < 0.03, (name, f)
        assert abs(f[1] / f[0] / 2 - 1) < 0.03, (name, f)


def _peak(xs):
    return max(abs(v) for v in xs)


def test_only_a_p_i_machine_touches_the_p_i_lines_and_it_starts_them_from_zeros():
    """2026-12-18 (the DSP room, option 3): the lines are MACHINEDRUM's lamp's area, another lamp's memory while it is
    not loaded: a voice on any other machine neither clears nor writes them (its reset, a machine change, a track change);
    a P-I machine clears its slot's as it starts, whatever lay there"""
    t = 3
    h = PL.Harness(t)
    L = h.L.md
    delay = L.delay + L.delay_stride * t
    other = [0x7FC00000 | (j * 7919 & 0xFFFF) for j in range(L.delay_words)]     # (NaNs, each its own)
    for j, w in enumerate(other):
        h.mem.put(delay + 4 * j, w)
    fx = (0.0, 0.5, 0.5, 0.5, 0.5, 0.5, 0.3)
    for name in ("TRX-SD", "TRX-CP", "EFM-BD"):
        h.set_controls(PM.NAMES.index(name), PL.defaults(name), fx)
        out = []
        for b in range(4):
            out += h.block(60.0, b == 0)
        assert _peak(out) > 0.01
        assert all(h.mem.get(delay + 4 * j) == w for j, w in enumerate(other)), name
    for name in ("PI-BD", "PI-RS"):
        h.set_controls(PM.NAMES.index(name), PL.defaults(name), fx)
        out = []
        for b in range(6):
            out += h.block(60.0, b == 0)
        assert _peak(out) > 0.01 and all(math.isfinite(v) for v in out), name
        assert all((h.mem.get(delay + 4 * j) or 0) >> 23 & 0xFF != 0xFF for j in range(L.delay_words)), name


@pytest.mark.parametrize("name,where", [("PI-BD", "delay"), ("PI-RS", "delay"), ("TRX-SD", "state")])
def test_v034_the_output_guard_really_wipes_a_poisoned_voice(name, where):
    """v0.34 (the owner's O13: P-I machines silent on the same voices every time). A NaN in
    a voice's memory mid-note: the block it taints is wiped, the guard's record names the
    slot, the machine and where the poison was (its delay lines, or not there), the voice's
    state is all zeros (v0.33's wipe stored its loop counter: 32, 31 .. 1, so the voice
    never reset and stayed silent), and the NEXT note sounds."""
    from dnfw.perc import guard as G
    from dnfw.md import core as MDK
    t = 3
    h = PL.Harness(t)
    k = PM.NAMES.index(name)
    fx = (0.0, 0.5, 0.5, 0.5, 0.5, 0.5, 0.3)      # the track's filter on, so its state is read
    h.set_controls(k, PL.defaults(name), fx)
    first = []
    for b in range(6):
        first += h.block(60.0, b == 0)
    assert _peak(first) > 0.01 and all(math.isfinite(v) for v in first)
    # the poison: a NaN in its delay lines (slot t's: delay + its stride x t), or in the voice's
    # own state words (the effects', zeroed by the wipe)
    L = h.L.md
    delay = L.delay + L.delay_stride * t
    state = h.L.state + 128 * t
    if where == "delay":
        at, idx = delay + 4 * 7, 7 | G.WHERE_DELAY
    else:
        at, idx = None, G.WHERE_NONE
        for j in range(20, 31):                # the filters' state words
            h.mem.put(state + 4 * j, 0x7FC00000)
    if at is not None:
        h.mem.put(at, 0x7FC00000)
    for b in range(40):                        # the delay's read point reaches the word
        tainted = h.block(60.0, False)
        if h.mem.get(G.BLOWN_COUNT):
            break
    assert h.mem.get(G.BLOWN_COUNT) == 1, "the guard fired once"
    assert all(v == 0.0 for v in tainted), "the tainted block is silent"
    assert h.mem.get(G.BLOWN_INFO) & 0xFF == t and h.mem.get(G.BLOWN_INFO) >> 8 == k
    assert h.mem.get(G.BLOWN_MASK) == 1 << t
    assert h.mem.get(G.BLOWN_WHERE) == idx
    if where == "delay":
        assert h.mem.get(G.BLOWN_WORD) == 0x7FC00000
    assert all(h.mem.get(state + 4 * j) == 0 for j in range(32)), "the voice's state is zeros"
    # the next block resets it (its words cleared), and a new note sounds, its delay lines cleared as it starts (since
    # 2026-12-18 there: dnfw.md.voice.clear_lines; the lines are another lamp's memory while MACHINEDRUM's is not loaded)
    h.block(60.0, False)
    again = []
    for b in range(6):
        again += h.block(60.0, b == 0)
    assert _peak(again) > 0.01 and all(math.isfinite(v) for v in again)
    if name.startswith("PI-"):
        assert all((h.mem.get(delay + 4 * j) or 0) >> 23 & 0xFF != 0xFF for j in range(L.delay_words)), "the NaN is gone"
    assert h.mem.get(G.BLOWN_COUNT) == 1, "no second wipe: the voice is clean"


def _switch(seq, y, nb=24):
    h = PL.Harness(0)
    for name, ring, note in seq:
        h.set_controls(PM.NAMES.index(name), PL.defaults(name))
        for b in range(ring):
            h.block(60.0, note and b == 0)
    h.set_controls(PM.NAMES.index(y), PL.defaults(y))
    out = []
    for b in range(nb):
        out += h.block(60.0, b == 0)
    return out


@pytest.mark.parametrize("y", ["TRX-CP", "PI-HH", "PI-BD", "EFM-CY"])
def test_v042_a_voice_changing_machine_plays_as_a_fresh_one(y):
    """v0.42 (the owner: a hi-hat played a rimshot-like note, then loud spikes, with PI-BD and
    TRX-CP on other tracks): the voices go round the tracks, and a voice that rang another
    machine handed this one's note must play exactly what a voice that played nothing does
    (v0.41: a ringing PI-RS's voice handed a TRX-CP note peaked at 1.40, fresh 0.41)"""
    for ring in (3, 17):
        fresh = _switch([("TRX-BD", ring, False)], y)
        for x in ("PI-BD", "PI-RS", "PI-SD", "PI-HH", "TRX-BD", "TRX-CP", "EFM-CY", "PI-ML"):
            if x != y:
                assert _switch([(x, ring, True)], y) == fresh, (x, y, ring)


def _vo6_blocks(plan, rest=False):
    """2026-11-15: VO-6 (CONS 72: a consonant whose trig reads the AMP level) on slot 0, with mnm_ages run before each
    block as the program runs it. PLAN: per block, a note or not; REST: from block 12 until the next note the chain's
    buffer is silent (the DN2's AMP has faded the voice out), so the voice comes to rest. -> per-block peaks."""
    from dnfw.mnm import dpro, machines as MNM
    from dnfw.perc.dsl import Prog
    h = PL.Harness()
    h.words.update(dpro.bench_words(h.L.md.mnm))
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    h.set_mnm_voice(MNM.NAMES.index("VO-6"), (64, 64, 96, 0, 72, 64, 64, 64))
    peaks, silent = [], False
    for b, note in enumerate(plan):
        silent = rest and (silent or b == 12) and not note
        if silent:
            for k in range(32):
                h.mem.put(PL.BUF + 4 * k, PL.bits(0.0))
        h.mem.put(PP.TRIG_WORD, (1 << 16) if note else 0)
        h.mem.put(PP.BUFFERS, PL.BUF)
        p = Prog("run", mem=h.mem)
        p.spill = h.L.md.C["ash"]
        PP.mnm_ages(p, h.L)
        peaks.append(_peak(h.block(60.0, note)))
    return peaks


def test_vo6_retrig_waits_while_sounding_and_starts_at_once_after_a_rest(monkeypatch):
    """2026-11-15 (the User: VO-6 retriggers as the Monomachine; main: B): a note on a sounding VO-6 voice finds its
    AMP level full, so CONS 72's set-up fades it (y35 down by 0xEDC6 a Monomachine block) and then waits y37 = 136
    blocks: measured, a fade over 72 of these blocks (48 ms), silence to the 147th, then the vowel. A note after the
    voice came to rest (its sound died away after the DN2's AMP) finds the level 0 and starts at once; without
    REST_CLEAR it would wait as on a sounding voice"""
    from dnfw.mnm import rom as MROM
    from dnfw.mnm import vo6
    if not MROM.available():
        pytest.skip("needs the owner's Monomachine OS")
    n = PP.MNM_QUIET_BLOCKS + 40
    plan = [b in (0, n) for b in range(n + 156)]
    on = max(_vo6_blocks([b == 0 for b in range(8)])[2:8])
    assert on > 1e-3
    sounding = _vo6_blocks(plan)
    assert max(sounding[n - 8:n]) > 0.1 * on, "the voice still sounds before the retrig"
    assert max(sounding[n:n + 8]) > 0.1 * on, "the fade starts from the sound"
    assert max(sounding[n + 80:n + 144]) < 1e-3 * on, "then the wait: silent"
    assert max(sounding[n + 148:n + 156]) > 0.1 * on, "then the vowel again"
    rested = _vo6_blocks(plan, rest=True)
    assert all(x == 0.0 for x in rested[12 + PP.MNM_QUIET_BLOCKS + 1:n]), "the voice rests"
    assert max(rested[n:n + 4]) > 0.1 * on, "after a rest: at once"
    assert max(rested[n + 80:n + 144]) > 0.1 * on, "and no wait"
    monkeypatch.delattr(vo6, "REST_CLEAR")
    kept = _vo6_blocks(plan, rest=True)
    assert max(kept[n + 80:n + 144]) < 1e-3 * on, "the control: without the clear, the level found full waits"


def test_v106_every_machine_has_its_worst_block():
    # audit F27, F29: the guard's worst-block table covers every PERC TYPE knob value and every Monomachine type,
    # each at its machine's own figure, and every other index is FLOOR (as a machine with no known cost was before).
    # Wishes: our own Monomachine-style machines have no audit figure and keep FLOOR; the table's last word (where a
    # type past it is clamped: ours from OURS_RANGE) stays FLOOR; GRECS lies where guard.RECS_OFF points
    from dnfw.mnm import machines as MM
    from dnfw.perc import costs as C
    from dnfw.perc import guard as G
    from dnfw.perc import machines as PM
    from dnfw.perc import program as PP
    t = C.table()
    assert len(t) == C.WORDS and C.UNKNOWN == G.FLOOR
    assert set(C.HEAVIEST) <= set(PM.NAMES) | set(MM.NAMES) and set(PM.NAMES) <= set(C.HEAVIEST)
    assert all(C.MNM_BASE + typ >= C.WORDS - 1 for typ in PP.MNM_TYPES if typ >= PP.OURS_RANGE[0])   # ours: FLOOR
    # audit trial D (F32): each word also carries LINES when the machine keeps delay lines (P-I, VO-6) or is unknown
    for knob in range(128):
        name = PM.NAMES[min((knob * len(PM.NAMES)) >> 7, len(PM.NAMES) - 1)]
        assert t[knob] == C.HEAVIEST[name] | C.lines(name)
    theirs = {typ: k for typ, k in PP.MNM_TYPES.items() if MM.NAMES[k] in C.HEAVIEST}
    # (ours: one MONOMACHINE type carries SID, the DIGIPROs and VO-6 by its ENGN, so the type holds its first engine's
    # figure, SID's, and LINES for VO-6; a Monomachine-style slot never reads the figure: PLAITS' bound path,
    # perc.guard.around; the flag is read only for a machine a PERC slot starts, guard.change_cost)
    assert theirs and {MM.NAMES[k] for k in theirs.values()} <= set(C.HEAVIEST) - set(PM.NAMES)
    lined = {typ for n, typ in zip(MM.NAMES, MM.TYPES) if C.lines(n)}
    for typ, k in theirs.items():
        assert t[C.MNM_BASE + typ] == C.HEAVIEST[MM.NAMES[k]] | C.lines(MM.NAMES[k]) | (C.LINES if typ in lined else 0)
    assert any(t[i] & C.LINES for i in range(128)) and not all(t[i] & C.LINES for i in range(128))
    assert all(C.HEAVIEST[n] < C.LINES for n in C.HEAVIEST)
    known = set(range(128)) | {C.MNM_BASE + typ for typ in theirs}
    assert all(t[i] == C.UNKNOWN | C.LINES for i in range(C.WORDS) if i not in known)
    assert C.MNM_BASE + max(theirs) < C.WORDS - 1 and t[C.WORDS - 1] == C.UNKNOWN | C.LINES
    assert PP.GKEYS_OFF + G.RECS_OFF == PP.GRECS_OFF


def test_the_guard_charges_a_change_by_the_machine_it_starts():
    """2026-12-18 (the DSP room's option 3): a voice clears its delay lines when it starts a P-I machine, not when it
    leaves one, so that block is expected at the full reset and a change to any other machine at CHANGE_COST"""
    from dnfw.perc import costs as C
    from dnfw.perc import guard as G
    from dnfw.perc import machines as PM
    from dnfw.perc import program as PP
    from dnfw.perc.dsl import Mem, Prog
    from dnfw.waverider import dsp
    key, mem = 0x2000, Mem()
    for k, w in enumerate(C.table()):
        mem.put(dsp.WORST_DDR + 4 * k, w)
    n = len(PM.NAMES)
    for name, want in (("PI-BD", G.RESET_COST), ("PI-HH", G.RESET_COST), ("TRX-BD", G.CHANGE_COST), ("EFM-CY", G.CHANGE_COST)):
        knob = next(x for x in range(128) if PM.NAMES[min((x * n) >> 7, n - 1)] == name)
        mem.put(key, PP.MACHINE_TYPE << 8 | knob)
        p = Prog("run", mem=mem)
        G.change_cost(p, 11, key, 5)
        p.st(0x3000, 11)
        assert mem.get(0x3000) == want, name


def _rest_run(fx, blocks_on=40, blocks_rest=400):
    """TRX-SD struck, its effects FX ringing; after BLOCKS_ON the slot is made to rest (its rests
    count forced to MNM_REST_AT, as mnm_ages leaves it), so the voice's block is silenced and
    only the effects' tails remain. -> (samples, steps of each resting block)"""
    h = PL.Harness()
    k = PM.NAMES.index("TRX-SD")
    h.set_controls(k, PL.defaults("TRX-SD"), fx)
    out, steps = [], []
    rests = h.L.md.mnm.scratch + PP.RESTS_OFF + 4 * h.t
    for b in range(blocks_on + blocks_rest):
        if b >= blocks_on:
            h.mem.put(rests, PP.MNM_REST_AT)
        s0 = h.steps
        out += h.block(60.0, b == 0)
        if b >= blocks_on:
            steps.append(h.steps - s0)
    return out, steps


RINGING = (0.0, 0.5, 0.5, 0.9, 0.3, 0.4, 0.95)      # AM off; EQ boosted, band filter on, high Q


def test_v107_am_on_never_skips():
    """AM's phase moves every block it runs, so with AM on a resting voice keeps its effects running."""
    fx = (0.6, 0.5, 0.5, 0.5, 0.0, 1.0, 0.0)
    _, steps = _rest_run(fx, blocks_rest=200)
    assert min(steps) > steps[-1] - 50                 # no drop: never skipped


def test_v107_the_fast_rest_is_the_full_block_bit_for_bit(monkeypatch):
    """v1.07: a resting, unstruck PERC voice with its tails ended takes the fast rest (a block of zeros,
    no other work). Its samples are those of the full block, bit for bit, with its effects off and with
    them ringing down; and it costs a fraction of the full block."""
    runs = {}
    for fx in (None, (0.0, 0.5, 0.5, 0.9, 0.3, 0.4, 0.3)):
        runs[fx, "fast"] = _rest_run(fx, blocks_rest=800)
    real = PP.rest_fast

    def never(p, L):
        real(p, L)
        p.iconst(0, 0)
        p.st(L.C["tmp"], 0)
    monkeypatch.setattr(PP, "rest_fast", never)
    for fx in (None, (0.0, 0.5, 0.5, 0.9, 0.3, 0.4, 0.3)):
        full, steps_full = _rest_run(fx, blocks_rest=800)
        fast, steps_fast = runs[fx, "fast"]
        assert max(abs(a - b) for a, b in zip(fast, full)) < 2.0 ** -100
        if fx is None:
            assert fast == full
        assert steps_fast[-1] * 3 < steps_full[-1]


def test_v107_the_fast_rest_test_sees_a_cut_tail(monkeypatch):
    """the control: a fast rest that ignored the effects' tails (any resting voice) would cut them;
    the comparison above sees it."""
    fx = (0.0, 0.5, 0.5, 0.9, 0.3, 0.4, 0.3)
    full, _ = _rest_run(fx, blocks_rest=40)
    monkeypatch.setattr(PP, "TAIL_EXP", 255)           # every tail counts as ended
    cut, _ = _rest_run(fx, blocks_rest=40)
    assert max(abs(a - b) for a, b in zip(cut, full)) > 1e-3
