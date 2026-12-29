"""(2.2, Voyce) big lamps in the lamps scenario (scripts/emu_lamps.py): files past LAMP_FILE_MAX (128 KB), up to
LAMP_BIG_MAX (the 2 MiB store), read by lamps.c in 64 KB windows (lamp_one big_stream; the send's cache_read, big_copy).

One power-on with, in this order: BIGLAY (its big unit not the last entry: LS_BIG), BIGCRC (a byte past the first 128 KB
changed, the file's CRCs left: LS_CRC, so the stream's CRC is the one that saw it), BIG1 (a small unit, then a unit of
640 KB with a const area), BIG2 (one unit of 300 KB), BIG3 (a third big lamp: LS_BIG, BIG_LAMPS 2), and the voyce lamp
itself (tools/dn2lamps.py pack-voyce: an ABI lamp whose unit's import words lie past the first 128 KB, and its ColdFire
module) on a power-on of its own. Each: the library and the states lamp.py's, word for word; the voyce lamp's power-on
length in periods (1,500 a second) is the measured cost of a 0.85 MB lamp, and its ColdFire module's hook answers
the text hook as vy_text.c says. Every lamp of these deleted after."""
from __future__ import annotations

import random
import struct

PERIODS_A_SECOND = 1500


def _rec_const(mach: int, place: int, code: list[int], data: bytes) -> list[int]:
    """a unit record of CODE with one const area of DATA (reloc.Area A_CONST), no relocations"""
    from dnfw.waverider import loader as LD
    from dnfw.waverider import reloc
    ars = [reloc.Area(reloc.A_CONST, 0, 2, len(data), data)]
    return ([LD.UNIT_MAGIC, mach, LD.POOL_DM + place, len(code), 0, sum(code) & 0xFFFFFFFF, 0, reloc.word7(ars)]
            + code + reloc.areas_words(ars))


def synthetic(base_key: int, rec, free: int) -> list[tuple[str, bytes]]:
    from dnfw.waverider import lamp as L
    rng = random.Random(22)

    def lamp(name: str, *recs: list[int]) -> bytes:
        return L.pack(L.Lamp(id=name[:8], name=name, base_key=base_key,
                             entries=tuple(L.unit_entry(r, g) for g, r in enumerate(recs))))
    big640 = _rec_const(231, free + 0x260, [5, 6, 7], rng.randbytes(640 << 10))
    lay = lamp("BIGLAY", _rec_const(232, free + 0x280, [1], rng.randbytes(200 << 10)), rec(233, free + 0x2A0, [9]))
    crc = bytearray(lamp("BIGCRC", _rec_const(234, free + 0x2C0, [2], rng.randbytes(300 << 10))))
    crc[L.FILE_MAX + 0x1234] ^= 0x40
    return [("BIGLAY", lay), ("BIGCRC", bytes(crc)),
            ("BIG1", lamp("BIG1", rec(235, free + 0x2E0, [3, 4]), big640)),
            ("BIG2", lamp("BIG2", _rec_const(236, free + 0x300, [8], rng.randbytes(300 << 10)))),
            ("BIG3", lamp("BIG3", _rec_const(237, free + 0x320, [9], rng.randbytes(200 << 10))))]


def voyce_file() -> bytes:
    import dn2lamps as T
    return T.pack_voyce()


def hook_texts(cx: dict, cfl: dict, word: int) -> dict[str, object]:
    """the wide-text hook's answers for Voyce's word: the claim, SYL 0 and PTCH 64, 75. (2.2.0, POOL22) HOOK_WIDE_TEXT is a
    shared hook (cfmods.c cf_ask): its takers are on the chain, Voyce's module the last one taken; its word stays the stub"""
    from dnfw.waverider import cflamp as CF
    m, call_at = cx["machine"], cx["call_at"]
    word_of = cfl["cf_hook"] + 4 * CF.HOOK_WIDE_TEXT
    n_at, id_at, fn_at, _cmax = cfl["cf_chain"]
    n = struct.unpack(">I", bytes(m.read(n_at, 4)))[0]
    takers = [struct.unpack(">I", bytes(m.read(fn_at + 4 * j, 4)))[0] for j in range(min(n, _cmax))
              if struct.unpack(">I", bytes(m.read(id_at + 4 * j, 4)))[0] == CF.HOOK_WIDE_TEXT]
    hook = takers[-1] if takers else cfl["cf_stub"]
    buf = cx["scratch"]
    out: dict[str, object] = {"hook_is_stub": hook == cfl["cf_stub"],
                              "word_is_stub": struct.unpack(">I", bytes(m.read(word_of, 4)))[0] == cfl["cf_stub"]}

    def ask(j: int, w: int) -> tuple[int, str]:
        m.write(buf, bytes(16))
        r = call_at(hook, word, j, w, buf)
        return r, bytes(m.read(buf, 16)).split(b"\0")[0].decode("ascii", "replace")
    out["claim"] = ask(0xFFFFFFFF, 0xFFFFFFFF)[0]
    out["other_word"] = call_at(hook, word ^ 1, 0xFFFFFFFF, 0xFFFFFFFF, 0)
    from dnfw.voyce import lamp as VL
    out["syl0"] = ask(VL.order().index("SYL"), 0)
    out["ptch64"] = ask(VL.order().index("PTCH"), 64 << 8)
    out["ptch75"] = ask(VL.order().index("PTCH"), 75 << 8)
    out["size"] = ask(VL.order().index("SIZE"), 64 << 8)
    return out


def run(cx: dict, sx, send, power_on, same, rec, base_key: int, free: int, out: dict, cf_reset, cfl: dict) -> dict[str, bool]:
    from dnfw.waverider import lamp as L
    from dnfw.waverider import lampdesc as LDS
    from dnfw.voyce import lamp as VL
    checks: dict[str, bool] = {}
    for c in power_on("before big")["status"]:
        sx(22, struct.pack("<H", c["k"]))
    files = synthetic(base_key, rec, free)
    ks = [send(nm, L.FMT, len(f), 0, f) for nm, f in files]
    checks["BIG: the big lamps go in through BEGIN / WRITE / END"] = None not in ks
    cf_reset()
    po = power_on("big")
    ok = same(po, [(f, 0) for _n, f in files], "power-on, big lamps")
    st = [s[1] for s in out["power-on, big lamps"]["states"]]
    out["big_states"] = st
    want = [L.LS_BIG, L.LS_CRC, L.LS_OK, L.LS_OK, L.LS_BIG]
    checks["BIG: BIGLAY (unit not last) and BIG3 (a third) LS_BIG, BIGCRC (past 128 KB) LS_CRC, BIG1 and BIG2 in; the "
           "library and the states lamp.py's, word for word"] = ok and st == [L.STATE_TEXT[s] for s in want]
    for k in ks:
        sx(22, struct.pack("<H", k))
    cf_reset()
    p0 = power_on("no lamp")                   # (the same power-on with nothing installed: its own length, to subtract)
    data = voyce_file()
    out["voyce_bytes"] = len(data)
    k = send("VOYCE", L.FMT, len(data), 0, data)
    cf_reset()
    po = power_on("voyce")
    ok = same(po, [(data, 0)], "power-on, voyce")
    s = out["power-on, voyce"]["states"]
    word = LDS.wide_word(VL.OWNER, VL.MACHINE)
    texts = hook_texts(cx, cfl, word)
    first = VL.syllables()[voice_in_emulator(cx)][0]
    out["voyce"] = {"periods": po["periods"], "periods_no_lamp": p0["periods"],
                    "seconds_more": (po["periods"] - p0["periods"]) / PERIODS_A_SECOND, "lib_bytes": po["lib_bytes"],
                    "texts": texts, "states": s, "syl0_want": first}
    checks["VOYCE: in, its unit, description and ColdFire module; the library lamp.py's, word for word (its import words "
           "past the first 128 KB)"] = ok and k is not None and len(s) == 1 and s[0][1] == L.STATE_TEXT[L.LS_OK] and s[0][2] == 1
    checks["VOYCE: its hook claims Voyce's machine alone, SYL 0 the track's voice's first syllable, PTCH 64 '0.0' and 75 "
           "'2.1', SIZE left to the page"] = (
        not texts["hook_is_stub"] and texts["claim"] == 1 and texts["other_word"] == 0 and texts["syl0"] == (1, first)
        and texts["ptch64"] == (1, "0.0") and texts["ptch75"] == (1, "2.1") and texts["size"][0] == 0)
    sx(22, struct.pack("<H", k))
    return checks


def voice_in_emulator(cx: dict) -> int:
    """the voice vy_text.c reads for the active track, read here the same way (no kit: voice 0)"""
    from dnfw.voyce import lamp as VL
    m = cx["machine"]
    kit = struct.unpack(">I", bytes(m.read(VL.BASE_RAM["VY_KIT"], 4)))[0]
    t = bytes(m.read(VL.BASE_RAM["VY_TRACK"], 1))[0]
    if not kit or t > 15:
        return 0
    k = min(bytes(m.read(kit + 52 + 1163 * t + 20 + 2 * 25, 1))[0], 127)
    return min((k * 6) >> 7, 5)
