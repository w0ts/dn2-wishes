"""The Waverider mod: it applies to stock 1.11, refuses anything else, reproduces
the compose it was generated from, and its edits say what they say.

`scripts/gen_waverider_code.py` writes the SPEC from `dnfw.waverider.coldfire`
and refuses unless replaying it gives the compose output byte for byte; what is
asserted here is that the shipped JSON still does, and what the data means.
`scripts/emu_waverider_menu.py` is the behavioural evidence (MACHINE SEL, the
SYN page, the frame), `scripts/sharc_waverider_m5.py` the DSP's.
"""

from dnfw.sampler import machines as SMB
import pathlib
import struct

import pytest

from dnfw.mods import ModError, check_compatible
from dnfw.mods import platform, waverider
from dnfw.waverider import coldfire as CF
from dnfw.mnm import machines as MM_

ROOT = pathlib.Path(__file__).resolve().parent.parent
STOCK_111 = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip"  # the shipping build targets 1.12 (docs/design/system/os112-port.md)
BASE = waverider.BASE


@pytest.fixture(scope="module")
def dn2_111():
    if not STOCK_111.exists():
        pytest.skip("Digitone II 1.12 is not in 00_Resources")
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    return load(read_image(STOCK_111))


@pytest.fixture(scope="module")
def stock(dn2_111):
    return dn2_111.container.find(3).unpack()


@pytest.fixture(scope="module")
def applied(dn2_111):
    return waverider.apply(dn2_111)


def at(content: bytes, va: int, n: int) -> bytes:
    return bytes(content[va - BASE:va - BASE + n])


def long_at(content: bytes, va: int) -> int:
    return struct.unpack(">I", at(content, va, 4))[0]


def test_applies_to_both_sections(applied, dn2_111):
    assert set(applied.payloads) == {3, 7}
    # MAIN OS: the stock image, plus the platform area carrying the M7 pages chunk and,
    # since W5, the wave display's chunk, and from PING P2 to v0.44, PING's FLTR-list chunk
    main, chunks = platform.split(applied.payloads[3])
    assert len(main) == len(dn2_111.container.find(3).unpack())
    # pages, the page renderer (its own chunk since v0.13), machines (the wave display
    # chunk went with Waverider, v0.11; PING's with PING, v0.45); v0.20: and, when the owner's MD OS is
    # there, the Machinedrum's screen graphics (copied to RAM, never run: no init entry);
    # v0.26: and the tables the ColdFire sends the DSP at power-on (dnfw.mods.waverider._tables)
    from dnfw.md import rom as md_rom
    want = 5 if md_rom.available() else 3
    # 2026-11-10: and, with the A2 filters, their FLTR-list chunk (dnfw.engines.analog2.filters.coldfire)
    want += "flt_chunk" in waverider.SPEC
    # v0.37: and the start-up animation: the stamp's code and its frames (ANIZ); v0.39: and
    # the mod's version label over its last frame (ANZL)
    kinds = [kind for kind, _ in chunks]
    # v0.70: and w-winter's arpscale and degreetranspose, a CODE chunk each (src/dnfw/mods/inkey.py)
    from dnfw.mods import inkey
    assert sorted(kinds) == sorted([platform.area.CODE] * (want + 1 + len(inkey.chunks())) + [b"ANIZ", b"ANZL"])
    assert len(applied.payloads[7]) > len(dn2_111.container.find(7).unpack())


def test_the_sample_link_hooks_call_into_the_renderer_chunk(applied, stock):
    # v0.14: the SysEx router jsr's into the C chunk, and replays exactly the stock lea it
    # displaced; v0.20: the frame builder is stock again (its words 2650.. are the DSP's
    # per-track routing: writing them made the stock voices buzz)
    main = applied.payloads[3]
    c = waverider.SPEC["c_chunk"]
    lo, hi = c["load"], c["load"] + len(bytes.fromhex(c["code"]))
    assert at(main, CF.LINK_FEED_SITE, 6) == at(stock, CF.LINK_FEED_SITE, 6) == CF.LINK_FEED_STOCK
    for site, stock_bytes, sym in ((CF.LINK_RX_SITE, CF.LINK_RX_STOCK, "smp_rx_hook"),):
        assert at(stock, site, 6) == stock_bytes
        assert at(main, site, 2) == bytes.fromhex("4eb9")
        target = long_at(main, site + 2)
        assert lo <= target < hi, hex(target)
        # the hook replays the displaced lea and returns
        code = _chunked(target, 64)
        assert stock_bytes in code and bytes.fromhex("4e75") in code[code.index(stock_bytes):]


def test_the_fast_link_hook_replays_the_isr_instructions(applied, stock):
    # v0.16: the SSI ISR's 8 bytes at TDM_SITE become jsr smp_tdm_hook ; nop, and the
    # hook ends with the two instructions it displaced, then rts
    main = applied.payloads[3]
    assert at(stock, CF.TDM_SITE, 8) == CF.TDM_STOCK
    assert at(main, CF.TDM_SITE, 2) == bytes.fromhex("4eb9")
    assert at(main, CF.TDM_SITE + 6, 2) == bytes.fromhex("4e71")
    # (2026-11-11: the system meter's and the profiler's few words come first, so the hook is longer than 64 B;
    # it still ends with the two instructions it displaced, then rts)
    code = _chunked(long_at(main, CF.TDM_SITE + 2), 128)
    assert CF.TDM_STOCK + bytes.fromhex("4e75") in code


def _chunked(va: int, n: int) -> bytes:
    """N bytes at VA from the RAM chunks the mod loads (the machines chunk holds the
    name table, the attribute rows and the list since RESONATOR)."""
    for name in ("machines_chunk", "chunk", "c_chunk"):              # (v0.45: ping_chunk gone)
        c = waverider.SPEC[name]
        code = bytes.fromhex(c["code"])
        if c["load"] <= va and va + n <= c["load"] + len(code):
            return code[va - c["load"]:va - c["load"] + n]
    raise AssertionError(f"{va:#x} is in no chunk")


def _clong(va: int) -> int:
    return struct.unpack(">I", _chunked(va, 4))[0]


def test_the_list_offers_our_machines_then_the_sample_machines_before_midi(applied):
    main = applied.payloads[3]
    begin = long_at(main, CF.LIST_BEGIN + 2)
    end = long_at(main, CF.LIST_END + 2)
    types = [_clong(a) for a in range(begin, end, 4)]
    # v0.15: the five sample machines in the Digitakt II's order (v0.13: ONESHOT, GRID)
    # v0.26: the Monomachine's machines after PERC (6, 7, then 14..)
    from dnfw.mnm import machines as MM
    # v0.19: SLICE before GRID; v0.44: BOUNCE (17) last of the sample machines
    assert types == [0, 2, 1, 3, 5, *MM.LIST_TYPES, 8, 9, 10, 11, 13, 12, *([17] if SMB.BOUNCE_LISTED else []), 4]
    n = 4 * len(types)
    assert at(main, CF.LIST_ALLOC, 4) == bytes.fromhex("4878") + n.to_bytes(2, "big")   # v0.19: 14 longs
    assert at(main, CF.LIST_CAP, 4) == bytes.fromhex("41e8") + n.to_bytes(2, "big")


def test_rows_5_to_12_of_the_name_table(applied):
    main = applied.payloads[3]
    table = long_at(main, 0x400DC4A8)
    # v0.26: 6, 7 (and 14..) the Monomachine's machines (RESONATOR's and CZ's until v0.25)
    assert CF.MACHINE_NAMES[5] == ("Perc", "PRC") and CF.MACHINE_NAMES[13] == ("Slice", "SLC")
    # the Monomachine's five back on 2026-11-11 (removed 2026-11-08, reserved meanwhile), the same day one machine,
    # MONOMACHINE, on 6 (its engine on page 1 H); 7, 14, 15, 16 reserved
    assert CF.MACHINE_NAMES[6] == ("Monomachine", "MNM") and CF.MACHINE_NAMES[7] == MM_.REMOVED_NAMES
    assert all(CF.MACHINE_NAMES[t] == MM_.REMOVED_NAMES for t in (7, 14, 15, 16))
    # ours in MACHINE SEL (MONOMACHINE 6; since 2026-11-18 JUNO 50, ANALOG2 51, DRONE 52, SOPHIE 53, TB303 54, PLAITS
    # 55; upstream's FM+ 18..20, v0.59); BOUNCE (17) as upstream lists it (v0.47: hidden); 21..49 reserved (Removed)
    from dnfw.mnm import machines as MM
    assert all(t in CF.LIST_NEW for t in MM.TYPES) and not any(t in CF.LIST_NEW for t in MM.RESERVED)
    assert (SMB.BOUNCE_TYPE in CF.LIST_NEW) == SMB.BOUNCE_LISTED
    for row in CF.NEW_TYPES:
        lo, sh = (n.encode() + b"\0" for n in CF.MACHINE_NAMES[row])
        long_ptr, short_ptr = _clong(table + 12 * row), _clong(table + 12 * row + 4)
        assert _chunked(long_ptr, len(lo)) == lo and _chunked(short_ptr, len(sh)) == sh
    for bound in (0x400DC496, 0x400DC4BC, 0x400DC4E2):
        assert at(main, bound, 2) == bytes([0x72, CF.TYPES_LAST])    # rows to TYPES_LAST (v0.19: 13)


def test_attribute_rows_5_to_12_are_wavetones(applied, stock):
    main = applied.payloads[3]
    rows = long_at(main, 0x400DC2CC)
    assert _chunked(rows, 20) == at(stock, CF.ATTR_STOCK_VA, 20)
    for row in CF.NEW_TYPES:
        assert _chunked(rows + 4 * row, 4) == at(stock, CF.ATTR_STOCK_VA + 4, 4)
    assert at(main, 0x400DC300, 2) == bytes([0x74, CF.TYPES_LAST])   # v0.19: to 13 (v0.26: TYPES_LAST)


def test_the_stored_sound_load_keeps_types_5_to_12(applied):
    # 2026-11-11: the bound is replayed by the wishes record's load stub, which owns the site (csrc/wishes/hooks.S)
    main = applied.payloads[3]
    assert at(main, CF.WISH_LOAD_SITE, 2) == bytes.fromhex("4ef9")
    stub = long_at(main, CF.WISH_LOAD_SITE + 2)
    assert stub == waverider.SPEC["layout"]["wish_load_stub"]
    c = waverider.SPEC["c_chunk"]
    code, at_ = bytes.fromhex(c["code"]), waverider.SPEC["layout"]["wish_load_displaced"] - c["load"]
    assert code[at_:at_ + 6] == bytes.fromhex("712a001c") + bytes([0x74, CF.TYPES_LAST + 2])   # v0.19: 13 SLICE kept


def test_the_group_function_gives_the_sample_machines_their_own_section(applied):
    # run the rewritten 0x40059274 on every type: synths 1, MIDI 2, 5 to 7 3, the sample
    # machines 8 to 12 4 (v0.13), else 0
    main = applied.payloads[3]
    code = at(main, CF.GROUP_FN, len(CF.GROUP_STOCK))
    got = {t: _run_group(code, t) for t in (-1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 12, 13, 14, 16, 100)}
    assert got == {-1: 0, 0: 1, 1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 3, 7: 3, 8: 4, 9: 4, 12: 4,
                   13: 4, 14: 3, 16: 3, 100: 3}             # v0.19: 13 SLICE; v0.26: 14.. ours (3)


def _run_group(code: bytes, t: int) -> int:
    """A reading of the group function's own bytes, instruction by instruction -- the
    handful of opcodes it is made of, and nothing else (anything else fails)."""
    d0, d1, pc = 0, 0, 0
    n = z = c = False
    while True:
        op = struct.unpack_from(">H", code, pc)[0]
        if op == 0x222F:                                  # move.l %sp@(d16),%d1
            d1 = t & 0xFFFFFFFF
            n, z = t < 0, t == 0
            pc += 4
        elif op & 0xFF00 == 0x7000:                       # moveq #k,%d0: N, Z set; C cleared
            d0 = op & 0xFF
            n, z, c = bool(d0 & 0x80), d0 == 0, False
            pc += 2
        elif op == 0x4A81:                                # tst.l %d1: N, Z set; C cleared
            n, z, c = bool(d1 & 0x80000000), d1 == 0, False
            pc += 2
        elif op & 0xF1FF == 0x5181:                       # subq.l #k,%d1
            k = (op >> 9) & 7 or 8
            c, d1 = d1 < k, (d1 - k) & 0xFFFFFFFF
            z = d1 == 0
            pc += 2
        elif op == 0x4E75:                                # rts
            return d0 & 0xFF
        elif op >> 8 in (0x6D, 0x67, 0x65, 0x63):        # blt, beq, bcs, bls (.s)
            take = {0x6D: n, 0x67: z, 0x65: c, 0x63: c or z}[op >> 8]
            disp = (op & 0xFF) - 256 if op & 0x80 else op & 0xFF
            pc += 2 + (disp if take else 0)
        else:
            raise AssertionError(f"unexpected opcode {op:04x} at +{pc}")


def test_machine_sel_asks_for_the_real_type(applied, stock):
    # MACHINE SEL marks and places its cursor on 0x4003134e(model, track), which ends in
    # a tail jump to getMachineType(track). That jump must reach raw_track (the real type),
    # not the canonicalising getMachineType: otherwise YES on WAVERIDER marks WAVETONE.
    main = applied.payloads[3]
    raw = waverider.SPEC["layout"]["raw_track"]
    assert at(stock, CF.MODEL_TRACK_TYPE_JMP, 6) == bytes.fromhex("4ef94004b7f2")
    assert at(main, CF.MODEL_TRACK_TYPE_JMP, 6) == bytes.fromhex("4ef9") + struct.pack(">I", raw)
    for site in (0x4005A5C6, 0x4005A632, 0x4005A9C8, 0x4005B6C2):     # MACHINE SEL's callers
        assert at(main, site, 6) == bytes.fromhex("4eb94003134e")
    # ... and raw_track is still the stock getMachineType's body, reading sound+0xDE
    assert _chunked(raw, 4) == bytes.fromhex("2f0a246f")


def test_every_edit_replaces_stock_bytes(stock):
    for e in waverider.SPEC["edits"]:
        assert at(stock, e["va"], len(e["stock"]) // 2).hex() == e["stock"], e["what"]
    for g in waverider.SPEC["guards"]:
        assert at(stock, g["va"], len(g["bytes"]) // 2).hex() == g["bytes"], g["what"]


def test_nothing_is_written_outside_its_extents(applied, stock, dn2_111):
    main = applied.payloads[3]
    spans = [(e.start, e.end) for e in waverider.extents(dn2_111) if e.section == 3]
    for i in range(len(stock)):
        if stock[i] != main[i]:
            assert any(s <= i < t for s, t in spans), f"{BASE + i:#010x} is outside every extent"


def test_the_machines_chunk_fits_between_pings_and_the_runtime():
    c = waverider.SPEC["machines_chunk"]
    assert c["load"] == CF.MCHUNK and c["load"] + len(bytes.fromhex(c["code"])) <= CF.MCHUNK_END


def test_refuses_an_image_already_modified(dn2_111):
    main = bytearray(dn2_111.container.find(3).unpack())
    main[CF.LOAD_BOUND - BASE + 1] = 9
    with pytest.raises(ModError):
        waverider._main_os(bytes(main))


def test_extents_do_not_overlap_each_other(dn2_111):
    found = waverider.extents(dn2_111)
    for i, a in enumerate(found):
        for b in found[i + 1:]:
            assert not a.overlaps(b), (a, b)
    assert check_compatible([("waverider", found)]) == []


def test_the_json_reproduces_the_compose(stock, monkeypatch):
    from dnfw import modversion
    from dnfw.patch.assemble import assemble, available
    from dnfw.waverider import cpage
    if not (available() and cpage.available()):
        pytest.skip("no m68k assembler or GCC")
    monkeypatch.setenv(modversion.DATE_ENV, waverider.SPEC["mod_date"])     # the recorded source date (2026-11-26)
    built = CF.compose(stock, assemble, cpage.compile_page)
    content = bytearray(stock)
    for e in waverider.SPEC["edits"]:
        new = bytes.fromhex(e["new"])
        content[e["va"] - BASE:e["va"] - BASE + len(new)] = new
    assert bytes(content) == built["content"]


def _edit(va):
    return next(e for e in waverider.SPEC["edits"] if e["va"] == va)


def test_the_setter_hook_writes_where_stock_wrote():
    # v0.15: the parameter setter's write goes through smp_quant_hook, which must end in
    # stock's own store (move.w %d3,0x14(%a0,%d2.l*2): 31 83 2a 14) and return; a store
    # at a different displacement would write the wrong slot of every sound edited
    e = _edit(CF.QUANT_SITE)
    assert bytes.fromhex(e["stock"]) == CF.QUANT_STOCK
    new = bytes.fromhex(e["new"])
    assert new[:2] == bytes.fromhex("4eb9")
    code = _chunked(struct.unpack(">I", new[2:6])[0], 64)
    tail = code.index(bytes.fromhex("2040" "31832a14"))          # movea.l %d0,%a0 ; the store
    assert code[tail + 6:tail + 8] == bytes.fromhex("4e75")


def test_the_key_handler_slot_points_into_the_renderer_and_stock_is_kept():
    e = _edit(CF.KEY_SLOT)
    assert struct.unpack(">I", bytes.fromhex(e["stock"]))[0] == CF.KEY_STOCK
    target = struct.unpack(">I", bytes.fromhex(e["new"]))[0]
    code = _chunked(target, 256)
    assert struct.pack(">I", CF.KEY_STOCK) in code          # smp_key calls stock's handler


def test_the_recorder_screen_hooks_replace_exactly_the_stock_calls():
    # v0.22: the UI loop's queue receive and screen draw become jsr's into the renderer
    # chunk (which call stock's own: 0x40001928, 0x4011d60a); FUNC + VOICE's branch of the
    # key handler becomes jsr rec_combo + bra to the handler's common exit
    c = waverider.SPEC["c_chunk"]
    lo, hi = c["load"], c["load"] + len(bytes.fromhex(c["code"]))
    for site, stock_bytes, called in ((CF.UI_POP_SITE, CF.UI_POP_STOCK, 0x40001928),
                                      (CF.SCREEN_SITE, CF.SCREEN_STOCK, 0x4011D60A)):
        e = _edit(site)
        assert bytes.fromhex(e["stock"]) == stock_bytes
        new = bytes.fromhex(e["new"])
        assert new[:2] == bytes.fromhex("4eb9") and len(new) == 6
        target = struct.unpack(">I", new[2:])[0]
        assert lo <= target < hi
        assert struct.pack(">I", called) in _chunked(target, 192)   # (2026-11-18: wr_screen's calls before it: 128 B was just short)
    e = _edit(CF.REC_COMBO_SITE)
    assert bytes.fromhex(e["stock"]) == CF.REC_COMBO_STOCK
    new = bytes.fromhex(e["new"])
    assert len(new) == len(CF.REC_COMBO_STOCK) and new[:2] == bytes.fromhex("4eb9") and new[6:8] == bytes.fromhex("6000")
    assert lo <= struct.unpack(">I", new[2:6])[0] < hi
    assert CF.REC_COMBO_SITE + 8 + struct.unpack(">h", new[8:10])[0] == CF.REC_COMBO_EXIT


def test_the_lfo_list_asks_mod_mask_hook_which_asks_stock():
    # 2026-11-11: the lookup goes to hooks.S's mod_mask_hook (csrc/modulation), which passes the
    # builder's want (60(%sp)) to mod_lfo_mask; that asks page.c's wr_lfo_mask, which asks stock
    e = _edit(CF.LFO_MASK_LEA + 2)
    assert struct.unpack(">I", bytes.fromhex(e["stock"]))[0] == CF.LFO_MASK_STOCK
    target = struct.unpack(">I", bytes.fromhex(e["new"]))[0]
    lay = waverider.SPEC["layout"]
    assert target == lay["mod_mask_hook"]
    hook = _chunked(target, 18)
    assert hook[:4] == bytes.fromhex("2f2f003c")                   # move.l 60(%sp),-(%sp): want
    assert bytes.fromhex("4eb9") + struct.pack(">I", lay["mod_lfo_mask"]) in hook
    assert struct.pack(">I", CF.LFO_MASK_STOCK) in bytes.fromhex(waverider.SPEC["c_chunk"]["code"])


def test_trk_clear_reads_the_real_machine():
    # v0.22: TRK + CLEAR's getMachineType call is one of the identity sites
    assert any(va == 0x40071EB6 for va, _op, _w in CF.IDENTITY_SITES)


def test_v023_keyboard_notes_ask_slc_keynotes_which_asks_stock():
    # the KeyboardView's call for a trig key's notes goes to slc_keynotes (slice.c), which
    # gives slice k's note on a SLICE track and otherwise calls stock's 0x40034460
    c = waverider.SPEC["c_chunk"]
    lo, hi = c["load"], c["load"] + len(bytes.fromhex(c["code"]))
    e = _edit(CF.KEYNOTES_SITE)
    assert bytes.fromhex(e["stock"]) == CF.KEYNOTES_STOCK
    new = bytes.fromhex(e["new"])
    assert new[:2] == bytes.fromhex("4eb9") and len(new) == 6
    target = struct.unpack(">I", new[2:])[0]
    assert lo <= target < hi
    # v0.90: the slices-fold rule (fold_slot, inlined) comes before stock's call: a wider window
    assert struct.pack(">I", 0x40034460) in _chunked(target, 1024)


def test_v039_the_startup_animation_chunk_is_his_frames():
    """dnfw.bootanim: s!Rwa²'s 38 frames read bit for bit (v0.39: his own 44 PBM frames, 37..43
    one picture kept once) at his timing (160 ms, then 80 ms each, the last held). v0.64 (the
    image was full; room for the keyboard HOLD): every other one of his 37 moving frames ships
    (0, 2, .. 36) at 160 ms each, then his last, held: each shipped frame is his, bit for bit,
    and the last starts when his did (the same length). The ANIZ chunk decodes (as the stamp
    walks it) to the shipped frames; its table maps the 175 intro frames onto them in order,
    every one shown, the last held; it is small (the 2 MiB USB limit)"""
    import json
    from dnfw import bootanim as A
    from dnfw.mods import bootscreen as B
    his = A.frames_pixels()
    assert len(his) == 38
    assert A.SOURCE_DURATIONS_MS == (160,) + (80,) * 36 + (560,) and sum(A.SOURCE_DURATIONS_MS) == 3600
    assert A.SHIPPED == tuple(range(0, 37, 2)) + (37,)
    n = len(A.SHIPPED)
    assert n == 20 and A.DURATIONS_MS == (160,) * (n - 1) + (560,)
    assert sum(A.DURATIONS_MS[:-1]) == sum(A.SOURCE_DURATIONS_MS[:-1])     # his last frame on time
    c = A.chunk()
    ims = A.images()
    assert ims == [B.image_from_pixels({(x, A.H - 1 - y) for x, y in his[k]}) for k in A.SHIPPED]
    assert A.decode(c) == ims
    t = A.table()
    assert len(t) == A.INTRO_FRAMES
    assert list(t) == sorted(t) and set(t) == set(range(n)) and t[-1] == n - 1
    assert len(c) < 8192
    doc = json.loads(A.SOURCE.read_text())
    assert doc["by"] == "s!Rwa²" and doc["frames"] == 38


def test_v037_the_build_hooks_the_intro_once_with_the_stamp():
    """the waverider mod's MAIN OS: the intro routine's first 8 bytes jump to the boot-screen
    stamp; the stamp's CODE chunk and the ANIZ chunk are in the platform area"""
    import struct
    from dnfw.mods import bootscreen as B, waverider as W
    spec, aniz = W._boot()
    from dnfw import bootanim as A
    assert spec is B.SPEC and aniz.startswith(struct.pack(">I", len(A.SHIPPED)))
    assert spec["aniz_chunk"] == "ANIZ"
    ext = [e for e in W.extents() if "intro hook" in e.what]
    assert len(ext) == 1 and ext[0].length == 8


def test_v039_the_mod_version_comes_from_VERSION_and_fails_when_bad(tmp_path, monkeypatch):
    """dnfw.modversion: VERSION (one line, DIGITS.DIGITS[.DIGITS]) read at compose time; a missing or
    malformed file stops the build; the C renderer gets it as MOD_VERSION"""
    import pytest
    from dnfw import modversion as M
    v = M.mod_version()
    monkeypatch.setenv(M.DATE_ENV, "2026-11-26")
    assert v == (M.FILE.read_text().strip())
    assert M.c_define() == f'#define MOD_VERSION "{v}"\n#define MOD_DATE "2026-11-26"\n#define MOD_MMDD "11-26"\n'
    for good in ("0.39", "0.62.5\n"):                  # 2026-11-19: a release on an upstream base, X.Y.Z
        f = tmp_path / "VERSION"
        f.write_text(good)
        monkeypatch.setattr(M, "FILE", f)
        assert M.mod_version() == good.strip()
    for bad in ("", "v0.39", "0.39 beta", "0.39\n\n", "1", "0.62.5.1", "0.62."):
        f = tmp_path / "VERSION"
        f.write_text(bad)
        monkeypatch.setattr(M, "FILE", f)
        with pytest.raises(M.VersionError):
            M.mod_version()
    monkeypatch.setattr(M, "FILE", tmp_path / "missing")
    with pytest.raises(M.VersionError):
        M.mod_version()


def test_the_source_date_is_YYYY_MM_DD_from_the_environment_or_refused(monkeypatch):
    """2026-11-26: dnfw.modversion.mod_date, the source commit's date compiled beside the version (MOD_DATE): taken
    from DNFW_MOD_DATE (the code generator's --check sets the recorded one); 2026-11-28 (the boot screen's line 2):
    checked as YYYY-MM-DD"""
    import pytest
    from dnfw import modversion as M
    for good in ("2026-01-01", "2026-11-26", "2027-12-31"):
        monkeypatch.setenv(M.DATE_ENV, good)
        assert M.mod_date() == good
    for bad in ("", "11-26", "2026-13-01", "2026-11-32", "26-11-26", "2026/11/26", "2026-11-26 "):
        monkeypatch.setenv(M.DATE_ENV, bad)
        with pytest.raises(M.VersionError):
            M.mod_date()


def test_the_build_names_itself_with_version_and_date():
    """2026-11-26: the C chunk carries 'MTNM' + "WISHES <VERSION> <MM-DD>" (csrc/multitone/guestbar.c), the name
    scripts/mt_cli.py install gives the slot by default; 2026-11-28: and 'MTGL' + its own boot lines, "WISHES" and
    "<VERSION> <YYYY-MM-DD>" (the guest's boot screen); the generated code records the date it was compiled with"""
    import json
    from dnfw import modversion as M
    spec = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
    code = bytes.fromhex(spec["c_chunk"]["code"])
    at = code.find(b"MTNM")
    want = f"WISHES {M.mod_version()} {spec['mod_date'][5:]}".encode()
    assert at >= 0 and code[at + 4:at + 32] == want.ljust(28, b"\0")
    at = code.find(b"MTGL")
    lines = b"WISHES".ljust(12, b"\0") + f"{M.mod_version()} {spec['mod_date']}".encode().ljust(24, b"\0")
    assert at >= 0 and code[at + 4:at + 40] == lines


def test_v039_the_version_label_is_ours_over_his_last_frame_only():
    """dnfw.bootanim: the label (MOD x.y, the 3 x 5 font) bottom right with a 1-pixel margin,
    clear of his last frame's drawing; ANZL holds only its pixels; what the panel shows is his
    frames, the last with the label ORed over it, and ANIZ (his frames) is unchanged by it"""
    import struct
    from dnfw import bootanim as A
    lab = A.label_pixels()
    assert A.label_text().startswith("MOD ")
    assert max(x for x, _ in lab) == 126 and max(y for _, y in lab) == 62
    lit = A.frames_pixels()[-1]
    assert not [(x, y) for x, y in lit if x >= min(x for x, _ in lab) - 1 and y >= min(y for _, y in lab) - 1]
    shown, ims = A.shown(), A.images()
    assert shown[:-1] == ims[:-1] and shown[-1] != ims[-1]
    diff = sum(bin(a ^ b).count("1") for a, b in zip(shown[-1], ims[-1]))
    assert diff == len(lab)
    assert A.decode(A.chunk()) == ims
    n = struct.unpack_from(">I", A.label_chunk())[0]
    assert 0 < n <= 256 and len(A.label_chunk()) == 4 + 8 * n


def test_v045_ping_is_gone_and_its_sites_are_stock(applied, dn2_111):
    # v0.45 (owner, 2026-11-08): PING removed. None of its ColdFire sites is edited any more
    # -- the FLTR type list's storage, end, capacity and start, the filter name accessors'
    # bounds and bases, the stored-sound LOAD bound, param_set_slot_to_id, the FLTR page
    # descriptor and its response curve -- so a sound saved with filter 6 loads as stock
    # loads it, as Multi-Mode (the gate's engine step round-trips 6, 7 and 8 to 0)
    sites = (0x4004DB0C, 0x4004DB2C, 0x4004DB32, 0x4004DB36,      # the FLTR list
             0x400DC508, 0x400DC51A, 0x400DC52E, 0x400DC542,      # the name accessors
             0x400DD420,                                          # the LOAD bound
             0x400DC1FA, 0x400C2614, 0x4006ECA0)                  # slot_to_id, descriptor, curve
    main, _ = platform.split(applied.payloads[3])
    stock = dn2_111.container.find(3).unpack()
    assert at(main, 0x401DE150, 24) == struct.pack(">6I", 0, 1, 4, 3, 5, 2)   # stock's six filters
    assert "ping_chunk" not in waverider.SPEC
    if "flt_chunk" not in waverider.SPEC:
        for e in waverider.SPEC["edits"]:
            assert not any(e["va"] <= va < e["va"] + len(e["new"]) // 2 for va in sites), hex(e["va"])
        for va in sites:
            assert at(main, va, 8) == at(stock, va, 8), hex(va)
        assert not any(k.startswith("ping_") for k in waverider.SPEC["layout"])
        return
    # 2026-11-10: the A2 filter machines (dnfw.engines.analog2.filters.coldfire) take these sites again for their
    # own FLTR list (filter types past 5 are theirs, and a stored sound keeps them); every one is a site of theirs,
    # and their labels, which keep PING's names, are inside their own chunk
    from dnfw.engines.analog2.filters import coldfire as A2F
    a2_sites = {A2F.LIST_ALLOC, A2F.LIST_END, A2F.LIST_CAP, A2F.LIST_BEGIN, A2F.LOAD_BOUND, A2F.SLOT_SITE,
                A2F.GRAPH_SITE, A2F.OVER_SITE} | {b for b, _, _, _ in A2F.NAME_SITES}
    a2_sites |= {i + 2 for _, i, _, _ in A2F.NAME_SITES}          # (the base instructions' operands)
    assert set(sites) <= a2_sites, sorted(map(hex, set(sites) - a2_sites))
    f = waverider.SPEC["flt_chunk"]
    lo, hi = f["load"], f["load"] + len(bytes.fromhex(f["code"]))
    assert all(lo <= v <= hi for k, v in waverider.SPEC["layout"].items() if k.startswith("ping_"))


def test_no_screen_intro(applied, stock):
    """2026-11-10 (the User: no screen intro): the start-up's intro skip flag is forced to 1 at
    NOINTRO_SITE, so the starter takes Elektron's own skip branch; nothing else around it moves."""
    main = applied.payloads[3]
    assert CF.NOINTRO_SITE == 0x400CF11C
    assert at(stock, CF.NOINTRO_SITE, 8) == CF.NOINTRO_STOCK == bytes.fromhex("4a8056c071004480")
    assert at(main, CF.NOINTRO_SITE, 8) == CF.NOINTRO_NEW == bytes.fromhex("70014e714e714e71")
    for va, want, _ in CF.NOINTRO_GUARDS:
        assert at(stock, va, len(want) // 2) == at(main, va, len(want) // 2) == bytes.fromhex(want)
    hits = [e for e in waverider.SPEC["edits"] if e["va"] == CF.NOINTRO_SITE]
    assert len(hits) == 1 and hits[0]["new"] == CF.NOINTRO_NEW.hex()
    assert any(e.section == 3 and e.start == CF.NOINTRO_SITE - BASE and e.length == 8 for e in waverider.extents())
