"""The sample loader against a model DSP and a model clock, in unicorn (docs/design/sampling/load-speed.md, stage 2).

    python scripts/load_speed_sim.py SYMS.json [--case NAME ...] [--out RESULT.json]

SYMS.json: scripts/load_speed_syms.py's output for the build under test. The build's own smp_boot (the UI pass: the loader,
the analysis, LOAD TO PROJECT's copy) and smp_tdm (the audio interrupt: the link's packets) run; Python plays the DSP (each
packet that checks out written into a model pool; VERIFY summed VERIFY_WORDS words a block, its answer in the SPI reply's
status) and the +Drive (an image in memory). The clock, in audio periods (1,500 a second):

  a UI pass every UI_PERIODS (45: ~30 ms) after the last one ended; a pass lasts its own work: its instructions at
  INSTR_PER_PERIOD (28,000 a ms), its +Drive reads at READ_MS_64K and writes at WRITE_MS_64K (the DN2's measured rates);
  the audio interrupt runs every period meanwhile.

Measured, not the DN2's numbers: the model's. What it is for: the same model before and after a change (the factor), and
the DSP's pool at the end compared byte for byte with the image (the bit-exact check: every byte of every slot's frames,
its slice table and its entry, as the DSP holds them, is the +Drive image's).

Cases (one slot of mono int16 frames unless said): 1mb, 10mb, kit16 (16 one-shots of ~60 KB), st10mb (stereo, 10 MB).
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import random
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import load_speed_count as C                            # noqa: E402

UI_PERIODS = 45
INSTR_PER_PERIOD = 28_000 * 2 // 3                     # 0.667 ms a period
READ_MS_64K, WRITE_MS_64K = 10.0, 5.8
PERIOD_MS = 1000.0 / 1500.0
CMD_OFFSET, CMD_WORDS, RX_WORDS = 0xF00, 6, 124
TDM_TAG, RX_MAGIC, STATUS_MAGIC, LINK_SEED = 0xA5, 0x5A32, 0x5A00, 0x1D0F
CMD_VERIFY = 7
STORE_MAGIC = 0x444E3251
TDM_TX = (0x4E6E8100, 0x4E6E8900)
L_DONE = 4
KINDS = dict(enumerate(("BLANK", "FRAMES", "ENTRY", "FULL", "AREA", "TABLES", "READY", "PREVIEW", "HEAD", "LIB")))
MIRROR = 0x46B00000
POOL_IMAGE_BYTES = 400 << 20                         # the DSP's pool, whole


def checksum(b: bytes) -> int:
    a, s = 1, 0
    for x in b:
        a = (a + x) & 0xFFFFFFFF
        s = (s + a) & 0xFFFFFFFF
    return ((s << 16) ^ a) & 0xFFFFFFFF


class Dsp:
    """the DSP's side of the link, as dnfw.sampler.program's tdm_rx and verify_step do it"""

    def __init__(self, verify_words: int, loss: float = 0.0) -> None:
        self.pool = bytearray(POOL_IMAGE_BYTES)
        self.loss = loss                                # a packet lost now and then (the retries' path)
        self.rnd = random.Random(7)
        self.lost = 0
        self.vw = verify_words
        self.taken = None
        self.v = None                                   # [pos, end, a, b, seq]
        self.vdone, self.va, self.vb = 0, 0, 0
        self.packets = self.bad = 0

    def packet(self, mem: bytes) -> None:
        if self.loss and self.rnd.random() < self.loss:
            self.lost += 1
            return
        w = struct.unpack(">512I", mem)
        units = [w[16 * (i >> 3) + 8 + (i & 7)] for i in range(256)]
        if any((u >> 16) & 0xFF != TDM_TAG for u in units) or units[0] & 0xFFFF != RX_MAGIC:
            return
        v = [u & 0xFFFF for u in units]
        if (LINK_SEED + sum(v[:255])) & 0xFFFF != v[255]:
            self.bad += 1
            return
        off, n = v[2] | v[3] << 16, v[252]
        if n > RX_WORDS:
            return
        self.packets += 1
        words = [v[4 + 2 * j] | v[5 + 2 * j] << 16 for j in range(n)]
        self.pool[4 * off:4 * off + 4 * n] = struct.pack(f"<{n}I", *words)
        if off == CMD_OFFSET // 4 and n == CMD_WORDS and words[0] != self.taken:
            self.taken = words[0]
            if words[1] == CMD_VERIFY:
                self.v = [words[2], words[2] + words[3], 0, 0, words[0] & 0xFFFF]

    def block(self) -> None:
        if not self.v:
            return
        pos, end, a, b, seq = self.v
        n = min(self.vw, end - pos)
        for x in struct.unpack_from(f"<{n}I", self.pool, 4 * pos):
            a = (a + x) & 0xFFFFFFFF
            b = (b + a) & 0xFFFFFFFF
        pos += n
        self.v = [pos, end, a, b, seq]
        if pos >= end:
            self.vdone, self.va, self.vb, self.v = seq, a, b, None

    def status(self) -> bytes:
        h = [0] * 16
        h[0] = STATUS_MAGIC
        h[10], h[11], h[12], h[13], h[14] = self.va & 0xFFFF, self.va >> 16, self.vb & 0xFFFF, self.vb >> 16, self.vdone
        h[15] = (LINK_SEED + sum(h[:15])) & 0xFFFF
        return struct.pack(">16H", *h)


class Sim:
    def __init__(self, syms: dict, verify_words: int, loss: float = 0.0) -> None:
        self.x = C.Box(syms["symbols"], syms["kinds"])
        self.S = syms["symbols"]
        self.dsp = Dsp(verify_words, loss)
        self.period = 0
        self.passes = 0
        self.write_b = 0
        self.x.u.hook_add(C.UC_HOOK_CODE, self._io, begin=C.BLK_WRITE, end=C.BLK_WRITE)
        self.sync_at = {C.BLK_READ, C.BLK_WRITE} | {self.S[n] for n in ("job_start", "smp_command") if n in self.S}
        for a in self.sync_at:
            self.x.u.hook_add(C.UC_HOOK_CODE, self._sync, begin=a, end=a)
        self.skip = None                                # the sync point a pass resumes at (its hook passes once)
        self.io_ms = 0.0                                # this pass's +Drive time so far
        self.isr_n = 0                                  # instructions the interrupt ran inside this pass
        self.done_in_pass = 0                           # periods run inside this pass
        self.in_isr = False
        self.in_pass = False
        rp = self.S.get("skl_rpub")
        self.reply = None
        if rp:
            a = struct.unpack(">I", self.x.u.mem_read(rp, 4))[0]
            if not 0x80000000 <= a < 0x80020000:
                a = 0x800053A4
                self.x.w32(rp, a)
            self.reply = a + C.REPLY_TAIL_AT
        else:
            self.reply = 0x800053A4 + C.REPLY_TAIL_AT

    def _io(self, u, pc, size, _) -> None:
        if self.skip == pc:
            return
        sp = u.reg_read(C.UC_M68K_REG_A7)
        sector, n, buf = struct.unpack(">III", u.mem_read(sp + 4, 12))
        off = (sector - C.STORE_SECTOR - 1) * 512
        if 0 <= off and off + n <= len(self.x.image):
            self.x.image[off:off + n] = u.mem_read(buf, n)
        self.write_b += n

    def _sync(self, u, pc, size, _) -> None:
        """the pass stops here: the audio interrupt runs for the time the pass took so far (its instructions at
        28,000 a ms, its +Drive reads and writes at the DN2's rates), then the pass goes on. (Sync points: a read, a
        write, a job started, a command queued: what the link's timing depends on)"""
        if self.in_isr or not self.in_pass:
            return
        if self.skip == pc:
            self.skip = None
            return
        if pc in (C.BLK_READ, C.BLK_WRITE):
            n = struct.unpack(">I", u.mem_read(u.reg_read(C.UC_M68K_REG_A7) + 8, 4))[0]
            self.io_ms += (READ_MS_64K if pc == C.BLK_READ else WRITE_MS_64K) * n / 65536
        self.stop_pc = pc
        u.emu_stop()

    def _owed(self) -> int:
        ms = (self.x.count - self.isr_n) / 28_000 + self.io_ms
        return int(ms / PERIOD_MS) - self.done_in_pass

    def _isr_ticks(self, n: int) -> None:
        """N periods of the audio interrupt inside the pass: its own stack below the pass's, every register kept"""
        u = self.x.u
        for _ in range(n):
            ctx = u.context_save()
            c0 = self.x.count
            sp = (u.reg_read(C.UC_M68K_REG_A7) - 0x1000) & ~3
            h = self.period & 1
            u.mem_write(sp, struct.pack(">II", C.RET, h))
            u.reg_write(C.UC_M68K_REG_A7, sp)
            u.mem_write(self.reply, self.dsp.status())
            self.in_isr = True
            u.emu_start(self.S["smp_tdm"], C.RET, count=50_000_000)
            self.in_isr = False
            self._after_isr(h)
            u.context_restore(ctx)
            self.isr_n += self.x.count - c0
            self.done_in_pass += 1

    def _after_isr(self, h: int) -> None:
        self.dsp.packet(bytes(self.x.u.mem_read(TDM_TX[h], 2048)))
        self.x.u.mem_write(TDM_TX[h], bytes(2048))     # (stock's frame writes its zeros there: no packet twice)
        self.dsp.block()
        self.period += 1

    def tick(self) -> None:
        h = self.period & 1
        self.x.u.mem_write(self.reply, self.dsp.status())
        self.x.call("smp_tdm", h)
        self._after_isr(h)

    def ui_pass(self) -> None:
        """one UI pass (smp_boot), the interrupt running inside it at its sync points, then the pass's gap"""
        u, x = self.x.u, self.x
        self.io_ms, self.isr_n, self.done_in_pass, self.skip = 0.0, 0, 0, None
        sp = C.SP - 4
        u.mem_write(sp, struct.pack(">I", C.RET))
        u.reg_write(C.UC_M68K_REG_SR, 0x2700)
        u.reg_write(C.UC_M68K_REG_A7, sp)
        x.count = 0
        pc = self.S["smp_boot"]
        self.in_pass = True
        while True:
            self.stop_pc = None
            try:
                u.emu_start(pc, C.RET, count=200_000_000)
            except C.UcError as e:
                raise SystemExit(f"smp_boot: {e} at {u.reg_read(C.UC_M68K_REG_PC):#x}")
            pc = u.reg_read(C.UC_M68K_REG_PC)
            if pc == C.RET and self.stop_pc is None:
                break
            if pc == self.stop_pc:
                self.skip = pc                          # (stopped before it: its hooks pass once)
            self._isr_ticks(max(0, self._owed()))
        self.in_pass = False
        self.passes += 1
        self._isr_ticks(max(0, self._owed()))
        for _ in range(UI_PERIODS):
            self.tick()

    def run(self, done, limit_s: float) -> float:
        p0 = self.period
        self.by_kind = collections.Counter()            # periods spent while the loader held each kind of range
        self.walk_at = []                               # (period, smp_walk) at each change of smp_walk
        while not done():
            kind, at = self.x.r32("l_kind"), self.period
            self.ui_pass()
            self.by_kind[KINDS.get(kind, str(kind))] += self.period - at
            w = self.x.r32("smp_walk")
            if not self.walk_at or self.walk_at[-1][1] != w:
                self.walk_at.append((self.period - p0, w))
            if (self.period - p0) * PERIOD_MS > limit_s * 1000:
                raise SystemExit(f"not done after {limit_s} s of model time")
        return (self.period - p0) * PERIOD_MS / 1000


def image_for(slots: list[tuple[int, int]], seed: int = 1) -> tuple[bytearray, list[tuple[int, int, int]]]:
    """an image (header sector first) with SLOTS (frames, fmt) after the directory page -> (image, [(off, bytes, k)])"""
    rnd = random.Random(seed)
    d = bytearray(0x1000)
    at, placed = 0x1000, []
    for k, (frames, fmt) in enumerate(slots):
        n = frames * (2 if fmt == 1 else 4)
        struct.pack_into("<IIII", d, 8 + 16 * k, C.POOL_DDR + at, frames, 48000, fmt)
        d[2056 + 8 * k:2056 + 8 * k + 7] = f"S{k:06d}".encode()
        placed.append((at, n, k))
        at = (at + n + 511) & ~511
    struct.pack_into("<II", d, 0, C.POOL_MAGIC, len(slots))
    img = bytearray(512 + at)
    img[512:512 + 0x1000] = d
    for off, n, _k in placed:
        img[512 + off:512 + off + n] = rnd.randbytes(n)
    hdr = [0] * 128
    hdr[0], hdr[1], hdr[2], hdr[3] = STORE_MAGIC, 2, at, checksum(bytes(d))
    hdr[4] = (~hdr[0] ^ hdr[2] ^ hdr[3]) & 0xFFFFFFFF
    img[:512] = struct.pack(">128I", *hdr)
    return img, placed


CASES = {
    "1mb": [(524_288, 1)],
    "10mb": [(5_242_880, 1)],
    "kit16": [(30_000 + 97 * k, 1) for k in range(16)],
    "st10mb": [(2_621_440, 2)],
}


def run_case(syms: dict, name: str, verify_words: int, loss: float = 0.0, pool_out: str | None = None) -> dict:
    s = Sim(syms, verify_words, loss)
    img, placed = image_for(CASES[name])
    s.x.image = img[512:]                               # the image's byte 0 is sector STORE_SECTOR + 1
    hdr_sector = bytes(img[:512])
    s.x.hdr_sector = hdr_sector
    x = s.x
    x.w32("smp_booted", 2)
    x.w32("smp_tables", 2)
    x.w32("ram_top", 400 << 20)
    for _ in range(4):                                  # the identity engine and the rest settle
        s.ui_pass()
    x.call("smp_load")
    t = s.run(lambda: x.r32("smp_lstate") == L_DONE, 1200)
    exact = all(bytes(s.dsp.pool[off:off + n]) == bytes(img[512 + off:512 + off + n]) for off, n, _k in placed)
    dir_ok = all(bytes(s.dsp.pool[8 + 16 * k:24 + 16 * k]) == bytes(img[512 + 8 + 16 * k:512 + 24 + 16 * k])
                 for _o, _n, k in placed)
    total = sum(n for _o, n, _k in placed)
    w = s.walk_at
    frames_s = (w[-1][0] - w[0][0]) * PERIOD_MS / 1000 if len(w) > 1 else 0.0
    moved = w[-1][1] - w[0][1] if len(w) > 1 else 0
    if pool_out:                                        # the whole model pool, for a diff between builds
        pathlib.Path(f"{pool_out}-{name}.bin").write_bytes(bytes(s.dsp.pool))
    seen = bytes(x.u.mem_read(MIRROR + 0x1000, 0xF000)) + bytes(x.u.mem_read(MIRROR + 0x220000, 0xCA00))
    return {"case": name, "bytes": total, "model_s": round(t, 2), "MB_per_s": round(total / t / 1e6, 3),
            "passes": s.passes, "periods": s.period, "dsp_packets": s.dsp.packets, "bad_packets": s.dsp.bad,
            "retries": x.r32("smp_retries"), "lost": s.dsp.lost, "loss": loss,
            "verify_words": verify_words, "frames_exact": exact, "entries_exact": dir_ok,
            "pool_sha256": hashlib.sha256(s.dsp.pool).hexdigest()[:16],
            "frames_MB_per_s": round(moved / frames_s / 1e6, 3) if frames_s else None,
            "by_kind_s": {k: round(v * PERIOD_MS / 1000, 2) for k, v in sorted(s.by_kind.items())},
            "ui_sha256": hashlib.sha256(seen).hexdigest()[:16]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("syms")
    ap.add_argument("--case", action="append")
    ap.add_argument("--verify-words", type=int, default=256, help="256 with voices sounding, 1024 with none")
    ap.add_argument("--loss", type=float, default=0.0, help="the share of packets the model DSP drops")
    ap.add_argument("--out")
    ap.add_argument("--pool-out", help="write each case's model pool to POOL_OUT-CASE.bin")
    a = ap.parse_args()
    syms = json.loads(pathlib.Path(a.syms).read_text())
    out = []
    for c in a.case or list(CASES):
        out.append(run_case(syms, c, a.verify_words, a.loss, a.pool_out))
        print(json.dumps(out[-1]), flush=True)
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
