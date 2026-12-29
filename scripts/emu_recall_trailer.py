"""Total Recall with our data (csrc/recall, docs/design/system/recall-records.md) in the ColdFire emulator: emu_recall.py's
case `get`, on its +Drive and its two projects.

get   one DN2's GET 20 1d: a project with routes, ENV2, LFO depths, FILTER 2, kit, pattern, song and pool records, inserts,
      send page 2, tuning, PERFORM and a sample list. The trailer against one made here from the same +Drive, the mark,
      the writes of our code, the records from the +Drive alone, every allocation refused, a read error, a project too
      large, one still loading, one with nothing of ours. Writes DIR/get.bin (the packed project) and DIR/get.json.
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import struct
import zlib

import emu_recall as ER

PACKER, BLK_READ = 0x40133C14, 0x4012C87A
WHY = ("sent", "nothing", "busy", "memory", "size", "drive", "changed")
NOT_SENT = "RECALL DATA NOT SENT"
KIT, SOUNDS, STORED, PATTERN, SONG = 11_403_776, 60, 359, 89_088, 3_072
POOL = 12_790_784 + 4                                     # the sound pool: its version word, then 128 sounds
ROUTES, ENV2, LFO = 0x0010, 0x0011, 0x0013
RING_WAIT = 0x4000221C                                     # stock's panel UART sender: the wait for room, its ring and its eDMA
RING_BUSY, RING_HEAD, RING_QUEUED, RING_SENT = 0x4058E5BC, 0x4058E5D0, 0x4058E5D8, 0x4058E5DC
RING_CITER, RING_BITER = 0xFC045474, 0xFC04547C
PCELLS, SLAB = 98_304, 410_112                             # csrc/wishes/wish.h WISH_O_PCELLS, WISH_O_SLAB
MARK_AT = 12_837_422


def fields(seed, pool):
    """[(live address, tag, value)]: what a project has besides emu_recall's own two records; POOL: live pool sounds"""
    def sound(kit, track):
        return ER.KIT0 + 23_921 * kit + ER.SOUND0 + ER.SOUND * track

    def value(n, k):
        return bytes((seed * 31 + 7 * k + j) % 100 + 1 for j in range(n))
    out = [(sound(0, 0), ROUTES, value(8, 1)), (sound(0, 0), ENV2, value(7, 2) + b"\0"), (sound(0, 0), LFO, value(12, 3)),
           (sound(0, 4), ROUTES, value(4, 4)), (sound(3, 1), ROUTES, value(12, 5)), (sound(3, 2), ROUTES, value(12, 5)),
           (ER.KIT0 + 23_921 * 3, ER.T_CHORUS, value(1, 6)), (0x4121998C + 122_478 * 2, 0x0FF0, value(30, 7)),
           (0x423FE67D + 3_694, 0x0FF1, value(16, 8))]
    return out + [(at, ROUTES, value(16, 9 + k)) for k, at in enumerate(pool)]


def links_of(image):
    """{(h0, h1): (kind, version, length)} of every link in an image, in the order csrc/recall/collect.c walks them"""
    def words(b):
        head, h0, h1, n, _ = struct.unpack(">HIIHH", b)
        return (h0, h1), head & 0xFF, n if head >> 8 == 0x57 and n else 0

    def lane(at):
        return b"".join(image[at + k:at + k + 2] for k in range(36, 85, 8))
    out = {}

    def add(kind, b):
        key, version, n = words(b)
        if n and key not in out:
            out[key] = (kind, version, n)
        return bool(n)
    add(5, image[12_837_408:12_837_422])
    for k in range(129):
        add(2, image[KIT + 10_752 * k + 10_416:][:14])
        for s in range(16):
            add(1, lane(KIT + 10_752 * k + SOUNDS + STORED * s))
    for s in range(128):
        add(1, lane(POOL + STORED * s))
    for k in range(128):
        at = 512 + PATTERN * k + 68_148
        for r in range(79, -1, -1):
            rec = image[at + 258 * r:at + 258 * r + 16]
            if rec[:2] == b"\xff\xff" and add(3, rec[2:16]):
                break
    for k in range(17):
        add(4, image[12_837_888 + SONG * k + 2_900:][:14])
    return out


LIB, LIB_DATA = 0x700000, 0x700000 + 1 + 256 + 4           # csrc/sampler/lib.c: its header, entries, folders, frames


def library(disk, case):
    """the +Drive library: three samples on the first DN2; on the other one (`set`) only two of them, in other places"""
    import random
    rng = random.Random(38)
    all_of = [(name, rng.randbytes(2 * n)) for name, n in (("LIBX ONE", 1500), ("LIBY TWO", 800), ("LIBZ THREE", 600))]
    have = all_of if case == "get" else [("OTHER", rng.randbytes(1000)), all_of[2], all_of[0]]
    index, at = b"", LIB_DATA
    for name, data in have:
        e = bytearray(64)
        struct.pack_into("<III", e, 0, at, len(data) // 2, 0x3F800000)
        e[12] = 1
        struct.pack_into("<II", e, 16, zlib.adler32(data), (len(data) + 511) // 512)
        e[24:24 + len(name)] = name.encode()
        struct.pack_into("<I", e, 60, zlib.adler32(bytes(e[:60])) ^ 0x4C494245)
        index += e
        for k in range(0, len(data), 512):
            disk[at] = data[k:k + 512].ljust(512, b"\0")
            at += 1
    head = 0x444E324C, 1, 2048
    disk[LIB] = struct.pack(">4I", *head, (~head[0] ^ head[1] ^ head[2] ^ 0x5AA5C33C) & 0xFFFFFFFF).ljust(512, b"\0")
    disk[LIB + 1] = index.ljust(512, b"\0")
    folders = (b"INCOMING".ljust(32, b"\0") + b"RECORDED".ljust(32, b"\0")).ljust(2048, b"\0")
    for k in range(4):
        disk[LIB + 257 + k] = folders[512 * k:512 * k + 512]


class Bench:
    """one DN2 in the emulator: stock's GET and SET through its message parser, and what is watched meanwhile"""

    def __init__(self, cx):
        from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC

        from dnfw.mods import waverider as W
        from dnfw.waverider import pages
        self.wish_ram = pages.WISH_RAM
        self.in_c = W.in_c_code                              # (2026-12-27, cfcold) a PC in either half of our C
        self.__dict__.update(cx)
        self.uc = self.m.uc
        self.syms = {**W.SPEC["c_text_symbols"], **self.syms}
        self.layout = W.SPEC["layout"]
        self.A7, self.D0, self.PC = UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC
        self.CODE, self.WRITE = UC_HOOK_CODE, UC_HOOK_MEM_WRITE
        channel = self.guest(ER.OB_BASE) + 4
        self.rx, self.session = channel + 66_632, self.guest(ER.SESSION)
        self.sent, self.news, self.sizes, self.texts, self.reads = [], [], [], [], []
        self.inside, self.ours, self.refuse, self.entry = False, False, 0, (0, 0)
        self.held = {}                                       # our own blocks not given back: address -> bytes
        for fn, at in ((self.on_send, ER.SEND), (self.on_ask, ER.HEAP_NEW), (self.on_new, 0x401202C8), (self.on_new_done, ER.NEW_DONE),
                       (self.on_text, self.syms["lc_msg_local"]), (self.on_read, BLK_READ), (self.on_free, ER.FREE),
                       (self.on_ring_full, RING_WAIT)):
            self.uc.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)
        self.m.write(ER.SEND, bytes.fromhex("70014e75"))     # the sender: moveq #1,%d0 ; rts
        self.m.flush()

    def guest(self, fn, *a):
        self.guest_call(fn, *a, limit=4_000_000_000)
        return self.guest_call.returned["d0"]

    def words(self, at, n):
        return struct.unpack(f">{n}I", bytes(self.m.read(at, 4 * n)))

    def u32(self, name):
        return self.words(self.syms[name], 1)[0]

    def args(self, n):
        return self.words(self.uc.reg_read(self.A7) + 4, n)

    def on_send(self, *_):
        a = self.args(6)
        self.sent.append((a[1] & 0xFF, a[2] & 0xFF, bytes(self.m.read(a[4], a[5])) if a[5] else b""))

    def on_ask(self, *_):                                    # operator new: is it our code that asks?
        back = self.words(self.uc.reg_read(self.A7), 1)[0]
        self.ours = self.inside and self.in_c(back, self.layout)       # (cfcold) either half of our C

    def on_new(self, *_):
        self.sizes.append(self.args(1)[0])

    def on_new_done(self, *_):
        size = self.sizes.pop() if self.sizes else -1
        if self.ours:
            self.ours = False
            self.refuse -= 1
            if self.refuse == 0:
                self.uc.reg_write(self.D0, 0)                # a heap with no such block, as operator new says it
            self.news.append((size, self.uc.reg_read(self.D0)))
            self.held[self.news[-1][1]] = size

    def on_free(self, *_):
        self.held.pop(self.args(1)[0], None)

    def on_text(self, *_):
        self.texts.append(bytes(self.m.read(self.args(1)[0], 24)).split(b"\0")[0].decode("latin-1"))

    def on_read(self, *_):
        if self.inside:
            self.reads.append(self.args(3))

    @contextlib.contextmanager
    def watch(self, name):
        """our code's writes, from its C chunk's program counters, between NAME's entry and its return"""
        writes = []

        def on_write(u, access, address, size, value, user):
            if self.in_c(u.reg_read(self.PC), self.layout):          # (cfcold) either half of our C
                writes.append((address, size))

        def on_entry(*_):
            sp = self.uc.reg_read(self.A7)
            self.entry = (sp, self.words(sp + 16, 1)[0])
        hooks = [self.uc.hook_add(self.WRITE, on_write),
                 self.uc.hook_add(self.CODE, on_entry, begin=self.syms[name], end=self.syms[name])]
        self.uc.ctl_flush_tb()                               # (blocks translated before would run unhooked)
        try:
            yield writes
        finally:
            for h in hooks:
                self.uc.hook_del(h)

    def feed(self, kind, cc, payload):
        """one message to stock's parser, in the pieces Overbridge sends"""
        body, flag = (ER.lz4_stored(payload), 0x80000000) if len(payload) > 255 else (payload, 0)
        total, at = len(body), 0
        while True:
            part = body[at:at + 0x4000]
            self.m.write(self.scratch + 0x1000, struct.pack(">BBIIIBBHIHH2x", 0xE0, 2, 1, 0, at, kind, cc, 0, total | flag,
                                                           len(part), sum(body) & 0xFFFF) + part)
            self.guest(ER.OB_PARSE, self.rx, self.scratch + 0x1000, 28 + len(part))
            at += len(part)
            if at >= total:
                return

    def jobs_left(self):
        """stock's worker, its jobs not yet run: the queue's first and next free place"""
        q = self.words(ER.WORKER, 1)[0]
        return (q, *self.words(q + 44, 1), *self.words(q + 60, 1)) if q else (0, 0, 0)

    def no_jobs(self):
        """the queue as it is once the worker has run them all (the worker's task does not run in a paused machine)"""
        q, _, _ = self.jobs_left()
        if q:
            self.m.write(q + 44, bytes(self.m.read(q + 60, 16)))
            self.m.write(q + 20, bytes(4))                  # (its semaphore: one count a job)

    def hook(self, run, *at):
        """RUN(machine, address, ..) at each address AT, or at every instruction. The blocks translated before would run unhooked"""
        hooks = [self.uc.hook_add(self.CODE, run, begin=x, end=x) for x in at] or [self.uc.hook_add(self.CODE, run)]
        self.uc.ctl_flush_tb()
        return hooks

    def on_ring_full(self, *_):
        """stock waits for room in its panel ring (4 KiB; LEDs and display). On the DN2 its eDMA channel empties it; that
        channel does not run here, so a long case filled the ring and the wait never ended (2026-12-18, part new). As the
        DMA leaves it with every byte out (emu_multitone_s1.py ring_drained)"""
        (head,) = self.words(RING_HEAD, 1)
        citer, biter = (struct.unpack(">H", bytes(self.m.read(at, 2)))[0] for at in (RING_CITER, RING_BITER))
        self.m.write(RING_SENT, struct.pack(">I", (head + citer - biter) & 0xFFF))
        self.m.write(RING_QUEUED, bytes(4))
        self.m.write(RING_BUSY, bytes(4))

    def unhook(self, hooks):
        for h in hooks:
            self.uc.hook_del(h)

    def worker(self, most=1 << 20):
        """stock's worker runs its jobs in their order, MOST of them -> how many. Its loop never returns: stopped at its head"""
        q, first, after = self.jobs_left()
        came = [0]
        if first == after or not most:
            return 0

        def on_loop(*_):
            came[0] += 1
            _, first, after = self.jobs_left()
            if came[0] > most or first == after:
                self.uc.emu_stop()
        self.m.write(q + 20, struct.pack(">I", 1 << 20))    # (its semaphore: it never waits before the stop)
        hooks = self.hook(on_loop, ER.WORKER_LOOP)
        self.guest(ER.WORKER_STEP, q)
        self.unhook(hooks)
        self.m.write(q + 20, bytes(4))
        if came[0] < 2:
            raise RuntimeError("stock's worker did not come back to its loop")
        return came[0] - 1

    def get(self, refuse=0, jobs=False):
        """-> the inner layer of the DN2's answer; REFUSE: which of our allocations the heap says no to; JOBS: the worker's
        queue as it is"""
        if not jobs:
            self.no_jobs()
        for seen in (self.sent, self.news, self.texts, self.reads):
            seen.clear()
        self.inside, self.refuse = True, refuse
        try:
            self.feed(0x20, 0x1D, b"")
        finally:
            self.inside = False
        answers = [x for x in self.sent if x[:2] == (0x21, 0x1D)]
        return answers[-1][2] if answers else b""

    def table(self):
        """the records table: its keys in order, each with its entry's head and record (wish.h)"""
        area, n = self.wish_ram, self.u32("wish_n")
        keys, slots = self.words(area, n), struct.unpack(f">{n}H", bytes(self.m.read(area + 32_768, 2 * n)))
        return [(key, bytes(self.m.read(area + SLAB + 512 * s, 512))) for key, s in zip(keys, slots, strict=True)]

    def forget(self):
        """the records' RAM copies gone (the table's entries, the cells queued): only the +Drive has them"""
        area = self.wish_ram
        kept = bytes(self.m.read(area + PCELLS, 512 * 512)), bytes(self.m.read(area + SLAB, 512 * 8192))
        self.m.write(area + PCELLS, bytes(512 * 512))
        for k in range(8192):
            self.m.write(area + SLAB + 512 * k + 8, bytes(2))
        return lambda: (self.m.write(area + PCELLS, kept[0]), self.m.write(area + SLAB, kept[1]))


def pool_addresses():
    """the live addresses of the project's pool sounds (stock's save walks them: 0x400e186e, 0x400dda92)"""
    return [ER.LIVE + 18_825_819 + ER.SOUND * k for k in range(128)]


def expected(b, image):
    """the trailer's sections as they should be, made here from the live project and the +Drive"""
    from dnfw.recall import trailer as T
    records, lost = [], 0
    for (h0, h1), (kind, version, n) in links_of(image).items():
        cell = next((c for c in (b.disk.get(ER.CELL0 + (h0 % ER.CELLS + i) % ER.CELLS, bytes(512)) for i in range(64))
                     if c[8:16] == struct.pack(">II", h0, h1)), None)
        if cell is None:
            lost += 1
        else:
            records.append(T.Record(kind, version, cell[20:20 + n]))
    stamp = b""
    if records and records[0].kind == 5:
        rec = records[0].data
        tag, size = struct.unpack_from(">HH", rec)
        stamp = rec[4:4 + size] if records[0].spelling == 2 and tag & 0x3FFF == 1 else b""
    ins = b.newest(ER.INS, 0x444E3249, 128)
    tune, perf = ER.tune_sector(7, 0, "A"), ER.perf_sector(7, 0, "A")
    macros = b"".join(perf[20 + 28 * m:][:25] for m in range(8))
    parts = {T.INSERTS: ins[16:272], T.SEND2: ins[280:296], T.TUNING: tune[16:212], T.PERFORM: b"\0" + macros,
             T.SAMPLES: T.write_samples(samples_of(b))}
    folders = folders_of(b)
    if folders:
        parts[T.FOLDERS] = folders
    parts[T.CMP3] = cmp3_of(ins)                 # (2.2.0) after the sample list (csrc/recall/ours.c): the tags rise
    return [T.kernel_section(stamp, records), T.parts_section(T.WISHES, parts)], lost


C3_WORD, C3_WORDS, C3_MAGIC, C3_XOR = 78, 7, b"CMP3", 0x494E5331   # csrc/inserts/store.c W_C3, C3_WORDS, C3_MAGIC, CHECK_XOR


def cmp3_of(ins: bytes) -> bytes:
    """CMP3's record as the project's record sector holds it (csrc/inserts/store.c: 'CMP3', seven words, the check), what
    LOAD made live and GET sends as part 7; a sector without it (or a bad check): the defaults, as LOAD sets them"""
    from dnfw.cmp3 import design as D
    at = 4 * C3_WORD
    words = struct.unpack_from(f">{C3_WORDS}I", ins, at + 4)
    check = sum((2 * k + 3) * w for k, w in enumerate(words)) & 0xFFFFFFFF ^ C3_XOR
    good = ins[at:at + 4] == C3_MAGIC and struct.unpack_from(">I", ins, at + 4 + 4 * C3_WORDS)[0] == check
    return ins[at + 4:at + 4 + 4 * C3_WORDS] if good else D.record_defaults()


def samples_of(b):
    """the sample list, read from the pool's image on the +Drive: bank A's pages, then each bank's own"""
    from dnfw.recall import trailer as T
    SM, out = b.SM, []
    d = b.pool_image(0, SM.DATA_OFFSET)
    magic, at, size = struct.unpack_from("<3I", d, SM.META_PTR)
    meta = b.pool_image(at, SM.META_BYTES) if magic == SM.META_PTR_MAGIC and size >= SM.META_BYTES else b""
    pages = [(d, meta)]
    for bank in range(1, SM.BANK_N):
        page = b.pool_image(SM.BANK_AREA + (bank - 1) * SM.BANK_PAGE, SM.BANK_PAGE)
        good = struct.unpack_from("<I", page)[0] == SM.BANK_MAGIC
        pages.append((page, page[SM.BANK_META:]) if good else (bytes(SM.DATA_OFFSET), b""))
    for bank, (d, meta) in enumerate(pages):
        for k in range(SM.POOL_SLOTS - (bank > 0)):
            e = struct.unpack_from("<4I", d, 8 + 16 * k)
            if e[0] < b.base + SM.DATA_OFFSET or not e[1]:
                continue
            m = meta[12 + SM.META_FOLDERS * SM.META_FOLDER_BYTES + SM.META_SLOT_BYTES * k:][:SM.META_SLOT_BYTES]
            (lib,) = struct.unpack_from("<I", d, SM.LIBID_OFFSET + 4 * k)
            lib ^= e[0] * 0x9E3779B1 & 0xFFFFFFFF if lib else 0
            name = d[SM.NAMES_OFFSET + 8 * k:][:8].split(b"\0")[0].decode("latin-1")
            long_name = m[4:].split(b"\0")[0].decode("latin-1")
            b.guest_call(b.syms["smp_pl_slot_sum"], 128 * bank + k)
            out.append(T.Sample(128 * bank + k, e, b.guest_call.returned["d0"], lib, name, long_name, m[0] if m else 0xFF, ()))
    return out


def folders_of(b):
    n = b.guest(b.syms["smp_folder_count"])
    return b"".join(bytes(b.m.read(b.guest(b.syms["smp_folder_name"], k), 32)) for k in range(n))


def get_case(b, facts, notes, say, out):
    """what the header says under `get`"""
    from dnfw.recall import trailer as T
    b.m.write(ER.WORK_IMAGE, b.files[7])
    b.block(False)
    image = bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES))

    def unchanged():
        return bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES)) == image

    def read(answer):
        frame, rest = T.split(answer)
        got = ER.lz4_unpack(frame)
        m = T.read_mark(got)
        plain = got[:MARK_AT] + image[MARK_AT:MARK_AT + 16] + got[MARK_AT + 16:] == image
        return frame, rest, m, plain

    had = len(b.faults())
    table = b.table()
    saves, first = [b.u32("trc_refreshed")], b.get()
    saves.append(b.u32("trc_refreshed"))
    with b.watch("trc_get") as writes:
        whole = b.get()
    saves.append(b.u32("trc_refreshed"))
    facts["GET: the first one after a LOAD saves the live project into the working image, the next need not; the same answer"] = (
        (saves[1] - saves[0], saves[2] - saves[1]) == (1, 0) and first == whole)
    facts["GET leaves the records table as it was, every key and entry"] = b.table() == table
    frame, rest, mark, plain = read(whole)
    t = T.parse(rest, frame)
    sections, lost = expected(b, image)
    links = links_of(image)
    kinds = {k: sum(v[0] == k for v in links.values()) for k in range(1, 6)}
    in_pool = sum(image[POOL + STORED * s + 36] == 0x57 for s in range(128))
    facts["GET: three sounds of the project's pool have records too"] = in_pool >= 3
    notes["GET"] = {"pool sounds with a link": in_pool, "frame": len(frame), "trailer": len(rest), "why": WHY[b.u32("trc_why")], "records": len(t.records),
                    "links by kind": kinds, "news": list(b.news), "reads": len(b.reads), "lines": T.describe(whole)}
    say("GET", notes["GET"])
    facts["GET: the project has links of every kind, two sounds share one record"] = all(kinds.values()) and kinds[1] >= 4
    facts["GET: the trailer is byte for byte the one made here from the image's links, the +Drive and the live values"] = (
        rest == T.build(sections, frame) and lost == 0)
    if rest != T.build(sections, frame):
        for mine, theirs in zip(sections, t.sections, strict=False):
            same = mine.data == theirs.data
            say("section", mine.number, "same" if same else (len(mine.data), len(theirs.data)))
            if not same and mine.number == T.WISHES:
                x, y = T.parts(mine.data), T.parts(theirs.data)
                say({k: (x.get(k, b"").hex()[:200], y.get(k, b"").hex()[:200]) for k in {*x, *y} if x.get(k) != y.get(k)})
    samples = T.read_samples(T.wishes(t)[T.SAMPLES])
    notes["GET's samples"] = [(x.slot, x.name, x.long_name, hex(x.library)) for x in samples]
    say("samples", notes["GET's samples"])
    facts["GET: a sample of the pool alone, three of the library, one of those in bank B, each with the library's sum"] = (
        [(x.slot, bool(x.library), bool(x.total)) for x in samples] == [(0, False, True), (1, True, True), (2, True, True),
                                                                        (128, True, True)])
    facts["GET: the mark says a trailer follows and names it; the image is otherwise stock's"] = (
        plain and mark == (T.FOLLOWS, zlib.crc32(rest[T.HEAD:])))
    facts["GET leaves stock's working image as it was, says nothing on the screen"] = unchanged() and not b.texts
    writes_fact(b, writes, facts, notes, say)
    (out / "get.bin").write_bytes(whole)
    import emu_recall_wide as EW
    now, want = EW.live_types(b.m.read), EW.types_on(EW.FIRST_DN2)
    facts["LOAD of A: its wide sounds on the numbers this DN2 gave their machines"] = now == want
    EW.sent(b, whole, facts, notes, say, "GET")

    again = b.forget()
    cold = b.get()
    again()
    notes["GET, the records from the +Drive alone"] = {"reads": len(b.reads), "same": cold == whole}
    facts["GET with the records on the +Drive alone: the same answer"] = cold == whole and len(b.reads) >= len(t.records)
    bad_gets(b, facts, notes, say, read, image, whole)
    b.held.pop(0, None)                                      # (a refused one)
    facts["GET: no new fault, the working image as it was, every block of ours given back"] = (
        len(b.faults()) == had and unchanged() and not b.held)


def writes_fact(b, writes, facts, notes, say):
    """our code wrote its own blocks, the mark, its stack and its state, and nothing else. (hooks.S: each large copy and
    clear of stock's own, its packer's here, takes the records table's lock and counts; the table is compared whole)"""
    sp, vector = b.entry
    table = [b.syms[n] for n in ("wish_busy", "wish_wseq", "wish_clears", "wish_carries", "wish_copies", "wish_n")]
    data = [b.syms[n] for n in ("trc_gets", "trc_why", "trc_sent", "trc_records", "trc_lost")]
    kinds, left = {"stack": 0, "depth": 0, "mark": 0, "vector": 0, "state": 0, "blocks": 0, "table's lock": 0}, []
    for at, n in writes:
        if ER.WORK_IMAGE + MARK_AT <= at and at + n <= ER.WORK_IMAGE + MARK_AT + 16:
            kinds["mark"] += n
        elif vector <= at and at + n <= vector + 12:
            kinds["vector"] += n
        elif sp - 0x800 <= at and at + n <= sp:
            kinds["stack"] += n
            kinds["depth"] = max(kinds["depth"], sp - at)
        elif min(data) <= at <= max(data):
            kinds["state"] += n
        elif at in table:
            kinds["table's lock"] += n
        elif any(a and a <= at and at + n <= a + size for size, a in b.news):
            kinds["blocks"] += n
        else:
            left.append((hex(at), n))
    buffers = [(buf, n) for _, n, buf in b.reads]
    ok = all(not buf & 15 and any(a and a <= buf and buf + n <= a + size for size, a in b.news) for buf, n in buffers)
    notes["GET's writes"] = {**kinds, "elsewhere": len(left), "first of them": left[:8], "reads into": len(buffers)}
    say("writes", notes["GET's writes"])
    facts["GET: our code writes only its blocks, the mark, stock's vector, its stack and state; the +Drive reads too"] = (
        not left and kinds["mark"] == 32 and ok)


def bad_gets(b, facts, notes, say, read, image, whole):
    """every way a trailer cannot be made: stock's answer, the mark that says so, the message, nothing half"""
    from dnfw.recall import trailer as T
    seen = {}

    def without(name, want, answer, says=(NOT_SENT,), flags=T.NOT_MADE, whose=None):
        frame, rest, mark, plain = read(answer) if whose is None else whose(answer)
        seen[name] = o = {"why": WHY[b.u32("trc_why")], "behind": len(rest), "mark": mark, "plain": plain, "says": list(b.texts)}
        say(name, o)
        o["ok"] = (o["why"], rest, mark, plain, tuple(b.texts)) == (want, b"", (flags, 0), True, says)

    sizes = [n for n, _ in b.news]
    for k, n in enumerate(sizes, 1):
        without(f"block {k} of {n} B refused", "drive" if n == 4608 else "memory", b.get(refuse=k))
    facts["GET, each of our allocations refused: no trailer, marked, said"] = (
        all(v["ok"] for v in seen.values()) and len(seen) >= 4)
    notes["allocations of a GET, each refused"] = {"sizes": sizes, "cases": seen}
    more = seen = {}

    code = bytes(b.m.read(BLK_READ, 4))
    again = b.forget()
    b.m.write(BLK_READ, bytes.fromhex("70ff4e75"))           # the +Drive says no: moveq #-1,%d0 ; rts
    b.m.flush()
    without("the +Drive not read", "drive", b.get())
    b.m.write(BLK_READ, code)
    b.m.flush()
    again()
    b.put("smp_pj_loads", b.i32("smp_pj_loads") + 1)         # a LOAD the UI has not followed yet
    without("a LOAD still under way", "busy", b.get())
    b.put("smp_pj_loads", b.i32("smp_pj_loads") - 1)
    noise = os.urandom(1_990_000)
    b.m.write(ER.WORK_IMAGE + 512 + PATTERN * 60, noise)     # (patterns without a record: the image only packs badly)
    big = b.get()

    def large(answer):
        frame, rest = T.split(answer)
        got = ER.lz4_unpack(frame)
        return frame, rest, T.read_mark(got), got[512 + PATTERN * 60:][:len(noise)] == noise
    without("a project too large", "size", big, whose=large)
    b.m.write(ER.WORK_IMAGE, image)
    facts["GET: +Drive error, LOAD under way, too large: no trailer, marked, said"] = all(v["ok"] for v in more.values())
    notes["no trailer"] = more
    facts["and the next GET is whole again"] = b.get() == whole


def run_case(case, cx, facts, notes, say):
    """from emu_recall.run, the two projects saved and A live"""
    out = pathlib.Path(cx["out"])
    cx["jobs"]()                                             # (the working image as stock's worker keeps it)
    cx["files"][7] = bytes(cx["m"].read(ER.WORK_IMAGE, ER.IMAGE_BYTES))
    b = Bench(cx)
    get_case(b, facts, notes, say, out)
    (out / f"{case}.json").write_text(json.dumps({"facts": facts, "notes": notes}, indent=1, default=str))
