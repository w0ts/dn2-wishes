"""Stereo samples in the ColdFire emulator (docs/design/sampling/stereo-import.md; csrc/sampler/frame.h): the `stereo`
scenario of `emu_waverider_menu.py`'s link16 step, the compiled code against a +Drive and a DSP played by Python.

On a build made with DN2_STEREO: the question a computer asks (BEGIN of 2 frames of format 2, 8 bytes accepted), sizes
of 1, 129 and 40,001 frames, a mono sample beside them as ever, the preview's mix, LOAD TO PROJECT, the waveforms (the
louder side), the transients, the slice editor's frames, a slot's preview from inside the sample, a trim, a power cycle.
On an ordinary build only the question: refused, and nothing of it in the library. (Projects' own lists, saved and
loaded, with stereo samples: emu_pools.py with POOLS_STEREO=1.)

SYMS (link16:SYMS.json) must hold the C chunk's functions too (waverider_code.json's c_text_symbols)."""

from __future__ import annotations

import math
import pathlib
import random
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "third_party/multitone/conformance"))
from mtkit import sampleid as SID  # noqa: E402

LIB, LIB_DATA, STORE = 0x700000, 0x700000 + 1 + 256 + 4, 0x600001
PREVIEW_AT = 0xFFFF
IDS_AT, IDS_POOL, IDS_LIB = 0x460000, 0x2000, 0x10000       # ident.c's block: the slots' hashes, the library's
SETTLED = (0, 4)                        # smp_lstate: idle, done


def adler(b: bytes) -> int:
    a, c = 1, 0
    for x in b:
        a = (a + x) % 65521
        c = (c + a) % 65521
    return c << 16 | a


def pack_lr(left: list[int], right: list[int]) -> bytes:
    return b"".join(struct.pack("<hh", a, b) for a, b in zip(left, right, strict=True))


def mix(data: bytes) -> bytes:
    """the mono mix the previews play: (left + right) >> 1"""
    return b"".join(struct.pack("<h", (a + b) >> 1) for a, b in struct.iter_unpack("<hh", data))


class Unit:
    """the firmware as a computer and the panel reach it"""

    def __init__(self, cx: dict):
        self.cx, self.m, self.call, self.long = cx, cx["machine"], cx["call"], cx["long"]
        self.disk, self.pool, self.syms, self.base = cx["disk"], cx["pool"], cx["syms"], cx["base"]
        self.replies: list[bytes] = []

    def on_send(self, uc, _address, _size, _user):
        sp = uc.reg_read(self.cx["K"].UC_M68K_REG_A7)
        at, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
        self.replies.append(bytes(uc.mem_read(at, n)))

    def sx(self, cmd: int, payload: bytes = b"") -> tuple[int | None, bytes]:
        msg = bytes([0xF0, 0, 0x20, 0x3C, 0x7D, 1]) + self.cx["pack7"](struct.pack(">HB", 7, cmd) + payload) + b"\xF7"
        self.m.write(self.cx["scratch"], msg)
        self.replies.clear()
        self.call("smp_rx", self.cx["scratch"], len(msg), 2)
        if not self.replies:
            return None, b""
        r = self.cx["unpack7"](self.replies[-1][6:-1])
        return r[3], r[4:]

    def begin(self, name: str, frames: int, fmt: int) -> int | None:
        return self.sx(18, struct.pack("<IBBI", frames, fmt, 0, 0x3F800000) + name.encode())[0]

    def send(self, name: str, fmt: int, data: bytes, frames: int) -> int | None:
        if self.begin(name, frames, fmt) != 0:
            return None
        for o in range(0, len(data), 300):
            if self.sx(19, struct.pack("<I", o) + data[o:o + 300])[0] != 0:
                return None
        st, r = self.sx(20, struct.pack("<I", adler(data)))
        return struct.unpack("<I", r[:4])[0] if st == 0 else None

    def ret(self, name: str, *args: int) -> int:
        self.call(name, *args)
        v = self.cx["returned_d0"]() & 0xFFFFFFFF
        return v - (1 << 32) if v & 0x80000000 else v

    def step(self, n: int = 1):
        for _ in range(n):
            self.cx["period"]()
            self.call("smp_boot")

    def settle(self, limit: int = 20000) -> bool:
        quiet = 0
        for _ in range(limit):
            self.step()
            quiet = quiet + 1 if self.long("smp_booted") == 2 and self.long("smp_lstate") in SETTLED else 0
            if quiet > 40:
                return True
        return False

    def sectors(self, at: int, n: int) -> bytes:
        return b"".join(self.disk.get(at + k, bytes(512)) for k in range(n))

    def image(self, addr: int, n: int) -> bytes:
        lo = addr - self.base
        return self.sectors(STORE + lo // 512, (lo % 512 + n + 511) // 512)[lo % 512:lo % 512 + n]

    def dsp_bytes(self, off: int, n: int) -> bytes:
        return b"".join(struct.pack("<I", self.pool.get(off // 4 + j, 0)) for j in range((n + 3) // 4))[:n]

    def lib_entry(self, k: int) -> bytes:
        return self.sectors(LIB + 1 + k // 8, 1)[64 * (k % 8):64 * (k % 8) + 64]

    def identities(self, at: int, which: list[int]) -> list[int]:
        """the identity engine's words (csrc/sampler/ident.c IDS, services.h)"""
        base = self.cx["SM"].MIRROR + IDS_AT + at
        return [struct.unpack(">I", self.m.read(base + 4 * k, 4))[0] for k in which]

    def entry(self, slot: int) -> tuple[int, ...]:
        return struct.unpack_from("<4I", self.sectors(STORE, 8), 8 + 16 * slot)

    def dsp_entry(self, slot: int) -> tuple[int, ...]:
        return tuple(self.pool.get(2 + 4 * slot + j, 0) for j in range(4))


def question(u: Unit) -> dict:
    """does the firmware take stereo? BEGIN "STEREO?", WRITE 8 zero bytes, then an END that cannot match: nothing kept"""
    begun = u.begin("STEREO?", 2, 2)
    st, r = u.sx(19, struct.pack("<I", 0) + bytes(8))
    end = u.sx(20, struct.pack("<I", 0xFFFFFFFF))[0]
    return {"begin": begun, "write": st, "at": struct.unpack("<I", r[:4])[0] if len(r) >= 4 else None, "end": end,
            "used": struct.unpack_from("<I", u.sx(16)[1], 8)[0], "index": any(u.sectors(LIB + 1, 256))}


def stereo_sound(n: int) -> bytes:
    """left quiet, right loud with a hit at each quarter; the two never the same"""
    right = [int(29000 * math.exp(-(k % (n // 4 + 1)) / 900) * math.sin(k * 0.21)) for k in range(n)]
    return pack_lr([int(2500 * math.sin(k * 0.05)) for k in range(n)], right)


def played(u: Unit, limit: int = 4000) -> tuple[int, int, int] | None:
    for _ in range(limit):
        u.step()
        pv = [p for p in u.cx["dsp"].get("previews", []) if p[0] == PREVIEW_AT and p[2] > 0]
        if pv:
            u.settle()
            return pv[-1]
    return None


def run(cx: dict) -> dict:
    u = Unit(cx)
    hook = cx["uc"].hook_add(cx["UC_HOOK_CODE"], u.on_send, begin=cx["sender"], end=cx["sender"])
    try:
        return checks(u)
    finally:
        cx["uc"].hook_del(hook)


def checks(u: Unit) -> dict:
    facts: dict[str, bool] = {}
    notes: dict[str, object] = {}
    u.disk.clear()
    u.m.write(u.syms["smp_lib_state"], bytes(4))
    u.step(50)
    q = notes["question"] = question(u)
    if "smp_st_preview" not in u.syms:                      # an ordinary build
        facts["the question: refused, nothing kept"] = q["write"] == 1 and q["used"] == 0 and not q["index"]
        return {"facts": facts, "notes": notes, "ok": all(facts.values())}
    facts["the question: 8 bytes accepted, nothing kept"] = (
        q["begin"] == 0 and q["write"] == 0 and q["at"] == 8 and q["end"] == 1 and q["used"] == 0 and not q["index"])
    facts["an unknown format refused"] = u.begin("ODD", 100, 3) == 1

    rng = random.Random(12)
    noise = {n: bytes(rng.randrange(256) for _ in range(4 * n)) for n in (1, 129)}
    big, mono = stereo_sound(40001), b"".join(struct.pack("<h", int(20000 * math.sin(k * 0.1))) for k in range(5001))
    sent = [("MONO A", 1, mono, 5001), ("STEREO BIG", 2, big, 40001), ("ONE", 2, noise[1], 1), ("ODD", 2, noise[129], 129),
            ("MONO B", 1, mono[::-1], 5001)]
    idx = [u.send(*s) for s in sent]
    lib_ok, extents = [], []
    for k, (_name, fmt, data, frames) in zip(idx, sent, strict=True):
        if k is None:
            lib_ok.append(False)
            continue
        e = u.lib_entry(k)
        at, fr, _rate = struct.unpack_from("<3I", e)
        ns = struct.unpack_from("<I", e, 20)[0]
        extents.append((at, at + ns))
        lib_ok.append(fr == frames and e[12] == fmt and ns == (len(data) + 511) // 512
                      and u.sectors(at, ns) == data.ljust(512 * ns, b"\0"))
    listed = u.sx(21, struct.pack("<H", 0))[1]
    shown = [listed[4 + 31 * j + 7:4 + 31 * j + 31].split(b"\0")[0].decode() for j in range(4)]
    notes["library"] = {"idx": idx, "ok": lib_ok, "list": [len(listed), list(listed[128:]), shown]}
    facts["LIST as before, then the four samples' formats"] = (
        len(listed) == 132 and list(listed[128:]) == [1, 2, 2, 2] and shown == [s[0] for s in sent[:4]])
    extents.sort()
    facts["each sample whole in the library, its sectors its own"] = all(lib_ok) and all(
        a[1] <= b[0] for a, b in zip(extents, extents[1:], strict=False))
    if not all(lib_ok):
        return {"facts": facts, "notes": notes, "ok": False}
    keys = [k for k in idx if k is not None]
    k_mono, k_big, _k_one, k_odd, _k_b = keys
    std = [SID.identity(SID.pcm_be_from_le(d), f)[0] for _n, f, d, _fr in sent]
    facts["an import's identity is the standard's, two channels for a stereo sample"] = u.identities(IDS_LIB, keys) == std

    # LOAD TO PROJECT
    for k in keys:
        u.call("smp_lib_load", k)
    u.step(400)
    u.settle()
    slots, pool_ok, ext = {}, [], []
    for (name, fmt, data, frames), k in zip(sent, keys, strict=True):
        s = u.ret("smp_lib_slot_of", k)
        slots[name] = s
        pe = u.entry(s) if s >= 0 else (0, 0, 0, 0)
        ext.append((pe[0], pe[0] + (len(data) + 511) // 512 * 512))
        pool_ok.append(s >= 0 and pe[1] == frames and pe[3] == fmt and u.image(pe[0], len(data)) == data
                       and u.dsp_entry(s) == pe and u.dsp_bytes(pe[0] - u.base, len(data)) == data)
    ext.sort()
    notes["project"] = {"slots": slots, "ok": pool_ok}
    facts["LOAD TO PROJECT: every sample whole on the +Drive and in the DSP, none over another"] = all(pool_ok) and all(
        a[1] <= b[0] for a, b in zip(ext, ext[1:], strict=False))
    if not all(pool_ok):
        return {"facts": facts, "notes": notes, "ok": False}
    s_big, s_mono = slots["STEREO BIG"], slots["MONO A"]
    # the slots' identities, found by the poll (the sidecar's); 2026-12-25: a stereo one's too (the kit's MT_IDS_STEREO)
    u.step(200)
    held = u.identities(IDS_POOL, list(slots.values()))
    notes["slot_identities"] = {"stereo_known": [h == s for h, s, x in zip(held, std, sent, strict=True) if x[1] == 2]}
    facts["every slot's identity is the standard's, a stereo one's too"] = held == std

    # the +DRIVE's preview: the mix, silence after an odd end (it needs a project's pool to play from: as ever)
    want = mix(big)
    prev = []
    for name, k, w in (("big", k_big, want), ("odd", k_odd, mix(noise[129])), ("mono", k_mono, mono)):
        u.cx["dsp"].pop("previews", None)
        asked = u.ret("smp_lib_preview", k)
        pv = played(u)
        got = u.dsp_bytes(pv[1], (len(w) + 511) // 512 * 512) if pv else b""
        frames = len(w) // 2 if name != "mono" else (len(w) + 511) // 512 * 256     # (a mono one plays to its last sector's end)
        prev.append(asked == 0 and pv is not None and pv[2] == frames and len(got) > 0 and got == w.ljust(len(got), b"\0"))
        notes["preview " + name] = {"asked": asked, "cmd": pv, "ok": prev[-1]}
        u.call("smp_lib_preview_stop")
        u.step(20)
    facts["a library preview is the mono mix"] = all(prev)

    # the waveforms: the right side, the louder one
    loud = [max(abs(a), abs(b)) for a, b in struct.iter_unpack("<hh", big)]
    ov = u.m.read(u.ret("smp_overview", s_big) & 0xFFFFFFFF, 100)
    want_ov = [0] * 100
    for i in range(0, 40001, 16):
        col = (i >> 6) * 100 // ((40001 >> 6) + 1)
        want_ov[col] = max(want_ov[col], min(loud[i], 32767) >> 7)
    notes["overview"] = list(ov[:12])
    facts["the waveform is the louder side"] = list(ov) == want_ov and max(ov) > 200
    an = u.ret("smp_analyse", s_big)
    u.step(30)
    hires = u.m.read(u.ret("smp_hires") & 0xFFFFFFFF, 1024)
    want_hi = [0] * 1024
    for i, v in enumerate(loud):
        col = (i >> 6) * 1024 // ((40001 >> 6) + 1)
        want_hi[col] = max(want_hi[col], min(v, 32767) >> 7)
    n_on = u.ret("smp_onsets", u.cx["scratch"], 64)
    ons = list(struct.unpack(f">{n_on}I", u.m.read(u.cx["scratch"], 4 * n_on))) if 0 < n_on <= 64 else []
    notes["analysis"] = {"started": an, "onsets": ons}
    facts["the slice editor's waveform is the louder side, its transients the four hits"] = (
        an == 0 and list(hires) == want_hi and len(ons) == 4
        and all(abs(o - 10001 * j) <= 256 for j, o in enumerate(ons)))

    # the slice editor's own frames, at an odd place and at the most it reads
    fine = []
    for f0, n in ((777, 1000), (31001, 8192), (40000, 1)):
        at = u.ret("smp_frames_read", s_big, f0, n) & 0xFFFFFFFF
        fine.append(at != 0 and u.m.read(at, 2 * n) == want[2 * f0:2 * (f0 + n)])
    at = u.ret("smp_frames_read", s_mono, 333, 500) & 0xFFFFFFFF
    fine.append(at != 0 and u.m.read(at, 1000) == mono[666:1666])
    notes["fine"] = fine
    facts["the slice editor's frames: a stereo sample's mix, a mono one's own"] = all(fine)

    # a slot's preview from inside the sample, looping, and past what a preview holds
    u.cx["dsp"].pop("previews", None)
    asked = u.ret("smp_st_preview", s_big, 1235, 9000, 1)
    pv = played(u)
    got = u.dsp_bytes(pv[1], 2 * (9000 - 1235)) if pv else b""
    refused = [u.ret("smp_st_preview", s_mono, 0, 100, 0), u.ret("smp_st_preview", s_big, 0, 40002, 0)]
    u.call("smp_lib_preview_stop")
    u.step(20)
    notes["slot_preview"] = {"asked": asked, "cmd": pv, "refused": refused}
    facts["a slot's preview is the mix of the frames asked for"] = (
        asked == 0 and pv is not None and pv[2] == 9000 - 1235 and got == want[2 * 1235:2 * 9000] and refused == [-1, -1])
    u.settle()

    # a trim keeps whole frames of both sides; the mono one beside it as ever
    before = u.entry(s_big), u.entry(s_mono)
    r = u.ret("smp_trim", s_big, 1001, 30001), u.ret("smp_trim", s_mono, 1001, 4001)
    u.step(200)
    u.settle()
    after = u.entry(s_big), u.entry(s_mono)
    notes["trim"] = {"ret": r, "before": before, "after": after}
    facts["a trim moves 4 bytes a stereo frame, 2 a mono one"] = (
        r == (0, 0) and after[0][:2] == (before[0][0] + 4000, 29001) and after[1][:2] == (before[1][0] + 2000, 3001)
        and u.dsp_entry(s_big) == after[0] and u.image(after[0][0], 400) == big[4000:4400])

    # a power cycle: the pool as it was
    u.m.write(u.syms["smp_booted"], bytes(4))
    u.pool.clear()
    u.settle()
    again = []
    for (name, _fmt, data, _frames) in sent:
        s, cut = slots[name], {"STEREO BIG": 4000, "MONO A": 2000}.get(name, 0)
        pe = u.entry(s)
        n = pe[1] * (2 if pe[3] & 0xFF == 1 else 4)
        again.append(pe[1] > 0 and u.dsp_entry(s) == pe and u.dsp_bytes(pe[0] - u.base, n) == data[cut:cut + n])
    notes["power_cycle"] = again
    facts["after a power cycle every sample is in the DSP again, whole"] = all(again)
    return {"facts": facts, "notes": notes, "ok": all(facts.values())}
