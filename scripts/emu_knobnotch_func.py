"""FUNC + turn scenarios of emu_knobnotch.py (2026-12-10, the User: "i want our pages to work as stock!"): FUNC held while
turning jumps as stock's knobs do (csrc/knobs/notch.c kn_func_rec): a plain control of ours to its default, a
route's depth to 0 (deleted), ENV2's H to 0 % then -100 %, at stock's knob rate; the notch has no hold. Imported by
emu_knobnotch.py (its rig, `send`, constants)."""

from __future__ import annotations

import struct


def scenarios(KN):
    """-> {name: scenario}, built on the module KN (emu_knobnotch: rig, send, approach, check, constants)"""
    MO, MX, check = KN.MO, KN.MX, KN.check
    N = KN.N

    def scenario_func(a, report, sym):
        r = KN.rig(a, sym, "func")
        m, panel = r.m, r.panel
        panel.tap(KN.AMP)
        panel.settle(20_000_000)
        pan = MO.record(m, 71)[1]
        r.put(pan, N + 0x300)
        KN.approach(r, KN.KNOB_G, pan, -2, N + 0x100, most=12)    # a knob turn first: the setter's object
        this = r.this.get(KN.SETTER)
        check("func: the sound setter's object seen", bool(this), f"{r.this}")
        if not this:
            return
        r.pause()
        tcb = m.long(KN.CUR_TCB)
        clock = m.long(MO.FRAMES)

        def state(item, func, d=3):
            for name, v in (("kn_cur", KN.KNOB_G + 1 if item else 0), ("kn_d", d & 0xFFFFFFFF), ("kn_tcb", tcb),
                            ("smp_func_held", int(func)), ("smp_knob_d", d & 0xFFFFFFFF), ("smp_knob_at", clock)):
                m.write(sym[name], struct.pack(">I", v))
            m.flush()

        def call(slot, rec, old, v):
            r.put(slot, old)
            MO.guest(m, KN.SETTER, this, rec, v, 0, 1, 0)
            return r.word(slot)
        state(True, True, -2)                           # the notch: PAN down across C, FUNC held: not caught
        free = call(pan, 71, N + 0x100, N - 0x100)
        state(True, False, -2)
        caught = call(pan, 71, N + 0x100, N - 0x100)
        check("func: PAN turned down across C with FUNC held is written as it comes (no notch); without FUNC it is caught",
              free == N - 0x100 and caught == N, f"FUNC {free:#06x}, released {caught:#06x}")
        check("func: PERC's plain control", MO.set_machine(m, panel, 0, 5) == 5)
        rec = 254                                       # PERC's HOLD (0..127): no jump of its own
        slot = MO.record(m, rec)[1]
        rw = MO.record(m, rec)
        lo, hi = rw[2] >> 8, rw[3] >> 8
        got = {}

        def walk(old, d, most=30):                      # FUNC held, D counts a record: the values in turn, OLD first
            r.put(slot, old)
            seen = [old]
            for _ in range(most):
                MO.guest(m, KN.SETTER, this, rec, r.word(slot) + (0x100 if d > 0 else -0x100), 0, 1, 0)
                seen.append(r.word(slot))
                if len(seen) > 12 and seen[-1] == seen[-12]:
                    break                               # (settled)
            return seen
        for name, d, old in (("right", 3, 0x2000), ("left", -3, 0x2000), ("top", 3, (hi - 1) << 8),
                             ("bottom", -3, (lo + 1) << 8)):
            state(1, 1, d)
            got[name] = walk(old, d)
        for name, item, func, d, old, v in (("cc", 0, 1, 3, 0x2000, 0x2300), ("released", 1, 0, 3, 0x2000, 0x2100)):
            state(item, func, d)
            got[name] = call(slot, rec, old, v)
        df = rw[4] >> 8 << 8
        visits = {k: [x for i, x in enumerate(v) if i == 0 or x != v[i - 1]] for k, v in got.items()
                  if isinstance(v, list)}
        want = {k: [got[k][0]] + ([df] if got[k][0] != df else []) for k in visits}
        check(f"func: a plain control of ours (record {rec}, {lo}..{hi}, default {df >> 8}) with FUNC held jumps to its "
              "default and stays (stock SYN's plain knobs), records going by with no move first (stock's knob rate)",
              visits == want and len(got["right"]) > len(want["right"]) + 1,
              f"{ {k: [hex(x) for x in v] for k, v in got.items() if isinstance(v, list)} }")
        check("func: a CC and a released FUNC give the value as it comes", got["cc"] == 0x2300 and
              got["released"] == 0x2100, f"cc {got['cc']:#06x} released {got['released']:#06x}")
        state(True, True, 3)
        m.write(sym["kn_tcb"], struct.pack(">I", (tcb ^ 0x10) & 0xFFFFFFFF))
        m.flush()
        other = call(slot, rec, 0x2000, 0x7F00)
        check("func: another task's write while a knob item is handled with FUNC held: as it comes", other == 0x7F00,
              f"{other:#06x}")
        state(False, False)
        report["func"] = {"setter": got, "notch": [free, caught]}

    def scenario_funcdest(a, report, sym):
        from emulib.panel import YES
        import emu_destpop as DP
        r = DP.rig(a, sym, "funcdest")
        if not r.open():
            check("funcdest: D opens the DEST popup", False)
            return
        rows = r.rows()
        free = [e for e in rows if not any(x[1] == r.slot(e) for x in r.routes())]
        r.to_row(free[3] if len(free) > 3 else rows[-1])
        r.panel.tap(YES)
        e = r.rows()[r.state().lit]
        sl = r.slot(e)

        def dep():
            for x in r.routes():
                if x[0] & 0x7F == 0 and x[1] == sl:
                    return x[2] << 8 | x[3]
            return None
        d0 = dep()
        r.panel.hold(KN.FUNC, 2_000_000)
        vals = []
        for _ in range(30):
            KN.send(r.m, r.panel, sym, DP.KNOB_D, -3)
            vals.append(dep())
            if vals[-1] is None:
                break
        r.panel.let_go(KN.FUNC, 5_000_000)
        z = 0x4000                                      # a depth's 0 (turning to it deletes the route)
        moved = [v for v in vals if v != d0]
        check(f"funcdest: a route at +32 (0x6000), FUNC held, turned down 3 counts a record: stock LFO DEP's jump to its "
              f"0 (0x{z:x}), nothing between: the route is deleted on it",
              d0 == 0x6000 and moved == [None], f"{d0 and hex(d0)} -> {[v and hex(v) for v in vals]}")
        report["funcdest"] = {"vals": vals}

    def scenario_funcenv2(a, report, sym):
        import emu_destpop as DP
        r = DP.rig(a, sym, "funcenv2", lfo=-1)
        m, panel = r.m, r.panel
        for _ in range(2):
            panel.tap(KN.AMP)
            panel.settle(30_000_000)
        check("funcenv2: ENV2's page up", MO.guest(m, sym["env2_visible"]) & 0xFF == 1)
        eb = m.alloc(16)

        def knob():
            n = MO.guest(m, sym["wish_get"], r.snd, MX.ENV_TAG, eb, 8) & 0xFFFFFFFF
            return 127 - (m.read(eb + 7, 1)[0] if n == 8 else 0)
        k0 = knob()
        panel.hold(KN.FUNC, 2_000_000)
        vals = []
        for _ in range(40):
            KN.send(m, panel, sym, KN.KNOB_H, -3)
            vals.append(knob())
        panel.let_go(KN.FUNC, 5_000_000)
        visits = [x for i, x in enumerate(vals) if x != (vals[i - 1] if i else k0)]
        check("funcenv2: H from 127 turned down with FUNC held, 3 counts a record: stock LFO DEP's jump, 64 (0 %) then 0, "
              "nothing between, no hold on 64", k0 == 127 and visits == [64, 0], f"{k0} -> {vals}")
        # A (a stock AMP record's place): where stock's own jump of that record takes it (its kind's +64 called as
        # stock's page calls it), and nothing between
        def fields():
            MO.guest(m, sym["wish_get"], r.snd, MX.ENV_TAG, eb, 8)
            return list(m.read(eb, 7))
        f0 = fields()
        for _ in range(12):
            KN.send(m, panel, sym, KN.KNOB_A, 3)
        f1 = fields()
        moved = [i for i in range(7) if f1[i] != f0[i]]
        check("funcenv2: A turned plainly moves one field of ENV2", len(moved) == 1, f"{f0} -> {f1}")
        if len(moved) != 1:
            return
        f = moved[0]
        rid = (62, 63, 64, 65, 66, 73, 74)[f]           # env2_page.c REC_OF
        rw = MO.record(m, rid)
        desc = 0x4243425C + 68 * rid
        dfl = min(max(rw[4] >> 8, 0), 127)
        want = (MO.guest(m, m.long(desc + 64), desc + 52, f1[f] << 8, -0x100, 0, 127 << 8, dfl << 8) & 0xFFFFFFFF)
        want = min(max((want - (1 << 32) if want >> 31 else want) >> 8, 0), 127)
        panel.hold(KN.FUNC, 2_000_000)
        seen = []
        for _ in range(30):
            KN.send(m, panel, sym, KN.KNOB_A, -3)
            seen.append(fields()[f])
        panel.let_go(KN.FUNC, 5_000_000)
        visits = [x for i, x in enumerate(seen) if x != (seen[i - 1] if i else f1[f])]
        check(f"funcenv2: A (record {rid}) from {f1[f]} turned down with FUNC held: where stock's own jump of record "
              f"{rid} takes it ({want}), nothing between", visits == ([want] if want != f1[f] else []), f"{seen}")
        report["funcenv2"] = {"vals": vals, "a": {"record": rid, "from": f1[f], "stock": want, "seen": seen}}

    return {"func": scenario_func, "funcdest": scenario_funcdest, "funcenv2": scenario_funcenv2}
