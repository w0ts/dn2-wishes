"""Our screens never over stock's system dialogs (page.c wr_dialog_up, 2026-11-22): the gate step `dialogs`.

    emu_dialogs.py --build BUILD.syx --snapshot SNAP --work DIR [--chunks N] [--cases a,b,...]

The User (an OS upgrade sent over USB with the oscilloscope up: stock's "UPGRADE OS NOW? / CONFIRM Y/N" did not show,
the scope stayed drawn on top): "we should make sure all our screens are not showing on top of the upgrade stuff for
sure. bug!"

On the build and its own snapshot, for each overlay of ours (the scope, the SYN / VOICE overviews, the OUTPUTS overview,
the big system meter, the sample browser), and once with none (the control, from the SYN page):
 1. the overlay is opened as the User opens it (its key held a second) and seen up;
 2. an OS upgrade arrives as Transfer sends it (scripts/emu_safemode_rpc.py's route: Ping, OsUpgradeStart with the
    "ask on the DN2" flag, then OsUpgradeWrite chunks of stock 1.12's own .syx; --chunks 0 = the whole file, then the
    DN2's own UPGRADE OS NOW? question): stock's receiving screen (and the question) on the glass, pixel for pixel the
    control's, at each phase; the scope / overview / big meter closed (scope_up, mtr_big 0), our draws held back
    (wr_dialog_draws counted);
 and no fault. Never a YES, never End(1): nothing is committed. Exit 0 and "DIALOGS OK" when every fact holds
 (WORK/dialogs.json, PNGs).
"""

from __future__ import annotations

import argparse
import gc
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_mix_overview as MO  # noqa: E402  (its Rig, diff)
import emu_safemode_rpc as R  # noqa: E402  (the RPC's framing, CRC and stock 1.12's sites)

TRIG, SYN, MOD, TEMPO, PRESET, FUNC, VOICE = (0, 0), (0, 1), (0, 5), (1, 0), (0, 6), (2, 0), (6, 0)
HOLD = 160                                # panel ticks (121 a second): a second's hold and some
UPG_PTR = 0x445FB5D0                      # the RPC dispatcher's OsUpgradeState pointer (csrc/meter/quiet.c)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


class Rpc:
    """USB MIDI requests into stock's receive callback from the MIDI task's own loop (emu_safemode_rpc.py main).

    The first request wakes the MIDI task, parked in the snapshot (it is not at its loop's wait yet). Until 2026-12-05
    it was a Machine.call(USB_RX) from whatever the CPU was running: on the harness's own stack (0x46a00000), outside
    every task. When stock's post inside it switched to the woken task at once, the context saved for the task that was
    "running" was that harness stack, and switching back returned into the call's frame: PC 0x0000000d (the Ping's
    length), vector 4, stock's EXCEPTION reporter (gate9, v1.0.0 voiceovw / browser, measured; a timing shift decided
    whether the post switched at once). Now the first request is posted from the UI task's own context: at the entry of
    smp_ui_pop (every UI pass), a trampoline (jsr USB_RX; addq.l #8,sp; rts) runs and returns into smp_ui_pop as it
    was entered (the arguments are on the stack, d0-d1/a0-a1 are free at an entry), so a switch saves a real task's
    context, as a task posting a message does."""

    def __init__(self, r):
        from unicorn import UC_HOOK_CODE
        from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_D2, UC_M68K_REG_PC
        m = self.m = r.m
        self.r = r
        self.replies: list[bytes] = []
        self.pending: list[int] = []
        self.first: int | None = None              # the first request's length, until the UI task has posted it
        self.first_posted = 0
        self.loop_seen = 0
        self.buf = m.alloc(8192)
        self.tramp = m.alloc(16)
        m.write(self.tramp, bytes.fromhex("4eb9") + struct.pack(">I", R.USB_RX) + bytes.fromhex("508f4ef9")
                + struct.pack(">I", R.MIDI_WAIT))
        self.ui_site = r.lay["smp_ui_pop"]
        self.tramp_ui = m.alloc(16)                # jsr USB_RX; addq.l #8,sp; rts (back into smp_ui_pop's entry)
        m.write(self.tramp_ui, bytes.fromhex("4eb9") + struct.pack(">I", R.USB_RX) + bytes.fromhex("508f4e75"))

        def at_ui(uc, address, size, user):
            if self.first is None:
                return
            n, self.first = self.first, None
            sp = uc.reg_read(UC_M68K_REG_A7) - 12
            uc.mem_write(sp, struct.pack(">III", self.buf, n, self.ui_site))
            uc.reg_write(UC_M68K_REG_A7, sp)
            uc.reg_write(UC_M68K_REG_PC, self.tramp_ui)
            self.first_posted += 1

        def at_sender(uc, address, size, user):      # no USB host: the reply captured, the send "done" at once
            sp = uc.reg_read(UC_M68K_REG_A7)
            buf, n, _a, _p = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
            self.replies.append(bytes(uc.mem_read(buf, n)) if 0 < n < 8192 else b"")
            uc.reg_write(UC_M68K_REG_D0, 1)
            uc.reg_write(UC_M68K_REG_PC, struct.unpack(">I", bytes(uc.mem_read(sp, 4)))[0])
            uc.reg_write(UC_M68K_REG_A7, sp + 4)

        def at_wait(uc, address, size, user):
            self.loop_seen += 1
            if not self.pending:
                return
            n = self.pending.pop()
            sp = uc.reg_read(UC_M68K_REG_A7) - 8
            uc.mem_write(sp, struct.pack(">II", self.buf, n))
            uc.reg_write(UC_M68K_REG_A7, sp)
            uc.reg_write(UC_M68K_REG_PC, self.tramp)

        skip = m.ev.get("unblock_skip")

        def at_job_wait(uc, address, size, user):
            if skip is not None:
                skip.add(uc.reg_read(UC_M68K_REG_D2))

        m.uc.hook_add(UC_HOOK_CODE, at_sender, begin=R.SENDER, end=R.SENDER)
        m.uc.hook_add(UC_HOOK_CODE, at_wait, begin=R.MIDI_WAIT, end=R.MIDI_WAIT)
        m.uc.hook_add(UC_HOOK_CODE, at_job_wait, begin=R.JOB_WAIT, end=R.JOB_WAIT)
        m.uc.hook_add(UC_HOOK_CODE, at_ui, begin=self.ui_site, end=self.ui_site)
        m.flush()

    def send(self, msg: bytes, settle: int) -> list[dict]:
        before = len(self.replies)
        self.m.write(self.buf, msg)
        self.m.flush()
        if self.loop_seen:
            self.pending.append(len(msg))
        else:                                      # the MIDI task still parked: posted by the UI task (see the class)
            self.first = len(msg)
        self.r.p.settle(settle)
        return [R.decode(x) for x in self.replies[before:]]


def upgrade_state(m) -> int:
    st = m.long(UPG_PTR)
    return m.long(st + 4) if 0x40000000 <= st < 0x48000000 else -1


def tap(r, key, after=40):
    r.p.press_for(key, 8)
    r.p.release_for(key, after)


def open_scope(r):
    tap(r, TRIG, 60)
    r.p.press_for(TRIG, HOLD)
    r.p.release_for(TRIG, 60)
    return r.long("scope_up") == 1


def open_held(key, func=False):
    def go(r):
        before = r.long("ovw_opens")
        if func:
            r.p.press_for(FUNC, 10)
        r.p.press_for(key, HOLD)            # (held through the upgrade: the overview would stay up)
        return r.long("ovw_opens") == before + 1
    return go


def open_meter(r):
    """2026-11-28: [TEMPO] tapped twice turns the meter on (it stays up; a stock dialog hides it while up)"""
    r.p.press_for(TEMPO, 8)
    r.p.release_for(TEMPO, 10)
    r.p.press_for(TEMPO, 8)
    r.p.release_for(TEMPO, 60)
    return r.long("mtr_big") == 1


def open_browser(r):
    r.p.press_for(PRESET, HOLD)
    r.p.release_for(PRESET, 60)
    return r.long("smp_fb_open") == 1


CASES = {"control": None, "scope": open_scope, "synovw": open_held(SYN), "voiceovw": open_held(VOICE),
         "mixovw": open_held(MOD, func=True), "meter": open_meter, "browser": open_browser}


def run_case(name, a, work, lay, image) -> dict:
    r = MO.Rig(a.build, a.snapshot, work)   # (no lay: the Rig's every-instruction counter would slow it 10x)
    r.lay = lay
    tap(r, SYN, 40)
    r.ticks(300)
    opener = CASES[name]
    if opener:
        fact(f"{name}: up before the upgrade", opener(r))
    r.ticks(60)
    out = {"open": r.shot(f"{name}_0_open"), "draws0": r.long("wr_dialog_draws")}
    rpc = Rpc(r)
    seq = 0x0180
    rpc.send(R.request(seq + 1, 0x01), 30_000_000)
    got = rpc.send(R.request(seq + 3, 0x50, struct.pack(">I", len(image)) + b"sysex\0" + b"\x01"), 60_000_000)
    fact(f"{name}: OsUpgradeStart accepted", len(got) == 1 and got[0].get("status") == 0, str(got))
    chunks = -(-len(image) // R.CHUNK) if a.chunks == 0 else a.chunks
    bad = 0
    for n in range(chunks):
        off = n * R.CHUNK
        data = image[off:off + R.CHUNK]
        got = rpc.send(R.request(seq + 4 + n, 0x51, struct.pack(">III", R.crc(data), len(data), off) + data),
                       a.chunk_settle)
        bad += not (len(got) == 1)
        if n == 2:
            r.ticks(240)
            out["receiving"] = r.shot(f"{name}_1_receiving")
            out["state_rx"] = upgrade_state(r.m)
    fact(f"{name}: every chunk answered", bad == 0, f"{bad} without one reply")
    r.ticks(600)
    out["end"] = r.shot(f"{name}_2_end")
    out["state_end"] = upgrade_state(r.m)
    out["views_end"] = [hex(v) for v in R.Q.views(r.m)]
    out["question"] = R.Q.views(r.m).count(0x4020671C) > 0
    out["scope_up"], out["mtr_big"] = r.long("scope_up"), r.long("mtr_big")
    out["draws"] = r.long("wr_dialog_draws") - out["draws0"]
    print(f"  {name}: state {out['state_rx']} -> {out['state_end']}, views {out['views_end']}, "
          f"dialog draws {out['draws']}", flush=True)
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--chunks", type=int, default=3, help="chunks sent; 0: the whole file (then the question)")
    p.add_argument("--chunk-settle", type=int, default=2_000_000)
    p.add_argument("--cases", default=",".join(CASES))
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = [k for k in ("scope_up", "mtr_big", "ovw_opens", "smp_fb_open", "wr_dialog_draws") if k not in lay]
    if need:
        print(f"DIALOGS FAILED: not in the layout: {need}")
        return 1
    image = pathlib.Path(os.environ["DT2_SYX"]).read_bytes()    # stock 1.12's own .syx: what Transfer sends
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    names = ["control"] + [n for n in a.cases.split(",") if n and n != "control"]
    res = {}
    for n in names:
        try:
            res[n] = run_case(n, a, work, lay, image)
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
        gc.collect()
    c = res.get("control")
    if c:
        fact("control: the upgrade state 1..3 while receiving", c["state_rx"] in (1, 2, 3), str(c["state_rx"]))
        if a.chunks == 0:
            fact("control: UPGRADE OS NOW? up after the whole file", c["question"], str(c["views_end"]))
        for n, o in res.items():
            if n == "control":
                continue
            for ph in ("receiving", "end"):
                d = MO.diff(o[ph], c[ph])
                fact(f"{n}: stock's {ph} screen on the glass, pixel for pixel the control's", d == 0, f"{d} px differ")
            fact(f"{n}: scope, overview and big meter closed", o["scope_up"] == 0 and o["mtr_big"] == 0,
                 f"scope_up {o['scope_up']} mtr_big {o['mtr_big']}")
            fact(f"{n}: our draws held back while the dialog was up", o["draws"] > 0, str(o["draws"]))
    good = bool(FACTS) and all(FACTS.values())
    (work / "dialogs.json").write_text(json.dumps({"facts": FACTS, "cases": {
        n: {k: v for k, v in o.items() if k not in ("open", "receiving", "end")} for n, o in res.items()}}, indent=1))
    print("DIALOGS OK" if good else "DIALOGS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    os.environ.setdefault("DNFW_EMU_FLAGS", '{"weakptr": false}')
    sys.exit(main())
