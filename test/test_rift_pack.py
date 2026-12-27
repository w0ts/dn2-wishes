# SPDX-License-Identifier: AGPL-3.0-or-later
"""The packer (dnfw.rift.pack): every graph of SILT and SPALL has a schedule that stores what the graph says, each parallel instruction
keeps to the registers the SHARC allows, and a schedule with an operand, a constant or a move changed is refused."""
from __future__ import annotations

import pytest

from dnfw.rift import pack as K
from dnfw.rift import silt_graphs, spall_graphs

GRAPHS = [pytest.param(m, n, id=f"{m.__name__.rsplit('.', 1)[-1]}-{n}") for m in (silt_graphs, spall_graphs) for n in m.ALL]


@pytest.mark.parametrize("module,name", GRAPHS)
def test_the_schedule_is_the_graph_and_fits_the_registers(module, name: str) -> None:
    code = module.code(name)                              # (schedule replays it against the graph)
    for comp, move in code:
        if len(comp) == 2:
            m, a = comp if comp[0][0] == "mul" else comp[::-1]
            assert m[0] == "mul" and a[0] in K.PAIR_ALU and m[2] in K.LOW and m[3] in K.MID
            assert a[2] in K.HIGH and (a[0] == "abs" or a[3] in K.TOP)
        if comp and move:
            assert move[0] in ("ld", "st") and move[2] <= 3 and comp[0][0] not in K.SHIFT
        if move and move[0] in ("ld", "st"):
            assert -32 <= move[3] < 32


def _changed(code: tuple[K.Instr, ...], how: str) -> tuple[K.Instr, ...]:
    if how == "a sum's sign":
        j = next(j for j, i in enumerate(code) if any(op[0] == "add" for op in i.comp))
        new = code[j]._replace(comp=tuple(("sub", *op[1:]) if op[0] == "add" else op for op in code[j].comp))
    elif how == "a load's word":
        j = next(j for j, i in enumerate(code) if i.move and i.move[0] == "ld")
        kind, reg, at, k = code[j].move
        new = code[j]._replace(move=(kind, reg, at, k + 1))
    else:
        j = next(j for j, i in enumerate(code) if i.move and i.move[0] == "st" and i.move[2] == 2)      # (an output word)
        new = code[j]._replace(move=None)
    return (*code[:j], new, *code[j + 1:])


@pytest.mark.parametrize("how", ("a sum's sign", "a load's word", "a store left out"))
def test_a_changed_schedule_is_refused(how: str) -> None:
    g, code = spall_graphs.ALL["finish"](), spall_graphs.code("finish")
    K.replay(g, code)
    with pytest.raises(AssertionError):
        K.replay(g, _changed(code, how))
