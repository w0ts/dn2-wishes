"""A digikit machine module as the lampiser reads it (docs/design/dsp-load/lampise.md 1).

From the module's folder: module.toml (its id, its DSP sources), the builder calls of src/module.c (its machine, pages and
parameters), and from its DSP assembly the descriptor's `.VAR` words and the helpers it calls (`.EXTERN`). Anything this
reader does not know is refused with the reason: a module is taken whole or not at all.
"""
from __future__ import annotations

import dataclasses
import pathlib
import re
import tomllib

VENDOR = pathlib.Path(__file__).resolve().parent / "vendor" / "digikit"
# (2026-12-20) other projects' digikit modules, vendored beside digikit's: terrain-dn2's TERRAIN (em/terreno)
VENDORS = (VENDOR, VENDOR.parent / "terrain-dn2")
CONTRACT = VENDOR / "sdk" / "dsp" / "contract" / "dk_machine.inc"
# the helpers of digikit's dsp-voice a module may CALL, each vendored alone (vendor/digikit/runtime)
HELPERS = {"_dv_exp2": VENDOR / "runtime" / "dv_exp2.s"}
# the include paths a module's `#include "..."` resolves against, in digikit's order (its -I list for module DSP code)
INCLUDE_DIRS = (VENDOR / "sdk" / "dsp" / "contract", VENDOR / "sdk")
DESC_FIELDS = ("magic", "contract", "n_params", "voices", "state_bytes", "state_clear_bytes", "max_call_depth",
               "stack_bytes")
# module.c calls this reader understands; dk_machine_param_set_glyph only draws digikit's own icon: ignored
_ADD = re.compile(r'dk_machine_add\(\s*ctx\s*,\s*DK_MACHINE_ID_(\w+)\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\)')
_PAGE = re.compile(r'dk_machine_add_page\(\s*\w+\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\)')
_PARAM = re.compile(r'dk_machine_page_add_param\(\s*\w+\s*,\s*"([^"]*)"\s*,\s*"([^"]*)"\s*,\s*(-?\d+)\s*\)')
_IGNORED = ("dk_machine_param_set_glyph",)
_CALL = re.compile(r"\b(dk_\w+)\s*\(")
_KNOWN = ("dk_machine_add", "dk_machine_add_page", "dk_machine_page_add_param", *_IGNORED)


class ModuleError(ValueError):
    """a module the lampiser refuses, with the reason"""


# (2026-12-20) a module that declares its knobs as digikit's params registry rows (`[[entry]] registry = "params"`, its
# machine by `DK_MACHINE(...)` in module.c: terrain-dn2's em/terreno) needs these of digikit's: the voice adapter, the
# machine and params registries. The lampiser is all three (the shim, the class 4 description, the frame slots' words)
ENTRY_REQUIRES = frozenset(("core/dsp-voice", "core/machines", "core/params"))
FIRST_SLOT = 25                             # the Digitone II's machine frame slot of parameter word 0 (25 .. 64)
WORD_FULL = (0, 0x7F00)                     # a knob's whole word range, 0..127 << 8
_DK_MACHINE = re.compile(r"\bDK_MACHINE\(\s*(\w+)\s*,(.*?)\)\s*;", re.S)
_FIELD = re.compile(r'\.(\w+)\s*=\s*"([^"]*)"')


@dataclasses.dataclass(frozen=True)
class Param:
    long: str
    short: str
    default: int                            # the knob, 0..127
    lo: int = WORD_FULL[0]                  # the word's range the module expects (its params row's min, max): 0..0x7f00
    hi: int = WORD_FULL[1]                  # unless the row says otherwise (TERRAIN's tunes, BANK, WAVX, WAVY)
    id: str = ""                            # its params row's id (an entry-style module's), else ""


@dataclasses.dataclass(frozen=True)
class Module:
    id: str                                 # module.toml's, e.g. "fadedlimes/pd"
    machine: str                            # the [[machine]] id, e.g. "pd": its symbols are _<machine>_render ...
    name: str                               # the machine's long name (module.c)
    short: str
    page: str
    params: tuple[Param, ...]
    desc: dict                              # DESC_FIELDS -> int
    dsp: tuple[pathlib.Path, ...]           # its DSP sources
    helpers: tuple[str, ...]                # the dsp-voice helpers it calls (HELPERS' keys)
    folder: pathlib.Path
    sym: str = ""                           # its symbols' stem: _<sym>_render, _<sym>_note_on, _<sym>_desc ("va" for ANALOG)
    data: tuple[tuple[str, int], ...] = ()  # its DM words besides the descriptor (`.VAR name = value;`), load-time values
    pages: tuple[tuple[int, ...], ...] = () # an entry-style module's pages: the parameter words of each, in its order
    slots: bool = False                     # True: parameter word k is frame slot FIRST_SLOT + k (an entry-style module)

    @property
    def render(self) -> str:
        return f"_{self.sym or self.machine}_render"

    @property
    def note_on(self) -> str:
        return f"_{self.sym or self.machine}_note_on"


def stem(asm: str) -> str:
    """the module's symbol stem, from its `.GLOBAL _<stem>_render;` and `_<stem>_note_on` (one of each)"""
    r = re.findall(r"^\s*\.GLOBAL\s+_(\w+)_render\s*;", asm, re.M)
    n = re.findall(r"^\s*\.GLOBAL\s+_(\w+)_note_on\s*;", asm, re.M)
    if len(r) != 1 or r != n:
        raise ModuleError(f"entries _<x>_render {r} and _<x>_note_on {n}: one of each, the same stem")
    return r[0]


def defines(asm: str) -> dict[str, int]:
    """the module's own numeric #defines (PLUCK: PK_STATE ...)"""
    return {m.group(1): int(m.group(2), 0)
            for m in re.finditer(r"^#define\s+(\w+)\s+(-?(?:0x[0-9a-fA-F]+|\d+))\s*(?://.*)?$", asm, re.M)}


def data_words(asm: str, sym: str) -> tuple[tuple[str, int], ...]:
    """the DM sections' `.VAR name = value;` besides the descriptor's; anything else there is refused"""
    out, dm = [], False
    for line in asm.splitlines():
        t = line.split("//", 1)[0].strip()
        if t.upper().startswith(".SECTION"):
            dm = "/DM" in t.upper()
            continue
        if not dm or not t or t.upper().startswith(".GLOBAL"):
            continue
        m = re.fullmatch(r"\.VAR\s+(\w+)\s*=\s*(-?(?:0x[0-9a-fA-F]+|\d+))\s*;", t)
        if not m:
            if re.match(rf"\.VAR\s+_{re.escape(sym)}_desc\d*\s*=", t):
                continue
            raise ModuleError(f"a data line the lampiser does not take: {t!r} (one word `.VAR name = number;` only)")
        if not re.fullmatch(rf"_{re.escape(sym)}_desc\d*", m.group(1)):
            out.append((m.group(1), int(m.group(2), 0) & 0xFFFFFFFF))
    return tuple(out)


def contract() -> dict[str, int]:
    """dk_machine.inc's #defines (digikit writes them in decimal: the assembler's macros)"""
    out = {}
    for m in re.finditer(r"^#define\s+(DK_\w+)\s+(-?\d+)\s*$", CONTRACT.read_text(encoding="utf-8"), re.M):
        out[m.group(1)] = int(m.group(2))
    return out


def _value(text: str, names: dict[str, int]) -> int:
    t = text.strip()
    if re.fullmatch(r"-?(0x[0-9a-fA-F]+|\d+)", t):
        return int(t, 0)
    if t in names:
        return names[t]
    raise ModuleError(f"a descriptor word {t!r}: neither a number nor a name of dk_machine.inc")


def descriptor(asm: str, machine: str) -> dict[str, int]:
    """the `.VAR _<machine>_desc, _desc1 ...` words (MACHINE: the symbols' stem; names from dk_machine.inc and the
    module's own #defines) (8, or 10 in modules older than machines 0.8: max cycles a block and
    at note-on after stack_bytes' place were dropped later; only the first 8 are the contract's)"""
    names = {**defines(asm), **contract()}
    words = {}
    for m in re.finditer(rf"^\s*\.VAR\s+_{re.escape(machine)}_desc(\d*)\s*=\s*([^;]+);", asm, re.M):
        words[int(m.group(1) or 0)] = _value(m.group(2), names)
    if sorted(words) not in (list(range(8)), list(range(10))):
        raise ModuleError(f"{machine}: the descriptor has words {sorted(words)}, not 0..7 (or 0..9)")
    if len(words) == 10:                    # (older: words 6, 7 the max cycles; 8, 9 depth and stack)
        words = {0: words[0], 1: words[1], 2: words[2], 3: words[3], 4: words[4], 5: words[5], 6: words[8], 7: words[9]}
    d = {f: words[k] for k, f in enumerate(DESC_FIELDS)}
    if d["magic"] != names["DK_MAGIC"] or d["contract"] & 0xFF != names["DK_MACHINE_V1"]:
        raise ModuleError(f"{machine}: not a digikit machine descriptor of contract v1")
    return d


def _builder(text: str) -> tuple[tuple[str, str, str], tuple[str, str], tuple[Param, ...]]:
    unknown = sorted({c for c in _CALL.findall(text) if c.startswith("dk_machine") and c not in _KNOWN})
    if unknown:
        raise ModuleError(f"module.c calls {unknown}: the lampiser knows only {list(_KNOWN)}")
    adds, pages = _ADD.findall(text), _PAGE.findall(text)
    if len(adds) != 1 or len(pages) != 1:
        raise ModuleError(f"module.c declares {len(adds)} machine(s) and {len(pages)} page(s): one of each is taken")
    params = tuple(Param(lg, sh, int(d)) for lg, sh, d in _PARAM.findall(text))
    return adds[0], pages[0], params


def read(folder: pathlib.Path) -> Module:
    folder = pathlib.Path(folder)
    meta = tomllib.loads((folder / "module.toml").read_text(encoding="utf-8"))
    mod, machines = meta.get("module", {}), meta.get("machine", [])
    if not machines and any(e.get("registry") == "params" for e in meta.get("entry", [])):
        return read_entries(folder, meta)
    if mod.get("type") != "machine" or len(machines) != 1:
        raise ModuleError(f"{folder.name}: not a module of one machine (type {mod.get('type')!r}, {len(machines)} machines)")
    if mod.get("requires"):
        raise ModuleError(f"{mod['id']}: it requires {mod['requires']} (digikit services the lampiser does not give)")
    machine = machines[0]["id"]
    dsp = tuple(folder / s for o in meta.get("object", []) if o.get("place") == "dsp.l2" for s in o.get("sources", []))
    if not dsp or not all(p.suffix == ".s" and p.exists() for p in dsp):
        raise ModuleError(f"{mod['id']}: its DSP sources {[str(p) for p in dsp]} are not assembly files here")
    (cid, name, short), (page, _pshort), params = _builder((folder / "src" / "module.c").read_text(encoding="utf-8"))
    if cid.lower() != machine:
        raise ModuleError(f"{mod['id']}: module.c adds DK_MACHINE_ID_{cid}, module.toml's machine is {machine!r}")
    asm = "\n".join(p.read_text(encoding="utf-8") for p in dsp)
    sym = stem(asm)
    desc = descriptor(asm, sym)
    if desc["n_params"] != len(params):
        raise ModuleError(f"{mod['id']}: the descriptor says {desc['n_params']} parameters, module.c adds {len(params)}")
    if desc["contract"] & ~0xFF:
        raise ModuleError(f"{mod['id']}: contract flags {desc['contract'] & ~0xFF:#x} (stereo, gate): not taken yet")
    if desc["stack_bytes"]:
        raise ModuleError(f"{mod['id']}: it uses {desc['stack_bytes']} bytes of data stack: not taken yet")
    externs = tuple(re.findall(r"^\s*\.EXTERN\s+(\w+)\s*;", asm, re.M))
    unknown = [e for e in externs if e not in HELPERS]
    if unknown:
        raise ModuleError(f"{mod['id']}: it calls {unknown}, which the lampiser does not carry ({sorted(HELPERS)})")
    for e in (f"_{sym}_render", f"_{sym}_note_on"):
        if not re.search(rf"^\s*{e}:", asm, re.M):
            raise ModuleError(f"{mod['id']}: no entry {e}")
    return Module(mod["id"], machine, name, short, page, params, desc, dsp, externs, folder, sym, data_words(asm, sym))


def _dsp_sources(folder: pathlib.Path, meta: dict, mid: str) -> tuple[pathlib.Path, ...]:
    dsp = tuple(folder / s for o in meta.get("object", []) if o.get("place") == "dsp.l2" for s in o.get("sources", []))
    if not dsp or not all(p.suffix == ".s" and p.exists() for p in dsp):
        raise ModuleError(f"{mid}: its DSP sources {[str(p) for p in dsp]} are not assembly files here")
    return dsp


def _entry_params(meta: dict, mid: str) -> tuple[Param, ...]:
    """the params registry rows, word k on frame slot FIRST_SLOT + k (digikit's adapter passes knob positions in a row:
    terrain-dn2's patch, ADM_PARAM_SLOT0 ..), each with its word range and default"""
    rows = sorted((e for e in meta.get("entry", []) if e.get("registry") == "params"), key=lambda e: int(e["slot"]))
    out = []
    for k, e in enumerate(rows):
        slot, lo, hi, dflt = int(e["slot"]), int(e["min"]), int(e["max"]), int(e["default"])
        if slot != FIRST_SLOT + k:
            raise ModuleError(f"{mid}: params row {e['id']} on slot {slot}, not {FIRST_SLOT + k}: the rows' slots in a row")
        if not 0 <= lo <= dflt <= hi <= 0x7F00 or dflt & 0xFF:
            raise ModuleError(f"{mid}: {e['id']} range {lo:#x}..{hi:#x} default {dflt:#x}: a knob's word, 0..0x7f00, "
                              "a whole knob step")
        out.append(Param(e["name"], e["short"], dflt >> 8, lo, hi, e["id"]))
    return tuple(out)


def _entry_pages(meta: dict, params: tuple[Param, ...], mid: str) -> tuple[tuple[int, ...], ...]:
    """the pages registry rows in order: each page's 8 slots (s0 .. s7) as parameter words; every word once"""
    pages = []
    for e in (e for e in meta.get("entry", []) if e.get("registry") == "pages"):
        ks = [k for k in range(8) if f"s{k}" in e]
        pages.append(tuple(int(e[f"s{k}"]) - FIRST_SLOT for k in ks))
    words = [w for pg in pages for w in pg]
    if sorted(words) != list(range(len(params))) or any(len(pg) != 8 for pg in pages[:-1]):
        raise ModuleError(f"{mid}: its pages name words {words}: every parameter once, 8 a page")
    return tuple(pages)


def read_entries(folder: pathlib.Path, meta: dict) -> Module:
    """a module whose knobs are params registry rows and whose machine is `DK_MACHINE(id, .name, .short_name, .render,
    .note_on, .desc)` in module.c (terrain-dn2's em/terreno, built on its own digikit fork of 40 parameters)"""
    mod = meta.get("module", {})
    mid = mod.get("id", folder.name)
    if mod.get("type") != "machine":
        raise ModuleError(f"{mid}: not a machine module (type {mod.get('type')!r})")
    extra = sorted(set(mod.get("requires", ())) - ENTRY_REQUIRES)
    if extra:
        raise ModuleError(f"{mid}: it requires {extra} (digikit services the lampiser does not give)")
    known = {"params", "pages"}
    other = sorted({e.get("registry") for e in meta.get("entry", [])} - known)
    if other:
        raise ModuleError(f"{mid}: entries of registries {other}: the lampiser takes params and pages")
    src = (folder / "src" / "module.c").read_text(encoding="utf-8")
    code = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    ms = _DK_MACHINE.findall(code)
    unknown = sorted({c for c in _CALL.findall(code) if c.startswith("dk_")})
    if len(ms) != 1 or unknown:
        raise ModuleError(f"{mid}: module.c has {len(ms)} DK_MACHINE and calls {unknown}: one DK_MACHINE, no call")
    machine, fields = ms[0][0], dict(_FIELD.findall(ms[0][1]))
    dsp = _dsp_sources(folder, meta, mid)
    asm = "\n".join(p.read_text(encoding="utf-8") for p in dsp)
    sym = stem(asm)
    want = {"render": f"_{sym}_render", "note_on": f"_{sym}_note_on", "desc": f"_{sym}_desc"}
    if any(fields.get(k) != v for k, v in want.items()) or not fields.get("name") or not fields.get("short_name"):
        raise ModuleError(f"{mid}: DK_MACHINE fields {fields}: name, short_name and {want}")
    params = _entry_params(meta, mid)
    pages = _entry_pages(meta, params, mid)
    desc = descriptor(asm, sym)
    if desc["n_params"] != len(params):
        raise ModuleError(f"{mid}: the descriptor says {desc['n_params']} parameters, its params rows are {len(params)}")
    return _checked(Module(mid, machine, fields["name"], fields["short_name"], fields["name"], params, desc, dsp,
                           (), folder, sym, data_words(asm, sym), pages, True), asm)


def _checked(m: Module, asm: str) -> Module:
    """the contract's limits and the helpers it calls (both module styles)"""
    if m.desc["contract"] & ~0xFF:
        raise ModuleError(f"{m.id}: contract flags {m.desc['contract'] & ~0xFF:#x} (stereo, gate): not taken yet")
    if m.desc["stack_bytes"]:
        raise ModuleError(f"{m.id}: it uses {m.desc['stack_bytes']} bytes of data stack: not taken yet")
    externs = tuple(re.findall(r"^\s*\.EXTERN\s+(\w+)\s*;", asm, re.M))
    unknown = [e for e in externs if e not in HELPERS]
    if unknown:
        raise ModuleError(f"{m.id}: it calls {unknown}, which the lampiser does not carry ({sorted(HELPERS)})")
    for e in (m.render, m.note_on):
        if not re.search(rf"^\s*{e}:", asm, re.M):
            raise ModuleError(f"{m.id}: no entry {e}")
    return dataclasses.replace(m, helpers=externs)


def vendored(module_id: str) -> pathlib.Path:
    """the folder of a vendored module, by its id ("fadedlimes/pd", "em/terreno")"""
    for v in VENDORS:
        p = v / "modules" / module_id
        if (p / "module.toml").exists():
            return p
    raise ModuleError(f"no vendored module {module_id!r} (vendor/*/modules)")
