"""The snapshot's collectors: one small function per source, `run(env) -> dict` (the data only; snapshot.run_collector
adds ok / error / timing and catches anything that goes wrong). Read only, see snapshot.py.

To add a source: write `def mything(env) -> dict` here and add one `Collector("mything", NEEDED_CAP_OR_None, C.mything,
"what it reads")` line to snapshot.COLLECTORS. Put its anomaly rules (if any) in anomalies.py.
"""

from __future__ import annotations

import json
import struct
from importlib import resources
from typing import TYPE_CHECKING

from . import layouts as L
from . import linkrec, screen, usbbox
from . import protocol as P

if TYPE_CHECKING:
    from .snapshot import Env

MT_INFO_NAMES = ("proto", "receiving", "rx_slot", "next", "pick", "pending", "tries", "booted_as_guest", "slots",
                 "healthy_state", "healthy_calls", "root_flags")
MT_HEALTHY = {0: "not run", 1: "not booted as a guest", 2: "no +Drive or ERASE MOD DATA", 3: "the root not read",
              4: "nothing pending", 5: "the root written (pending 0, tries 0)", 6: "the write failed"}   # csrc/multitone/guestrx.c


def buildinfo(env: Env) -> dict:
    return {**buildinfo_of(env.ch), "symbols": env.code_line}


def buildinfo_of(ch) -> dict:
    info = ch.info()
    out = {"label": info.label, "os": info.os, "proto": info.proto, "remote": info.remote,
           "caps": [n for n in P.CAPS if info.has(n)], "ticks_per_s": info.ticks_per_s}
    ident = ch.identity()
    if ident is not None:
        out.update({"mod_version": ident.mod_version, "code_crc": f"{ident.crc:08x}", "code_lo": hex(ident.code_lo),
                    "code_len": ident.code_len})
    else:
        out["note"] = "this build has no identity (older build)"
    return out


def counters(env: Env) -> dict:
    return env.ch.counters()


def state(env: Env) -> dict:
    return state_of(env.ch)


def state_of(ch) -> dict:
    s = ch.state()
    return {"frames": s.frames, "tick": s.tick, "armed": s.armed, "destructive": s.destructive, "held": list(s.held),
            "pending": s.pending, "machine_types": list(s.machine_types), "inserts": [list(i) for i in s.inserts],
            "glass_inverted": s.glass_inverted}


def screen_(env: Env) -> dict:
    buf = env.ch.screen()
    return {"hash": f"{P.fnv1a(buf):08x}", "lines": screen.text(buf).split("\n")}


def meter(env: Env) -> dict:
    return meter_of(env.ch.unit)


def meter_of(unit) -> dict:
    t = unit.tlm()
    return {"d_pct": t.d_pct, "c_pct": t.c_pct, "heap_pct": None if t.heap_pct is None else round(t.heap_pct, 1),
            "d_peak_pct": t.d_peak_pct, "c_peak_pct": t.c_peak_pct, "heap_faults": t.heap_faults,
            "ins_skips": t.ins_skips, "hold_drops": t.hold_drops, "frame_cost_pct": round(t.cost_pct, 1),
            "voices": t.voices, "skipped_voices": t.skipped_voices}


def usb_blackbox(env: Env) -> dict:
    return usbbox_of(env.ch.unit)


def usbbox_of(u) -> dict:
    return {"summary": usbbox.summary(u.call(P.USBBOX, b"\x00")), "history": usbbox.history(u.call(P.USBBOX, b"\x01"))}


def link(env: Env) -> dict:
    samples = linkrec.capture(env.ch, env.layout, env.link_samples, env.link_gap_s)
    out = {"verdict": linkrec.verdict(samples), "last": samples[-1], "samples": len(samples)}
    gone = linkrec.missing(env.layout)
    if gone:
        out["missing_words"] = gone
        out["note"] = ("no link record in the layout: " + (env.code_line or "no waverider_code.json matched the unit")
                       + " (--layout FILE names one)")
    return out


def multitone(env: Env) -> dict:
    return multitone_of(env.ch.unit)


def multitone_of(unit) -> dict:
    r = unit.mt_request(1)
    if r is None:
        raise RuntimeError("no answer to Multitone INFO (a build without the receiver, or this unit has no such channel)")
    status, d = r
    if status:
        raise RuntimeError(f"Multitone INFO answered status {status} (4: no +Drive, or ERASE MOD DATA running)")
    n = min(len(d) // 4, len(MT_INFO_NAMES))
    info = dict(zip(MT_INFO_NAMES, struct.unpack(f">{n}I", d[:4 * n])))
    if "healthy_state" in info:
        info["healthy_text"] = MT_HEALTHY.get(info["healthy_state"], "?")
    return {"info": info}


def _region_value(env: Env, r: dict) -> object:
    addr, n = int(r["address"], 0), int(r["len"])
    raw = env.ch.peek(addr, n)
    dec = r.get("decode", "hex")
    if dec.startswith("layout:"):
        lay = env.layouts[dec.split(":", 1)[1]]
        return L.decode(lay, env.ch.peek, env.syms.resolve, addr)
    if dec in L.FMT:
        c, w = L.FMT[dec]
        return list(struct.unpack(f">{n // w}{c}", raw[:n // w * w])) if n > w else struct.unpack(">" + c, raw[:w])[0]
    return raw.hex()


def regions(env: Env) -> dict:
    out = {}
    for r in env.regions:
        try:
            out[r["name"]] = {"address": r["address"], "value": _region_value(env, r)}
        except Exception as e:  # one refused region must not hide the others
            out[r["name"]] = {"address": r["address"], "error": f"{type(e).__name__}: {e}"}
    return {"regions": out}


def load_regions(extra: str | None = None) -> tuple[dict, ...]:
    table = json.loads((resources.files("dn2tools") / "data" / "snapshot_regions.json").read_text())
    if extra:
        import pathlib
        table += json.loads(pathlib.Path(extra).read_text())
    for r in table:
        a, n = int(r["address"], 0), int(r["len"])
        if not in_peek_range(a, n):
            raise ValueError(f"region {r['name']!r}: {a:#x}+{n} is outside what PEEK serves")
    return tuple(table)


PEEK_RANGES = ((0x40000000, 0x48000000), (0x80000000, 0x80010000), (0x4E6E7100, 0x4E6E8100))


def in_peek_range(addr: int, n: int) -> bool:
    return any(lo <= addr and addr + n <= hi for lo, hi in PEEK_RANGES)


def profile(env: Env) -> dict:
    if env.profile_s <= 0:
        return {"note": "not run (--profile SECONDS)", "ran": False}
    from . import profile as PR
    from . import symbols as S
    from . import whycpu as W
    ours, regs = S.ours_from_code_json(env.code_json) if env.code_json else ({}, [])
    sym = S.Symbols.build({k: v[0] for k, v in S.STOCK_NAMES.items()}, ours, regs)
    ident = env.ch.identity()
    run = PR.run(env.ch, env.profile_s, 997, "auto", "snapshot", log=lambda *_a: None)
    meter_pm = None
    s = W.summary(PR.analyse(run, sym), ident, meter_pm, env.code_line)
    return {"ran": True, "summary": s, "verdict": W.verdict(s)}


# --- the debug monitor's read-only sources (build needs capability MON; every one is a read) -------------------

def monitor_info(env: Env) -> dict:
    i = env.ch.mon_info()
    return {"proto": i.proto, "max_peek": i.max_peek, "caps": [n for n in P.MON_CAPS if i.has(n)], "dumps": i.dumps,
            "dsp_peek": i.dsp, "call_state": i.call_state,
            "regions": [{"id": g.id, "name": g.name, "saved": g.saved, "flags": g.flags} for g in i.regions]}


def _dump(env: Env, name: str) -> dict:
    d = env.ch.dump(name)
    return {"bad": d.bad, "fields": d.as_dict()}


def dump_state(env: Env) -> dict:
    return _dump(env, "STATE")


def dump_link(env: Env) -> dict:
    return _dump(env, "LINK")


def dump_tasks(env: Env) -> dict:
    return _dump(env, "TASKS")


def fault_record(env: Env) -> dict:
    out = _dump(env, "FAULT")
    out["present"] = bool(out["fields"]["present"]["values"][0])
    return out


def frame_ring(env: Env) -> dict:
    from . import framering
    r = framering.read_ring(env.ch, 40)
    return {"present": r["present"], "reason": r["reason"], "total": r.get("total"), "dropped": r.get("dropped"),
            "newest_frames": r.get("newest_frames"), "skipped": r["skipped"], "records": r["records"][-10:],
            "text": framering.format_text(r).split("\n")[:14]}
