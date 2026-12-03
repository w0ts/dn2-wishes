"""dn2test shell: peek / sym / decode / watch / dump / screen / snapshot / profile / why-cpu / keys / knobs, interactive or scripted.

    dn2test shell [--sim] [--port NAME]                     the REPL
    dn2test shell -c "peek audio_frames; sym skl; dump"     commands separated by ;
    dn2test shell --script FILE                             one command per line

peek, peek_any, watch, sym, decode, dump, ring, fault, log, dsp, screen, snapshot are read only. arm destructive, select, poke
and call write to the unit's RAM, need a build with the debug monitor, and are refused here (nothing sent) unless armed
destructive and, for poke, inside the selected region. keys and knobs use the armed path with keys.py's guards.
"""

from __future__ import annotations

import argparse
import pathlib

from ..channel import TestChannel
from ..shell import Shell
from ..snapenv import build_env, session_of
from ..unit import NoTestChannel, StatusError
from .common import add_target_args, open_unit


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="dn2test shell", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    add_target_args(ap)
    ap.add_argument("-c", dest="cmds", default=None, help='commands separated by ";"')
    ap.add_argument("--script", default=None)
    ap.add_argument("--out", default="shell-out")
    ap.add_argument("--ours", action="append", default=[])
    ap.add_argument("--layout", default=None)
    ap.add_argument("--layouts", default=None)
    a = ap.parse_args(argv)
    unit = open_unit(a)
    try:
        env = build_env(TestChannel(unit), [pathlib.Path(h) for h in a.ours] or None, a.layout, a.layouts)
        sh = Shell(session_of(env), env, pathlib.Path(a.out))
        if a.cmds is not None:
            sh.run_script(a.cmds)
        elif a.script:
            for line in pathlib.Path(a.script).read_text().splitlines():
                if not sh.run_line(line):
                    break
        else:
            sh.repl()
    except (NoTestChannel, StatusError, TimeoutError) as e:
        print(e)
        return 1
    finally:
        unit.close()
    return 0
