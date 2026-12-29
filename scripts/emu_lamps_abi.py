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

import dataclasses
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


def cf_run(cx: dict, sx, send, power_on, rec, base_key: int, out: dict, cf_reset) -> dict[str, bool]:
    """(lamp ABI 1.2) ColdFire parts (kind 3, dnfw.waverider.cflamp; csrc/sampler/cfmods.c), the test module
    (csrc/cfmods/probe.c) built here with cbuild for this build's CF base key. Every lamp deleted first, then one power-on
    with: CFOK (the module alone: in), CFUNIT (a DSP unit and the module for another build: LS_CF, the lamp whole, its unit
    not in the library), CFDUP (a differing record taking the module's hook: its hook taken, LS_CF; 2.2.0), CFREL (a relocation past the module: LS_CF),
    CFCRC (its entry's CRC: LS_CF), CFSAME (the module's record again, byte for byte: taken as it is, LS_OK, its part
    in with nothing more loaded: cfmods.c cf_same, 2.2.0 POOL22). STATUS op 5: one module in, the probe hook a module's, its answer probe.c's on two
    calls (the moved table, the zeroed bss); op 1's bytes 52..55 each lamp's part, in, why. Then every lamp deleted and a
    power-on with none: the probe hook the stub (answer 0). Missing, refused and present: the hook word is the module's
    only when it is in"""
    from dnfw.waverider import cflamp as CF, lamp as L
    checks: dict[str, bool] = {}
    for c in power_on("before CF")["status"]:
        sx(22, struct.pack("<H", c["k"]))
    key = CF.base_key()
    mod, _link = CF.probe_module(key)
    rec_ok = CF.pack(mod)
    other = CF.pack(dataclasses.replace(mod, key=key ^ 0x5A5A5A5A))
    rec_dup = CF.pack(dataclasses.replace(mod, bss=mod.bss + 16))   # (not byte for byte the first: no cf_same)
    bad_rel = bytearray(rec_ok)
    struct.pack_into("<I", bad_rel, len(bad_rel) - 4, len(mod.image))     # its last relocation past the image

    def cf_lamp(lid: str, part: bytes, unit: list[int] | None = None, crc_off: bool = False) -> bytes:
        es = ((L.unit_entry(unit, 0),) if unit else ()) + (L.Entry(CF.KIND_CF, 0, part),)
        f = bytearray(L.pack(L.Lamp(id=lid, name=lid, base_key=base_key, entries=es)))
        if crc_off:                                 # the part's entry CRC wrong (then the file's own CRCs made right)
            e = L.HDR + L.ENTRY * (len(es) - 1)
            struct.pack_into("<I", f, e + 16, struct.unpack_from("<I", f, e + 16)[0] ^ 1)
            struct.pack_into("<I", f, 48, zlib.crc32(bytes(f[L.HDR:])))
            struct.pack_into("<I", f, 52, zlib.crc32(bytes(f[:52])))
        return bytes(f)

    from dnfw.waverider import loader as LD
    free = LD.POOL_BYTES - 0x1000
    cases = [("CFOK", cf_lamp("CFOK", rec_ok), L.LS_OK, 0), ("CFUNIT", cf_lamp("CFUNIT", other, rec(232, free + 0x280, [9])), L.LS_CF, CF.W_CF_KEY),
             ("CFDUP", cf_lamp("CFDUP", rec_dup), L.LS_CF, CF.W_CF_DUP), ("CFREL", cf_lamp("CFREL", bytes(bad_rel)), L.LS_CF, CF.W_CF),
             ("CFCRC", cf_lamp("CFCRC", rec_ok, crc_off=True), L.LS_CF, L.W_ENTRY), ("CFSAME", cf_lamp("CFSAME", rec_ok), L.LS_OK, 0)]
    ks = [send(nm, L.FMT, len(f), 0, f) for nm, f, _s, _w in cases]
    checks["CF: the lamps with ColdFire parts go in through BEGIN / WRITE / END"] = None not in ks
    cf_reset()
    po = power_on("cf")
    st = {c["name"]: c for c in po["status"]}
    out["cf_states"] = {nm: L.STATE_TEXT.get(c["state"], c["state"]) for nm, c in st.items()}
    checks["CF: CFOK in; CFUNIT (another build's part), CFDUP (its hook taken), CFREL (a relocation past it), CFCRC (its "
           "entry's CRC): the lamp whole refused (LS_CF); CFSAME (CFOK's record again) in"] = all(nm in st and st[nm]["state"] == s for nm, _f, s, _w in cases)
    checks["CF: CFUNIT's DSP unit not in the library (a refused part refuses the lamp whole)"] = (
        po["units"] == 0 and "CFUNIT" in st and st["CFUNIT"]["in"] == 0)
    files = [(f, 0) for _nm, f, _s, _w in cases]
    cfp = L.CfPool(key=key)
    _lib, want = L.library(files, base_key, L.room(0), cf=cfp)
    checks["CF: every lamp's state, genies, in and refused mask are lamp.py's (its CfPool)"] = all(
        nm in st and (s.state, s.genies, s.accepted, s.refused_mask) == (st[nm]["state"], st[nm]["genies"], st[nm]["in"], st[nm]["mask"])
        for (nm, _f, _s, _w), s in zip(cases, want))
    reps = {c["name"]: sx(84, bytes([1, i]))[1] for i, c in enumerate(po["status"])}
    out["cf_op1"] = {nm: list(r[52:56]) for nm, r in reps.items()}
    checks["CF: STATUS op 1's bytes 52..55 (has a part, in, why) are lamp.py's (W_CF_KEY, W_CF_DUP, W_CF, W_ENTRY)"] = all(
        len(reps.get(nm, b"")) >= 56 and list(reps[nm][52:55]) == [s.cf, s.cf_in, s.cf_why] and s.cf_why == w
        for (nm, _f, _s, w), s in zip(cases, want))
    # before the probe runs (its bss counts its calls); placed's bytes: the image and its bss (the span rounds up to ALIGN)
    mem = bytes(cx["machine"].read(CF.POOL, len(mod.image) + mod.bss))
    a, b = 0x1234, 0x0BAD
    r1, r2 = sx(84, bytes([5]) + struct.pack("<II", a, b)), sx(84, bytes([5]) + struct.pack("<II", a, b))
    out["cf_op5"] = [r1[1].hex(), r2[1].hex()]

    def op5(r):
        return struct.unpack_from("<BBHIIIIB3xI", r[1], 0) if r[0] == 0 and len(r[1]) >= 28 else None
    o1, o2 = op5(r1), op5(r2)
    checks["CF: STATUS op 5: one module in, its bytes the pool's first, this build's CF key, the probe hook the module's"] = (
        o1 is not None and o1[:7] == (1, 1, 0, CF.span(mod), CF.POOL, CF.POOL_BYTES, key) and o1[7] == 1)
    checks["CF: the probe's answers, two calls, are probe.c's (its moved table and constant, its zeroed bss)"] = (
        o1 is not None and o2 is not None and o1[8] == CF.probe_want(a, b, 1) and o2[8] == CF.probe_want(a, b, 2))
    after = bytes(cx["machine"].read(CF.POOL, mod.const))
    checks["CF: the pool holds the module moved to its place, word for word cflamp.placed's (before its calls), and its "
           "code and constants the same after them"] = mem == cfp.mem.get(CF.POOL) and after == mem[:mod.const]
    for k in ks:
        if k is not None:
            sx(22, struct.pack("<H", k))
    cf_reset()
    power_on("cf none")
    o3 = op5(sx(84, bytes([5]) + struct.pack("<II", a, b)))
    checks["CF: no lamp with a part (missing): no module in, the probe hook the stub (its answer 0)"] = (
        o3 is not None and o3[1] == 0 and o3[3] == 0 and o3[7] == 0 and o3[8] == 0)
    return checks
