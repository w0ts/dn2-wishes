"""2.0 lamps, stage 2 M2: the ColdFire's half on the emulator (scripts/emu_waverider_menu.py's link16 `lamps` scenario; the
gate's `link16` step). csrc/sampler/lamps.c is held to dnfw.waverider.lamp, the reference, against a Python +Drive:

- power-on with no library: the DSP gets an empty library after the tables (its loader then says ST 5, nothing to do);
- lamps go into the library through the link like a sample (BEGIN with the lamp format, WRITE, END), and stay out of
  every sample list (the count, LIST); a sample sent beside them is listed as before;
- power-on: the library the DSP receives after the tables, word for word, is lamp.library()'s of the lamp files in
  the library's index order, with this build's base key (the tables' checksum, READY's word); LAMPS STATUS gives each
  lamp's state, genies, genies in, refused mask and order as lamp.library() does. The lamps: TRX-SD's own unit (in), a
  lamp whose first genie takes TRX-SD's machine again (refused) and whose second is new (in), one with a body byte
  changed (CRC), one for another base, one that needs a lib, one linked at TRX-SD's place (item 4: placed first-fit
  elsewhere and moved there, in), junk, and (the
  gate's hostile lamps, plugins.md 9) one cut short, one whose unit lies past the pool, and one with TRX-SD's lamp's
  id (refused: one id, one lamp in; 2.0.1: it goes in under an id of its own and its first sector is then made the one
  an older firmware left, TRX-SD's id and its header's CRC, as END now replaces a lamp of the same id);
- LAMP ORDER (85) puts the second lamp first, in the index (one sector written); at the next power-on its genie wins
  the machine and TRX-SD's lamp loses it;
- DELETE of that lamp, and the next power-on is the first one's again;
- the tables' own words (the base) are the same at every power-on, and READY's sum is the base's.
- tools/dn2lamps.py itself, through the sample link's own client (tools/dn2samples.py Link) on this link: DELETE of every
  lamp left, install of TRX-SD's lamp from a file, LAMP ORDER, its status; the power-ons hold it to lamp.py as above.
- (2.0 stage 3 item 4) every unit placed first-fit and its own addresses moved (TRX-SD's 10 code relocations, its 4
  patched JUMPs): the library word for word lamp.py's; a lamp whose unit entry is version 1 (item 3's, no relocations)
  and one with a relocation past its code: that unit refused, the lamp PART;
- (2.0 stage 3 item 3) kind 2, an insert genie's description: a lamp with RECT's (in, smp_lamps_desc as lamp.py takes it),
  one whose description is of a type that is no genie (that entry refused, the lamp PART), one with a second RECT
  description (refused: one description a type);
- (2.0 stage 3 item 7) class 2, a machine genie's description: TRX-SD's on 58 (in: csrc/msel/mgenie.c fills its place in the
  page tables and MACHINE SEL's row, name, icon and lamp, and puts 58 in the list stock reads after MD's), one on 50
  (no genie type: refused, the lamp PART); (2.0 stage 4) with no wishes lamp, our seven engines leave that list;
- (2026-12-18, wide machine types) class 4: the test lamp of two wide machines, its units in the library for the runtime slots
  64 and 65 (word for word lamp.py's), LAMPS STATUS op 4 naming them, their rows last in MACHINE SEL;
- (2026-12-12, the gate's hostile lamps) a +Drive read that fails (the driver's -1 for every read of TRX-SD's lamp):
  that lamp LS_READ, nothing of it taken and its id not held, every other lamp as lamp.py makes of the rest (the
  same-id lamp and the one over TRX-SD's place in now);
- (issue 10) a lamp's second read, as the library is sent, refused once: read again, the library word for word lamp.py's; the
  box LAMPS NOT LOADED when the DSP refused the library (reread, dead_box);
- (2026-12-19) every lamp of ours at once (all_lamps): the seven lamps all in, word for word lamp.py's; then one lamp too
  many, read last and read first: exactly what has no room is refused, the others stay in, a refused genie's description
  too (it is in no list), and the box's text names it (NO ROOM: NAME).
- (2.0.1, the User's choice: the newest lamp of an id replaces the older; lib.c w_lamp_replace) every lamp deleted, then
  REPOLD, OTHER2 and REPNEW (REPOLD's id) sent: REPNEW's END deletes REPOLD exactly as DELETE (22) does (its 64 bytes
  of the index sector zeroed, every other entry there as it was, one more index write), REPNEW and OTHER2 untouched;
  at the next power-on one lamp of that id, REPNEW, in, the library and the states lamp.py's of OTHER2 and REPNEW;
  (2.1, the User 2026-12-25) REPABI, an ABI lamp of REPOLD's id for another lamp ABI (2.0.0's 1.0 lamp beside 2.1's), sent
  first, stays: only the same id AND the same lamp ABI word is replaced; at power-on it is skipped quietly (LS_OTHER);
- (ABI 1.0, 2026-12-22) ABI lamps (scripts/emu_lamps_abi.py): TRX-SD's unit as an ABI lamp in, word for word lamp.py's;
  (2.1) an older minor, a later one, another major skipped (LS_OTHER); an import past the list, of the other kind, on another import's field, a site
  past its table, a version 2 unit in an ABI lamp: that unit refused; keyed lamps (format 1, and 2 with the key) in.
- (lamp ABI 1.2) ColdFire parts (kind 3, scripts/emu_lamps_abi.py cf_run): the test module (csrc/cfmods/probe.c) in, its
  hook answering as probe.c on STATUS op 5; another build's, a hook taken, a relocation past it, a bad CRC: the lamp whole
  refused (LS_CF, a DSP unit beside it not in); none: the hook the stub.
(The DSP's side is scripts/sharc_loader_step.py's.)
"""

from __future__ import annotations

import json
import pathlib
import random
import struct


def adler(b: bytes, s: int = 1) -> int:
    a_, b_ = s & 0xFFFF, s >> 16
    for x in b:
        a_ = (a_ + x) % 65521
        b_ = (b_ + a_) % 65521
    return b_ << 16 | a_


class EmuPort:
    """tools/dn2samples.py Link's port (winmidi.Port's send / receive) on the emulator: a message into smp_rx, the
    replies stock's SysEx sender was handed"""

    def __init__(self, cx: dict, replies: list[bytes]):
        self.cx, self.replies = cx, replies

    def send(self, data: bytes) -> None:
        self.replies.clear()
        self.cx["machine"].write(self.cx["scratch"], bytes(data))
        self.cx["call"]("smp_rx", self.cx["scratch"], len(data), 2)

    def receive(self, seconds: float = 1.0, until=None) -> list[bytes]:
        """the replies smp_rx gave (it answers inside the call); UNTIL sees them as winmidi's port shows it each batch"""
        msgs = list(self.replies)
        if until is not None:
            until(msgs)
        return msgs


def tool_round(cx: dict, sx, power_on, same, files, ks, k_kick, out: dict) -> dict:
    """5. tools/dn2lamps.py itself, through the sample link's own client (dn2samples.Link) on the emulator's link:
    DELETE every lamp left, install TRX-SD's lamp from a file, LAMP ORDER, then a power-on: the library and the state
    as lamp.py's, and the tool's status says it is in"""
    import contextlib
    import io
    import tempfile
    import dn2lamps
    from dn2samples import Link
    replies: list[bytes] = []
    hs = cx["uc"].hook_add(cx["UC_HOOK_CODE"], lambda uc_, a_, s_, u_: replies.append(_sent(cx, uc_)),
                           begin=cx["sender"], end=cx["sender"])
    checks: dict[str, bool] = {}
    try:
        link = Link(EmuPort(cx, replies))
        left = [k for j, k in enumerate(ks) if j != 1]                  # (DUPE went in 4.)
        text = io.StringIO()
        trx = files[0][1]
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(text):
            path = pathlib.Path(d) / "trxsd.lamp"
            path.write_bytes(trx)
            dn2lamps.run_command(link, "delete", [str(k) for k in left])
            dn2lamps.run_command(link, "install", [str(path)], 512)
        _s, info = sx(16)
        checks["the tool: DELETE, then install from a file (512-byte writes), the sample untouched"] = (
            len(info) >= 12 and struct.unpack_from("<I", info, 8)[0] == 1)
        po = power_on("tool")
        k_new = po["status"][0]["k"] if po["status"] else None
        with contextlib.redirect_stdout(text):
            if k_new is not None:
                dn2lamps.run_command(link, "order", [str(k_new), "3"])
        checks["the tool: its lamp in at the power-on, as lamp.py's"] = same(po, [(trx, 0)], "power-on, the tool's lamp")
        po = power_on("tool order")
        checks["the tool: LAMP ORDER kept at the next power-on"] = (
            same(po, [(trx, 3)], "power-on, the tool's order") and k_new != k_kick)
        with contextlib.redirect_stdout(text):
            dn2lamps.run_command(link, "status", [])
        out["tool_text"] = text.getvalue().splitlines()[-4:]
        checks["the tool: its status reads the lamp accepted"] = "accepted: 1 of 1 genies in" in text.getvalue()
    finally:
        cx["uc"].hook_del(hs)
    return checks


OUR_LAMPS = ("wishes", "md", "dn2mk2", "ins", "wish-fx", "rift", "rift2")     # RIFT's second one last: read last


FILL_GENIE = 218                                 # FILLER's genie word is 217; FILL01.. 218..


def our_lamps() -> list[tuple[str, bytes]]:
    """every lamp of ours, packed for this base (tools/dn2lamps.py)"""
    import dn2lamps as T
    packed = {"wishes": T.pack_wishes, "md": T.pack_md, "dn2mk2": lambda: T.pack_wishes((), "dn2mk2"), "ins": T.pack_ins,
              "wish-fx": T.pack_fx, "rift": T.pack_rift, "rift2": lambda: T.pack_rift("rift2")}
    return [(n, packed[n]()) for n in OUR_LAMPS]


def all_lamps(cx: dict, sx, send, power_on, same, filler, room: int, out: dict, L) -> dict[str, bool]:
    """6. every lamp of ours installed, then one too many. FILLER(name, genie, n): a lamp of one genie of N code words. The
    library of the seven must fit its room (else the first check fails here, before a DN2 says NO ROOM). (2026-12-20: the
    store of its own, 2 MB, is more than one lamp's file can fill: FILL01.. fill it up to less than a lamp, accepted,
    then FILLER is the one too many)"""
    def noroom() -> str:
        cx["machine"].write(cx["scratch"], bytes(32))
        cx["call"]("smp_lamps_noroom", cx["scratch"])
        return bytes(cx["machine"].read(cx["scratch"], 24)).split(b"\0")[0].decode("ascii", "replace") if cx["d0"]() else ""

    def out_by_room(st: list[dict]) -> dict[str, list[str]]:
        return {c["name"]: [g["name"] for s3, r3 in c["op3"] if s3 == 0 for g in L.parse_genies_reply(r3)[2]
                            if g["state"] == L.GS_OUT and g["why"] == L.W_ROOM] for c in st}
    checks: dict[str, bool] = {}
    for c in power_on("before ours")["status"]:
        sx(22, struct.pack("<H", c["k"]))
    ours = our_lamps()
    ks = [send(n.upper(), L.FMT, len(f), 0, f) for n, f in ours]
    po = power_on("ours")
    ok = same(po, [(f, 0) for _n, f in ours], "power-on, our seven lamps")
    st = out["power-on, our seven lamps"]["states"]
    out["ours"] = {"bytes": po["lib_bytes"], "room": room, "units": po["units"], "left": room - po["lib_bytes"]}
    checks["all seven lamps of ours at once: every genie in, the library lamp.py's, no NO ROOM"] = (
        ok and None not in ks and len(st) == len(ours) and all(s[1] == L.STATE_TEXT[L.LS_OK] for s in st) and noroom() == "")
    from dnfw.waverider import loader as LD
    fill_words = (L.FILE_MAX - 4096) // 4                # a lamp file's worth of code (its header and entry on top)
    n_fill = (room - po["lib_bytes"]) // (4 * (fill_words + LD.UNIT_HDR) + LD.PAD_ALIGN)
    fills = [filler(f"FILL{j + 1:02d}", FILL_GENIE + j, fill_words) for j in range(n_fill)]
    ks_fill = [send(f"FILL{j + 1:02d}", L.FMT, len(f), 0, f) for j, f in enumerate(fills)]
    po = power_on("filled")
    ok = same(po, [*((f, 0) for _n, f in ours), *((f, 0) for f in fills)], "power-on, the store filled")
    st = out["power-on, the store filled"]["states"]
    out["filled"] = {"fills": n_fill, "words": fill_words, "bytes": po["lib_bytes"], "left": room - po["lib_bytes"]}
    checks["the store filled up to less than a lamp: our seven and FILL01.. in, no NO ROOM"] = (
        ok and n_fill > 0 and None not in ks_fill and all(s[1] == L.STATE_TEXT[L.LS_OK] for s in st) and noroom() == "")
    words = (room - po["lib_bytes"]) // 4 + 64           # (its header and its zero words come on top)
    big = filler("FILLER", FILL_GENIE - 1, words)
    k_big = send("FILLER", L.FMT, len(big), 0, big)
    po = power_on("one too many")
    ok = same(po, [*((f, 0) for _n, f in ours), *((f, 0) for f in fills), (big, 0)], "power-on, one lamp too many, read last")
    st = out["power-on, one lamp too many, read last"]["states"]
    out["too_many_last"] = {"words": words, "text": noroom(), "out": out_by_room(po["status"])}
    checks["one lamp too many, read last: it is refused, our seven are in, the box names it"] = (
        ok and k_big is not None
        and [s[1] for s in st] == [L.STATE_TEXT[L.LS_OK]] * (len(ours) + n_fill) + [L.STATE_TEXT[L.LS_PART]]
        and out["too_many_last"]["text"] == "NO ROOM: FILLER")
    checks.update(box_and_profiler(cx, sx, out))
    checks.update(dead_box(cx, out))
    for k in ks:                                         # the seven after it: the library's end goes to RIFT's second lamp
        sx(85, struct.pack("<HI", k, 1))
    po = power_on("one too many, first")
    ok = same(po, [*((f, 1) for _n, f in ours), *((f, 0) for f in fills), (big, 0)], "power-on, one lamp too many, read first")
    st = out["power-on, one lamp too many, read first"]["states"]
    refused = {n: g for n, g in out_by_room(po["status"]).items() if g}
    out["too_many_first"] = {"text": noroom(), "out": refused, "wide": cx["long"]("smp_wide_n")}
    names = [g for gs in refused.values() for g in gs]
    wide = [g for c in po["status"] for s3, r3 in c["op3"] for g in L.parse_genies_reply(r3)[2] if g["kind"] == 4]
    checks["... read first: it is in, only what has no room is refused (names said), no list keeps a refused machine"] = (
        ok and len(refused) == 1 and all(len(x) > 0 for x in names)
        and st[-1][1] == L.STATE_TEXT[L.LS_OK] and [s[1] for s in st].count(L.STATE_TEXT[L.LS_PART]) == 1
        and cx["long"]("smp_wide_n") == sum(g["state"] == L.GS_IN for g in wide)
        and out["too_many_first"]["text"].startswith("NO ROOM: " + names[0]))
    for k in ks_fill:                                    # FILL01.. out again: the +Drive as the scenarios after this one knew it
        sx(22, struct.pack("<H", k))                     # (our seven and FILLER; lou's power-on waits 6,000 periods)
    return checks


LIB_INDEX, PER_SECTOR = 0x700001, 8              # lib.c LIB_INDEX (LIB_SECTOR + 1), 512 / LIB_ENTRY (entries below 2,048)


def replace_lamp(cx: dict, sx, send, power_on, same, lamp, rec, free: int, out: dict, L) -> dict[str, bool]:
    """(2.0.1) the newest lamp of an id replaces the older at its END (the docstring's 2.0.1 item); (2.1) one of its id for
    another lamp ABI stays"""
    import emu_lamps_abi
    disk, checks = cx["disk"], {}
    for c in power_on("before replace")["status"]:
        sx(22, struct.pack("<H", c["k"]))
    abi_other = emu_lamps_abi.other_abi_lamp("REPLACE", "REPABI")
    k_abi = send("REPABI", L.FMT, len(abi_other), 0, abi_other)
    old = lamp("REPOLD", rec(232, free + 0x220, [1, 2]), lid="REPLACE")
    other = lamp("OTHER2", rec(233, free + 0x240, [3]), lid="OTHER2")
    new = lamp("REPNEW", rec(234, free + 0x260, [4, 5, 6]), lid="REPLACE")
    k_old, k_other = send("REPOLD", L.FMT, len(old), 0, old), send("OTHER2", L.FMT, len(other), 0, other)
    sector = (LIB_INDEX + k_old // PER_SECTOR) if k_old is not None else None
    before = disk.get(sector, bytes(512)) if sector is not None else b""
    w0 = cx["io"]["writes"]
    k_new = send("REPNEW", L.FMT, len(new), 0, new)
    writes = cx["io"]["writes"] - w0
    after = disk.get(sector, bytes(512)) if sector is not None else b""
    data_writes = -(-len(new) // 0x10000)           # (lib.c w_flush: one write a 64 KB stage)
    slots = range(PER_SECTOR)
    o = 64 * (k_old % PER_SECTOR) if k_old is not None else 0
    ok_sector = (k_old is not None and k_new is not None and after[o:o + 64] == bytes(64) and before[o:o + 64] != bytes(64)
                 and all(after[64 * j:64 * j + 64] == before[64 * j:64 * j + 64] for j in slots
                         if 64 * j != o and not (sector == LIB_INDEX + k_new // PER_SECTOR and j == k_new % PER_SECTOR)))
    out["replace"] = {"k": [k_old, k_other, k_new], "sector": sector, "writes": writes, "data_writes": data_writes}
    out["replace"]["k_abi"] = k_abi
    checks["(2.0.1) REPNEW's END deletes REPOLD (its id) as DELETE does: its 64 bytes of the index sector zeroed, every "
           "other entry there as it was (2.1: REPABI's, its id for another lamp ABI, too), one index write more than a "
           "lamp's END"] = (ok_sector and k_other is not None and k_abi is not None and writes == data_writes + 2)
    po = power_on("replace")
    ok = same(po, [(abi_other, 0), (other, 0), (new, 0)], "power-on, the newer lamp of an id")
    st = out["power-on, the newer lamp of an id"]["states"]
    checks["(2.0.1) at the next power-on one lamp of that id, REPNEW, in; OTHER2 in; (2.1) REPABI kept and skipped "
           "quietly (for another Wishes version); the library lamp.py's"] = (
        ok and [(x[0], x[1]) for x in st] == [("REPABI", L.STATE_TEXT[L.LS_OTHER]), ("OTHER2", L.STATE_TEXT[L.LS_OK]),
                                              ("REPNEW", L.STATE_TEXT[L.LS_OK])])
    for c in po["status"]:
        sx(22, struct.pack("<H", c["k"]))
    return checks


def box_and_profiler(cx: dict, sx, out: dict) -> dict[str, bool]:
    """after a power-on that left FILLER without room: the box the UI pass shows, and PROFILE START while the library (in the
    profiler's ring) is not sent yet (smp_tables 1), then after (2)"""
    m, uc, K, syms, call = cx["machine"], cx["uc"], cx["K"], cx["syms"], cx["call"]
    shown: list[tuple[str, int]] = []

    def at_msg(uc_, address, size, user):
        text, dur = struct.unpack(">2I", bytes(uc.mem_read(uc.reg_read(K.UC_M68K_REG_A7) + 4, 8)))
        shown.append((bytes(uc.mem_read(text, 24)).split(b"\0")[0].decode("ascii", "replace"), dur))

    def put(name: str, v: int) -> None:
        m.write(syms[name], struct.pack(">I", v))
    was = {n: cx["long"](n) for n in ("smp_tables", "lou_st")}
    hook = uc.hook_add(cx["UC_HOOK_CODE"], at_msg, begin=syms["lc_msg_local"], end=syms["lc_msg_local"])
    steps = []
    for tables, dialog in ((1, 0), (2, 1), (2, 0), (2, 0)):  # not sent yet; a stock dialog is up; its turn; once only
        put("smp_tables", tables)
        put("lou_st", 5)                                     # (the DSP's loader serves)
        call("lou_poll", dialog)
        steps.append(list(shown))
    uc.hook_del(hook)
    put("smp_tables", 1)                                 # (START without its arguments: the profiler refuses it, no timer starts)
    busy = sx(43, b"\x01")[0]
    put("smp_tables", 2)
    after = sx(43, b"\x01")[0]
    stopped = sx(43, b"\x02")[0]
    for n, v in was.items():
        put(n, v)
    out["box"] = {"steps": steps, "start_before": busy, "start_after": after, "stop": stopped}
    box = [("NO ROOM: FILLER", 50)]
    return {"the box says NO ROOM: FILLER once, not before the DSP serves, not under a dialog": steps == [[], [], box, box],
            "PROFILE START: busy (5) until the library is sent, then the profiler answers it (2: no arguments), STOP too":
                (busy, after, stopped) == (5, 2, 0)}


def _sent(cx: dict, uc) -> bytes:
    sp = uc.reg_read(cx["K"].UC_M68K_REG_A7)
    b, n, _ab, _port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
    return bytes(uc.mem_read(b, n))


BLK_READ = 0x4012C87A                   # stock's block read (the harness answers it at its entry; its rts at + 2)


def read_fail(cx: dict, power_on, same, idx: list[tuple[bytes, int]], out: dict, L) -> dict[str, bool]:
    """a power-on where every read of the first lamp file (idx[0], TRX-SD's) fails: its first sector is the first one
    a normal power-on reads into the lamp buffer at that lamp's turn (found here by matching the bytes read)"""
    uc, K, SM, disk = cx["uc"], cx["K"], cx["SM"], cx["disk"]
    buf = SM.TABLE_LOAD + SM.TABLE_RAM_MAX - 32 * 160 - L.FILE_MAX       # lamps.c LAMP_BUF (LAMP_STAT - LAMP_FILE_MAX)
    head = idx[0][0][:512]
    first = [s for s, d in disk.items() if d == head]
    state = {"fail": False, "refused": 0}

    def at_read(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        sec, n, b = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        state["fail"] = b == buf and len(first) == 1 and sec <= first[0] < sec + n // 512

    def at_rts(uc_, address, size, user):
        if state.pop("fail", False):
            uc.reg_write(K.UC_M68K_REG_D0, 0xFFFFFFFF)
            state["refused"] += 1
    h1 = uc.hook_add(cx["UC_HOOK_CODE"], at_read, begin=BLK_READ, end=BLK_READ)
    h2 = uc.hook_add(cx["UC_HOOK_CODE"], at_rts, begin=BLK_READ + 2, end=BLK_READ + 2)
    cx["machine"].flush()                       # (a hook added to code already translated runs only once it is dropped)
    try:
        ok = same(power_on("readfail"), idx, "power-on, TRX-SD's reads refused", frozenset({0}))
    finally:
        uc.hook_del(h1)
        uc.hook_del(h2)
        cx["machine"].flush()
    st = out["power-on, TRX-SD's reads refused"]["states"]
    out["readfail"] = {"sector": first, "refused": state["refused"]}
    return {"a +Drive read refused: that lamp LS_READ, the library and the other states lamp.py's": ok and len(first) == 1
            and state["refused"] >= 1 and bool(st) and st[0][1] == L.STATE_TEXT[L.LS_READ],
            "... and its id free again: the same-id lamp in": any(s[0] == "SAMEID" and s[1] in (
                L.STATE_TEXT[L.LS_OK], L.STATE_TEXT[L.LS_PART]) for s in st)}


def reread(cx: dict, power_on, same, idx: list[tuple[bytes, int]], out: dict) -> dict[str, bool]:
    """(issue 10) the library's body is read from the files a second time as it is sent (lamps.c cache_lamp): the first read
    into its ring refused once: read again, the library word for word lamp.py's; without the retry its bytes were zeros
    and the DSP refused every lamp"""
    uc, K, m = cx["uc"], cx["K"], cx["machine"]
    from dnfw.sampler import machines as SM
    from dnfw.waverider import lamp as L
    lamp_buf = SM.TABLE_LOAD + SM.TABLE_RAM_MAX - 32 * 160 - L.FILE_MAX
    heads = {s for s, d in cx["disk"].items() if d == idx[0][0][:512]}
    state = {"left": 1, "fail": False, "refused": 0}

    def at_read(uc_, address, size, user):
        sec, n, b = struct.unpack(">3I", bytes(uc.mem_read(uc.reg_read(K.UC_M68K_REG_A7) + 4, 12)))
        state["fail"] = state["left"] > 0 and b != lamp_buf and n >= 512 and any(sec <= s < sec + n // 512 for s in heads)

    def at_rts(uc_, address, size, user):
        if state["fail"]:
            state.update(fail=False, left=0, refused=state["refused"] + 1)
            uc.reg_write(K.UC_M68K_REG_D0, 0xFFFFFFFF)
    before = cx["long"]("smp_lamps_reread")
    bad = cx["long"]("smp_lamps_lib_bad")
    hooks = [uc.hook_add(cx["UC_HOOK_CODE"], f, begin=a, end=a) for f, a in ((at_read, BLK_READ), (at_rts, BLK_READ + 2))]
    m.flush()
    try:
        ok = same(power_on("reread"), idx, "power-on, a lamp's second read refused once")
    finally:
        for h in hooks:
            uc.hook_del(h)
        m.flush()
    again, zeros = cx["long"]("smp_lamps_reread"), cx["long"]("smp_lamps_lib_bad")
    out["reread"] = {"refused": state["refused"], "again": [before, again], "bad": [bad, zeros]}
    return {"(issue 10) a lamp's second read refused once: read again, the library lamp.py's word for word, no zeros sent":
            ok and state["refused"] == 1 and again > before and zeros == bad}


def dead_box(cx: dict, out: dict) -> dict[str, bool]:
    """(issue 10) lou.c's box when the DSP refused the library (ST 6): once, not while it loads (ST 1, 9) or serves (5), not
    under a dialog. After box_and_profiler: a serving pass here takes the power-on's one NO ROOM box"""
    uc, K, m, syms, call = cx["uc"], cx["K"], cx["machine"], cx["syms"], cx["call"]
    shown: list[str] = []

    def at_msg(uc_, address, size, user):
        text = struct.unpack(">I", bytes(uc.mem_read(uc.reg_read(K.UC_M68K_REG_A7) + 4, 4)))[0]
        shown.append(bytes(uc.mem_read(text, 24)).split(b"\0")[0].decode("ascii", "replace"))
    was = {n: cx["long"](n) for n in ("smp_tables", "lou_st", "lou_dead_told")}
    hook = uc.hook_add(cx["UC_HOOK_CODE"], at_msg, begin=syms["lc_msg_local"], end=syms["lc_msg_local"])
    steps = []
    m.write(syms["lou_dead_told"], struct.pack(">I", 0))
    for tables, st, dialog in ((1, 6, 0), (2, 1, 0), (2, 5, 0), (2, 9, 0), (2, 6, 1), (2, 6, 0), (2, 6, 0)):
        m.write(syms["smp_tables"], struct.pack(">I", tables))
        m.write(syms["lou_st"], struct.pack(">I", st))
        call("lou_poll", dialog)
        steps.append(len(shown))
    uc.hook_del(hook)
    for n, v in was.items():
        m.write(syms[n], struct.pack(">I", v))
    out["dead_box"] = [steps, shown]
    return {"(issue 10) the DSP refused the library: LAMPS NOT LOADED once, not while it loads or serves, not under a dialog":
            steps == [0, 0, 0, 0, 0, 1, 1] and shown == ["LAMPS NOT LOADED"]}


def machine_genie(cx: dict, out: dict) -> dict[str, bool]:
    """(2.0 stage 3 item 7) after a power-on with TRX-SD's description (csrc/msel/mgenie.c mg_ready): its place in the page
    tables (labels, knobs, page 1's defaults as dnfw.waverider.pages writes a machine's, its names), MACHINE SEL's name,
    icon and lamp (coldfire.MD_LAMP), and type 58 in the list stock reads, after that lamp's rows"""
    from dnfw.engines.machines import WIDE_FIRST
    from dnfw.mnm import machines as MMN
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import pages as PG
    m, long, syms = cx["machine"], cx["long"], cx["syms"]
    d, t = LDS.TRXSD, LDS.TRXSD.type
    mi = MMN.CF_TYPES.index(t)

    def cstr(addr: int, n: int = 16) -> str:
        return bytes(m.read(addr, n)).split(b"\0")[0].decode("ascii", "replace")

    def ptr(name: str, k: int) -> int:
        return struct.unpack(">I", bytes(m.read(syms[name] + 4 * k, 4)))[0]
    n_list = (long("msel_list_end") - syms["msel_list"]) // 4
    lst = list(struct.unpack(f">{n_list}I", bytes(m.read(syms["msel_list"], 4 * n_list))))
    lamps = [n for n, _ in CF.MACHINE_LAMPS]
    from dnfw.waverider import syngenie as SG      # (2.0 stage 4) no wishes lamp here: our engines left the list
    from dnfw.waverider import mdgenie as MG       # (2.0 stage 4) nor the md lamp: type 5 left the list too
    want_list = [x for n, ts in CF.MACHINE_LAMPS
                 for x in (*(y for y in ts if y not in LDS.presence_types() and not (MG.ENABLED and y == MG.TYPE)),
                           *((t,) if n == CF.MD_LAMP else ()))]   # (2.1: and the sample types, no dt2 lamp)
    j8 = len(PG.MNM_RECS)                       # MNM_J, a machine's controls: mnm_lo's length
    want_list += [WIDE_FIRST + k for k in range(long("smp_wide_n"))]     # (2026-12-18) OTHER (was LAMPS), the last lamp: wide_machines
    labels = [cstr(syms["mnm_labels"] + (PG.MNM_LABEL_CHARS + 1) * (j8 * mi + j), PG.MNM_LABEL_CHARS + 1) for j in range(8)]
    dflt = list(struct.unpack(">8H", bytes(m.read(syms["mnm_default"] + 2 * j8 * mi, 16))))
    want_dflt = [PG._knob_word(x, top, lo) for (_r, _s, lo, top), x in zip(PG.MNM_RECS, d.defaults)]
    widgets = list(bytes(m.read(syms["mnm_widget"] + j8 * mi, 8)))
    got = {"list": lst, "lamp_of": bytes(m.read(syms["msel_mlamp_of"] + t, 1))[0], "name": cstr(ptr("msel_mname", t)),
           "icon": list(bytes(m.read(syms["msel_micon"] + 5 * t, 5))), "labels": labels, "defaults": dflt,
           "widgets": widgets, "short": cstr(ptr("mnm_name_short", mi)), "upper": cstr(ptr("mnm_name_upper", mi))}
    out["machine genie 58"] = got
    named = genie_name(cx, d, out)
    return {**named, f"(item 7) TRX-SD's description: type 58 in MACHINE SEL's list after {CF.MD_LAMP}'s rows, in that lamp, its name and icon":
            lst == want_list and got["lamp_of"] == lamps.index(CF.MD_LAMP) and got["name"] == d.name
            and got["icon"] == list(d.icon),
            "(item 7) ... its place in the page tables: its labels, knobs, page 1's defaults (pages' words), its names":
            labels == list(d.labels) and widgets == [0] * 8 and dflt == want_dflt and got["short"] == d.short
            and got["upper"] == d.name.upper()}


def wide_machines(cx: dict, sx, out: dict, L, LDS) -> dict[str, bool]:
    """(2026-12-18) after a power-on with the test lamp of two wide machines (tools/dn2lamps.py pack-widetest): their runtime
    slots (smp_wide), LAMPS STATUS op 4 (an empty page past the last), their MACHINE SEL rows last, in LAMPS"""
    import dn2lamps
    from dnfw.engines.machines import WIDE_FIRST
    m, long, syms = cx["machine"], cx["long"], cx["syms"]
    words = [LDS.wide_word(dn2lamps.WIDE_TEST_OWNER, k) for k in dn2lamps.WIDE_TEST_MACHINES]
    n = long("smp_wide_n")
    got = list(struct.unpack(f">{len(words)}I", bytes(m.read(syms["smp_wide"], 4 * len(words)))))
    names = {WIDE_FIRST + k: f"WIDE{k + 1}" for k in range(len(words))}
    wide = L.Wide()
    wide.extend(words)
    s0, r0 = sx(84, bytes([4, 0]))
    s1, r1 = sx(84, bytes([4, 1]))
    s2, r2 = sx(84, bytes([4, 32]))
    n_list = (long("msel_list_end") - syms["msel_list"]) // 4
    lst = list(struct.unpack(f">{n_list}I", bytes(m.read(syms["msel_list"], 4 * n_list))))
    of = bytes(m.read(syms["msel_mlamp_of"] + WIDE_FIRST, len(words)))
    lamps = struct.unpack(">I", bytes(m.read(syms["msel_mset"] + 4, 4)))[0]
    out["wide machines"] = {"n": n, "words": [hex(x) for x in got], "op4": [r0.hex(), r1.hex(), r2.hex()], "list": lst[-3:],
                            "lamp_of": list(of), "lamps": lamps}
    return {"(wide) the two machines on slots 64 and 65, in the lamp's order": n == len(words) and got == words,
            "(wide) LAMPS STATUS op 4 as lamp.wide_reply, from slot 0, from 1 and past the last (none)": (
                s0 == s1 == s2 == 0 and [r0, r1, r2] == [L.wide_reply(wide, names, k) for k in (0, 1, 32)]),
            "(wide) MACHINE SEL: their rows last, in the last lamp": lst[-len(words):] == list(names)
            and list(of) == [lamps - 1] * len(words)}


NO_GENIE = 50                                   # a machine type no lamp may describe (the MDESC57 lamp's)
WT_GENIE, MG_FIELD, KIT_PTR, STRIDE = 0x0019, 21, 0x800052A0, 1163    # csrc/wishes/wish.h; a live sound's place


def genie_name(cx: dict, d, out: dict) -> dict[str, bool]:
    """(2.0 stage 3 item 8) "?NAME": track 16's sound put on type 58 with TRX-SD's lamp in and saved through wish_save (as
    stock's live -> stored hook calls it) keeps WT_GENIE (version 1, 58, the lamp's name, the genie's names); mg_missing
    (MACHINE SEL's "?" row with no lamp) reads "?TRX-SD" from it, and "?" from a field that is not exactly that (a byte
    short, another type, a name without its NUL). Then the track as it was"""
    m, call, d0 = cx["machine"], cx["call"], cx["d0"]
    from dnfw.waverider.coldfire import MD_LAMP_FILE as lamp                 # the file to install, not MACHINE SEL's lamp
    stored, buf = cx["scratch"] + 0x400, cx["scratch"] + 0x600
    snd = struct.unpack(">I", bytes(m.read(KIT_PTR, 4)))[0] + 52 + STRIDE * 15
    was = bytes(m.read(snd + 0xDE, 1))

    def missing() -> str:
        call("mg_missing", snd, 58)
        p = d0()
        return bytes(m.read(p, 8)).split(b"\0")[0].decode("ascii", "replace")

    def put(v: bytes) -> None:
        m.write(buf, v)
        call("wish_put", snd, WT_GENIE, buf, len(v))
    m.write(snd + 0xDE, bytes([58]))
    call("wish_save", stored, snd)
    m.write(buf, bytes(32))
    call("wish_get", snd, WT_GENIE, buf, 32)
    n = d0()
    field = bytes(m.read(buf, MG_FIELD))
    want = (bytes([1, 58]) + lamp.encode().ljust(8, b"\0") + d.name.encode().ljust(7, b"\0")
            + d.short.encode().ljust(4, b"\0"))
    named = missing()
    put(field[:-1])
    short = missing()
    put(field[:1] + bytes([57]) + field[2:])
    other = missing()
    put(field[:10] + b"TRX-SDX" + field[17:])
    no_nul = missing()
    put(b"")
    m.write(snd + 0xDE, was)
    call("wish_save", stored, snd)
    out["genie name (item 8)"] = {"len": n, "field": field.hex(), "named": named, "short": short, "other": other,
                                  "no_nul": no_nul}
    return {"(item 8) a sound saved on 58 with the lamp in keeps WT_GENIE: version 1, 58, MD, TRX-SD, TSD":
            n == MG_FIELD and field == want,
            "(item 8) ... MACHINE SEL's \"?\" row reads \"?TRX-SD\" from it": named == "?" + d.name,
            "(item 8) ... and \"?\" from a field a byte short, of another type, or with a name without its NUL":
            (short, other, no_nul) == ("?", "?", "?")}


def run(cx: dict) -> dict:
    from dnfw.waverider import lamp as L
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    m, call, long, period = cx["machine"], cx["call"], cx["long"], cx["period"]
    disk, syms, uc, K, pool, SM = cx["disk"], cx["syms"], cx["uc"], cx["K"], cx["pool"], cx["SM"]
    pack7, unpack7 = cx["pack7"], cx["unpack7"]
    buf = cx["scratch"]
    out: dict = {}
    replies: list[bytes] = []

    def at_sender(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        b, n, _ab, _port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        replies.append(bytes(uc.mem_read(b, n)))
    hs = uc.hook_add(cx["UC_HOOK_CODE"], at_sender, begin=cx["sender"], end=cx["sender"])

    def sx(cmd: int, payload: bytes = b"") -> tuple[int | None, bytes]:
        msg = bytes([0xF0, 0, 0x20, 0x3C, 0x7D, 1]) + pack7(struct.pack(">HB", 7, cmd) + payload) + b"\xF7"
        m.write(buf, msg)
        replies.clear()
        call("smp_rx", buf, len(msg), 2)
        if not replies:
            return None, b""
        r = unpack7(replies[-1][6:-1])
        return r[3], bytes(r[4:])

    def put(i32: str, v: int) -> None:
        m.write(syms[i32], struct.pack(">i", v))

    def send(name: str, fmt: int, frames: int, rate: int, data: bytes) -> int | None:
        st, r = sx(18, struct.pack("<IBBI", frames, fmt, 0, rate) + name.encode())
        if st != 0:
            return None
        k = struct.unpack_from("<I", r)[0]
        for o in range(0, len(data), 300):
            if sx(19, struct.pack("<I", o) + data[o:o + 300])[0] != 0:
                return None
        return k if sx(20, struct.pack("<I", adler(data)))[0] == 0 else None

    tbl = SM.TABLE_LOAD
    tlen = struct.unpack("<I", m.read(tbl + 4, 4))[0]
    base_key = SM.table_sum(m.read(tbl + 8, tlen))
    room = L.room(tlen)
    lib_at = SM.LIB_AREA // 4                        # pool words (2026-12-20: the library's own store)
    base_words = {k: struct.unpack_from("<I", m.read(tbl + 8 + 4 * k, 4))[0] for k in range(0, tlen // 4, 97)}

    from dnfw.waverider import cflamp as CFL
    cfl = json.loads(CFL.SPEC.read_text())["layout"]       # (the build's own: ship_gate's link16 symbols are smp_ and lou_)

    def cf_reset() -> None:                     # as a power-on reloads the C chunk: cfmods.c's state as linked
        for name in ("cf_mods_in", "cf_pool_used", "cf_key", "cf_chain_n"):   # (2.2.0: the shared hooks' chain too)
            m.write(cfl[name], bytes(4))
        m.write(cfl["cf_hook"], struct.pack(">I", cfl["cf_stub"]) * CFL.HOOK_N)

    def power_on(tag: str) -> dict:
        """as at power-on: the RAM check, the library's index, the tables and the lamps' library sent, READY checked.
        (2.2.0) cfmods.c's state too, as a power-on reloads the C chunk: smp_boot builds the lamps once a power-on, so
        without it a ColdFire part placed at the last power-on (wish-fx's CMP3 module) holds its hook at the next, W_CF_DUP"""
        cf_reset()
        pool.clear()
        put("smp_lib_state", 0)
        put("smp_tables", 0)
        m.write(syms["smp_booted"], bytes(4))
        p = 0
        while p < 12000:                          # (2026-12-20: a full 2 MB store takes about 6,500 periods to send)
            period()
            call("smp_boot")
            p += 1
            if long("smp_tables") == 2:
                break
        lib_bytes = long("smp_lamps_lib")
        n = lib_bytes // 4
        got = struct.pack(f"<{n}I", *[pool.get(lib_at + k, 0xDEADBEEF) for k in range(n)])
        st0, s0 = sx(84, bytes([0]))
        stat = []
        for i in range(s0[8] if st0 == 0 and len(s0) > 8 else 0):
            _s, r = sx(84, bytes([1, i]))
            stat.append({"k": struct.unpack_from("<H", r)[0], "state": r[2], "genies": r[3], "in": r[4],
                         "order": struct.unpack_from("<I", r, 12)[0], "mask": struct.unpack_from("<I", r, 44)[0],
                         "name": r[24:36].split(b"\0")[0].decode("ascii", "replace")})
            pages, first = [], 0                 # (op 3) its genies, eight a reply
            while first < 256:
                s3, r3 = sx(84, bytes([3, i, first]))
                pages.append((s3, r3))
                if s3 != 0 or len(r3) < 4 or first + 8 >= r3[1]:
                    break
                first += 8
            stat[-1]["op3"] = pages
        base_same = all(pool.get(SM.TABLE_AREA // 4 + k) == w for k, w in base_words.items())
        return {"tag": tag, "periods": p, "tables": long("smp_tables"), "lib": got, "lib_bytes": lib_bytes,
                "key": struct.unpack_from("<I", s0, 0)[0] if len(s0) >= 4 else None, "status": stat,
                "base_same": base_same, "units": long("smp_lamps_units"),
                "descs": [bytes(m.read(syms["smp_lamps_desc"] + LDS.BYTES * k, LDS.BYTES))
                          for k in range(long("smp_lamps_ndesc"))],
                # (2026-12-18) the class 3 ones (the wide machines' too), each from its start in the pool to the pool's end
                "descs3": [bytes(m.read(syms["smp_lamps_d3pool"] + at, LDS.BYTES3_MAX)) for at in struct.unpack(
                    f">{long('smp_lamps_ndesc3')}H", bytes(m.read(syms["smp_lamps_d3at"], 2 * long("smp_lamps_ndesc3"))))],
                "abi": (s0[14], struct.unpack_from("<I", s0, 16)[0]) if len(s0) >= 20 else None}

    def expect(files: list[tuple[bytes, int]], unreadable: frozenset[int] = frozenset(),
               descs: list | None = None) -> tuple[bytes, list]:
        return L.library(files, base_key, room, unreadable, descs, lib_at=SM.POOL_DDR + 4 * lib_at)   # (format 3: the zero words)

    def same(po: dict, files: list[tuple[bytes, int]], label: str, unreadable: frozenset[int] = frozenset()) -> bool:
        descs: list[bytes] = []
        lib, st = expect(files, unreadable, descs)
        want3 = [d for d in descs if d[4] == LDS.CLASS_MACHINE3]
        ok_desc = (po["descs"] == [d for d in descs if d[4] != LDS.CLASS_MACHINE3] and len(po["descs3"]) == len(want3)
                   and all(g[:len(d)] == d for g, d in zip(po["descs3"], want3)))
        ok_lib = po["lib"] == lib
        ok_st = len(st) == len(po["status"]) and all(
            (s.state, s.genies, s.accepted, s.refused_mask, o) == (c["state"], c["genies"], c["in"], c["mask"], c["order"])
            for s, (_f, o), c in zip(st, files, po["status"]))
        # (LAMPS STATUS op 3) each lamp's genies, page by page, as lamp.genies_reply makes them (no DSP serves here: every
        # genie in is "not in the pool")
        ok_op3 = len(st) == len(po["status"]) and all(
            [r for _s, r in c["op3"]] == [L.genies_reply(s.genie_list, 8 * k, lambda _u: 0) for k in range(len(c["op3"]))]
            and all(s3 == 0 for s3, _r in c["op3"])
            for s, c in zip(st, po["status"]))
        ok_st = ok_st and ok_op3
        out[label] = {"op3_as_lamp.py": ok_op3,"periods": po["periods"], "READY": po["tables"] == 2, "library_words_as_lamp.py": ok_lib,
                      "status_as_lamp.py": ok_st, "base_key": hex(po["key"] or 0), "base_same": po["base_same"],
                      "states": [(c["name"], L.STATE_TEXT.get(c["state"], c["state"]), c["in"], c["genies"]) for c in po["status"]],
                      "units": po["units"], "descriptions_as_lamp.py": ok_desc,
                      "descriptions": [d[8:12].split(b"\0")[0].decode("ascii", "replace") for d in po["descs"]],
                      # (op 3, the DN2 round's finding A) each lamp's genies as the C answered: (kind, type, name)
                      "op3_genies": {c["name"]: [(g["kind"], g["type"], g["name"]) for s3, r3 in c["op3"] if s3 == 0
                                                 for g in L.parse_genies_reply(r3)[2]] for c in po["status"]}}
        if not ok_lib:
            out[label]["lib_first_diff"] = next((k for k in range(0, min(len(lib), len(po["lib"])), 4)
                                                 if lib[k:k + 4] != po["lib"][k:k + 4]), min(len(lib), len(po["lib"])))
        return po["tables"] == 2 and ok_lib and ok_st and ok_desc and po["key"] == base_key and po["base_same"]

    try:
        disk.clear()
        checks: dict[str, bool] = {}
        # 1. no library at all
        po = power_on("none")
        checks["no lamp: an empty library, READY's key the base's"] = same(po, [], "power-on, no library")
        out["abi"] = po["abi"]
        checks["LAMPS STATUS: reply format 2, the lamp ABI the record's last version (lamp_abi.json)"] = (
            po["abi"] == (2, L.abi()[0] << 16 | L.abi()[1]))

        # 2. the lamps (and a sample)
        trx = LD.lamp_record(0)
        mach_trx, place_trx = trx[1], trx[2] - LD.POOL_DM

        def rec(mach: int, off: int, code: list[int]) -> list[int]:
            return [LD.UNIT_MAGIC, mach, LD.POOL_DM + off, len(code), 0, sum(code) & 0xFFFFFFFF, 0, 0] + code

        def lamp(name: str, *recs: list[int], key: int = base_key, libs: tuple = (), lid: str = "") -> bytes:
            return L.pack(L.Lamp(id=(lid or name)[:8], name=name, base_key=key, libs=libs,
                                 entries=tuple(L.unit_entry(r, g) for g, r in enumerate(recs))))

        free = LD.POOL_BYTES - 0x1000
        bad = bytearray(lamp("BADCRC", rec(201, free + 0x40, [7, 8])))
        bad[-3] ^= 0x10
        rng = random.Random(84)
        files = [("TRXSD", lamp("TRXSD", trx)),
                 ("DUPE", lamp("DUPE", rec(mach_trx, free, [1, 2, 3]), rec(200, free + 0x20, [4, 5]))),
                 ("BADCRC", bytes(bad)),
                 ("OTHER", lamp("OTHER", rec(202, free + 0x80, [9]), key=base_key ^ 1)),
                 ("NEEDLIB", lamp("NEEDLIB", rec(203, free + 0xA0, [9]), libs=(("DSPMATH", 1, 0),))),
                 ("OVER", lamp("OVER", rec(204, place_trx + 4, [9, 9]))),
                 ("JUNK", bytes(rng.randrange(256) for _ in range(100))),
                 ("TRUNC", lamp("TRUNC", rec(205, free + 0xC0, [1, 2, 3, 4]))[:-8]),
                 ("POOLOUT", lamp("POOLOUT", rec(206, LD.POOL_BYTES, [9]))),
                 ("SAMEID", lamp("SAMEID", rec(207, free + 0xE0, [9]), lid="TRXSD"))]
        # (item 3) the descriptions: RECT's (in), one of a type that is no genie (refused; 1 FUZZ until stage 4 moved it:
        # now the first type not in design.GENIE, CHOR), a second RECT one (refused)
        import dataclasses
        from dnfw.inserts import design as _D
        nog = next((y for y in range(1, len(_D.NAMES)) if y not in _D.GENIE), len(_D.NAMES))    # (stage 4 family 6: all are: a
        # type past the last)

        def dlamp(name: str, r: list[int], d: bytes) -> bytes:
            return L.pack(L.Lamp(id=name[:8], name=name, base_key=base_key,
                                 entries=L.genie_entries(r, L.Entry(L.KIND_DESC, 0x100 + d[5], d))))
        good = LDS.pack(LDS.RECT)
        files += [("DESC", dlamp("DESC", rec(208, free + 0x100, [9]), good)),
                  ("DESCBAD", dlamp("DESCBAD", rec(209, free + 0x120, [9]), good[:5] + bytes([nog]) + good[6:])),
                  ("DESC2", dlamp("DESC2", rec(210, free + 0x140, [9]),
                                  LDS.pack(dataclasses.replace(LDS.RECT, name="RCT2"))))]
        # (item 4) a unit entry of version 1 (no relocations), and a relocation past the unit's code: refused
        v1 = rec(211, free + 0x160, [9])
        far = rec(212, free + 0x180, [9, 9])
        far[6] = 1
        files += [("OLDVER", L.pack(L.Lamp(id="OLDVER", name="OLDVER", base_key=base_key, entries=(
                      L.Entry(L.KIND_UNIT, 0, struct.pack(f"<{len(v1)}I", *v1), 1),)))),
                  ("RELOC", lamp("RELOC", far + [4]))]     # its 48-bit instruction would end past the code
        # (item 7) a machine genie's description (class 2): TRX-SD's on 58 (in), one on 50 (no genie type, refused; (2.0
        # stage 4) 57, JUNO, is the wishes lamp's now)
        from dnfw.engines.machines import GENIE_TYPES, LAMP_TYPES
        from dnfw.waverider import syngenie as SG
        assert NO_GENIE not in {*GENIE_TYPES, *LAMP_TYPES, *SG.TYPES}
        m57 = L.Entry(L.KIND_DESC, LDS.MACHINE_GENIE_ID + NO_GENIE,
                      LDS.pack_machine(LDS.TRXSD)[:5] + bytes([NO_GENIE]) + LDS.pack_machine(LDS.TRXSD)[6:])
        files += [("MDESC", L.pack(L.Lamp(id="MDESC", name="MDESC", base_key=base_key,
                                          entries=L.genie_entries(rec(213, free + 0x1A0, [9]),
                                                                  LDS.machine_entry(LDS.TRXSD))))),
                  ("MDESC57", L.pack(L.Lamp(id="MDESC57", name="MDESC57", base_key=base_key,
                                            entries=L.genie_entries(rec(214, free + 0x1C0, [9]), m57))))]
        # (plugins.md 10.9) a unit with areas (an L2 per-voice state, a const table) and one data reference: in; the same
        # with its reference past its area: refused (lamps.c areas_check / reloc_check against reloc.parse_areas)
        from dnfw.waverider import reloc as RL

        def area_rec(mach: int, off: int, ref: int) -> list[int]:
            areas = [RL.Area(RL.A_L2, RL.F_PERVOICE, 5, 64), RL.Area(RL.A_CONST, 0, 2, 8, bytes(range(8)))]
            ins = bytearray(8)
            for k, at in enumerate(RL.FIELD32):
                ins[at] = (RL.area_link(0) + ref) >> 8 * k & 0xFF
            code = list(struct.unpack("<2I", ins))
            tail = RL.areas_words(areas)
            return ([LD.UNIT_MAGIC, mach, LD.POOL_DM + off, 2, 0, sum(code) & 0xFFFFFFFF, 1, RL.word7(areas)]
                    + code + [RL.DATA_BIT] + tail)
        # (2026-12-18) the test lamp of two wide machines: each unit and description on a runtime slot
        import dn2lamps
        files += [("WIDE", dn2lamps.pack_widetest())]
        files += [("AREAS", lamp("AREAS", area_rec(215, free + 0x1E0, 0x20))),
                  ("AREABAD", lamp("AREABAD", area_rec(216, free + 0x200, 16 * 64)))]
        put("smp_lib_state", 0)
        sx(16)
        kick = bytes(rng.randrange(256) for _ in range(2 * 700))
        k_kick = send("KICK", 1, 700, 0x3F800000, kick)
        # (2.0.1) END deletes an older lamp of the same id (lib.c w_lamp_replace): SAMEID goes in under an id of its own,
        # then its first sector is made the one an older firmware (2.0.0) left, TRX-SD's id and its header's CRC
        same_own = lamp("SAMEID", rec(207, free + 0xE0, [9]), lid="SAMEID")
        ks = [send(nm, L.FMT, len(f), 0, same_own if nm == "SAMEID" else f) for nm, f in files]
        own_head = (same_own + bytes(512))[:512]
        at_same = [sct for sct, d in disk.items() if d == own_head]
        if len(at_same) == 1:
            disk[at_same[0]] = (files[9][1] + bytes(512))[:512]
        out["sameid_sector"] = at_same
        checks["the lamps go in through BEGIN / WRITE / END"] = k_kick is not None and None not in ks
        checks["(2.0.1) SAMEID's first sector made an older firmware's: TRX-SD's id, its header's CRC"] = (
            len(at_same) == 1 and files[9][0] == "SAMEID" and same_own[64:] == files[9][1][64:])
        _s, info = sx(16)
        n_samples = struct.unpack_from("<I", info, 8)[0] if len(info) >= 12 else -1
        _s, lst = sx(21, struct.pack("<H", 0))
        listed = [lst[4 + 31 * j + 7:4 + 31 * j + 31].split(b"\0")[0].decode() for j in range(4)
                  if lst[4 + 31 * j + 6] != 0xFF] if len(lst) >= 128 else None
        checks["the lamps are no samples: the count 1, LIST shows KICK alone"] = n_samples == 1 and listed == ["KICK"]
        out["samples"] = {"count": n_samples, "listed": listed, "entries": [k_kick, *ks]}
        idx = [(f, 0) for _nm, f in files]
        checks["power-on: the library and the states are lamp.py's"] = same(power_on("lamps"), idx, "power-on, 10 lamps")
        checks["the descriptions taken: RECT's and (item 7) TRX-SD's on 58 (one a class and type, a genie's)"] = (
            out["power-on, 10 lamps"]["descriptions"] == ["RECT", LDS.TRXSD.short])
        st0 = out["power-on, 10 lamps"]["states"]
        checks["(10.9) a unit with areas and a data reference is taken; one whose reference leaves its area is not"] = (
            len(st0) == len(files) and st0[-2][1] == L.STATE_TEXT[L.LS_OK] and st0[-1][1] != L.STATE_TEXT[L.LS_OK])
        # (the DN2 round of 2026-12-14, finding A: every genie read kind 0, type 0, no name, as lamp.py did too, because the
        # lamps carried their units under genie word 0) held to the values themselves, not only to lamp.py: a unit and its
        # description under one genie word give op 3 the description's kind, type and name
        g3 = out["power-on, 10 lamps"]["op3_genies"]
        checks["op 3: RECT's genie an insert (kind 1, type 14, RECT); TRX-SD's a machine (kind 2, type 58, TRX-SD); the "
               "description of no genie type (CHOR, type 4 since stage 4) named but refused (kind 1, its type)"] = (
            g3.get("DESC") == [(1, 14, "RECT")] and g3.get("MDESC") == [(2, 58, "TRX-SD")]
            and [x[:2] for x in g3.get("DESCBAD", [])] == [(1, nog)])
        checks.update(machine_genie(cx, out))
        checks.update(wide_machines(cx, sx, out, L, LDS))

        # 3. LAMP ORDER: DUPE first
        writes0 = cx["io"]["writes"]
        o1 = sx(85, struct.pack("<HI", ks[1], 1))[0]
        o2 = sx(85, struct.pack("<HI", ks[0], 5))[0]
        o4 = sx(85, struct.pack("<HI", ks[5], 9))[0]             # OVER last (item 4: placed after the others)
        o5 = sx(85, struct.pack("<HI", ks[9], 7))[0]             # SAMEID after TRX-SD (else it would hold the id first)
        o3 = sx(85, struct.pack("<HI", k_kick, 1))[0]            # a sample: refused
        checks["LAMP ORDER: one sector each, a sample refused"] = (
            (o1, o2, o4, o5, o3) == (0, 0, 0, 0, 1) and cx["io"]["writes"] - writes0 == 4)
        orders = {0: 5, 1: 1, 5: 9, 9: 7}
        idx = [(f, orders.get(j, 0)) for j, (_nm, f) in enumerate(files)]
        checks["power-on after LAMP ORDER: DUPE's genie wins TRX-SD's machine"] = same(power_on("order"), idx, "power-on, DUPE first")
        st = out["power-on, DUPE first"]["states"]
        checks["... and TRX-SD's lamp is the one refused"] = (
            len(st) == len(files) and st[0][1] == L.STATE_TEXT[L.LS_PART] and st[1][1] == L.STATE_TEXT[L.LS_OK])

        # 4. DELETE DUPE
        checks["DELETE a lamp"] = sx(22, struct.pack("<H", ks[1]))[0] == 0
        idx = [(f, orders.get(j, 0)) for j, (_nm, f) in enumerate(files) if j != 1]
        checks["power-on after DELETE: TRX-SD's lamp in again"] = same(power_on("delete"), idx, "power-on, DUPE deleted") and (
            out["power-on, DUPE deleted"]["states"][0][1] == L.STATE_TEXT[L.LS_OK])
        st = out["power-on, 10 lamps"]["states"]
        checks["the first power-on's states: in, part, CRC, base, lib, in (moved), form, form (cut), part (past the "
               "pool), same id; (item 3) a description in, one of no genie, a second of RECT; (item 4) part (version 1), "
               "part (a relocation past the code); (item 7) a machine description in, one of no genie type; two wide machines in; (10.9) areas in, "
               "areas part (a reference past its area)"] = [
                   s[1] for s in st] == [
                   L.STATE_TEXT[x] for x in (L.LS_OK, L.LS_PART, L.LS_CRC, L.LS_BASE, L.LS_LIB, L.LS_OK, L.LS_FORM,
                                             L.LS_FORM, L.LS_PART, L.LS_DUP, L.LS_OK, L.LS_PART, L.LS_PART,
                                             L.LS_PART, L.LS_PART, L.LS_OK, L.LS_PART, L.LS_OK, L.LS_OK, L.LS_PART)]
        st = out["power-on, DUPE first"]["states"]
        checks["the same id stays refused when TRX-SD's lamp is in only in part"] = st[9][1] == L.STATE_TEXT[L.LS_DUP]
        checks["... and after DELETE, with TRX-SD's lamp in again"] = (
            out["power-on, DUPE deleted"]["states"][8][1] == L.STATE_TEXT[L.LS_DUP])   # (SAMEID, DUPE gone)
        # 5. the +Drive refuses TRX-SD's lamp's reads (the driver's -1, as a CMD18 error): LS_READ, the rest as lamp.py's
        idx = [(f, orders.get(j, 0)) for j, (_nm, f) in enumerate(files) if j != 1]
        checks.update(read_fail(cx, power_on, same, idx, out, L))
        checks.update(reread(cx, power_on, same, idx, out))
        checks.update(tool_round(cx, sx, power_on, same, files, ks, k_kick, out))
        # 5b. (ABI 1.0, plugins.md 12) ABI lamps: imports and sites resolved, the hostile ones refused (emu_lamps_abi)
        import emu_lamps_abi
        checks.update(emu_lamps_abi.run(cx, sx, send, power_on, same, rec, base_key, out))
        # 5b'. (lamp ABI 1.2) ColdFire parts (kind 3): the test module in, refused, missing (emu_lamps_abi.cf_run)
        checks.update(emu_lamps_abi.cf_run(cx, sx, send, power_on, rec, base_key, out, cf_reset))
        # 5c. (2.0.1) the newest lamp of an id replaces the older
        checks.update(replace_lamp(cx, sx, send, power_on, same, lamp, rec, free, out, L))
        # 5d. (2.2, Voyce) big lamps: past LAMP_FILE_MAX, read in windows; the voyce lamp itself (emu_lamps_big)
        import emu_lamps_big
        checks.update(emu_lamps_big.run(cx, sx, send, power_on, same, rec, base_key, free, out, cf_reset, cfl))
        # 6. (2026-12-19) every lamp of ours at once, and one too many
        checks.update(all_lamps(cx, sx, send, power_on, same, lambda name, g, n: lamp(name, rec(g, 0, [9] * n)), room, out, L))
        out["checks"] = checks
        out["ok"] = all(checks.values()) and not cx["io"].get("errors")
        out["disk_errors"] = cx["io"].get("errors", [])[:3]
        return out
    finally:
        uc.hook_del(hs)
