"""Anomaly rules over a snapshot's collectors: what a person (or Claude) should look at first.

`find(snap, bb_wait_s)` -> [{level: "alarm"|"warn"|"info", source, message}]. Every rule reads only what a collector
recorded, and says nothing when its data is missing (a collector that failed is itself reported).
"""

from __future__ import annotations

CPU_PCT = 90.0
HEAP_PCT = 90.0
BB_WAIT_S = 5.0
HEALTHY_BAD = {2: "no +Drive or ERASE MOD DATA", 3: "the root not read", 6: "the write failed"}


def _a(level: str, source: str, message: str) -> dict:
    return {"level": level, "source": source, "message": message}


def _get(snap: dict, name: str) -> dict | None:
    c = snap.get("collectors", {}).get(name)
    return c if isinstance(c, dict) and c.get("ok") else None


def _failed(snap: dict) -> list[dict]:
    return [_a("info" if c.get("skipped") else "warn", name, f"collector {'skipped' if c.get('skipped') else 'failed'}: {c.get('error')}")
            for name, c in snap.get("collectors", {}).items() if not c.get("ok")]


def _cpu(snap: dict) -> list[dict]:
    out = []
    m = _get(snap, "meter")
    if m:
        for key, label in (("c_pct", "ColdFire"), ("d_pct", "DSP")):
            if isinstance(m.get(key), (int, float)) and m[key] > CPU_PCT:
                out.append(_a("alarm", "meter", f"{label} load {m[key]} % (over {CPU_PCT:g} %)"))
        if isinstance(m.get("heap_pct"), (int, float)) and m["heap_pct"] > HEAP_PCT:
            out.append(_a("alarm", "meter", f"heap {m['heap_pct']} % used"))
        if m.get("heap_faults"):
            out.append(_a("warn", "meter", f"heap faults {m['heap_faults']}"))
    c = _get(snap, "counters")
    if c and c.get("dsp_load_max_pct", 0) > CPU_PCT:
        out.append(_a("warn", "counters", f"the DSP's highest load since the counters were reset: {c['dsp_load_max_pct']} %"))
    return out


def _link(snap: dict) -> list[dict]:
    out = []
    lk = _get(snap, "link")
    if not lk:
        return out
    v = lk["verdict"]
    if v.get("frames_moving") is False:
        out.append(_a("alarm", "link", "the audio frame counter did not move: audio is not running"))
    if v.get("pushes_moving") is False:
        since = v.get("frames_since_push")
        out.append(_a("alarm", "link", "link dead: no push to the DSP in the sample window"
                      + (f" ({since} frames since the last, {since / 1500:.1f} s)" if since is not None else "")))
    if v.get("skl_wd_fires"):
        out.append(_a("alarm", "link", f"the push watchdog fired {v['skl_wd_fires']} time(s) (resumes {v.get('skl_wd_resumes')})"))
    if v.get("skl_wd_run"):
        out.append(_a("alarm", "link", f"the push watchdog is skipping now ({v['skl_wd_run']} in a row)"))
    if v.get("holdoff"):
        out.append(_a("warn", "link", f"stock's push hold-off is {v['holdoff']} (nonzero skips every push; normal in the first second)"))
    if v.get("linklen") == 0:
        out.append(_a("warn", "link", "the link's length is 0 (every push is skipped)"))
    if v.get("dsp_reporting") is False:
        out.append(_a("warn", "link", "the DSP sent no link packet in the sample window"))
    d = v.get("dsp") or {}
    if d.get("drops"):
        out.append(_a("warn", "link", f"the DSP dropped {d['drops']} note-on(s) (mask {d.get('drop_mask', 0):#06x})"))
    if d.get("stale"):
        out.append(_a("warn", "link", f"the DSP saw {d['stale']} stale frame(s)"))
    return out


def _usb(snap: dict, bb_wait_s: float) -> list[dict]:
    out = []
    bb = _get(snap, "usb_blackbox")
    if not bb:
        return out
    s = bb["summary"]
    if s.get("usb_state") != 1:
        out.append(_a("alarm", "usb_blackbox", f"USB state {s.get('usb_state')} (1 is up)"))
    for k in [k for k in s if k.startswith("wait_")]:
        w = s[k]
        if w and w.get("s") is not None and w["s"] > bb_wait_s:
            out.append(_a("alarm", "usb_blackbox", f"{k} has had a waiter for {w['s']} s (over {bb_wait_s:g} s): who {w['who']}"))
    if s.get("watchdog_trips"):
        out.append(_a("warn", "usb_blackbox", f"USB watchdog tripped {s['watchdog_trips']} time(s)"))
    if s.get("midi_busy_s") is not None and s["midi_busy_s"] > bb_wait_s:
        out.append(_a("alarm", "usb_blackbox", f"the MIDI task has been busy for {s['midi_busy_s']} s"))
    if s.get("full_drops"):
        out.append(_a("warn", "usb_blackbox", f"{s['full_drops']} SysEx message(s) left out at 128"))
    if s.get("cut_sysex"):
        out.append(_a("info", "usb_blackbox", f"{s['cut_sysex']} SysEx cut by the next status byte"))
    return out


def _multitone(snap: dict) -> list[dict]:
    mt = _get(snap, "multitone")
    if not mt:
        return []
    i, out = mt["info"], []
    if i.get("healthy_state") in HEALTHY_BAD:
        out.append(_a("alarm", "multitone", f"healthy flag false: {HEALTHY_BAD[i['healthy_state']]} (healthy_state {i['healthy_state']})"))
    if i.get("tries"):
        out.append(_a("alarm", "multitone", f"tries {i['tries']}: the picked guest booted without reporting healthy"))
    if i.get("pending"):
        out.append(_a("warn", "multitone", "a pick is pending (chained and not yet healthy)"))
    return out


def _monitor(snap: dict) -> list[dict]:
    out = []
    f = _get(snap, "fault")
    if f and f.get("present"):
        out.append(_a("alarm", "fault", "an exception was recorded by the unit's reporter (DUMP FAULT: vector, PC, registers, stack)"))
    for name in ("dump_state", "dump_link", "dump_tasks"):
        d = _get(snap, name)
        if d and d.get("bad"):
            out.append(_a("info", name, f"{d['bad']} value(s) could not be read and read as 0"))
    r = _get(snap, "ring")
    if r and r.get("skipped"):
        out.append(_a("info", "ring", f"{len(r['skipped'])} ring record(s) overwritten while read"))
    return out


def _unit(snap: dict) -> list[dict]:
    out = []
    b = _get(snap, "buildinfo")
    if b and b.get("remote") is False:
        out.append(_a("info", "buildinfo", "REMOTE CONTROL is OFF: PEEK, SCREEN and PROFILE are refused"))
    s = _get(snap, "state")
    if s and s.get("armed"):
        out.append(_a("info", "state", "the unit is armed for keys" + (" (destructive)" if s.get("destructive") else "")))
    c = _get(snap, "counters")
    if c and (c.get("screen_torn") or c.get("refused")):
        out.append(_a("info", "counters", f"refused {c.get('refused')}, torn screens {c.get('screen_torn')}"))
    return out


def find(snap: dict, bb_wait_s: float = BB_WAIT_S) -> list[dict]:
    rules = _cpu(snap) + _link(snap) + _usb(snap, bb_wait_s) + _multitone(snap) + _monitor(snap) + _unit(snap) + _failed(snap)
    order = {"alarm": 0, "warn": 1, "info": 2}
    return sorted(rules, key=lambda a: order[a["level"]])
