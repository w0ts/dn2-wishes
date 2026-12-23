"""frame_ab.py --a A.syx --b B.syx --snapshot S [--frames N]: the modulation engine's frame (smoother, MOD SETUP, the
evaluator call with mx_eval) on two builds of the same tree layout, from the same worst-case set-up (modprof.configure,
every WAVE in turn), frame by frame: the mirror OUT (16 rows), the cascade's state (MOD_RAM), the LFO states and the
matrix's words must be byte for byte the same. Run from build B's tree. Prints the instructions a frame of each.
(2026-12-20, cpucut2) also the LFO state and env_out where they live now (on-chip SRAM: sram_pool.h SP_LFO, SP_EO) and
every voice's 4th LFO block (matrix.c struct mx_l4, mx_l4b); with --lfo4 the even voices' tracks set ENV 2 OFF (the
4th LFO, record byte 6 = 2), its seven knobs per voice, so lfo_fast runs its 4th pass on half the voices; with --f2
FILTER 2's frame (f2_prep, f2_frame inside mx_eval) gets every track's knob row (f2_tcell, a pattern past the caps
too), locks on the odd voices (f2_trig, some kinds none), a voice inside a sound (not its start) and one playing no
sound of the kit, and its words (f2_pkt, f2_gen) and the voices' knob rows (sram_pool.h SP_B) are compared too."""
import argparse
import json
import pathlib
import sys

TREE = pathlib.Path.cwd()
sys.path.insert(0, str(TREE / "scripts"))
sys.path.insert(0, str(TREE / "src"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import emu_matrix as MX                 # noqa: E402
import emu_modulation as MO             # noqa: E402
import emu_modprof as MP                    # noqa: E402

AREAS = ((0x800068E4, 34 + 202 * 16), (0x46AF8000, 0x800), (0x44640C18, 1920), (0x80005308, 64),
         (0x80001010, 32 * 16), (0x80001210, 1920))      # (cpucut2) env_out (SP_EO), the live LFO state (SP_LFO)


def lfo4_on(m, sym, wave, mode):
    """(cpucut2) the even voices' tracks: ENV 2 OFF = the 4th LFO, SPD MULT FADE WAVE SPH MODE DEP from the voice"""
    for v in range(0, 16, 2):
        rec = bytes([(90 + 3 * v) % 128, 4 + v, 40 + v, wave, 20 + v, mode, 2, (100 + 5 * v) % 128])
        MX.put_field(m, sym, v, MX.ENV_TAG, rec)
    m.flush()
    m.call(sym["mx_poll"])


SP_F2T, SP_B, VSOUND, KIT_PTR = 0x8000FB10, 0x80005F50, 0x800052A8, 0x800052A0   # sram_pool.h; f2.c VSOUND, KIT


def f2_on(m, sym, wave):
    """(cpucut2) FILTER 2's inputs: f2_tcell rows 0-15 (14 cells), locks on the odd voices, two voices off a start"""
    for t in range(16):
        cells = [((wave * 977 + t * 1301 + k * 4111) * 37) & 0x7FFF for k in range(14)]
        m.write(SP_F2T + 28 * t, b"".join(c.to_bytes(2, "big") for c in cells))
    lk = m.alloc(28)
    for v in range(1, 16, 2):
        vals = [0xFFFF if (k + v + wave) % 3 == 0 else (v * 11 + k * 23 + wave * 7) % 160 for k in range(14)]
        m.write(lk, b"".join(x.to_bytes(2, "big") for x in vals))
        m.call(sym["f2_trig"], v, lk)
    kit = m.long(KIT_PTR)
    if kit:
        m.write(VSOUND + 4 * 5, (kit + 52 + 1163 * 3 + 6).to_bytes(4, "big"))     # inside track 3's sound
        m.write(VSOUND + 4 * 9, (kit + 52 + 1163 * 16).to_bytes(4, "big"))        # past the kit's 16 sounds
    m.flush()


def run(build, snap, sym, wave, mode, frames, lfo4=False, f2=False):
    m = MX.setup(build, snap)
    MP.configure(m, sym, wave, mode, True)
    if lfo4:
        lfo4_on(m, sym, wave, mode)
    if f2:
        f2_on(m, sym, wave)
    l4 = m.long(sym["mx_l4b"]) if "mx_l4b" in sym else None
    extra = ((sym["f2_pkt"], 66 * 4), (sym["f2_gen"], 4), (SP_B, 16 * 80)) if f2 else ()
    rate = m.long(MO.RATE)
    o1, o2 = m.alloc(256), m.alloc(256)
    out, cost = [], 0
    for f in range(frames):
        _, a = m.cost(MO.SMOOTHER, MO.SRC)
        _, b = m.cost(MP.MODS_PASS, MO.OUT)
        _, c = m.cost(sym["mod_eval"], MO.OUT, rate, 0xFFFF, 0xFFFF if f % 7 == 0 else 0, o1, o2, 0)
        cost = max(cost, a + b + c)
        out.append(b"".join(bytes(m.read(at, n)) for at, n in AREAS + extra)
                   + (bytes(m.read(l4, 64 * 16)) if l4 else b""))
    del m
    return out, cost


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--waves", default="0,6,7,9,10,11")
    p.add_argument("--syma", required=True, help="build A's waverider_code.json")
    p.add_argument("--symb", help="build B's waverider_code.json (default: this tree's)")
    p.add_argument("--lfo4", action="store_true", help="(cpucut2) the even voices' tracks on the 4th LFO")
    p.add_argument("--f2", action="store_true", help="(cpucut2) FILTER 2's knob rows, locks and words too")
    a = p.parse_args()
    sym = json.loads(pathlib.Path(a.symb or TREE / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    syma = json.loads(pathlib.Path(a.syma).read_text())["layout"]
    bad = 0
    for wave in [int(x) for x in a.waves.split(",")]:
        for mode in (0, 2, 4):
            ra, ca = run(a.a, a.snapshot, syma, wave, mode, a.frames, a.lfo4, a.f2)
            rb, cb = run(a.b, a.snapshot, sym, wave, mode, a.frames, a.lfo4, a.f2)
            diff = [f for f in range(a.frames) if ra[f] != rb[f]]
            print(f"wave {wave} mode {mode}: worst frame A {ca}, B {cb} ({cb - ca:+d}); "
                  f"{'the same' if not diff else f'DIFFER at frames {diff[:5]}'}", flush=True)
            bad += bool(diff)
    print("PASS: the same bytes every frame" if not bad else f"FAIL: {bad} cases differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
