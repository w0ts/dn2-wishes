"""The DN2's parameter reports to the host at one fixed rate (csrc/obrate; the User, 2026-12-20), on the ColdFire emulator.

Stock 1.12 sends one Overbridge message `30 05 | track | id | value` for every value set (the sound's observer 0x4003f6a0 ->
0x400d5a54 -> SEND 0x40132eae), each its own USB transfer (SEND's flush -> 0x4000501e). What is on the wire is taken
at 0x4000501e's entry (length, bytes); what stock would have sent, at 0x400d5a54's own call of SEND (class, track, id, value).

  cost     instructions of one report sent by stock (no host; a host reading), of one report queued, of the queue sent
  knobs    1, 2 and 8 knobs of SYN page 1 turned together, 3 counts every panel tick (121 a second; stock takes them
           as fast as its UI pass does)
           for 2 s, then 1 s at rest, with the active track changed in the middle (TRK + [TRIG]: stock's class 1b): per run the reports a
           second while turning, the rest of the wire, and the checks below
  overflow 160 reports of different (track, id) at once (more than the queue's 128), then at rest
Checks with the switch on (obr_on 1):
  - the reports while turning: at most 30.25 a second plus one (the first goes at once), the same for 1, 2 and 8 knobs;
  - every (track, id) stock would have reported has, last on the wire, the value stock reported last;
  - the wire's other messages are stock's, in stock's order, and for every parameter stock reported before one of them,
    its newest value then is on the wire before it;
  - each message is stock's (the same 28-byte header fields but the sequence byte, the same 6 bytes).
With --switch off: stock's behaviour (every report at once), for the numbers before.

Usage (bench): python -u scripts/emu_obrate.py --build BUILD.syx --snapshot SNAP [--switch on|off] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

REPORT_FN, REPORT_SEND, SEND, WIRE = 0x400D5A54, 0x400D5AC6, 0x40132EAE, 0x4000501E
HOST_READS, USB_ON, USB_SLOTS = 0x402FD194, 0xFC0B01C8, 0x402FD19C
RECORDS, RECORDS_N, REC_LEN = 0x401F83A4, 321, 60
TICKS_A_SECOND, OBR_TICKS = 121, 4
CAP = TICKS_A_SECOND / OBR_TICKS                    # 30.25 a second
CLASS_VALUE, CLASS_TRACK = 0x05, 0x1B
STEP_TICKS, COUNTS, TURN_S, REST_S = 1, 3, 2, 1


def rec_id(m, rec: int) -> int:
    """0x400d5a54's id of record REC (its field +20's low word; record 0's past the table)"""
    rec = rec if rec < RECORDS_N else 0
    return struct.unpack(">I", bytes(m.read(RECORDS + rec * REC_LEN + 20, 4)))[0] & 0xFFFF


class Watch:
    """what stock would send (events) and what goes on the wire, each with the panel tick"""

    def __init__(self, m, panel):
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K
        self.m, self.panel = m, panel
        self.events, self.wire = [], []

        def args(uc, n):
            return struct.unpack(f">{n}I", bytes(uc.mem_read(uc.reg_read(K.UC_M68K_REG_A7) + 4, 4 * n)))

        def on_event(uc, *_):                       # 0x400d5a54's jsr SEND: its arguments as stock passes them
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            _ob, _kind, cls, _w, pay, n, _x = struct.unpack(">7I", bytes(uc.mem_read(sp, 28)))
            track, ident, value = struct.unpack(">HHH", bytes(uc.mem_read(pay, 6)))
            self.events.append((self.tick(), cls & 0xFF, track, ident, value))

        def on_wire(uc, *_):
            n, buf = args(uc, 2)
            self.wire.append((self.tick(), bytes(uc.mem_read(buf, n))))
        m.uc.hook_add(UC_HOOK_CODE, on_event, begin=REPORT_SEND, end=REPORT_SEND)
        m.uc.hook_add(UC_HOOK_CODE, on_wire, begin=WIRE, end=WIRE)
        m.flush()                                   # (translated blocks keep no hook added after them)

    def tick(self) -> int:
        return self.panel.ticks() if self.panel.tclock else 0

    def clear(self):
        self.events.clear()
        self.wire.clear()


def parse(raw: bytes):
    """one transfer -> (kind, class, payload, header without its sequence byte)"""
    return raw[14], raw[15], raw[28:], raw[:5] + raw[6:28]


def quiet(m, panel, lay: dict) -> None:
    """run on until the paused instruction is outside csrc/obrate: a call made from here is then never inside a section
    the firmware runs with the interrupts off (the harness's pause is not an interrupt: it can stop a task anywhere)"""
    if "obr_take" not in lay:
        return
    lo, hi = lay["obr_take"] - 0x400, lay["obr_real_send"] + 0x10
    for _ in range(1000):
        if not lo <= m.pc < hi:
            return
        panel.settle(2_000)
    raise RuntimeError(f"the machine stays inside csrc/obrate ({m.pc:#x})")


def count_instructions(m, fn, *args, limit=20_000_000) -> tuple[int, int]:
    """FN(ARGS) in the paused machine -> (instructions, peripheral accesses 0xfc000000..)"""
    from emu_encoder_trace import guest
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
    n = [0, 0]

    def on_code(*_):
        n[0] += 1

    def on_mem(*_):
        n[1] += 1
    h = m.uc.hook_add(UC_HOOK_CODE, on_code)
    g = m.uc.hook_add(UC_HOOK_MEM_READ | UC_HOOK_MEM_WRITE, on_mem, begin=0xFC000000, end=0xFCFFFFFF)
    m.flush()
    try:
        guest(m, fn, *args, limit=limit)
    finally:
        m.uc.hook_del(h)
        m.uc.hook_del(g)
        m.flush()
    return n[0] - 2, n[1]           # (the sentinel's two nops)


def checks(w: Watch, say, label: str, switch_on: bool, turn_ticks: tuple[int, int]) -> dict:
    """the run's wire against its events -> its numbers"""
    reports = [(t, parse(raw)) for t, raw in w.wire if parse(raw)[:2] == (0x30, CLASS_VALUE)]
    others = [(t, parse(raw)) for t, raw in w.wire if parse(raw)[:2] != (0x30, CLASS_VALUE)]
    ev5 = [e for e in w.events if e[1] == CLASS_VALUE]
    evo = [e for e in w.events if e[1] != CLASS_VALUE]
    t0, t1 = turn_ticks
    # the queue sent at once because another message comes (the order rule): the reports right before another
    # message, at its tick; the rest is the paced rate
    forced = set()
    for n, (tw, raw) in enumerate(w.wire):
        if parse(raw)[:2] != (0x30, CLASS_VALUE):
            k = n - 1
            while k >= 0 and w.wire[k][0] == tw and parse(w.wire[k][1])[:2] == (0x30, CLASS_VALUE):
                forced.add(k)
                k -= 1
    paced = [w.wire[n][0] for n in range(len(w.wire)) if n not in forced and parse(w.wire[n][1])[:2] == (0x30, CLASS_VALUE)]
    during = [t for t in paced if t0 <= t < t1]
    secs = max((t1 - t0) / TICKS_A_SECOND, 1e-9)
    rate = len(during) / secs
    ev_rate = len([e for e in ev5 if t0 <= e[0] < t1]) / secs
    last_ev = {}
    for _t, _c, track, ident, value in ev5:
        last_ev[(track, ident)] = value
    last_wire = {}
    bad_form = []
    for _t, (_k, _c, pay, _hdr) in reports:
        if len(pay) != 6:
            bad_form.append(pay.hex())
            continue
        track, ident, value = struct.unpack(">HHH", pay)
        last_wire[(track, ident)] = value
    lost = [f"T{t + 1} id {i:#06x}: stock's last {v:#06x}, the wire's {last_wire.get((t, i), 'none')}"
            for (t, i), v in last_ev.items() if last_wire.get((t, i)) != v]
    extra = [f"T{t + 1} id {i:#06x}" for (t, i) in last_wire if (t, i) not in last_ev]
    # the other messages: stock's, in stock's order
    other_bad = []
    if len(others) != len(evo):
        other_bad.append(f"{len(others)} other messages on the wire, stock sent {len(evo)}")
    for (_t, (k, c, pay, _h)), e in zip(others, evo):
        if c != e[1]:
            other_bad.append(f"class {c:#04x} on the wire where stock sent {e[1]:#04x}")
    # before each other message: every report stock made before it is on the wire before it (that value or newer)
    order_bad = []
    for (tw, (_k, c, _p, _h)), e in zip(others, evo):
        at = w.wire.index(next(x for x in w.wire if x[0] == tw and parse(x[1])[1] == c))
        seen = {}
        for _t, raw in w.wire[:at]:
            k2, c2, pay, _hh = parse(raw)
            if (k2, c2) == (0x30, CLASS_VALUE) and len(pay) == 6:
                tr, i, v = struct.unpack(">HHH", pay)
                seen.setdefault((tr, i), []).append(v)
        idx = w.events.index(e)
        newest = {(ev[2], ev[3]): ev[4] for ev in w.events[:idx] if ev[1] == CLASS_VALUE}   # (older ones may merge)
        for (tr, i), v in newest.items():
            if v not in seen.get((tr, i), []):
                order_bad.append(f"T{tr + 1} id {i:#06x} = {v:#06x} (stock's newest before class {c:#04x}) not on the wire before it")
                break
    out = {"events": len(ev5), "events_per_s": round(ev_rate, 1), "reports": len(reports),
           "reports_per_s": round(rate, 1), "before_others": len(forced), "keys": len(last_ev), "others": len(others)}
    say(not lost and not extra, f"{label}: every moved value's last report arrives ({len(last_ev)} parameters)", lost[:6] + extra[:6])
    say(not bad_form, f"{label}: every report is 6 bytes, stock's form", bad_form[:4])
    say(not other_bad, f"{label}: the other messages are stock's, in its order ({len(evo)})", other_bad[:4])
    say(not order_bad, f"{label}: nothing reported before another message arrives after it", order_bad[:4])
    if switch_on:
        say(rate <= CAP + 1 / secs + 0.01, f"{label}: {rate:.1f} reports a second while turning (stock: {ev_rate:.1f}), at most {CAP:.2f}"
            f" (and {len(forced)} sent at once before another message)")
        say(len(forced) <= len(last_ev) * max(len(others), 1), f"{label}: before another message, each parameter once at most ({len(forced)})")
    else:
        say(len(reports) == len(ev5), f"{label}: switched off, every report at once as stock ({len(reports)} of {len(ev5)})")
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--switch", choices=("on", "off"), default="on")
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    import emu_rift_pick as RP
    from emu_encoder_trace import guest

    m, panel, lay, _descs, kit, commit = RP.world(a, "obrate")
    has = "obr_on" in lay
    on = a.switch == "on"
    if not has and on:
        raise SystemExit("this build has no csrc/obrate (obr_on): run it with --switch off")
    if has:
        m.write(lay["obr_on"], struct.pack(">I", 1 if on else 0))
    good, report = True, {"switch": a.switch, "obrate_built": has}

    def say(ok: bool, what: str, bad=()):
        nonlocal good
        good = good and ok
        print(("PASS " if ok else "FAIL ") + what + "".join(f"\n     {x}" for x in bad), flush=True)

    turns = RP.Turns(m, panel, lay, kit, commit)       # (its tick clock, its knob watch)
    t = turns.ui()
    commit(t, RP.FM)                                  # FM TONE: eight knobs on SYN page 1
    turns.page(0)
    w = Watch(m, panel)

    # cost: one report, instructions (the queue empty)
    quiet(m, panel, lay)
    cost = {}
    rec = next(r for r in range(200, RECORDS_N) if rec_id(m, r))
    m.write(lay["obr_on"], struct.pack(">I", 0)) if has else None
    m.write(USB_SLOTS, bytes(4))
    cost["stock, no host"] = count_instructions(m, REPORT_FN, 0, CLASS_VALUE, t, rec, 0x1234)
    m.write(HOST_READS, struct.pack(">I", 1))
    m.write(USB_ON, struct.pack(">I", 1))
    m.write(USB_SLOTS, bytes(4))
    try:
        cost["stock, a host reading"] = count_instructions(m, REPORT_FN, 0, CLASS_VALUE, t, rec, 0x1235)
    except Exception as exc:                          # the USB queue's hardware the emulator does not model
        cost["stock, a host reading"] = f"not measured: {exc}"
    m.write(HOST_READS, bytes(4))
    m.write(USB_SLOTS, bytes(4))
    if has:
        m.write(lay["obr_on"], struct.pack(">I", 1))
        cost["queued (a new parameter)"] = count_instructions(m, REPORT_FN, 0, CLASS_VALUE, t, rec, 0x1236)
        for k in range(7):
            guest(m, REPORT_FN, 0, CLASS_VALUE, t, rec + 1 + k, 0x1000 + k)          # (the machine paused where it was)
        cost["queued (the 8th waiting, merged)"] = count_instructions(m, REPORT_FN, 0, CLASS_VALUE, t, rec + 7, 0x1237)
        base = count_instructions(m, REPORT_FN, 0, CLASS_TRACK, t, 15, t)    # 8 waiting: sent first
        cost["another message after 8 waiting (8 sends + the message)"] = base
        cost["another message, nothing waiting"] = count_instructions(m, REPORT_FN, 0, CLASS_TRACK, t, 15, t)
        m.write(lay["obr_on"], struct.pack(">I", 1 if on else 0))
    report["cost"] = cost
    print("cost (instructions, peripheral accesses):", json.dumps(cost), flush=True)
    panel.run_ticks(TICKS_A_SECOND)                    # anything left goes
    w.clear()

    report["knobs"] = {}
    for encs in ((0,), (0, 1), tuple(range(8))):
        label = f"{len(encs)} knob{'s' if len(encs) > 1 else ''}"
        if turns.ui() != t:
            turns.track(t)
            turns.page(0)
        panel.run_ticks(TICKS_A_SECOND)
        w.clear()
        t0 = w.tick()
        steps = TURN_S * TICKS_A_SECOND // STEP_TICKS
        for k in range(steps):
            turns.feed(encs, COUNTS if (k // 20) % 2 == 0 else -COUNTS)
            panel.run_ticks(STEP_TICKS)
            if k == steps // 2:
                turns.track((t + 1) % 16)                   # TRK + [TRIG]: stock's own active-track message (class 1b)
                turns.page(0)
        t1 = w.tick()
        panel.run_ticks(REST_S * TICKS_A_SECOND)
        report["knobs"][label] = checks(w, say, label, on, (t0, t1))
        print(f"  {label}: {report['knobs'][label]}", flush=True)

    # overflow: more parameters than the queue holds, at once
    w.clear()
    n = 0
    quiet(m, panel, lay)
    for tr in range(16):
        for r in range(200, RECORDS_N):
            if n == 160:
                break
            guest(m, REPORT_FN, 0, CLASS_VALUE, tr, r, 0x4000 + n)
            n += 1
    panel.run_ticks((160 // int(CAP) + 2) * TICKS_A_SECOND if on else TICKS_A_SECOND)
    report["overflow"] = checks(w, say, f"{n} parameters at once", False, (0, 1)) if not on else None
    if on:
        reports = [x for x in w.wire if parse(x[1])[:2] == (0x30, CLASS_VALUE)]
        evk = {(e[2], e[3]): e[4] for e in w.events if e[1] == CLASS_VALUE}
        wk = {}
        for _t, raw in reports:
            tr, i, v = struct.unpack(">HHH", parse(raw)[2])
            wk[(tr, i)] = v
        lost = [k for k, v in evk.items() if wk.get(k) != v]
        say(not lost and len(reports) == len(evk), f"{n} parameters at once (a queue of 128): each arrives once, its value "
            f"({len(reports)} reports for {len(evk)})", [str(x) for x in lost[:6]])
        report["overflow"] = {"reports": len(reports), "parameters": len(evk)}
    if has:
        report["counters"] = {k: m.long(lay[k]) for k in ("obr_queued", "obr_merged", "obr_sent", "obr_full", "obr_before")}
        print("counters:", report["counters"], flush=True)
    report["pass"] = good
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
