"""Multitone stage 1's sample sidecar (csrc/multitone/s1sp.c, s1sp.S, s1dbg.c; the Multitone repository's
spec/sample-sidecar.md 5.1, 6.1 and its emulator test plan) on stock 1.12's own slot write, in the ColdFire emulator.
Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1 DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_s1sidecar.py STOCK.syx STAGE1.syx --case member|stop|badsv [--json OUT]

The machine is emu_wsguard.py's ui_machine: the stock 1.12 UI snapshot with the build's MAIN OS edits and its chunks
(the kernel, the debug channel), the +Drive played by Python at stock's block driver, mt1_mem.member as mt1_late
leaves it (member: 1; stop: 0). mt1_member_late is called as mt1_hook calls it after mt1_late; stock's slot write
0x40040190(project, 5, an empty callback) is entered as its SAVE enters it. Stock's SysEx sender (0x401236d2) is
replaced by a recorder; s1dbg_rx (the debug channel's entry, as the kernel's mt1_rx_any calls it) gets 7D 03 messages.

  member  mt1_member_late points the slot write's exit at s1sp_tail (s1sp_state 1); the slot write returns true and
          writes, outside the slot, the slot's stamp then place 5's first sector: an empty sidecar (MTSP, layout 1,
          N 0, flags 0, writer 0, version 1.12, PID none, SAVES 1, place 5, its CRC) tied to the CRC-32 of the slot's
          first sector as written; SIDECAR (16): place 5 current with those 68 bytes, place 6 (no project) empty, a
          place with no MTSP none, the slot written again by stock alone (its first sector changed) stale, place 129
          status 1, a held receiver (mt1_state.why 0) status 4; INFO (1) still answered by the kernel's receiver
  badsv   (Multitone 1.1, 2026-12-10: the sidecar's code is in the services chunk, csrc/mtdata/services.h) member, one
          byte of the services' code flipped (their CRC fails): the slot write returns true and writes the stamp alone
          (no sidecar, s1sp_fails 1); SIDECAR 5 answers status 1 (not offered); INFO still the kernel's
  stop    a STOP boot (member 0): the exit stays the kernel's jump (s1sp_state 0) and the slot write writes nothing
          outside the slot (no stamp, no sidecar)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import types
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

SYSEX_SEND = 0x401236D2
TAIL_SITE = 0x40040282
PLACE0, STAMP0 = 0x4D8100, 0x4D8002
MSG, FN = 0x47A30000, 0x47A20000
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x03])
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def pack7(b: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(b), 7):
        part = b[i:i + 7]
        out.append(sum(0x40 >> k for k, x in enumerate(part) if x & 0x80))
        out += bytes(x & 0x7F for x in part)
    return bytes(out)


def unpack7(b: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(b), 8):
        top = b[i]
        out += bytes(x | (0x80 if top & (0x40 >> k) else 0) for k, x in enumerate(b[i + 1:i + 8]))
    return bytes(out)


def slot_sector(n: int) -> int:
    return (n + 11) * 0x8000


def empty_sidecar(tie: int, place: int) -> bytes:
    """spec/sample-sidecar.md 4, as stock 1.12 in stage 1 writes it (5.1)"""
    h = struct.pack(">4sHHIIHHI8sIHHB3xI16x", b"MTSP", 1, 64, 68, tie, 0, 0, 0x010C0000, bytes(8), 1, 0, 32, place, 0)
    return h + struct.pack(">I", zlib.crc32(h))


def main() -> int:
    import emu_wsguard as W
    from dnfw.mods import multitone as M
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    ap = argparse.ArgumentParser()
    ap.add_argument("stock", type=pathlib.Path)
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--case", choices=("member", "stop", "badsv"), required=True)
    ap.add_argument("--png-dir", type=pathlib.Path, default=pathlib.Path("out/s1sidecar"))
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()

    sym, dsym = M.SPEC["symbols"], M.SPEC["dbg"]["symbols"]
    b = types.SimpleNamespace(stock3=W.load(W.read_image(a.stock)).container.find(3).unpack(),
                              sec3=W.load(W.read_image(a.build)).container.find(3).unpack(), sym=sym, member="mt1_mem")
    m, _panel, disk, io = W.ui_machine(b, a.png_dir)
    uc = m.uc
    member = a.case in ("member", "badsv")
    if a.case == "badsv":                                              # the services' CRC fails (one code byte)
        sv = M.SPEC["sv"]
        at = sv["code_start"] + 16
        m.write(at, bytes([m.read(at, 1)[0] ^ 1]))
    m.write(sym["mt1_mem"], struct.pack(">I", 1 if member else 0))
    m.write(sym["mt1_state"], struct.pack(">I", 3))                    # mt1_state.why: the boot went on (PLAY)
    sent: list[bytes] = []

    def at_send(u, ad, sz, us):
        sp = u.reg_read(K.UC_M68K_REG_A7)
        buf, n = struct.unpack(">2I", bytes(u.mem_read(sp + 4, 8)))
        sent.append(bytes(u.mem_read(buf, n)))
    m.write(SYSEX_SEND, bytes.fromhex("70004e75"))                     # moveq #0,d0 ; rts: recorded, not sent
    uc.hook_add(UC_HOOK_CODE, at_send, begin=SYSEX_SEND, end=SYSEX_SEND)
    m.flush()

    def dlong(name: str) -> int:
        return m.long(dsym[name])

    kernel_jump = bytes.fromhex("4ef9") + struct.pack(">I", sym["mt112_slot_tail"])
    check("the build's slot write exit is the kernel's jump (the multitone mod)", m.read(TAIL_SITE, 6) == kernel_jump,
          m.read(TAIL_SITE, 6).hex())
    W.guest(m, sym["mt1_member_late"])
    m.flush()                                                          # (the unit: s1sp_boot's CACR write)
    site = m.read(TAIL_SITE, 6)
    res: dict = {"case": a.case, "site": site.hex(), "s1sp_state": dlong("s1sp_state")}

    project = W.guest(m, W.CURRENT_PROJECT)
    m.write(FN, bytes(16))
    m.flush()
    first = slot_sector(5)
    w0 = len(io["writes"])
    ok = W.guest(m, W.SLOT_WRITE, project, 5, FN)
    ours = [w[0] for w in io["writes"][w0:] if not (first <= w[0] < first + 0x8000)]
    res.update(ok=ok & 0xFF, ours=[hex(x) for x in ours], writes=dlong("s1sp_writes"), fails=dlong("s1sp_fails"))

    if a.case == "badsv":
        check("badsv: the exit points at s1sp_tail (s1sp_state 1)",
              site == bytes.fromhex("4ef9") + struct.pack(">I", dsym["s1sp_tail"]) and dlong("s1sp_state") == 1,
              json.dumps(res))
        check("badsv: the slot write returns true; outside the slot the stamp alone, no sidecar (s1sp_fails 1)",
              ok & 0xFF == 1 and ours == [STAMP0 + 5] and dlong("s1sp_writes") == 0 and dlong("s1sp_fails") == 1
              and not io["faults"], json.dumps(res))
        msg = HDR + pack7(bytes([1, 2, 16, 5, 0, 0])) + b"\xf7"
        m.write(MSG, msg)
        m.flush()
        n0 = len(sent)
        W.guest(m, dsym["s1dbg_rx"], MSG, len(msg), 2)
        r = unpack7(sent[-1][6:-1]) if len(sent) == n0 + 1 else None
        check("badsv: SIDECAR 5 answers status 1 (not offered)", r is not None and r[2] & 0x7F == 16 and r[3] == 1,
              r and r.hex())
    elif not member:
        check("STOP: the exit stays the kernel's jump, s1sp_state 0", site == kernel_jump and dlong("s1sp_state") == 0,
              json.dumps(res))
        check("STOP: the slot write returns true and writes nothing outside the slot (no stamp, no sidecar)",
              ok & 0xFF == 1 and ours == [] and dlong("s1sp_writes") == 0 and not io["faults"], json.dumps(res))
    else:
        tail = dsym["s1sp_tail"]
        check("member: the exit points at s1sp_tail (s1sp_state 1)",
              site == bytes.fromhex("4ef9") + struct.pack(">I", tail) and dlong("s1sp_state") == 1, json.dumps(res))
        tie = zlib.crc32(disk.get(first, bytes(512)))
        want = empty_sidecar(tie, 5)
        got = disk.get(PLACE0 + 64 * 5, b"")
        check("member: the slot write returns true; outside the slot, the stamp then place 5's first sector",
              ok & 0xFF == 1 and ours == [STAMP0 + 5, PLACE0 + 64 * 5] and not io["faults"], json.dumps(res))
        check("member: place 5 holds the empty sidecar (N 0, flags 0, writer 0, version 1.12, PID none, SAVES 1), "
              "tied to the slot's first sector as written, zeros after it",
              got[:68] == want and got[68:] == bytes(444) and dlong("s1sp_writes") == 1, got[:68].hex())

        def ask(cmd: int, args: bytes, seq: int = 0x0102):
            msg = HDR + pack7(bytes([seq >> 8, seq & 0xFF, cmd]) + args) + b"\xf7"
            m.write(MSG, msg)
            m.flush()
            n0 = len(sent)
            took = W.guest(m, dsym["s1dbg_rx"], MSG, len(msg), 2)
            if len(sent) != n0 + 1 or sent[-1][:6] != HDR:
                return took, None
            r = unpack7(sent[-1][6:-1])
            return took, (r[2] & 0x7F, r[3], r[4:])

        took, r = ask(16, bytes([5, 0, 0]))
        check("SIDECAR 5: current, L 68, the sidecar's bytes; the debug chunk answered it (s1sp_cmds)",
              took == 1 and r is not None and r[0] == 16 and r[1] == 0 and r[2][:5] == bytes([0]) + struct.pack(">I", 68)
              and r[2][5:] == want and dlong("s1sp_cmds") == 1, repr(r))
        took, r = ask(16, bytes([6, 0, 0]))
        check("SIDECAR 6 (no project in slot 6): empty (3), L 0", r is not None and r[1] == 0 and r[2] == bytes([3, 0, 0, 0, 0]), repr(r))
        disk[slot_sector(7)] = disk[first]
        took, r = ask(16, bytes([7, 0, 0]))
        check("SIDECAR 7 (a project, no MTSP): none (1)", r is not None and r[1] == 0 and r[2] == bytes([1, 0, 0, 0, 0]),
              repr(r))
        disk[first] = disk[first][:511] + bytes([disk[first][511] ^ 1])    # (stock wrote the slot alone)
        took, r = ask(16, bytes([5, 0, 0]))
        check("SIDECAR 5 after its slot changed alone: stale (2), its bytes still served",
              r is not None and r[1] == 0 and r[2][0] == 2 and r[2][5:] == want, repr(r))
        took, r = ask(16, bytes([129, 0, 0]))
        check("SIDECAR 129: status 1", r is not None and r[1] == 1 and r[2] == b"", repr(r))
        m.write(sym["mt1_state"], struct.pack(">I", 0))
        took, r = ask(16, bytes([5, 0, 0]))
        check("SIDECAR while the receiver is held (mt1_state.why 0): status 4", r is not None and r[1] == 4, repr(r))
        m.write(sym["mt1_state"], struct.pack(">I", 3))
        took, r = ask(1, b"")
        caps = struct.unpack_from(">I", r[2], 48)[0] if r and len(r[2]) >= 52 else None
        check("INFO (1) goes on to the kernel's receiver: answered, its capabilities 31 (the kernel unchanged)",
              r is not None and r[0] == 1 and r[1] == 0 and caps == 31, f"{r and (r[0], r[1], len(r[2]))} caps {caps}")
        res["s1sp_cmds"] = dlong("s1sp_cmds")

    res["failures"] = failures
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
    print("S1SIDECAR", "PASS" if not failures else f"FAIL {failures}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
