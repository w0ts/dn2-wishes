"""ABI 1.0 (docs/design/dsp-load/plugins.md 12): an ABI lamp's imports and sites are complete and resolve exactly.

For every unit this build makes, its ABI record (dnfw.waverider.abirec.abi_record: references to the base hold link
values, patch sites are named) resolved by lamps.c's rule (abirec.resolve, which csrc/sampler/lamps.c mirrors):
- at this build's tables: the code, patches' effect and relocations are its lamp record's (loader.lamp_record), exactly;
- at MOVED tables (every import and every site somewhere else): the code is its assembly with each reference's literal
  written at the moved address, assembled again by selas, byte for byte; each patch writes its JUMP at the moved site,
  to the unit's own entry, and its lookup word at the moved word. Anything a reference or a site needs and the lists miss
  would differ here;
- refused: an import word with an index past the table, of the other kind, off its instruction, or a field that does not
  hold its link; a site link past its kind's table.

    python scripts/import_proof.py            # --no-selas: the round trip and the refusals only (no bench container)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from dnfw.waverider import abirec as A, imports as IM, loader as LD, reloc, sites as ST  # noqa: E402


def _effect(pats) -> dict[int, int]:
    mem: dict[int, int] = {}
    for a, m, v in pats:
        for i in range(4):
            if not (m >> 8 * i) & 0xFF:
                mem[a + i] = v >> 8 * i & 0xFF
    return mem


def moved_tables(table, tab):
    """every code import 0x40 sw + 3 i on, every block 0x10000 + 0x100 i bytes on, every site kind 0x800 + 0x40 kind on"""
    mt = [v + (0x40 + 3 * i if i < len(IM.CODE) else 0x10000 + 0x100 * i) for i, v in enumerate(table)]
    mtab = [(a + 0x800 + 0x40 * k if n else 0, n) for k, (a, n) in enumerate(tab)]
    return mt, mtab


def moved_text(text: str, refs, mt) -> str:
    lines = text.splitlines()
    for r in refs:
        code, sep, note = lines[r.line].partition("//")
        new = mt[r.index] + r.off
        code2, k = re.subn(rf"(?<![\w-])0x0*{r.value:x}\b", f"{new:#x}", code, count=1, flags=re.I)
        if not k:                                              # (a DDR address written negative: -0x7e000000)
            code2, k = re.subn(rf"-0x0*{(1 << 32) - r.value:x}\b", f"{new:#x}", code, count=1, flags=re.I)
        assert k == 1, (r, lines[r.line])
        lines[r.line] = code2 + sep + note
    return "\n".join(lines) + "\n"


def refusals(ar, words, tables) -> dict[str, bool]:
    table, ext, ncode, tab = tables
    out = {}
    if not words:
        return out
    w0 = words[0]
    i0 = (w0 >> IM.IDX_SHIFT) & IM.IDX_MAX
    bad = {
        "an index past the table": [(w0 & ~(IM.IDX_MAX << IM.IDX_SHIFT)) | len(table) << IM.IDX_SHIFT] + words[1:],
        "the other kind's bit": [w0 ^ IM.IMP_DATA] + words[1:],
        "an odd byte": [w0 + 1] + words[1:],
        "past the code": [(w0 & ~IM.OFF_MASK) | (4 * ar[3])] + words[1:],
        "twice the same instruction": [w0, w0] + words[1:],
        "another import's index on the field": [(w0 & ~(IM.IDX_MAX << IM.IDX_SHIFT))
                                                | ((i0 + 1) % len(table)) << IM.IDX_SHIFT
                                                | (IM.IMP_DATA if (i0 + 1) % len(table) >= ncode else 0)] + words[1:],
    }
    for why, ws in bad.items():
        out[f"refused: {why}"] = A.resolve(ar, ws, table, ext, ncode, tab) is None
    small = [(a, min(n, 0)) for a, n in tab]                   # no site of any kind: every site link refused
    if any(ST.SITE_LINK <= x < ST.SITE_LINK + (len(ST.KINDS) << ST.KIND_SHIFT) for x in ar[LD.UNIT_HDR + ar[3]:]):
        out["refused: a site past its kind's table"] = A.resolve(ar, words, table, ext, ncode, small) is None
    return out


def prove(selas: bool) -> dict[str, bool]:
    if selas:
        import sharc_waverider_m3 as m3
        from dnfw.image import sharc_object
    tables = A.build_tables()
    table, ext, ncode, tab = tables
    mt, mtab = moved_tables(table, tab)
    out: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for k, name in enumerate(LD.all_units()):
            span = LD.span_name(name)
            rec = LD.lamp_record(k)
            refs = IM.unit_refs(span, table)
            ar, words = A.abi_record(rec, span, tab, table)
            n = rec[3]
            back = A.resolve(ar, words, table, ext, ncode, tab)
            ok = back is not None
            if ok:
                _n, _p, _nr, code, pats, rs, rest = A._parse(back)
                _n0, _p0, _nr0, code0, pats0, rs0, rest0 = A._parse(rec)
                ok = (back[:4] == rec[:4] and back[5:8] == rec[5:8] and code == code0      # (word 4: the patches' count)
                      and _effect(pats) == _effect(pats0) and rs == rs0 and rest == rest0)
            out[f"{name}: resolved at this build's tables = its lamp record ({len(words)} imports)"] = ok
            moved = A.resolve(ar, words, mt, ext, ncode, mtab)
            if moved is None:
                out[f"{name}: resolved at moved tables"] = False
                continue
            _n, _p, _nr, mcode, mpats, mrs, _rest = A._parse(moved)
            mem = _effect(mpats)
            jumps = [w for w in rs0 if not w & reloc.DATA_BIT and w >= 4 * n]
            site_ok = True
            for a in jumps:
                kind, idx = ST.name_of(a, tab)
                ma = mtab[kind][0] + ST.KINDS[kind].stride * idx
                want = A._jump_target(pats0, a)
                got = [mem.get(ma + x) for x in reloc.FIELD]
                site_ok &= None not in got and (got[0] | got[1] << 8 | got[2] << 16) == want and ma in mrs
            for a, m, v in pats0:
                if m == 0:
                    kind, idx = ST.name_of(a, tab, word=True)
                    ma = mtab[kind][0] + 4 * idx
                    site_ok &= (ma, 0, v) in mpats
            out[f"{name}: its patches write its JUMPs and lookup words at the moved sites"] = site_ok
            if selas:
                spec = json.loads((LD.SHARC / f"{span}.json").read_text(encoding="utf-8"))
                src = work / f"{span}.asm"
                src.write_text(moved_text((LD.SHARC / f"{span}.asm").read_text(encoding="utf-8"), refs, mt),
                               encoding="utf-8")
                be, _offs = m3._selas(src, work)
                want = sharc_object.load_bytes(be)
                got = struct.pack(f"<{n}I", *mcode)
                out[f"{name}: its code at moved imports = its assembly with the moved addresses, byte for byte"] = (
                    got[:len(want)] == want and not any(got[len(want):]) and len(be) == len(spec["object_parcels_be"]) // 2)
            out.update({f"{name}: {c}": v for c, v in refusals(ar, words, tables).items()})
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-selas", action="store_true")
    a = ap.parse_args(argv)
    res = prove(not a.no_selas)
    for c, ok in res.items():
        print(("PASS " if ok else "FAIL ") + c)
    print(f"{sum(res.values())} of {len(res)} pass")
    return 0 if all(res.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
