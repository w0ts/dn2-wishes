"""CMP3's ColdFire module on the Compressor page, in the ColdFire emulator, OS 1.12 (2.2.0; csrc/cmp3/module.c,
dnfw.cmp3.cfmod; docs/design/effects/digiwerk-stage2.md).

    python scripts/emu_cmp3_pages.py --build BUILD.syx --snapshot SNAP --stock-snapshot UI1200M --json OUT [--probe]

The module is built here for the build's own CF base key and put where the power-on loader puts a lone module
(cflamp.placed at the pool's start, its entry in the hook word cf_hook[HOOK_CMP3]); the loader's own handling of a kind 3
part is the loader-abi step's (emu_lamps_abi cf_run). The Compressor page is stock's MIXER page 1/5: FUNC + [MOD]
(emu_mix_overview.py). --probe prints what stock holds (the records' kit slots, the kit's words) and checks nothing.

Measured here (2026-12-28, the build's own snapshot): stock's records 150..159 name kit slots 60 61 62 63 64 65 65 66 67
and 69 (VOL), and the kit's FX words (the kit in use 0x800052A0, + 0x48E4 + 2 x slot, csrc/livectl/wedit.c) hold the
records' defaults there. A panel turn on page 1 moves its kit word as on stock 1.12 (check 8; measured 2026-12-28 on
stock, this build and with the module alike: A +16 then -16 from 32 gives 27). Stock's knob rest eats a first turn after
a pause: one small turn moves nothing, on stock too (the 12-28 note "a turn changes no kit word" was that). Check 6
writes page 1's THR into its word directly, as stock's setValue does; check 8 turns it. The MIXER's
title is not made by stock's page title routine (0x400177b2, whose exit ins.c ins_page_title hooks: on entering the
page the module's op 6 is called once, for the page left, "WaveTone (1/3)"), so with CMP3 page 1's title stays
stock's "Compressor (1/5)": CMP3 on the title needs a hook of its own (not built).

Checks:

1. without the module (the hook the stub): on the Compressor page a FUNC tap leaves the glass as it was;
2. with it: the page is known (the module saw THR's cell), page 1 is stock's glass byte for byte, and the records'
   slots are the module's (THR ATK REL MUP RAT SCS SCF MIX = 60..67);
3. a FUNC tap: page 2 (TYPE STCK), another: page 1 (STCK has no band pages);
4. on page 2, A turned right: TYPE CMP3, the references page 1's six values, ins_edits moved; FUNC taps step LOW MID
   HIGH and back to page 1, entered again stock's glass;
5. on LOW, RAT turned far up and down: held at 8 and 0; with FUNC held, a turn up: its default; ins_edits moved;
6. WORDS (op 5): MAGIC, XLO, XHI, the 18 values band + page 1 - reference (each held at its ends), SCF page 1's;
   page 1's THR raised by 10: every band's THR up by 10, held at 127;
7. NO on a band page: page 1; TYPE back to STCK: WORDS' first word 0, page 1 entered again stock's glass;
8. page 1's knobs are stock's: on stock 1.12 (--stock-snapshot, the control) A turned up and down moves THR's kit word;
   this build without the module the same change; on LOW with CMP3 the same turn moves LOW's THR and never the kit's
   word (the negative control); then on page 1 the same change as stock's, and WORDS' bands follow it.
"CMP3 PAGES OK" ends a pass.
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
sys.path.insert(0, str(HERE.parent / "test"))
UD = importlib.import_module("emu_updown_pages")
EM = importlib.import_module("emu_modulation")

KIT_NOW, KIT_FX0 = 0x800052A0, 0x48E4      # the kit in use; its FX words (csrc/livectl/wedit.c KIT_FX: + 2 x kit slot)
REC_BASE = 0x401F83A4                      # stock 1.12's records (dnfw.waverider.pages REC_BASE_STOCK): +4 its slot
RECORDS = (150, 151, 152, 153, 154, 155, 156, 157, 158)
SLOTS = (60, 61, 62, 63, 64, 65, 65, 66, 67)   # THR ATK REL MUP RAT SCS (156: SCS too) SCF MIX
SCRATCH = 0x46A30000                       # (emu_wishes.py's) a buffer: WORDS' 22 words
OP_WORDS = 5
MAGIC = 0x434D5033
ENC_A, ENC_B = 0, 1
THR, RAT = 0, 1                            # the module's knob order: THR RAT ATK REL MUP MIX
TURN_COUNTS = 16                           # a turn up, then down: stock's knob rest eats the first after a pause
KNOB_SLOT = (60, 64, 61, 62, 63, 67)
R_TYPE, R_BAND, R_REF = 0, 3, 21                # the record (dnfw.cmp3.design REC_TYPE, REC_BAND, REC_REF)


class Mod:
    """the module in the rig's memory, its state words, and the base's door to its record"""

    def __init__(self, r):
        from dnfw.cmp3 import cfmod
        from dnfw.cmp3 import design as D
        from dnfw.waverider import cflamp as CF
        self.r, self.CF, self.D = r, CF, D
        spec = json.loads(CF.SPEC.read_text())
        self.mod, self.link = cfmod.build(spec)
        self.pool = r.lay["cf_pool"][0]
        self.hook = r.lay["cf_hook"] + 4 * CF.HOOK_CMP3
        self.stub = r.lay["cf_stub"]
        self.entry = self.pool + dict(self.mod.hooks)[CF.HOOK_CMP3]
        self.ptr = spec["c_text_symbols"]["cmp3_ptr"]

    def put(self) -> None:
        self.r.m.uc.mem_write(self.pool, self.CF.placed(self.mod, self.pool))
        self.r.m.uc.mem_write(self.hook, struct.pack(">I", self.entry))

    def take(self) -> None:
        self.r.m.uc.mem_write(self.hook, struct.pack(">I", self.stub))

    def word(self, name: str) -> int:
        v = u32(self.r, self.pool + self.link[name] - self.CF.LINK)
        return v - (1 << 32) if v & 0x80000000 else v

    def call(self, fn: int, *args: int) -> int:
        from emu_erase import guest_call
        return guest_call(self.r.m, fn, *args)

    def record(self) -> bytes:
        return bytes(self.r.m.uc.mem_read(self.call(self.ptr, 0), self.D.REC_BYTES))

    def edits(self) -> int:
        return u32(self.r, self.call(self.ptr, 1))

    def words(self) -> list[int]:
        self.call(self.entry, OP_WORDS, SCRATCH, 0, 0)
        return list(struct.unpack(">22I", bytes(self.r.m.uc.mem_read(SCRATCH, 88))))


def u32(r, at: int) -> int:
    return struct.unpack(">I", bytes(r.m.uc.mem_read(at, 4)))[0]


def kit(r) -> int:
    return u32(r, KIT_NOW)


def kit_value(r, slot: int) -> int:
    return struct.unpack(">H", bytes(r.m.uc.mem_read(kit(r) + KIT_FX0 + 2 * slot, 2)))[0] >> 8


def kit_set(r, slot: int, v: int) -> None:
    r.m.uc.mem_write(kit(r) + KIT_FX0 + 2 * slot, struct.pack(">H", v << 8))


def func_mod(r) -> None:
    """FUNC + [MOD]: stock's MIXER, on the Compressor page (1/5) first (emu_mix_overview.py)"""
    r.down(UD.FUNC, 4)
    r.tap(UD.KEYS["MOD"])
    r.up(UD.FUNC, UD.AFTER_TICKS)


def compressor(r) -> bytes:
    """the Compressor page from the SYN page -> its glass, settled"""
    r.tap(UD.KEYS["SYN"])
    r.settled()
    func_mod(r)
    return r.settled()


def func_tap(r) -> bytes:
    r.tap(UD.FUNC)
    return r.settled()


def model(rec: bytes, p1: list[int], scf: int) -> list[int]:
    """WORDS as the design gives them (dnfw.cmp3.design.effective, the DSP side's rule), in PAR_NAMES' order"""
    from dnfw.cmp3 import design as D
    eff = D.effective(rec, {**dict(zip(D.BAND_KNOBS, p1)), "SCF": scf})
    return [MAGIC if rec[R_TYPE] == 1 else 0] + [eff[n] for n in D.PAR_NAMES[1:]]


def page1(r) -> list[int]:
    return [kit_value(r, s) for s in KNOB_SLOT]


def run_checks(r, m: Mod) -> None:
    def title_rows() -> list[str]:
        return r.title().splitlines()

    m.take()
    stock = compressor(r)
    stock_title = title_rows()
    EM.check("without the module: a FUNC tap on the Compressor page leaves the glass as it was", func_tap(r) == stock)
    m.put()
    g = compressor(r)
    EM.check("with the module: the Compressor page is known (THR's cell seen), on page 1",
             m.word("seen") == 1 and m.word("page") == 0, f"seen {m.word('seen')} page {m.word('page')}")
    EM.check("... page 1 is stock's glass, byte for byte", g == stock)
    slots = [u32(r, REC_BASE + 60 * i + 4) for i in RECORDS]
    EM.check("stock's records 150..158 name the module's kit slots", slots == list(SLOTS), f"{slots}")

    EM.check("a FUNC tap: page 2 (TYPE)", func_tap(r) != stock and m.word("page") == 2, f"page {m.word('page')}")
    EM.check("... with STCK another tap: page 1", func_tap(r) == stock and m.word("page") == 0, f"page {m.word('page')}")
    func_tap(r)
    e0, p1 = m.edits(), page1(r)
    r.turn(ENC_A, 1)
    r.settled()
    rec = m.record()
    EM.check("page 2, A turned right: TYPE CMP3, the references page 1's values, ins_edits moved",
             rec[R_TYPE] == 1 and list(rec[R_REF:R_REF + 6]) == p1 and m.edits() > e0,
             f"type {rec[R_TYPE]} refs {list(rec[R_REF:R_REF + 6])} page 1 {p1} edits {e0}->{m.edits()}")
    pages = []
    for _ in range(4):
        func_tap(r)
        pages.append(m.word("page"))
    EM.check("FUNC taps: LOW MID HIGH, then page 1", pages == [3, 4, 5, 0], f"{pages}")
    g = compressor(r)                           # (page 1 as on entering it: stock's title slides away later)
    EM.check("with CMP3, page 1 entered again: stock's glass (its title too: see the module's doc), page 1",
             g == stock and m.word("page") == 0, f"page {m.word('page')}")

    func_tap(r)                                 # TYPE
    func_tap(r)                                 # LOW
    i = R_BAND + RAT
    r.turn(ENC_B, 30)
    r.settled()
    hi = m.record()[i]
    r.turn(ENC_B, -40)
    r.settled()
    lo = m.record()[i]
    e0 = m.edits()
    r.down(UD.FUNC, 4)
    r.turn(ENC_B, 1)
    r.up(UD.FUNC, UD.AFTER_TICKS)
    r.settled()
    d = m.record()[i]
    EM.check("LOW's RAT: held at 8 and 0; FUNC + a turn up: its default; ins_edits moved",
             (hi, lo, d) == (8, 0, m.D.record_defaults()[i]) and m.edits() > e0 and m.word("page") == 3,
             f"{hi} {lo} {d} (default {m.D.record_defaults()[i]}) page {m.word('page')}")

    rec, p1 = m.record(), page1(r)
    want = model(rec, p1, kit_value(r, 66))
    got = m.words()
    EM.check("WORDS: MAGIC, XLO, XHI, band + page 1 - reference, SCF", got == want, f"{got} != {want}")
    kit_set(r, KNOB_SLOT[THR], min(127, p1[THR] + 10))
    p1b = page1(r)
    got = m.words()
    EM.check("page 1's THR + 10: every band's THR moved with it, held at 127",
             got == model(rec, p1b, kit_value(r, 66)) and p1b[THR] != p1[THR], f"{got}")
    kit_set(r, KNOB_SLOT[THR], p1[THR])

    r.tap(UD.NO)
    r.settled()
    EM.check("NO on a band page: page 1", m.word("page") == 0, f"page {m.word('page')}")
    func_tap(r)
    r.turn(ENC_A, -1)
    r.settled()
    func_tap(r)
    g = compressor(r)
    r.png(stock, "stock_page1")
    r.png(g, "stck_again_page1")
    rows = [i for i, (x, y) in enumerate(zip(r.P.ascii_art(g), r.P.ascii_art(stock))) if x != y]
    EM.check("TYPE back to STCK: WORDS' first word 0, page 1", m.words()[0] == 0 and m.word("page") == 0,
             f"magic {m.words()[0]:#x} page {m.word('page')}")
    EM.check("... entered again: its title and glass stock's", title_rows() == stock_title and g == stock,
             f"rows differing {rows}")


def page1_turn(r, enc: int) -> int:
    """the Compressor page entered, knob ENC turned up then down by TURN_COUNTS -> the change of its kit word"""
    compressor(r)
    return turned(r, enc)


def turned(r, enc: int) -> int:
    """knob ENC turned up then down by TURN_COUNTS where the page is -> the change of page 1's kit word under it"""
    slot = KNOB_SLOT[enc]
    w0 = kit_value(r, slot)
    for d in (TURN_COUNTS, -TURN_COUNTS):
        r.turn(enc, d)
        r.settled()
    return kit_value(r, slot) - w0


def run_turns(r, m: Mod, stock_r) -> None:
    """8. page 1's knobs are stock's: a panel turn moves the kit's word as on stock 1.12, WORDS follow it; on a band page
    the same turn moves the band's value and never the kit's word (the negative control)"""
    want = page1_turn(stock_r, ENC_A)
    EM.check("stock 1.12, the Compressor page: A turned moves THR's kit word (the harness's turns reach stock's knob)",
             want != 0, f"change {want}")
    m.take()
    got = page1_turn(r, ENC_A)
    EM.check("this build without the module: the same turn, the same change", got == want, f"{got} != {want}")
    m.put()
    compressor(r)
    func_tap(r)                                 # TYPE
    r.turn(ENC_A, 1)                            # CMP3
    r.settled()
    func_tap(r)                                 # LOW
    i = R_BAND + THR
    band, e0, w0 = [m.record()[i]], m.edits(), kit_value(r, KNOB_SLOT[THR])
    for d in (TURN_COUNTS, -TURN_COUNTS):       # (the module takes every count: up, then back where it was)
        r.turn(ENC_A, d)
        r.settled()
        band.append(m.record()[i])
    moved = kit_value(r, KNOB_SLOT[THR]) - w0
    EM.check("on LOW, the same turn: THR's kit word unchanged, LOW's THR up by the counts and back, ins_edits moved",
             moved == 0 and band == [band[0], min(127, band[0] + TURN_COUNTS), band[0]] and m.edits() > e0
             and m.word("page") == 3,
             f"kit word change {moved}, LOW THR {band}, edits {e0}->{m.edits()}, page {m.word('page')}")
    r.tap(UD.NO)
    r.settled()
    rec, p0 = m.record(), page1(r)
    got = turned(r, ENC_A)
    p1, words = page1(r), m.words()
    EM.check("with CMP3, page 1: the same turn, the same change of THR's kit word, WORDS' bands follow it",
             got == want and m.word("page") == 0 and words == model(rec, p1, kit_value(r, 66))
             and words != model(rec, p0, kit_value(r, 66)),
             f"change {got} (stock's {want}), page {m.word('page')}, WORDS {words}")
    func_tap(r)
    r.turn(ENC_A, -1)                           # TYPE back to STCK
    r.settled()


def probe(r, m: Mod) -> dict:
    """what stock holds: the records' kit slots, the kit's words 60..69, and the titles the page title routine makes"""
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    titles: list[str] = []

    def on_mod(uc_, _a, _s, _u):               # the module's op 6 (ins.c ins_page_title, at stock's 0x400177b2 exit)
        sp = uc_.reg_read(K.UC_M68K_REG_A7)
        op, sa = struct.unpack(">II", bytes(uc_.mem_read(sp + 4, 8)))
        if op == 6:
            tp = u32(r, sa)
            titles.append(bytes(uc_.mem_read(tp, 24)).split(bytes(1))[0].decode("latin-1") if 0x40000000 <= tp < 0x48000000
                          else hex(tp))
    r.m.uc.hook_add(UC_HOOK_CODE, on_mod, begin=m.entry, end=m.entry)
    m.put()
    compressor(r)
    return {"seen": m.word("seen"), "kit": hex(kit(r)), "titles_made": titles,
            "records": {i: u32(r, REC_BASE + 60 * i + 4) for i in range(150, 160)},
            "kit_words": {s_: kit_value(r, s_) for s_ in range(60, 70)}}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", required=True)
    p.add_argument("--stock-snapshot", required=True, help="stock 1.12 booted to its UI (ui1200M.snap): check 8's control")
    p.add_argument("--probe", action="store_true")
    a = p.parse_args()
    r = UD.Rig(a)
    m = Mod(r)
    if a.probe:
        out = probe(r, m)
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
        print(json.dumps(out, indent=1))
        print("PROBE DONE")
        return 0
    run_checks(r, m)
    stock_r = UD.Rig(argparse.Namespace(build=None, snapshot=a.stock_snapshot,
                                        json=str(pathlib.Path(a.json).with_name("cmp3pages_stock.json"))))
    run_turns(r, m, stock_r)
    pathlib.Path(a.json).write_text(json.dumps({"fails": EM.FAILS}, indent=1))
    print("CMP3 PAGES OK" if not EM.FAILS else f"CMP3 PAGES FAILED: {len(EM.FAILS)}")
    return 0 if not EM.FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
