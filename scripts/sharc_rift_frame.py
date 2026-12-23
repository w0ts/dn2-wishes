"""The whole frame with RIFT's machines, and with our own as the control (2026-12-19; called by sharc_rift_step.py, part
`rift-frame`). The guard cases hold our voices' end; whether the DN2 can crackle is decided by the frame's: the voices, the
track chain, the inserts, the send FX and the output stage.

16 voices struck in block STRUCK with the machine's defaults; from block TURNED on every knob stands at its heaviest. Beside
them the heaviest inserts (TAPE and the chorus on every track, FDN8 and XDLY on the buses) and every track's three sends up,
with sound in them. The clock is sharc_insdl_step's: every read of EMUCLK in our code gets instructions + 0.9 x (4 L2 + 10
DDR), and idle_load's AFTER moves by the block's own busy stretch, so the guard measures the stock's tail (TAIL), sets its
limit and lets each insert in as on the unit. A frame is FRAME cycles; the check is that no block is longer.

The TOGETHER cases strike the voices in the block their inserts start in. There every machine passed the frame until 2026-12-19
(1.013 to 1.054, one block, our own machines too): 16 TAPEs cleared 16 rings before the guard refused them. A ring is cleared
only in a block its insert runs in now (dnfw.inserts.program one), so these are held to the frame as every other case is."""
from __future__ import annotations

import random

FRAME, MEM_SCALE = 666_667, 0.9
STRUCK, TURNED, BLOCKS = 3, 8, 16          # (the inserts are set in block 0: their start is over)
INS_PARTS = ("inserts", "inspost", "insbus", "a2f")      # the objects that read the clock besides our voices'
SENDS_UP = 0x7F00


def _drum(M5, b: int, t: int) -> tuple[int, dict]:
    """MACHINEDRUM's P-I machines, their defaults, then every knob up"""
    from dnfw.perc import machines as PM
    pi = [k for k, n in enumerate(PM.NAMES) if n.startswith("PI-")]
    k = pi[t % len(pi)]
    return 5, M5.perc_words(k) if b < TURNED else M5.perc_words(k, params=[1.0] * 8, fx=[1.0] * 7)


def _mono(M5, b: int, t: int) -> tuple[int, dict]:
    """MONOMACHINE's VO-6 and DENS, their defaults, then every knob up"""
    from dnfw.mnm import machines as MM
    k = MM.NAMES.index(("VO-6", "DPRO-DENS")[t % 2])
    return MM.TYPES[k], M5.mnm_words(k) if b < TURNED else M5.mnm_words(k, [127] * 8)


def _rift(engine: str):
    def voice(_M5, b: int, t: int) -> tuple[int, dict]:
        from dnfw.rift import bench as RB
        from dnfw.rift import genie as GN
        from dnfw.rift.fascia import machines as FM
        import sharc_rift_step as S
        knobs = S.loud(engine) if b >= TURNED else RB.panel(engine)
        return GN.ENGINES[engine].program.TYPE, {FM.SLOTS[r][1]: w for w, r in zip(RB.words(engine, knobs), RB.rides(engine))}
    return voice


def _at_once(voice):
    """VOICE struck with every knob at its heaviest from the start (TURN's case has it from block TURNED on)"""
    return lambda M5, b, t: voice(M5, TURNED, t)


TOGETHER = "struck in the block their inserts start in"    # (no insert before block STRUCK: a pattern or kit whose first step plays)
BOTH = "MACHINEDRUM and MONOMACHINE"
OURS = {"MACHINEDRUM": _drum, "MONOMACHINE": _mono, BOTH: lambda M5, b, t: (_mono if t % 2 else _drum)(M5, b, t)}


def cases(names) -> list[tuple]:
    """(name, the RIFT engine or None, its voices[, INSERT 1 on every track instead of TAPE])"""
    from sharc_rift_step import TURN
    return [(f"frame: 16 {e.lower()} turned, every insert and send", e, _rift(e)) for e in TURN if e in names] + \
        [(f"frame: 16 {n} turned, every insert and send (the control: no RIFT)", None, v) for n, v in OURS.items()] + \
        [(f"frame: start: 16 {e.lower()} {TOGETHER}", e, _at_once(_rift(e))) for e in STARTS if e in names] + \
        [(f"frame: start: 16 {n} {TOGETHER} (the control: no RIFT)", None, _at_once(v)) for n, v in OURS.items()] + \
        [(f"frame: start: 16 {BOTH} {TOGETHER}, all {n}", None, _at_once(OURS[BOTH]), n) for n in POST]


STARTS = ("FASCIA", "STRATA", "JUNCTION")
POST = ("CHOR", "WIDE", "JUNO")                            # (the post pass's, each with a 1,024-word ring a slot)


def _table(first: str = "TAPE") -> list[int]:
    """FIRST as every track's INSERT 1; the chorus as INSERT 2 of eight"""
    from dnfw.inserts import design as D
    from sharc_insdl_step import bus_rows, rec
    return bus_rows({**{(t, 0): rec(getattr(D, first), 0, 127, *(127,) * 6) for t in range(16)},
                     **{(t, 1): rec(D.CHOR, 0, 127, *(127,) * 6) for t in range(8)}})


def run_case(M5, init, case, info: dict | None, sound, machines) -> dict:
    from dnfw.inserts import design as D
    from dnfw.perc import guard as G
    from dnfw.rift import bench as RB
    from dnfw.rift import walk as W
    from dnfw.waverider import dsp
    from sharc_insdl_step import fb
    from sharc_rift_step import NOTE_ON, _ready
    from sharc_sendfx_step import SEND_SLOTS, tail_words
    m2, name, engine, voice = M5.m2, case[0], case[1], case[2]
    counts, undo = M5._count_memory()
    rnd, par, glob = random.Random(11), _table(*case[3:]), tail_words(5, ours=True)
    flags, now, tap, rows, readied = D.flags(par), {"b": 0}, {}, [], set()
    read = {"ours": G.OURS_END, "limit": G.LIMIT, "tail": G.TAIL, "inserts": G.INS_ACC, "deadline": G.INS_DEADLINE, "skips": G.SKIPS,
            "ins_skips": G.INS_SKIPS}
    if engine:
        from dnfw.rift import genie as GN
        layout = GN.layout(engine, info["areas"])

    def cycles(r) -> int:
        return int(getattr(r, "steps_n", 0) + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))

    def clock(r) -> None:
        r.state.uregs[M5.fx.UREG_CODES["R8"]] = M5.fx.Const(((now["b"] + 1) * FRAME + cycles(r)) & 0xFFFFFFFF)

    def at_dispatch(_r) -> None:
        counts.update(L1=0, L2=0, DDR=0, on=True)

    def at_perc(r) -> None:
        tap["mark"] = cycles(r)
        m2.poke(r.state, G.MARK0, ((now["b"] + 1) * FRAME) & 0xFFFFFFFF)
        m2.poke(r.state, G.MARK, ((now["b"] + 1) * FRAME + tap["mark"]) & 0xFFFFFFFF)

    def at_entry(r) -> None:
        _ready(m2, r.state, engine, layout, m2.word(r.state, W.T_WORD) or 0, readied)

    def at_bus(r) -> None:
        tap["voice_ins"] = m2.word(r.state, G.INS_ACC) or 0    # (the pre and post passes' time, before the bus pass)
        for t in range(16):                                # (sound on every track's bus block: FDN8's quiet gate stays open)
            for j in range(32):
                x = rnd.uniform(-1.0, 1.0)
                m2.poke(r.state, D.BUS_BLOCKS + 0x100 * t + 4 * j, fb(x))
                m2.poke(r.state, D.BUS_BLOCKS + 0x100 * t + D.BUS_R + 4 * j, fb(0.7 * x))
        if TOGETHER in name and now["b"] < STRUCK - 1:       # (read by the next block's passes)
            return
        for at, words in ((D.TABLE, par), (D.FLAGS, flags)):
            for k, w in enumerate(words):
                m2.poke(r.state, at + 4 * k, w)

    hooks = {dsp.PERC_SW: at_perc, M5.m3.DISPATCH: at_dispatch, dsp.INSBUS_SW: at_bus,
             **{s: clock for part in (*M5.voice_parts(), *INS_PARTS) for s in M5._after_emuclk(part)}}
    if engine:
        hooks.update({s: clock for s in info["clocks"]})
        hooks[info["entry_sw"]] = at_entry

    def frame(b: int) -> bytes:
        voices = [voice(M5, b, t) for t in range(16)]
        f = M5.base_frame(sound, machines, t0=voices[0][0], others={t: voices[t][0] for t in range(1, 16)}, trigger=False)
        for o, v in glob.items():
            f.put(o, v)
        for t, (_ty, words) in enumerate(voices):
            for slot, w in {**words, **{s: SENDS_UP for s in SEND_SLOTS}}.items():
                f.param(t, slot, w)
            f.header(M5.FR.NOTE, t, RB.note_word(40.0 + 2 * t))
            f.put(52 + 2 * t, 127 << 8)
            if b == STRUCK:
                f.trigger(t, NOTE_ON)
        return f.to_bytes()

    state, after = init, 0
    try:
        for b in range(BLOCKS):
            now["b"] = b
            tap.clear()
            out = M5.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks=hooks)
            if not out.get("ok"):
                print(f"    rift {name}: FAIL; block {b} does not return: {out.get('halt')}", flush=True)
                return {"ok": False, "halt": str(out.get("halt")), "rows": rows}
            state = out["state"]
            end = int(out["instructions"] + MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))
            after += end - tap["mark"]
            st = state.state
            m2.poke(st, G.AFTER, after & 0xFFFFFFFF)
            got = {k: m2.word(st, a) or 0 for k, a in read.items()}
            rows.append({**got, "ours": (got["ours"] - (b + 1) * FRAME) & 0xFFFFFFFF,
                         "bus": got["inserts"] - tap.get("voice_ins", 0), "end": end})
    finally:
        undo()
    late = [b for b, r in enumerate(rows) if r["end"] > FRAME]
    top = max(rows[STRUCK:], key=lambda r: r["end"])
    turn = max(rows[TURNED:], key=lambda r: r["ours"])
    ok = not late
    print(f"    rift {name}: {'ok' if ok else 'FAIL'}; the longest block {top['end'] / FRAME:.3f} of the frame (our voices to {top['ours'] / FRAME:.3f}, "
          f"the inserts {top['inserts'] / FRAME:.3f}); our voices' latest end after the turn {turn['ours'] / FRAME:.3f}, limit then "
          f"{turn['limit'] / FRAME:.3f}; blocks over the frame: {late}", flush=True)
    for b, r in enumerate(rows):
        print(f"      block {b}: " + ", ".join(f"{k} {v:,}" for k, v in r.items()), flush=True)
    return {"ok": ok, "rows": rows}

