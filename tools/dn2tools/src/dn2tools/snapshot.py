"""`dn2test snapshot`: everything we can learn about a DN2's state in one command, as one JSON file.

    Collector(name, needs, run)    one source; run(env) -> dict, never raises (failures come back as ok=False)
    COLLECTORS                     the registry: adding a source = one function (collectors.py) + one line here
    take(env, names)               -> the snapshot dict (all collectors, timestamps, tool version, anomalies)
    diff(a, b)                     -> what changed between two snapshots
    summary_text(snap)             -> the short human summary (anomalies first)

Read only: the collectors use only reads (BUILDINFO, COUNTERS, STATE, SCREEN, TLM, USBBOX, PEEK, Multitone's INFO, and the monitor's
INFO and DUMP: never POKE, CALL, SELECT). The one opt-in exception is `profile` (PROFILE, command 43: the profiler's own RAM and a DMA
timer), which runs only with --profile SECONDS. Never KEY, ARM, SWITCH.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from . import anomalies, collectors as C
from .layouts import Layout
from .symtab import SymTable

TOOL_VERSION = 1
VOLATILE = frozenset({"_ms", "tick", "frames", "t", "ui_samples", "last_cnt", "frames_since_push"})


@dataclass(frozen=True)
class Env:
    """what a collector may use"""
    ch: object                         # a TestChannel
    syms: SymTable
    layouts: dict[str, Layout]
    regions: tuple[dict, ...]
    layout: dict                       # the build's `layout` words (waverider_code.json), {} when none matched
    code_json: str | None = None
    code_line: str = ""
    profile_s: float = 0.0
    link_samples: int = 5
    link_gap_s: float = 0.2


@dataclass(frozen=True)
class Collector:
    name: str
    needs: str | None                  # a capability name (protocol.CAPS) the build must have, or None
    run: Callable[[Env], dict]
    about: str = ""


COLLECTORS: tuple[Collector, ...] = (
    Collector("buildinfo", None, C.buildinfo, "which build: version, code CRC, capabilities, REMOTE CONTROL"),
    Collector("counters", "COUNTERS", C.counters, "the test channel's counters"),
    Collector("state", "STATE", C.state, "frames, keys held, machines, inserts, armed"),
    Collector("screen", "SCREEN", C.screen_, "the 128 x 64 glass as text art"),
    Collector("meter", None, C.meter, "the system meter (TLM): DSP %, ColdFire %, heap %, skips"),
    Collector("usb_blackbox", None, C.usb_blackbox, "the USB black box: waits and their age, last SysEx"),
    Collector("link", "PEEK", C.link, "the ColdFire -> DSP link record, the push watchdog, the DSP's own record"),
    Collector("multitone", None, C.multitone, "Multitone INFO: pick, pending, tries, healthy"),
    Collector("monitor", "MON", C.monitor_info, "the debug monitor's INFO: capabilities, regions"),
    Collector("dump_state", "MON", C.dump_state, "the unit's DUMP STATE (fields with their addresses)"),
    Collector("dump_link", "MON", C.dump_link, "the unit's DUMP LINK"),
    Collector("dump_tasks", "MON", C.dump_tasks, "the unit's DUMP TASKS: TCBs, saved PC / SR, stack use"),
    Collector("fault", "MON", C.fault_record, "the last exception's record (DUMP FAULT)"),
    Collector("ring", "PEEK", C.frame_ring, "the frame record ring: what the DSP was told (newest 40 records, last 10 kept)"),
    Collector("regions", "PEEK", C.regions, "PEEK of the named regions (data/snapshot_regions.json)"),
    Collector("profile", "PROFILE", C.profile, "a CPU profile (only with --profile SECONDS)"),
)


def names() -> list[str]:
    return [c.name for c in COLLECTORS]


def run_collector(c: Collector, env: Env) -> dict:
    """one collector, timed; never raises: any failure is recorded as ok=False with its type and message"""
    t0 = time.perf_counter()
    try:
        info = None if c.needs is None else env.ch.info()
        if c.needs and info is not None and not info.has(c.needs):
            out = {"ok": False, "skipped": True, "error": f"the build ({info.label}) has no {c.needs}"}
        else:
            out = {"ok": True, **c.run(env)}
    except Exception as e:  # the boundary of every collector: recorded in the file, never hidden
        out = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    out["_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return out


def take(env: Env, only: list[str] | None = None, bb_wait_s: float = anomalies.BB_WAIT_S, target: str = "") -> dict:
    chosen = [c for c in COLLECTORS if only is None or c.name in only]
    snap = {"tool": "dn2test snapshot", "version": TOOL_VERSION, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "epoch": round(time.time(), 3), "target": target,
            "collectors": {c.name: run_collector(c, env) for c in chosen}}
    snap["anomalies"] = anomalies.find(snap, bb_wait_s)
    return snap


# --- diff ---------------------------------------------------------------------------------------------

def _flat(d, prefix: str = "") -> dict[str, object]:
    out: dict[str, object] = {}
    if isinstance(d, dict):
        for k, v in d.items():
            out.update(_flat(v, f"{prefix}.{k}" if prefix else str(k)))
    elif isinstance(d, list) and not all(isinstance(x, (int, float, str, bool, type(None))) for x in d):
        for i, v in enumerate(d):
            out.update(_flat(v, f"{prefix}[{i}]"))
    else:
        out[prefix] = d
    return out


def diff(a: dict, b: dict) -> list[dict]:
    """-> [{path, a, b}] for every value that differs, appeared or disappeared; counters that always move
    (VOLATILE: frames, ticks, timings) are left out; the screen is compared by its hash"""
    fa, fb = _flat(a.get("collectors", {})), _flat(b.get("collectors", {}))
    out = []
    for path in sorted(set(fa) | set(fb)):
        leaf = path.rsplit(".", 1)[-1].split("[")[0]
        if leaf in VOLATILE or path.startswith("screen.lines"):
            continue
        va, vb = fa.get(path, "<absent>"), fb.get(path, "<absent>")
        if va != vb:
            out.append({"path": path, "a": va, "b": vb})
    ka, kb = {(x["source"], x["message"]) for x in a.get("anomalies", [])}, {(x["source"], x["message"]) for x in b.get("anomalies", [])}
    for src, msg in sorted(kb - ka):
        out.append({"path": f"anomaly.{src}", "a": "<none>", "b": msg})
    for src, msg in sorted(ka - kb):
        out.append({"path": f"anomaly.{src}", "a": msg, "b": "<gone>"})
    return out


def diff_text(changes: list[dict]) -> str:
    if not changes:
        return "no differences (frames, ticks and timings left out)\n"
    lines = [f"{len(changes)} difference(s):"]
    for c in changes:
        d = ""
        if isinstance(c["a"], int) and isinstance(c["b"], int) and not isinstance(c["a"], bool):
            d = f"  ({c['b'] - c['a']:+d})"
        lines.append(f"  {c['path']}: {c['a']} -> {c['b']}{d}")
    return "\n".join(lines) + "\n"


# --- the human summary --------------------------------------------------------------------------------

def _line(name: str, r: dict) -> str:
    if not r.get("ok"):
        return f"  {name:13s} FAILED  {r.get('error', '')}"
    brief = {
        "buildinfo": lambda: f"{r['label']} (mod {r.get('mod_version')}, code CRC {r.get('code_crc')}), REMOTE {r.get('remote')}",
        "counters": lambda: f"commands {r.get('commands')}, refused {r.get('refused')}, DSP load max {r.get('dsp_load_max_pct')} %",
        "state": lambda: f"armed {r['armed']}, keys held {len(r['held'])}, pending {r['pending']}",
        "screen": lambda: f"hash {r['hash']}",
        "meter": lambda: f"DSP {r['d_pct']} %, ColdFire {r['c_pct']} %, heap {r['heap_pct']} %",
        "usb_blackbox": lambda: f"state {r['summary']['usb_state']}, DTD free {r['summary']['dtd_free']}, "
                                f"watchdog trips {r['summary']['watchdog_trips']}",
        "link": lambda: f"frames moving {r['verdict']['frames_moving']}, pushes moving {r['verdict']['pushes_moving']}",
        "multitone": lambda: f"pick {r['info'].get('pick')}, pending {r['info'].get('pending')}, tries {r['info'].get('tries')}",
        "regions": lambda: f"{len(r['regions'])} regions",
        "monitor": lambda: f"proto {r['proto']}, caps {','.join(r['caps'])}, {len(r['regions'])} regions",
        "dump_state": lambda: f"{len(r['fields'])} fields, {r['bad']} unreadable",
        "dump_link": lambda: f"{len(r['fields'])} fields, {r['bad']} unreadable",
        "dump_tasks": lambda: f"{len(r['fields'])} fields, {r['bad']} unreadable",
        "fault": lambda: "a FAULT IS RECORDED" if r["present"] else "none recorded",
        "ring": lambda: f"{r['total']} records" if r["present"] else r["reason"][:60],
        "profile": lambda: r.get("verdict") or r.get("note", ""),
    }.get(name)
    try:
        text = brief() if brief else ""
    except (KeyError, TypeError):
        text = "(unexpected shape: see the JSON)"
    return f"  {name:13s} ok      {text}"


def summary_text(snap: dict) -> str:
    lines = [f"dn2test snapshot v{snap['version']}  {snap['time']}  {snap.get('target', '')}", ""]
    an = snap.get("anomalies", [])
    lines.append(f"ANOMALIES ({len(an)}):" if an else "ANOMALIES: none found")
    lines += [f"  [{a['level']}] {a['source']}: {a['message']}" for a in an]
    lines += ["", "collectors:"] + [_line(n, r) for n, r in snap["collectors"].items()]
    scr = snap["collectors"].get("screen", {})
    if scr.get("ok"):
        lines += ["", "screen:"] + [f"  |{ln}|" for ln in scr["lines"]]
    return "\n".join(lines) + "\n"
