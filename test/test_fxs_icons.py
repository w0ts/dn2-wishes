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
