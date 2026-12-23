"""FX 1/3's swap icons (2026-11-29): csrc/fxswap/fxs_icons.h is scripts/gen_fxs_icons.py's output of dnfw.fxswap.icons,
and every drawing fits its 17 x 17 box and changes with the amount (the knob's value) for every FX"""
import importlib.util
import pathlib

from dnfw.fxswap import icons as I

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _gen():
    spec = importlib.util.spec_from_file_location("gen_fxs_icons", ROOT / "scripts" / "gen_fxs_icons.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_header_is_the_generators():
    assert (ROOT / "csrc" / "fxswap" / "fxs_icons.h").read_text(encoding="utf-8") == _gen().text()


def test_each_drawing_fits_and_follows_the_amount():
    for name in I.ORDER:
        steps = [I.columns(name, s) for s in range(I.STEPS)]
        assert all(len(c) == I.N and all(0 <= w < 1 << I.N for w in c) for c in steps), name
        assert all(any(c) for c in steps), f"{name}: an empty drawing"
        assert len({tuple(c) for c in steps}) > 1, f"{name}: the drawing does not follow the amount"   # (TAPE turns: 0 = 1)


def _rows(name, step):
    return I.ICONS[name](step / (I.STEPS - 1))


def test_rect_folds_the_negative_half_up():
    """(2026-12-12) RECT: step 0 the sine (its negative half below the zero line, row 8), the middle step the half wave
    (nothing below the line), the last the full wave (both halves above it)"""
    below = [sum(any(r) for r in _rows("RECT", s)[9:]) for s in (0, 8, 15)]
    assert below[0] > 3 and below[1] == 0 and below[2] == 0
    full = _rows("RECT", 15)
    assert any(full[3][x] for x in range(9, 17))          # the right half's hump is up


def test_flng_notches_deepen_with_the_depth():
    """(2026-12-12) FLNG: flat at 0 (one line over the floor), the notches deeper at every step"""
    def lowest(s):
        g = _rows("FLNG", s)
        return max(r for r in range(15) if any(g[r]))
    assert sum(any(r) for r in _rows("FLNG", 0)[:15]) == 1
    depth = [lowest(s) for s in range(I.STEPS)]
    assert depth == sorted(depth) and depth[-1] > depth[1] > depth[0]


def test_filt_is_flat_at_the_middle_step_lp_below_hp_above():
    """(2026-12-12) FILT: step 8 (the knob's 64, fxs.c's step = round(value x 15 / 127)) a flat line over the floor;
    below it a low-pass (the left end up, the right end down), above it a high-pass (the other way)"""
    assert round(64 * 15 / 127) == 8
    flat = _rows("FILT", 8)
    assert sum(any(r) for r in flat[:15]) == 1
    for s in range(I.STEPS):
        g = _rows("FILT", s)
        top_left = min(r for r in range(16) if g[r][0])
        top_right = min(r for r in range(16) if g[r][16])
        if s < 8:
            assert top_left < top_right, s
        elif s > 8:
            assert top_right < top_left, s
