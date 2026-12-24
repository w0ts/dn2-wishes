"""The Reverb page's BOOST (H) in the ColdFire emulator, OS 1.12 (2026-12-23, dnfw.fdn8.boost, csrc/fxpage): the knob
shows dB and its step is the kit's.

    python scripts/emu_boost.py --build BUILD.syx --snapshot SNAP --json OUT

On the build's own snapshot: FUNC + FX, UP twice (the Delay page, stock stops there), DOWN (the Reverb page, TYPE STOCK
as every kit has it). Checks:

1. H at 0 dB first: the playing kit's wishes record has no BOOST field (tag 0x0102);
2. H is a knob like the others, 0..127, its five steps bands of it (2026-12-23, the User: "the button moves too fast, it
   should move like other buttons"): one click right: the field 1, still 0 dB (H's cell as at 0 dB); then turned right
   26 at a time, five times: the field 26, 52, 78, 104, 127 (held at the top), the steps +3, +6, +9, +12, +12 dB, each
   step's H cell drawn differently from the others (its dial and its dB label: PNGs kept, H's cell as text in the JSON),
   the rest of the page as it was;
3. turned left back to 0: the field removed (a kit at 0 dB is a kit that never had one), H's cell as at the start;
4. the field put on the playing kit as a kit LOAD leaves it (wish_put, knob 52: step 2): H's cell drawn as the +6 dB the turn
   drew (what a project loads is what it shows; the record travels with the kit as the chorus TYPE's does, held by
   the wishes and recall steps);
5. TYPE turned to FDN8: H still BOOST on page 1 (a click moves the field: 1); no fault.
"BOOST OK" ends a pass.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "test"))

import emu_updown_pages as UD  # noqa: E402

TAG = 0x0102
KIT_PLAYING = 0x42C5B9AC                # csrc/wishes/wish.h WISH_KIT_PLAYING
SCRATCH = 0x46A30000                    # (emu_wishes.py's) a value buffer
ENC_G, ENC_H = 6, 7
H_BOX = (100, 124, 0, 27)               # H's cell on the glass: x0 x1, y from the bottom (widgets.h), as boost_draw clears


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", required=True)
    a = p.parse_args()
    from emu_erase import guest_call
    from unicorn import UC_PROT_ALL, UcError
    r = UD.Rig(a)
    uc = r.m.uc
    for page in range(SCRATCH & ~0xFFFFF, SCRATCH + 0x10000, 0x100000):
        try:
            uc.mem_map(page, 0x100000, UC_PROT_ALL)
        except UcError:
            pass
    lay = r.lay
    checks, rep = {}, {}

    def field():
        kit = struct.unpack(">I", bytes(uc.mem_read(KIT_PLAYING, 4)))[0]
        n = guest_call(r.m, lay["wish_get"], kit, TAG, SCRATCH, 4)
        n = n - (1 << 32) if n & 0x80000000 else n
        return None if n < 0 else bytes(uc.mem_read(SCRATCH, n))[0]

    def put(v):
        kit = struct.unpack(">I", bytes(uc.mem_read(KIT_PLAYING, 4)))[0]
        uc.mem_write(SCRATCH, bytes([v]))
        return guest_call(r.m, lay["wish_put"], kit, TAG, SCRATCH, 1 if v else 0)

    def h_cell(buf):
        art = r.P.ascii_art(buf)
        rows = len(art)
        x0, x1, y0, y1 = H_BOX
        return "\n".join(line[x0:x1] for line in art[rows - y1:rows - y0])

    def rest(buf):
        """the page under the title bar with H's cell left out"""
        art = r.P.ascii_art(buf)
        rows = len(art)
        x0, x1, y0, y1 = H_BOX
        return [line[:x0] + line[x1:] if rows - y1 <= i < rows - y0 else line
                for i, line in enumerate(art)][UD.TITLE_ROWS:]

    UD.enter(r, "SEND")
    r.tap(UD.UP)
    r.tap(UD.UP)
    r.tap(UD.DOWN)
    g0 = r.settled()
    r.png(g0, "rev_0dB")
    rep["title"] = r.title()
    checks["1: H at 0 dB first: the playing kit has no BOOST field"] = field() is None
    r.turn(ENC_H, 1)
    g = r.settled()
    one = field()
    rep["field after one click"] = one
    checks["2: one click right: the knob 1, still 0 dB (H's cell as at the start)"] = one == 1 and h_cell(g) == h_cell(g0)
    r.turn(ENC_H, -1)
    r.settled()
    cells, fields = [h_cell(g0)], []
    for k in range(5):
        r.turn(ENC_H, 26)
        g = r.settled()
        r.png(g, f"rev_turn{k + 1}")
        fields.append(field())
        cells.append(h_cell(g))
        if k == 0:
            same_rest = rest(g) == rest(g0)
    rep["fields after each right turn of 26"] = fields
    rep["H cells"] = cells
    checks["2: five turns of 26 right: the knob 26, 52, 78, 104, 127 (held at the top)"] = fields == [26, 52, 78, 104, 127]
    checks["2: each step's H cell its own (0, +3, +6, +9, +12 dB), the top held"] = (
        len(set(cells[:5])) == 5 and cells[5] == cells[4])
    checks["2: the rest of the page as before the turn"] = same_rest
    for _ in range(6):                          # (26 a turn, as the turns right: 127 - 156 held at 0)
        r.turn(ENC_H, -26)
    g = r.settled()
    checks["3: left back to 0 dB: the field removed, H's cell as at the start"] = field() is None and h_cell(g) == cells[0]
    rc = put(52)
    g = r.settled()
    r.png(g, "rev_loaded_6dB")
    checks["4: a kit arriving with knob 52 (step 2) shows +6 dB as the turn drew it"] = rc == 0 and h_cell(g) == cells[2]
    put(0)
    r.settled()
    for _ in range(3):                          # TYPE (G) to FDN8 (emu_updown_pages: a click or two moves nothing)
        r.turn(ENC_G, 20)
    r.p.run_ticks(250)
    r.turn(ENC_H, 1)
    g = r.settled()
    r.png(g, "rev_fdn8_3dB")
    checks["5: TYPE FDN8: H still BOOST on page 1 (a click: the knob 1)"] = field() == 1
    flt = list(getattr(r.m.m, "faults", []))
    checks["no fault"] = not flt
    rep["faults"] = [repr(f)[:300] for f in flt]
    ok = all(checks.values())
    pathlib.Path(a.json).write_text(json.dumps({"ok": ok, "checks": checks, "report": rep}, indent=1))
    for k, v in checks.items():
        print(("PASS " if v else "FAIL ") + k)
    if ok:
        print("BOOST OK")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
