"""Compute + DM move forms through I4..I7, proven on stock 1.12's own words (2.1.x, the Voyce genie, 2026-12-27).

    python scripts/mf_moves.py            (stock 1.12 and digikit from the bench: DNFW_DIGIKIT_SHARC, lampise_check)

Why: dnfw.perc.dsl.PAR_I and dnfw.perc.mf allow a compute's memory move through I0..I3 only, because selmap read
`compute, R = DM(I4, M6)` as 4 bytes where selas and digikit read 6 (2026-11-10) and nobody knew which the silicon
follows. Voyce's 24 -> 48 kHz filter (vendor/vy_asm.py `fir`, run by Voyce on its own DN2) uses such moves (its one DM(I5, M4) is moved apart).

The proof, for each form in PROVEN (the move part only: the compute halves are mf's PROVEN categories, checked by
mf.check_line as before):
  1. stock 1.12, assembled by Analog Devices' tools and run on the silicon, holds 48-bit words with exactly that
     move (Type 3a: u, i, m, d) beside a compute, digikit reading them as 6 bytes;
  2. in stock's own instruction stream those words are 6 bytes long: walking on from a word's 6th byte by digikit's
     lengths reaches the next instruction start ADI's tools fixed (a branch or DO-loop target), walking on from its 4th
     (selmap's reading of DM(I4, M6)) misses it (stock_evidence; at least one word of each form);
  3. our line, as selas assembles it, is a Type 3a word with the same move fields and the same first parcel as one
     of those stock words (the parcel that sets an instruction's length), 6 bytes in digikit.
`accepts(part)` is what voyce_genie_check's listing check allows beyond mf's I0..I3; nothing else uses it, so every
other generator keeps mf's rule. PASS (exit 0) or FAIL (exit 1) with the counts and the evidence's addresses.
"""
from __future__ import annotations

import os
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

# the move part -> (u, i, m, d) of its Type 3a word: post-modify loads (u = 1, d = 0)
PROVEN = {"DM(I5, M6)": (1, 5, 6, 0), "DM(I4, M6)": (1, 4, 6, 0)}   # (DM(I5, M4): stock's 2 words prove nothing; vy_asm
# fir moves it apart, 2026-12-27)
# our lines (vendor/vy_asm.py fir: Voyce's own) that the check assembles and holds to stock
OURS = ["F12 = F1 * F7, F1 = DM(I5, M6);", "F13 = F1 * F6, F1 = DM(I5, M6);", "F12 = F1 * F4, F8 = F8 + F12, F1 = DM(I5, M6);",
        "F12 = F1 * F5, F8 = F10 + F12, F1 = DM(I5, M6);",
        "F13 = F1 * F4, F9 = F11 + F13, F1 = DM(I5, M6);", "F13 = F1 * F5, F9 = F9 + F13, F1 = DM(I5, M6);",
        "F13 = F1 * F7, F9 = F9 + F13, F1 = DM(I5, M6);", "F8 = F8 + F12, F2 = DM(I4, M6);"]
_PART = re.compile(r"^[RF](\d+)\s*=\s*(DM\(I[4-7],\s*M[0-7]\))$", re.I)


def accepts(part: str) -> bool:
    """a compute line's move part that this file proves (a load into a data register through PROVEN's moves)"""
    m = _PART.match(part.strip())
    return bool(m) and re.sub(r"\s+", " ", m.group(2).upper()).replace("( ", "(") in PROVEN


def _move(insn) -> tuple | None:
    f = insn.fields or {}
    if insn.type_name != "3a" or insn.length_bytes != 6:
        return None
    return f.get("u"), f.get("i"), f.get("m"), f.get("d")


REL_FORMS = ("8a_rel", "9a_rel", "12a_imm", "12a_ureg", "13a")   # a PC-relative target in parcels (DO: the loop's end)
LOOK = 96                                                          # bytes after a word to look for a target


def _rel(insn) -> int | None:
    """a PC-relative branch's or DO loop's target distance in bytes (its RELADDR counts parcels), or None"""
    if insn.type_name not in REL_FORMS:
        return None
    f = insn.fields or {}
    hi = next((v for k, v in f.items() if k.startswith("reladdr[") and not k.endswith("[15:0]")), 0)
    lo = f.get("reladdr[15:0]")
    if lo is None:
        return None
    width = 24 if insn.type_name in ("8a_rel", "9a_rel") else 23
    rel = (hi << 16) | lo
    rel = rel - (1 << width) if rel >> (width - 1) & 1 else rel
    return 2 * rel


def _sweep(dk, padded: bytes, start: int, stop: int) -> list[tuple[int, object]]:
    """a linear walk by digikit's decoded lengths from START to STOP: [(offset, insn)]"""
    out, off = [], start
    while off < stop:
        insn = dk.decode_at(padded, 0, off // 2)
        out.append((off, insn))
        off += insn.length_bytes or 6
    return out


def _reaches(dk, padded: bytes, start: int, target: int) -> bool:
    return any(o == target for o, _i in _sweep(dk, padded, start, target + 1))


def stock_evidence(dk, kit) -> dict:
    """PROVEN's move -> stock's 48-bit words with it: [(sw, bytes hex, 3 if the stream proves 6 bytes else 0)].

    The stream proves 6 bytes for a word when the first branch or DO-loop target after it (an instruction start ADI's
    tools fixed, read from the code before the word) is reached by walking on from the word's 6th byte and missed by
    walking on from its 4th (selmap's reading). (selmap_text lists a reading at every parcel, so its offsets cannot say
    where instructions start; 2026-12-27.) A word with no such target, or both walks reaching it, proves nothing."""
    from dnfw.image import bootstream
    import lampise_check as LC
    import selas_form_check as F
    stream, _b = LC.stock_stream(kit)
    want = {v: k for k, v in PROVEN.items()}
    out: dict = {k: [] for k in PROVEN}
    for b in bootstream.walk(stream).blocks:
        if not b.has_payload or b.target < F.SW_ALIAS or (b.target - F.SW_ALIAS) % 2:
            continue
        sw0 = (b.target - F.SW_ALIAS) // 2
        if not any(lo <= sw0 < hi for lo, hi in F.CODE_RANGES):
            continue
        payload = stream[b.offset + bootstream.HEADER:b.offset + bootstream.HEADER + b.count]
        padded = payload + b"\0" * 16
        seq = _sweep(dk, padded, 0, len(payload))
        targets = sorted({o + r for o, i in seq if (r := _rel(i)) is not None and 0 < o + r < len(payload)})
        for off, insn in seq:
            mv = _move(insn)
            if mv not in want or not (insn.fields or {}).get("compute"):
                continue
            nxt = next((t for t in targets if off + 6 <= t <= off + LOOK), None)
            six = nxt is not None and _reaches(dk, padded, off + 6, nxt) and not _reaches(dk, padded, off + 4, nxt)
            out[want[mv]].append((hex(sw0 + off // 2), payload[off:off + 6].hex(), 3 if six else 0))
    return out


def ours_report(dk) -> list[dict]:
    """each OURS line as selas assembles it: its move fields, length and first parcel"""
    from dnfw.image import sharc_object
    from dnfw.lampise import resolve as RS
    import sharc_waverider_m3 as m3
    keep = m3.mf.verify
    m3.mf.verify = lambda *a: []                     # these lines are what this file proves: listed, not refused
    try:
        text = ".SECTION/PM seg_pmco;\n.NOCOMPRESS;\n" + "\n".join("      " + x for x in OURS) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            _s, be, offs = RS.resolve(text, 0xB98000, pathlib.Path(tmp))
    finally:
        m3.mf.verify = keep
    data = sharc_object.load_bytes(be)
    pad = data + bytes(16)
    rows = []
    for line, o in zip(OURS, offs):
        insn = dk.decode_at(pad, 0, o // 2)
        part = m3.mf._parts(line.strip().rstrip(";"))[-1]
        rows.append({"line": line, "bytes": data[o:o + 6].hex(), "move": _move(insn), "len": insn.length_bytes,
                     "form": part.split("=", 1)[1].strip()})
    return rows


def check(dk, kit) -> tuple[list[str], list[str]]:
    """(the failures, the report's lines): the stock evidence, then each of OURS held to it"""
    ev = stock_evidence(dk, kit)
    bad, lines = [], []
    for form, words in ev.items():
        six = [w for w in words if w[2] == 3]
        lines.append(f"stock {form}: {len(words)} words beside a compute, {len(six)} of them 6 bytes in the stream; "
                     f"e.g. {six[:3]}")
        if not six:
            bad.append(f"{form}: no stock word of 6 bytes")
    for r in ours_report(dk):
        form = re.sub(r"\s+", " ", r["form"].upper())
        firsts = {w[1][:4] for w in ev.get(form, []) if w[2] == 3}
        ok = form in PROVEN and r["move"] == PROVEN[form] and r["len"] == 6 and r["bytes"][:4] in firsts
        lines.append(f"{'ok ' if ok else 'BAD'} {r['line']} -> {r['bytes']} move {r['move']}, {r['len']} bytes, first "
                     f"parcel {r['bytes'][:4]} {'in' if r['bytes'][:4] in firsts else 'NOT in'} stock's")
        if not ok:
            bad.append(r["line"])
    return bad, lines


def main(argv: list[str]) -> int:
    import sharc_waverider_render as m1
    kit = m1.Digikit(pathlib.Path(os.environ["DNFW_DIGIKIT_SHARC"]))
    sys.path.insert(0, os.environ["DNFW_DIGIKIT_SHARC"] + "/tools")
    from sharc_core import sequencer as dk
    bad, lines = check(dk, kit)
    print("\n".join(lines))
    print("PASS" if not bad else f"FAIL: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
