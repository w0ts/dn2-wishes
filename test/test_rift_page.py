"""csrc/rift/page.c, the pages of RIFT's ten machines, compiled on the host (test/rift_page_host.c): every control's
symbol, label and value text, what is drawn where, and the knobs' steps (docs/design/dsp-load/rift-lamp.md, "The pages")."""
from __future__ import annotations

import ctypes
import pathlib
import shutil
import subprocess

import pytest

from dnfw.rift import desc as D
from dnfw.rift import pagetab as P

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILL = 0xA5C3_5A3C
DESCS = {d.engine: d for d in D.all_descs()}
ENGINES = tuple(DESCS)


def detents_source() -> str:
    """csrc/sampler/fmt.c's own smp_detents (the choice controls' count, detents.h), its clock the host's"""
    text = (ROOT / "csrc/sampler/fmt.c").read_text()
    start = text.index("int smp_detents(struct detents *c")
    body = text[start:text.index("\n}\n", start) + 3]
    clock = "*(volatile u32 *)0x4058F8D4u"
    assert body.count(clock) == 1
    return body.replace(clock, "FRAMES_NOW")


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    out = tmp_path_factory.mktemp("riftpage")
    (out / "wr_gen.h").write_text(P.c_header())
    (out / "detents_fmt.h").write_text(detents_source())
    so = out / "librp.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-g", "-std=gnu11", "-Wall", "-Wextra", "-Werror", f"-I{out}",
                        str(ROOT / "test" / "rift_page_host.c"), "-o", str(so)], check=False, capture_output=True,
                       text=True)
    if r.returncode:
        pytest.fail(r.stderr[-4000:])
    lb = ctypes.CDLL(str(so))
    lb.h_screen.argtypes = lb.h_guard.argtypes = [ctypes.c_uint32]
    return lb


def machine(lib, engine: str, knobs: dict[int, int] | None = None, locks=()) -> D.Desc:
    """ENGINE on the active track, every knob at its default or as KNOBS {place: 0..127} says"""
    from dnfw.waverider import lampdesc as LDS
    d = DESCS[engine]
    raw = LDS.pack_machine3(D.machine3(d))
    lib.h_machine(d.type, raw, len(raw))
    for j, k in enumerate(d.knobs):
        lib.h_value(k.record, word(k.top, (knobs or {}).get(j, k.default)), int(j in locks))
    lib.h_turn(0, 0, 0, 0)
    lib.h_knob(0, 99999, 0)
    return d


def word(top: int, knob: int) -> int:
    """the record word whose knob is nearest KNOB (dnfw.rift.fascia.machines word_of)"""
    top = top or 127
    return min(range(top + 1), key=lambda v: (abs((254 * v + top) // (2 * top) - knob), v)) << 8


def shown(top: int, w: int) -> int:
    top = top or 127
    return (254 * (w >> 8) + top) // (2 * top)


def call_text(fn, *a) -> str | None:
    b = ctypes.create_string_buffer(64)
    return b.value.decode() if fn(*a, b) else None


def labels_drawn(lib) -> list[tuple[int, int, str]]:
    out = []
    for k in range(lib.h_labels()):
        x, y, t = ctypes.c_int(), ctypes.c_int(), ctypes.create_string_buffer(64)
        lib.h_label(k, ctypes.byref(x), ctypes.byref(y), t)
        out.append((x.value, y.value, t.value.decode()))
    return out


def want_label(engine: str, j: int, first: int) -> str:
    """control J's real label, with the first knob at FIRST (0..127)"""
    M = P.modules()[engine]
    if engine == "junction" and 4 <= j < 16:
        return M.OWN[M.TYPES[min(first * len(M.TYPES) >> 7, len(M.TYPES) - 1)]][j - 4]
    if engine == "ligature" and j >= 8:
        from dnfw.rift.ligature import wire as W
        fac = W.factory()[min(first * len(M.PATCH_NAMES) >> 7, len(M.PATCH_NAMES) - 1)]
        blk = (j - 8) // 2
        name = W.TYPE_NAMES.get(fac[2 * blk] & 0xFF)
        return M.BLOCK_CHARS[blk] + (M.TYPE_SETS[name][j % 2] if name else "---")
    c = M.CONTROLS[j]
    return getattr(M, "LABELS", {}).get(c, c)


def want_text(engine: str, j: int, w: int) -> str:
    """control J's value as RIFT writes it (its csrc/sampler/fmt.c fsc_text, gain_text)"""
    M, kn = P.modules()[engine], DESCS[engine].knobs[j]
    c, k = M.CONTROLS[j], shown(kn.top, w)
    if c not in getattr(M, "LIVE", M.CONTROLS):
        return "--"
    if c == "GAIN":
        db = M.gain_db(k) if hasattr(M, "gain_db") else (None if k <= 0 else (k - 96) * 12 / 31)
        return "OFF" if db is None else "0.0" if round(db, 1) == 0 else f"{db:+.1f}"
    if kn.choices:
        return kn.choices[min(k * len(kn.choices) >> 7, len(kn.choices) - 1)]
    if c in getattr(M, "BIPOLAR", ()):
        return f"{k - 64:+d}" if k != 64 else "0"
    return str(k)


@pytest.mark.parametrize("engine", ENGINES)
def test_every_control_has_its_symbol_label_and_middle(engine):
    M = P.modules()[engine]
    rows = P.controls(engine)
    assert [r[0] for r in rows] == list(M.CONTROLS) and len(rows) == len(DESCS[engine].knobs)
    for j, (c, lab, glyph, flags) in enumerate(rows):
        assert 1 <= len(lab) <= 5, (engine, c)
        assert 0 <= glyph < len(P.LINE_GLYPHS) + 45, (engine, c)
        assert bool(flags & P.F_MIDDLE) == (c in getattr(M, "BIPOLAR", ())), (engine, c)
        # a description's label is the real one cut or squeezed to four: the same control
        if engine != "ligature":
            assert DESCS[engine].knobs[j].label[0] == lab[0], (engine, c, lab)


@pytest.mark.parametrize("engine", ENGINES)
def test_labels(lib, engine):
    n_first = len(DESCS[engine].knobs[0].choices) or 1
    for o in range(n_first if engine in ("junction", "ligature") else 1):
        first = (o * 128 + 64) // n_first
        d = machine(lib, engine, {0: first})
        for j in range(len(d.knobs)):
            got = call_text(lib.h_name, d.type, j)
            assert got == want_label(engine, j, first) and 1 <= len(got) <= 5, (engine, o, j, got)


@pytest.mark.parametrize("engine", ENGINES)
def test_value_texts_at_every_knob(lib, engine):
    d = machine(lib, engine)
    lib.h_fmt_stock()
    lib.h_formats(d.type)
    for j, kn in enumerate(d.knobs):
        for v in range((kn.top or 127) + 1):            # 0, the middle, the top and all between
            got = call_text(lib.h_text, kn.record, v << 8)
            assert got == want_text(engine, j, v << 8), (engine, j, kn.label, v)
            assert len(got) <= (7 if kn.choices else 5)
    lib.h_formats(0)
    assert lib.h_fmt_stock_left() == 0                  # every record's own text is back


def draw(lib, d, page, fill):
    lib.h_screen(fill)
    rc = lib.h_draw(d.type, page)
    assert lib.h_guard(fill) == 1
    return rc, [[lib.h_pixel(x, r) for x in range(128)] for r in range(64)]


@pytest.mark.parametrize("engine", ENGINES)
def test_pages_stay_in_their_own_pixels(lib, engine):
    """whatever the values, with locks and values shown: the title, the dots' columns and the strip are not touched, and
    the same page over a black and a lit screen is the same picture (nothing left of what was there before)"""
    n = len(DESCS[engine].knobs)
    for knobs in ({}, {j: 0 for j in range(n)}, {j: 64 for j in range(n)}, {j: 127 for j in range(n)},
                  {j: (37 * j + 11) % 128 for j in range(n)}):
        for held, locks in ((0, ()), (1, range(n)), (0, (1, 4))):
            d = machine(lib, engine, knobs, locks)
            for page in range((n + 7) // 8):
                lib.h_knob(0, 99999, held)
                (rc, a), (_, b) = draw(lib, d, page, 0), draw(lib, d, page, 0xFFFFFFFF)
                whole = engine == "ligature" and page == 0
                assert rc == (2 if whole else 1)
                fx = engine in ("contact", "chorus")
                for r in range(64):
                    for x in range(128):
                        ours = r >= 10 and (x <= 123 if whole else 20 <= x <= 123)
                        if ours:
                            assert a[r][x] == b[r][x], (engine, page, x, r)
                        elif not (fx and 2 <= x <= 12 and 15 <= r <= 20):
                            assert (a[r][x], b[r][x]) == (0, 1), (engine, page, x, r)


@pytest.mark.parametrize("engine", ENGINES)
def test_what_a_page_shows(lib, engine):
    d = machine(lib, engine)
    first = d.knobs[0].default
    for page in range((len(d.knobs) + 7) // 8):
        if engine == "ligature" and page == 0:
            continue                                    # its PATCH page: below
        lib.h_knob(2, 10, 0)                            # knob B just turned
        rc, px = draw(lib, d, page, 0)
        assert rc == 1
        labs = labels_drawn(lib)
        assert len(labs) == lib.h_lines() == 8
        for i, (x, y, t) in enumerate(labs):
            j = 8 * page + i
            kn = d.knobs[j]
            assert (x, y) == (33 + 26 * (i % 4), 28 if i < 4 else 1)
            value = i == 1 and not kn.choices
            assert t == (want_text(engine, j, word(kn.top, kn.default)) if value else want_label(engine, j, first)), (engine, j)
            top = 11 if i < 4 else 38
            cell = [row[x - 13:x + 13] for row in px[top:top + 18]]
            assert sum(map(sum, cell)) >= 8, (engine, kn.label, "an empty cell")
            lx, ly, hi = ctypes.c_int(), ctypes.c_int(), ctypes.c_int()
            assert lib.h_line(i, ctypes.byref(lx), ctypes.byref(ly), ctypes.byref(hi)) == kn.record
            assert (lx.value, ly.value, hi.value) == (x - 8, 34 if i < 4 else 7, (kn.top or 127) << 8)
            assert not any(px[63 - ly.value][x - 12:x + 13])        # the heard-value line's row is free
        pops = []
        for k in range(lib.h_pops()):
            s, n, cur, t = ctypes.c_int(), ctypes.c_int(), ctypes.c_int(), ctypes.create_string_buffer(64)
            lib.h_pop(k, ctypes.byref(s), ctypes.byref(n), ctypes.byref(cur), t)
            pops.append((s.value, n.value))
        assert pops == [(i, len(d.knobs[8 * page + i].choices)) for i in range(8) if d.knobs[8 * page + i].choices]


def test_a_locked_cell_is_its_own_picture_inverted(lib):
    machine(lib, "contour")
    _, plain = draw(lib, DESCS["contour"], 0, 0)
    machine(lib, "contour", locks=(6,))
    _, lock = draw(lib, DESCS["contour"], 0, 0)
    for r in range(64):
        for x in range(128):
            inside = 72 <= x <= 97 and 38 <= r <= 63
            assert lock[r][x] == plain[r][x] ^ int(inside), (x, r)


def test_every_symbol_moves_with_its_knob(lib):
    """each symbol in use draws something at every value and is not the same picture over the whole turn"""
    used = {g for e in ENGINES for _c, _l, g, _f in P.controls(e)}
    J = P.modules()["junction"]
    used |= {P.jnc_line(o) for t in J.TYPES for o in J.OWN[t]}
    for g in sorted(used):
        seen = set()
        for v in range(128):
            lib.h_screen(0)
            lib.h_glyph(g, v)
            px = tuple(lib.h_pixel(x, r) for r in range(64) for x in range(128))
            assert sum(px) >= 4 and lib.h_guard(0) == 1, (g, v)
            assert all(not p or (22 <= k % 128 <= 43 and 12 <= k // 128 <= 27) for k, p in enumerate(px)), (g, v)
            seen.add(px)
        assert len(seen) >= 3, (g, len(seen))


def test_box_words_fit(lib):
    words = P.box_words()
    for d in DESCS.values():
        for k in d.knobs:
            for n in k.choices:
                w = words.get(n, n[:4])
                assert 1 <= len(w) <= 4 and all(ch in P.FONT_CHARS + " " for ch in w.upper()), (d.engine, n, w)


def test_a_changed_choice_scrolls_and_asks_for_frames(lib):
    d = machine(lib, "spall")
    lib.h_frames(5000)
    draw(lib, d, 1, 0), draw(lib, d, 0, 0)
    assert lib.h_again() == 0
    n = len(d.knobs[0].choices)
    lib.h_value(d.knobs[0].record, word(d.knobs[0].top, (n - 1) * 128 // n + 4), 0)
    _, a = draw(lib, d, 0, 0)
    assert lib.h_again() == 1
    lib.h_frames(200)
    _, b = draw(lib, d, 0, 0)
    assert lib.h_again() == 0 and a != b


@pytest.mark.parametrize("engine", ENGINES)
def test_knob_steps(lib, engine):
    M = P.modules()[engine]
    d = machine(lib, engine)
    for j, kn in enumerate(d.knobs):
        c, top = M.CONTROLS[j], kn.top or 127
        lib.h_turn(0, 0, 0, 0)                          # a load, a CC, MACHINE SEL's defaults: as they come
        assert [lib.h_quant(kn.record, 5 << 8, v << 8) for v in range(top + 1)] == [v << 8 for v in range(top + 1)]
        lib.h_turn(1, 0, 1, 0)
        if not kn.choices:
            assert lib.h_quant(kn.record, 5 << 8, 6 << 8) == 6 << 8
            lib.h_turn(1, 1, 1, 0)                      # FUNC + turn
            got = lib.h_quant(kn.record, 5 << 8, 6 << 8) >> 8
            if engine == "fascia" and c == "TUNE":
                assert got == 32
            elif c in getattr(M, "BIPOLAR", ()) and top == 127:
                assert got == 64 and lib.h_quant(kn.record, 64 << 8, 65 << 8) == 127 << 8
            else:
                assert got << 8 == word(kn.top, kn.default)
            continue
        n, w = len(kn.choices), 0
        seen = []
        for _ in range(4 * n + 8):                      # four steps a choice, every choice in order, the last one kept
            opt = min(shown(kn.top, w) * n >> 7, n - 1)
            if not seen or seen[-1] != opt:
                seen.append(opt)
            w = lib.h_quant(kn.record, w, min((w >> 8) + 1, 127) << 8 if w >> 8 < top else w)
        assert seen == list(range(n)) or w >> 8 == top, (engine, c, seen)
        for o in range(n):                              # an arrow: one choice a click, from any
            a = next(v for v in range(top + 1) if min(shown(kn.top, v << 8) * n >> 7, n - 1) == o) << 8
            for click in (1, -1):
                lib.h_turn(0, 0, 0, click)
                x = lib.h_quant(kn.record, a, a + 256 * click)
                to = max(0, min(n - 1, o + click))
                assert min(shown(kn.top, x) * n >> 7, n - 1) == to, (engine, c, o, click)
                assert want_text(engine, j, x) == kn.choices[to] or engine == "ligature"


def test_only_rifts_own_machines(lib):
    d = machine(lib, "contour")
    assert lib.h_draw(5, 0) == lib.h_draw(64, 0) == lib.h_draw(95, 0) == lib.h_draw(-1, 0) == 0
    from dnfw.waverider import lampdesc as LDS
    raw = bytearray(LDS.pack_machine3(D.machine3(d)))
    raw[7] -= 1                                         # a description of another count of knobs: stock's grid, as before
    lib.h_machine(d.type, bytes(raw), len(raw))
    assert lib.h_draw(d.type, 0) == 0
    raw[7] += 1
    lib.h_machine(70, bytes(raw), len(raw))             # a wide machine's runtime type with the same description
    assert lib.h_draw(70, 0) == 0 and lib.h_quant(d.knobs[0].record, 0, 256) == -1


def test_ligature_patch_page(lib):
    M = P.modules()["ligature"]
    pics = set()
    for p in range(len(M.PATCH_NAMES)):
        d = machine(lib, "ligature", {0: (p * 128 + 64) // 13})
        _, px = draw(lib, d, 0, 0)
        pics.add(tuple(map(tuple, px)))
    assert len(pics) == len(M.PATCH_NAMES)              # each factory patch its own wiring


FINE = (208, 209, 210, 211, 246, 250, 264, 270, 271, 272)   # (2026-12-20: 211 and FM DRUM's fine four too, for the wide machines)


def kinds_now(lib) -> list[int]:
    now = (ctypes.c_uint32 * (321 * 17))()
    lib.h_kinds_now(now)
    return list(now)


@pytest.mark.parametrize("engine", ENGINES)
def test_the_fine_records_turn_as_a_normal_one_on_rift_only(lib, engine):
    """(2026-12-19, the DN2: WARP ten times slower than its neighbour) FM TONE's and WAVETONE's fine records take record
    257's step while a RIFT machine is the active track's, and what stood there goes back, whatever it was"""
    for seed in (1, 0x1000_0000):                       # what is kept is read each time, not a constant
        stock = [(seed + 7919 * k) & 0xFFFF_FFFF for k in range(321 * 17)]
        lib.h_kinds((ctypes.c_uint32 * len(stock))(*stock))
        d = machine(lib, engine)
        lib.h_active(0)
        lib.h_steps()
        assert kinds_now(lib) == stock                  # FM TONE's: nothing written
        want = list(stock)
        for r in FINE:
            want[17 * r + 2:17 * r + 5] = stock[17 * 257 + 2:17 * 257 + 5]
        for _ in range(2):                              # in and out, twice
            lib.h_active(d.type)
            for _ in range(3):                          # (a second call keeps nothing of ours)
                lib.h_steps()
                assert kinds_now(lib) == want
            lib.h_active(0)
            for _ in range(2):
                lib.h_steps()
                assert kinds_now(lib) == stock


def test_the_fine_records_turn_as_a_normal_one_on_a_wide_machine_with_its_description(lib):
    """(2026-12-20, docs/design/dsp-load/wide-40.md) a wide machine's knobs on 208..211 are plain knobs as RIFT's are: 257's
    step while a wide machine whose description is in is the active track's; a wide type without one leaves stock's"""
    from dnfw.waverider import lampdesc as LDS
    stock = [(3 + 7919 * k) & 0xFFFF_FFFF for k in range(321 * 17)]
    lib.h_kinds((ctypes.c_uint32 * len(stock))(*stock))
    knobs = tuple(LDS.Knob3(f"S{s}", 64, LDS.WIDE_RECORD_MAP[s][1]) for s in range(25, 65))
    raw = LDS.pack_machine3(LDS.MachineDesc3(LDS.WIDE_FIRST, "WIDE40", "W40", knobs))
    lib.h_machine(LDS.WIDE_FIRST, raw, len(raw))
    want = list(stock)
    for r in FINE:
        want[17 * r + 2:17 * r + 5] = stock[17 * 257 + 2:17 * 257 + 5]
    lib.h_steps()
    assert kinds_now(lib) == want
    for t in (LDS.WIDE_FIRST + 1, 0):                   # a wide type no description fills; FM TONE
        lib.h_active(t)
        lib.h_steps()
        assert kinds_now(lib) == stock


def test_every_plain_knob_rides_a_whole_step_record_or_a_swapped_one():
    """a machine that moves a plain knob to another of stock's fine records (or a list's) must be noticed here"""
    whole = {*range(227, 238), 239, 240, 241, 243, 244, 245, *range(252, 259), *range(260, 263)}
    for d in DESCS.values():
        assert {k.record for k in d.knobs} <= whole | set(FINE), d.name
