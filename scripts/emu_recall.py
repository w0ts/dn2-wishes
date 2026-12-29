"""What an Overbridge Total Recall does to Wishes' own records (docs/design/system/recall-records.md): the proof of
its section 1, in the ColdFire emulator, on a build's own snapshot. Cases get and set are the gate's `recall*` steps
(ship_gate.py RECALL_STEPS); the others are run by hand.

    RECALL_CASE=a|b|c|d|e|f|g|h python -u scripts/emu_recall.py --root . --build BDIR --snapshot SNAP --syms SYMS.json --out DIR

The host is emu_waverider_menu.py's link16 step (the +Drive's sectors and the DSP played by Python), its `pools`
scenario replaced by `run` below. Everything else is stock's own code, entered as its callers enter it:

  SAVE      0x400402D8(project, slot, cb)   the serialiser, the slot's and the temp slot's write, the slot byte
  LOAD      0x40042E6E(project, slot, cb)   the read, the deserialiser, the activation, the temp slot, the slot byte
  RECALL    0x400403D6(project, image)      what Overbridge's SET 10 1d calls once the image is unpacked (0x400d70fa)
  POWER-ON  0x400bb3c0(0)                   the working image at 0x405ce96c into the live project

Only the project FILES are Python's: 0x400f6b2c (a cache entry to the +Drive) keeps the image it is given, 0x400f69fa
(a slot's image into the cache) gives it back. Stock's worker task does not run in a paused machine, so its two jobs
after a recall (the temp slot's write 0x40040190(project, 128), the working image's update 0x400e15f8) are called here.

Two projects: A (slot 7, live before the recall) and B (slot 5, whose image is recalled). Each has its own PERC sound
(type, PTCH and TYPE values), FILTER 2 record on a sound, chorus record on the kit, inserts, send page 2, tuning,
PERFORM and sample list.

Cases: a SAVE after the recall; b the settings' tail filled, power-off and on; c an edit under two seconds old; d a link
whose cell is missing; e the image's bytes that stock neither writes nor reads, filled; f which edits move stock's
"modified" byte; g stock's GET 20 1d and SET 10 1d through its own message parser, the packed image with data of ours
behind, before and inside its LZ4 frame; h an unpacked image 1 MB longer (stopped where the heap answers 0).
On a build of commit f52b9355 with DNFW_RECALL_TEST=1 (csrc/recalltest, the plugin test of section 7) only: t its GET and SET, the
trailer whole, missing, cut, shifted, changed, at both sizes, and every write of its code.
get: the firmware's own trailer, emu_recall_trailer.py; set: that trailer on another DN2, emu_recall_set.py (RECALL_GET: get.bin).
Both with sounds on lamps' machines, whose type byte differs between two DN2s: emu_recall_wide.py.
On either build: u stock's SET with other orders of the 50 messages, then ever larger messages; v its sender with them.
"""

from __future__ import annotations

import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "test"))

ACTIVE, NOW = 0x405CE899, 0x4058F8D4
UI_PATTERN = 0x42432A81
CHANNEL_STRIDE = 66_692                                     # (0x401330b0) Overbridge's channels: e0, then e1
MODIFIED, SET_MODIFIED = 0x405CE89A, 0x4003EBE2           # stock's "project changed" byte, its setter (project, 0 / 1)
GET_PROJECT = 0x4018AC5A
LIVE, LIVE_BYTES = 0x41219970, 18_977_747
WORK_IMAGE, IMAGE_BYTES = 0x405CE96C, 12_890_116
SAVE, SAVE_SLOT, LOAD, RECALL, POWER_ON, SERIALISE = 0x400402D8, 0x40040190, 0x40042E6E, 0x400403D6, 0x400BB3C0, 0x400E15F8
FILE_WRITE, FILE_READ, HEAP_NEW = 0x400F6B2C, 0x400F69FA, 0x40120544
CACHE = (0x42C72A80, 0x438BDA90)
WORKER, WORKER_STEP, WORKER_LOOP, WORKER_POST = 0x44648930, 0x400F2498, 0x400F24C4, 0x400F25F8   # its queue, one job run, (queue, name, function, done)
STATE_PUSH = 0x40133F1C                                   # Overbridge's state to the host
KIT0, SOUND0, SOUND = 0x4210D08C, 52, 1163
KIT_LINK = 11_403_776 + 10_416                            # kit 1's link in an image (csrc/wishes/item.c)
SETTINGS, SETTINGS_STORED = 0x42432A61, 12_836_864       # live, and in an image (1,024 B; our link at +544..557)
TAIL, TAIL_BYTES = 558, 466                               # what is left of it past the link
TYPE, WORDS = 0xDE, 0x14
PERC_T, PERC_PTCH, PERC_TYPE = int(os.environ.get("RECALL_PERC", "5")), 35, 38
CELL0, CELLS = 0x5D8000, 92160                           # the records' cells (csrc/include/dmove.h)
T_FLT2, T_CHORUS = 0x0015, 0x0101
INS, INS_MARK, TUNE, PERF = 0x5FF000, 0x5FF102, 0x6E0400, 0x6E0500
P = {
    "A": {"slot": 7, "ins": (3, 100, 10, 20, 30, 40, 50, 60), "ins_t": 1, "fxp": 11, "tune": (2, 2, 0x0005, -137),
          "perf": b"MACROA", "perc": (0x2100, 0x1500), "flt2": bytes(range(1, 21)), "chorus": b"\x00"},
    "B": {"slot": 5, "ins": (3, 77, 61, 51, 41, 31, 21, 11), "ins_t": 4, "fxp": 99, "tune": (9, 7, 0x8000, 250),
          "perf": b"MACROB", "perc": (0x4700, 0x6A00), "flt2": bytes(range(101, 121)), "chorus": b"\x01"},
}


from test_wishes_c import link_bytes                      # noqa: E402 -- the link's one Python spelling


def csum(b, a=1, c=0):
    for x in b:
        a = (a + x) & 0xFFFFFFFF
        c = (c + a) & 0xFFFFFFFF
    return ((c << 16) & 0xFFFFFFFF) ^ a


def ins_sector(p, seq, who, owner):
    """csrc/inserts/store.c's record: one insert, send page 2's sixteen values, its owner"""
    w = [0x444E3249, 1, p, seq] + [0] * 124
    body = bytearray(256)
    q = P[who]
    body[16 * q["ins_t"]:16 * q["ins_t"] + 8] = bytes(q["ins"])
    w[4:68] = struct.unpack(">64I", bytes(body))
    w[68] = csum(struct.pack(">68I", *w[:68])) ^ 0x494E5331
    v = struct.unpack(">4I", bytes([(q["fxp"] + k) & 0x7F for k in range(16)]))
    w[69:75] = [0x46585032, *v, (v[0] + 3 * v[1] + 5 * v[2] + 7 * v[3]) & 0xFFFFFFFF ^ 0x494E5331]
    w[75] = 0x4F574E00 | (owner & 0xFF)
    return struct.pack(">128I", *w)


def tune_sector(p, seq, who):
    t, root, mask, user0 = P[who]["tune"]
    b = bytearray(512)
    struct.pack_into(">4I4B", b, 0, 0x444E3254, 1, p, seq, t, root, mask >> 8, mask & 0xFF)
    struct.pack_into(">h", b, 20, user0)
    struct.pack_into(">I", b, 508, csum(b[:508]) ^ 0x54554E45)
    return bytes(b)


def perf_sector(p, seq, who):
    b = bytearray(512)
    struct.pack_into(">4I", b, 0, 0x444E3250, 1, p, seq)
    for m in range(8):
        q = 20 + 28 * m
        if m == 0:
            b[q:q + 6] = P[who]["perf"]
            b[q + 9] = 42
        for k in range(5):
            b[q + 10 + 3 * k] = 0xFF
    struct.pack_into(">I", b, 508, csum(b[:508]) ^ 0x50455246)
    return bytes(b)


def runs_of(flags, least=8):
    """[(first, last)] of FLAGS' non-zero stretches of at least LEAST bytes"""
    import re
    return [(x.start(), x.end() - 1) for x in re.finditer(rb"[^\0]{%d,}" % least, bytes(flags))]


def by_part(runs):
    """the stretches as {part: {(offset in its record, length): how many records}}"""
    parts = (("head", 0, 512, 1), ("pattern", 512, 89_088, 128), ("kit", 11_403_776, 10_752, 129),
             ("kits..settings", 12_790_784, 46_080, 1), ("settings", 12_836_864, 1_024, 1),
             ("song", 12_837_888, 3_072, 17), ("end", 12_890_112, 4, 1))
    out = {}
    for a, b in runs:
        for name, at, size, n in parts:
            for r in range(max(0, (a - at) // size), min(n, (b - at) // size + 1)):
                lo, hi = max(a, at + r * size), min(b, at + (r + 1) * size - 1)
                if lo <= hi:
                    key = f"{lo - at - r * size}+{hi - lo + 1}"
                    out.setdefault(name, {}).setdefault(key, 0)
                    out[name][key] += 1
    return {k: dict(sorted(v.items(), key=lambda x: -x[1])[:12]) for k, v in out.items()}


def room_case(m, uc, stock, recall, image, img, cb, facts, notes, say):
    from unicorn import UC_HOOK_MEM_READ
    # what the saver leaves alone: two fills, the bytes that keep both
    kept = []
    for fill in (0xA5, 0x5A):
        m.write(img, bytes([fill]) * IMAGE_BYTES)
        stock(SERIALISE, img, LIVE, 0, 0xFFFFFFFF, cb)
        got = bytes(m.read(img, IMAGE_BYTES))
        kept.append(got.translate(bytes(1 if x == fill else 0 for x in range(256))))
    unwritten = (int.from_bytes(kept[0], "big") & int.from_bytes(kept[1], "big")).to_bytes(IMAGE_BYTES, "big")
    notes["never written by the saver"] = by_part(runs_of(unwritten))
    say("never written", notes["never written by the saver"])
    # what the loader never reads
    unread = bytearray(b"\1" * IMAGE_BYTES)

    def rd(u, access, address, size, value, user):
        o = address - img
        unread[o:o + size] = bytes(size)
    h = uc.hook_add(UC_HOOK_MEM_READ, rd, begin=img, end=img + IMAGE_BYTES - 1)
    ok = recall(image)
    uc.hook_del(h)
    plain = bytes(m.read(LIVE, LIVE_BYTES))
    notes["never read by the loader"] = by_part(runs_of(bytes(unread)))
    say("never read", notes["never read by the loader"])
    # every candidate filled, the live project compared whole
    ranges = ([("settings", SETTINGS_STORED + 558, 466)]
              + [("kit", 11_403_776 + 10_752 * k + 10_430, 322) for k in range(129)]
              + [("song", 12_837_888 + 3_072 * k + 2_914, 158) for k in range(17)])
    facts["none of the candidate bytes is read by the loader"] = all(all(unread[a:a + n]) for _, a, n in ranges)
    same, left = [], {}
    for mul in (7, 13):
        full = bytearray(image)
        for _, a, n in ranges:
            full[a:a + n] = bytes(((mul * k + a) & 0xFF) | 1 for k in range(n))
        ok2 = recall(bytes(full))
        now = bytes(m.read(LIVE, LIVE_BYTES))
        diff = [k for k in range(0, LIVE_BYTES, 4096) if now[k:k + 4096] != plain[k:k + 4096]]
        bytes_off = [k + i for k in diff for i in range(4096) if now[k + i:k + i + 1] != plain[k + i:k + i + 1]]
        same.append((ok2, bytes_off[:40], len(bytes_off)))
        m.write(WORK_IMAGE, bytes(full))                     # the working image as a filled one, then stock's next save
        stock(SERIALISE, WORK_IMAGE, LIVE, 0, 0xFFFFFFFF, cb)
        after = bytes(m.read(WORK_IMAGE, IMAGE_BYTES))
        for name, a, n in ranges:
            left.setdefault(name, set()).add("kept" if after[a:a + n] == bytes(full[a:a + n])
                                             else "zero" if not any(after[a:a + n]) else "other")
    notes["live project: (recall ok, offsets that differ from the unfilled recall, how many)"] = same
    notes["after stock's next save of the project"] = {k: sorted(v) for k, v in left.items()}
    say("live differs at", same, "after a save", notes["after stock's next save of the project"])
    facts["all candidates filled (settings 466, kits 129 x 322, songs 17 x 158): the same live project but its random id"] = (
        ok == 1 and all(o == 1 and n <= 4 for o, _, n in same))


UNPACK_STEP = 0x4014FF5C                                     # stock's unpack loop: LZ4F_decompress has answered
UNPACK_DONE, SEND, NEW_DONE = 0x400D70C0, 0x40132EAE, 0x40120492     # SET after its unpack; the sender; the heap's return
OB_BASE, OB_PARSE, SESSION, PACK, FREE = 0x4018FBA2, 0x40132DD8, 0x4019EBB6, 0x4014FD2C, 0x40120550


def lz4_stored(body):
    """BODY as one LZ4 frame of stored blocks (what the sender's second packing makes, without packing)"""
    sys.path.insert(0, str(HERE.parent / "src"))
    from dnfw.wishes.record import xxh32
    desc = bytes((0x60, 0x40))
    out = [struct.pack("<I", 0x184D2204), desc, bytes([xxh32(desc, 0) >> 8 & 0xFF])]
    for k in range(0, len(body), 65536):
        b = body[k:k + 65536]
        out += [struct.pack("<I", len(b) | 0x80000000), b]
    return b"".join(out) + bytes(4)


def skippable(data, size=None):
    return struct.pack("<II", 0x184D2A57, len(data) if size is None else size) + data


def nothing_blocks(data):
    """DATA inside an LZ4 frame without a byte of output: per half byte one block of one byte 0x0N (no literals, the last
    sequence; the decoder does not look at N), 5 bytes each"""
    return b"".join(b"\x01\0\0\0" + bytes([n]) for b in data for n in (b >> 4, b & 15))


def sample_trailer(kind):
    """data of the trailer's size and kind (a model, not a real project): WORST every sound its own record of 390 B,
    REAL 512 sounds with 64 B, half of them the same as another"""
    import random
    r = random.Random(7)
    fields = ((0x10, 104), (0x11, 8), (0x13, 12), (0x14, 1), (0x15, 20), (0x16, 3), (0x17, 2), (0x18, 96), (0x19, 21),
              (0x1A, 77), (0x1B, 2)) if kind == "worst" else ((0x10, 8), (0x11, 8), (0x13, 12), (0x15, 20))
    n, extra = (2192, 10_240 + 32_768 + 294_912) if kind == "worst" else (256, 60 * 40)
    out = []
    for _ in range(n):
        rec = b"".join(struct.pack(">HH", t, m) + bytes(r.randrange(128) for _ in range(m)) for t, m in fields)
        out.append(struct.pack(">HBB", len(rec), 1, 0) + r.randbytes(8) + rec)
    return b"".join(out) + r.randbytes(460) + bytes(r.randrange(128) for _ in range(extra))


def trailer_case(m, uc, guest_call, proj, image, img, scratch, facts, notes, say, long_one, faults):
    """stock's GET 20 1d and SET 10 1d through its own message parser, the packed image followed by data of ours"""
    import hashlib
    from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0

    def call(fn, *a):
        guest_call(fn, *a, limit=4_000_000_000)
        return guest_call.returned["d0"]

    def words(at, n):
        return struct.unpack(f">{n}I", bytes(m.read(at, 4 * n)))
    channel = call(OB_BASE) + 4
    rx, session = channel + 66_632, call(SESSION)
    notes["channel"] = {"channel": hex(channel), "its handler": hex(words(rx + 56, 1)[0]), "session": hex(session)}
    sent, heap, unpacked, seen, sizes = [], [], [], [], []

    def on_send(u, address, size, user):
        a = words(u.reg_read(UC_M68K_REG_A7) + 4, 6)
        sent.append((a[1] & 0xFF, a[2] & 0xFF, bytes(m.read(a[4], a[5])) if a[5] else b""))

    def on_new(u, address, size, user):
        sizes.append(words(u.reg_read(UC_M68K_REG_A7) + 4, 1)[0])

    def on_new_done(u, address, size, user):
        heap.append((sizes.pop() if sizes else -1, u.reg_read(UC_M68K_REG_D0)))
        if long_one and heap[-1][1] == 0:
            u.emu_stop()

    def on_unpacked(u, address, size, user):
        a6, sp = u.reg_read(UC_M68K_REG_A6), u.reg_read(UC_M68K_REG_A7)
        _, first, last, _ = words(sp, 4)
        b, e, c = words(a6 - 1164, 3)
        seen.append(bytes(m.read(first, last - first)))
        unpacked.append({"bytes": e - b, "room": c - b, "the image": e > b and hashlib.sha256(
            bytes(m.read(b, min(e - b, IMAGE_BYTES)))).hexdigest() == want})
    uc.hook_add(UC_HOOK_CODE, on_send, begin=SEND, end=SEND)
    uc.hook_add(UC_HOOK_CODE, on_new, begin=0x401202C8, end=0x401202C8)
    uc.hook_add(UC_HOOK_CODE, on_new_done, begin=NEW_DONE, end=NEW_DONE)
    uc.hook_add(UC_HOOK_CODE, on_unpacked, begin=UNPACK_DONE, end=UNPACK_DONE)
    m.write(SEND, bytes.fromhex("70014e75"))
    m.flush()

    def feed(kind, cc, payload, outer_tail=b""):
        body, flag = (lz4_stored(payload) + outer_tail, 0x80000000) if len(payload) > 255 else (payload, 0)
        total, at = len(body), 0
        buf = scratch + 0x1000
        while True:
            part = body[at:at + 0x4000]
            m.write(buf, struct.pack(">BBIIIBBHIHH2x", 0xE0, 2, 1, 0, at, kind, cc, 0, total | flag, len(part),
                                     sum(body) & 0xFFFF) + part)
            call(OB_PARSE, rx, buf, 28 + len(part))
            at += len(part)
            if at >= total:
                return

    want = hashlib.sha256(image).hexdigest()
    m.write(WORK_IMAGE, image)
    call(FREE, img)                                          # the script's own 16 MB block: the DN2 has one in all
    work = [0]

    def on_block(u, address, size, user):
        work[0] += size
    h = uc.hook_add(UC_HOOK_BLOCK, on_block)
    feed(0x20, 0x1D, b"")
    uc.hook_del(h)
    got = [x for x in sent if x[:2] == (0x21, 0x1D)]
    if not got:
        raise RuntimeError(f"no answer to GET: {[(hex(a), hex(b), len(c)) for a, b, c in sent]}")
    packed = got[-1][2]
    notes["GET"] = {"packed image": len(packed), "first 7 bytes": packed[:7].hex(), "last 4": packed[-4:].hex(),
                    "code bytes run": work[0]}
    say("GET", notes["GET"])
    if not long_one:
        ctx, vec = channel + 4 + 1076, scratch + 0x800
        big = call(HEAP_NEW, IMAGE_BYTES)
        room = {}
        for mb in (8, 4, 2, 1):
            x = call(HEAP_NEW, mb << 20)
            room[f"{mb} MB"] = hex(x)
            if x:
                call(FREE, x)
        notes["beside a 16 MB block"] = {"block": hex(big), **room}
        if big:
            call(FREE, big)
        for kind in ("real", "worst"):
            t = sample_trailer(kind)
            src = call(HEAP_NEW, len(t))
            m.write(src, t)
            m.write(vec, bytes(12))
            work[0] = 0
            h = uc.hook_add(UC_HOOK_BLOCK, on_block)
            n = call(PACK, ctx, src, src + len(t), vec)
            uc.hook_del(h)
            notes[f"trailer {kind}"] = {"bytes": len(t), "packed by stock's own LZ4": n, "code bytes run": work[0]}
            call(FREE, src)
            call(FREE, words(vec, 1)[0])
            say(kind, notes[f"trailer {kind}"])
    ours = sample_trailer("real")
    zeros = struct.pack("<I", 65536 | 0x80000000) + bytes(65536)    # one stored block: 64 KB more, unpacked
    cases = {"plain": (packed, b""), "blocks that unpack to nothing": (packed[:-4] + nothing_blocks(ours) + bytes(4), b""), "skippable frame after": (packed + skippable(ours), b""),
             "worst-size skippable after": (packed + skippable(sample_trailer("worst")), b""),
             "plain bytes after": (packed + ours, b""), "a second image frame after": (packed + packed, b""),
             "skippable after, its size past the end": (packed + skippable(ours, 1 << 30), b""),
             "skippable after, cut": (packed + skippable(ours)[:-1000], b""),
             "skippable frame before": (skippable(ours) + packed, b""),
             "skippable in the outer layer": (packed, skippable(ours)), "plain, last": (packed, b"")}
    if long_one:
        cases = {"unpacked 1 MB longer": (packed[:-4] + zeros * 16 + bytes(4), b"")}
    out = {}
    loads, steps = [], []

    def on_step(u, address, size, user):                     # what LZ4F_decompress answers inside stock's unpack loop
        steps.append(hex(u.reg_read(UC_M68K_REG_D0)))
    uc.hook_add(UC_HOOK_CODE, on_step, begin=UNPACK_STEP, end=UNPACK_STEP)
    uc.hook_add(UC_HOOK_CODE, lambda *a: loads.append(1), begin=RECALL, end=RECALL)
    real = bytes(m.read(RECALL, 4))
    live = {}
    for name, (payload, tail) in cases.items():
        full = name in ("plain", "blocks that unpack to nothing")    # these load for real, the others stop at the loader's door
        m.write(RECALL, real if full else bytes.fromhex("70014e75"))
        m.flush()
        for x in (heap, unpacked, seen, loads, steps):
            x.clear()
        had = len(faults())
        m.write(session + 28, bytes([11]))
        feed(0x10, 0x1D, payload, tail)
        out[name] = {"sent bytes": len(payload), "unpacked": list(unpacked), "load called": len(loads),
                     "our bytes reach SET whole": bool(seen) and seen[-1] == payload,
                     "heap gave 0": [s for s, r in heap if r == 0], "largest asked": max((s for s, _ in heap), default=0),
                     "unpack steps": steps[-3:], "new faults": faults()[had:][:4], "session state after": m.read(session + 28, 1)[0]}
        if full:
            blob = bytearray(m.read(LIVE, LIVE_BYTES))
            live[name] = blob
        say(name, out[name])
    notes["SET"] = out
    if long_one:
        o = out["unpacked 1 MB longer"]
        facts["a longer unpacked image: the message and the 16 MB block are there, its growth asks for more and gets 0"] = (
            o["our bytes reach SET whole"] is False and len(o["heap gave 0"]) == 1 and o["heap gave 0"][0] > IMAGE_BYTES
            and any(n == IMAGE_BYTES and at for n, at in heap))
        return
    good = {"bytes": IMAGE_BYTES, "room": IMAGE_BYTES, "the image": True}
    loads_it = ("plain", "blocks that unpack to nothing", "plain, last")
    facts["SET loads the image when the frame ends the message, blocks without output inside it included"] = all(
        out[n]["unpacked"] == [good] and out[n]["load called"] == 1 and out[n]["session state after"] == 2
        and not out[n]["new faults"] for n in loads_it)
    rest = [n for n in cases if n not in loads_it]
    facts["anything beside the frame: no load, no write out of place, the session still waits in state 11"] = all(
        not any(u["bytes"] for u in out[n]["unpacked"]) and out[n]["load called"] == 0
        and out[n]["session state after"] == 11 and not out[n]["new faults"] for n in rest)
    facts["what follows the frame reaches SET whole, for a hook of ours to read"] = all(
        out[n]["our bytes reach SET whole"] for n in cases if "after" in n)
    a, b = live["plain"], live["blocks that unpack to nothing"]
    diff = [k for k in range(LIVE_BYTES) if a[k] != b[k]] if a != b else []
    notes["live project, plain against with hidden blocks: bytes that differ"] = (len(diff), diff[:8])
    facts["the live project is the same with and without the hidden blocks (its random id aside)"] = len(diff) <= 4


def lz4_unpack(b):
    """an LZ4 frame of linked blocks (stock's: no sums, no content size), unpacked here"""
    def longer(n, at):                                       # a length of 15 goes on until a byte that is not 255
        more = n == 15
        while more:
            n, more, at = n + b[at], b[at] == 255, at + 1
        return n, at
    out, at = bytearray(), 7
    while True:
        size = struct.unpack_from("<I", b, at)[0]
        at += 4
        if not size:
            return bytes(out)
        end = at + (size & 0x7FFFFFFF)
        if size >> 31:
            out += b[at:end]
            at = end
        while at < end:
            token = b[at]
            at += 1
            n, at = longer(token >> 4, at)
            out += b[at:at + n]
            at += n
            if at >= end:
                break
            back = b[at] | b[at + 1] << 8
            at += 2
            n, at = longer(token & 15, at)
            for _ in range(n + 4):
                out.append(out[-back])


def plugin_test_case(m, uc, guest_call, syms, proj, image, img, scratch, facts, notes, say, faults):
    """csrc/recalltest in the build: GET 20 1d and SET 10 1d through stock's own message parser"""
    import bisect
    import hashlib
    import re
    import zlib
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
    from unicorn.m68k_const import UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC
    from dnfw.mods import waverider as W

    syms = {**W.SPEC["c_text_symbols"], **syms}              # (lc_msg_poll is in no layout)

    def call(fn, *a):
        guest_call(fn, *a, limit=4_000_000_000)
        return guest_call.returned["d0"]

    def words(at, n):
        return struct.unpack(f">{n}I", bytes(m.read(at, 4 * n)))

    def u32(name):
        return words(syms[name], 1)[0]
    channel = call(OB_BASE) + 4
    rx, session = channel + 66_632, call(SESSION)
    sent, unpacked, loads, stacks, news, vain, refuse = [], [], [], [], [], [], [0]

    def on_send(u, address, size, user):
        a = words(u.reg_read(UC_M68K_REG_A7) + 4, 6)
        sent.append((a[1] & 0xFF, a[2] & 0xFF, bytes(m.read(a[4], a[5])) if a[5] else b""))

    def on_new(u, address, size, user):
        stacks.append(words(u.reg_read(UC_M68K_REG_A7) + 4, 1)[0])

    def on_new_done(u, address, size, user):
        n = stacks.pop() if stacks else -1
        if refuse[0] and n == refuse[0]:
            u.reg_write(UC_M68K_REG_D0, 0)                   # a heap with no such block, as operator new says it
            refuse[0] = 0
        news.append((n, u.reg_read(UC_M68K_REG_D0)))
        if not news[-1][1] and not loads:                    # (during a load stock itself asks five times in vain)
            vain.append(n)

    def on_unpacked(u, address, size, user):
        b, e = words(u.reg_read(UC_M68K_REG_A6) - 1164, 2)
        unpacked.append((e - b, hashlib.sha256(bytes(m.read(b, min(e - b, IMAGE_BYTES)))).hexdigest()))
    for fn, at in ((on_send, SEND), (on_new, 0x401202C8), (on_new_done, NEW_DONE), (on_unpacked, UNPACK_DONE)):
        uc.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)
    uc.hook_add(UC_HOOK_CODE, lambda *a: loads.append(1), begin=RECALL, end=RECALL)
    send_code = bytes(m.read(SEND, 4))
    m.write(SEND, bytes.fromhex("70014e75"))
    m.flush()

    # every write of our code (by its program counter), while WATCH is on
    text = W.SPEC["c_text_symbols"]
    starts = sorted({*text.values(), *(hi for _lo, hi in W.c_code_ranges())})   # (cfcold) each half's end
    ours = sorted((text[n], starts[bisect.bisect(starts, text[n])]) for n in text if n.startswith("rcl_"))
    lows, writes, entry = [a for a, _ in ours], [], []
    for name in ("rcl_get", "rcl_set"):
        uc.hook_add(UC_HOOK_CODE, lambda u, *_: entry.append(
            (u.reg_read(UC_M68K_REG_A7), words(u.reg_read(UC_M68K_REG_A7) + 16, 1)[0])), begin=syms[name], end=syms[name])

    def on_write(u, access, address, size, value, user):
        pc = u.reg_read(UC_M68K_REG_PC)
        k = bisect.bisect(lows, pc) - 1
        if k >= 0 and pc < ours[k][1]:
            writes.append((address, size))

    def watched(fn, *a):
        writes.clear()
        entry.clear()
        h = uc.hook_add(UC_HOOK_MEM_WRITE, on_write)
        try:
            fn(*a)
        finally:
            uc.hook_del(h)
        sp, vector = entry[0]                                # the message task's stack, as our code was entered
        data = [(syms[n], 24 if n == "rcl_text" else 4) for n in syms if n.startswith("rcl_") and n not in text]
        lo, hi = min(a for a, _ in data), max(a + n for a, n in data)
        kinds = {"stack": 0, "own state": 0, "mark": 0, "stock's vector": 0, "stack depth": 0}
        left = []
        for at, n in writes:
            if lo - 64 <= at and at + n <= hi + 64:          # (its few private words lie beside the named ones)
                kinds["own state"] += n
            elif WORK_IMAGE + SETTINGS_STORED + TAIL <= at and at + n <= WORK_IMAGE + SETTINGS_STORED + TAIL + 16:
                kinds["mark"] += n
            elif vector <= at and at + n <= vector + 12:     # (stock's own vector, the call's fourth argument)
                kinds["stock's vector"] += n
            elif sp - 0x400 <= at and at + n <= sp:          # (below the return address: our own frames)
                kinds["stack"] += n
                kinds["stack depth"] = max(kinds["stack depth"], sp - at)
            else:
                left.append((at, n))
        return kinds, left

    def feed(kind, cc, payload):
        body, flag = (lz4_stored(payload), 0x80000000) if len(payload) > 255 else (payload, 0)
        total, at = len(body), 0
        while True:
            part = body[at:at + 0x4000]
            m.write(scratch + 0x1000, struct.pack(">BBIIIBBHIHH2x", 0xE0, 2, 1, 0, at, kind, cc, 0, total | flag,
                                                  len(part), sum(body) & 0xFFFF) + part)
            call(OB_PARSE, rx, scratch + 0x1000, 28 + len(part))
            at += len(part)
            if at >= total:
                return

    def text_now():
        return bytes(m.read(syms["rcl_text"], 24)).split(b"\0")[0].decode("latin-1")

    def get():
        sent.clear()
        feed(0x20, 0x1D, b"")
        return [x for x in sent if x[:2] == (0x21, 0x1D)][-1][2]

    def frame_length(b):
        at = 7
        while True:
            n = struct.unpack_from("<I", b, at)[0]
            at += 4
            if not n:
                return at
            at += n & 0x7FFFFFFF

    def line(k):
        out = [16 * k]
        for w in (1, 2, 3):
            x = ((4 * k + w) * 2654435761 + 0x9E3779B9) & 0xFFFFFFFF
            x = (x ^ x >> 15) * 2246822519 & 0xFFFFFFFF
            out.append(x ^ x >> 13)
        return struct.pack(">4I", *out)

    def frame(packed, size):                                 # the trailer as it should be, made here
        body = b"".join(line(k) for k in range((size - 32) // 16))
        return (struct.pack("<II", 0x184D2A57, size - 8) + b"RTST"
                + struct.pack(">5I", size, zlib.crc32(packed), zlib.crc32(body), len(body), 0) + body)
    marked = bytearray(image)
    at = SETTINGS_STORED + TAIL
    marked[at:at + 16] = struct.pack(">4I", 0x52544D4B, 1, ~0x52544D4B & 0xFFFFFFFF, 0xA5C3F00F)
    shas = {hashlib.sha256(bytes(marked)).hexdigest(): "ours", hashlib.sha256(image).hexdigest(): "stock's"}

    m.write(WORK_IMAGE, image)
    call(FREE, img)                                          # the script's own 16 MB block: the DN2 has one in all
    site = bytes(m.read(0x400D6176, 6))                      # stock's own GET: its packer call put back for this one
    m.write(0x400D6176, bytes.fromhex("4eb940133c14"))
    m.flush()
    stock_made = get()
    m.write(0x400D6176, site)
    m.flush()
    facts["stock's own GET: one whole LZ4 frame and nothing behind it, no code of ours run"] = (
        stock_made[:4] == bytes.fromhex("04224d18") and frame_length(stock_made) == len(stock_made)
        and u32("rcl_gets") == 0)
    real = bytes(m.read(RECALL, 4))
    ui = bytes(m.read(UI_PATTERN, 4))

    # -- GET -------------------------------------------------------------------------------------------------------
    got, had = {}, len(faults())
    news.clear()
    small = []
    m.write(UI_PATTERN, struct.pack(">I", 0))
    kinds, left = watched(lambda: small.append(get()))
    got["small"] = small[0]
    block = [(a, k) for k, a in news if k == len(small[0])]
    inside = sum(k for a, k in left if block and block[0][0] <= a and a + k <= block[0][0] + len(small[0]))
    notes["GET writes of our code"] = {**kinds, "its block": inside, "elsewhere": len(left) - sum(
        1 for a, k in left if block and block[0][0] <= a and a + k <= block[0][0] + len(small[0]))}
    notes["GET writes left over"] = [(hex(a), k) for a, k in left
                                     if not (block and block[0][0] <= a and a + k <= block[0][0] + len(small[0]))][:8]
    say("left over", notes["GET writes left over"], "entry", [hex(x) for x, _ in entry], "block", [hex(b[0]) for b in block])
    say("GET writes", notes["GET writes of our code"], "message", len(small[0]), "box", text_now())
    facts["GET: our code wrote its own block whole and nothing outside block, mark, stack and its state"] = (
        inside == len(small[0]) and notes["GET writes of our code"]["elsewhere"] == 0 and kinds["mark"] == 32)
    said = [text_now()]
    facts["GET leaves stock's working image as it was"] = bytes(m.read(WORK_IMAGE, IMAGE_BYTES)) == image
    m.write(UI_PATTERN, struct.pack(">I", 112))
    m.write(syms["rcl_text"], bytes(24))
    got["large"] = get()
    said.append(text_now())
    cut = {k: frame_length(v) for k, v in got.items()}
    facts["GET's answer: the packed image, then the frame as Python makes it, at both sizes"] = all(
        got[k][cut[k]:] == frame(got[k][:cut[k]], n) for k, n in (("small", 22_336), ("large", 1_219_584)))
    facts["GET says SENT and the size"] = said == ["SENT 22336 B", "SENT 1219584 B"]
    m.write(UI_PATTERN, struct.pack(">I", 0))
    refuse[0] = cut["small"] + 22_336
    none = get()
    facts["no memory at GET: stock's answer without the frame, and the box says so"] = (
        none == got["small"][:cut["small"]] and text_now() == "NOT SENT: NO MEMORY")
    facts["GET: no new fault"] = len(faults()) == had

    # -- SET -------------------------------------------------------------------------------------------------------
    p, c = got["small"], cut["small"]

    def flip(b, k):
        b = bytearray(b)
        b[k] ^= 0x01
        return bytes(b)
    first_block = 11 + 100                                   # inside the packed image's first block
    cases = {                                                # what comes back, the words, the image stock then loads
        "stock's own answer": (stock_made, "MISSING 0 B, NO MARK", "stock's"),
        "whole": (p, "WHOLE 22336 B", "ours"),
        "whole, the large one": (got["large"], "WHOLE 1219584 B", "ours"),
        "missing": (p[:c], "MISSING 0 B, MARK OK", "ours"),
        "cut by 1,000": (p[:-1000], "DAMAGED 21336 B", "ours"),
        "cut by 1": (p[:-1], "DAMAGED 22335 B", "ours"),
        "5 bytes left": (p[:c + 5], "DAMAGED 5 B", "ours"),
        "one byte changed in the pattern": (flip(p, c + 12_345), "DAMAGED 22336 B", "ours"),
        "one byte changed in the last line": (flip(p, len(p) - 1), "DAMAGED 22336 B", "ours"),
        "one byte changed in the head": (flip(p, c + 21), "DAMAGED 22336 B", "ours"),
        "shifted by one byte": (p[:c + 5000] + b"\0" + p[c + 5000:], "DAMAGED 22337 B", "ours"),
        "the image cut": (p[:c - 1000], "IMAGE CUT, NO RECALL", None),
        "one byte of the image changed": (flip(p, first_block), None, None),
        "whole again": (p, "WHOLE 22336 B", "ours")}
    out, live, bad = {}, {}, []
    for name, (payload, want, loaded) in cases.items():
        full = name in ("stock's own answer", "whole")       # these two load for real, the others stop at the loader's door
        m.write(RECALL, real if full else bytes.fromhex("70014e75"))
        m.flush()
        unpacked.clear()
        loads.clear()
        m.write(session + 28, bytes([11]))
        had = len(faults())
        spill = None
        if name in ("whole again", "cut by 1,000", "the image cut"):
            kinds, left = watched(feed, 0x10, 0x1D, payload)
            spill = len(left)
            say(name, "writes", kinds, "left over", [(hex(a), k) for a, k in left[:8]])
        else:
            feed(0x10, 0x1D, payload)
        state = m.read(session + 28, 1)[0]
        o = out[name] = {"words": text_now(), "result": u32("rcl_result"), "got": u32("rcl_got"), "loads": len(loads),
                         "image": [shas.get(h, "another") if n else "nothing" for n, h in unpacked], "state": state,
                         "first wrong line": u32("rcl_bad_at"), "wrong lines": u32("rcl_bad_lines"),
                         "writes elsewhere": spill, "new faults": len(faults()) - had}
        say(name, o)
        if full:
            live[name] = bytes(m.read(LIVE, LIVE_BYTES))
        good = not o["new faults"] and not spill
        if loaded:
            good = good and o["image"] == [loaded] and o["loads"] == 1 and state == 2 and o["words"] == want
        elif want:
            good = good and o["image"] == ["nothing"] and o["loads"] == 0 and state == 11 and o["words"] == want
        else:                                                # LZ4 has no sum: stock loads what it unpacks, or nothing
            good = good and o["words"] in ("IMAGE BYTES CHANGED", "IMAGE BAD, NO RECALL")
        if not good:
            bad.append(name)
    notes["SET, the plugin test"] = out
    facts["SET: every case says its words and loads as stock does (or, the image cut, nothing)"] = not bad
    notes["SET cases that failed"] = bad
    a, b = live["stock's own answer"], live["whole"]
    diff = [k for k in range(LIVE_BYTES) if a[k] != b[k]] if a != b else []
    notes["live project, stock's answer against ours: bytes that differ"] = (len(diff), diff[:8])
    facts["the live project: the same from stock's answer and from ours (its random id aside)"] = len(diff) <= 4

    # -- the order of messages Elektron's plugin sends (its capture of 2026-12-18), stock's sender running for real --
    wire, rx1 = [], rx + CHANNEL_STRIDE                      # its messages start with e1: Overbridge's second channel

    def on_wire(u, address, size, user):                     # the sender's two writes of a piece: its head, its bytes
        _, at, n = words(u.reg_read(UC_M68K_REG_A7), 3)
        wire.append(bytes(m.read(at, n)))
    sender = {0x40133026: "7001", 0x4013303E: "7001", 0x40133052: "7001",      # the USB queue's calls: moveq #1,%d0
              0x40133354: "203c000004004e75", 0x401330C8: "4e754e71"}          # its room: 1,024 B; its flush: nothing
    kept = {at: bytes(m.read(at, len(code) // 2)) for at, code in sender.items()}
    hooks = [uc.hook_add(UC_HOOK_CODE, on_wire, begin=at, end=at) for at in (0x40133026, 0x4013303E)]
    m.write(SEND, send_code)
    m.write(RECALL, real)
    for at, code in sender.items():
        m.write(at, bytes.fromhex(code))
    m.flush()

    def tell(*messages):                                     # -> what the DN2 sent: (class, state or None)
        sent.clear()
        for kind, cc, payload in messages:
            if kind == 0x10:                                 # the packed object, in the plugin's pieces of 995 B
                for k in range(0, len(payload), 995):
                    part = payload[k:k + 995]
                    m.write(scratch + 0x1000, struct.pack(">BBIIIBBHIHH2x", 0xE1, 2, 1, 0xFFFFFFFF, k, kind, cc, 0,
                                                          len(payload) | 0x80000000, len(part), sum(payload) & 0xFFFF)
                            + part)
                    call(OB_PARSE, rx1, scratch + 0x1000, 28 + len(part))
            else:
                m.write(scratch + 0x1000, struct.pack(">BBIIIBBHIHH2x", 0xE1, 2, 1, 0xFFFFFFFF, 0, kind, cc, 0,
                                                      len(payload), len(payload), sum(payload) & 0xFFFF) + payload)
                call(OB_PARSE, rx1, scratch + 0x1000, 28 + len(payload))
        return [f"{a:02x} {b:02x}" + (f" {c[-1]}" if (a, b) == (0x30, 0x2B) else "")
                for a, b, c in sent if b in (0x1D, 0x2B, 0x2C)]      # (a load also says 30 1a, 30 0e, 30 26)

    def outer():                                             # the last 21 1d on the wire, its pieces joined
        out, k = b"", 0
        while k + 1 < len(wire):
            head, part = wire[k], wire[k + 1]
            if head[14:16] == b"\x21\x1d":
                out = (out if int.from_bytes(head[10:14], "big") else b"") + part
            k += 2
        return out
    ident = bytes.fromhex("2a36c844")
    zeros, order, right = bytes(8), {}, []
    for name, pattern, size in (("small", 0, 22_336), ("large", 112, 1_219_584)):
        m.write(UI_PATTERN, struct.pack(">I", pattern))
        had = len(faults())
        vain.clear()
        loads.clear()
        wire.clear()
        copied = tell((0x50, 0, b"\4" + ident), (0x20, 0x2C, zeros), (0x50, 0, b"\x0c" + bytes(4)), (0x20, 0x1D, zeros))
        on_wire_ = outer()
        inner = lz4_unpack(on_wire_)
        cut_ = frame_length(inner)
        saved = tell((0x50, 0, b"\x0c" + ident), (0x20, 0x1D, zeros))
        unpacked.clear()
        loads.clear()
        m.write(syms["rcl_text"], bytes(24))
        opened = tell((0x50, 0, b"\7" + ident))
        back = tell((0x50, 0, b"\4" + ident), (0x20, 0x2C, zeros), (0x50, 0, b"\x0b" + bytes(4)), (0x10, 0x1D, on_wire_))
        o = order[name] = {"copy": copied, "save": saved, "reopen": opened, "SET": back, "wire": len(on_wire_),
                           "inner": len(inner), "trailer": len(inner) - cut_, "words": text_now(), "loads": len(loads),
                           "state": m.read(session + 28, 1)[0], "refused by the heap": list(vain),
                           "new faults": len(faults()) - had}
        say("the plugin's order,", name, o)
        right.append(inner[cut_:] == frame(inner[:cut_], size) and o["words"] == f"WHOLE {size} B" and len(loads) == 1
                     and o["state"] == 2 and not o["refused by the heap"] and not o["new faults"]
                     and copied == ["30 2c", "30 2b 6", "21 2c", "30 2b 12", "21 1d", "30 2b 2"]
                     and saved == ["30 2b 12", "21 1d", "30 2b 2"] and opened == ["30 2b 8"]
                     and back == ["30 2c", "30 2b 6", "21 2c", "30 2b 11", "30 2b 2"])
    notes["the plugin's order"] = order
    facts["the plugin's own order, stock's sender for real: the trailer in the inner layer, back WHOLE, states as captured"] = (
        all(right))
    for at, code in kept.items():
        m.write(at, code)
    for h in hooks:
        uc.hook_del(h)
    m.write(SEND, bytes.fromhex("70014e75"))
    m.write(UI_PATTERN, struct.pack(">I", 0))
    m.flush()
    feed(0x50, 0, b"\x0b" + bytes(4))
    feed(0x10, 0x1D, p)                                      # (the small one again, for the box)

    # -- the box on the screen -------------------------------------------------------------------------------------
    words_ = re.findall(r"(\d+)(?=,)", re.sub(r"/\*.*?\*/", "", (HERE.parent / "csrc/livectl/glyphw.h").read_text()
                                           .split("{", 1)[1], flags=re.S))
    width = [int(x) for x in words_]
    said = [o["words"] for o in out.values()] + ["IMAGE BYTES CHANGED", "IMAGE BAD, NO RECALL", "NOT SENT: NO MEMORY",
                                                "SENT 1219584 B"]
    wide = {t: sum(2 if ch == " " else width[ord(ch) - 0x21] + 1 for ch in t) - 1 for t in said}
    notes["the box's texts, pixels"] = wide
    facts["every text fits the box (20 characters, 122 pixels)"] = max(wide.values()) <= 122 and max(map(len, said)) <= 20
    up = m.read(syms["lc_msg_up"], 1)[0]
    call(syms["lc_msg_poll"], scratch + 0x100, 0)
    shown = m.read(syms["lc_msg_up"], 1)[0]
    m.write(syms["lc_msg_up"], b"\0")                        # another window took it down
    before = text_now()
    m.write(NOW, struct.pack(">I", (words(NOW, 1)[0] + 800) & 0xFFFFFFFF))
    call(syms["rcl_poll"])
    call(syms["lc_msg_poll"], scratch + 0x100, 0)
    again = m.read(syms["lc_msg_up"], 1)[0]
    facts["the result is up after a UI pass, and comes back when something took it down"] = (
        shown == 1 and again == 1 and before == "WHOLE 22336 B")
    notes["box"] = {"before the pass": up, "after it": shown, "taken down, then": again}
    sent_before = text_now()
    get()
    facts["a GET after the result does not replace it"] = text_now() == sent_before
    m.write(UI_PATTERN, ui)


def transfer_case(m, uc, guest_call, image, img, scratch, facts, notes, say, faults, way):
    """stock's own limits and command orders. u: SET of ever larger messages until the heap has no block, after the orders
    of the 50 messages; v: the sender with ever larger objects"""
    import random
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0

    def call(fn, *a):
        guest_call(fn, *a, limit=8_000_000_000)
        return guest_call.returned["d0"]

    def words(at, n):
        return struct.unpack(f">{n}I", bytes(m.read(at, 4 * n)))
    channel = call(OB_BASE) + 4
    rx, session = channel + CHANNEL_STRIDE + 66_632, call(SESSION)      # the plugin's: messages with e1
    notes["channel"] = {"type byte": m.read(rx, 1).hex(), "its handler": hex(words(rx + 56, 1)[0])}
    stacks, news, vain, sent, loads, whole, wire = [], [], [], [], [], [], []

    def on_new_done(u, address, size, user):
        news.append((stacks.pop() if stacks else -1, u.reg_read(UC_M68K_REG_D0)))
        if not news[-1][1] and not loads:                    # stock does not look: it would write to address 0
            vain.append(news[-1][0])                         # (during a load it asks five times in vain, unharmed)
            u.emu_stop()

    def on_send(u, address, size, user):
        a = words(u.reg_read(UC_M68K_REG_A7) + 4, 6)
        sent.append((a[1] & 0xFF, a[2] & 0xFF, bytes(m.read(a[4], a[5])) if a[5] else b""))

    def on_unpacked(u, address, size, user):
        b, e = words(u.reg_read(UC_M68K_REG_A6) - 1164, 2)
        whole.append(e - b == IMAGE_BYTES)

    def on_wire(u, address, size, user):
        _, at, n = words(u.reg_read(UC_M68K_REG_A7), 3)
        wire.append(bytes(m.read(at, n)))
    for fn, at in ((lambda u, *_: stacks.append(words(u.reg_read(UC_M68K_REG_A7) + 4, 1)[0]), 0x401202C8),
                   (on_new_done, NEW_DONE), (on_send, SEND), (on_unpacked, UNPACK_DONE),
                   (lambda *_: loads.append(1), RECALL), (on_wire, 0x40133026), (on_wire, 0x4013303E)):
        uc.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)
    for at, code in {0x40133026: "7001", 0x4013303E: "7001", 0x40133052: "7001",      # (as in the plugin test's case)
                     0x40133354: "203c000004004e75", 0x401330C8: "4e754e71"}.items():
        m.write(at, bytes.fromhex(code))
    m.write(WORK_IMAGE, image)
    call(FREE, img)
    m.flush()
    r = random.Random(20261218)

    def tell(*messages):
        sent.clear()
        for kind, payload in messages:
            packed = 0x80000000 if len(payload) > 255 else 0
            total = sum(payload) & 0xFFFF
            for k in range(0, len(payload), 0x8000):
                part = payload[k:k + 0x8000]
                m.write(scratch + 0x1000, struct.pack(">BBIIIBBHIHH2x", 0xE1, 2, 1, 0xFFFFFFFF, k, *kind, 0,
                                                      len(payload) | packed, len(part), total) + part)
                call(OB_PARSE, rx, scratch + 0x1000, 28 + len(part))
                if vain:
                    return None
        return [f"{a:02x} {b:02x} {c.hex()}".strip() if len(c) < 256 else f"{a:02x} {b:02x} ({len(c):,} B)"
                for a, b, c in sent]
    if way == "send":
        table = {}
        for mib in (1.5, 2.5, 3.9, 4.1, 5, 6, 7.5, 8.5, 10, 12, 15):
            n = int(mib * 1048576)
            news.clear()
            wire.clear()
            src = call(HEAP_NEW, n)
            if not src:
                table[n] = "no block for the object itself"
                break
            data = r.randbytes(n)
            m.write(src, data)
            news.clear()
            ok = call(SEND, channel + CHANNEL_STRIDE + 4, 0x21, 0x1D, 0, src, n, 0xFFFFFFFF)
            zero = [k for k, a in news if not a]
            heads = wire[0::2]
            total = int.from_bytes(heads[0][18:22], "big") & 0x7FFFFFFF if heads else 0
            body = b"".join(wire[1::2])
            joined, same = len(body), not zero and lz4_unpack(body) == data
            table[n] = {"answer": ok & 0xFF, "on the wire": joined, "unpacks to what was sent": same, "length field": total, "pieces": len(heads),
                        "last offset": int.from_bytes(heads[-1][10:14], "big") if heads else 0, "refused": zero}
            say("send", n, table[n])
            if zero:
                break
            call(FREE, src)
        notes["the sender"] = table
        good = [v for v in table.values() if isinstance(v, dict) and not v["refused"]]
        facts["the sender: the 32-bit length is the bytes sent, past 65,535 too"] = bool(good) and all(
            v["unpacks to what was sent"] and v["on the wire"] == v["length field"] > 65_535 and v["last offset"] < v["length field"] for v in good)
        return
    # -- the orders of the 50 messages ------------------------------------------------------------------------------
    zeros, ident = bytes(8), bytes.fromhex("2a36c844")
    get, put = ((0x20, 0x1D), zeros), None
    four = ((0x50, 0), b"\4" + ident), ((0x20, 0x2C), zeros)
    tell(get)
    inner = [c for a, b, c in sent if (a, b) == (0x21, 0x1D)][-1]
    inner = inner[:len(inner) - 22_336] if inner[-22_336:][8:12] == b"RTST" else inner
    put = ((0x10, 0x1D), lz4_stored(inner))
    orders = {"GET as the plugin does": (*four, ((0x50, 0), b"\x0c" + bytes(4)), get), "GET alone": (get,),
              "50 0c, GET": (((0x50, 0), b"\x0c" + bytes(4)), get),
              "SET as the plugin does": (*four, ((0x50, 0), b"\x0b" + bytes(4)), put),
              "50 0b, SET": (((0x50, 0), b"\x0b" + bytes(4)), put), "SET alone": (put,)}
    out, live = {}, {}
    for name, messages in orders.items():
        m.write(0x405CE89C, bytes.fromhex("11223344"))       # the live project's id, as 21 2c answers it
        m.write(session + 28, b"\1")
        m.write(session + 32, bytes(4))
        for x in (news, loads, whole):
            x.clear()
        had = len(faults())
        answers = tell(*messages)
        out[name] = {"the DN2 sends": answers, "loads": len(loads), "state": m.read(session + 28, 1)[0],
                     "the project's id": m.read(0x405CE89C, 4).hex(), "the session's id": m.read(session + 32, 4).hex(),
                     "new faults": len(faults()) - had}
        if put in messages:
            live[name] = bytes(m.read(LIVE, LIVE_BYTES))
        say(name, out[name])
    notes["orders"] = out
    a, b = live["SET as the plugin does"], live["50 0b, SET"]
    diff = [k for k in range(LIVE_BYTES) if a[k] != b[k]] if a != b else []
    notes["live project, the plugin's SET against 50 0b + SET: bytes that differ"] = (len(diff), diff[:8])
    facts["GET answers without any 50; SET loads after 50 0b alone and not without it"] = (
        all(any(x.startswith("21 1d") for x in out[k]["the DN2 sends"]) for k in out if "GET" in k)
        and [out[k]["loads"] for k in out if "SET" in k] == [1, 1, 0])
    # -- how large a message SET takes ------------------------------------------------------------------------------
    m.write(RECALL, bytes.fromhex("70014e75"))               # (the loader itself: its door only)
    m.flush()
    table = {}
    for size in (0, 1_500_000, 2_090_000, 2_105_000, 2_900_000, 4_000_000, 6_000_000):      # (around 2 MiB: a heap block)
        payload = inner + skippable(r.randbytes(size - len(inner))) if size else inner
        for x in (news, loads, whole):
            x.clear()
        m.write(session + 28, bytes([11]))
        body = lz4_stored(payload)
        done = tell(((0x10, 0x1D), body)) is not None
        table[len(body)] = {"unpacked whole": whole[-1:] == [True], "loads": len(loads), "state": m.read(session + 28, 1)[0],
                            "receive buffer kept": words(rx + 12, 1)[0] - words(rx + 4, 1)[0],
                            "refused": list(vain), "ran to its end": done}
        say("SET of", len(body), table[len(body)])
        if vain:
            break
    notes["the receiver"] = table
    facts["the receiver: messages past 65,535 B arrive whole and load"] = all(
        v["loads"] == 1 and v["state"] == 2 for v in table.values() if not v["refused"]) and len(table) > 2


def run(cx):
    """the replaced `pools` scenario: -> {"facts", "notes", "ok"}"""
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0
    import emu_pools as EP

    m, call, long, period = cx["machine"], cx["call"], cx["long"], cx["period"]
    disk, pool, dsp, syms, guest_call = cx["disk"], cx["pool"], cx["dsp"], cx["syms"], cx["guest_call"]
    SL, SM, base, scratch = cx["SL"], cx["SM"], cx["base"], cx["scratch"]
    uc = m.uc
    case = os.environ.get("RECALL_CASE", "a")
    facts, notes, files = {}, {"case": case}, {}

    def i32(name):
        return struct.unpack(">i", m.read(syms[name], 4))[0]

    def put(name, v):
        m.write(syms[name], struct.pack(">i", v))

    def say(*a):
        print("  recall:", *a, flush=True)

    def faults():                                            # the host's list: reads, writes, fetches where nothing is
        return [str(f) for f in getattr(m.m, "faults", [])]
    by_call = {"before the scenario": faults()}

    def traced(fn, label):
        """FN, every fault it adds kept under its label and arguments"""
        def go(*args, **kw):
            had = len(faults())
            r = fn(*args, **kw)
            if len(faults()) > had:
                by_call[f"{label} {[hex(x) if isinstance(x, int) else x for x in args]}"] = faults()[had:]
            return r
        return go
    returned = guest_call.returned
    guest_call, call, period = traced(guest_call, "guest"), traced(call, "symbol"), traced(period, "period")
    guest_call.returned = returned

    # -- the project files -----------------------------------------------------------------------------------------
    guest_call(HEAP_NEW, IMAGE_BYTES)
    img = guest_call.returned["d0"]
    notes["heap"] = hex(img)
    if not img:
        raise RuntimeError("the heap has no 16 MB block")

    def file_write(u, address, size, user):
        sp = u.reg_read(UC_M68K_REG_A7)
        _, slot = struct.unpack(">2I", bytes(u.mem_read(sp + 4, 8)))
        for e in CACHE:
            if struct.unpack(">I", m.read(e, 4))[0] == slot and m.read(e + 4, 1) != b"\0":
                files[slot] = bytes(m.read(e + 12, IMAGE_BYTES))
                u.mem_write(e + 6, b"\0")                # (stock clears the entry's dirty byte after its write)

    def file_read(u, address, size, user):
        sp = u.reg_read(UC_M68K_REG_A7)
        _, slot = struct.unpack(">2I", bytes(u.mem_read(sp + 4, 8)))
        if slot == 0xFFFFFFFF:                               # GET 20 1d: the working image itself
            u.reg_write(UC_M68K_REG_D0, WORK_IMAGE)
            return
        m.write(img, files[slot])
        u.reg_write(UC_M68K_REG_D0, img)

    m.write(FILE_WRITE, bytes.fromhex("70014e75"))           # moveq #1,%d0 ; rts
    m.write(FILE_READ, bytes.fromhex("4e754e71"))            # rts (d0 set by the hook)
    uc.hook_add(UC_HOOK_CODE, file_write, begin=FILE_WRITE, end=FILE_WRITE)
    uc.hook_add(UC_HOOK_CODE, file_read, begin=FILE_READ, end=FILE_READ)
    m.flush()
    guest_call(GET_PROJECT)
    proj = guest_call.returned["d0"]
    cb = scratch

    def stock(fn, *args):
        m.write(cb, bytes(32))
        guest_call(fn, *args, limit=2_000_000_000)
        return guest_call.returned["d0"] & 0xFF

    # -- our UI passes ---------------------------------------------------------------------------------------------
    def passes(n=1):
        for _ in range(n):
            period()
            if "trc_poll" in syms:
                call("trc_poll")
            for f in ("smp_boot", "ins_store_poll", "tn_poll", "pf_poll", "wish_poll"):
                call(f)

    def settle():
        for _ in range(6000):
            passes()
            if i32("smp_pl_state") == 0 and i32("smp_lstate") in (0, 4) and long("smp_booted") == 2:
                break
        for _ in range(3):                                   # past every "two seconds after the last change"
            m.write(NOW, struct.pack(">I", (struct.unpack(">I", m.read(NOW, 4))[0] + 3300) & 0xFFFFFFFF))
            put("smp_periods", i32("smp_periods") + 3300)
            passes(40)

    def block(on):
        """the script's own 16 MB block taken, or given back: the DN2's heap has one in all"""
        nonlocal img
        if on and not img:
            guest_call(HEAP_NEW, IMAGE_BYTES)
            img = guest_call.returned["d0"]
            if not img:
                raise RuntimeError("the heap has no 16 MB block")
        elif not on and img:
            guest_call(FREE, img)
            img = 0

    def jobs():
        """stock's two worker jobs after a recall or a change"""
        stock(SAVE_SLOT, proj, 128, cb)
        stock(SERIALISE, WORK_IMAGE, LIVE, 0, 0xFFFFFFFF, cb)
        settle()

    # -- what is live, and what a record holds ------------------------------------------------------------------------
    def newest(at, magic, p, seq_at=12):
        got = [disk[at + 2 * p + c] for c in (0, 1)
               if disk.get(at + 2 * p + c, b"")[:4] == struct.pack(">I", magic)]
        return max(got, key=lambda b: struct.unpack_from(">I", b, seq_at)[0]) if got else None

    def name_ins(b):
        if b is None:
            return "no record"
        for who, q in P.items():
            rows = {t: tuple(b[16 + 16 * t:24 + 16 * t]) for t in range(16) if b[16 + 16 * t]}
            if rows == {q["ins_t"]: q["ins"]}:
                return who
        return "off" if not rows else f"other {rows}"

    def name_fxp(b):
        if b is None:
            return "no record"
        for who, q in P.items():
            if b[280:296] == bytes([(q["fxp"] + k) & 0x7F for k in range(16)]):
                return who
        return "default"

    def name_tune(t):
        return next((w for w, q in P.items() if q["tune"] == t), "12-TET" if t == (0, 0, 0, 0) else f"other {t}")

    def name_perf(n):
        n = n.split(b"\0")[0]
        return next((w for w, q in P.items() if q["perf"] == n), "empty" if not n else f"other {n!r}")

    def pool_of(d):
        out = {}
        for k in range(SM.POOL_SLOTS):
            e = struct.unpack_from("<2I", d, 8 + 16 * k)
            if e[0] >= base + SM.DATA_OFFSET and e[1]:
                at = SM.NAMES_OFFSET + SM.NAME_BYTES * k
                out[k] = d[at:at + SM.NAME_BYTES].split(b"\0")[0].decode("latin-1")
        return out

    def wish(at, tag):
        n = guest_call(syms["wish_get"], at, tag, scratch + 0x400, 64) or guest_call.returned["d0"]
        n = n - (1 << 32) if n & 0x80000000 else n
        return None if n < 0 else bytes(m.read(scratch + 0x400, n))

    def live():
        """whose each record is, in RAM now"""
        sel = m.read(syms["ins_sel"], 32)
        mod = m.read(syms["ins_mod"], 32)
        ins = {t: (sel[2 * t], mod[2 * t]) for t in range(16) if sel[2 * t]}
        kv = next((w for w, q in P.items() if ins == {q["ins_t"]: q["ins"][:2]}), "off" if not ins else f"other {ins}")
        s = KIT0 + SOUND0
        words = struct.unpack(">2H", m.read(s + WORDS + 2 * PERC_PTCH, 2) + m.read(s + WORDS + 2 * PERC_TYPE, 2))
        perc = (m.read(s + TYPE, 1)[0], *words)
        f2, ch = wish(s + SOUND, T_FLT2), wish(KIT0, T_CHORUS)
        tune = (i32("tn_cur"), i32("tn_root"), i32("tn_mask"), struct.unpack(">h", m.read(syms["tn_user"], 2))[0])
        return {"slot": struct.unpack(">b", m.read(ACTIVE, 1))[0],
                "PERC sound": next((w for w, q in P.items() if perc == (PERC_T, *q["perc"])), f"other {perc}"),
                "FILTER 2 record": next((w for w, q in P.items() if f2 == q["flt2"]), f"other {f2}"),
                "kit record": next((w for w, q in P.items() if ch == q["chorus"]), f"other {ch}"),
                "inserts": kv, "tuning": name_tune(tune), "PERFORM": name_perf(m.read(syms["pf"], 9)),
                "samples": pool_of(m_dir()), "owners": (i32("tn_owner"), i32("pf_owner"), i32("smp_pl_owner"))}

    def on_image(at, n):                                     # the pool's image on the +Drive
        raw = b"".join(disk.get(EP.STORE_SECTOR + 1 + k, bytes(512)) for k in range(at // 512, (at + n + 511) // 512))
        return raw[at % 512:at % 512 + n]

    def m_dir():
        return on_image(0, 4096)

    def records(p):
        """slot P's own records on the +Drive"""
        i, t, f = newest(INS, 0x444E3249, p), newest(TUNE, 0x444E3254, p), newest(PERF, 0x444E3250, p)
        out = {"inserts": name_ins(i), "send page 2": name_fxp(i),
               "owner": None if i is None else struct.unpack_from(">I", i, 300)[0] & 0xFF}
        if p < 128:
            out["tuning"] = "no record" if t is None else name_tune(
                (t[16], t[17], t[18] << 8 | t[19], struct.unpack_from(">h", t, 20)[0]))
            out["PERFORM"] = "no record" if f is None else name_perf(f[20:28] + b"\0")
            best = None
            for c in (0, 1):
                s = EP.PL_LISTS + EP.PL_SPAN * (2 * p + c)
                h = struct.unpack(">12I", disk.get(s, bytes(512))[:48])
                if h[0] == 0x444E324B and h[2] == p and (best is None or h[3] > best[0]):
                    best = (h[3], b"".join(disk.get(s + 2 + k, bytes(512)) for k in range(8)))
            out["samples"] = "no list" if best is None else pool_of(best[1])
        return out

    def links(image):
        """the links an image's PERC-neighbour sound, kit and settings carry (their bytes)"""
        kit = 11_403_776
        return {"kit": image[kit + 10_416:kit + 10_430].hex(),
                "settings": image[SETTINGS_STORED + 544:SETTINGS_STORED + 558].hex(),
                "settings tail": sum(1 for x in image[SETTINGS_STORED + TAIL:SETTINGS_STORED + 1024] if x)}

    def recall(image):
        m.write(img, image)
        return stock(RECALL, proj, img)

    def observe(name, **more):
        notes[name] = {**more, "live": live()}
        say(name, notes[name])
        return notes[name]["live"]

    # -- the +Drive: three samples in the pool's image, one in the library -------------------------------------------------
    disk.clear()
    tone = lambda n, a, p: [a * ((k * p % 200) / 100 - 1) for k in range(n)]        # noqa: E731
    names = ["KICK", "SNARE", "HAT"]
    if case == "set":                                        # another DN2: other projects, other samples
        import emu_recall_set as ES
        ES.other_dn2(P)
        names = ["PAD", "BASS", "CLAP"]
    turn = 5 * (case == "set")
    im = SL.pool_bytes([tone(1200, .5, 7 + turn), tone(900, .4, 13 + turn), tone(700, .3, 29 + turn)], base, [1.0] * 3,
                       [SM.FMT_I16] * 3, names)
    im += bytes((-len(im)) % 512)
    ck, mg = EP.csum(im[:SM.DATA_OFFSET]), 0x444E3251
    disk[EP.STORE_SECTOR] = struct.pack(">5I", mg, 2, len(im), ck, (~mg ^ len(im) ^ ck) & 0xFFFFFFFF).ljust(512, b"\0")
    for k in range(len(im) // 512):
        disk[EP.STORE_SECTOR + 1 + k] = bytes(im[512 * k:512 * k + 512])
    disk[INS_MARK] = struct.pack(">2I", 0x444E324D, 0x444E324D ^ 0xFFFFFFFF).ljust(512, b"\0")

    if case in ("get", "set"):
        import emu_recall_trailer as ET
        import emu_recall_wide as EW
        ET.library(disk, case)

    def power_cycle(active):
        pool.clear()
        dsp.update(seq=None, state=0, vdone=0, vsum=0, vsum2=0, send=None, ram=0)
        m.write(ACTIVE, struct.pack(">b", active))
        for n in ("smp_booted", "smp_lib_state", "smp_pl_on", "smp_pl_state", "smp_lstate", "smp_pj_begins",
                  "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_last", "smp_blank_req", "ins_st_booted", "uns_booted"):
            if n in syms:                                    # (uns_booted: not in the builds before stage 4)
                put(n, 0)
        for n in ("tn_owner", "pf_owner"):
            put(n, -2)
        for n in ("ins_sel", "ins_mod"):
            m.write(syms[n], bytes(32))
        settle()
    power_cycle(5)

    more = {"A": [], "B": []}                                # `get`, `set`: what the projects have besides (emu_recall_trailer)
    if case in ("get", "set"):
        sounds = ET.pool_addresses()
        more = {"A": ET.fields(1 + turn, sounds[:3]), "B": ET.fields(2 + turn, sounds[1:2])}

    def build(who):
        """the live project becomes WHO's and is SAVEd into its slot by stock"""
        q = P[who]
        s = KIT0 + SOUND0
        m.write(s + TYPE, bytes([PERC_T]))
        m.write(s + WORDS + 2 * PERC_PTCH, struct.pack(">H", q["perc"][0]))
        m.write(s + WORDS + 2 * PERC_TYPE, struct.pack(">H", q["perc"][1]))
        for at, tag, v in ((s + SOUND, T_FLT2, q["flt2"]), (KIT0, T_CHORUS, q["chorus"]), *more[who]):
            m.write(scratch + 0x400, v)
            r = guest_call(syms["wish_put"], at, tag, scratch + 0x400, len(v)) or guest_call.returned["d0"]
            if r:
                raise RuntimeError(f"wish_put {tag:#x}: {r:#x}")
        if case == "get" and who == "A":                     # .. and sounds on machines of lamps (emu_recall_wide)
            EW.plant(m, syms, disk, scratch, guest_call)
        ok = stock(SAVE, proj, q["slot"], cb)
        settle()
        notes[f"saved {who}"] = {"ok": ok, "files": sorted(files), "image": links(files[q["slot"]])}
        say(f"saved {who}", notes[f"saved {who}"])

    build("B")
    call("smp_discard", 1)                                   # B's samples: no SNARE
    settle()
    build("A")
    call("smp_discard", 2)                                   # A's: no SNARE, no HAT
    settle()
    if case == "get":                                        # .. and three of the library's, the last one in bank B
        for k, bank in ((0, 0), (1, 0), (2, 1)):
            put("smp_lp_bank", bank)
            call("smp_lib_load", k)
            settle()
        notes["from the library"] = long("smp_lp_done")
    for who, q in P.items():                                 # the records these projects were saved with
        p = q["slot"]
        for c in (0, 1):
            disk[INS + 2 * p + c] = ins_sector(p, 100 + c, who, p)
            disk[TUNE + 2 * p + c] = tune_sector(p, 100 + c, who)
            disk[PERF + 2 * p + c] = perf_sector(p, 100 + c, who)
    img_b = files[5]
    facts["the stored settings are zero past our link (558..1023) in both images"] = (
        links(files[5])["settings tail"] == links(files[7])["settings tail"] == 0)

    # -- the control: the same image through stock's LOAD -------------------------------------------------------------------
    ok = stock(LOAD, proj, 5, cb)
    settle()
    ctl = observe("LOAD B (control)", ok=ok)
    facts["control: LOAD of B's slot brings every record of B"] = all(
        ctl[k] == "B" for k in ("PERC sound", "FILTER 2 record", "kit record", "inserts", "tuning", "PERFORM"))
    ok = stock(LOAD, proj, 7, cb)
    settle()
    a0 = observe("LOAD A", ok=ok)
    notes["the samples' load"] = {"state": i32("smp_lstate"), "tries again": long("smp_retries")}
    facts["LOAD of a project with values on the send pages' second page: its samples' load comes to its end"] = (
        notes["the samples' load"]["state"] == 4)
    facts["A is live before the recall, every record"] = all(
        a0[k] == "A" for k in ("PERC sound", "FILTER 2 record", "kit record", "inserts", "tuning", "PERFORM"))

    def power_on(work, zero):
        """off, then on with WORK as the project stock finds in slot 128; ZERO: words a boot starts at 0"""
        guest_call(syms["wish_memset_stub"], LIVE, 0, LIVE_BYTES, limit=2_000_000_000)      # the live project gone
        for at in zero:
            m.write(at, bytes(4))
        m.write(WORK_IMAGE, work)
        stock(POWER_ON, 0)
        power_cycle(-1)

    if case in ("get", "set"):
        (ES if case == "set" else ET).run_case(case, {"m": m, "guest_call": guest_call, "call": call, "syms": syms, "disk": disk, "files": files,
                           "scratch": scratch, "proj": proj, "jobs": jobs, "settle": settle, "passes": passes, "put": put,
                           "i32": i32, "newest": newest, "pool_image": on_image, "SM": SM, "base": base, "faults": faults,
                           "live": live, "block": block, "image_at": lambda: img, "stock": stock, "power_on": power_on, "records": records, "out": os.environ["RECALL_OUT"]},
                    facts, notes, say)
        return {"facts": facts, "notes": notes, "ok": all(facts.values())}

    if case == "c":                                          # an edit under two seconds old when the recall comes
        call("tn_set", 4, 1, 0x00F0)
        passes(2)
    before = (i32("smp_pj_loads"), i32("smp_pj_news"), i32("smp_pj_begins"))
    if case == "b":                                          # B's image with the free tail of its settings filled
        img_b = bytearray(img_b)
        img_b[SETTINGS_STORED + TAIL:SETTINGS_STORED + 1024] = bytes((7 * k + 1) & 0xFF for k in range(TAIL_BYTES))
        img_b = bytes(img_b)
    ok = recall(img_b)
    passes(3)
    settle()
    r = observe("RECALL B over A", ok=ok, counters_moved=(i32("smp_pj_loads"), i32("smp_pj_news"),
                                                        i32("smp_pj_begins")) != before)
    facts["the recall itself succeeds, the slot is -1"] = ok == 1 and r["slot"] == -1
    inside, outside = ("PERC sound", "FILTER 2 record", "kit record"), ("inserts", "tuning", "PERFORM")
    facts["after the recall the records inside the image are B's"] = all(r[k] == "B" for k in inside)
    facts["after the recall the records outside it are still A's"] = (
        all(r[k] == "A" for k in outside if not (case == "c" and k == "tuning")) and r["samples"] == a0["samples"])
    jobs()
    notes["record 128 after the recall"] = records(128)
    say("record 128", notes["record 128 after the recall"])

    if case == "a":                                          # SAVE into a fresh slot, then into B's own
        stock(SAVE, proj, 9, cb)
        settle()
        notes["SAVE into 9 (free)"] = {"records": records(9), "links as B's": links(files[9])["kit"] == links(files[5])["kit"]}
        say("SAVE into 9", notes["SAVE into 9 (free)"])
        stock(SAVE, proj, 5, cb)
        settle()
        notes["SAVE into 5 (B's own slot)"] = {"records": records(5)}
        say("SAVE into 5", notes["SAVE into 5 (B's own slot)"])
        ok = stock(LOAD, proj, 5, cb)
        settle()
        observe("LOAD 5 after that SAVE", ok=ok)
        got = notes["SAVE into 5 (B's own slot)"]["records"]
        facts["a SAVE after the recall writes A's outside records over B's own"] = (
            all(got[k] == "A" for k in ("inserts", "send page 2", "tuning", "PERFORM")) and got["samples"] == a0["samples"])
    if case == "b":                                          # power off and on, nothing saved; the planted tail
        work = m.read(WORK_IMAGE, IMAGE_BYTES)
        notes["the filled tail"] = {"after stock's next save": links(work)["settings tail"], "recall ok": ok}
        facts["stock ignores the filled tail (recall as before) and its next save zeroes it"] = (
            ok == 1 and r["PERC sound"] == "B" and links(work)["settings tail"] == 0)
        guest_call(syms["wish_memset_stub"], LIVE, 0, LIVE_BYTES, limit=2_000_000_000)      # the live project gone
        m.write(WORK_IMAGE, work)
        stock(POWER_ON, 0)
        power_cycle(-1)
        on = observe("power-off and on after the recall")
        facts["power-on: B with A's inserts (record 128), tuning and PERFORM at their defaults"] = (
            all(on[k] == "B" for k in inside) and on["inserts"] == "A" and on["tuning"] == "12-TET"
            and on["PERFORM"] == "empty")
    if case == "d":                                          # another DN2: links to records its +Drive never had
        work = files[5]
        missing = i32("wish_missing")
        changed = bytearray(work)                            # a valid link (its own check sum right), no such cell
        far_link = bytes(v for _, v in sorted(link_bytes(b"a record of another DN2").items()))
        changed[KIT_LINK:KIT_LINK + 14] = far_link
        ok = recall(bytes(changed))
        settle()
        far = observe("RECALL with unknown links", ok=ok, missing=i32("wish_missing") - missing)
        jobs()
        kept = m.read(WORK_IMAGE + KIT_LINK, 14) == far_link
        facts["a link whose cell this DN2 lacks: the recall succeeds, the record is missing, the link is kept"] = (
            ok == 1 and far["kit record"] == "other None" and far["PERC sound"] == "B" and kept
            and i32("wish_missing") - missing == 1)
    if case == "c":
        notes["A's own tuning record"] = records(7)["tuning"]
        facts["an edit of A under two seconds old is lost by the recall"] = records(7)["tuning"] == "A"
        say("A's tuning record", notes["A's own tuning record"])
    if case == "e":                                          # the image's room: never written, never read, filled
        room_case(m, uc, stock, recall, files[5], img, cb, facts, notes, say)
    if case in ("g", "h"):                                   # stock's GET and SET with a trailer; h: a longer image
        trailer_case(m, uc, guest_call, proj, files[5], img, scratch, facts, notes, say, case == "h", faults)
    if case == "t":                                          # the plugin test's own build
        if "rcl_get" not in syms:
            raise SystemExit("case t needs a build of commit f52b9355 made with DNFW_RECALL_TEST=1 (recall-records.md, section 7)")
        plugin_test_case(m, uc, guest_call, syms, proj, files[5], img, scratch, facts, notes, say, faults)
    if case in ("u", "v"):                                   # stock's limits; u: the orders of the 50 messages too
        transfer_case(m, uc, guest_call, files[5], img, scratch, facts, notes, say, faults, "send" if case == "v" else "set")
    if case == "f":                                          # which edits stock's "modified" byte sees
        def insert_edit():                                   # command 90 SET: track 2, INSERT (area 4), MIX (item 7)
            mix = m.read(syms["ins_mod"] + 2, 1)[0] ^ 1
            m.write(scratch + 0x400, struct.pack(">HBBBBBHB", 1, 90, 1, 1, 4, 7, mix, 0xFF))
            guest_call(syms["we_rx"], scratch + 0x400, 10, scratch + 0x480, 0, scratch + 0x4F0)
            call("we_poll")                                  # the UI pass that applies it
            notes["insert edit"] = {"status": m.read(scratch + 0x4F0, 1)[0], "done": i32("we_done"),
                                    "edits": i32("ins_edits")}
            say("insert edit", notes["insert edit"])

        m.write(MODIFIED, b"\0")
        seen = {}
        for name, edit in (("tuning", lambda: call("tn_set", 3, 2, 0x000F)),
                           ("insert", insert_edit),
                           ("sample list", lambda: call("smp_discard", 0)),
                           ("stock's own mark", lambda: guest_call(SET_MODIFIED, proj, 1))):
            before_edits = i32("ins_edits")
            edit()
            passes(3)
            settle()
            seen[name] = {"modified": m.read(MODIFIED, 1)[0], "ins_edits moved": i32("ins_edits") != before_edits}
        notes["stock's modified byte after"] = seen
        say("modified byte", seen)
        facts["our edits leave stock's modified byte clear, stock's own setter sets it"] = (
            [v["modified"] for v in seen.values()] == [0, 0, 0, 1])
        facts["the insert edit was real (its counter moved)"] = seen["insert"]["ins_edits moved"]
    notes["faults by call"] = {k: v for k, v in by_call.items() if v}
    say("faults by call", notes["faults by call"], "in all", len(faults()))
    return {"facts": facts, "notes": notes, "ok": all(facts.values())}


def main() -> int:
    import argparse
    import types

    import emu_pools
    import emu_waverider_menu as menu

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for a in ("root", "build", "snapshot", "syms", "out"):
        p.add_argument(f"--{a}", required=True)
    a = p.parse_args()
    os.environ["RECALL_OUT"] = a.out
    mod = types.ModuleType("emu_pools")                      # the scenario's module: the same constants, our run
    mod.__dict__.update({k: v for k, v in emu_pools.__dict__.items() if not k.startswith("__")})
    mod.run = run
    sys.modules["emu_pools"] = mod
    sys.argv = ["emu_waverider_menu.py", "--root", a.root, "--build", a.build, "--snapshot", a.snapshot,
                "--steps", f"link16:{a.syms}:pools", "--png-dir", a.out]
    return menu.main()


if __name__ == "__main__":
    raise SystemExit(main())
