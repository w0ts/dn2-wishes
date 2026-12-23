#!/usr/bin/env python3
"""2.0 stage 3: why an insert genie's run count stays still on the DN2 (read only, the debug monitor's DSP peek, as
loader_read.py --lib). It prints, for the build FACTS describes:

1. the genie table (inserts.asm wr_in_gtab): each word wr_ld patches as the DSP has it, against the image's word (a JUMP
   to wr_in_gnone) and the patched word (a JUMP to the unit's entry, the unit placed at the pool's start as lamps.c places
   it when its lamp is the only one: item 4): PATCHED / NOT PATCHED / OTHER (with more lamps the unit may sit
   elsewhere); then the range raw;
2. the loader's words: ST, BLOCKS, LIVE, REFUSED, INV, BOOT, CNT_U, CNT_B and each genie's run count CNT_G<i>;
3. the insert record the pre pass reads for TRACK / SLOT (L1 design.TABLE + 128 (track - 1) + 32 (slot - 1): type |
   instance << 4, MIX, K1..K6), every record whose type is not OFF, and the table's change word;
4. the pre pass's own words at the service point (the last slot it handled): C['gl'] (the last genie step's return - 1:
   values or run, or 0 = no genie step ever ran), C['sel'], C['tr'], C['j'], C['rec'], C['rc'] (RECT's coefficient,
   1.0 until the unit's "values" step has run with DRIV above 0), C['icost'], C['ist']; the insert guard's refusal
   counts (INS_SKIPS, INS_TSKIP by type: RECT's word counts the blocks it was refused) and the pass's deadline;
5. the run counts, C['gl'] and the refusal counts again SECONDS later.

The build's facts (addresses, the image's and the patched words, the genie returns) need dnfw's DSP modules, which need
the MD ROM: `--make FACTS` writes them on a machine that has it (sandbox), from a tree at the build's commit; the read
needs only FACTS and the peek (the Mac). Nothing is written to the DN2.
"""
from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

PASS_WORDS = ("gl", "sel", "tr", "j", "rec", "rc", "icost", "ist")


def make_facts() -> dict:
    """the build's facts (needs the MD ROM: dnfw.waverider.dsp, dnfw.inserts.program)"""
    from dnfw.image import sharc_object
    from dnfw.inserts import design as D
    from dnfw.inserts import program as P
    from dnfw.perc import guard as GD
    from dnfw.waverider import dsp
    from dnfw.waverider import loader as LD
    spec = json.loads((LD.SHARC / "inserts.json").read_text(encoding="utf-8"))
    raw = sharc_object.load_bytes(bytes.fromhex(spec["object_parcels_be"]))
    base = LD.l2_dm(dsp.INS_SW)
    from dnfw.waverider import reloc
    patches, taken = [], []
    for k, name in enumerate(LD.all_units()):
        if LD.is_insert(k):
            # (item 4) as the ColdFire places them when the "wishes" lamp (pack-wishes: the genies in INS_UNITS order) is
            # the only lamp: first-fit from the pool's start, one after another (lamps.c); RECT alone (pack-rect) at the
            # start too
            lw = LD.lamp_record(k)
            off = reloc.first_fit(taken, 4 * lw[3], LD.POOL_BYTES)
            taken.append((off, off + 4 * lw[3]))
            rec = reloc.place_record(struct.pack(f"<{len(lw)}I", *lw), LD.POOL_DM + off, LD.UNIT_HDR)
            n, np_ = struct.unpack_from("<2I", rec, 12)
            at0 = 4 * (LD.UNIT_HDR + n)
            for j in range(np_):
                at, mask, value = struct.unpack_from("<3I", rec, at0 + 12 * j)
                old = int.from_bytes(raw[at - base:at - base + 4], "little")
                patches.append({"unit": name, "dm": at, "image": old, "patched": (old & mask) | value,
                                "place": LD.POOL_DM + off})
    labs = LD._label_sw("inserts", dsp.INS_SW)
    rets, want = {}, None
    for ln in (LD.SHARC / "inserts.asm").read_text(encoding="utf-8").splitlines():
        for name in LD.INS_UNITS:
            for step in LD.ins_steps(name):
                if f"-> {LD.gtab_label(name, step)}." in ln:
                    want = f"{name} {step}"
        t = ln.split("//", 1)[0].strip()
        if want and t.endswith(":") and not t.startswith("."):
            rets[str(labs[t[:-1].rstrip(".")] - 1)] = want
            want = None
    lo, hi = LD.table_ranges()[LD.ins_range_at()]   # the insert pass's (RIFT's walk table follows it)
    assert (lo, hi) == (LD.l2_dm(LD.gtab_sw()[0]) & ~3, (LD.l2_dm(LD.gtab_sw()[0] + 3 * LD.gtab_sw()[1]) + 3) & ~3)
    return {"commit_files": "csrc/waverider/sharc/inserts.{asm,json}, u_*.asm of this tree",
            "patches": patches, "gtab_range": [lo, hi], "genie_returns": rets,
            "pass": {n: P.C[n] for n in PASS_WORDS},
            "guard": {"INS_SKIPS": GD.INS_SKIPS, "INS_TSKIP": GD.INS_TSKIP, "INS_TSKIP_WORDS": GD.INS_TSKIP_WORDS,
                      "INS_DLP": GD.INS_DLP}, "table": D.TABLE, "records": D.RECORDS, "fields": D.FIELDS,
            "tracks": D.TRACKS, "slots": D.SLOTS, "rect": D.RECT, "names": list(D.NAMES), "cf": cf_facts()}


def cf_facts(code: pathlib.Path | None = None) -> dict:
    """the ColdFire's insert slots (csrc/inserts/ins.c ins_sel, ins_mod: u8 [16][2], INSERT 1 and 2) in the build's own
    layout (src/dnfw/mods/waverider_code.json): needs no ROM"""
    lay = json.loads((code or HERE.parent / "src/dnfw/mods/waverider_code.json").read_text(encoding="utf-8"))["layout"]
    return {"ins_sel": lay["ins_sel"], "ins_mod": lay["ins_mod"], "slots": 2}


def gtab(ch, LR, F: dict) -> None:
    print("1. the genie table (wr_in_gtab), each word the loader patches:")
    for e in F["patches"]:
        got = LR.dsp_words(ch, e["dm"], 1, f"{e['unit']}'s genie table word")[0]
        state = ("PATCHED (a JUMP to the unit)" if got == e["patched"] else
                 "NOT PATCHED (the image's JUMP to wr_in_gnone)" if got == e["image"] else "OTHER (neither)")
        print(f"   {e['unit']} DM {e['dm']:#010x}: {got:#010x}  image {e['image']:#010x}  patched {e['patched']:#010x}"
              f"  -> {state}")
    lo, hi = F["gtab_range"]
    words = LR.dsp_words(ch, lo, (hi - lo) // 4, "the genie table's range")
    print(f"   the range {lo:#010x}..{hi:#010x}: " + " ".join(f"{w:08x}" for w in words))


def loader_words(ch, LR) -> list[int]:
    LD = LR.LD
    names = ("ST", "BLOCKS", "LIVE", "REFUSED", "INV", "BOOT")
    zw = LR.dsp_words(ch, LD.S["ST"], len(names), "wr_ld's state words")
    print("2. the loader's words: " + ", ".join(f"{n} {v:#x}" for n, v in zip(names, zw)))
    for n in ("CNT_U", "CNT_B"):
        print(f"   {n} at {LD.S[n]:#x}: {LR.dsp_words(ch, LD.S[n], 1, n)[0]}")
    cg = LR.dsp_words(ch, LD.S["CNT_G0"], len(LD.COUNTED), "the insert genies' run counts")
    for i, (name, v) in enumerate(zip(LD.COUNTED, cg)):
        print(f"   CNT_G{i} ({name}) at {LD.S[f'CNT_G{i}']:#x}: {v}")
    return cg


def _type_of(f0: int) -> int:
    """design.type_of: the nibble; a nonzero field 0 with nibble 0 is EXT_BASE + (field 0 >> 4)"""
    t = f0 & 0xF
    return 15 + (f0 >> 4) if t == 0 and f0 else t


def _record_text(ws: list[int], F: dict) -> str:
    typ = _type_of(ws[0])
    name = F["names"][typ] if 0 <= typ < len(F["names"]) else "?"
    return f"field0 {ws[0]:#x} = type {typ} ({name}), instance {ws[0] >> 4}; MIX {ws[1]}, K1..K6 {ws[2:8]}"


def records(ch, LR, F: dict, track: int, slot: int) -> None:
    n = F["fields"]
    at = F["table"] + 128 * (track - 1) + 32 * (slot - 1)
    ws = LR.dsp_words(ch, at, n, f"track {track} slot {slot}'s record")
    print(f"3. track {track} slot {slot}'s record (L1 {at:#x}): {_record_text(ws, F)}   (RECT is type {F['rect']})")
    if not ws[0]:
        mix_zero(ch, F, track, slot)
    print("   every record not OFF:")
    seen = 0
    for t in range(F["tracks"]):
        ws_t = LR.dsp_words(ch, F["table"] + 128 * t, F["slots"] * n, f"track {t + 1}'s records")
        for j in range(F["slots"]):
            ws = ws_t[n * j:n * (j + 1)]
            if ws[0]:
                seen += 1
                print(f"     track {t + 1} slot {j + 1}: {_record_text(ws, F)}")
    if not seen:
        print("     none: the pre pass's table holds no insert at all")
    chg = LR.dsp_words(ch, F["table"] + 4 * F["records"] * n, 1, "the table's change word")[0]
    print(f"   the table's last change word: {chg:#x}")


def mix_zero(ch, F: dict, track: int, slot: int) -> None:
    """the record is OFF: say whether the ColdFire has a type picked there at MIX 0 (ins.c picked(): a fresh pick starts at
    MIX 0 and is sent as OFF until MIX is turned up; mix_off)"""
    note = "   a type picked fresh starts at MIX 0 and is sent as OFF until MIX is turned up (ins.c picked(), mix_off)"
    cf = F.get("cf")
    if not cf or slot > cf["slots"]:
        print(note + ": turn MIX up and read again")
        return
    k = cf["slots"] * (track - 1) + slot - 1
    try:
        sel, mod = ch.peek_any(cf["ins_sel"] + k, 1)[0], ch.peek_any(cf["ins_mod"] + k, 1)[0]
    except (importlib.import_module("dn2tools.unit").StatusError, TimeoutError) as e:   # (the note alone, the read goes on)
        print(note + f" (the ColdFire's slot could not be read: {e})")
        return
    name = F["names"][sel] if 0 <= sel < len(F["names"]) else "?"
    if sel and mod == 0:
        print(f"   the ColdFire has {name} picked here at MIX 0: sent as OFF until MIX is turned up (ins.c picked(), mix_off)")
    else:
        print(f"   the ColdFire's slot: type {sel} ({name}), MIX {mod}" + ("" if sel else ": nothing picked here"))


def pass_words(ch, LR, F: dict) -> None:
    v = {n: LR.dsp_words(ch, a, 1, f"C['{n}']")[0] for n, a in F["pass"].items()}
    rets = {int(k): s for k, s in F["genie_returns"].items()}
    gl = v["gl"]
    print("4. the pre pass's words (its last slot, at the service point):")
    print(f"   C['gl'] at {F['pass']['gl']:#x}: {gl:#x} -> "
          + (f"the return of {rets[gl]}" if gl in rets else "no genie step ever ran" if gl == 0 else "not a genie return")
          + "   (returns: " + ", ".join(f"{s} {k:#x}" for k, s in sorted(rets.items())) + ")")
    sel = v["sel"]
    print(f"   C['sel'] {sel} ({F['names'][sel] if 0 <= sel < len(F['names']) else '?'}), C['tr'] {v['tr']}, "
          f"C['j'] {v['j']}, C['rec'] {v['rec']:#x}")
    rc = struct.unpack("<f", struct.pack("<I", v["rc"]))[0]
    print(f"   C['rc'] {rc!r} ({v['rc']:#010x}; 1.0 = RECT's values step has not changed it)")
    print(f"   C['icost'] {v['icost']} (the last slot's bound, cycles), C['ist'] {v['ist']} (the guard: 0 ran, 1 ran again, "
          "2 just refused, 3 still out)")


def guard_words(ch, LR, F: dict) -> list[int]:
    """the insert guard's refusals: INS_SKIPS, and the per-type counts INS_TSKIP (word t: type t refused or faded; word 0
    also every block a held-out instance stays out)"""
    g = F["guard"]
    sk = LR.dsp_words(ch, g["INS_SKIPS"], 1, "INS_SKIPS")[0]
    ts = LR.dsp_words(ch, g["INS_TSKIP"], g["INS_TSKIP_WORDS"], "INS_TSKIP")
    dl = LR.dsp_words(ch, g["INS_DLP"], 1, "INS_DLP")[0]
    print(f"   the guard: INS_SKIPS {sk}, INS_DLP (the pass's deadline) {dl}, INS_TSKIP by type: "
          + ", ".join(f"{F['names'][i] if i < len(F['names']) else i} {x}" for i, x in enumerate(ts) if x)
          + f"   (RECT = word {F['rect']}: {ts[F['rect']]})")
    return ts


def read(F: dict, track: int, slot: int, seconds: float, records_only: bool = False) -> int:
    LR = importlib.import_module("loader_read")
    channel = importlib.import_module("dn2tools.channel")
    unit = importlib.import_module("dn2tools.unit")
    ch = channel.TestChannel(unit.MidoUnit())
    LD = LR.LD
    if records_only:                             # any build with the DSP peek (main's too): step 3 alone, twice
        try:
            records(ch, LR, F, track, slot)
            time.sleep(seconds)
            chg = LR.dsp_words(ch, F["table"] + 4 * F["records"] * F["fields"], 1, "the table's change word")[0]
        except LR.PeekRefused as e:
            print(f"stopped, nothing was written: {e}")
            return 2
        print(f"   {seconds:g} s later, the table's change word: {chg:#x}")
        return 0
    try:
        gtab(ch, LR, F)
        one = loader_words(ch, LR)
        records(ch, LR, F, track, slot)
        pass_words(ch, LR, F)
        ts1 = guard_words(ch, LR, F)
        time.sleep(seconds)
        two = LR.dsp_words(ch, LD.S["CNT_G0"], len(LD.COUNTED), "the insert genies' run counts")
        gl2 = LR.dsp_words(ch, F["pass"]["gl"], 1, "C['gl']")[0]
        ts2 = LR.dsp_words(ch, F["guard"]["INS_TSKIP"], F["guard"]["INS_TSKIP_WORDS"], "INS_TSKIP")
    except LR.PeekRefused as e:
        print(f"stopped, nothing was written: {e}")
        return 2
    print(f"5. {seconds:g} s later: " + ", ".join(f"{n} {x} -> {y} (+{(y - x) & 0xFFFFFFFF})"
                                                for n, x, y in zip(LD.COUNTED, one, two)) + f"; C['gl'] {gl2:#x}; "
          f"RECT's guard refusals +{(ts2[F['rect']] - ts1[F['rect']]) & 0xFFFFFFFF}, held-out blocks (word 0) "
          f"+{(ts2[0] - ts1[0]) & 0xFFFFFFFF}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("facts", help="the build's facts (JSON, written by --make)")
    ap.add_argument("--make", action="store_true", help="write FACTS from this tree (needs the MD ROM), read nothing")
    ap.add_argument("--track", type=int, default=13, help="1..16")
    ap.add_argument("--slot", type=int, default=1, help="1..4 (INSERT 1 = 1)")
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--records-only", action="store_true",
                    help="step 3 alone (the pre pass's records): FACTS needs only table/records/fields/tracks/slots/names")
    a = ap.parse_args(argv)
    path = pathlib.Path(a.facts)
    if a.make:
        path.write_text(json.dumps(make_facts(), indent=1) + "\n", encoding="utf-8")
        print(f"wrote {path}")
        return 0
    if not (1 <= a.track <= 16 and 1 <= a.slot <= 4):
        ap.error("track 1..16, slot 1..4")
    return read(json.loads(path.read_text(encoding="utf-8")), a.track, a.slot, a.seconds, a.records_only)


if __name__ == "__main__":
    sys.exit(main())
