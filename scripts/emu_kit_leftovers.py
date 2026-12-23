"""What stands in the bytes of Overbridge's kit answer (GET 20 0e, 10,752 B) that stock's saver never writes, on stock 1.12 and on
a build (docs/design/system/recall-records.md, section 6, "The kit answer's unused bytes").

    python -u scripts/emu_kit_leftovers.py --build BDIR --snapshot ui1200M.snap --out FILE.json

BDIR holds section_3_MAIN_OS.bin, stock's or a build's; the snapshot is stock's, booted. The host's messages go into the queue of
stock's own message task, so the answers are made on that task's stack by the running firmware: the kit twice, another read and the
kit, a Total Recall of the DN2's own project (50 04, 50 0b, SET 10 1d) and the kit twice, the recall and the kit again.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "src")]

import emu_erase as E
import emu_recall as ER
import emu_slotchk as SC

QUEUE, POST, SAVER = 0x44624648, 0x40001896, 0x400DDFA8          # the message task's queue, stock's post, the kit's saver
KIT_PTR, KIT = 0x800052A0, 10_752
CODE = range(0x40000400, 0x40000400 + 0x30C580)                  # stock's MAIN OS
PIECE, STEP = 0x4000, 5_000_000
FRAMES, TEN_SECONDS = 0x4058F8D4, 15_001


class Host:
    def __init__(self, a):
        from emulib.panel import Panel
        from unicorn import UC_HOOK_CODE
        self.m, _ = E.harness(a, E.Disk(SC.DEVICE))
        SC.watch_exceptions(self.m)
        self.sent = []
        self.m.uc.hook_add(UC_HOOK_CODE, self.on_send, begin=ER.SEND, end=ER.SEND)
        self.m.write(ER.SEND, bytes.fromhex("70014e75"))         # (no host takes it: the sender answers at once)
        self.m.flush()
        self.panel = Panel(self.m)
        self.panel.settle(20_000_000)
        self.buf = E.guest_call(self.m, ER.HEAP_NEW, 0x100000)

    def on_send(self, uc, *_):
        from unicorn import m68k_const as K
        _, kind, cc, _, at, n = struct.unpack(">6I", bytes(uc.mem_read(uc.reg_read(K.UC_M68K_REG_A7) + 4, 24)))
        self.sent.append((kind & 0xFF, cc & 0xFF, bytes(uc.mem_read(at, n))))

    def until(self, done, what):
        for _ in range(4_000):
            if done():
                return
            self.panel.settle(STEP)
        raise RuntimeError(f"the firmware did not get to: {what}")

    def message(self, kind, cc, payload=b"", index=0):
        """the host's message, its pieces taken by the message task one after another"""
        body, flag = (ER.lz4_stored(payload), 0x80000000) if len(payload) > 255 else (payload, 0)
        for at in range(0, max(len(body), 1), PIECE):
            part = body[at:at + PIECE]
            self.m.write(self.buf, struct.pack(">BBIIIBBHIHH2x", 0xE0, 2, 1, 0, at, kind, cc, index, len(body) | flag, len(part),
                                               sum(body) & 0xFFFF) + part)
            self.m.write(self.buf + 0x8000, struct.pack(">3I", 37 << 24, 28 + len(part), self.buf))
            E.guest_call(self.m, POST, QUEUE, self.buf + 0x8000)
            self.until(lambda: not self.m.long(QUEUE + 4), "the message taken")

    def get(self, cc, index=0):
        self.sent.clear()
        self.message(0x20, cc, index=index)
        self.until(lambda: any(x[:2] == (0x21, cc) for x in self.sent), f"the answer 21 {cc:02x}")
        return next(x[2] for x in self.sent if x[:2] == (0x21, cc))

    def recall(self, image):
        """as the app sends it, until the session is back in state 2 and the jobs have had their time"""
        self.message(0x50, 0, bytes([4]) + struct.pack(">I", 0x12345678))
        self.message(0x50, 0, bytes([0x0B]) + bytes(4))
        self.sent.clear()
        self.message(0x10, 0x1D, image)
        self.until(lambda: any(x[:2] == (0x30, 0x2B) and x[2][-1] == 2 for x in self.sent), "state 2")
        # (no audio runs here, so the frame counter stands still: the ten seconds a build's recall may wait for pass by hand)
        self.m.write(FRAMES, struct.pack(">I", self.m.long(FRAMES) + TEN_SECONDS))
        self.panel.settle(60_000_000)

    def unwritten(self):
        """the answer's bytes that the saver leaves as they were: the live kit saved over 00 and over FF"""
        live, made = self.m.long(KIT_PTR), []
        for fill in (b"\0", b"\xff"):
            self.m.write(self.buf, fill * KIT)
            E.guest_call(self.m, SAVER, self.buf, live, 1)
            made.append(bytes(self.m.read(self.buf, KIT)))
        return {k for k in range(KIT) if made[0][k] != made[1][k]}


def ranges(offsets):
    out = []
    for k in sorted(offsets):
        if out and out[-1][1] == k:
            out[-1][1] = k + 1
        else:
            out.append([k, k + 1])
    return out


def run(a):
    h = Host(a)
    free = h.unwritten()
    seen = [("first", h.get(0x0E)), ("again", h.get(0x0E))]
    h.get(0x28)
    seen.append(("after a library page", h.get(0x0E)))
    image = h.get(0x1D)
    seen.append(("after the project's GET", h.get(0x0E)))
    for n in (1, 2):
        h.recall(image)
        seen += [(f"after recall {n}", h.get(0x0E)), (f"after recall {n}, again", h.get(0x0E))]
    out = {"bytes the saver never writes": len(free), "where": ranges(free), "answers": {}}
    was = seen[0][1]
    for name, kit in seen:
        left = {k for k in free if kit[k]}
        words = [struct.unpack_from(">I", kit, k)[0] for k in range(0, KIT, 4) if set(range(k, k + 4)) <= free]
        out["answers"][name] = {
            "bytes": len(kit), "unwritten and not 0": len(left),
            "differ from the one before": len(d := {k for k in range(KIT) if kit[k] != was[k]}), "of them written by the saver": len(d - free),
            "code addresses": [hex(w) for w in words if w in CODE and not w & 1],
            "tail": kit[10_415:].hex()}
        was = kit
        print(name, {k: v for k, v in out["answers"][name].items() if k != "tail"}, flush=True)
    out["faults"], out["exceptions"] = len(E.faults(h.m)), SC.report.get("exceptions", [])
    print({k: v for k, v in out.items() if k != "answers"}, flush=True)
    a.out.write_text(json.dumps(out, indent=1))


def main():
    p = argparse.ArgumentParser()
    for name in ("build", "snapshot"):
        p.add_argument(f"--{name}", required=True)
    p.add_argument("--out", required=True, type=pathlib.Path)
    run(p.parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
