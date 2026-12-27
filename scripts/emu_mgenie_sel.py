"""MACHINE SEL's cursor through a machine genie's row, with the panel's keys (2.0 stage 3 item 7's fix; the gate's
`mgsel` step; docs/design/dsp-load/plugins.md section 7).

The DN2's round on S8 (the main session, 2026-12-14) [M]: with the md test lamp in, MACHINE SEL's MD lamp DREW
MACHINEDRUM and TRX-SD, but DOWN from MACHINEDRUM went to MONOMACHINE and UP from it back to MACHINEDRUM: the cursor
never sat on TRX-SD. Stock copies the list (csrc/msel/mlamp.c msel_list) into a function-local static vector once, the
first time it asks for it (0x4004d8b6); the drawing reads msel_list, stock's cursor its own copy. When stock's copy is
made before the lamps are read (csrc/msel/mgenie.c mg_ready puts 58 into msel_list), the two disagree. The gate's msel
and link16 steps missed it: msel has no lamp, link16 reads msel_list, never stock's copy.

This step, on the ColdFire emulator with the build over its UI snapshot, the UI running:
  1. stock's copy made FIRST (the DN2's order): MACHINE SEL opened on track 1 and closed (NO) with no lamp; then TRX-SD's
     description put in as csrc/sampler/lamps.c takes it (smp_lamps_desc) and mg_ready run, as at power-on;
  2. stock's copy holds what msel_list holds (its begin..end, 0x405cdfb0, against msel_list..msel_list_end);
  3. track 1 on MACHINEDRUM (5), MACHINE SEL opened: the row under stock's cursor (stock's own reader 0x4005b162) after
     DOWN, DOWN, UP, UP is MONOMACHINE (6), 58, MONOMACHINE, MACHINEDRUM; after each key the row msel.c draws selected (the view's
     cursor +420 into the rows msel_list makes, a divider wherever the lamp changes) is the same type;
  4. DOWN, DOWN to 58, YES: track 1's type is 58 (stock's commit).
  5. (2026-12-14, the DN2 on 486e90ec: the SRC page's title read "?" on TRX-SD) the SRC page's title, the page name stock's
     SAY slides into the title bar (its name column of the machine name table, coldfire NAME_SITES): with no lamp, on 58,
     "?"; with the lamp, after step 4, the genie's name from its description ("TRX-SD"), before any " (n/m)".
  6. (2026-12-14, the DN2 on S9: TRX-SD's knobs showed "Unused=0.03" and seemed to do nothing) knobs A, B, G pushed and
     turned on track 1's SRC page (PERC's records 238, 242, 260: MACHINEDRUM's own A, B, G): with no lamp, on 58, the
     track's values are kept (not one byte written, csrc/msel/mgenie.c mg_dead); with the lamp, after step 4, each
     knob's popup names the genie's label (PTCH, DEC, TUNE: mg_label, page.c wr_names), its word in the sound moves up,
     and the frame the ColdFire then builds for the DSP carries the new word.
  7. the control: track 1 on MACHINEDRUM, its SRC page 1, knob A pushed and turned: its word moves up, "Pitch" in the
     popup (the turns reach the page in this harness).
Every check prints PASS or FAIL; the last line is PASS or FAIL. Exit 0 when every check passes.

    python scripts/emu_mgenie_sel.py --build BUILD_DIR --snapshot SNAP --work DIR [--json OUT]
(BUILD_DIR holds the build's section_3_MAIN_OS.bin, as the gate's work/build; the tree is the build's own.)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

KIT = 0x4210D08C                                    # the live kit (the gate's msel step): track 1's type at +52 + 0xDE
TYPE_AT = KIT + 52 + 0xDE
MSEL_VT, MSEL_CURSOR, MSEL_ROW_TYPE = 0x401DFDE8, 420, 0x4005B162   # MACHINE SEL's view, its cursor, stock's row reader
WALK = ("down", "down", "up", "up")
# (2026-12-14, the DN2 on S9: TRX-SD's knobs showed "Unused=..." and seemed to do nothing) knobs A, B, G of track 1's SRC
# page: (knob, encoder, the sound's slot its record keeps, the label the genie's description gives it). The records are
# PERC's (dnfw.perc.machines PARAMS: 238 TUN1, 242 TUN2, 260 CHAR), MACHINEDRUM's own A, B, G
SOUND, VALUES, VALUES_N = KIT + 52, 0x14, 100       # track 1's sound; its values, a 16-bit word a slot from +0x14
KNOBS = (("A", 0, 25, "PTCH"), ("B", 1, 31, "DEC"), ("G", 6, 47, "TUNE"))
TURN = 6                                            # a push and turn (emulib.panel push_and_turn): whole steps
FRAME_SLOTS, FRAME_SLOT0 = 218, 25                  # the frame's track 1 slot (dnfw.waverider.frame SLOT_BASE): params 25..


def expected_rows(lst: list[int], genie: int, md_lamp: int) -> list[int]:
    """the rows msel.c draws from msel_list LST (mlamp.c msel_mrows_now): a divider (-1) wherever the lamp changes;
    GENIE's lamp is MD_LAMP (mgenie.c fill)"""
    from dnfw.waverider import coldfire as CF
    lamp = {t: k for k, (_n, ts) in enumerate(CF.MACHINE_LAMPS) for t in ts}
    lamp[genie] = md_lamp
    rows: list[int] = []
    last = None
    for t in lst:
        g = lamp.get(t, -1)
        if last is not None and g != last:
            rows.append(-1)
        rows.append(t)
        last = g
    return rows


def page_name(title: str) -> str:
    """a page name without stock's " (n/m)" after it"""
    k = title.rfind(" (")
    return title[:k] if k >= 0 and title.endswith(")") else title


def steps(lay: dict, desc: bytes, genie: int, ndesc: int = 1) -> tuple[list[str], list[str], list[str], list[str]]:
    """the menu harness's steps; the labels of its memory reads in order; the labels of its stock-row calls in order;
    the labels of its title reads in order"""
    reads: list[str] = []
    calls: list[str] = []
    titles: list[str] = []

    def mem(label: str, va: int, n: int) -> str:
        reads.append(label)
        return f"mem:{va:#x}:{n}"

    def both(label: str) -> str:                    # the view's cursor, and stock's row under it
        reads.append(label)
        calls.append(label)
        return f"view:{MSEL_VT:#x}:{MSEL_CURSOR}:4,call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}"
    from dnfw.waverider import coldfire as CF
    calls.append("ready")
    values = SOUND + VALUES
    turns = [f"turn:{enc}:{TURN},wait:6" for _k, enc, _s, _l in KNOBS]
    def title(label: str) -> str:                   # the title bar's text (kept with the memory reads, in order)
        titles.append(label)
        return "title"
    s = ["wait:3", mem("guard snapshot", CF.LIST_GUARD, 1),
         "poke:%#x:%02x" % (TYPE_AT, genie), f"wait:4,tap:2,wait:20,{title('nolamp')},png:title_nolamp",  # 5. no lamp
         mem("nolamp before", values, VALUES_N), *turns, mem("nolamp after", values, VALUES_N),   # 6. no lamp: kept
         "poke:%#x:02" % TYPE_AT, "wait:4,tap:2,wait:6,func-src,wait:20,no,wait:20",      # 1. stock's copy first
         mem("guard copied", CF.LIST_GUARD, 1),
         f"poke:{lay['smp_lamps_desc']:#x}:{desc.hex()}", f"poke:{lay['smp_lamps_ndesc']:#x}:{ndesc:08x}",
         f"call:{lay['mg_ready']:#x}",                                      # (a direct call too: calls' first)
         mem("list end", lay["msel_list_end"], 4), mem("list", lay["msel_list"], 4 * CF.LIST_MAX),
         mem("stock vec", CF.LIST_VEC, 12)]
    s += ["poke:%#x:05" % TYPE_AT,                                          # 7. the control: MACHINEDRUM's knob A
          f"wait:4,tap:2,wait:20,up,wait:8,up,wait:8,{title('md page')}",   # (its page 1: UP stops there)
          mem("md before", values, VALUES_N), f"{turns[0]},{title('md A')},png:md_A", mem("md A", values, VALUES_N)]
    s += ["wait:4,tap:2,wait:6,func-src,wait:20,png:open", both("open")]
    s += [f"{k},wait:8,{both(f'{k} {i}')},png:w{i}" for i, k in enumerate(WALK)]
    s += ["down,wait:8,down,wait:8", both("pick"), "yes,wait:20,types", "no,wait:20"]
    s += [f"tap:2,wait:20,{title('lamp')},png:title_lamp"]                   # 5. the lamp's: the genie's name
    s += [mem("lamp before", values, VALUES_N)]                             # 6. the lamp's knobs: popup, sound
    for (k, _enc, _slot, _label), t in zip(KNOBS, turns):
        s += [f"{t},{title(k)},png:knob_{k}", mem(f"lamp {k}", values, VALUES_N)]
    s += ["sync:0,frame:k1"]                            # ... and the frame the DSP gets (the ISR entered once, last)
    return [",".join(s)], reads, calls, titles


def slot_word(values: str | None, slot: int) -> int | None:
    """the sound's word of SLOT from a read of its values (VALUES_N bytes from sound + VALUES)"""
    if not values:
        return None
    b = bytes.fromhex(values)
    return struct.unpack_from(">H", b, 2 * slot)[0] if 2 * slot + 2 <= len(b) else None


def frame_word(frames: dict, name: str, slot: int) -> int | None:
    """track 1's word of SLOT in the frame the ColdFire built for the DSP (the frame step NAME's file)"""
    f = frames.get(name, {}).get("file")
    if not f or not pathlib.Path(f).exists():
        return None
    return struct.unpack_from(">H", pathlib.Path(f).read_bytes(), FRAME_SLOTS + 2 * (slot - FRAME_SLOT0))[0]


def knob_facts(mem: dict, titles: dict, frames: dict) -> tuple[dict, dict]:
    """6. (2026-12-14) TRX-SD's knobs A, B, G pushed and turned on track 1's SRC page: with no lamp the track's values
    are kept (not one byte of them written); with the lamp each knob's popup names its label, its word in the sound moves
    up, and the frame the DSP gets afterwards carries the new word (nearer it than the word before the turn: the frame is
    the modulated mirror's). 7. the control: MACHINEDRUM's knob A moves its word, "Pitch" in its popup.
    TITLES: label -> the title bar's text (steps' title labels)"""
    facts, seen = {}, {}
    facts["6. no lamp, track 1 on 58: knobs A, B, G turned, the track's values kept (nothing written)"] = (
        mem.get("nolamp before") is not None and mem.get("nolamp before") == mem.get("nolamp after"))
    prev = "lamp before"
    for k, _enc, slot, label in KNOBS:
        t = titles.get(k, "")
        w0, w1 = slot_word(mem.get(prev), slot), slot_word(mem.get(f"lamp {k}"), slot)
        f1 = frame_word(frames, "k1", slot)
        seen[k] = {"title": t, "sound": [w0, w1], "frame": f1}
        moved = w0 is not None and w1 is not None and w1 > w0
        facts[f"6. the lamp in: knob {k}'s popup names {label}"] = t.startswith(label + "=")
        facts[f"6. the lamp in: knob {k} moves its word in the sound (slot {slot}) up"] = moved
        facts[f"6. the lamp in: the frame for the DSP carries knob {k}'s new word"] = (
            moved and f1 is not None and abs(f1 - w1) < abs(f1 - w0))
        prev = f"lamp {k}"
    page, t_md = titles.get("md page", ""), titles.get("md A", "")
    m0, m1 = slot_word(mem.get("md before"), KNOBS[0][2]), slot_word(mem.get("md A"), KNOBS[0][2])
    seen["MD"] = {"page": page, "title": t_md, "sound": [m0, m1]}
    facts["7. the control, track 1 on MACHINEDRUM, its SRC page 1: knob A moves its word up, \"Pitch\" in the popup"] = (
        "(1/2)" in page and t_md.startswith("Pitch=") and m0 is not None and m1 is not None and m1 > m0)
    return facts, seen


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--python", default=sys.executable)
    a = p.parse_args()
    from dnfw.mnm import machines as MMN
    from dnfw.mods import waverider as W
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import lampdesc as LDS
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}   # (functions: the text symbols)
    d = LDS.TRXSD
    descs = [*LDS.md_lamp_machines(), *LDS.syn_lamp_machines()]   # (2.0 stage 4) the md and wishes lamps': MACHINEDRUM and our engines stay listed
    desc = b"".join(LDS.pack_machine(x) for x in descs)
    (text,), reads, calls, tlabels = steps(lay, desc, d.type, len(descs))
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    rj = work / "menu.json"
    cmd = [a.python, "-u", str(HERE / "emu_waverider_menu.py"), "--root", str(ROOT), "--build", a.build,
           "--snapshot", a.snapshot, "--steps", text, "--png-dir", str(work / "png"), "--json", str(rj)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    (work / "menu.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not rj.exists():
        print((r.stdout + r.stderr)[-1500:])
        print("FAIL: the menu harness did not finish")
        return 1
    res = json.loads(rj.read_text())
    mem = dict(zip(reads, (v for k, v in res["memory"].items() if k.startswith("0x"))))
    stock_type = dict(zip(calls, (c["d0"] for c in res["direct_calls"])))
    types = res["memory"].get(next((k for k in res["memory"] if k.startswith("types@")), ""), [None])
    titles = [v for k, v in res["memory"].items() if k.startswith("title@")]
    tl = dict(zip(tlabels, titles))
    t_none, t_lamp = tl.get("nolamp", ""), tl.get("lamp", "")

    def word(h: str | None) -> int | None:
        return None if not h else int(h, 16)
    n_list = (word(mem["list end"]) - lay["msel_list"]) // 4
    lst = list(struct.unpack(f">{n_list}I", bytes.fromhex(mem["list"])[:4 * n_list]))
    begin, end, cap = struct.unpack(">3I", bytes.fromhex(mem["stock vec"]))
    md_lamp = [n for n, _ in CF.MACHINE_LAMPS].index(CF.MD_LAMP)
    rows = expected_rows(lst, d.type, md_lamp)

    def drawn(label: str) -> int | None:
        at = word(mem.get(label))
        return rows[at] if at is not None and 0 <= at < len(rows) else None
    seq = [stock_type.get(f"{k} {i}") for i, k in enumerate(WALK)]
    want = [MMN.MONO_TYPE, d.type, MMN.MONO_TYPE, CF.MD_TYPE]
    facts = {
        "1. stock's list copied before the lamps were read (the DN2's order): its guard set": word(mem["guard copied"]) == 1,
        "1. mg_ready put 58 in msel_list after its lamp's rows":
            lst == [x for n, ts in CF.MACHINE_LAMPS for x in (*ts, *((d.type,) if n == CF.MD_LAMP else ()))],
        "2. stock's copy holds msel_list's types (its begin..end), inside its capacity":
            (end - begin) // 4 == n_list and cap - begin >= 4 * n_list,
        "3. MACHINE SEL opened on MACHINEDRUM: stock's cursor row MACHINEDRUM, drawn the same":
            stock_type.get("open") == CF.MD_TYPE and drawn("open") == CF.MD_TYPE,
        "3. DOWN, DOWN, UP, UP: stock's cursor rows MONOMACHINE, 58, MONOMACHINE, MACHINEDRUM": seq == want,
        "3. after every key the row drawn selected is stock's cursor row":
            all(drawn(f"{k} {i}") == stock_type.get(f"{k} {i}") for i, k in enumerate(WALK)),
        "4. DOWN, DOWN to 58, YES: track 1 on 58": stock_type.get("pick") == d.type and types[0] == d.type,
        "5. no lamp, track 1 on 58: the SRC page's title is \"?\"": page_name(t_none) == "?",
        f"5. the lamp in, track 1 on 58: the SRC page's title is {d.name!r}": page_name(t_lamp) == d.name,
    }
    kf, knobs = knob_facts(mem, tl, res.get("frames", {}))
    facts.update(kf)
    facts.update(syn_lamp_facts(a, lay, work))
    facts.update(md_lamp_facts(a, lay, work))
    facts.update(one_lamp_facts(a, lay, work))
    for k, v in facts.items():
        print(f"{'PASS' if v else 'FAIL'}: {k}")
    good = all(facts.values())
    out = {"pass": good, "facts": facts, "walk": seq, "drawn": [drawn(f"{k} {i}") for i, k in enumerate(WALK)],
           "open": [stock_type.get("open"), drawn("open")], "list": lst, "stock_vec": [begin, end, cap],
           "guard": [mem.get("guard snapshot"), mem.get("guard copied")], "types": types, "titles": titles,
           "knobs": knobs, "alone": ALONE}
    print(json.dumps({k: v for k, v in out.items() if k != "facts"}))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


def syn_lamp_facts(a, lay: dict, work: pathlib.Path) -> dict[str, bool]:
    """(2.0 stage 4, the wishes lamp) a power-on's mg_ready with NO wishes lamp (only TRX-SD's description): our seven
    engines leave msel_list, the rest stays as built; each is in no lamp (msel_mlamp_of 255) and its short name (the track
    box) is one "?" (csrc/msel/mgenie.c syn_ready)"""
    from dnfw.mnm import machines as MMN
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import mdgenie as MG, syngenie as SG
    if not SG.ENABLED:
        return {}
    desc = LDS.pack_machine(LDS.TRXSD)
    s = ["wait:3", f"poke:{lay['smp_lamps_desc']:#x}:{desc.hex()}", f"poke:{lay['smp_lamps_ndesc']:#x}:00000001",
         f"call:{lay['mg_ready']:#x}", f"mem:{lay['msel_list_end']:#x}:4", f"mem:{lay['msel_list']:#x}:{4 * CF.LIST_MAX}"]
    s += [f"mem:{lay['msel_mlamp_of']:#x}:64", f"mem:{lay['mnm_name_short']:#x}:{4 * len(MMN.CF_TYPES)}"]
    rj = work / "nosyn.json"
    cmd = [a.python, "-u", str(HERE / "emu_waverider_menu.py"), "--root", str(ROOT), "--build", a.build,
           "--snapshot", a.snapshot, "--steps", ",".join(s), "--png-dir", str(work / "png"), "--json", str(rj)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    (work / "nosyn.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not rj.exists():
        return {"8. no wishes lamp: the harness finished": False}
    res = json.loads(rj.read_text())
    mems = [v for k, v in res["memory"].items() if k.startswith("0x")]
    n = (int(mems[0], 16) - lay["msel_list"]) // 4
    lst = list(struct.unpack(f">{n}I", bytes.fromhex(mems[1])[:4 * n]))
    lamp_of = bytes.fromhex(mems[2])
    short = struct.unpack(f">{len(MMN.CF_TYPES)}I", bytes.fromhex(mems[3]))
    gone = LDS.presence_types()                 # (2.1) and the sample types (no dt2 lamp either)
    syn = {short[MMN.CF_TYPES.index(t)] for t in gone if t in MMN.CF_TYPES}   # (a sample type: no place, its name kept)
    want = [x for nm, ts in CF.MACHINE_LAMPS
            for x in (*(t for t in ts if t not in gone and not (MG.ENABLED and t == MG.TYPE)), *((LDS.TRXSD.type,) if nm == CF.MD_LAMP else ()))]
    return {"8. no wishes lamp: our seven engines left msel_list, TRX-SD joined, the rest as built": lst == want,
            "8. no wishes lamp: each engine in no lamp (255), its short name one string (\"?\")":
                all(lamp_of[t] == 255 for t in gone) and len(syn) == 1}


def md_lamp_facts(a, lay: dict, work: pathlib.Path) -> dict[str, bool]:
    """(2.0 stage 4, the md lamp) a power-on's mg_ready with NO description of type 5 (only TRX-SD's): MACHINEDRUM leaves
    msel_list, track 1 on 5 shows MACHINEDRUM's page with "?" in the track box (csrc/msel/mgenie.c md_ready; md_page.c)"""
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import mdgenie as MG, syngenie as SG
    if not MG.ENABLED:
        return {}
    from dnfw.waverider import coldfire as CF
    desc = LDS.pack_machine(LDS.TRXSD)
    s = ["wait:3", f"poke:{lay['smp_lamps_desc']:#x}:{desc.hex()}", f"poke:{lay['smp_lamps_ndesc']:#x}:00000001",
         f"call:{lay['mg_ready']:#x}", f"mem:{lay['msel_list_end']:#x}:4", f"mem:{lay['msel_list']:#x}:{4 * CF.LIST_MAX}",
         f"call:{lay['mg_md_missing']:#x}", "poke:%#x:05" % TYPE_AT, "wait:4,tap:2,wait:20,png:md_nolamp"]
    rj = work / "nolamp.json"
    cmd = [a.python, "-u", str(HERE / "emu_waverider_menu.py"), "--root", str(ROOT), "--build", a.build,
           "--snapshot", a.snapshot, "--steps", ",".join(s), "--png-dir", str(work / "png"), "--json", str(rj)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    (work / "nolamp.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not rj.exists():
        return {"8. no md lamp: the harness finished": False}
    res = json.loads(rj.read_text())
    mems = [v for k, v in res["memory"].items() if k.startswith("0x")]
    n = (int(mems[0], 16) - lay["msel_list"]) // 4
    lst = list(struct.unpack(f">{n}I", bytes.fromhex(mems[1])[:4 * n]))
    missing = [c["d0"] for c in res["direct_calls"]][-1]
    want = [x for n, ts in CF.MACHINE_LAMPS                     # 5 out; TRX-SD (its description given) after its lamp's rows
            for x in (*(t for t in ts if t != MG.TYPE and t not in LDS.presence_types()), *((LDS.TRXSD.type,) if n == CF.MD_LAMP else ()))]
    return {"8. no md lamp: MACHINEDRUM (5) left msel_list, TRX-SD joined, the rest as built": lst == want,
            "8. no md lamp: mg_md_missing() is 1 (the track box reads \"?\")": missing == 1}


ALONE: dict = {}                                 # fact 9's walk: where it starts, the rows stock's cursor gave, the rows wanted


def one_lamp_facts(a, lay: dict, work: pathlib.Path) -> dict[str, bool]:
    """(the User, 2026-12-19: MD and MNM are one lamp) a power-on with no lamp at all: MONOMACHINE stands alone in the old
    machines' lamp (coldfire.MD_LAMP), so FUNC + DOWN from the row before it reaches it and FUNC + UP goes back to the
    first row of the lamp before (with a lamp of its own MD was empty then, and FUNC + UP / DOWN stopped in front of it).
    The row before it is DT2's first, or with the sample engines a lamp (2.1, dnfw.sampler.dt2lamp: with no lamp DT2's
    rows leave too, as WISHES's and DN2MK2's) the last row of the last lamp before it that keeps one. (2.1, the User
    2026-12-26) the empty lamps between are passed and not drawn: fact 10 counts the lamps' column's rows"""
    from dnfw.mnm import machines as MMN
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import mdgenie as MG
    lamps = dict(CF.MACHINE_LAMPS)
    if not MG.ENABLED or lamps[CF.MD_LAMP] != (CF.MD_TYPE, MMN.MONO_TYPE):
        return {}
    from dnfw.sampler import dt2lamp as DT
    from dnfw.sampler import machines as SM
    from dnfw.waverider import syngenie as SG
    gone = {*SG.TYPES, *(SM.TYPES if DT.on() else ()), CF.MD_TYPE}
    before = [t for n, ts in CF.MACHINE_LAMPS[:[n for n, _ in CF.MACHINE_LAMPS].index(CF.MD_LAMP)] for t in ts if t not in gone]
    dt2 = before[-1] if DT.on() else lamps["DT2"][0]
    row = f"call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}"
    s = ["wait:3", f"poke:{lay['smp_lamps_ndesc']:#x}:00000000", f"call:{lay['mg_ready']:#x}",
         f"poke:{TYPE_AT:#x}:{dt2:02x}", f"wait:4,tap:2,wait:6,func-src,wait:20,{row}",
         f"func-down,wait:8,{row},png:alone", f"down,wait:8,{row}", f"func-up,wait:8,{row},png:alone_up", "no,wait:20"]
    rj = work / "alone.json"
    cmd = [a.python, "-u", str(HERE / "emu_waverider_menu.py"), "--root", str(ROOT), "--build", a.build,
           "--snapshot", a.snapshot, "--steps", ",".join(s), "--png-dir", str(work / "png"), "--json", str(rj)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    (work / "alone.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not rj.exists():
        return {"9. no lamp at all: the harness finished": False}
    res = json.loads(rj.read_text())
    rows = [c["d0"] for c in res["direct_calls"]][1:]
    held = [n for n, ts in CF.MACHINE_LAMPS if [t for t in ts if t not in gone]]    # the lamps that keep a row
    drawn = {k: lamp_rows_drawn(res["screens"].get(k)) for k in ("alone", "alone_up")}
    # FUNC + UP lands on the first row of the lamp before (mlamp.c ml_jump): DT2's first was the row it came from, DN2's is 0
    back = [t for t in lamps[held[held.index(CF.MD_LAMP) - 1]] if t not in gone][0]
    want = [dt2, MMN.MONO_TYPE, MMN.MONO_TYPE, back]
    ALONE.update(start=dt2, rows=rows, want=want, held=held, drawn=drawn)
    return {f"9. no lamp at all: FUNC + DOWN from the row before reaches MONOMACHINE, alone in {CF.MD_LAMP}; FUNC + UP goes "
            "back to the first row of the lamp before": rows == want,
            f"10. no lamp at all: the lamps' column shows only the lamps that hold a machine ({', '.join(held)}), no empty one, "
            "on both screens (2.1, the User: a group without anything is not a group)":
                all(v == len(held) for v in drawn.values())}


def lamp_rows_drawn(png) -> int:
    """the lamps' column's rows that hold any lit pixel, from the top, until the first empty one (mlamp.c lamps: LAMP_TOP
    + 8 k, the bar 2 above to 5 below); -1: no picture. An empty row before a drawn one counts as a gap: -2"""
    import numpy as np
    from PIL import Image
    from dnfw.waverider import msel as MS
    if not png or not pathlib.Path(png).is_file():
        return -1
    im = np.array(Image.open(png).convert("L")) > 128
    k = im.shape[1] // 128
    x0, x1 = MS.LAMP_X
    lit = [bool(im[(MS.LAMP_TOP + 8 * r - 2) * k:(MS.LAMP_TOP + 8 * r + 6) * k, x0 * k:(x1 - 3) * k].any())
           for r in range(MS.LAMP_ROWS)]
    n = lit.index(False) if False in lit else len(lit)
    return n if not any(lit[n:]) else -2


if __name__ == "__main__":
    raise SystemExit(main())
