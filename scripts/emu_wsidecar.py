"""Wishes and Multitone's services (csrc/mtdata/services.h, svstub.c, svstub.S; csrc/multitone/svneed.c;
csrc/sampler/ident.c) in the ColdFire emulator: what Wishes does at a SAVE that would write a sample sidecar, and
at USED IN, under each Multitone it can meet. Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1 DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_wsidecar.py STOCK.syx WISHES.syx --case alone|mt10|mt11|badcrc [--json OUT]

The machine is emu_wsguard.py's ui_machine on the Wishes build (the stock 1.12 UI snapshot, Wishes' edits and its
chunks, the +Drive played by Python at stock's block driver). What sits in Multitone's RAM is the case:

  alone   Wishes flashed as the OS: nothing at the kernel's head (MT_LOAD) nor at the services (MT_SV_AT)
  mt10    a stage 1 without services (Multitone 1.0.x, today's): the kernel's head, booted; nothing at MT_SV_AT
  mt11    a stage 1 with services (1.1): the head, booted, and the services chunk of src/dnfw/mods/multitone_code.json
          at MT_SV_AT, under a RAM-guard row (emulib/ramguard.py: the whole chunk constant, nothing may write it)
  badcrc  as mt11 with one byte of the services' code flipped (their CRC fails)

The steps: smp_id_poll once (the block set up); stock's slot write of the current project to slot 5 (its first
sector on the card), smp_sp_note(5), the project active in slot 5; smp_id_poll; a second note and poll (a second
SAVE); smp_uin_start(0) twice (USED IN, twice). lc_msg_local (our message box, csrc/livectl/msg.c) is recorded.

  alone   "SIDECAR:NO MULTITONE" once and "USED IN:NO MULTITONE" once; nothing written at the sidecar's place
  mt10    "SIDECAR NEEDS MT 1.1" once and "USED IN NEEDS MT 1.1" once; nothing written there; no service called
  mt11    no message; place 5 holds an MTSP sidecar (writer 3, Wishes) tied to the slot's first sector as written;
          the services' mt_ids_uin_start ran (USED IN); the RAM guard saw no write into the chunk
  badcrc  "MULTITONE DAMAGED" once (the SAVE; USED IN's own bit then says it again once); nothing written; no
          service called

2026-12-13 (the User: a Wishes flashed without Multitone keeps the sample record on SAVE and USED IN): a build with
its own copy of the engine (dnfw.waverider.cpage SV_OWN, MT_SV_OWN: no mt_sv_need in its symbols) expects, in EVERY
case: no message; place 5 written with an MTSP sidecar tied to the slot's first sector, valid by Multitone's reference
(conformance/mtkit/sidecar.py problems(), place 5); Wishes' own mt_ids_uin_start ran (USED IN); no service of the
chunk called (mt11, badcrc). And in mt11 the cross-check, the same DT2 standard compiled twice: Wishes' copy and stage
1's services (the chunk's own entries) on the same inputs give the same identities and the same state words (mono,
stereo with a loop, empty; fed in pieces), each equal to the reference (conformance/mtkit/sampleid.py), and the same
sidecar bytes (head_put, entry_put: a pid, two entries, a name past 20 characters).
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

MT_LOAD, MT_SV_AT = 0x47F00000, 0x47EF0000
MT_MAGIC_HEAD, MT_WHY_BOOTED = 0x4D544B54, 1
STATE = 0x47F0F000                      # a state for the faked head (inside MT_LOAD..MT_MARK, as the kernel's)
ACTIVE_PROJECT = 0x405CE899             # csrc/sampler/ident.c
PLACE0 = 0x4D8100                       # sidecar.h MT_SP_PLACE(0)
FN = 0x47A20000
CASES = ("alone", "mt10", "mt11", "badcrc")
# the services' entries 0..6 (csrc/mtdata/services.h MT_SV_L3 .. MT_SV_SP_ENTRY_PUT): the shared code the cross-check runs
SV_NAMES = ("mt_l3", "mt_sid_begin", "mt_sid_feed", "mt_sid_feed_le", "mt_sid_end", "mt_sp_head_put", "mt_sp_entry_put")
SV_NEEDED = ("mt_sid_begin", "mt_sid_feed_le", "mt_sid_end", "mt_sp_head_put", "mt_sp_entry_put")   # Wishes' SAVE's
MTKIT = HERE.parent / "third_party" / "multitone" / "conformance"
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def services(case: str) -> bytes:
    from dnfw.mods import multitone as M
    sv = bytearray(bytes.fromhex(M.SPEC["sv"]["code"]))
    if case == "badcrc":
        at = M.SPEC["sv"]["code_start"] - M.SPEC["sv"]["load"] + 16
        sv[at] ^= 0x01
    return bytes(sv)


def _identity(m, guest, tab: dict, st: int, pcm: int, case: tuple) -> tuple[int, bytes]:
    """one side's identity of CASE (channels, PCM bytes, loop start, end, type, piece) -> (hash, the state's words)"""
    ch, n, ls, le, lt, piece = case
    m.write(st, bytes(64))
    m.flush()
    guest(m, tab["mt_sid_begin"], st, ch, n, ls, le, lt)
    for off in range(0, n, piece):
        guest(m, tab["mt_sid_feed_le"], st, pcm + off, min(piece, n - off))
    return guest(m, tab["mt_sid_end"], st), m.read(st, 28)


def _sidecar(m, guest, tab: dict, sc: int, head: int, names: int) -> bytes:
    """one side's sidecar bytes: the head (a pid) and two entries (the second's name past 20 characters)"""
    m.write(sc, bytes(512))
    m.flush()
    guest(m, tab["mt_sp_head_put"], sc, head)
    guest(m, tab["mt_sp_entry_put"], sc, 0, 0x12345679, 3064, 0x21, 1, 3, names)
    guest(m, tab["mt_sp_entry_put"], sc, 1, 0x89ABCDEF, 4160, 0x01, 2, 0xFFFF, names + 32)
    return m.read(sc, 512)


def cross(m, guest, fn: dict, sv: bytes) -> dict:
    """Wishes' own copy (FN) against stage 1's services (the chunk SV at MT_SV_AT, its entries) on the same inputs, and
    the identities against Multitone's reference: the same DT2 standard, byte for byte"""
    import random
    sys.path.insert(0, str(MTKIT))
    from mtkit import sampleid
    stage1 = {name: struct.unpack_from(">I", sv, 24 + 8 * k)[0] for k, name in enumerate(SV_NAMES)}
    wishes = {name: fn[name] for name in SV_NAMES if name in fn}
    out: dict = {"wishes_has": sorted(wishes)}
    check("cross: Wishes links its own " + ", ".join(SV_NEEDED), all(x in wishes for x in SV_NEEDED), repr(sorted(wishes)))
    if not all(x in wishes for x in SV_NEEDED):
        return out
    rng = random.Random(20261213)
    st, pcm, sc, head = m.alloc(64), m.alloc(8192), m.alloc(512), m.alloc(256)
    cases = ((1, 3000, 0, 0, 0x7F, 998), (2, 4096, 100, 900, 0, 1024), (2, 8192, 0, 2047, 0, 4096), (1, 0, 0, 0, 0x7F, 1))
    out["identities"] = []
    for case in cases:
        data = bytes(rng.randrange(256) for _ in range(case[1]))
        m.write(pcm, data)
        hw, sw = _identity(m, guest, wishes, st, pcm, case)
        hs, ss = _identity(m, guest, stage1, st, pcm, case)
        ref = sampleid.identity(sampleid.pcm_be_from_le(data), case[0], case[2], case[3], case[4])[0]
        out["identities"].append({"case": case, "wishes": f"{hw:08x}", "stage1": f"{hs:08x}", "reference": f"{ref:08x}"})
        check(f"cross: identity {case[:5]}: Wishes' = stage 1's = the reference, the state words the same",
              hw == hs == ref and sw == ss, f"wishes {hw:08x} stage 1 {hs:08x} reference {ref:08x}; state "
              f"{'same' if sw == ss else 'differs'}")
    m.write(head + 64, bytes.fromhex("0102030405060708"))
    m.write(head, struct.pack(">8I", 0xC0FFEE11, 3, 0x05, 0x01020304, 7, 2, 5, head + 64))
    m.write(head + 128, b"KICK 01\0" + bytes(24) + b"A NAME LONGER THAN TWENTY CHARACTERS\0")
    bw = _sidecar(m, guest, wishes, sc, head, head + 128)
    bs = _sidecar(m, guest, stage1, sc, head, head + 128)
    out["sidecar_wishes"], out["sidecar_stage1"] = bw[:160].hex(), bs[:160].hex()
    check("cross: the sidecar's head and entries: Wishes' bytes = stage 1's", bw == bs and bw[:4] == b"MTSP",
          f"first difference at {next((i for i in range(512) if bw[i] != bs[i]), None)}")
    return out


def who_uses_what(m, guest, fn, disk, SP, slot5: int, res: dict) -> None:
    """2026-12-25 (csrc/sampler/usedin.c): a library sample, a project in slot 7 whose sidecar lists it, one in slot 9 without a
    sidecar; the UI loop's passes while the audio frames go by; then the link's 104 says who uses the sample"""
    from mtkit import sampleid as SID
    rq, rp, st = 0x46FFF000, 0x46FFF400, 0x46FFFC00             # (the mirror's last bytes: nothing of ours)
    pcm = bytes(range(200)) * 2

    def link(entry: str, cmd: int, payload: bytes) -> tuple[int, bytes]:
        q = struct.pack(">HB", 7, cmd) + payload
        m.write(rq, q)
        m.write(st, b"\0")
        m.flush()
        n = guest(m, fn[entry], *((cmd,) if entry == "smp_lib_rx" else ()), rq, len(q), rp, 0, st)
        return m.read(st, 1)[0], bytes(m.read(rp, n))
    a32 = zlib.adler32(pcm)
    sent = [link("smp_lib_rx", 18, struct.pack("<IBBI", 200, 1, 0, 0x3F800000) + b"KICK")[0],
            link("smp_lib_rx", 19, struct.pack("<I", 0) + pcm)[0], link("smp_lib_rx", 20, struct.pack("<I", a32))[0]]
    h, size = SID.identity(SID.pcm_be_from_le(pcm), 1)
    head = disk[slot5]
    for s, name in ((7, b"SEVEN"), (9, b"NINE")):
        disk[(s + 11) * 0x8000] = head[:8] + name.ljust(16, b"\0") + head[24:]
    side = SP.build(SP.Sidecar(place=7, tie=zlib.crc32(disk[(7 + 11) * 0x8000]), writer=3,
                               entries=(SP.Entry(h, size, SP.POOL, 1, 0, b"KICK"),)))
    side = side.ljust((len(side) + 511) // 512 * 512, b"\0")
    for k in range(0, len(side), 512):
        disk[PLACE0 + 64 * 7 + k // 512] = side[k:k + 512]
    before = link("smp_uin_rx", 104, bytes(3))
    frames = 1000
    for _ in range(150):
        frames += 60
        m.write(0x4058F8D4, struct.pack(">I", frames))
        m.flush()
        guest(m, fn["smp_id_poll"])
    code, r = link("smp_uin_rx", 104, bytes(3))
    bits = lambda b: [8 * i + j for i, x in enumerate(b) for j in range(8) if x >> j & 1]
    unknown = [s for s in range(128) if s not in bits(r[3:19])]
    res["used_in"] = {"sent": sent, "before": [before[0], before[1][:24].hex()], "status": code, "unknown": unknown, "rows": r[19:].hex()}
    check("104 USED IN: right after the sample came, it is not known (never 'not used')", sent == [0, 0, 0] and before[0] == 0
          and before[1][19:] == b"\x00\x80", json.dumps(res["used_in"]))
    check("104 USED IN: after the background sweep, the sample's projects: slot 7; slot 9 (no record) is not known, the other "
          "slots are", code == 0 and r[:3] == b"\0\xff\xff" and unknown == [9] and len(r) == 37
          and r[19:21] == b"\0\0" and bits(r[21:37]) == [7], json.dumps(res["used_in"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stock", type=pathlib.Path)
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--case", choices=CASES, required=True)
    ap.add_argument("--png-dir", type=pathlib.Path, default=pathlib.Path("out/wsidecar"))
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()

    sv = services(a.case) if a.case in ("mt11", "badcrc") else b""
    guard_rows = []
    if a.case == "mt11":                  # the RAM-guard row: the services whole, constant (no data, no BSS)
        from emulib import ramguard
        rows = (a.json.parent if a.json else a.png_dir) / f"wsidecar_rows_{a.case}.json"
        rows.parent.mkdir(parents=True, exist_ok=True)
        guard_rows = [{"name": "Multitone's services (test row)", "load": MT_SV_AT, "code": sv.hex(),
                       "const_end": MT_SV_AT + len(sv)}]
        ramguard.chunks_file(guard_rows, rows)
        ramguard.install_process(str(rows))

    import emu_wsguard as W
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    j = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    fn = j["c_text_symbols"]
    b = types.SimpleNamespace(stock3=W.load(W.read_image(a.stock)).container.find(3).unpack(),
                              sec3=W.load(W.read_image(a.build)).container.find(3).unpack(), sym=j["layout"],
                              member=None)
    m, _panel, disk, io = W.ui_machine(b, a.png_dir)
    uc = m.uc

    m.write(MT_SV_AT, bytes(0x10000))
    m.write(MT_LOAD, bytes(16))
    if a.case != "alone":                 # a Multitone kernel booted this firmware (guest.h mt_guest_booted)
        m.write(MT_LOAD, struct.pack(">4I", MT_MAGIC_HEAD, 0x12345678, STATE, 1))
        m.write(STATE, struct.pack(">I", MT_WHY_BOOTED))
    if sv:
        m.write(MT_SV_AT, sv)
    m.flush()

    said: list[str] = []

    def at_msg(u, ad, sz, us):
        sp = u.reg_read(K.UC_M68K_REG_A7)
        p = struct.unpack(">I", bytes(u.mem_read(sp + 4, 4)))[0]
        said.append(bytes(u.mem_read(p, 32)).split(b"\0")[0].decode("ascii", "replace"))
    uc.hook_add(UC_HOOK_CODE, at_msg, begin=fn["lc_msg_local"], end=fn["lc_msg_local"])
    own = "mt_sv_need" not in fn          # 2026-12-13: Wishes' own engine (cpage SV_OWN), no services needed
    own_uin = [0]
    if own and "mt_ids_uin_start" in fn:
        uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: own_uin.__setitem__(0, own_uin[0] + 1),
                    begin=fn["mt_ids_uin_start"], end=fn["mt_ids_uin_start"])
    called: dict[str, int] = {}
    if sv:                                # every service's entry, counted when it runs
        count = struct.unpack_from(">I", sv, 8)[0]
        for k in range(count):
            f = struct.unpack_from(">I", sv, 24 + 8 * k)[0]
            uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us, k=k: called.__setitem__(str(k), called.get(str(k), 0) + 1),
                        begin=f, end=f)

    W.guest(m, fn["smp_id_poll"])                                   # the block set up (the UI loop's first pass)
    project = W.guest(m, W.CURRENT_PROJECT)
    m.write(FN, bytes(16))
    m.flush()
    w0 = len(io["writes"])
    ok = W.guest(m, W.SLOT_WRITE, project, 5, FN)
    slot_writes = [w for w in io["writes"][w0:] if w[0] < PLACE0 or w[0] >= PLACE0 + 0x4000]
    first = min((w[0] for w in slot_writes), default=None)
    m.write(ACTIVE_PROJECT, bytes([5]))
    m.flush()
    w1 = len(io["writes"])
    for _ in range(2):                                             # two SAVEs
        W.guest(m, fn["smp_sp_note"], 5)
        for _ in range(3):
            W.guest(m, fn["smp_id_poll"])
    place = PLACE0 + 64 * 5
    ours = [hex(w[0]) for w in io["writes"][w1:]]
    got = disk.get(place, bytes(512))
    sidecar_said = list(said)
    for _ in range(2):                                             # USED IN, twice
        W.guest(m, fn["smp_uin_start"], 0)
    usedin_said = said[len(sidecar_said):]
    res = {"case": a.case, "slot_write": ok & 0xFF, "slot_first": hex(first) if first is not None else None,
           "said_save": sidecar_said, "said_usedin": usedin_said, "writes_after": ours, "place5": got[:16].hex(),
           "called": called, "faults": io["faults"]}

    check("stock's slot write of the project to slot 5 returned true", ok & 0xFF == 1, json.dumps(res))
    nothing = not any(int(x, 16) == place for x in ours) and got[:4] != b"MTSP"
    res["own"] = own
    if own:
        sys.path.insert(0, str(MTKIT))
        from mtkit import sidecar as SP
        tie = zlib.crc32(disk.get(first, bytes(512))) if first is not None else None
        whole = b"".join(disk.get(place + k, bytes(512)) for k in range(SP.sectors(SP.declared_length(got))))  \
            if got[:4] == b"MTSP" else got
        res["sidecar_problems"] = SP.problems(whole, place=5) if got[:4] == b"MTSP" else ["no MTSP"]
        check(f"{a.case} (own engine): no message at the SAVEs nor at USED IN", said == [], repr(said))
        check(f"{a.case} (own engine): place 5 written with an MTSP sidecar",
              any(int(x, 16) == place for x in ours) and got[:4] == b"MTSP", json.dumps(res))
        check(f"{a.case} (own engine): the sidecar is valid by Multitone's reference (mtkit sidecar.problems, place 5)",
              res["sidecar_problems"] == [], repr(res["sidecar_problems"]))
        check(f"{a.case} (own engine): tied to the slot's first sector as written (its CRC-32 in the head)",
              tie is not None and struct.pack(">I", tie) in got[:64], f"tie {tie and f'{tie:08x}'} head {got[:64].hex()}")
        check(f"{a.case} (own engine): USED IN ran Wishes' own mt_ids_uin_start", own_uin[0] >= 2, str(own_uin[0]))
        check(f"{a.case} (own engine): no service of the chunk called", not called, json.dumps(called))
        if a.case == "alone" and "smp_uin_rx" in fn:
            who_uses_what(m, W.guest, fn, disk, SP, first, res)
        if a.case == "mt11":
            res["cross"] = cross(m, W.guest, fn, sv)
    elif a.case == "alone":
        check("alone: one SAVE message, 'SIDECAR:NO MULTITONE', for two SAVEs", sidecar_said == ["SIDECAR:NO MULTITONE"],
              repr(sidecar_said))
        check("alone: one USED IN message, 'USED IN:NO MULTITONE', for two", usedin_said == ["USED IN:NO MULTITONE"],
              repr(usedin_said))
        check("alone: no sidecar written", nothing, json.dumps(ours))
    elif a.case == "mt10":
        check("mt10: one SAVE message, 'SIDECAR NEEDS MT 1.1', for two SAVEs", sidecar_said == ["SIDECAR NEEDS MT 1.1"],
              repr(sidecar_said))
        check("mt10: one USED IN message, 'USED IN NEEDS MT 1.1', for two", usedin_said == ["USED IN NEEDS MT 1.1"],
              repr(usedin_said))
        check("mt10: no sidecar written", nothing, json.dumps(ours))
    elif a.case == "badcrc":
        check("badcrc: one SAVE message, 'MULTITONE DAMAGED', for two SAVEs", sidecar_said == ["MULTITONE DAMAGED"],
              repr(sidecar_said))
        check("badcrc: one USED IN message, 'MULTITONE DAMAGED', for two", usedin_said == ["MULTITONE DAMAGED"],
              repr(usedin_said))
        check("badcrc: no sidecar written, no service called", nothing and not called, json.dumps(res))
    else:
        tie = zlib.crc32(disk.get(first, bytes(512))) if first is not None else None
        check("mt11: no message at the SAVEs nor at USED IN", said == [], repr(said))
        check("mt11: place 5 written with an MTSP sidecar", any(int(x, 16) == place for x in ours) and got[:4] == b"MTSP",
              json.dumps(res))
        res["sidecar_words"] = [f"{x:08x}" for x in struct.unpack_from(">8I", got, 0)]
        check("mt11: the sidecar is tied to the slot's first sector as written (its CRC-32 in the head)",
              tie is not None and struct.pack(">I", tie) in got[:64], f"tie {tie and f'{tie:08x}'} head {got[:64].hex()}")
        check("mt11: the services ran: mt_ids_poll (12), mt_sp_store (7), mt_ids_uin_start (14)",
              all(called.get(k) for k in ("12", "7", "14")), json.dumps(called))
    check("no fault reported", not io["faults"], json.dumps(io["faults"]))

    res["failures"] = failures
    if a.json:
        a.json.write_text(json.dumps(res, indent=1))
    print("WSIDECAR", "PASS" if not failures else f"FAIL {failures}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
