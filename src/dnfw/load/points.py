"""Voice points: one number a user can add up to know a project fits the DSP, whatever is played (2.1.1, the User
2026-12-27: "a recipe for users to be sure what they use will fit, no matter what"; docs/design/ui/ready-page.md).

**1 point** = what one voice may cost if 16 of them must fit: LOAD_AVAIL / 16 (table.json avail / 16, the 15 % margin
inside every price). A project fits when the 16 dearest voices it can sound at once (each track up to its VOICES, DYN
up to 16), plus what runs once for the project, add up to 16 points or less.

Every price here comes from one of two sources and says which:

- **DN2**: a count or a cost measured on the DN2 (voices.csv: a machine that plays n voices at its init sound costs at
  most 16 / n points a voice; fx_costs.json: the inserts measured with 16 FM TONE voices);
- **model**: the DSP model's price the VOICE BUDGET and the READY page already use (table.json).

Where both exist, the higher one is the card's (a safe recipe takes the dearer). The rules round every per-voice extra
up to HALF a point and every once-only price up to the next half point; `check` refuses a table the rounding would
not cover. scripts/gen_voices.py writes the no-glitch page's points card and safe rules from here.
"""

from __future__ import annotations

import dataclasses
import json
import math
import pathlib

from . import voices as V

HERE = pathlib.Path(__file__).resolve().parent
TABLE = HERE / "table.json"
FX = HERE / "fx_costs.json"
TOTAL = V.FULL                  # the points a project has: 16 voices' worth
HALF = 0.5                      # the rules' price of any per-voice extra
DN2, MODEL = "DN2", "model"
# fx_costs.json's names for the insert types whose name differs (dnfw.inserts.design.NAMES -> the page's)
FX_NAME = {"GATER": "GATR"}
SENDS = {"FDN8": "reverb", "XDLY": "delay", "JUNO": "chorus"}   # our send FX, as the card names them
# FILTER 2 SEL's TYPEs as the page names them, in TYPE order (table.json f2[1:])
F2_NAMES = ("MULTI-MODE", "LOWPASS 4", "EQUALIZER", "COMB -", "LEGACY LP/HP", "COMB +", "SVF", "LADR", "OTA", "DIOD",
            "MS20")
VOICES = 16                     # the voices a project sounds at most (the DN2's 16 slots)

# The calibration: each kind of the model's prices, in percent, as the DN2 plays it (the User, 2026-12-27: "build now,
# calibrate before 2.1.1"). ONE place: the points card (here) and the READY page (csrc/meter/ready.c: load.c's prices
# times these, wr_gen.h READY_PCT_*) both read it. 100: the model as it is. "type": a machine priced by its type
# (stock's, the sample machines, RIFT: load.c load_parts kind 1); "machine": one of ours (kind 2); "filter": the
# FLTR page's filter; "insert": the FX insert and the a/b/c swaps; "f2": FILTER 2 a voice; "once": the FDN8 / XDLY FX
# inserts, our sends, FILTER 2 ON.
# (2.2.0, the DN2 run of 2026-12-28, dn2_prices.json; the coordinator's ruling B) Each item with a DN2 price costs the
# higher of the model's x CALIB and the DN2's (dn2_tables: wr_gen.h ready_dn2_*). The User's rule (2026-12-27, ready-page
# .md): READY never says OVER for what the DN2 plays clean, so where a kind's items have DN2 prices CALIB goes down to
# the lowest DN2 / model ratio measured [M], and each measured item reads its DN2 price: "type" 70 (SPALL 0.70, FM TONE
# 0.70; RIFT CONTACT and CHORUS have no worst-knob price yet), "filter" 40 (SVF 0.40), "f2" 43 (SVF 0.44), "insert" 70
# (TAPE 0.71, as a swap 0.70). "machine" 100: our own machines (MD/mnm, the Wishes engines, FM+) were not measured at
# their worst knobs (KNOWN22's kits, then the DN2). "once" 100: FILTER 2 ON was not measured; the FDN8 / XDLY FX
# inserts have DN2 prices over the model's (1.79, 2.56); the sends cost no more than stock's on the DN2 (dn2_prices.json
# sends_note), so the model's price over-counts them (FDN8 0.94 point).
CALIB = {"type": 70, "machine": 100, "filter": 40, "insert": 70, "f2": 43, "once": 100}
DN2_FILE = HERE / "dn2_prices.json"
DN2_TYPES = 48                  # machine types 0..47 can have a DN2 price (stock 0..3, samples 8..13, RIFT 36..47)

# The SHARC runner against the host model, by family (2026-12-29): what the model misses of a voice, in cycles, added
# to that family's model price before the margin (scripts/gen_load_table.py; then CALIB as above). Measured on all 34
# Machinedrum machines at their defaults (scripts/sharc_worst_confirm.py --defaults, the section 7 the build ships): the
# runner is 220 .. 1,048 cycles dearer a voice, most 830 .. 1,050, the same whatever the machine costs (as a ratio
# 1.02 .. 1.35), so it is a constant, not a factor; the dearest of them is added. The Monomachine engines measure within
# 1 % of the model (VO-6: 14,694 against 14,569), RIFT's within 3 % (rift-lamp.md): nothing added.
RUNNER_ADD = {"md": 1_050}


@dataclasses.dataclass(frozen=True)
class Price:
    what: str                   # as the card names it
    per: str                    # "voice" (each voice of the track) or "once" (once for the project)
    lo: float                   # points: the cheapest choice of this kind
    hi: float                   # ... the dearest
    dearest: str                # the dearest choice's name ("" for a single price)
    source: str                 # DN2, model, or "DN2 / model" (each choice the higher of both)
    rule: float                 # what the rules count it as (rounded up)


def _table() -> dict:
    return json.loads(TABLE.read_text())


def point() -> float:
    """one voice point, DSP cycles a block"""
    return _table()["avail"] / TOTAL


def voice_points(published: int) -> float:
    """a voice of a machine that plays PUBLISHED voices at its init sound (16: no star)"""
    return TOTAL / published


def star_counts() -> list[int]:
    """the published counts under 16 of every shown machine (and type inside one), dearest first"""
    ns = {r.published for r in V.rows() if r.published is not None and r.published < V.FULL
          and not r.note.startswith("DOUBT") and r.sound != "none"}
    return sorted(ns)


def cal(kind: str, cycles: float) -> float:
    """a model price of KIND (CALIB), calibrated: what the card and the READY page count"""
    return cycles * CALIB[kind] / 100


def unknown_count() -> int:
    """the voices a machine with no DN2 count is counted to play: the fewest any measured machine plays"""
    return min(star_counts())


def _dn2_doc() -> dict:
    return json.loads(DN2_FILE.read_text())


def _by_index(rows: dict, n: int) -> list[int]:
    out = [0] * n
    for k, r in rows.items():
        if not 0 < int(k) < n or not isinstance(r["cycles"], int) or r["cycles"] <= 0:
            raise ValueError(f"dnfw.load.points: dn2_prices.json row {k} {r}: an index 1..{n - 1}, whole cycles over 0")
        out[int(k)] = r["cycles"]
    return out


def dn2_tables() -> dict[str, list[int]]:
    """the DN2's price of each item, cycles a voice (0: none measured), by the index the firmware holds: "type" a
    machine type (0..DN2_TYPES-1), "filter" the FLTR page's filter (0..15), "f2" FILTER 2's TYPE (0..11), "ins" a voice
    insert's type and "abc" an a/b/c swap's (0..16, fx_costs.json), "bus" an FDN8 / XDLY FX insert's (0..15, once)"""
    doc, names, bus = _dn2_doc(), _ins_names(), _bus_types()
    ty = [0] * DN2_TYPES
    for k, r in doc["type"].items():
        if not 0 <= int(k) < DN2_TYPES or not isinstance(r["cycles"], int) or r["cycles"] <= 0:
            raise ValueError(f"dnfw.load.points: dn2_prices.json type {k}: 0..{DN2_TYPES - 1}, whole cycles over 0")
        ty[int(k)] = r["cycles"]
    ins_rows, abc_rows = _fx_rows("insert"), _fx_rows("abc")

    def by_ins(rows: dict[str, float], want_bus: bool, n: int) -> list[int]:
        return [int(rows.get(FX_NAME.get(names[y], names[y]), 0)) if y and (y in bus) == want_bus else 0
                for y in range(n)]
    return {"type": ty, "filter": _by_index(doc["filter"], 16), "f2": _by_index(doc["f2"], len(F2_NAMES) + 1),
            "ins": by_ins(ins_rows, False, len(names)), "abc": by_ins(abc_rows, False, len(names)),
            "bus": by_ins(ins_rows, True, 16)}


def dn2_lines() -> list[str]:
    """wr_gen.h's DN2 price tables (csrc/meter/ready.c dn2_parts)"""
    t = dn2_tables()
    if max(max(v) for k, v in t.items() if k != "type") > 65535:
        raise ValueError("dnfw.load.points: a DN2 extra over 65,535 cycles: the u16 tables cannot hold it")

    def arr(c: str, name: str, vals: list[int]) -> str:
        return f"static const {c} ready_dn2_{name}[{len(vals)}] = {{{', '.join(map(str, vals))}}};"
    return [f"#define READY_DN2_TYPES {DN2_TYPES}   /* dnfw.load.points.dn2_tables: the DN2's prices (dn2_prices.json) */",
            arr("unsigned int", "type", t["type"])] + [arr("unsigned short", k, t[k]) for k in
                                                       ("filter", "f2", "ins", "abc", "bus")]


def c_lines() -> list[str]:
    """wr_gen.h's READY_* (dnfw.load.c_header): the calibration, the DN2's prices and the counts the READY page needs"""
    bad = {k: v for k, v in CALIB.items() if not (isinstance(v, int) and 1 <= v <= 400)}
    if bad:
        raise ValueError(f"dnfw.load.points: CALIB in whole percent, 1..400: {bad}")
    return [f"#define READY_PCT_{k.upper()} {v}u   /* dnfw.load.points.CALIB */" for k, v in CALIB.items()] + dn2_lines() + [
        f"#define READY_UNKNOWN_N {unknown_count()}   /* a machine with no DN2 count plays as few as the fewest measured */",
        f"#define READY_VOICES {VOICES}",
        f"#define READY_ROOM_POINT {ROOM_POINT}u   /* the lamp room's point, bytes (ROOM_POINT) */",
        f"#define READY_ROOM_BUDGET {ROOM_BUDGET}   /* its budget, points (ROOM_BUDGET: 400 KB, measured) */"]


def _round_up_half(v: float) -> float:
    return math.ceil(v / HALF - 1e-9) * HALF


def _choices(model: dict[str, float], dn2: dict[str, float]) -> tuple[dict[str, float], str]:
    """each choice's price, the higher of the model's and the DN2's; the source as the card says it"""
    out = {n: max(model.get(n, 0.0), dn2.get(n, 0.0)) for n in set(model) | set(dn2)}
    src = DN2 if not model else MODEL if not dn2 else f"{DN2} / {MODEL}"
    return out, src


def _price(what: str, per: str, prices: dict[str, float], source: str) -> Price:
    pts = {n: c / point() for n, c in prices.items() if c > 0}
    hi_name = max(pts, key=lambda n: (pts[n], n))
    lo, hi = min(pts.values()), pts[hi_name]
    rule = HALF if per == "voice" else _round_up_half(hi)
    return Price(what, per, lo, hi, hi_name if len(pts) > 1 else "", source, rule)


def _fx_rows(part: str) -> dict[str, float]:
    doc = json.loads(FX.read_text())
    return {r["name"]: float(r["cycles"]) for r in doc[part]["rows"] if not r.get("stock")}


def _ins_names() -> tuple[str, ...]:
    from ..inserts.design import NAMES
    return NAMES


def _bus_types() -> set[int]:
    from ..inserts import design as ID
    return set(ID.BUS)


def extras() -> list[Price]:
    """what the card adds to a voice or to the project, each with its source"""
    t = _table()
    names, bus = _ins_names(), _bus_types()
    from ..engines.analog2.filters.design import NAMES as A2
    if len(t["f2"]) - 1 != len(F2_NAMES):
        raise ValueError(f"dnfw.load.points: table.json has {len(t['f2']) - 1} FILTER 2 types, F2_NAMES {len(F2_NAMES)}")
    f2 = {n: cal("f2", c) for n, c in zip(F2_NAMES, t["f2"][1:])}
    voice_ins = {FX_NAME.get(names[int(k)], names[int(k)]): cal("insert", c) for k, c in t["ins"].items()
                 if int(k) not in bus}
    bus_ins = {FX_NAME.get(names[int(k)], names[int(k)]): cal("once", c) for k, c in t["bus"].items()}
    dn2_ins, dn2_abc = _fx_rows("insert"), _fx_rows("abc")
    ins, ins_src = _choices(voice_ins, {n: c for n, c in dn2_ins.items() if n in voice_ins})
    abc, abc_src = _choices({n: c for n, c in voice_ins.items() if n in dn2_abc}, dn2_abc)
    busp, bus_src = _choices(bus_ins, {n: c for n, c in dn2_ins.items() if n in bus_ins})
    a2m = {A2[int(k)][0]: cal("filter", c) for k, c in t["filter"].items()}
    d2 = dn2_tables()
    f2, f2_src = _choices(f2, {n: float(d2["f2"][k + 1]) for k, n in enumerate(F2_NAMES) if d2["f2"][k + 1]})
    a2, a2_src = _choices(a2m, {A2[int(k)][0]: float(d2["filter"][int(k)]) for k in t["filter"]
                                if d2["filter"][int(k)]})
    send = {n: cal("once", c) for n, c in t["send"].items()}
    return [
        _price("FILTER 2 on the track (its TYPE)", "voice", f2, f2_src),
        _price("an ANALOG 2 filter on the FLTR page", "voice", a2, a2_src),
        _price("the FX insert (one of ours)", "voice", ins, ins_src),
        _price("each a/b/c slot swapped from stock", "voice", abc, abc_src),
        _price("FILTER 2 ON on any track", "once", {"": cal("once", t["f2_on"])}, MODEL),
    ] + [_price(f"an {n} FX insert", "once", {n: c}, bus_src) for n, c in sorted(busp.items())] + [
        _price(f"the send {SENDS[n]} {n}", "once", {n: c}, MODEL) for n, c in sorted(send.items(), key=lambda kv: -kv[1])
    ]


def check() -> None:
    """the rules' rounding covers every price: a per-voice extra at most HALF a point"""
    over = [(p.what, round(p.hi, 2)) for p in extras() if p.per == "voice" and p.hi > HALF]
    if over:
        raise ValueError(f"dnfw.load.points: per-voice extras over {HALF} a point, the rules would not cover: {over}")


# -- the worst case (the READY page's sum, docs/design/ui/ready-page.md) ----------------------------------------------

@dataclasses.dataclass(frozen=True)
class Track:
    name: str                   # as the example names it
    voice: float                # one voice's points, its extras included
    voices: int                 # its VOICES (DYN: 16)


def worst(tracks: list[Track], once: float) -> float:
    """the 16 dearest voices the project can sound (each track up to its VOICES, dearest first), plus ONCE (in points,
    or in any one unit: the READY step sums cycles)"""
    left, total = VOICES, once
    for tr in sorted(tracks, key=lambda x: -x.voice):
        n = min(tr.voices, left)
        total += n * tr.voice
        left -= n
        if not left:
            break
    return total


def left_out(tracks: list[Track], once: float, room: float = TOTAL) -> int:
    """over ROOM (16 points): at most how many voices the guard may leave out (the cheapest of the 16 go first in this
    count, so it is the most it can be); 0 when it fits"""
    excess = worst(tracks, once) - room
    if excess <= 1e-9:
        return 0
    sounding: list[float] = []
    left = VOICES
    for tr in sorted(tracks, key=lambda x: -x.voice):
        n = min(tr.voices, left)
        sounding += [tr.voice] * n
        left -= n
    k = 0
    for v in sorted(sounding):
        excess -= v
        k += 1
        if excess <= 1e-9:
            break
    return k


# -- the card's machines and examples ------------------------------------------------------------------------------

def machine_rows() -> list[tuple[str, float, str]]:
    """(name, points a voice, source) of the machines the model prices by their type (stock's and the sample machines),
    A-Z: the higher of the model's (calibrated) and the DN2's price (dn2_prices.json), never over what the DN2's count
    allows (1 point: each plays 16); the source the one that set it (DN2 for the count's cap)"""
    t, d = _table(), dn2_tables()["type"]
    names = {r.type: r.name for r in V.machines() if r.wide is None}
    out = []
    for k, c in t["type"].items():
        ty = int(k)
        n = V.by_type().get(ty)
        if not c or ty not in names or n is None:
            continue
        model, dn2 = cal("type", c), d[ty] if ty < DN2_TYPES else 0
        pts, cap = max(model, dn2) / point(), voice_points(n)
        out.append((names[ty], min(pts, cap), DN2 if dn2 > model or cap < pts else MODEL))
    return sorted(out)


def machine_prices() -> list[tuple[str, float]]:
    """(name, points a voice) of machine_rows"""
    return [(n, v) for n, v, _s in machine_rows()]


def machine(name: str) -> float:
    """a machine's points a voice at its init sound, by its name: the card's price when it has one, else its DN2 count"""
    prices = dict(machine_prices())
    if name in prices:
        return prices[name]
    row = next((r for r in V.machines() if r.name == name), None)
    if row is None or row.published is None:
        raise ValueError(f"dnfw.load.points: no machine {name!r} with a DN2 count")
    return voice_points(row.published)


@dataclasses.dataclass(frozen=True)
class Example:
    what: str                   # the project, in words
    tracks: tuple[Track, ...]
    once: float                 # its once-only points
    once_what: str              # ... in words ("" none)


DYN = 16                        # a track at VOICES DYN can take every voice


def examples() -> list[Example]:
    """the card's worked examples (each machine at the card's price)"""
    fm, one, par = machine("FM TONE"), machine("ONESHOT"), machine("FM+ PAR")
    fdn8 = next(p.hi for p in extras() if p.what == "the send reverb FDN8")
    return [
        Example("16 tracks of FM TONE, VOICES DYN, nothing of ours", (Track("FM TONE", fm, DYN),), 0.0, ""),
        Example("T1 FM+ PAR at VOICES 4, T2..T16 ONESHOT at DYN, the reverb FDN8",
                (Track("FM+ PAR", par, 4), Track("ONESHOT", one, DYN)), fdn8, "FDN8"),
        Example("the same, T1 at VOICES DYN", (Track("FM+ PAR", par, DYN), Track("ONESHOT", one, DYN)), fdn8, "FDN8"),
    ]


def shown(v: float) -> str:
    """a sum as the READY page shows it: one decimal, rounded up (never READY by rounding)"""
    return f"{math.ceil(v * 10 - 1e-9) / 10:.1f}"


# -- the lamp room (2.2.0, LIMIT22; the User 2026-12-28: "400 KB, measured") -------------------------------------------
# The DSP genies a project wants at once must fit the lamp slots (dnfw.waverider.lou LAMP_SLOTS, 31) and the L2 pool. A
# unit's ROOM: its code span and its L2 areas with no DDR fallback, an F_SHARED key's area once (its largest); an L2 area
# with a fallback (RIFT's) goes to DDR when L2 is full and is not counted. Measured on the real planner (csrc/sampler/
# lou.c on the host, the library and pool of main 79aac0a7): no project below 417,056 B of room was refused in about
# 23,000 runs (power-on, built item by item, switched), the heaviest a project can be is ~460 KB. ROOM_BUDGET points of
# ROOM_POINT bytes is the budget READY shows (csrc/meter/ready.c, wr_gen.h READY_ROOM_*): "LAMPS n/31 ROOM p/100".
ROOM_POINT = 4096
ROOM_BUDGET = 100                       # 400 KB

# lamps.c's area word for a unit's area j (dnfw.waverider.lou area_word): its words, its fallback bit, its kind
_AW_WORDS_MASK, _AW_FALLBACK, _AW_KIND_SHIFT, _A_L2, _SPAN_ALIGN = 0x7FFFFF, 1 << 27, 28, 1, 32


# 2.2.0 units not in the library yet, bytes of room (code span + L2 areas with no fallback): PLANNED SIZES, not measured.
# VOYCE (VOYCE22, the voyce lamp's unit as voyce_genie_check builds it, selas with tools/selache's patches): its DSP code,
# 7,242 instructions in 43,412 B; its L2 area (the shots, 1,280 B) has F_FALLBACK, so it is not counted (dnfw.voyce.genie:
# L1 and L2 fall back, the tables and sound are DDR). WAVERIDER (WAVERIDER22, the waverid lamp's unit as
# waverider_genie_check builds it): its DSP code, 650 instructions in 3,856 B (964 words); its L2 area (the voices,
# 16 x 128 B) has F_FALLBACK, so it is not counted (its nine tables are its const area, in the library store). THRU
# (THRU22, the thru lamp's unit as thru_genie_check builds it, the same selas): its DSP code, 737 instructions in
# 4,420 B (with CUST's 22 taps); its L2 area (592 B) has F_FALLBACK, not counted; its L1 area is srcsel's shared block
# (256 B, falls back); its GAIN table is a const area (DDR). Each is dropped from here once its lamp is in the library
# (CMP3 was, with the wish-fx lamp's unit: its span 8,160 B, no L2 area)
PLANNED_ROOM: dict[str, int | None] = {"VOYCE": -(-43412 // 32) * 32, "WAVERIDER": -(-3856 // 32) * 32,
                                       "THRU": -(-4420 // 32) * 32}


def room_bytes(units) -> int:
    """UNITS: (code words, its area words, their F_SHARED keys) for each unit wanted, as lamps.c holds them
    (smp_lamps_ucode, smp_lamps_uarea, smp_lamps_ukey) -> the room in bytes, as ready.c room_poll sums it"""
    total, shared = 0, {}
    for code, words, keys in units:
        total += -(-4 * code // _SPAN_ALIGN) * _SPAN_ALIGN
        for w, key in zip(words, keys):
            if w >> _AW_KIND_SHIFT != _A_L2 or w & _AW_FALLBACK:
                continue
            a = (w & _AW_WORDS_MASK) << 2
            if key:
                shared[key] = max(shared.get(key, 0), a)
            else:
                total += a
    return total + sum(shared.values())


def room_points(nbytes: int) -> int:
    """the room in points, rounded up"""
    return -(-nbytes // ROOM_POINT)


def room_line(n: int, nbytes: int, slots: int = 31) -> str:
    """READY's lamp line: N units wanted of SLOTS, their room; "!" past either"""
    p = room_points(nbytes)
    return f"LAMPS {n}/{slots} ROOM {p}/{ROOM_BUDGET}" + ("!" if n > slots or p > ROOM_BUDGET else "")


def library_units(names) -> list[tuple[int, tuple[int, ...], tuple[int, ...]]]:
    """the units NAMES of this build's library (dnfw.waverider.loader), as lamps.c holds them (for room_bytes)"""
    from ..waverider import loader as LD, lou
    out = []
    for n in names:
        k = LD.unit_index(n)
        areas = LD.unit_areas(k)[0]
        out.append((LD.unit_record(k)[3], tuple(lou.area_word(a) for a in areas), tuple(a.key for a in areas)))
    return out


def genie_points() -> list[tuple[str, int]]:
    """every genie of this build's library and its room points (a genie of several units whole), dearest first: the
    lamp room's card"""
    from ..waverider import loader as LD, lou
    names = LD.all_units()
    by_id: dict[int, list[str]] = {}
    for k, n in enumerate(names):
        by_id.setdefault(LD.genie_id(k) & lou.ID_MASK, []).append(n)
    rows = [("/".join(us), room_points(room_bytes(library_units(us)))) for us in by_id.values()]
    return sorted(rows, key=lambda r: (-r[1], r[0]))
