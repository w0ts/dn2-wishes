"""dn2test why-cpu: "the CPU is high", answered in one command.

    dn2test why-cpu [--seconds 20] [--out why-cpu/] [--ours waverider_code.json|DIR ...] [--stock-bin MAIN_OS.bin]

Reads the build's identity, the meter, then runs the profiler (PROFILE) and writes why-cpu.json, why-cpu.txt and
the full profile report (profile.py) in --out. The symbol file for our code is picked by the unit's CRC from
--ours (files or folders), else from this repository's scratch/flash and src/dnfw/mods; a file that does not
match the unit is never used. Needs REMOTE CONTROL ON and a build with PROFILE.
"""

from __future__ import annotations

import argparse
import json
import pathlib

from .. import profile as PR
from .. import symbols as S
from .. import whycpu as W
from ..channel import TestChannel
from ..unit import NoTestChannel, StatusError
from .common import add_target_args, open_unit

REPO = pathlib.Path(__file__).resolve().parents[5]


def default_hints() -> list[pathlib.Path]:
    return [REPO / "src" / "dnfw" / "mods", REPO / "scratch" / "flash"]


DEFAULT_STOCK_DIS = REPO / "scratch" / "dup-study" / "stock112.dis"   # objdump -D of 1.12 MAIN OS at 0x40000400


def stock_names(stock_bin, out: pathlib.Path, stock_dis=None) -> tuple[dict[int, str], bool]:
    """-> (stock function starts, sparse); sparse = only STOCK_NAMES, so stock PCs are not named by them"""
    cache = out / "stock_symbols.json"
    text = None
    if stock_bin:
        text = S.objdump_stock(stock_bin)
    else:
        dis = pathlib.Path(stock_dis) if stock_dis else DEFAULT_STOCK_DIS
        if dis.exists():
            text = dis.read_text()
        elif stock_dis:
            raise SystemExit(f"--stock-dis {dis}: no such file")
    if text is not None:
        names = S.parse_objdump(text)
        out.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({str(k): v for k, v in names.items()}))
        return names, False
    if cache.exists():
        return {int(k): v for k, v in json.loads(cache.read_text()).items()}, False
    return {k: v[0] for k, v in S.STOCK_NAMES.items()}, True


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="dn2test why-cpu", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_target_args(ap)
    ap.add_argument("--seconds", type=float, default=20.0)
    ap.add_argument("--out", default="why-cpu")
    ap.add_argument("--ours", action="append", default=[], help="a waverider_code.json or a folder (repeatable)")
    ap.add_argument("--stock-bin", default=None, help="the 1.12 MAIN OS section: names stock's functions (objdump)")
    ap.add_argument("--stock-dis", default=None,
                    help="an objdump -D of 1.12 MAIN OS at 0x40000400 (default: scratch/dup-study/stock112.dis if present)")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    unit = open_unit(a)
    ch = TestChannel(unit)
    try:
        return run_with(ch, a.seconds, out, print, [pathlib.Path(h) for h in a.ours] or None, a.stock_bin,
                        a.stock_dis)
    except NoTestChannel as e:
        print(f"no test channel: {e}")
        return 2
    except (StatusError, TimeoutError) as e:
        print(e)
        return 1
    finally:
        unit.close()


def run_with(ch: TestChannel, seconds: float, out: pathlib.Path, say, ours_hints=None, stock_bin=None,
             stock_dis=None) -> int:
    """the report on an open channel (also the shell's `why-cpu`); writes why-cpu.json / .txt / the profile files in OUT"""
    unit = ch.unit
    ident = ch.identity()
    try:
        meter = unit.tlm().c_pm
    except (NoTestChannel, StatusError, ValueError):
        meter = None
    hints = ours_hints or default_hints()
    code, line = W.find_code_json(ident, hints)
    ours, regions = S.ours_from_code_json(code) if code else ({}, [])
    stock, sparse = stock_names(stock_bin, out, stock_dis)
    if sparse:
        say("stock functions: no objdump given (--stock-bin / --stock-dis): stock PCs are shown as stock@block")
    sym = S.Symbols.build(stock, ours, regions, stock_sparse=sparse)
    r = PR.run(ch, seconds, 997, "auto", "why-cpu", log=say)
    res = PR.analyse(r, sym)
    PR.write(out, r, res, sym)
    s = W.summary(res, ident, meter, line)
    (out / "why-cpu.json").write_text(json.dumps(s, indent=1))
    (out / "why-cpu.txt").write_text(W.text(s))
    say(W.text(s))
    say(f"files in {out}/: why-cpu.json, why-cpu.txt, why-cpu.md (full profile), why-cpu.raw.json")
    return 0
