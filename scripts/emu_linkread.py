"""Link 8, reading back (docs/design/sampling/sampler.md "Reading back (backup)"; csrc/sampler/linkread.c, pools.c,
lib.c): emu_waverider_menu.py's link16 `linkread` scenario, the gate's `linkread` step.

On the ColdFire emulator, the +Drive played by Python (every write logged), through smp_rx exactly
as the USB host's SysEx arrives:

- HELLO says link 10 (link 8 brought reading back; 9, 2026-12-01: MOVE 77, MOVE FOLDER 78; 10, up085: upstream's TAILS 81, FTAILS 82, PEEK 83);
- READ: every quarter of sectors of the pool image, the lists, the library and the device's last
  sector equals the bytes there; refused below 0x600000 (0x5FFFFF), at and past the device's end,
  a fifth quarter, a short request, the device not ready; nothing written by reading;
- busy: ERASE MOD DATA, a recording, a library send, a project switch, a PUT and a whole-image
  send each make READ answer 4, and READ answers again once they are gone;
- POOL LIST: a project with its own list (made here, read by the firmware's own reader), one that
  shares the legacy list (made by the firmware's migration, == the image's directory), the owner,
  the pool loaded now (255) and the image's extent; out-of-range projects refused;
- PUT: a 218-sector list (meta block and slice area) put into a project, written only into that
  list's older copy, its header last; the list in force and its directory in RAM are the one put;
  put back the old one, put into a project that had none; refused: the owner, the legacy list, a
  wrong CRC, a part that does not check, an entry outside the pool, a wrong length;
- a power cut after every sector of a PUT: the firmware's reader (REREAD) finds the old list or the
  new one, whole, never a mix, and its directory in RAM is that one's;
- a library sample sent with lib-send (18..20), found by ENTRY (15), read back by READ: its bytes.
"""

from __future__ import annotations

import random
import struct
import zlib

ACTIVE = 0x405CE899
STORE = 0x600000
PL_SB, PL_LISTS, PL_SPAN = 0x6D0000, 0x6D0100, 256
PL_END = PL_LISTS + 2 * 129 * PL_SPAN
L_MAGIC = 0x444E324B
META_ROOM = 0x2000
SLAREA = 128 * 768
SPAN = {0: 10, 1: 26, 2: 218, 3: 218}


def csum(b):
    a, c = 1, 0
    for x in b:
        a = (a + x) & 0xFFFFFFFF
        c = (c + a) & 0xFFFFFFFF
    return (c << 16 ^ a) & 0xFFFFFFFF


def list_bytes(p, seq, gen, flags, sums, dirpage, meta=b"", area=b""):
    """a list's copy as pools.c's list_write lays it out: header, sums, directory, meta, area"""
    meta = meta.ljust(META_ROOM, b"\0") if flags & 1 else bytes(META_ROOM)
    area = area.ljust(SLAREA, b"\0") if flags & 2 else bytes(SLAREA)
    h = [L_MAGIC, 1, p, seq, gen, flags, csum(sums), csum(dirpage),
         csum(meta) if flags & 1 else 0, csum(area) if flags & 2 else 0, META_ROOM]
    h.append(csum(struct.pack(">11I", *h)) ^ 0x504C4B31)
    body = sums + dirpage + meta + area
    return struct.pack(">12I", *h).ljust(512, b"\0") + body[:512 * (SPAN[flags] - 1)]


def run(cx):
    m, call, long, period = cx["machine"], cx["call"], cx["long"], cx["period"]
    disk, io, pool, dsp, syms = cx["disk"], cx["io"], cx["pool"], cx["dsp"], cx["syms"]
    SL, SM, base, uc, K = cx["SL"], cx["SM"], cx["base"], cx["uc"], cx["K"]
    pack7, unpack7 = cx["pack7"], cx["unpack7"]
    buf, mirror = cx["scratch"], cx["mirror"]
    facts, notes = {}, {}
    wlog = []
    io["log"] = wlog
    io.pop("errors", None)
    rng = random.Random(808)
    replies = []

    def at_sender(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        b_, n_, _ab, _port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        replies.append(bytes(uc.mem_read(b_, n_)))
    hs = uc.hook_add(cx["UC_HOOK_CODE"], at_sender, begin=cx["sender"], end=cx["sender"])

    def sx(cmd, payload=b""):
        msg = bytes([0xF0, 0, 0x20, 0x3C, 0x7D, 1]) + pack7(struct.pack(">HB", 8, cmd) + payload) + b"\xF7"
        m.write(buf, msg)
        replies.clear()
        call("smp_rx", buf, len(msg), 2)
        if not replies:
            return None, b""
        r = unpack7(replies[-1][6:-1])
        return r[3], bytes(r[4:])

    def i32(name):
        return struct.unpack(">i", m.read(syms[name], 4))[0]

    def put(name, v):
        m.write(syms[name], struct.pack(">i", v))

    def on_disk(sector, n):
        return b"".join(disk.get(sector + k, bytes(512)) for k in range(n))

    def ui(n=1):
        for _ in range(n):
            period()
            call("smp_boot")

    def power_cycle(active, limit=8000):
        pool.clear()
        dsp.update(seq=None, state=0, vdone=0, vsum=0, vsum2=0, send=None, ram=0)
        m.write(ACTIVE, struct.pack(">b", active))
        for n in ("smp_booted", "smp_lib_state", "smp_pl_on", "smp_pl_state", "smp_lstate",
                  "smp_pj_begins", "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_last", "smp_blank_req"):
            put(n, 0)
        for i in range(limit):
            ui()
            if long("smp_booted") == 2 and i32("smp_pl_state") == 0 and i32("smp_lstate") in (0, 4) and i > 20:
                return i
        return -1

    def read(sector, q):
        return sx(11, struct.pack("<IB", sector, q))

    def read_sector(sector):
        out = b""
        for q in range(4):
            st, r = read(sector, q)
            if st != 0 or len(r) != 133 or r[:5] != struct.pack("<IB", sector, q):
                return None
            out += r[5:]
        return out

    def pool_list(p):
        st, r = sx(14, bytes([0, p]))
        if st != 0 or len(r) != 49:
            return st, None
        v = struct.unpack_from("<4B10I", r, 1)
        keys = ("p", "flags", "lflags", "copy", "sector", "sectors", "seq", "gen", "owner", "bl_sector",
                "bl_sectors", "img_sector", "img_sectors", "ddr", "data_offset")
        return st, dict(zip(keys, v))

    def reread(p):
        st, _ = sx(14, bytes([4, p]))
        ui(2)
        return st

    def put_list(p, data, crc=None, piece=512, end=True):
        """-> (BEGIN's status, the last WRITE's status, END's status, END's reply)"""
        st, _ = sx(14, struct.pack("<BBII", 1, p, len(data), zlib.crc32(data) if crc is None else crc))
        if st != 0:
            return st, None, None, None
        wst = 0
        for o in range(0, len(data), piece):
            wst, r = sx(14, struct.pack("<BI", 2, o) + data[o:o + piece])
            if wst != 0:
                return st, wst, None, None
        if not end:
            return st, wst, None, None
        est, r = sx(14, bytes([3]))
        return st, wst, est, r

    def ldir(p):
        return bytes(m.read(mirror + 0x140000 + 0x1000 + 0x1000 * p, SM.DATA_OFFSET))

    disk.clear()
    # -- the content: three samples in the image; ACTIVE 4; the migration makes the legacy list --
    def tone(n, a, p_):
        return [a * ((k * p_ % 200) / 100 - 1) for k in range(n)]
    snd = [tone(1200, 0.5, 7), tone(900, 0.4, 13), tone(700, 0.3, 29)]
    img = SL.pool_bytes(snd, base, [1.0] * 3, [SM.FMT_I16] * 3, ["KICK", "SNARE", "HAT"])
    img = bytearray(img + bytes((-len(img)) % 512))
    dir0 = bytes(img[:SM.DATA_OFFSET])
    magic, nbytes, ck = 0x444E3251, len(img), csum(dir0)
    disk[STORE] = struct.pack(">5I", magic, 2, nbytes, ck, (~magic ^ nbytes ^ ck) & 0xFFFFFFFF).ljust(512, b"\0")
    for k in range(len(img) // 512):
        disk[STORE + 1 + k] = bytes(img[512 * k:512 * k + 512])
    boot = power_cycle(4)
    gen = long("smp_pl_gen")
    notes["boot"] = {"periods": boot, "pl_on": i32("smp_pl_on"), "owner": i32("smp_pl_owner"), "gen": gen,
                     "case": i32("smp_pl_boot_case")}
    facts["power-on: the lists on (migration), owner 4"] = (boot > 0 and i32("smp_pl_on") == 1
                                                           and i32("smp_pl_owner") == 4)

    # -- HELLO --------------------------------------------------------------------------------
    st, r = sx(1)
    facts["HELLO: link 10"] = st == 0 and len(r) >= 2 and r[1] == 10

    # -- READ: bytes and bounds ------------------------------------------------------------------
    long_end = struct.unpack(">I", m.read(0x4461C6B0, 4))[0]
    probe = [STORE, STORE + 1, PL_SB, PL_LISTS + 5, 0x700000, 0x712345, long_end - 1]
    for s_ in probe:
        if s_ not in disk:
            disk[s_] = bytes(rng.randrange(256) for _ in range(512))
    w0 = io["writes"]
    got = {s_: read_sector(s_) for s_ in probe}
    facts["READ: every quarter of 7 sectors (image, lists, library, the last) == the +Drive's"] = all(
        got[s_] == disk[s_] for s_ in probe)
    edges = {"0x5FFFFF": read(STORE - 1, 0)[0], "device end": read(long_end, 0)[0],
             "0xFFFFFFFF": read(0xFFFFFFFF, 0)[0], "quarter 4": read(STORE, 4)[0],
             "short": sx(11, struct.pack("<I", STORE))[0]}
    m.write(0x4461C68C, struct.pack(">I", 0))
    edges["not ready"] = read(STORE, 0)[0]
    m.write(0x4461C68C, struct.pack(">I", 1))
    notes["edges"] = edges
    facts["READ refused (1): 0x5FFFFF, the device's end, past it, quarter 4, short, not ready; end-1 read"] = (
        all(v == 1 for v in edges.values()) and got[long_end - 1] is not None)
    # 2026-12-25: whole sectors, up to three a reply
    for s_ in (0x700001, 0x700002, long_end - 2, long_end - 3):
        disk.setdefault(s_, bytes(rng.randrange(256) for _ in range(512)))
    ok = all(read(s_, 0x80 + k) == (0, struct.pack("<IB", s_, 0x80 + k) + b"".join(disk[s_ + j] for j in range(k)))
             for s_, k in ((0x700000, 1), (0x700000, 2), (0x700000, 3), (long_end - 3, 3)))
    over = {"past the end": read(long_end - 2, 0x83)[0], "below ours": read(STORE - 1, 0x83)[0], "none": read(STORE, 0x80)[0],
            "four": read(STORE, 0x84)[0]}
    notes["whole sectors refused"] = over
    facts["READ of 1, 2 and 3 whole sectors == the +Drive's, up to the last; past the end, none or four refused (1)"] = (
        ok and all(v == 1 for v in over.values()))
    facts["READ writes nothing"] = io["writes"] == w0

    # -- POOL LIST: shared (legacy), own (a list made here, read by the firmware), owner, 255 ---------
    st9, l9 = pool_list(9)
    leg = on_disk(l9["sector"], l9["sectors"]) if l9 else b""
    facts["POOL LIST 9 (no list): the legacy list's, == the image's directory"] = (
        st9 == 0 and l9["flags"] & 0x0F == 0x05 and l9["sectors"] == SPAN[l9["lflags"]]
        and leg[1024:1024 + SM.DATA_OFFSET] == dir0 and l9["gen"] == gen and l9["owner"] == 4)
    sums = struct.pack(">128I", *([0x1234] + [0] * 127))
    dir_a = bytearray(dir0)
    dir_a[SM.NAMES_OFFSET:SM.NAMES_OFFSET + 8] = b"AKICK\0\0\0"
    dir_a = bytes(dir_a)
    list_a = list_bytes(7, 1, gen, 0, sums, dir_a)
    for k in range(len(list_a) // 512):
        disk[PL_LISTS + PL_SPAN * 14 + k] = list_a[512 * k:512 * k + 512]
    rr = reread(7)
    st7, l7 = pool_list(7)
    facts["POOL LIST 7 (its own list, read by the firmware's reader): copy 0, 10 sectors, seq 1"] = (
        rr == 0 and st7 == 0 and l7["flags"] & 0x0F == 0x03 and l7["copy"] == 0 and l7["sectors"] == 10
        and l7["sector"] == PL_LISTS + PL_SPAN * 14 and l7["seq"] == 1 and ldir(7) == dir_a)
    st4, l4 = pool_list(4)
    st255, li = pool_list(255)
    facts["POOL LIST 4 = the owner; 255 the image: its directory and extent"] = (
        st4 == 0 and l4["flags"] & 8 and st255 == 0 and li["sector"] == STORE + 1 and li["sectors"] == 8
        and li["img_sector"] == STORE and li["img_sectors"] == 1 + nbytes // 512 and li["ddr"] == base)
    bad = {p: pool_list(p)[0] for p in (129, 200, 254)}
    facts["POOL LIST refused: 129, 200, 254"] = all(v == 1 for v in bad.values())
    notes["pool_list"] = {"9": l9, "7": l7, "4": l4, "255": li}

    # -- PUT: B (218 sectors) into 7, then A back, then A into 9 -------------------------------------
    meta_b = bytes(rng.randrange(256) for _ in range(META_ROOM))
    area_b = bytes(rng.randrange(256) for _ in range(SLAREA))
    dir_b = bytearray(dir0)
    dir_b[SM.NAMES_OFFSET:SM.NAMES_OFFSET + 8] = b"BKICK\0\0\0"
    dir_b = bytes(dir_b)
    sums_b = struct.pack(">128I", *range(1, 129))
    list_b = list_bytes(33, 5, 999, 3, sums_b, dir_b, meta_b, area_b)     # (another project's backup)
    backup_a = b"".join(read_sector(l7["sector"] + k) or b"" for k in range(l7["sectors"]))
    facts["READ of list 7 (10 sectors) == what is there"] = backup_a == list_a
    wlog.clear()
    b1 = put_list(7, list_b)
    log_b = list(wlog)
    copy1 = PL_LISTS + PL_SPAN * 15
    ui(2)
    st7b, l7b = pool_list(7)
    hdr = struct.unpack(">12I", disk[copy1][:48])
    facts["PUT 218 sectors into 7: copy 1, its header last, seq 2, p 7, this generation, == B"] = (
        b1[:3] == (0, 0, 0) and b1[3] == bytes([3]) + struct.pack("<IB", 2, 1)
        and [s_ for s_, _ in log_b] == list(range(copy1 + 1, copy1 + 218)) + [copy1]
        and hdr[2] == 7 and hdr[3] == 2 and hdr[4] == gen and on_disk(copy1 + 1, 217) == list_b[512:]
        and st7b == 0 and l7b["copy"] == 1 and l7b["seq"] == 2 and l7b["sectors"] == 218 and l7b["lflags"] == 3
        and ldir(7) == dir_b and on_disk(PL_LISTS + PL_SPAN * 14, 10) == list_a)
    notes["put_b"] = {"replies": [b1[0], b1[1], b1[2], (b1[3] or b"").hex()], "writes": len(log_b), "list": l7b}
    a2 = put_list(7, backup_a)
    ui(2)
    _, l7a = pool_list(7)
    facts["PUT A back into 7: copy 0, seq 3, A's directory"] = (
        a2[2] == 0 and l7a["copy"] == 0 and l7a["seq"] == 3 and ldir(7) == dir_a and l7a["sectors"] == 10)
    a9 = put_list(9, backup_a)
    ui(2)
    _, l9b = pool_list(9)
    facts["PUT A into 9 (it had none): its own list now"] = (
        a9[2] == 0 and l9b["flags"] & 0x06 == 0x02 and l9b["copy"] == 0 and ldir(9) == dir_a)
    # refusals
    ref = {"owner 4": put_list(4, backup_a)[0], "legacy 128": put_list(128, backup_a)[0],
           "length": put_list(7, backup_a + bytes(512))[0]}
    seq_before = pool_list(7)[1]["seq"]
    ref["crc"] = put_list(7, backup_a, crc=1)[2]
    torn = bytearray(backup_a)
    torn[1024 + 100] ^= 0xFF                       # the directory no longer checks against the header
    ref["part"] = put_list(7, bytes(torn))[2]
    wild = bytearray(dir_a)
    struct.pack_into("<I", wild, 8 + 16 * 5, base + SM.POOL_BYTES)    # slot 5: past the pool
    struct.pack_into("<I", wild, 8 + 16 * 5 + 4, 100)
    ref["entry"] = put_list(7, list_bytes(7, 1, gen, 0, sums, bytes(wild)))[2]
    ui(2)
    l7r = pool_list(7)[1]
    notes["refused"] = ref
    facts["PUT refused: the owner (4), the legacy list (1), a wrong length (1), CRC, a part, an entry (1)"] = (
        ref == {"owner 4": 4, "legacy 128": 1, "length": 1, "crc": 1, "part": 1, "entry": 1}
        and l7r["seq"] == seq_before and l7r["copy"] == 0 and ldir(7) == dir_a)

    # -- busy -------------------------------------------------------------------------------------
    busy = {}
    put("smp_er_lock", 1)
    busy["erase"] = read(STORE, 0)[0]
    put("smp_er_lock", 0)
    put("rec_state", 2)
    busy["recording"] = read(STORE, 0)[0]
    put("rec_state", 0)
    put("smp_pl_state", 2)
    busy["switch"] = read(STORE, 0)[0]
    busy["switch PUT"] = put_list(5, backup_a)[0]
    put("smp_pl_state", 0)
    sx(14, struct.pack("<BBII", 1, 5, len(backup_a), zlib.crc32(backup_a)))
    busy["PUT"] = read(STORE, 0)[0]
    sx(14, struct.pack("<BBII", 1, 5, 0, 0))       # (a BEGIN refused leaves the PUT: ended below)
    sx(14, bytes([3]))
    busy["after PUT"] = read(STORE, 0)[0]
    data = bytes(rng.randrange(256) for _ in range(3000))
    a_, b_ = 1, 0
    for x in data:
        a_ = (a_ + x) % 65521
        b_ = (b_ + a_) % 65521
    adl = b_ << 16 | a_
    st, r = sx(18, struct.pack("<IBBf", 1500, 1, 0, 1.0) + b"BACKUP ME")
    idx = struct.unpack_from("<I", r)[0] if st == 0 else -1
    busy["library send"] = read(STORE, 0)[0]
    for o in range(0, len(data), 512):
        sx(19, struct.pack("<I", o) + data[o:o + 512])
    est, _ = sx(20, struct.pack("<I", adl))
    busy["after"] = read(STORE, 0)[0]
    notes["busy"] = busy
    facts["busy (4): erase, recording, switch (READ and PUT), PUT, library send; 0 once gone"] = (
        busy == {"erase": 4, "recording": 4, "switch": 4, "switch PUT": 4, "PUT": 4, "after PUT": 0,
                 "library send": 4, "after": 0})

    # -- a library sample read back -------------------------------------------------------------
    st, e = sx(15, struct.pack("<H", idx))
    ok = False
    if st == 0 and len(e) == 66 and est == 0:
        start, frames = struct.unpack_from("<II", e, 2)
        nsec = struct.unpack_from("<I", e, 22)[0]
        frames_back = b"".join(read_sector(start + k) or b"" for k in range(nsec))
        ok = frames == 1500 and e[14] == 1 and frames_back[:3000] == data and nsec == 6
        notes["lib"] = {"idx": idx, "start": start, "sectors": nsec}
    facts["a library sample (lib-send) read back by ENTRY + READ: its bytes"] = ok
    facts["ENTRY of an empty entry refused"] = sx(15, struct.pack("<H", idx + 1))[0] == 1

    # -- a power cut after every sector of a PUT -----------------------------------------------------
    before = dict(disk)
    wlog.clear()
    pc = put_list(7, list_b)
    log_c = list(wlog)
    after = dict(disk)
    cuts = []
    for n in range(len(log_c) + 1):
        disk.clear()
        disk.update(before)
        for s_, d_ in log_c[:n]:
            for k in range(len(d_) // 512):
                disk[s_ + k] = d_[512 * k:512 * k + 512]
        reread(7)
        _, lc = pool_list(7)
        body = on_disk(lc["sector"] + 1, lc["sectors"] - 1) if lc else b""
        if lc and lc["copy"] == 0 and lc["seq"] == 3:
            got_ = "old" if body == list_a[512:] and ldir(7) == dir_a else "mix"
        elif lc and lc["copy"] == 1 and lc["seq"] == 4:
            got_ = "new" if body == list_b[512:] and ldir(7) == dir_b else "mix"
        else:
            got_ = "none"
        cuts.append((n, got_))
    disk.clear()
    disk.update(after)
    reread(7)
    want = [(n, "old") for n in range(len(log_c))] + [(len(log_c), "new")]
    notes["cuts"] = {"n": len(cuts), "put": [pc[0], pc[1], pc[2]], "bad": [c for c, w in zip(cuts, want) if c != w][:8]}
    facts[f"a power cut after each of the PUT's {len(log_c)} sectors: the old list whole, the new one whole at the end"] = (
        pc[2] == 0 and len(log_c) == 218 and cuts == want)

    # -- a whole-image send makes READ wait ---------------------------------------------------------
    st, _ = sx(8, struct.pack(">I", SM.DATA_OFFSET))
    facts["a whole-image send (BEGIN) makes READ answer 4"] = st == 0 and read(STORE, 0)[0] == 4
    every = [s_ for s_, _ in wlog]
    facts["every write of a PUT inside the lists' region"] = all(PL_SB <= s_ < PL_END for s_, _ in log_b + log_c)
    notes["counters"] = {"puts": long("smp_pl_puts"), "reads": long("smp_lr_reads"), "writes_seen": len(every)}
    uc.hook_del(hs)
    io.pop("log", None)
    disk.clear()
    return {"facts": facts, "notes": notes, "ok": all(facts.values())}
