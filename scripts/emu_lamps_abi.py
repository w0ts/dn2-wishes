"""ABI 1.0 lamps on the emulator (docs/design/dsp-load/plugins.md 12.4; scripts/emu_lamps.py's link16 `lamps` scenario, under
the RAM guard as every emulator step): csrc/sampler/lamps.c's import and site resolution (abi_resolve) and the format 2
header, held to dnfw.waverider.lamp / abirec (the reference), and the hostile lamps it must refuse:

- an ABI lamp of TRX-SD's unit (format 2, key 0, ABI 1.0; a version 3 entry: its references to the base as import links,
  its sites named): in, its record in the library this build's, word for word lamp.py's;
- (2.1) an ABI lamp of an older minor (2.0.0's 1.0 on a 1.1 base), a later minor, another major, 0.x: skipped quietly,
  LS_OTHER ("for another Wishes version"), nothing of it in;
- an import word whose index is past the base's list, one of the other kind, one on a field that does not hold its link,
  a site past its kind's table: that unit refused (W_IMPORT), the lamp PART; a version 2 unit in an ABI lamp: W_RECORD;
- a keyed lamp (format 1, the base's key) still in; a format 2 lamp with the key, too.
"""
from __future__ import annotations

import struct
import zlib


def _hostile(L, A, IM, LD, base_abi):
    """(name, the lamp's bytes, its expected state) for each case, TRX-SD's unit the one inside"""
    k = LD.all_units().index("TRX-SD")
    rec = LD.lamp_record(k)
    ar, words = A.abi_record(rec, LD.span_name("TRX-SD"))
    genie = rec[1]

    def lamp(name, recw, ws, abi=base_abi, version=None):
        e = L.raw_abi_entry(recw, ws, genie, version)       # (hostile on purpose: never through the packer's check)
        return L.pack(L.Lamp(id=name[:8], name=name, base_key=0, abi=abi, entries=(e,)))

    w0 = words[0]
    i0 = (w0 >> IM.IDX_SHIFT) & IM.IDX_MAX
    past = (w0 & ~(IM.IDX_MAX << IM.IDX_SHIFT)) | len(IM.NAMES) << IM.IDX_SHIFT
    nxt = (i0 + 1) % len(IM.NAMES)
    other = (w0 & ~(IM.IDX_MAX << IM.IDX_SHIFT) & ~IM.IMP_DATA) | nxt << IM.IDX_SHIFT | (IM.IMP_DATA if IM.is_block(nxt) else 0)
    n, p = ar[3], ar[4]
    jumps = [j for j in range(ar[6]) if not ar[8 + n + 3 * p + j] & (1 << 31) and ar[8 + n + 3 * p + j] >= 4 * n]
    far = list(ar)
    for j in jumps[:1]:                          # its first JUMP site moved past its kind's table (the patches with it)
        lnk = far[8 + n + 3 * p + j]
        moved = lnk + 0x8000
        for q in range(p):
            if far[8 + n + 3 * q] in (lnk, lnk + 4):
                far[8 + n + 3 * q] += 0x8000
        far[8 + n + 3 * p + j] = moved
    return [
        ("ABI1", lamp("ABI1", ar, words), L.LS_OK),
        ("ABINEXT", lamp("ABINEXT", ar, words, (base_abi[0], base_abi[1] + 1)), L.LS_OTHER),
        ("ABIMAJ", lamp("ABIMAJ", ar, words, (base_abi[0] + 1, 0)), L.LS_OTHER),
        ("ABIZERO", lamp("ABIZERO", ar, words, (0, 24)), L.LS_OTHER),
        ("ABIPREV", lamp("ABIPREV", ar, words, (base_abi[0], base_abi[1] - 1) if base_abi[1] else (0, 25)),
         L.LS_OTHER),
        ("IMPPAST", lamp("IMPPAST", ar, [past] + words[1:]), L.LS_PART),
        ("IMPKIND", lamp("IMPKIND", ar, [w0 ^ IM.IMP_DATA] + words[1:]), L.LS_PART),
        ("IMPOTHER", lamp("IMPOTHER", ar, [other] + words[1:]), L.LS_PART),
        ("SITEPAST", lamp("SITEPAST", far, words), L.LS_PART if jumps else L.LS_OK),
        ("ABIV2", lamp("ABIV2", ar, words, version=2), L.LS_PART),
    ]


def other_abi_lamp(lid: str, name: str) -> bytes:
    """(2.1) TRX-SD's unit as an ABI lamp of id LID for another lamp ABI than this base's (2.0.0's 1.0 on a 1.1 base): a lamp
    another Multitone slot's Wishes uses"""
    from dnfw.waverider import abirec as A, lamp as L, loader as LD
    base = L.abi()
    rec = LD.lamp_record(LD.all_units().index("TRX-SD"))
    ar, words = A.abi_record(rec, LD.span_name("TRX-SD"))
    need = (base[0], base[1] - 1) if base[1] else (base[0] + 1, 0)
    return L.pack(L.Lamp(id=lid, name=name, base_key=0, abi=need, entries=(L.raw_abi_entry(ar, words, rec[1]),)))


def run(cx: dict, sx, send, power_on, same, rec, base_key: int, out: dict) -> dict[str, bool]:
    """REC(machine, offset, code): a keyed test unit (emu_lamps.run's). Every lamp deleted first, then the cases installed
    and one power-on: the library and every state lamp.py's, each state the one expected"""
    from dnfw.waverider import abirec as A, imports as IM, lamp as L, loader as LD
    checks: dict[str, bool] = {}
    for c in power_on("before ABI")["status"]:
        sx(22, struct.pack("<H", c["k"]))
    cases = _hostile(L, A, IM, LD, L.abi())
    free = LD.POOL_BYTES - 0x1000
    keyed = L.pack(L.Lamp(id="KEYED", name="KEYED", base_key=base_key,
                          entries=(L.unit_entry(rec(230, free + 0x240, [9, 9]), 0),)))
    keyed2 = bytearray(L.pack(L.Lamp(id="KEYED2", name="KEYED2", base_key=base_key,
                                     entries=(L.unit_entry(rec(231, free + 0x260, [9]), 0),))))
    struct.pack_into("<H", keyed2, 4, L.FORMAT_ABI)        # a format 2 header with the key: a keyed lamp still
    struct.pack_into("<I", keyed2, 52, zlib.crc32(bytes(keyed2[:52])))
    cases += [("KEYED", keyed, L.LS_OK), ("KEYED2", bytes(keyed2), L.LS_OK)]
    ks = [send(nm, L.FMT, len(f), 0, f) for nm, f, _st in cases]
    checks["ABI 1.0: the cases go in through BEGIN / WRITE / END"] = None not in ks
    po = power_on("abi")
    files = [(f, 0) for _nm, f, _st in cases]
    checks["ABI 1.0: the library and the states are lamp.py's (abi_resolve = abirec.resolve)"] = same(po, files, "power-on, ABI lamps")
    st = out["power-on, ABI lamps"]["states"]
    out["abi_cases"] = [(nm, s[1]) for (nm, _f, _w), s in zip(cases, st)]
    checks["ABI 1.0: TRX-SD's ABI lamp in; (2.1) an older minor, a later one, another major, 0.x skipped (LS_OTHER); an index past the list, the "
           "other kind, another import's field, a site past its table, a version 2 unit: PART; keyed lamps in"] = (
        len(st) == len(cases) and [s[1] for s in st] == [L.STATE_TEXT[w] for _nm, _f, w in cases])
    whys = {c["name"]: [g["why"] for s3, r3 in c["op3"] if s3 == 0 for g in L.parse_genies_reply(r3)[2]]
            for c in po["status"]}
    out["abi_whys"] = whys
    checks["ABI 1.0: each refused unit's why: W_IMPORT (an import or a site), W_RECORD (version 2 in an ABI lamp)"] = (
        all(whys.get(nm) == [L.W_IMPORT] for nm in ("IMPPAST", "IMPKIND", "IMPOTHER", "SITEPAST"))
        and whys.get("ABIV2") == [L.W_RECORD] and whys.get("ABI1") == [0])
    rep = [r for s, r in [sx(84, bytes([1, i])) for i in range(len(cases))]]
    checks["ABI 1.0: LAMPS STATUS op 1 gives the lamp ABI each needs after its record (0: a keyed lamp)"] = (
        len(rep) == len(cases) and all(len(r) >= 52 for r in rep)
        and struct.unpack_from("<I", rep[0], 48)[0] == L.abi()[0] << 16 | L.abi()[1]
        and struct.unpack_from("<I", rep[-1], 48)[0] == 0)
    for k in ks:
        if k is not None:
            sx(22, struct.pack("<H", k))
    return checks
