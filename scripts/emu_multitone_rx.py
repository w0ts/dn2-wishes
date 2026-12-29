"""Multitone stage 1's own firmware receiver (7D 03; csrc/multitone/s1rx.c) on stock 1.12's UI, in the ColdFire
emulator. Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_multitone_rx.py STAGE1.syx STOCK_1.12.syx --card OUT.img [--slot 3] --json OUT

Why a snapshot (as scripts/emu_multitone_member.py): the boots from reset never reach the UI loop, nor the MIDI task's
receive. The stock 1.12 UI snapshot (ui1200M) is put in the state stage 1 leaves at its UI: STAGE1's kernel chunk
copied to its load address (the loader's job; a snapshot is past it), and STAGE1's own bytes at its two UI-time edits
(the SysEx router's 0x4012197a -> `jsr mt1_rx_hook`, the UI loop's 0x4002e464 -> `jsr mt1_poll`), each written only
over stock's bytes. mt1_state.why is first left 0 (the decision not taken: the receiver must answer "held"), then set
to NO_PICK (6), as mt1_late leaves it on a boot without a pick (scripts/emu_multitone_s1.py --case nopick proves that
path from reset). Everything else is stock 1.12's own code.

The requests arrive as USB MIDI delivers them (scripts/emu_safemode_rpc.py's method): each whole SysEx message handed
to stock's USB MIDI receive callback 0x4011f3c0, taken by the MIDI task at its loop's wait, which calls the SysEx router
in its own context; the replies are captured at stock's sender 0x401236d2. The +Drive is the snapshot's card model
(writes land in its overlay, read back here). In order:

  1  INFO while the decision is not taken: status 4 (held), nothing read or written
  2  Ping, SoftwareVersion (stock's RPC, F0 00 20 3C 10 00): answered by stock, through the hook
  3  INFO: proto 4, not receiving, booted as a guest 0, 63 slots, healthy words 0, the root's flags 0
  4  BEGIN2 slot SLOT with stock 1.12 in format v2 (scripts/mt_slot.py: its MAIN OS unpacked, then the container's
     other bytes), every sector a WRITE (the first one sent twice: a lost reply), END: the CRC read back = the
     payload's, status 0, reason 0 (protocol 4: the install checks passed)
  5  SLOT SLOT: the header sector's first 128 B (the v2 header: magic, version 2, base 0x0112, length, CRC, the name,
     the image's length and CRC, the ranges, its CRC); PICK SLOT: status 0;
     PICK of an empty slot: refused (1); BEGIN (format v1) into slot 5: refused (1, reason V1 0x0101: protocol 4),
     then FORGET 5: its header zeroed, the
     root's pick still SLOT; INFO: the pick SLOT, pending 0, tries 0; ROUTE 1: taken (this stage 1 decides early,
     2026-11-29), INFO's root flags 1 (the pick kept), ROUTE 0: flags 0 again
  6  the card: the slot's header sector and its container sectors exactly, the root (pick SLOT, pending 0, tries 0,
     its CRC) exactly, slot 5's header zero, nothing written outside the root and those two slots
  7  Ping and OsUpgradeStart (the device's question; never a write, never a YES): answered by stock (0xD0, status 0)
  8  every 7D 03 message got exactly one reply (ours), and stock's RPC handler never ran for one
  9  (1.2.2) RESTART's reset, mt_rx_poll as mt1_poll calls it (scripts/emu_mt_restart.py): wait, busy (rx_busy 1: kept
     over two passes, then the reset), held (the decision not taken: kept, then the reset), opened (BEGIN2: cancelled),
     and RESTART after the slot installs above: the pass after 200 ms resets

With --checks (the gate's rx-checks step; docs/design/multitone/format-guard.md 6.2, the receiver's install checks):
after the INFO above, one install per check of fgsites.h and guestrx.c, each a firmware made from stock 1.12 with
that check's bytes changed, into slot CHECK_SLOT: BEGIN2 through the protocol, the payload placed on the card by the
test (the WRITEs' own path is the main run's: here only END's read-back and its checks are under test), the
receiver's next offset set to the length (what the WRITEs leave), END through the protocol. Each: END status 1 with
that check's reason (code << 8 | index), the slot's header still zeros (BEGIN zeroed it), PICK of the slot refused.
The truncated firmwares keep stock's first 1.25 MiB of MAIN OS (every site inside) and the container's head as their
only range; rx_trunc, the same unchanged, passes (status 0, reason 0, then FORGET). rx_ram: stock's whole MAIN OS
with a DNFW area whose CODE chunk loads at 0x47F00000 (Multitone's RAM). rx_guest (--guest): the Wishes build, whole,
passes (with --big also rx_big: the same padded to a MAIN OS of s1.h MT1_IMG_MAX, 5 MiB since stage 1 1.3.0, over
1.2.x's 4 MiB: scripts/emu_mt_big.py); rx_stage1: the same with its descriptor made registry line 0's (Multitone's stage 1) is refused (IDENT 8),
while rx_trunc (stock 1.12, no descriptor) still installs. rx_version (stage 1 1.3.0, MT111): the container's
header text changed is taken (the base is the sites', never the text). With --stock111 (stock 1.11): rx_111 (stock
1.11 truncated, base 0x0111) taken; rx_111_as112 (the same sent as 0x0112) and rx_112_as111 (stock 1.12 sent as
0x0111) refused at ANCHOR 1 (the first check the read-back reaches: 0x400004E8, the flags word's address), rx_111_r1
(1.11 with its R1 changed) at SITE 1. With --guest also ROUTE in that build's own receiver
(scripts/emu_mt_route.py: the jump only under an early stage 1, status 5 otherwise). Then (stage 1 1.3.0) v1_pick: a
v1 header whose container is over the v1 room (s1.h MT1_CONT_MAX - 512) placed in CHECK_SLOT: PICK refused, the root
unchanged; one at the room exactly: PICK taken.

With --checks also the slot-header recorder (the User, 2026-11-30; csrc/multitone/hlrec.h: stage 1's copy lives in
the debug chunk, placed here with the kernel as the loader copies both), run_hdrlog: an install into HL_SLOT (BEGIN2,
END), FORGET, the install again, FORGET: one entry each, in order, before the header changed (the flag says whether a
header was there), with the request's seq, who 1 (stage 1), number 0, the kernel's build id, the boot's tag and count;
LOG (15) answers the card's sector, quarter by quarter, and refuses a part above 3; with every write of the recorder's
sector failing (stock's write at 0x4012CA60 made to answer 1 for that sector alone), an install still succeeds and its
header is written, the recorder's sector unchanged, and the next entry stored counts the two lost; a broken sector is
started afresh (sequence 0).

--card writes the card's Multitone range (the root, the slots) to a sparse image: scripts/emu_multitone_s1.py
--case chain --use-card OUT.img --pick SLOT then boots the slot the receiver wrote.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

RX_SITE, RX_STOCK = 0x4012197A, bytes.fromhex("47f940207f9e")     # dnfw.mods.multitone RX_SITE / RX_STOCK
POLL_SITE, POLL_STOCK = 0x4002E464, bytes.fromhex("4eb94011d5d4")
IMAGE_BASE = 0x40000400
MT_HEAD = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x03])
INFO, BEGIN, WRITE, END, PICK, FORGET, SLOT, BEGIN2, ROUTE, RESTART = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
LOCK, ERASE, ERASE_STATUS, NOTE, LOG = 11, 12, 13, 14, 15
HL_SECTOR = 0x4D80E0                              # the slot-header recorder (csrc/multitone/hlrec.h)
HL_SLOT = 11
CAPS = 31                                         # INFO word 12: LOCK, ERASE, identity, NOTE, LOG (bit 4, 2026-11-30)
PROTO = 7
LOCK_SECTOR = 0x800                               # stock's protection bitmap (docs/design/multitone/lock.md 2)
ER_REQ, ER_RES = 0x4D80F0, 0x4D80F3                # MTER, MTEZ (docs/design/multitone/erase-split2.md 2.6.3)
SMPL, DATA, SLOTW, EVRY, STOPW = 0x534D504C, 0x44415441, 0x534C4F54, 0x45565259, 0x53544F50
PLAN_SAMPLES = 0x58C20536                         # 2.6.2's worked id (48,340,992 sectors)
OPEN_SLOT = 7
WSET_SECTOR, WSET_MAGIC = 0x5FFD00, 0x57534554   # Wishes' settings (csrc/jump/jump.c): REMOTE CONTROL OFF = flags bit 1
DRV_BASE, PART, DRV_END = 0x4D8000, 0x4000, 0x5D8000
ROOT_MAGIC, SLOT_MAGIC = 0x4D54524F, 0x4D54534C
WHY_NO_PICK = 6
SMALL_SLOT = 5
# the slot notes (protocol 7, NOTE 14; the User, 2026-11-29: "we should have comment/name for slots"): the note BEGIN2
# sends with the install, the slot with an old header (written before protocol 7: no note), the slot an install is
# left open on while a NOTE is refused, an empty slot, and the note the install's slot keeps at the end
INSTALL_NOTE, FINAL_NOTE = b"1.12 stock 5932e5", b"rx final note"
OLD_SLOT, NOTE_OPEN_SLOT, NOTE_EMPTY_SLOT = 4, 9, 10
CHECK_SLOT = 9
TRUNC = 0x140000                                  # the truncated firmwares' image: stock's first 1.25 MiB

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def root_body(pick: int, pending: int = 0, tries: int = 0, why: int = 0) -> bytes:
    body = struct.pack(">7I", ROOT_MAGIC, 1, pick, pending, tries, why, 0)
    return body + struct.pack(">I", zlib.crc32(body))


def slot_header(cont: bytes, name: bytes) -> bytes:
    body = struct.pack(">6I", SLOT_MAGIC, 1, 0x0112, len(cont), zlib.crc32(cont), 0) + name.ljust(32, b"\0") + bytes(4)
    return body + struct.pack(">I", zlib.crc32(body))


def edit_bytes(build: pathlib.Path, va: int) -> bytes:
    """the build's own 6 bytes at VA in its MAIN OS"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    sec3 = load(read_image(build)).container.find(3).unpack()
    return sec3[va - IMAGE_BASE:va - IMAGE_BASE + 6]


def mt_request(seq: int, cmd: int, args: bytes = b"") -> bytes:
    from emu_safemode_rpc import pack7
    return MT_HEAD + pack7(struct.pack(">HB", seq, cmd) + args) + b"\xf7"


def mt_decode(reply: bytes) -> dict | None:
    from emu_safemode_rpc import unpack7
    if not reply.startswith(MT_HEAD) or not reply.endswith(b"\xf7"):
        return None
    body = unpack7(reply[6:-1])
    if len(body) < 4:
        return {"short": body.hex()}
    return {"seq": struct.unpack(">H", body[:2])[0], "cmd": body[2], "status": body[3], "data": body[4:]}


class Link:
    """the MIDI task's receive, driven as scripts/emu_safemode_rpc.py drives it; replies captured at stock's sender"""

    def __init__(self, machine, panel):
        import emu_safemode_rpc as R
        from unicorn import UC_HOOK_CODE
        from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D2, UC_M68K_REG_PC

        self.m, self.panel, self.R = machine, panel, R
        self.replies: list[bytes] = []
        self.hits = {"router": 0, "rpc_entry": 0, "mt_rx": 0, "midi_loop": 0, "injected": 0, "job_waits": 0}
        self.pending: list[int] = []
        self.buf = machine.alloc(8192)
        self.tramp = machine.alloc(16)
        machine.write(self.tramp, bytes.fromhex("4eb9") + struct.pack(">I", R.USB_RX) + bytes.fromhex("508f4ef9")
                      + struct.pack(">I", R.MIDI_WAIT))
        skip = machine.ev.get("unblock_skip")
        self.real_job_wait = skip is not None

        def at_sender(uc, address, size, user):
            sp = uc.reg_read(UC_M68K_REG_A7)
            buf, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            self.replies.append(bytes(uc.mem_read(buf, n)) if 0 < n < 8192 else b"")

        def counter(key):
            def h(uc, address, size, user):
                self.hits[key] += 1
            return h

        def at_wait(uc, address, size, user):
            self.hits["midi_loop"] += 1
            if not self.pending:
                return
            n = self.pending.pop()
            sp = uc.reg_read(UC_M68K_REG_A7) - 8
            uc.mem_write(sp, struct.pack(">II", self.buf, n))
            uc.reg_write(UC_M68K_REG_A7, sp)
            uc.reg_write(UC_M68K_REG_PC, self.tramp)
            self.hits["injected"] += 1

        def at_job_wait(uc, address, size, user):           # (emu_safemode_rpc.py: the RPC job's wait made real)
            self.hits["job_waits"] += 1
            if skip is not None:
                skip.add(uc.reg_read(UC_M68K_REG_D2))

        from dnfw.mods import multitone as M
        uc = machine.uc
        uc.hook_add(UC_HOOK_CODE, at_sender, begin=R.SENDER, end=R.SENDER)
        uc.hook_add(UC_HOOK_CODE, counter("router"), begin=R.ROUTER, end=R.ROUTER)
        uc.hook_add(UC_HOOK_CODE, counter("rpc_entry"), begin=R.RPC_ENTRY, end=R.RPC_ENTRY)
        uc.hook_add(UC_HOOK_CODE, counter("mt_rx"), begin=M.SPEC["symbols"]["mt_rx"], end=M.SPEC["symbols"]["mt_rx"])
        uc.hook_add(UC_HOOK_CODE, at_wait, begin=R.MIDI_WAIT, end=R.MIDI_WAIT)
        uc.hook_add(UC_HOOK_CODE, at_job_wait, begin=R.JOB_WAIT, end=R.JOB_WAIT)
        machine.flush()

    def send(self, msg: bytes, budget: int = 120_000_000, step: int = 1_000_000, tail: int = 0,
             poll=None) -> tuple[list, dict]:
        """-> (the replies MSG drew, the hit counts it caused); runs until a reply has come, then TAIL more. POLL:
        called after each step (LOCK: the UI loop's mt_rx_poll, called as mt1_poll calls it: the snapshot's UI
        task does not run its loop here, as in scripts/emu_multitone_member.py)"""
        before, hits0 = len(self.replies), dict(self.hits)
        self.m.write(self.buf, msg)
        self.m.flush()
        if self.hits["midi_loop"]:
            self.pending.append(len(msg))
        else:                                   # parked in the snapshot: the first message wakes it
            self.m.call(self.R.USB_RX, self.buf, len(msg))
        ran = 0
        while len(self.replies) == before and ran < budget:
            got = self.panel.settle(step)
            ran += got
            if poll is not None and len(self.replies) == before:
                poll()
            if got == 0:
                break
        if tail:
            self.panel.settle(tail)
        return self.replies[before:], {k: self.hits[k] - hits0.get(k, 0) for k in self.hits}


def main() -> int:
    from dnfw.mods import multitone as M
    from emulib.machine import DIGIKIT, SNAP, Machine
    if DIGIKIT not in sys.path:                   # (digikit's emu package: Machine adds it too, later)
        sys.path.insert(0, DIGIKIT)
    from emu import dspboot
    from emulib.panel import Panel
    from emu_multitone_member import kernel_of
    import emu_safemode_rpc as R
    import mt_cli

    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("stock", type=pathlib.Path, help="stock Digitone II OS 1.12 (.syx): what is installed")
    ap.add_argument("--slot", type=int, default=3)
    ap.add_argument("--card", type=pathlib.Path, required=True, help="the card's Multitone range written here")
    ap.add_argument("--snapshot", default=SNAP)
    ap.add_argument("--json", type=pathlib.Path)
    ap.add_argument("--checks", action="store_true", help="the install checks' cases (rx_*) instead of the main run")
    ap.add_argument("--guest", type=pathlib.Path, help="--checks: a Wishes build that must pass them (rx_guest)")
    ap.add_argument("--stock111", type=pathlib.Path, help="--checks: stock Digitone II OS 1.11 (.syx): the 1.11 base's "
                    "cases (rx_111*, MT111)")
    ap.add_argument("--big", action="store_true", help="--checks with --guest: also the guest padded to a MAIN OS of "
                    "s1.h MT1_IMG_MAX (scripts/emu_mt_big.py), installed (rx_big); stage 1 1.3.0")
    ap.add_argument("--lock-only", action="store_true", help="after INFO: LOCK's cases alone (no install), with counts")
    a = ap.parse_args()
    slot = a.slot
    if not 1 <= slot < 63 or slot == SMALL_SLOT:
        raise SystemExit(f"--slot: 1..62, not {SMALL_SLOT}")
    sym = M.SPEC["symbols"]
    out: dict = {"slot": slot}

    cont = mt_cli.container(a.stock)
    check("the container sent (mt_cli.py's) = the one emu_multitone_s1.py boots (dspboot.container)",
          cont == dspboot.container(str(a.stock)), f"{len(cont):,} B, CRC 0x{zlib.crc32(cont):08x}")
    name = b"STOCK 1.12"
    import mt_slot
    s2 = mt_slot.slot_v2(cont)                        # protocol 4: format v2 (BEGIN2); v1 is refused
    pay = s2.payload
    sectors = -(-len(pay) // 512)
    out["container"] = {"bytes": len(cont), "crc": hex(zlib.crc32(cont)), "payload": len(pay),
                        "payload_crc": hex(zlib.crc32(pay)), "sectors": sectors}

    k = kernel_of(a.build)
    if k.load != M.SPEC["load"] or k.image[8:64] != bytes.fromhex(M.SPEC["code"])[8:64]:
        raise SystemExit("the build's kernel is not multitone_code.json's: rebuild it from this tree")
    rx_edit, poll_edit = edit_bytes(a.build, RX_SITE), edit_bytes(a.build, POLL_SITE)
    check("the build's router edit: jsr mt1_rx_hook", rx_edit == bytes.fromhex("4eb9") + struct.pack(
        ">I", sym["mt1_rx_hook"]), rx_edit.hex())
    machine = Machine(a.snapshot)
    for va, stock, new, what in ((RX_SITE, RX_STOCK, rx_edit, "the SysEx router's lea"),
                                 (POLL_SITE, POLL_STOCK, poll_edit, "the UI loop's redraw test")):
        if machine.read(va, 6) != stock:
            raise SystemExit(f"the snapshot's {what} at 0x{va:08x} is not stock 1.12's")
        machine.write(va, new)
    machine.write(k.load, k.image)                                   # the kernel, as the loader copies it
    from emu_s1debug import chunks_of
    dbg = chunks_of(a.build)[1]                                      # the debug chunk: the header recorder (2026-11-30)
    if dbg is None or dbg.image[:len(M.SPEC["dbg"]["code"]) // 2] != bytes.fromhex(M.SPEC["dbg"]["code"]):
        raise SystemExit("the build's debug chunk is not multitone_code.json's: rebuild it from this tree")
    machine.write(dbg.load, dbg.image + bytes(dbg.bss))
    machine.flush()
    es = machine.ev.get("esdhc")
    card = getattr(es, "card", None)
    if card is None or not hasattr(card, "overlay"):
        raise SystemExit("the snapshot machine has no eMMC card model (esdhc)")
    overlay0 = dict(card.overlay)
    panel = Panel(machine, png_dir="out/multitone-rx")
    panel.settle(20_000_000)
    lk = Link(machine, panel)
    seq = [0x100]

    def mt(cmd: int, args: bytes = b"", **kw) -> dict:
        seq[0] += 1
        got, hits = lk.send(mt_request(seq[0], cmd, args), **kw)
        mine = [d for d in (mt_decode(r) for r in got) if d is not None]
        r = mine[0] if len(mine) == 1 else {}
        ok = len(got) == 1 and len(mine) == 1 and r.get("seq") == seq[0] and r.get("cmd") == cmd | 0x80 \
            and hits["rpc_entry"] == 0 and hits["mt_rx"] == 1
        if not ok:
            lk_bad.append({"cmd": cmd, "replies": [g[:24].hex() for g in got], "hits": hits})
        return r

    lk_bad: list[dict] = []

    def ui_poll() -> None:                         # the UI loop's mt_rx_poll (LOCK's half in the UI task)
        from emu_erase import guest_call
        guest_call(machine, sym["mt_rx_poll"], limit=200_000_000)

    def stock_rpc(name: str, op: int, payload: bytes = b"", budget: int = 120_000_000) -> dict:
        seq[0] += 1
        got, hits = lk.send(R.request(seq[0], op, payload), budget=budget, tail=5_000_000)
        d = [R.decode(r) for r in got]
        out.setdefault("stock", {})[name] = {"replies": d, "hits": hits}
        return d[0] if len(d) == 1 else {}

    def words(r: dict, n: int) -> list[int]:
        d = r.get("data", b"")
        return list(struct.unpack(f">{n}I", d[:4 * n])) if len(d) >= 4 * n else []

    # 1 held
    r = mt(INFO)
    check("INFO before the decision point: status 4 (held), nothing written", r.get("status") == 4
          and card.overlay == overlay0, f"{r.get('status')}")
    r = mt(LOCK, struct.pack(">5I", 0, 1, 0, 1, 0))
    check("LOCK before the decision point: status 4 (held), nothing written", r.get("status") == 4
          and card.overlay == overlay0, f"{r.get('status')}")
    machine.write(sym["mt1_state"], struct.pack(">I", WHY_NO_PICK))  # (mt1_late's return on a boot without a pick)
    machine.flush()

    # 2 stock's RPC through the hook
    p = stock_rpc("Ping", 0x01)
    v = stock_rpc("SoftwareVersion", 0x02)
    check("stock's Ping and SoftwareVersion answered by stock through the hook (0x81; 0x82 1.12), our receiver passed",
          p.get("op") == "0x81" and v.get("op") == "0x82" and "1.12" in v.get("text", "")
          and out["stock"]["Ping"]["hits"]["mt_rx"] == 1, f"{p} {v}")

    # 3 INFO
    r = mt(INFO)
    w = words(r, 16)
    out["info0"] = w
    check(f"INFO: status 0, proto {PROTO}, not receiving, booted as a guest 0, 63 slots, healthy words and root flags "
          "0; capabilities 31 (LOCK, ERASE scheduling, identity records, NOTE, LOG), number 0 (stock 1.12), the device's sectors, "
          "no request",
          r.get("status") == 0 and len(w) == 16 and w[0] == PROTO and w[1] == 0 and w[7] == 0 and w[8] == 63
          and w[9:12] == [0, 0, 0] and w[12:14] == [CAPS, 0] and w[14] > 0x2E00000 and w[15] == 0, f"{w}")
    out["sectors"] = w[14] if len(w) == 16 else 0
    if a.checks:
        run_checks(a, mt, words, machine, card, s2, cont, sym, out)
        run_hdrlog(mt, machine, card, s2, cont, sym, out)
        if a.guest:
            route_guest(a, out)
        return finish(a, out, lk)
    if a.lock_only:                               # (a quick look at LOCK: how often the UI task polls, stock's calls)
        from unicorn import UC_HOOK_CODE
        cnt = {"mt_rx_poll": 0, "set_sound": 0, "blk_write": 0, "mt1_poll": 0}

        def counter(key):
            def h(uc, address, size, user):
                cnt[key] += 1
            return h
        for key, va in (("mt_rx_poll", sym["mt_rx_poll"]), ("mt1_poll", sym["mt1_poll"]), ("set_sound", 0x4012EA46),
                        ("blk_write", 0x4012CA60)):
            machine.uc.hook_add(UC_HOOK_CODE, counter(key), begin=va, end=va)
        run_lock(mt, card, out, ui_poll)
        out["lock_counts"] = cnt
        print("  counts", cnt, flush=True)
        return finish(a, out, lk)

    # 4 install
    def install(s: int, c: bytes, nm: bytes, again_first: bool = False,
                note: bytes | None = None) -> tuple[dict, list[str]]:
        bad = []
        r = mt(BEGIN2, s2.begin2_args(s, nm, note=note))
        if r.get("status") != 0 or words(r, 1) != [0]:
            bad.append(f"BEGIN2 {r.get('status')} {words(r, 1)}")
        n = -(-len(c) // 512)
        for i in range(n):
            part = c[i * 512:(i + 1) * 512]
            for _ in range(2 if again_first and i == 0 else 1):
                r = mt(WRITE, struct.pack(">I", i * 512) + part, step=250_000)
                nxt = words(r, 1)
                if r.get("status") != 0 or nxt != [i * 512 + len(part)]:
                    bad.append(f"WRITE {i * 512}: {r.get('status')} {nxt}")
            if i and i % 500 == 0:
                print(f"    {i}/{n} sectors, {panel.ran:,} instructions so far", flush=True)
        r = mt(END, budget=2_000_000_000, step=20_000_000)
        return r, bad

    ran0 = panel.ran
    r, bad = install(slot, pay, name, again_first=True, note=INSTALL_NOTE)
    out["install_instructions"] = panel.ran - ran0
    check(f"BEGIN2 slot {slot}, {sectors} WRITEs (the first one twice), all status 0 with the next offset", not bad,
          "; ".join(bad[:5]))
    check("END: status 0, the CRC read back = the payload's, reason 0 (the install checks passed)",
          r.get("status") == 0 and words(r, 2) == [zlib.crc32(pay), 0], f"{r.get('status')} {words(r, 2)}")
    dsym = M.SPEC["dbg"]["symbols"]                                 # (1.0.1: the install's box, s1ipbox.c)
    ip = [machine.long(dsym[k]) for k in ("ip_phase", "ip_slot", "ip_starts", "ip_ends")]
    check(f"the install's box phases set around the receiver (s1ipbox.c): INSTALLED (3), slot {slot}, one start, one "
          "end", ip == [3, slot, 1, 1], f"{ip}")

    # 5 slot, pick, forget
    r = mt(SLOT, struct.pack(">I", slot))
    want_hdr = s2.header()                                           # (2026-11-28: no stored name; MTID instead)
    check(f"SLOT {slot}: the v2 header (magic, version 2, base 0x0112, length, CRC, the name zeros, image, ranges, "
          "its CRC)", r.get("status") == 0 and r.get("data") == want_hdr, (r.get("data") or b"").hex()[:80])
    import mt_label                                                  # (the note record, guestrx.c's twin)
    r = mt(SLOT, struct.pack(">II", slot, 1))
    check(f"SLOT {slot} part 1: 64 zeros (stock 1.12 carries no MTFW descriptor: no identity record), then the note "
          f"BEGIN2 sent ({INSTALL_NOTE.decode()!r}) as END wrote it (protocol 7: MTNT, layout 1, its length, its CRC)",
          r.get("status") == 0 and r.get("data") == bytes(64) + mt_label.note_record(INSTALL_NOTE),
          (r.get("data") or b"").hex()[128:200])
    run_note(mt, words, card, slot, s2, out)
    r = mt(PICK, struct.pack(">I", slot))
    check(f"PICK {slot}: status 0", r.get("status") == 0, f"{r.get('status')}")
    r = mt(PICK, struct.pack(">I", 7))
    check("PICK of an empty slot (7): refused (1)", r.get("status") == 1, f"{r.get('status')}")
    small = bytes(range(256)) * 3                                    # 768 B
    r = mt(BEGIN, struct.pack(">IIII", SMALL_SLOT, len(small), zlib.crc32(small), 0x0112) + b"SMALL".ljust(32, b"\0"))
    check(f"BEGIN (format v1) into slot {SMALL_SLOT}: refused (1), reason V1 (0x0101)",
          r.get("status") == 1 and words(r, 1) == [0x0101], f"{r.get('status')} {words(r, 1)}")
    r = mt(FORGET, struct.pack(">I", SMALL_SLOT))
    r2 = mt(SLOT, struct.pack(">I", SMALL_SLOT))
    check(f"FORGET {SMALL_SLOT}: status 0, its header zeros", r.get("status") == 0 and r2.get("data") == bytes(128),
          f"{r.get('status')} {(r2.get('data') or b'').hex()[:32]}")
    r = mt(INFO)
    w = words(r, 16)
    out["info1"] = w
    check(f"INFO: the root's pick {slot}, pending 0, tries 0; not receiving", len(w) == 16 and w[4:7] == [slot, 0, 0]
          and w[1] == 0, f"{w}")
    r = mt(ROUTE, struct.pack(">I", 1))
    w = words(mt(INFO), 16)
    r0 = mt(ROUTE, struct.pack(">I", 0))
    w0 = words(mt(INFO), 16)
    out["route"] = {"on": w, "off": w0}
    check(f"ROUTE 1 taken (status 0: this stage 1 decides early, nobs2 B2; 2026-11-29), the root's flags 1, pick {slot} "
          f"kept; ROUTE 0: status 0, flags 0",
          r.get("status") == 0 and r0.get("status") == 0 and len(w) == 16 and len(w0) == 16
          and w[11] == 1 and w0[11] == 0 and w[4:7] == w0[4:7] == [slot, 0, 0], f"status {r.get('status')} {r0.get('status')}; {w} {w0}")

    def sector(n: int) -> bytes:
        return card.data_for(18, n, 512)

    run_lock(mt, card, out, ui_poll)
    run_erase(mt, words, card, sector, slot, s2, out)

    # RESTART (10, 2026-11-27): refused without Wishes' REMOTE CONTROL ON (no WSET sector, then one with the OFF bit),
    # taken with it (status 0; the reset itself comes 200 ms later from the UI loop, after this test's last message)
    def wset(flags: int) -> None:
        s0, s1 = WSET_MAGIC, 1
        words = (s0, s1, flags, (~s0 ^ s1 ^ flags) & 0xFFFFFFFF) + (0,) * 124
        for i, bt in enumerate(struct.pack(">128I", *words)):
            card.overlay[WSET_SECTOR * 512 + i] = bt
    r_none = mt(RESTART)
    wset(2)
    r_off = mt(RESTART)
    wset(0)
    r_on = mt(RESTART)
    out["restart"] = [r_none.get("status"), r_off.get("status"), r_on.get("status")]
    for i in range(512):                            # the test's own sector out again (not the receiver's write)
        card.overlay.pop(WSET_SECTOR * 512 + i, None)
    check("RESTART: refused (1) with no REMOTE CONTROL setting and with it OFF; taken (0) with it ON",
          out["restart"] == [1, 1, 0], f"{out['restart']}")

    # 6 the card
    changed = {o for o, b in card.overlay.items() if overlay0.get(o) != b}
    first = DRV_BASE + slot * PART
    got_cont = card.data_for(18, first + 1, sectors * 512)
    import mt_label
    check("the card: the slot's header sector exactly (the header, zeros, its last note at 192, zeros)",
          sector(first) == want_hdr + bytes(64) + mt_label.note_record(FINAL_NOTE) + bytes(256))
    check("the card: the payload's sectors exactly (the last one's tail zero)",
          got_cont == pay + bytes(sectors * 512 - len(pay)))
    check(f"the card: the root = pick {slot}, pending 0, tries 0, its CRC; the sector's rest 0",
          sector(DRV_BASE) == root_body(slot) + bytes(480), sector(DRV_BASE)[:32].hex())
    check(f"the card: slot {SMALL_SLOT}'s header zero", sector(DRV_BASE + SMALL_SLOT * PART) == bytes(512))
    allowed = [(DRV_BASE, DRV_BASE + 1), (first, first + 1 + sectors),
               (DRV_BASE + SMALL_SLOT * PART, DRV_BASE + SMALL_SLOT * PART + 1),
               (DRV_BASE + OPEN_SLOT * PART, DRV_BASE + OPEN_SLOT * PART + 1),
               (DRV_BASE + OLD_SLOT * PART, DRV_BASE + OLD_SLOT * PART + 1),
               (DRV_BASE + NOTE_OPEN_SLOT * PART, DRV_BASE + NOTE_OPEN_SLOT * PART + 1),
               (ER_REQ, ER_REQ + 1), (LOCK_SECTOR, LOCK_SECTOR + 1), (HL_SECTOR, HL_SECTOR + 1)]
    outside = [o for o in changed if not any(lo * 512 <= o < hi * 512 for lo, hi in allowed)]
    check("nothing written outside the root, those five slots' headers, the request sector (ERASE), stock's "
          "bitmap sector 0x800 (LOCK) and the header recorder's sector", not outside, f"{len(outside)} byte(s), first {sorted(outside)[:3]}")
    out["changed_bytes"] = len(changed)

    # 7 stock's RPC again: Ping and the update's start (the device's question; nothing written)
    p = stock_rpc("Ping again", 0x01)
    s = stock_rpc("OsUpgradeStart", 0x50, struct.pack(">I", len(a.stock.read_bytes())) + b"sysex\0" + b"\x01",
                  budget=200_000_000)
    check("stock's Ping and OsUpgradeStart answered by stock after the install (0x81; 0xD0 status 0)",
          p.get("op") == "0x81" and s.get("op") == "0xd0" and s.get("status") == 0, f"{p} {s}")

    # 8 one reply each
    check("every 7D 03 message: one reply, ours; stock's RPC handler never ran for one", not lk_bad, f"{lk_bad[:3]}")
    out["hits"] = lk.hits
    out["real_job_wait"] = lk.real_job_wait

    # the card's Multitone range, for emu_multitone_s1.py --use-card
    offs = sorted(o for o in card.overlay if DRV_BASE * 512 <= o < DRV_END * 512)
    with open(a.card, "wb") as f:
        f.truncate(DRV_END * 512)
        f.write(bytes.fromhex("beefbace00000001"))    # a formatted +Drive (scripts/drive_card.py): the boot asks nothing
        i = 0
        while i < len(offs):                        # one write a run of consecutive bytes
            j = i
            while j + 1 < len(offs) and offs[j + 1] == offs[j] + 1:
                j += 1
            f.seek(offs[i])
            f.write(bytes(card.overlay[o] for o in offs[i:j + 1]))
            i = j + 1
    out["card"] = str(a.card)

    # 9 (1.2.2) RESTART's second half, mt_rx_poll as mt1_poll calls it (scripts/emu_mt_restart.py), after everything
    # above (the card is written: a reset clears RAM words only, put back after each). REMOTE CONTROL ON again; held =
    # the decision not taken (mt1_state.why 0); an install opened = BEGIN2 of slot SMALL_SLOT (4 MiB, under this stage
    # 1's own limits), closed by END
    import emu_mt_restart as MR
    from emu_mt_route import begin2_args
    wset(0)
    rs = MR.Restart(machine, sym, mt, ui_poll, check, "restart:")

    def why(v: int) -> None:
        machine.write(sym["mt1_state"], struct.pack(">I", v))
    rs.run(lambda: why(0), lambda: why(WHY_NO_PICK), "stage 1's decision not taken",
           lambda: mt(BEGIN2, begin2_args(0x400000)).get("status"), lambda: mt(END), f"BEGIN2 of slot {SMALL_SLOT}")
    rs.after(f"the slot installs above (slot {slot}'s the last whole one)")
    out["restart_poll"] = rs.record
    for i in range(512):
        card.overlay.pop(WSET_SECTOR * 512 + i, None)
    return finish(a, out, lk)


def run_note(mt, words, card, slot: int, s2, out: dict) -> None:
    """NOTE (14, protocol 7): a slot's note rewritten in its header sector and nothing else of it; refused for an empty
    slot, slot 0 and 63, and while an install is open; an old slot (written before protocol 7: zeros at 192) shows no
    note and takes one; an empty text removes it; a long one keeps its first 32 bytes"""
    import mt_label
    head = s2.header()

    def sector(n: int) -> bytes:
        return card.data_for(18, n, 512)

    def part1(n: int) -> bytes:
        r = mt(SLOT, struct.pack(">II", n, 1))
        return r.get("data") or b"" if r.get("status") == 0 else b"?"

    def note(n: int, text: bytes) -> int:
        return mt(NOTE, struct.pack(">I", n) + text).get("status", -1)

    res = out.setdefault("note", {})
    first = DRV_BASE + slot * PART
    st = note(slot, b"edited later")
    res["edit"] = st
    check(f"NOTE {slot} 'edited later': status 0; SLOT part 1 = no identity, the new note; the header sector's first "
          "192 bytes unchanged (the header's CRC holds: PICK still taken)",
          st == 0 and part1(slot) == bytes(64) + mt_label.note_record(b"edited later")
          and sector(first)[:192] == head + bytes(64) and mt(PICK, struct.pack(">I", slot)).get("status") == 0,
          f"{st} {part1(slot)[64:100].hex()}")
    long_text = b"a note longer than thirty-two bytes, cut"
    st_long = note(slot, long_text)
    st_empty = note(slot, b"")
    after_empty = part1(slot)
    res["long_empty"] = [st_long, st_empty]
    check("NOTE with 40 bytes: status 0, its first 32 kept; NOTE with no text: status 0, the record zeroed (no note)",
          st_long == 0 and st_empty == 0 and after_empty == bytes(128), f"{st_long} {st_empty} {after_empty.hex()[128:160]}")
    st_l = note(slot, long_text)
    check("(the 40-byte note read back: 32 bytes)", st_l == 0 and part1(slot)[64:] == mt_label.note_record(long_text[:32]))
    ref = {"empty slot": note(NOTE_EMPTY_SLOT, b"x"), "slot 0": note(0, b"x"), "slot 63": note(63, b"x"),
           "short": mt(NOTE, b"\0\0").get("status", -1)}
    res["refused"] = ref
    check(f"NOTE refused (1) for an empty slot ({NOTE_EMPTY_SLOT}), slot 0, slot 63 and a request without a slot; "
          "nothing written there", all(v == 1 for v in ref.values())
          and sector(DRV_BASE + NOTE_EMPTY_SLOT * PART) == bytes(512), f"{ref}")
    old = DRV_BASE + OLD_SLOT * PART                 # an older receiver's slot: the header, no note
    for i, b in enumerate(head + bytes(512 - len(head))):
        card.overlay[old * 512 + i] = b
    before = part1(OLD_SLOT)
    st_old = note(OLD_SLOT, b"late note")
    res["old"] = st_old
    check(f"an old slot ({OLD_SLOT}: written before protocol 7, zeros at 192): SLOT part 1 shows no note; NOTE: status 0, "
          "the note record added, the header kept",
          before == bytes(128) and st_old == 0
          and sector(old) == head + bytes(64) + mt_label.note_record(b"late note") + bytes(256), f"{st_old}")
    b2 = mt(BEGIN2, s2.begin2_args(NOTE_OPEN_SLOT, b"OPEN"))
    st_open = note(slot, b"while open")
    e_open = mt(END)
    res["open"] = [b2.get("status"), st_open, e_open.get("status")]
    check(f"an install open (BEGIN2 slot {NOTE_OPEN_SLOT}): NOTE {slot} refused (1), its note unchanged; END closes it "
          "(1: not every sector came)", b2.get("status") == 0 and st_open == 1 and e_open.get("status") == 1
          and part1(slot)[64:] == mt_label.note_record(long_text[:32]), f"{res['open']}")
    st_final = note(slot, FINAL_NOTE)
    check(f"NOTE {slot} {FINAL_NOTE.decode()!r}: status 0", st_final == 0
          and part1(slot) == bytes(64) + mt_label.note_record(FINAL_NOTE), f"{st_final}")


def run_lock(mt, card, out: dict, ui_poll) -> None:
    """LOCK (11) end to end: the receiver keeps the request, the UI task (mt1_poll -> mt_rx_poll) calls stock 1.12's
    setters and answers (lock.md 4, 8.2). Only sector 0x800 is written, by stock's writer."""
    ov0 = dict(card.overlay)
    res: dict = {}

    def lock(kind: int, state: int, bank: int, ns: list[int]) -> tuple[int, list[int]]:
        r = mt(LOCK, struct.pack(f">{4 + len(ns)}I", kind, state, bank, len(ns), *ns), poll=ui_poll)
        d = r.get("data") or b""
        cnt = struct.unpack(">I", d[:4])[0] if len(d) >= 4 else -1
        return r.get("status", -1), list(d[4:4 + cnt]) if cnt >= 0 else []

    for name, kind, bank, n in (("sound", 0, 0, 1), ("kit", 1, 0, 1)):     # factory items: occupied, named
        seq = [lock(kind, 1, bank, [n]), lock(kind, 1, bank, [n]), lock(kind, 0, bank, [n]), lock(kind, 0, bank, [n])]
        res[name] = seq
        check(f"LOCK {name} bank {bank} n {n}: lock (0, item 3), the same again (0, 3), unlock (0, item 0), again (0, 0)",
              seq == [(0, [3]), (0, [3]), (0, [0]), (0, [0])], f"{seq}")
    proj = [lock(2, 1, 0, [5]), lock(2, 0, 0, [5])]
    res["project"] = proj
    check("LOCK project 5: a lock answers 0 and item 3 (occupied) or 5 and item 0x80 (empty: stock refuses); the unlock "
          "0, item 0", proj[0] in ((0, [3]), (5, [0x80])) and proj[1] == (0, [0]), f"{proj}")
    two = lock(0, 1, 7, [0, 255])                                      # sound 1792: a user bank; 2047 empty
    res["two"] = two
    check("LOCK two sounds of bank H (0, 255): one reply, two item bytes, each 3 or 0x80, status 0 or 5 as they say",
          two[0] in (0, 5) and len(two[1]) == 2 and all(x in (3, 0x80) for x in two[1])
          and (two[0] == 5) == (0x80 in two[1]), f"{two}")
    if two[0] in (0, 5):
        lock(0, 0, 7, [0, 255])
    bad = {"kind 3": lock(3, 1, 0, [0])[0], "state 2": lock(0, 2, 0, [0])[0], "bank 8": lock(0, 1, 8, [0])[0],
           "project bank 1": lock(2, 1, 1, [0])[0], "n 256": lock(0, 1, 0, [256])[0], "kit n 128": lock(1, 1, 0, [128])[0],
           "project 128": lock(2, 1, 0, [128])[0], "count 0": lock(0, 1, 0, [])[0],
           "count 33": lock(0, 1, 0, list(range(33)))[0]}
    r = mt(LOCK, struct.pack(">4I", 0, 1, 0, 2) + struct.pack(">I", 0), poll=ui_poll)  # count 2, one n: short
    bad["short"] = r.get("status")
    res["bad"] = bad
    check("LOCK refused (1) for a bad kind, state, bank, n, count or length (project slot 128 included)",
          all(v == 1 for v in bad.values()), f"{bad}")
    changed = sorted({o // 512 for o, b in card.overlay.items() if ov0.get(o) != b})
    res["sectors_changed"] = changed
    check("LOCK: the card's only changed sector is 0x800 (stock's bitmap, written by stock's own writer)",
          changed == [LOCK_SECTOR], f"{[hex(x) for x in changed[:5]]}")
    out["lock"] = res


def run_erase(mt, words, card, sector, slot: int, s2, out: dict) -> None:
    """ERASE (12) and ERASE STATUS (13): the receiver schedules (the MTER record) and cancels; refusals OP, TARGET,
    OPEN, PENDING, IN_USE (erase-split2.md 2.1, 2.6.1, 2.6.3, 2.6.4)"""
    res: dict = {}

    def erase(op: int, target: int, pid: int, word: int) -> tuple[int, list[int]]:
        r = mt(ERASE, struct.pack(">4I", op, target, pid, word))
        return r.get("status", -1), words(r, 1)

    def status() -> tuple[int, bytes]:
        r = mt(ERASE_STATUS)
        return r.get("status", -1), r.get("data") or b""

    st0 = status()
    check("ERASE STATUS with nothing on the +Drive: status 0, 96 zero bytes", st0 == (0, bytes(96)), f"{st0[0]} {st0[1][:8].hex()}")
    refusals = {"samples, wrong confirm": erase(1, 0, PLAN_SAMPLES, DATA), "op 5": erase(5, 0, 0, SMPL),
                "data 1 (the kernel)": erase(2, 1, 1, DATA), "data 0 (stock)": erase(2, 0, 1, DATA),
                "data 0x4000": erase(2, 0x4000, 1, DATA), "slot 63": erase(3, 63, 1, SLOTW),
                "samples, target 1": erase(1, 1, PLAN_SAMPLES, SMPL), "cancel, plan id 1": erase(0, 0, 1, STOPW),
                f"slot {slot} (installed)": erase(3, slot, 1, SLOTW)}
    r = mt(ERASE, struct.pack(">3I", 1, 0, PLAN_SAMPLES))
    refusals["short"] = (r.get("status", -1), words(r, 1))
    want = {"samples, wrong confirm": (1, [1]), "op 5": (1, [1]), "data 1 (the kernel)": (1, [2]),
            "data 0 (stock)": (1, [2]), "data 0x4000": (1, [1]), "slot 63": (1, [1]), "samples, target 1": (1, [1]),
            "cancel, plan id 1": (1, [1]), f"slot {slot} (installed)": (1, [5]), "short": (1, [1])}
    res["refusals"] = refusals
    check("ERASE refused (1) with 2.6.1's reasons: OP for a wrong confirm, an op above 4, DATA above 0x3FFF, SLOT 63, a "
          "target for SAMPLES, a CANCEL with a plan id, a short body; TARGET for DATA 0 and 1; IN_USE for an installed "
          "slot", refusals == want, f"{refusals}")
    check("ERASE: nothing written by the refusals (the request sector still zero)", sector(ER_REQ) == bytes(512))
    b2 = mt(BEGIN2, s2.begin2_args(OPEN_SLOT, b"OPEN"))
    op_open = erase(1, 0, PLAN_SAMPLES, SMPL)
    c_open = erase(0, 0, 0, STOPW)
    e_open = mt(END)
    res["open"] = [b2.get("status"), op_open, c_open, e_open.get("status")]
    check("an install open (BEGIN2): ERASE refused (1, OPEN 3); CANCEL taken (0, 0, nothing pending); END closes it "
          "(1: not every sector came)", b2.get("status") == 0 and op_open == (1, [3]) and c_open == (0, [0])
          and e_open.get("status") == 1 and sector(ER_REQ) == bytes(512), f"{res['open']}")
    ok = erase(1, 0, PLAN_SAMPLES, SMPL)
    rec = sector(ER_REQ)
    body = struct.pack(">IHHIIIII", 0x4D544552, 1, 32, 1, 0, PLAN_SAMPLES, SMPL, 1)
    check("ERASE SAMPLES with the worked plan id: 0, reason 0; the request sector = MTER, layout 1, size 32, op 1, "
          "target 0, the id, SMPL, serial 1, its CRC, then zeros", ok == (0, [0])
          and rec == body + struct.pack(">I", zlib.crc32(body)) + bytes(480), f"{ok} {rec[:32].hex()}")
    st = status()
    d = st[1]
    check("ERASE STATUS: a request (1), op 1, target 0, the id, serial 1, SMPL; no checkpoint, no result",
          st[0] == 0 and len(d) == 96 and d[:4] == b"\x01\x01\x00\x00"
          and d[4:20] == struct.pack(">4I", 0, PLAN_SAMPLES, 1, SMPL) and d[20:] == bytes(76), d[:24].hex())
    w = words(mt(INFO), 16)
    pend = erase(4, 0, 0x59B5F3B5, EVRY)
    res["pending"] = [w[15] if len(w) == 16 else None, pend]
    check("INFO word 15: the pending op (1); a second ERASE refused (1, PENDING 4), the request kept",
          len(w) == 16 and w[15] == 1 and pend == (1, [4]) and sector(ER_REQ) == rec, f"{res['pending']}")
    c1, c2 = erase(0, 0, 0, STOPW), erase(0, 0, 0, STOPW)
    st = status()
    w = words(mt(INFO), 16)
    res["cancel"] = [c1, c2, st[0], w[15] if len(w) == 16 else None]
    check("CANCEL: 0 (the request sector zeroed), CANCEL again: 0; ERASE STATUS shows none; INFO word 15 0",
          c1 == (0, [0]) and c2 == (0, [0]) and sector(ER_REQ) == bytes(512) and st == (0, bytes(96))
          and len(w) == 16 and w[15] == 0, f"{res['cancel']}")
    out["erase"] = res


def finish(a, out: dict, lk) -> int:
    out["failures"] = failures
    ok = not failures
    print(f"{'PASS' if ok else 'FAIL'}: {len(failures)} failure(s); hits {lk.hits}; install "
          f"{out.get('install_instructions', 0):,} instructions", flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0 if ok else 1


def _site_cases() -> list[tuple[str, int, int, int]]:
    """(name, va, length, reason) of every site and anchor (csrc/multitone/fgsites.h, mtkit/guest.py)"""
    return [("rx_site1", 0x401353AE, 8, 0x0601), ("rx_site2", 0x4012681C, 6, 0x0602),
            ("rx_site3", 0x4002ED56, 40, 0x0603), ("rx_anchor1", 0x400004E8, 10, 0x0701),
            ("rx_anchor2", 0x4012C3AE, 12, 0x0702), ("rx_anchor3", 0x4012C48C, 12, 0x0703),
            ("rx_anchor4", 0x4012D484, 16, 0x0704), ("rx_anchor5", 0x4002EB40, 6, 0x0705),
            ("rx_anchor6", 0x4002EBB2, 6, 0x0706)]


def _as_stage1(g2: "mt_slot.Slot2") -> "mt_slot.Slot2":
    """G2 (the Wishes guest, v2) with its MTFW descriptor's identity made registry line 0's (number 0, Elektron . DN2
    . 1.12: Multitone's stage 1, dnfw.multitone.mtfw.stock_descriptor) and the descriptor's and image's CRCs made good
    again: what a stage-1 image claims. The receiver refuses it (IDENT 8; the User, 2026-11-28: "we should actually
    refuse such image")."""
    import mt_slot
    from dnfw.multitone import identity as I
    d = g2.desc_off()
    if d is None:
        raise SystemExit("rx_stage1: the guest has no MTFW descriptor")
    img = bytearray(g2.payload[:g2.img_len])
    size = struct.unpack_from(">H", img, d + 6)[0]
    img[d + 8:d + 48] = I.Identity(0, I.pack_version("1.12"), "Elektron", "DN2").pack()
    struct.pack_into(">I", img, d + size - 4, zlib.crc32(bytes(img[d:d + size - 4])))
    return mt_slot.Slot2(g2.img_len, zlib.crc32(bytes(img)), g2.ranges, bytes(img) + g2.payload[g2.img_len:])


def route_guest(a, out: dict) -> None:
    """2026-11-29: ROUTE in the --guest Wishes build's receiver (scripts/emu_mt_route.py, its own machine): the jump
    taken under stage 1 ba801720's kernel head and one with MT_HEAD_EARLY, status 5 under f2c324b1's, none, not booted"""
    import subprocess
    work = (a.card.parent / (a.card.stem + "_route")).resolve()
    js = work / "route.json"
    work.mkdir(parents=True, exist_ok=True)
    p = subprocess.run([sys.executable, "-u", str(HERE / "emu_mt_route.py"), str(a.guest), "--work", str(work),
                        "--json", str(js)], capture_output=True, text=True)
    r = json.loads(js.read_text()) if js.exists() else {}
    out["route_guest"] = r
    bad = [k for k, c in r.get("checks", {}).items() if not c["ok"]]
    check("the guest's ROUTE (emu_mt_route.py): the jump taken only under an early stage 1 (ba801720's build id, "
          "MT_HEAD_EARLY); status 5 under f2c324b1, with no kernel, not booted; and in each of the five cases the "
          "header recorder (hlrec.h, 2026-11-30): a FORGET recorded with who 2 or 3, number 3, the head's build id; LOG; "
          "then BEGIN2 against the booting stage 1's guest-size limits (services MT_SV_LIMITS, else the compiled ones); "
          "(2.0.1) RESTART in the guest's receiver kept while busy or held, cancelled by an install opened since, reset "
          "after an install and after lamp writes (9 checks, lim:old since stage 1 1.3.0: 26 in all)",
          p.returncode == 0 and r.get("ok") is True and len(r.get("checks", {})) == 26,
          "; ".join(bad) or p.stdout.strip()[-300:])


def _trunc_slot(s2, cont: bytes) -> "mt_slot.Slot2":
    """run_checks' rx_trunc: stock's first TRUNC bytes of MAIN OS, the container's head as its only range (passes)"""
    import mt_slot
    image, r0 = s2.payload[:TRUNC], cont[:s2.ranges[0][1]]
    pay = image + bytes(-len(image) % 512) + r0 + bytes(-len(r0) % 4)
    return mt_slot.Slot2(len(image), zlib.crc32(image), ((s2.ranges[0][0], len(r0), zlib.crc32(r0)),), pay)


def run_hdrlog(mt, machine, card, s2, cont: bytes, sym: dict, out: dict) -> None:
    """the slot-header recorder (hlrec.h) in stage 1: entries for BEGIN2, END, FORGET; LOG; a failing recorder"""
    import mt_cli
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC
    sl = _trunc_slot(s2, cont)
    first = DRV_BASE + HL_SLOT * PART
    build = struct.unpack(">I", machine.read(0x47F00004, 4))[0]          # the kernel's head: mt_head.build
    res: dict = {}

    def sector(n: int) -> bytes:
        return card.data_for(18, n, 512)

    def log() -> dict:
        return mt_cli.hdrlog_parse(sector(HL_SECTOR))

    def install(s: int) -> tuple[list[int], list[int]]:
        """BEGIN2, the payload placed as the WRITEs leave it, END -> ([BEGIN2's seq, END's], [statuses])"""
        b = mt(BEGIN2, sl.begin2_args(s, b"HL"))
        for i, byte in enumerate(sl.payload):
            card.overlay[(DRV_BASE + s * PART + 1) * 512 + i] = byte
        machine.write(sym["rx_next"], struct.pack(">I", len(sl.payload)))
        machine.flush()
        e = mt(END, budget=6_000_000_000, step=20_000_000)
        return [b.get("seq"), e.get("seq")], [b.get("status"), e.get("status")]

    def want(e: dict, seq: int, op: str, slot: int, req: int, was: bool) -> bool:
        return (e["seq"], e["op"], e["slot"], e["req_seq"], e["was_valid"], e["who"], e["number"], e["booted"],
                e["build"]) == (seq, op, slot, req, was, "stage 1", 0, 0, build) and e["boot_tag"] & 1

    l0 = log()
    n0 = l0["next"]
    res["before"] = {"valid": l0["valid"], "next": n0, "lost": l0["lost"]}
    check("the recorder: rx-checks' installs and FORGETs already recorded (a valid sector, entries)", l0["valid"]
          and n0 > 0, f"{res['before']}")
    q1, st1 = install(HL_SLOT)
    f1 = mt(FORGET, struct.pack(">I", HL_SLOT))
    q2, st2 = install(HL_SLOT)
    hdr_after = sector(first)
    f2 = mt(FORGET, struct.pack(">I", HL_SLOT))
    l1 = log()
    new = [e for e in l1["entries"] if e["seq"] >= n0]
    res["entries"] = new
    plan = [(n0, "BEGIN2", q1[0], False), (n0 + 1, "END", q1[1], False), (n0 + 2, "FORGET", f1.get("seq"), True),
            (n0 + 3, "BEGIN2", q2[0], False), (n0 + 4, "END", q2[1], False), (n0 + 5, "FORGET", f2.get("seq"), True)]
    check(f"install, FORGET, install, FORGET slot {HL_SLOT}: all taken (0)", st1 == st2 == [0, 0]
          and f1.get("status") == f2.get("status") == 0 and hdr_after[:128] == sl.header(), f"{st1} {st2}")
    check("the recorder: six entries in order (BEGIN2, END, FORGET, BEGIN2, END, FORGET), each with its request's "
          "seq, who 1 (stage 1), number 0, the kernel's build id, an odd boot tag; the header valid before each FORGET "
          "only", len(new) == 6 and l1["next"] == n0 + 6 and l1["lost"] == l0["lost"]
          and all(want(e, *pl[:2], HL_SLOT, pl[2], pl[3]) for e, pl in zip(new, plan)),
          f"{[(e['seq'], e['op'], e['req_seq'], e['was_valid']) for e in new]} vs {plan}")
    check("the recorder: one boot tag, the entries' numbers in this boot consecutive",
          len({e["boot_tag"] for e in l1["entries"]}) == 1
          and [e["in_boot"] for e in new] == list(range(new[0]["in_boot"], new[0]["in_boot"] + 6)) if new else False)
    parts = [mt(LOG, struct.pack(">I", k)) for k in range(4)]
    bad = mt(LOG, struct.pack(">I", 4))
    check("LOG 0..3: status 0, the card's recorder sector quarter by quarter; LOG 4: refused (1)",
          all(r.get("status") == 0 for r in parts) and b"".join(r.get("data", b"") for r in parts) == sector(HL_SECTOR)
          and bad.get("status") == 1, f"{[r.get('status') for r in parts]} {bad.get('status')}")

    # the recorder's writes failing: the install goes on, its header written; the next entry stored counts them
    fail = {"on": True, "n": 0}

    def at_write(uc, address, size, user):
        sp = uc.reg_read(UC_M68K_REG_A7)
        if fail["on"] and struct.unpack(">I", uc.mem_read(sp + 4, 4))[0] == HL_SECTOR:
            fail["n"] += 1
            uc.reg_write(UC_M68K_REG_D0, 1)
            uc.reg_write(UC_M68K_REG_A7, sp + 4)
            uc.reg_write(UC_M68K_REG_PC, struct.unpack(">I", uc.mem_read(sp, 4))[0])
    h = machine.uc.hook_add(UC_HOOK_CODE, at_write, begin=0x4012CA60, end=0x4012CA60)
    before = sector(HL_SECTOR)
    q3, st3 = install(HL_SLOT + 1)
    fail["on"] = False
    machine.uc.hook_del(h)
    res["fail"] = {"status": st3, "failed_writes": fail["n"]}
    check(f"the recorder's writes failing: install into slot {HL_SLOT + 1} taken (0, 0), its header written; two "
          "recorder writes refused; its sector unchanged", st3 == [0, 0] and fail["n"] == 2
          and sector(DRV_BASE + (HL_SLOT + 1) * PART)[:128] == sl.header() and sector(HL_SECTOR) == before,
          f"{res['fail']}")
    f3 = mt(FORGET, struct.pack(">I", HL_SLOT + 1))
    l2 = log()
    e = l2["entries"][-1] if l2["entries"] else {}
    res["after_fail"] = {"next": l2["next"], "lost": l2["lost"], "last": e}
    check("then FORGET: stored as the next entry (no number used by the lost two), lost + 2",
          f3.get("status") == 0 and l2["next"] == n0 + 7 and l2["lost"] == l0["lost"] + 2
          and want(e, n0 + 6, "FORGET", HL_SLOT + 1, f3.get("seq"), True), f"{res['after_fail']}")

    # a broken sector: started afresh (sequence 0)
    card.overlay[HL_SECTOR * 512 + 100] = card.data_for(18, HL_SECTOR, 512)[100] ^ 0xFF
    f4 = mt(FORGET, struct.pack(">I", HL_SLOT + 2))                          # an empty slot: logged, flag 0
    l3 = log()
    res["afresh"] = {"next": l3["next"], "lost": l3["lost"], "entries": l3["entries"]}
    check("a broken recorder sector: the next entry starts it afresh (next 1, lost 0, entry 0: FORGET of an empty slot, "
          "the flag 0)", f4.get("status") == 0 and l3["valid"] and l3["next"] == 1 and l3["lost"] == 0
          and len(l3["entries"]) == 1 and want(l3["entries"][0], 0, "FORGET", HL_SLOT + 2, f4.get("seq"), False),
          f"{res['afresh']}")
    out["hdrlog"] = res


def run_checks(a, mt, words, machine, card, s2, cont: bytes, sym: dict, out: dict) -> None:
    """the receiver's install checks (protocol 4): one install per check into CHECK_SLOT, END's verdict"""
    import mt_slot
    img = s2.payload[:s2.img_len]
    r0 = cont[:s2.ranges[0][1]]                       # range 0: the container's head (ELE3 header, table, ...)

    def slot2(image: bytes, ranges: list[bytes], offs=None, base: int = mt_slot.BASE) -> "mt_slot.Slot2":
        pay = bytearray(image + bytes(-len(image) % 512))
        rr = []
        for k, data in enumerate(ranges):
            rr.append(((offs or s2.ranges)[k][0], len(data), zlib.crc32(data)))
            pay += data + bytes(-len(data) % 4)
        return mt_slot.Slot2(len(image), zlib.crc32(image), tuple(rr), bytes(pay), base)

    def trunc(edit=None, of=None, base: int = mt_slot.BASE) -> "mt_slot.Slot2":
        """the first TRUNC bytes of a MAIN OS (stock 1.12's, or OF's: (image, range 0, its slot)) and range 0"""
        src_img, src_r0, src = of or (img, r0, s2)
        image, head = bytearray(src_img[:TRUNC]), bytearray(src_r0)
        if edit is not None:
            edit(image, head)
        return slot2(bytes(image), [bytes(head)], src.ranges, base)

    def flip(va: int, n: int):
        def e(image, head):
            image[va - IMAGE_BASE + n - 1] ^= 0xFF
        return e

    def setb(at: int, v: bytes, in_head: bool = True):
        def e(image, head):
            (head if in_head else image)[at:at + len(v)] = v
        return e

    area = (b"DNFW" + struct.pack(">II", 56, 1) + b"CODE" + struct.pack(">II", 24, 32)
            + struct.pack(">4I", 0x47F00000, 16, 0, 0) + bytes(16))
    full_ranges = [cont[o:o + n] for o, n, _ in s2.ranges]
    cases = [("rx_trunc", trunc(), 0),
             ("rx_header", trunc(setb(0, b"ELE4")), 0x0201),
             ("rx_count", trunc(setb(0x1C, bytes(4))), 0x0201),
             ("rx_product", trunc(setb(4, struct.pack(">I", 53))), 0x0301),
             ("rx_version", trunc(setb(0x14, b"2")), 0),          # (1.3.0: the text is not the base)
             ("rx_entry", trunc(lambda image, head: image.__setitem__(3, image[3] | 1)), 0x0501)]
    cases += [(nm, trunc(flip(va, n)), why) for nm, va, n, why in _site_cases()]
    cases.append(("rx_ram", slot2(img + area, full_ranges), 0x0801))
    if a.stock111 is not None:                         # MT111 (2026-12-28): the 1.11 base, by its sites
        import mt_cli
        c111 = mt_cli.container(a.stock111)
        s111 = mt_slot.slot_v2(c111)
        if s111.base != 0x0111:
            check("rx_111: --stock111 is built on stock 1.11 (its sites)", False, f"base {s111.base:#06x}")
        of = (s111.payload[:s111.img_len], c111[:s111.ranges[0][1]], s111)
        cases += [("rx_111", trunc(of=of, base=0x0111), 0), ("rx_111_as112", trunc(of=of), 0x0701),
                  ("rx_112_as111", trunc(base=0x0111), 0x0701),       # (ANCHOR 1 is in the first sector)
                  ("rx_111_r1", trunc(flip(0x401350CE, 8), of=of, base=0x0111), 0x0601)]
    if a.guest is not None:
        import mt_cli
        g2 = mt_slot.slot_v2(mt_cli.container(a.guest))
        cases.append(("rx_guest", g2, 0))
        if a.big:                                  # stage 1 1.3.0: a MAIN OS over 1.2.x's 4 MiB, installed whole
            import emu_mt_big
            big = emu_mt_big.padded(a.guest, a.card.with_name(a.card.stem + "_guest_big.syx"))
            bad = emu_mt_big.big_errors(big)
            check(f"rx_big: the padded guest is over stage 1 1.2.x's 4 MiB image and inside this stage 1's bounds",
                  not bad, "; ".join(bad))
            cases.append(("rx_big", mt_slot.slot_v2(mt_cli.container(big)), 0))
        cases.append(("rx_ident", g2, 0x0C01))                       # desc_off 4 past it: not 'MTFW' (IDENT 1)
        cases.append(("rx_stage1", _as_stage1(g2), 0x0C08))          # line 0 (stage 1): never a slot's (IDENT 8)
    base = (DRV_BASE + CHECK_SLOT * PART + 1) * 512
    first = DRV_BASE + CHECK_SLOT * PART
    out["checks"] = {}
    for nm, sl, why in cases:
        desc = sl.desc_off() if nm in ("rx_guest", "rx_big", "rx_ident", "rx_stage1") else None
        if nm == "rx_ident" and desc is not None:
            desc += 4
        r = mt(BEGIN2, sl.begin2_args(CHECK_SLOT, nm.encode(), desc))
        if r.get("status") != 0:
            check(f"{nm}: BEGIN2 taken", False, f"{r.get('status')} {words(r, 1)}")
            continue
        ov = card.overlay
        for i, b in enumerate(sl.payload):             # the payload placed as the WRITEs would leave it
            ov[base + i] = b
        machine.write(sym["rx_next"], struct.pack(">I", len(sl.payload)))
        machine.flush()
        r = mt(END, budget=6_000_000_000, step=20_000_000)
        got = words(r, 2)
        hdr = card.data_for(18, first, 512)
        pk = mt(PICK, struct.pack(">I", CHECK_SLOT))
        out["checks"][nm] = {"status": r.get("status"), "words": got, "sectors": -(-len(sl.payload) // 512)}
        if why:
            check(f"{nm}: END refused (1), reason {why:#06x}, CRC {zlib.crc32(sl.payload):08x}; the header still "
                  "zeros, PICK refused", r.get("status") == 1 and got == [zlib.crc32(sl.payload), why]
                  and hdr == bytes(512) and pk.get("status") == 1, f"{r.get('status')} {[hex(x) for x in got]}")
        else:
            ok = r.get("status") == 0 and got == [zlib.crc32(sl.payload), 0] and hdr[:128] == sl.header()
            if nm == "rx_guest":                                     # its MTID: Wishes' own descriptor (number 3)
                from dnfw.multitone import identity as I
                d = I.parse(sl.payload[:sl.img_len], desc)
                body = d.identity.pack() + d.date.encode().ljust(12, b"\0")
                rec = b"MTID" + struct.pack(">HH", 1, 64) + body
                rec += struct.pack(">I", zlib.crc32(rec))
                p1 = mt(SLOT, struct.pack(">II", CHECK_SLOT, 1))
                out["checks"]["rx_guest_mtid"] = (p1.get("data") or b"")[:64].hex()
                check("rx_guest: the slot's MTID (SLOT part 1) = its descriptor's body and date (w0ts Wishes, number 3)",
                      desc is not None and d.identity.number == 3 and hdr[128:192] == rec
                      and p1.get("data") == rec + bytes(64), f"desc {desc} {(p1.get('data') or b'')[:64].hex()}")
            check(f"{nm}: END taken (0), reason 0, the v2 header written; PICK taken", ok and pk.get("status") == 0,
                  f"{r.get('status')} {[hex(x) for x in got]}")
            mt(PICK, struct.pack(">I", 0))
            f = mt(FORGET, struct.pack(">I", CHECK_SLOT))
            check(f"{nm}: FORGET: its header zeroed", f.get("status") == 0 and card.data_for(18, first, 512) == bytes(512))
    v1_pick(mt, card, first, check)


def v1_pick(mt, card, first: int, check) -> None:
    """stage 1 1.3.0 (the User, 2026-12-27: the window's container part 2 MiB - 64 KiB): a v1 header (an install made
    before protocol 4) whose container is over the v1 room is not a valid slot for the receiver: PICK refused (1), the
    root unchanged, as stage 1 refuses it at power-on; at the room exactly, PICK taken. The header alone is placed on
    the card (PICK reads only the header); then PICK 0 and FORGET"""
    from dnfw.multitone import guestfit
    room = guestfit.limits()["MT1_CONT_MAX"] - 512
    root_before = card.data_for(18, DRV_BASE, 512)
    for length, taken in ((room + 1, False), (2_135_334, False), (room, True)):
        body = struct.pack(">6I", 0x4D54534C, 1, 0x0112, length, 0, 0) + b"v1".ljust(32, b"\0") + bytes(4)
        hdr = body + struct.pack(">I", zlib.crc32(body))
        for i, b_ in enumerate(hdr.ljust(512, b"\0")):
            card.overlay[first * 512 + i] = b_
        pk = mt(PICK, struct.pack(">I", CHECK_SLOT))
        root = card.data_for(18, DRV_BASE, 512)
        if taken:
            check(f"v1 slot, container {length:,} B (the v1 room exactly): PICK taken (0)", pk.get("status") == 0,
                  f"{pk.get('status')}")
        else:
            check(f"v1 slot, container {length:,} B (over the v1 room {room:,} B): PICK refused (1), the root unchanged",
                  pk.get("status") == 1 and root == root_before, f"{pk.get('status')}")
    mt(PICK, struct.pack(">I", 0))
    f = mt(FORGET, struct.pack(">I", CHECK_SLOT))
    check("v1 slot: FORGET: its header zeroed", f.get("status") == 0 and card.data_for(18, first, 512) == bytes(512))


if __name__ == "__main__":
    os.environ.setdefault("DNFW_EMU_FLAGS", '{"weakptr": false}')
    raise SystemExit(main())
