#!/usr/bin/env python3
"""Copy what the app shows of dn2-wishes' INSERT effects and its 7 x 5 icons into design/inserts.json, which the app embeds.

Read from dn2-wishes' build code: each effect's knobs in the order of the DN2's page, their names, defaults and switches, and
the text the DN2 writes for each of a knob's 128 positions (its own function, compiled here and asked; none of its code is
kept). RIFT's machines have no icon there: ours are in crates/dn2ui/src/icons.rs.

    python3 tools/sync_inserts.py [path/to/a dn2-wishes tree of 2.0]
"""
import json
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLACES = 6
AUTO, PGAIN = 6, 8                      # ins.c X_AUTO, X_TPG: no K of the record, fields of their own in command 90
SWITCHES = ("AUTO_LABEL", "WMODE_LABEL")
FUZZ, TAPE, SUB = 1, 2, 9


def field_of(kind: int, page: int, k: int) -> int:
    """the stored field of place K (ins.c field_of, for the types without a lamp)"""
    if kind == FUZZ:
        return 4 if page else (k if k < 4 else 5 if k == 4 else AUTO)
    if kind == TAPE:
        return 4 + k if page else (k if k < 4 else PGAIN if k == 4 else AUTO)
    return k + (kind == SUB)


def field_name(f: int) -> str:
    return {AUTO: "AUTO", PGAIN: "PGAIN"}.get(f) or f"K{f + 1}"


def c_table(text: str, name: str) -> str:
    """what stands between the braces of NAME[TYPES][6] = { ... };, without comments"""
    body = re.search(re.escape(name) + r"\[TYPES\]\[6\] = \{(.*?)\n\};", text, re.S).group(1)
    return re.sub(r"/\*.*?\*/", "", body, flags=re.S)


def machine_icons(msel) -> dict[int, list[str]]:
    """type -> icon; our machines' types from obclient's dn2_name (msel's own way there needs the Machinedrum's OS file)"""
    rust = (ROOT / "crates/obclient/src/machines.rs").read_text()
    numbers = {name: int(t) for t, name in re.findall(r'(\d+) => "([^"]+)"', rust[rust.index("pub fn dn2_name"):])}
    ours = {numbers[shown]: msel.OUR_ICONS[key] for key, shown in msel.OUR_NAMES.items() if shown in numbers}
    return dict(sorted({**msel.MACHINE_ICONS, **ours, **msel.owner_icons()}.items()))


def lamp_effects(wishes: Path) -> list:
    """lampdesc.py's insert descriptions: its part before the first machine, which needs the Machinedrum's OS file"""
    file = wishes / "src/dnfw/waverider/lampdesc.py"
    module = types.ModuleType("dnfw.waverider.lampdesc")
    module.__package__ = "dnfw.waverider"
    sys.modules[module.__name__] = module
    exec(compile(file.read_text().split("\nTRXSD = ")[0], file, "exec"), module.__dict__)
    return list(module.GENIES)


class Texts:
    """the DN2's text for a value: its unit_text_of, built for this machine"""

    def __init__(self, wishes: Path, units):
        src = (wishes / "csrc/waverider/md_page.c").read_text()
        code = src[src.index("static int ucat("):]
        code = code[:code.index("\n}\n", code.index("*unit_text_of(")) + 3]
        self.kinds, self.at, curves = units.ins_tables()
        flat = ", ".join("{" + ", ".join(map(str, c)) + "}" for c in curves)
        main = ('int main(void) { int a, b, c; while (scanf("%d %d %d", &a, &b, &c) == 3) '
                '{ const char *t = unit_text_of(a, b, c); puts(t ? t : ""); } return 0; }')
        program = "\n".join(["#include <stdio.h>", "#define DN2_STOCK_UNITS 0",
                             *(f"#define MU_{k.upper()} {n}" for n, k in enumerate(units.KINDS)),
                             "static const unsigned short mnm_glid[1][128];",
                             f"static const short mnm_curves[][17] = {{{flat}}};",
                             re.sub(r'__attribute__\(\((?:section|optimize)\("[^"]*"\)\)\)', "", code), main])
        with tempfile.TemporaryDirectory() as d:
            c, exe = Path(d) / "t.c", Path(d) / "t"
            c.write_text(program)
            subprocess.run(["cc", "-w", "-O1", "-o", exe, c], check=True)
            ask = [(t, f, v) for t in range(len(self.kinds)) for f in range(9) for v in range(128)]
            lines = "\n".join(f"{self.kinds[t][f]} {self.at[t][f]} {v}" for t, f, v in ask)
            out = subprocess.run([exe], input=lines, capture_output=True, text=True, check=True).stdout.split("\n")
        self.text = dict(zip(ask, out))

    def of(self, kind: int, f: int) -> list[str]:
        got = [self.text[kind, f, v] for v in range(128)]
        return got if any(got) else [str(v) for v in range(128)]


def place(kind: int, f: int, label: str, default: int, switch: bool, texts: Texts) -> dict:
    p = {"label": label, "field": field_name(f), "default": default, "texts": "|".join(texts.of(kind, f))}
    return {**p, "switch": True} if switch else p


def main() -> int:
    wishes = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "dn2-wishes/worktrees/lamp-rift")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(wishes / "src"))
    from dnfw.engines import units
    from dnfw.waverider import msel
    ins = (wishes / "csrc/inserts/ins.c").read_text()
    rows = [re.findall(r'"([^"]*)"|(\w+_LABEL)', r) for r in re.findall(r"\{([^{}]*)\}", c_table(ins, "LABEL"))]
    rows2 = {k: re.findall(r'"([^"]*)"', r) for k, r in re.findall(r"\[(\w+)\] = \{([^{}]*)\}", c_table(ins, "LABEL2"))}
    page2 = {FUZZ: rows2["T_FUZZ"], TAPE: rows2["T_TAPE"]}
    words = dict(re.findall(r'static const char (\w+_LABEL)\[\] = "(\w+)"', ins))
    defaults = [[int(v.strip().replace("SUB_DRY", "127")) for v in r.split(",")] for r in re.findall(r"\{([^{}]*)\}", c_table(ins, "DEFAULT"))]
    order = [int(n) for n in re.search(r"ORDER\[TYPES\] = \{([^}]*)\}", ins).group(1).split(",")]
    texts, lamps, effects = Texts(wishes, units), {d.type: d for d in lamp_effects(wishes)}, {}
    for kind, name in msel.FX_NAMES.items():
        places = []
        if kind in lamps:
            d = lamps[kind]
            for k, label in enumerate(d.labels):
                if label:
                    places.append(place(kind, d.place_map[k], label, d.defaults[d.place_map[k]], bool(d.switch_mask >> k & 1), texts))
        else:
            for page, labels in enumerate((rows[kind], page2.get(kind, []))):
                for k, got in enumerate(labels):
                    label, word = got if isinstance(got, tuple) else (got, "")
                    if label or word:
                        f = field_of(kind, page, k)
                        default = defaults[kind][f] if f < PLACES else {AUTO: 0, PGAIN: 64}[f]
                        places.append(place(kind, f, label or words[word], default, word in SWITCHES, texts))
        effects[kind] = {"name": name, "icon": msel.FX_ICONS[kind], "lamp": kind in lamps, "places": places}
    head = subprocess.run(["git", "-C", str(wishes), "log", "-1", "--format=%h %cs"], capture_output=True, text=True, check=True).stdout.strip()
    out = {"source": f"dn2-wishes csrc/inserts, src/dnfw/waverider/msel.py ({head})", "order": order, "types": effects,
           "machine_icons": machine_icons(msel)}
    text = json.dumps(out, indent=1, ensure_ascii=True)
    (ROOT / "design/inserts.json").write_text(text + "\n")
    print(f"design/inserts.json: {len(effects)} effects, {sum(len(t['places']) for t in effects.values())} knobs, {len(out['machine_icons'])} machine icons, {len(text)} B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
