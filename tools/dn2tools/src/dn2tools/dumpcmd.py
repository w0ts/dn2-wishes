"""`dump [id|state|dir]`: the unit's own DUMP (protocol.Dump, decoded from the field table the unit sends: names, types,
widths, counts, the address each value came from). A LIMITED fallback, made of primitives, only for builds WITHOUT the
monitor (capability MON); every line it prints says so.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources

from . import protocol as P
from .session import Session

KIT_PTR, SOUND_BASE, SOUND_STRIDE, SOUND_TYPE, FRAMES = 0x800052A0, 52, 1163, 0xDE, 0x4058F8D4   # csrc/devtest/devtest.c
SHOWN = 16


@dataclass(frozen=True)
class Row:
    name: str
    address: int                 # the first element's source address, 0 = none known
    type: str
    count: int
    values: list
    computed: bool = False
    note: str = ""


WIDE_NOTE = "a lamp's wide machine (LAMPS STATUS op 4 names it: dn2lamps.py status)"   # runtime slots 64..95 (2026-12-18)


def machine_names() -> dict[int, str]:
    return {int(k): v for k, v in json.loads((resources.files("dn2tools") / "data" / "machine_types.json").read_text())["types"].items()}


def rows_of(d: P.Dump) -> list[Row]:
    return [Row(f.name, f.address, f.type, f.count, f.values, f.computed) for f in d.fields]


def table(rows: list[Row]) -> str:
    out = [f"{'address':10s}  {'name':9s} {'type':5s} {'n':>3s}  values"]
    for r in rows:
        a = f"{r.address:#010x}" if r.address else "-"
        vals = r.values[:SHOWN]
        text = " ".join(f"{v:#x}" if isinstance(v, int) and not isinstance(v, bool) and (v > 9 or v < 0) and r.type != "int" else str(v) for v in vals)
        more = f" ... (+{len(r.values) - SHOWN})" if len(r.values) > SHOWN else ""
        out.append(f"{a:10s}  {r.name:9s} {r.type:5s} {r.count:>3d}  {text}{more}" + ("  (computed)" if r.computed else "") + (f"  {r.note}" if r.note else ""))
    return "\n".join(out) + "\n"


def to_json(rows: list[Row]) -> list[dict]:
    return [{"name": r.name, "address": f"{r.address:#010x}" if r.address else None, "type": r.type, "count": r.count,
             "computed": r.computed, "values": r.values, **({"note": r.note} if r.note else {})} for r in rows]


def fallback(s: Session) -> tuple[list[Row], str]:
    """LIMITED (no monitor in this build): audio frames, the kit pointer, each track's machine (kit + 52 + 1163 t + 0xDE),
    STATE and the meter. Track names, voice slots, features and transport are not here, and nothing is guessed."""
    out = [Row("frames", FRAMES, "uint", 1, [s.peek_fmt(FRAMES, "u32")])]
    kit = s.peek_fmt(KIT_PTR, "u32")
    out.append(Row("kit", KIT_PTR, "ptr", 1, [kit]))
    names = machine_names()
    for t in range(16):
        a = kit + SOUND_BASE + SOUND_STRIDE * t + SOUND_TYPE
        try:
            v = s.peek_fmt(a, "i8")
            out.append(Row(f"mtype{t + 1}", a, "int", 1, [v], note=names.get(v) or (WIDE_NOTE if 64 <= v <= 95 else "reserved/unknown")))
        except ValueError as e:
            out.append(Row(f"mtype{t + 1}", a, "text", 1, [f"unreadable: {e}"]))
    st = s.ask("state")
    out += [Row(f"state.{k}", 0, "text", 1, [str(st[k])], True) for k in ("armed", "pending", "inserts")]
    m = s.ask("tlm")
    out += [Row(f"meter.{k}", 0, "text", 1, [str(m[k])], True) for k in ("d_pct", "c_pct", "heap_pct", "voices")]
    return out, "LIMITED fallback (this build has no monitor/DUMP): addresses shown only where the host knows them"


def dump(s: Session, which: str = "", arg: int = 0) -> tuple[list[Row], str, P.Dump | None]:
    if not s.has_monitor():
        rows, how = fallback(s)
        return rows, how, None
    d = s.dump(which or "STATE", arg)
    name = next((k for k, v in P.DUMP_IDS.items() if v == d.dump_id), str(d.dump_id))
    return rows_of(d), f"device DUMP {name}" + (f" {arg}" if arg else "") + (f"  ({d.bad} unreadable value(s) read as 0)" if d.bad else ""), d
