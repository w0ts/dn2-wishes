"""`dn2test why-cpu`: "the CPU is high" as one command (docs/design/system/remote-debug-plan.md, section 1).

    find_code_json(ident, hints)  -> (path | None, line)   the build's waverider_code.json, matched by the CRC
    summary(res, ident, meter)    -> dict                  the short answer: busy, audio interrupt, ours vs stock, top
    text(summary)                 -> str                   the same, for a person

Host only: it runs the existing PROFILE (profile.py) and puts the build's identity, the meter and the
symbols together. It never guesses which symbol file belongs to the unit: the code JSON is used only if its
CRC-32 over the unit's code range equals the unit's (buildid.py); otherwise the report says so and names
our functions by chunk.
"""

from __future__ import annotations

import pathlib

from . import buildid
from .protocol import BuildId

TOP = 20
AUDIO_IPL = "5"          # the audio interrupt's mask level (remote-debug-plan.md: about half the CPU)


def find_code_json(ident: BuildId | None, hints: list[pathlib.Path]) -> tuple[pathlib.Path | None, str]:
    """the first of HINTS (files, or folders searched for waverider_code.json) whose code CRC is the unit's"""
    if ident is None:
        return None, "the unit's build has no identity (older build): our functions are named by chunk"
    files: list[pathlib.Path] = []
    for h in hints:
        if h.is_file():
            files.append(h)
        elif h.is_dir():
            files += sorted(h.rglob("waverider_code.json"))
    tried = []
    for f in files:
        ok, line = buildid.match(ident, f)
        if ok:
            return f, line
        tried.append(line)
    why = "; ".join(tried[:3]) if tried else "no waverider_code.json found"
    return None, f"no symbol file matches the unit ({why}): our functions are named by chunk"


def _top(d: dict, n: int) -> list[dict]:
    return [{"name": k, "pct": round(v, 2)} for k, v in list(d.items())[:n]]


def summary(res: dict, ident: BuildId | None, meter_pm: int | None, symbols_line: str) -> dict:
    """the short answer from analyse()'s result"""
    if not res.get("samples"):
        return {"ok": False, "why": "the profiler returned no samples", "symbols": symbols_line}
    origin = res["origin_pct"]
    ours = sum(v for k, v in origin.items() if k != "stock")
    busy = res["busy_pct"]
    ipl = res["ipl_pct"]
    audio = ipl.get(AUDIO_IPL, 0.0)
    task = res["ipl_pct"].get("0", 0.0)
    return {
        "ok": True,
        "build": res["build"],
        "code_crc": f"{ident.crc:08x}" if ident else None,
        "symbols": symbols_line,
        "seconds": res["clocks"].get("elapsed_s"),
        "samples": res["samples"],
        "busy_pct": round(busy, 1),
        "idle_pct": round(res["idle_pct"], 1),
        "meter_c_pct_before": None if meter_pm is None else meter_pm / 10.0,
        "meter_c_pct_during": res["meter_c_pct"],
        "audio_interrupt_pct": round(audio, 1),
        "task_level_pct": round(task, 1),
        "ours_pct": round(ours, 1),
        "stock_pct": round(origin.get("stock", 0.0), 1),
        "top_functions": _top({k: v for k, v in res["functions_pct"].items() if k != "idle"}, TOP),
        "top_tasks": [{"tcb": t, "pct": round(p, 1), "top": _top(res["task_top"].get(t, {}), 4)}
                      for t, p in list(res["tasks_pct"].items())[:5]],
        "late_us": res.get("late_us"),
        "notes": res.get("notes", []),
    }


def verdict(s: dict) -> str:
    if not s["ok"]:
        return s["why"]
    first = s["top_functions"][0] if s["top_functions"] else {"name": "?", "pct": 0}
    return (f"busy {s['busy_pct']} % ({s['audio_interrupt_pct']} % at the audio interrupt's level, "
            f"{s['task_level_pct']} % at task level); ours {s['ours_pct']} %, stock {s['stock_pct']} %; "
            f"biggest: {first['name']} {first['pct']} %")


def text(s: dict) -> str:
    if not s["ok"]:
        return f"why-cpu: {s['why']}\nsymbols: {s['symbols']}\n"
    lines = [f"why-cpu: {verdict(s)}", f"build {s['build']} (code CRC {s['code_crc']})",
             f"symbols: {s['symbols']}", f"{s['samples']:,} samples over {s['seconds']:.1f} s", ""]
    m = s["meter_c_pct_during"]
    if m:
        lines.append(f"the meter's C during the run: mean {m['mean']:.1f} %, {m['min']:.1f}..{m['max']:.1f}")
    lines += ["", f"top {len(s['top_functions'])} functions (% of all samples):"]
    lines += [f"  {f['pct']:6.2f}  {f['name']}" for f in s["top_functions"]]
    lines += ["", "tasks (mask 0, by the running TCB):"]
    for t in s["top_tasks"]:
        lines.append(f"  {t['tcb']}  {t['pct']:5.1f} %  " + ", ".join(f"{x['name']} {x['pct']}" for x in t["top"]))
    if s["notes"]:
        lines += ["", "notes: " + "; ".join(s["notes"])]
    return "\n".join(lines) + "\n"
