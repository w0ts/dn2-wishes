"""SPREAD (the VOICE menu's knob H) as the matrix's destination (csrc/matrix/spread.S, matrix.c MX_SP_DEST, routes_pop.c,
csrc/para/vmenu.c; docs/design/modulation/matrix.md "SPREAD as a destination") in the ColdFire emulator: the gate's spreadmod step.

    emu_spread.py --build BUILD.syx --stock 1.12.syx --snapshot <ui800M snapshot of this build> [--json OUT]

The ColdFire alone (emu_coupled, dsp=False: the real audio interrupt, the frame it builds, the UI), on the build's own
snapshot, track 2 on JUNO (ANALOG 2 while JUNO was out, 2026-11-29 .. 12-04), the stock smoother's model (emu_coupled_stocknote): A the build, B the build with stock's
`lea 0x4002b16a,%a5` put back at 0x40027380 (stock's unison loop reads stock's getter: the negative control). The UI
on the build's own snapshot as the matrix step's popup checks drive it (emu_matrix.setup, emulib.panel, track 1): U the
build, C the build with vm_route_dest answering 0 (no SPREAD popup in the VOICE menu).

1. the hook: 0x40027380 holds `lea sp_get,%a5`;
2. no route, A against B, bit for bit: UNISON on, V.AMNT 1..15, a held note, SPREAD 0, 64, 127 set through stock's own
   setter, every frame the ColdFire builds (4 a value), then UNISON off with SPREAD 127; A's SPREAD 127 frames differ
   from its SPREAD 0 frames (SPREAD heard) and sp_get answered nothing from a route (sp_hits 0);
3. heard (A): LFO1 routed into SPREAD (0xDC) at full depth, LFO1 free and fast at 100 % DEP: the held copies' SPREAD
   (mx_sp_val) moves over 0..127 and sp_get answers from it; each copy's pitch word and PAN cell take many values, and
   whenever its SPREAD is 0, 64 or 127 they are exactly the ones stock's own SPREAD gives that copy (step 2's, by its
   position in the unison);
4. the routes popup in the VOICE menu (U): a plain push of A..G opens nothing (why 3: no destination); H with UNISON
   off opens nothing (why 3); H with UNISON on opens it; a turn of H then makes LFO1's route into 0xDC (a route of the
   record) and leaves SPREAD as it was; the same push closes it;
5. stock's VOICE menu turns (U against C): push + turn of A, D, E, G, and H with UNISON off and on: the voice setup's
   81 bytes the same with and without the popup.

Prints PASS or FAIL with each check; --json writes the numbers.
"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
SN = importlib.import_module("emu_coupled_stocknote")

UI_OWNER, VS_HOLDER, VS_OBJ = 0x4018AC5A, 0x4003E41A, 0x40030AF8
UNI_SET, AMNT_SET, SPREAD_SET = 0x4002916C, 0x40029252, 0x400293CC
SITE, STOCK_LEA = 0x40027380, bytes.fromhex("4bf94002b16a")
POS, PITCH, SLOT_TRACK, HELD = 0x4058F894, 0x8000DD60, 0x80005308, 0x4059DD1C
B, PAN_SLOT = 0x800068E4, 89
ENGINE, T = 57, 1                                     # track 2 on JUNO (57 since 2026-12-04; 50 retired)
VOICE_KEY = 49                                        # panel codes (1-based): VOICE, the encoders' pushes 41..48
PUSH0 = 41
ROUTES, SP_DEST, NONE, TOP = 0x0010, 0xDC, 0x4000, 0x7F00
LFO1 = {"SPD": 1, "MULT": 2, "FADE": 3, "DEST": 4, "WAVE": 5, "SPH": 6, "MODE": 7, "DEP": 8}   # sound slots (emu_modulation)
AMNTS = tuple(range(1, 16))
FAILS: list[str] = []


def check(what: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        FAILS.append(what)


class Rig:
    def __init__(self, a, sym, variant):
        self.sym, self.variant = sym, variant
        c = SN.Coupled(a.build, a.snapshot, a.stock, verbose=False, dsp=False)
        c.watchdog()
        SN.install_smoother_model(c)
        self.c, self.P = c, c.panel.panelin
        self.site = c.read(SITE, 6)
        if variant == "stocklea":
            c.poke(SITE, STOCK_LEA)
        elif variant == "nopop":
            c.poke(sym["vm_route_dest"], bytes.fromhex("70004e75"))    # moveq #0,%d0 ; rts
        c.machine.flush()
        c.periods(8)
        self.owner = c.call(UI_OWNER)[0]
        self.vs = c.call(VS_OBJ, c.call(VS_HOLDER, self.owner)[0])[0]
        self.data = c.call(c.long(c.long(self.vs) + 40), self.vs)[0]
        self.kit = c.long(SN.KIT)
        self.snd = self.kit + 52 + 1163 * T
        c.call(sym["smp_machine_commit"], self.owner + 0xF4, T, ENGINE, 1, 1)
        c.periods(2)
        SN.set_track_voices(c, sym, T)       # (v0.78 puts the track on VOICES 1: back on DYN, room for UNISON's copies)
        self.down(SN.TRK)
        c.periods(3)
        self.tap(SN.TRIG1 + T)
        self.up(SN.TRK)
        c.periods(4)
        if not c.read(SN.KB_ON, 1)[0]:
            self.tap(SN.KEYBOARD)

    @staticmethod
    def key(code):
        return divmod(code - 1, 8)

    def down(self, code):
        self.c.machine.pc = self.P.press(self.c.machine.m, self.c.panel.profile, *self.key(code))

    def up(self, code):
        self.c.machine.pc = self.P.release(self.c.machine.m, self.c.panel.profile, *self.key(code))

    def tap(self, code, n=3, held=3):
        self.down(code)
        self.c.periods(held)
        self.up(code)
        self.c.periods(n)

    def turn(self, enc, delta, n=4):
        self.c.machine.pc = self.P.encoder(self.c.machine.m, self.c.panel.profile, enc, delta)
        self.c.periods(n)

    def g(self, name):
        return self.c.long(self.sym[name])

    def setup_bytes(self):
        return self.c.read(self.data, 81)

    def unison(self, on, amnt=None, spread=None):
        c = self.c
        c.call(UNI_SET, self.vs, T, 1 if on else 0)
        if amnt is not None:
            c.call(AMNT_SET, self.vs, T, amnt)
        if spread is not None:
            c.call(SPREAD_SET, self.vs, T, spread)

    def slots(self):
        st = struct.unpack(">16I", self.c.read(SLOT_TRACK, 64))
        held = self.c.long(HELD)
        return [v for v in range(16) if st[v] == T and held >> v & 1]

    def voice(self, v):
        c = self.c
        pos = struct.unpack(">i", c.read(POS + 4 * v, 4))[0]
        pitch = struct.unpack(">i", c.read(PITCH + 4 * v, 4))[0]
        pan = struct.unpack(">H", c.read(B + 34 + 202 * v + 2 * PAN_SLOT, 2))[0]
        return pos, pitch, pan

    def routes(self):
        c = self.c
        buf = c.machine.alloc(128)
        n = c.call(self.sym["wish_get"], self.snd, ROUTES, buf, 128)[0]
        b = c.read(buf, n) if 0 < n <= 128 else b""
        return [struct.unpack(">BBH", b[i:i + 4]) for i in range(0, len(b) - 3, 4)]

    def put_routes(self, rs):
        c = self.c
        val = b"".join(struct.pack(">BBH", *r) for r in rs)
        buf = c.machine.alloc(max(4, len(val)))
        c.poke(buf, val)
        c.machine.flush()
        return c.call(self.sym["wish_put"], self.snd, ROUTES, buf, len(val))[0]


def exact(r: Rig):
    """-> the frames of every held period (UNISON on, V.AMNT 1..15, SPREAD 0 64 127; UNISON off, SPREAD 127), and the
    table {(amnt, spread, pos): (pitch, pan)} of the held copies"""
    c, frames, table, heard = r.c, [], {}, []
    for amnt in AMNTS:
        r.unison(True, amnt, 0)
        c.periods(4)
        r.down(SN.NOTE_KEY)
        c.periods(6)
        per = {}
        for s in (0, 64, 127):
            c.call(SPREAD_SET, r.vs, T, s)
            for _ in range(4):
                c.periods(1)
                frames.append(bytes(c.last_frame))
            per[s] = frames[-1]
            for v in r.slots():
                pos, pitch, pan = r.voice(v)
                table[(amnt, s, pos)] = (pitch, pan)
        heard.append(per[0] != per[127])
        r.up(SN.NOTE_KEY)
        c.periods(12)
    r.unison(False, None, 127)
    c.periods(4)
    r.down(SN.NOTE_KEY)
    for _ in range(8):
        c.periods(1)
        frames.append(bytes(c.last_frame))
    r.up(SN.NOTE_KEY)
    c.periods(12)
    return frames, table, heard


class UI:
    """the UI on the build's own snapshot as emu_matrix's popup checks drive it (no audio interrupt: the frame count moved
    by hand while a push is held), track 1 the UI's"""

    def __init__(self, a, sym, variant):
        import emu_matrix as MX
        import emu_modulation as MO
        from emulib.panel import ENCODER_PUSH, Panel
        self.MX, self.MO, self.PUSH, self.sym = MX, MO, ENCODER_PUSH, sym
        m = MX.setup(a.build, a.snapshot)
        if variant == "nopop":
            m.write(sym["vm_route_dest"], bytes.fromhex("70004e75"))     # moveq #0,%d0 ; rts
        self.m, self.panel = m, Panel(m, png_dir=str(pathlib.Path(a.json or "out/spread").with_suffix("")) + "_png")
        m.write(MO.UI_TRACK, b"\x00")
        m.flush()
        self.panel.settle(3_000_000)
        g = lambda fn, *x: MO.guest(m, fn, *x) & 0xFFFFFFFF
        self.g = g
        self.vs = g(VS_OBJ, g(VS_HOLDER, g(UI_OWNER)))
        self.data = g(m.long(m.long(self.vs) + 40), self.vs)
        self.snd = m.long(MO.KIT) + 52
        self.buf = m.alloc(128)

    def long(self, name):
        return self.m.long(self.sym[name])

    def setup_bytes(self):
        return bytes(self.m.read(self.data, 81))

    def unison(self, on, amnt=None, spread=None):
        self.g(UNI_SET, self.vs, 0, 1 if on else 0)
        if amnt is not None:
            self.g(AMNT_SET, self.vs, 0, amnt)
        if spread is not None:
            self.g(SPREAD_SET, self.vs, 0, spread)
        self.panel.settle(5_000_000)

    def voice_key(self):
        self.panel.tap((6, 0))                        # VOICE (code 49)
        self.panel.settle(20_000_000)

    def push(self, k, frames=100):
        """a plain push of encoder K held FRAMES frames, let go (the popup opens at the release)"""
        m, panel = self.m, self.panel
        panel.hold(self.PUSH[k], 2_000_000)
        m.write(self.MO.FRAMES, struct.pack(">I", (m.long(self.MO.FRAMES) + frames) & 0xFFFFFFFF))
        m.flush()
        panel.settle(3_000_000)
        panel.let_go(self.PUSH[k], 5_000_000)

    def visible(self):
        return self.g(self.sym["mxp_visible"])

    def turn(self, k, delta, times):
        """TIMES detents of DELTA on K as the popup takes them (emu_matrix popup_rig.turn)"""
        m, panel = self.m, self.panel
        d0 = struct.unpack(">i", m.read(self.sym["mxp_detents"], 4))[0]
        for _ in range(8 * times):
            if abs(struct.unpack(">i", m.read(self.sym["mxp_detents"], 4))[0] - d0) >= times:
                break
            m.pc = panel.panelin.encoder(m.m, panel.profile, k, self.MX.MID * delta)
            panel.settle(4_000_000)
        panel.settle(10_000_000)

    def routes(self):
        n = self.g(self.sym["wish_get"], self.snd, ROUTES, self.buf, 128)
        b = bytes(self.m.read(self.buf, n)) if 0 < n <= 128 else b""
        return [struct.unpack(">BBH", b[i:i + 4]) for i in range(0, len(b) - 3, 4)]


def popup(u: UI, rep: dict) -> None:
    u.unison(True, 3, 64)
    u.voice_key()
    check("popup: the VOICE menu is up (vm_seen)", u.long("vm_seen") == 1)
    opens0 = u.long("mxp_opens")
    whys = []
    for k in range(7):                                # A..G: never a popup
        u.push(k)
        whys.append(u.long("mxp_why"))
    check("popup: a plain push of A..G in the VOICE menu opens nothing (why 3: no destination)",
          u.long("mxp_opens") == opens0 and not u.visible() and all(w == 3 for w in whys),
          f"why {whys}, opens {u.long('mxp_opens') - opens0}")
    u.unison(False)
    u.push(7)
    check("popup: H with UNISON off is refused (no popup, why 3)", u.long("mxp_opens") == opens0 and not u.visible()
          and u.long("mxp_why") == 3, f"why {u.long('mxp_why')}")
    u.unison(True)
    u.push(7)
    up = u.visible()
    check("popup: H with UNISON on opens the routes popup", up == 1 and u.long("mxp_opens") == opens0 + 1,
          f"up {up}, why {u.long('mxp_why')}")
    u.panel.screen("voice_spread_popup")
    u.turn(7, +1, 3)                                  # the lit row (LFO1: no route yet) up three detents
    rs = u.routes()
    made = [x for x in rs if (x[0] & 0x7F) == 0 and x[1] == SP_DEST]
    check("popup: a turn of H makes LFO1's route into SPREAD (0xDC), a route of the record", len(made) == 1
          and made[0][2] > NONE, str(rs))
    sp = u.setup_bytes()[3]
    check("popup: H's turn went to the route's depth, not to SPREAD (still 64)", sp == 64, str(sp))
    u.panel.tap(u.PUSH[7])                            # the same knob pushed, no turn: closed, kept
    u.panel.settle(10_000_000)
    check("popup: the same push closes it, the route kept", not u.visible() and u.routes() == rs)
    rep["popup"] = {"routes": rs, "whys": whys}


def ui_turns(u: UI) -> tuple[bytes, bytes]:
    """the VOICE menu: push + turn of A, D, E, G, and H with UNISON off and on (the harness moves a menu's value
    only with push + turn: emulib.panel.push_and_turn); -> the voice setup before and after"""
    u.unison(True, 3, 10)
    u.voice_key()
    before = u.setup_bytes()
    for k, d in ((0, 4), (3, 4), (4, 4), (6, 4), (7, 4), (7, 4), (7, -4)):
        u.panel.push_and_turn(k, d, times=4)        # (4 counts an item: past the pushed knob's wobble, KN_PUSH_WOBBLE)
    u.unison(False)
    u.panel.push_and_turn(7, 4, times=4)
    u.unison(True)
    u.panel.settle(5_000_000)
    return before, u.setup_bytes()


def heard(r: Rig, table: dict, rep: dict) -> None:
    c = r.c
    rc = r.put_routes([(0, SP_DEST, 0x7FFE)])
    check("heard: LFO1 -> SPREAD at full depth put", rc == 0, f"{rc:#x}")
    c.periods(60)                                     # the UI pass lays it out (and converts the sound: DEP the
                                                      # attenuverter)
    r.unison(True, 3, 64)
    c.periods(8)
    h0 = r.g("sp_hits")
    r.down(SN.NOTE_KEY)
    c.periods(6)
    for v in r.slots():                               # the held copies' LFO1 free, fast, at 100 %: their voice rows'
        for f, val in (("SPD", 0x7F00), ("MULT", 6 << 8), ("FADE", 0x4000), ("DEST", 0), ("WAVE", 0),   # cells, the
                       ("SPH", 0), ("MODE", 0), ("DEP", 0x7FFE)):          # smoother settled on them (emu_matrix
            i = 17 + 101 * v + LFO1[f]                                     # set_cell; the sound's own LFO is slow)
            c.poke(0x80003AF0 + 2 * i, struct.pack(">H", val))
            c.poke(0x8000DE60 + 4 * i, struct.pack(">I", val << 16))
            c.poke(B + 2 * i, struct.pack(">H", val))
    c.machine.flush()
    seen, bad, vals, words = 0, [], {}, {}
    for k in range(400):
        c.periods(1)
        sv = struct.unpack(">16i", c.read(r.sym["mx_sp_val"], 64))
        for v in r.slots():
            pos, pitch, pan = r.voice(v)
            s = sv[v]
            vals.setdefault(v, set()).add(s)
            words.setdefault(v, set()).add((pitch, pan))
            key = (3, 64 if s < 0 else s, pos)
            if key in table:
                seen += 1
                if table[key] != (pitch, pan):
                    bad.append((k, v, s, (pitch, pan), table[key]))
    v0 = (r.slots() or [0])[0]
    row = struct.unpack(">2H", c.read(B + 34 + 202 * v0 + 2 * LFO1["SPD"], 4))      # the voice row's SPD, MULT
    r.up(SN.NOTE_KEY)
    c.periods(8)
    hits = r.g("sp_hits") - h0
    allv = set().union(*vals.values()) if vals else set()
    check("heard: sp_get answered from the route", hits > 0, str(hits))
    check("heard: the copies' SPREAD moves over 0..127 (0 and 127 reached, many values)",
          len(vals) == 4 and 0 in allv and 127 in allv and len(allv) >= 16, f"{len(vals)} slots, {len(allv)} values: "
          f"{sorted(allv)}; voice row SPD MULT {row[0]:#06x} {row[1]:#06x}")
    check("heard: each copy's pitch word and PAN cell move", all(len(w) >= 8 for w in words.values()),
          str({v: len(w) for v, w in words.items()}))
    check("heard: at SPREAD 0, 64 and 127 each copy's pitch and pan are stock's own (step 2's, by position)",
          seen >= 40 and not bad, f"{seen} matched, {len(bad)} off, first {bad[:2]}")
    rep["heard"] = {"hits": hits, "values": len(allv), "matched": seen, "off": len(bad)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--stock", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    sym = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = [n for n in ("sp_get", "mx_sp_val", "sp_hits", "vm_route_dest", "mxp_visible", "mxp_opens", "mxp_why",
                        "vm_seen", "mxp_detents", "wish_get", "wish_put", "smp_machine_commit", "vc_track_voices", "vc_cfg_seen")
            if n not in sym]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1
    rep: dict = {}
    A = Rig(a, sym, "build")
    want = STOCK_LEA[:2] + struct.pack(">I", sym["sp_get"])
    check("hook: 0x40027380 holds lea sp_get,%a5", A.site == want, A.site.hex())
    fa, table, heard_a = exact(A)
    check("no route: SPREAD heard on A (SPREAD 127's frames differ from SPREAD 0's at every V.AMNT)", all(heard_a),
          str(heard_a))
    check("no route: sp_get answered nothing from a route (sp_hits 0)", A.g("sp_hits") == 0, str(A.g("sp_hits")))
    Bm = Rig(a, sym, "stocklea")
    check("control: B holds stock's lea 0x4002b16a,%a5", Bm.c.read(SITE, 6) == STOCK_LEA)
    fb, _, _ = exact(Bm)
    del Bm
    diff = [i for i in range(min(len(fa), len(fb))) if fa[i] != fb[i]]
    first = ""
    if diff:
        i = diff[0]
        first = str([j for j in range(0, len(fa[i]), 2) if fa[i][j:j + 2] != fb[i][j:j + 2]][:12])
    check(f"no route: every frame bit for bit stock's ({len(fa)} frames: UNISON on, V.AMNT 1..15, SPREAD 0 64 127; "
          "UNISON off, SPREAD 127)", len(fa) == len(fb) and not diff, f"{len(diff)} differ, first {diff[:3]} words {first}")
    heard(A, table, rep)
    check("coupled: no fault, no halt", not A.c.faults() and A.c.halt is None, f"{A.c.faults()} {A.c.halt}")
    del A
    U = UI(a, sym, "build")
    popup(U, rep)
    del U
    t0, tu = ui_turns(UI(a, sym, "build"))
    _, tc = ui_turns(UI(a, sym, "nopop"))
    check("turns: stock's VOICE menu turns give the same voice setup with and without the SPREAD popup", tu == tc,
          f"U {tu[:16].hex()} C {tc[:16].hex()}")
    check("turns: the turns moved the voice setup (the check is not empty)", tu != t0, f"{t0[:6].hex()} -> {tu[:6].hex()}")
    rep["turns"] = tu.hex()
    rep.update({"frames": len(fa), "frames_differ": len(diff), "table": len(table), "ok": not FAILS})
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print(("FAIL: " + "; ".join(FAILS[:6])) if FAILS else "PASS: SPREAD as a destination (stock's frames with no route, "
          "the popup on H with UNISON on only, a route heard)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
