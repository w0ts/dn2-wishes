# SPDX-License-Identifier: AGPL-3.0-or-later
"""Find the schedules of RIFT's packed loops (dnfw.rift.modulo) with a constraint solver and write them as text.

    PYTHONPATH=<ortools> python3 scripts/rift_schedule.py MODULE LOOP --every 21-24 [--most 60] [--seconds 300] [--workers 5]

MODULE is a module of dnfw.rift with SPECS (name -> Spec) and PASSES (name -> how many passes run). Prints each schedule found, the
shortest `every` first, then the shortest pass. OR-Tools is needed here only, never by a build or a test."""
from __future__ import annotations

import argparse
import importlib
import pathlib
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]


def solve(spec: Any, every: int, most: int, seconds: float, workers: int, seed: int = 1, apart: int = 1,
          free_homes: bool = True, aim: int = 1) -> Any:
    """one pass's times and registers, a pass starting every EVERY instructions and none longer than MOST; the shortest. APART: instructions
    from an operation to the first use of its result; AIM: from an index register's write to the first load through it. FREE_HOMES: a
    constant kept in a register costs nothing (it is loaded once, before a long loop); else an instruction"""
    from ortools.sat.python import cp_model

    from dnfw.rift import modulo as K
    m = cp_model.CpModel()
    nodes = spec.nodes
    n = len(nodes)
    computes = [k for k in range(n) if nodes[k].kind not in ("cell", "at")]
    leaves = [k for k in range(n) if nodes[k].kind == "cell"]
    through = [k for k in range(n) if nodes[k].kind == "at"]           # (loads through a pointer worked out in the pass)
    judged = [k for k in computes if nodes[k].kind in K.JUDGED]
    points = [k for k in computes if nodes[k].kind == "ptr"]
    consts = [k for k in leaves if nodes[k].what in spec.consts]
    home = {k: m.new_bool_var(f"home{k}") for k in consts}
    if any(nodes[k].what == 3 for k in points):    # (the constants' index register: each must stay in its own)
        m.add_bool_and(home.values())
    when = {k: m.new_int_var(0, most - 1, f"t{k}") for k in range(n)}
    saves = {c: m.new_int_var(0, most - 1, f"s{c}") for c in spec.stores}
    turn, slot = {}, {}

    def modulo(key: Any, t: Any) -> list:
        turn[key] = m.new_int_var(0, most // every + 1, f"q{key}")
        slot[key] = m.new_int_var(0, every - 1, f"m{key}")
        m.add(t == every * turn[key] + slot[key])
        at = [m.new_bool_var(f"x{key}_{s}") for s in range(every)]
        m.add_exactly_one(at)
        m.add(slot[key] == sum(s * b for s, b in enumerate(at)))
        return at
    at = {k: modulo(k, when[k]) for k in range(n)}
    put = {c: modulo(c, t) for c, t in saves.items()}
    reg = {k: m.new_int_var(0, 15, f"r{k}") for k in range(n)}
    group = {}
    for k in range(n):
        gs = [m.new_bool_var(f"g{k}_{g}") for g in range(4)]
        m.add_exactly_one(gs)
        low = m.new_int_var(0, 3, f"l{k}")
        m.add(reg[k] == 4 * sum(g * b for g, b in enumerate(gs)) + low)
        group[k] = gs
    # a multiply and an add or subtract share an instruction when their operands lie in their groups
    both = {}
    for k in computes:
        kind, args = nodes[k].kind, nodes[k].args
        if kind == "iadd":
            m.add_bool_or([group[a][g] for a in args for g in (2, 3)])
        if kind not in K.SIGNS or args[0] == args[1]:
            continue
        a, b = args
        both[k] = m.new_bool_var(f"both{k}")
        x, y = (0, 1) if kind == "mul" else (2, 3)
        if kind == "sub":
            m.add_implication(both[k], group[a][x])
            m.add_implication(both[k], group[b][y])
        else:
            way = m.new_bool_var(f"way{k}")
            m.add_implication(both[k], group[a][x]).only_enforce_if(way)
            m.add_implication(both[k], group[b][y]).only_enforce_if(way)
            m.add_implication(both[k], group[a][y]).only_enforce_if(~way)
            m.add_implication(both[k], group[b][x]).only_enforce_if(~way)
    leaf = {nodes[k].what: k for k in leaves}
    muls = [k for k in computes if nodes[k].kind == "mul"]
    others = [k for k in computes if nodes[k].kind != "mul"]
    for s in range(every):
        m.add_at_most_one(at[k][s] for k in muls)
        m.add_at_most_one([*(at[k][s] for k in others), *(at[k][s - 1] for k in judged)])
        for a in muls:
            for b in judged:
                m.add_bool_or([~at[a][s], ~at[b][s - 1]])
            for b in others:
                if a in both and b in both:
                    m.add_bool_or([~at[a][s], ~at[b][s], both[a]])
                    m.add_bool_or([~at[a][s], ~at[b][s], both[b]])
                else:
                    m.add_bool_or([~at[a][s], ~at[b][s]])
        moving = []                                # a constant that stays needs no load
        for k in leaves:
            if k in home:
                b = m.new_bool_var(f"mv{k}_{s}")
                m.add_bool_or([b, ~at[k][s], home[k]])
                moving.append(b)
            else:
                moving.append(at[k][s])
        moving += [*(at[k][s] for k in through), *(at[k][s - 1] for k in judged)]
        if spec.step:                              # (a move that steps two words is not proven beside two operations)
            m.add(sum(at[k][s] for k in computes) + (at[leaf[spec.step]] if spec.step in leaf else put[spec.step])[s] <= 2)
        m.add_at_most_one([*moving, *(x[s] for x in put.values()), *(at[k][s] for k in computes if nodes[k].kind in K.BARE)])
    # a result waits in its register from the instruction after it was made to its last use
    users: dict[int, list] = {k: [] for k in range(n)}
    for k in points:
        for q in through:
            if nodes[q].args[0] == k:
                m.add(when[q] >= when[k] + aim)
                m.add(when[q] < when[k] + every)
    for k in judged:
        m.add(reg[k] == reg[nodes[k].args[0]])
    for k in computes:
        for a in nodes[k].args:
            users[a].append(when[k] + (nodes[k].kind in K.JUDGED and a != nodes[k].args[0]))
            wait = 1 if nodes[a].kind in ("cell", "at") else apart + (nodes[a].kind in K.JUDGED)
            if a in home:
                m.add(when[k] >= when[a] + wait).only_enforce_if(~home[a])
            else:
                m.add(when[k] >= when[a] + wait)
    for c, k in spec.stores.items():
        users[k].append(saves[c])
        m.add(saves[c] >= when[k] + 1 + (nodes[k].kind in K.JUDGED))
        old = next((q for q in leaves if nodes[q].what == c), None)
        if old is not None:                        # (read before it is written)
            m.add(saves[c] >= when[old])
    for read, written in spec.ahead:
        m.add(saves[written] + every > when[leaf[read]])
    for c in spec.same:
        m.add(when[leaf[c]] + every > saves[c])
    xs, ys = [], []
    for k in range(n):
        if k in points:
            continue
        end = m.new_int_var(0, most, f"e{k}")
        m.add_max_equality(end, [*users[k]])
        long = m.new_int_var(1, every, f"len{k}")
        start = m.new_int_var(0, every, f"b{k}")
        m.add(start == slot[k] + 1)
        if k in home:
            m.add(long == end - when[k]).only_enforce_if(~home[k])
        else:
            m.add(long == end - when[k])
        row = m.new_fixed_size_interval_var(reg[k], 1, f"y{k}")
        for turn_ in (0, every):
            stop = m.new_int_var(0, 3 * every + 1, f"z{k}_{turn_}")
            if k in home:
                xs.append(m.new_optional_interval_var(start + turn_, long, stop, ~home[k], f"i{k}_{turn_}"))
            else:
                xs.append(m.new_interval_var(start + turn_, long, stop, f"i{k}_{turn_}"))
            ys.append(row)
        if k in home:
            xs.append(m.new_optional_fixed_size_interval_var(0, 3 * every, home[k], f"h{k}"))
            ys.append(row)
    for r in spec.spare:
        xs.append(m.new_fixed_size_interval_var(0, 3 * every, f"spare{r}"))
        ys.append(m.new_fixed_size_interval_var(r, 1, f"spare{r}y"))
    m.add_no_overlap_2d(xs, ys)
    total = m.new_int_var(1, most, "total")
    for t in [*when.values(), *saves.values()]:
        m.add(total >= t + 1)
    m.minimize(total + (0 if free_homes else sum(home.values())))
    sol = cp_model.CpSolver()
    sol.parameters.max_time_in_seconds = seconds
    sol.parameters.num_workers = workers
    sol.parameters.random_seed = seed
    code = sol.solve(m)
    if code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, sol.status_name(code)
    val = sol.value
    parts: list[tuple[int, tuple]] = []
    slots_used: dict[int, list[int]] = {}
    for k in computes:
        slots_used.setdefault(val(slot[k]), []).append(k)
    for k in range(n):
        node, d = nodes[k], val(reg[k])
        if node.kind == "cell":
            if not (k in home and val(home[k])):
                parts.append((val(when[k]), ("ldk", d, node.what)))
            continue
        if node.kind == "at":
            parts.append((val(when[k]), ("ldk", d, node.what, nodes[node.args[0]].what)))
            continue
        rs = [val(reg[a]) for a in node.args]
        if node.kind == "ptr":
            parts.append((val(when[k]), ("seti", node.what, rs[0])))
            continue
        if node.kind in K.JUDGED:
            parts.append((val(when[k]), ("comp", *rs[:2])))
            parts.append((val(when[k]) + 1, (K.JUDGED[node.kind], d, *{"wrap": rs[:2], "floor": rs[:1] * 2}[node.kind])))
            continue
        shared = len(slots_used[val(slot[k])]) == 2
        if shared and (node.kind == "mul" and rs[0] in K.MID or node.kind in ("add", "min", "max") and rs[0] in K.TOP) or node.kind == "iadd" and rs[0] < 8:
            rs = rs[::-1]
        part: tuple
        if node.kind == "lsh":
            part = ("lsh", d, rs[0], node.what)
        else:
            part = (K.SIGNS.get(node.kind, node.kind), d, *rs)
        parts.append((val(when[k]), part))
    parts += [(val(t), ("stk", c, val(reg[spec.stores[c]]))) for c, t in saves.items()]
    homes = {nodes[k].what: val(reg[k]) for k in home if val(home[k])}
    found = K.Schedule(every, tuple(sorted(parts, key=lambda p: (p[0], repr(p[1])))), homes)
    return found, sol.status_name(code)


def main() -> int:
    from dnfw.rift import modulo as K
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("module")
    ap.add_argument("loop")
    ap.add_argument("--every", default="1-64")
    ap.add_argument("--most", type=int, default=60)
    ap.add_argument("--seconds", type=float, default=300)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--apart", type=int, default=1)
    ap.add_argument("--aim", type=int, default=1)
    ap.add_argument("--short", action="store_true", help="the loop is run every sample: a constant's register costs an instruction")
    a = ap.parse_args()
    mod = importlib.import_module(f"dnfw.rift.{a.module}")
    spec, passes = mod.SPECS[a.loop](), mod.PASSES[a.loop]
    first, last = (int(x) for x in (a.every.split("-") * 2)[:2])
    for every in range(first, last + 1):
        s, how = solve(spec, every, a.most, a.seconds, a.workers, apart=a.apart, free_homes=not a.short, aim=a.aim)
        print(f"{a.loop}: every {every}: {how}", "" if s is None else f"a pass {K.length(s, 1)}, all {K.length(s, passes)}", flush=True)
        if s is not None:
            K.replay(spec, s, passes, mod.place(a.loop))
            print(f"    {a.loop!r}: {s!r},", flush=True)
            return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
