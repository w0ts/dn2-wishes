"""Telemetry (csrc/telemetry/tlm.c, the MIDI CC stream): does it send, and can it block? (2026-11-28)

    emu_tlm.py --snapshot SNAP --work DIR

tlm.c is compiled on its own (nothing in a shipped build carries it: only the LFO4_TELEMETRY / Waverider M0 test
builds do), loaded into free RAM on the snapshot with STOCK 1.12's code, and called as a build would call it. Its sink,
DN2_MIDI_TX 0x401236D2, is stock's own SysEx chunker; what it sends goes through stock's USB path 0x40123484 ->
0x40004734 into the IN ring at 0x4e6cc000, so the bytes are read back from that ring (USB-MIDI packets), not from a
hook on the call. The controller is modelled as in emu_usb_stall.py (Rig); no transfer ever completes, which is the
host that reads nothing.

 send    USB down (control: nothing leaves), then up: one CC, a 14-bit pair, masking, a burst; the ring's packets are
         decoded with the host decoder (scripts/midi_watch.decode) and compared with what was asked
 stall   the host reads nothing: stock's own sender spins/waits (control, the harness can see a block); tlm's must
         not: it returns at once with a counted skip; the worst time of one call, healthy and stalled
 busy    the writer mutex held by another task, and a SysEx open in stock's sender: tlm must not wait / corrupt
Exit 0 and "TLM OK" when every fact holds.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
import emu_usb_stall as US  # noqa: E402

fact, note = US.fact, US.note
RING, WOFF, QUEUED = 0x4E6CC000, 0x4058F228, 0x4058F224
MUTEX, CURRENT = 0x4664BDE4, 0x4664BCDC
OUT_STATE = 0x4058F210                      # stock's output parser: 0xF0 while a SysEx is open
ENTRIES = ["tlm_cc", "tlm_cc14", "tlm_every", "tlm_available"]
CHANNEL = 16


def decoder():
    """the host's decoder, scripts/midi_watch.py (its winmm input class is stubbed: no Windows here)"""
    stub = types.ModuleType("midi_probe")
    stub.InPort, stub.list_ports = object, lambda: ([], [])
    sys.modules.setdefault("midi_probe", stub)
    import midi_watch
    return midi_watch


def load(r):
    from dnfw.patch import cbuild
    base = r.m.alloc(0x2000)
    lk = cbuild.build([ROOT / "csrc/telemetry/tlm.c"], base=base, entries=ENTRIES,
                      include=[ROOT / "csrc/include", ROOT / "csrc/telemetry"])
    r.m.write(base, lk.image + bytes(lk.bss + 16))
    r.m.flush()
    return lk


def d0(r):
    return r.m.uc.reg_read(r.K.UC_M68K_REG_D0) & 0xFFFFFFFF


class Counted:
    """instructions run by one r.run / r.resume"""

    def __init__(self, r):
        self.r, self.n = r, 0

    def __enter__(self):
        from unicorn import UC_HOOK_CODE

        def h(uc, address, size, user):
            self.n += 1
        self.h = self.r.m.uc.hook_add(UC_HOOK_CODE, h)
        return self

    def __exit__(self, *exc):
        self.r.m.uc.hook_del(self.h)


def ring_since(r, woff):
    """the packets written since WOFF (no wrap in these runs)"""
    end = r.L(WOFF)
    raw = r.m.read(RING + woff, end - woff) if end >= woff else b""
    return [raw[i:i + 4] for i in range(0, len(raw), 4)]


def midi_of(packets):
    """USB-MIDI packets -> the short messages they carry (CIN 0xB: a control change, three bytes)"""
    return [bytes(p[1:4]) for p in packets if p[0] & 0x0F == 0x0B]


def call(r, lk, name, *args):
    """-> (why, instructions, free dTDs before)"""
    with Counted(r) as c:
        why = r.run(lk[name], *args)
    return why, c.n


def part_send(r, lk, md):
    pre = r.words()
    why, _ = call(r, lk, "tlm_available")
    fact("send: tlm_available() is 1 (DN2_MIDI_TX is set)", why == "returned" and d0(r) == 1, f"{why} {d0(r)}")
    # control 1: the harness runs a local stub and returns its value
    probe = r.m.alloc(8)
    r.m.write(probe, bytes.fromhex("702a4e75"))
    r.m.flush()
    r.run(probe)
    fact("send (control): a local stub returns 42 through this harness", d0(r) == 42, str(d0(r)))
    # control 2: USB down: stock drops the message, nothing in the ring
    why, _ = call(r, lk, "tlm_cc", 30, 99)
    fact("send (control): USB down, the call returns and the ring stays empty", why == "returned" and r.L(WOFF) == 0
         and r.L(QUEUED) == 0, f"{why} {r.words()}")
    r.usb_up()
    # control 3: stock's own sender, a known message, read back through the same ring reader
    msg = bytes([0xB0 | (CHANNEL - 1), 30, 99])
    r.m.write(r.buf, msg)
    w0 = r.L(WOFF)
    r.run(US.SYSEX_SEND, r.buf, 3, 0, 2)
    ref = ring_since(r, w0)
    fact("send (control): stock's sender with the same 3 bytes puts one packet in the ring the reader decodes",
         midi_of(ref) == [msg], str(ref))
    # tlm_cc
    w0 = r.L(WOFF)
    why, n = call(r, lk, "tlm_cc", 30, 99)
    got = ring_since(r, w0)
    note("send: tlm_cc(30, 99) packet", [p.hex(" ") for p in got])
    fact("send: tlm_cc(30, 99): returned, one packet, the same bytes stock's sender makes",
         why == "returned" and got == ref, f"{why} {got} vs {ref}")
    line = md.decode(" ".join(f"{b:02x}" for b in midi_of(got)[0])) if got else ""
    fact("send: the host decoder names it on channel 16 (marker = 99)", "marker" in line and "= 99" in line
         and f"ch{CHANNEL}" in line, line)
    # masking
    w0 = r.L(WOFF)
    call(r, lk, "tlm_cc", 0x95, 200)
    fact("send: cc and value masked to 7 bits (0x95, 200 -> 0x15, 72)", midi_of(ring_since(r, w0)) ==
         [bytes([0xBF, 0x15, 72])], str(ring_since(r, w0)))
    # tlm_cc14: low 7 first, then the next 7
    w0 = r.L(WOFF)
    call(r, lk, "tlm_cc14", 21, 22, 0x1234)
    fact("send: tlm_cc14 sends low 7 bits then the next 7, in that order", midi_of(ring_since(r, w0)) ==
         [bytes([0xBF, 21, 0x1234 & 0x7F]), bytes([0xBF, 22, (0x1234 >> 7) & 0x7F])], str(ring_since(r, w0)))
    # tlm_every
    seq = []
    for _ in range(6):
        call(r, lk, "tlm_every", 0, 3)
        seq.append(d0(r))
    fact("send: tlm_every(0, 3) is 1 once in three calls", seq == [0, 0, 1, 0, 0, 1], str(seq))
    call(r, lk, "tlm_every", 9, 3)
    a_ = d0(r)
    call(r, lk, "tlm_every", 0, 0)
    fact("send: tlm_every refuses a bad slot or n = 0", a_ == 0 and d0(r) == 0, f"{a_} {d0(r)}")
    # a burst like LFO4's (about 14 calls), in order
    w0 = r.L(WOFF)
    sent = []
    for k in range(14):
        call(r, lk, "tlm_cc", 20 + k, 10 + k)
        sent.append(bytes([0xBF, 20 + k, 10 + k]))
    fact("send: a 14-message burst arrives complete and in order", midi_of(ring_since(r, w0)) == sent,
         str(len(ring_since(r, w0))))
    lines = [md.decode(" ".join(f"{b:02x}" for b in m)) for m in midi_of(ring_since(r, w0))]
    fact("send: every decoded line names a signal", all("(" in ln for ln in lines), str(lines[:3]))
    # worst healthy call
    worst = 0
    r2 = US.Rig(argparse.Namespace(build="", snapshot=SNAPSHOT), {})
    lk2 = load(r2)
    r2.usb_up()
    for k in range(20):
        why, n = call(r2, lk2, "tlm_cc", 20 + k % 20, k)
        worst = max(worst, n)
    note("send: the most instructions one healthy tlm_cc ran (20 calls)", worst)
    fact("send: a healthy call is short (under 4,000 instructions)", worst < 4000, str(worst))
    del r2


def ms_until_return(r, step_ms=10, limit_ms=400):
    """a blocked call: advance the controller's clock STEP_MS at a time (FRINDEX 8 microframes a ms) with its timer
    interrupt (stock's 50 ms watchdog) and the 4 ms tick, as part_tx's control does; -> (ms, last result)"""
    res = "?"
    for ms in range(step_ms, limit_ms + 1, step_ms):
        r.fr += 8 * step_ms
        r.interrupt(1 << 24, into_running=True)
        res = r.resume()
        if res == "returned":
            return ms, res
        r.call2(US.TICK4)
        res = r.resume()
        if res == "returned":
            return ms, res
    return None, res


def part_stall(r, lk):
    r.usb_up()
    # fill the pool as a host that reads nothing does: the filler is stock's own sender, 1 chunk = 1 dTD
    filler = US.HDR + bytes([0x11]) * 20 + b"\xf7"
    sent = 0
    while r.words()["free_dtd"] > 2 and sent < 40:
        r.m.write(r.buf, filler)
        res = r.run(US.SYSEX_SEND, r.buf, len(filler), 0, 2)
        if res != "returned":
            break
        sent += 1
        r.fr += 8
    w = r.words()
    note("stall: pool filled by stock's sender (host reads nothing)", (sent, w))
    fact("stall: the pool is down to 2 descriptors", w["free_dtd"] == 2, str(w))
    # one more 3-byte message fits the pool (needs 1, one is kept for the OUT repost)
    # now exhaust it the way a burst does: tlm_cc calls
    skips0 = r.L(lk["tlm_skips"]) if "tlm_skips" in lk.symbols else None
    results, worst = [], 0
    for k in range(6):
        with Counted(r) as c:
            res = r.run(lk["tlm_cc"], 20 + k, k)
        worst = max(worst, c.n)
        results.append(res)
        if res != "returned":
            break
        r.fr += 8
    note("stall: six tlm_cc calls with the pool down to 2", results)
    note("stall: most instructions in one of them", worst)
    fact("stall: tlm_cc never waits or spins on a host that reads nothing", all(x == "returned" for x in results),
         str(results))
    if skips0 is not None:
        fact("stall: the skipped messages are counted (tlm_skips)", r.L(lk["tlm_skips"]) - skips0 >= 4,
             f"{skips0} -> {r.L(lk['tlm_skips'])}")
    fact("stall: and a skipped call is short (under 4,000 instructions)", worst < 4000, str(worst))
    # control: stock's sender on the same state blocks, and the watchdog frees it: the blocked time
    res = "returned"
    for _ in range(4):
        r.m.write(r.buf, filler)
        res = r.run(US.SYSEX_SEND, r.buf, len(filler), 0, 2)
        if res != "returned":
            break
    fact("stall (control): stock's own sender, same state, blocks (so a skip here is the guard, not luck)",
         res != "returned", res)
    ms, res2 = ms_until_return(r) if res != "returned" else (0, "returned")
    note("stall (control): how long stock's sender blocked before its watchdog freed it, ms of the controller clock", ms)
    note("stall (control): after the watchdog", (res2, r.words()))


def part_busy(r, lk):
    r.usb_up()
    # the writer mutex owned by another task: a take would block this task (scheduler, trap #0)
    other = 0x445E7764
    r.m.write(CURRENT, struct.pack(">I", 0x44600000))
    r.m.write(MUTEX, struct.pack(">I", other))
    r.m.flush()
    q0 = r.L(QUEUED)
    res = r.run(lk["tlm_cc"], 30, 1)
    left = r.L(QUEUED) == q0
    fact("busy: the writer mutex held by another task: tlm_cc returns without taking it, nothing queued",
         res == "returned" and left and r.L(MUTEX) == other, f"{res} queued {q0}->{r.L(QUEUED)} owner {r.L(MUTEX):#x}")
    r.m.write(MUTEX, bytes(4))
    res = r.run(lk["tlm_cc"], 30, 1)
    fact("busy (control): the mutex free: the same call sends", res == "returned" and r.L(QUEUED) == q0 + 4,
         f"{res} {q0}->{r.L(QUEUED)}")
    # a SysEx open in stock's sender (a reply cut into chunks): our CC must not be taken as SysEx data
    r.m.write(OUT_STATE, struct.pack(">I", 0xF0))
    q0, w0 = r.L(QUEUED), r.L(WOFF)
    res = r.run(lk["tlm_cc"], 30, 2)
    got = ring_since(r, w0)
    note("busy: tlm_cc while stock's sender has a SysEx open: result, ring", (res, [p.hex(" ") for p in got],
                                                                              hex(r.L(OUT_STATE))))
    fact("busy: while a SysEx is open, tlm sends nothing (it would be taken as SysEx data)",
         res == "returned" and r.L(QUEUED) == q0 and r.L(OUT_STATE) == 0xF0, f"{res} {got} {r.L(OUT_STATE):#x}")


SNAPSHOT = ""


def main() -> int:
    global SNAPSHOT
    p = argparse.ArgumentParser()
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--parts", default="send,stall,busy")
    a = p.parse_args()
    SNAPSHOT = a.snapshot
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    md = decoder()
    parts = {"send": part_send, "stall": part_stall, "busy": part_busy}
    for n in [x for x in a.parts.split(",") if x]:
        print(f"[{n}]", flush=True)
        try:
            r = US.Rig(argparse.Namespace(build="", snapshot=a.snapshot), {})
            lk = load(r)
            parts[n](r, lk, md) if n == "send" else parts[n](r, lk)
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
    good = bool(US.FACTS) and all(US.FACTS.values())
    (work / "tlm.json").write_text(json.dumps({"facts": US.FACTS, "notes": US.NOTES}, indent=1, default=str))
    print("TLM OK" if good else "TLM FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
