"""ENV 2 OFF = a 4th LFO (csrc/matrix mx_env2, csrc/modulation hooks.S lfo_fast's 4th pass) on the ColdFire emulator.

    emu_lfo4.py --build BUILD.syx --snapshot ui800M-v014.snap [--json OUT] [--cost] [--dump FILE]

exact   voice v's track has ENV 2's record byte 6 (RSET) = 2 (OFF) and its other seven bytes the 4th LFO's SPD MULT FADE
        WAVE SPH MODE DEP; the same values are voice v's LFO1 cells. After a frame to load the cells, both LFOs' 40-byte
        states are cleared; then every frame (a trig every 7th, as the evaluator's caller sends it) ENV 2's source word
        in the voice's env_out row (what a route "from ENV 2" reads) must equal LFO1's own word, bit for bit, for
        every shape (the stock evaluator's: 14 waves) and the five modes, two speeds, a DEP below and above 100 %.
        The shapes that draw on the noise generator (RND 6, NOIS) differ by design (the generator's key is the cell's
        address): checked live only (changing, no exception).
alive   an ENV 2 that is not OFF still plays ENV 2: with --dump FILE the eo[1] words of 16 voices over 400 frames
        (ADSR/AHD, note-ons and offs) are written to FILE, so two builds can be compared (cmp).
cost    --cost: instructions of the evaluator call (mod_eval: lfo_fast + mx_eval), the worst frame of a grid, with every
        voice's track ON ENV 2 and with every voice's track OFF (the 4th LFO), over all waves and modes.
Last line PASS or FAIL.
"""
import argparse, json, pathlib, struct, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "src"))
import emu_matrix as MX      # noqa: E402
import emu_modulation as MO  # noqa: E402
from dnfw.waverider import pages  # noqa: E402

SP_EO = 0x80001010
SP_LFO = 0x80001210
NOISE_WAVES = (6, 13)       # RND, and the noise shape (lfowaves' NOIS) -- see waves below


def sym_of(layout):
    return json.loads(pathlib.Path(layout or HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]


def configure(m, sym, wave, mode, spd, mult, fade, sph, dep, lfo4=True):
    """every voice: LFO1 cells and (lfo4) the record's ENV 2 bytes of voice v's track, the same values"""
    for v in range(16):
        m.write(MX.VSOUND + 4 * v, struct.pack(">I", MX.sound(m, v)))
        d = (dep + 3 * v) % 128
        s = (spd + v) % 128
        for f, val in (("SPD", s << 8), ("MULT", mult << 8), ("FADE", fade << 8), ("DEST", 0), ("WAVE", wave << 8),
                       ("SPH", sph << 8), ("MODE", mode << 8), ("DEP", d << 8)):
            MX.set_cell(m, v, MO.slot(1, f), val)
        for k in (2, 3):
            for f in ("SPD", "MULT", "FADE", "DEST", "WAVE", "SPH", "MODE", "DEP"):
                MX.set_cell(m, v, MO.slot(k, f), 0)
        rec = bytes([s, mult, fade, wave, sph, mode, 2 if lfo4 else 1, 127 - d])
        MX.put_field(m, sym, v, MX.ENV_TAG, rec)
    m.flush()
    m.call(sym["mx_poll"])


def words(m, sym, v):
    """(ENV 2's source word, LFO1's word)"""
    return (struct.unpack(">i", bytes(m.read(SP_EO + 32 * v + 4, 4)))[0],
            struct.unpack(">i", bytes(m.read(MX.lfo_word(m, sym, v, 0), 4)))[0])


def frame(m, sym, f, rate, o1, o2):
    m.call(MO.SMOOTHER, MO.SRC)
    m.call(sym["mod_eval"], MO.OUT, rate, 0xFFFF, 0xFFFF if f % 7 == 0 else 0, o1, o2, 0)


def scenario_exact(m, sym):
    rate = m.long(MO.RATE); o1, o2 = m.alloc(256), m.alloc(256)
    bad, n, live_bad, cases = [], 0, [], 0
    grid = [(w, md, spd, mult, fade) for w in range(14) for md in range(5)
            for spd, mult, fade in ((100, 20, 90), (40, 4, 64))]
    for (w, md, spd, mult, fade) in grid:
        configure(m, sym, w, md, spd, mult, fade, 30 + w, 100 if cases % 2 else 20)
        cases += 1
        frame(m, sym, 1, rate, o1, o2)
        for v in range(16):
            m.write(SP_LFO + 120 * v, bytes(40))
            m.write(MX.lfo_word(m, sym, v, 0), bytes(4))        # (a held output's word too: half-rate voices)
            if "mx_l4b" in sym:
                m.write(m.long(sym["mx_l4b"]) + 64 * v, bytes(40))
                m.write(m.long(sym["mx_l4b"]) + 64 * v + 56, bytes(4))
        m.flush()
        seen = set()
        for f in range(2, 30):
            frame(m, sym, f, rate, o1, o2)
            for v in range(16):
                e2, l1 = words(m, sym, v)
                seen.add(e2)
                if w in NOISE_WAVES:
                    continue
                n += 1
                if e2 != l1:
                    bad.append((w, md, f, v, e2, l1))
        if w in NOISE_WAVES and md in (0, 1) and len(seen) < 3:
            live_bad.append((w, md, len(seen)))
    return dict(compared=n, mismatches=len(bad), first=bad[:5], noise_not_live=live_bad, cases=cases)


def dump_alive(m, sym, path):
    import random
    rnd = random.Random(7)
    for v in range(16):
        m.write(MX.VSOUND + 4 * v, struct.pack(">I", MX.sound(m, v)))
        MX.put_field(m, sym, v, MX.ENV_TAG, bytes(rnd.choice((0, 5, 20, 64, 100, 127)) for _ in range(5)) +
                     bytes((rnd.randint(0, 1), rnd.randint(0, 1), 127 - rnd.choice((0, 30, 63)))))
    m.flush(); m.call(sym["mx_poll"])
    rate = m.long(MO.RATE); o1, o2 = m.alloc(256), m.alloc(256)
    w40 = m.alloc(4); out = []
    for f in range(400):
        for v in range(16):
            ph = f % 120
            if ph == (3 * v) % 40:
                m.call(sym["hold_len"], v, v, 100)
            if ph == 60 + (3 * v) % 40:
                m.write(w40, bytes(4)); m.flush(); m.call(sym["hold_final"], 1 << v, w40)
        frame(m, sym, f, rate, o1, o2)
        out.append([words(m, sym, v)[0] for v in range(16)])
    pathlib.Path(path).write_text(json.dumps(out))
    return dict(frames=len(out), distinct=len({x for r in out for x in r}))


def count_instr(m, sym, rate, o1, o2, f):
    from unicorn import UC_HOOK_CODE
    n = [0]
    def code(uc, a, s, u): n[0] += 1
    h = m.uc.hook_add(UC_HOOK_CODE, code)
    try:
        frame(m, sym, f, rate, o1, o2)
    finally:
        m.uc.hook_del(h)
    return n[0]


def scenario_cost(m, sym):
    rate = m.long(MO.RATE); o1, o2 = m.alloc(256), m.alloc(256)
    res = {}
    for name, lfo4 in (("env2_on", False), ("lfo4_on", True)):
        worst, tot, k = 0, 0, 0
        for w in range(14):
            for md in range(5):
                configure(m, sym, w, md, 100, 20, 90, 30 + w, 100, lfo4)
                for f in range(1, 5):
                    c = count_instr(m, sym, rate, o1, o2, f if f % 2 else 7)
                    worst = max(worst, c); tot += c; k += 1
        res[name] = dict(worst=worst, mean=round(tot / k, 1), frames=k)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--build", required=True); ap.add_argument("--snapshot", required=True)
    ap.add_argument("--layout", help="the waverider_code.json of the build (default: this tree's)"); ap.add_argument("--json"); ap.add_argument("--cost", action="store_true"); ap.add_argument("--dump")
    a = ap.parse_args()
    sym = sym_of(a.layout)
    m = MX.setup(a.build, a.snapshot)
    rep = {}
    ok = True
    if a.dump:
        rep["alive"] = dump_alive(m, sym, a.dump)
    elif a.cost:
        rep["cost"] = scenario_cost(m, sym)
    else:
        rep["exact"] = scenario_exact(m, sym)
        ok = rep["exact"]["mismatches"] == 0 and not rep["exact"]["noise_not_live"] and rep["exact"]["compared"] > 0
    rep["mx_state_size"] = m.long(pages.MX_RAM) & 0xFFFF
    print(json.dumps(rep, indent=1))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
