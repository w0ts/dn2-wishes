"""Write the voice lists from the ONE table of DN2 counts (src/dnfw/load/voices.csv; dnfw.load.voices).

    python scripts/gen_voices.py [--check]              the no-glitch page (site/glitches.md) and the Wishes app's machine
                                                        stars (app/design/machine_voices.json)
    python scripts/gen_voices.py --docs DIR [--check]   the release notes' lists in DIR (releases/v2.1.0.md, FIRMWARE.md)

On the page, the text between the markers <!-- voices:NAME --> and <!-- /voices:NAME --> is this script's, raw HTML
tables (site/wishes.css's .vt): the machines and models that do not play 16 ("machines"), what each FILTER 2 TYPE adds
("filter2", table.json), the inserts ("inserts") and the send FX ("send"), every FX number from
src/dnfw/load/fx_costs.json (each row with its source and date). In the release notes, the lines that start with the
labels below, and the 2.1 column of FIRMWARE.md's "2.0 against 2.1" table (TABLE21). --check writes nothing: exit 1 when a file is not
what the table gives. The app's file holds MACHINE SEL's star bytes (dnfw.load.voices.star_byte: 0 no star, n the
star and "MAX n"; a wide machine by its word, a word not in it gets the star with no count), so its picker stars what
the DN2 stars (app/crates/obclient/src/machines.rs), and the FILTER 2 TYPEs FILTER 2 SEL stars (the table's 0.F2
row). MACHINE SEL's "MAX n", the overviews' steady star and the lamp split read the table at build time
(dnfw.waverider.msel, dnfw.load.ovstar, tools/dn2lamps.py): nothing to write for them here.
"""

from __future__ import annotations

import argparse
import html
import importlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]

from dnfw.load import voices as V                       # noqa: E402

P = importlib.import_module("dnfw.load.points")       # the points card and the safe rules (after the path is set)
PAGE = ROOT / "site" / "glitches.md"
APP = ROOT / "app" / "design" / "machine_voices.json"
# place rows the page leaves out: FILTER 2 and the inserts have their own lines there (they stay in FIRMWARE's table)
PAGE_SKIP = ("0.F2", "51.FDN8")
DOUBT = "DOUBT"                                         # a row whose note starts so is never published
# FIRMWARE.md's "2.0 against 2.1" rows -> the table's rows (a RIFT machine: its TYPE.BENCH row first when there is one,
# the kit's own sound the 2.0 column was measured with)
TABLE21 = {
    "Elektron's FM TONE, FM DRUM, WAVETONE, SWARMER": ("0", "2", "1", "3"),
    "FM TONE + FILTER 2 (every type)": ("0.F2",),
    "ONESHOT, WERP, STRETCH, REPITCH, SLICE, GRID (mono)": ("8", "9", "10", "11", "13", "12"),
    "ONESHOT, WERP, STRETCH, REPITCH, SLICE, GRID (stereo)": ("8", "9", "10", "11", "13", "12"),
    "TB-303": ("54",), "DRONE": ("52",), "ANALOG + FDN8": ("51.FDN8",),
    "SOPHIE FUSE": ("53.FUSE",), "SOPHIE STAK": ("53.STAK",), "SOPHIE SPLT": ("53.SPLT",), "SOPHIE SHRD": ("53.SHRD",),
    "SOPHIE PIPE": ("53.PIPE",), "SOPHIE BOOM": ("53.BOOM",), "SOPHIE KICK": ("53",),
    "PLAITS ADD": ("55.ADD",), "PLAITS MDAL": ("55.MDAL",), "PLAITS SD": ("55.SD",),
    "FM+ STAT": ("18",), "FM+ PAR": ("19",), "FM+ DYN": ("20",),
    "DRUM CRSH": ("56.CRSH",), "DRUM CLHH, OPHH, RIDE": ("56.CLHH", "56.OPHH", "56.RIDE"), "VO-6": ("6.VO-6",),
    "MACHINEDRUM TRX-BD": ("5",), "MACHINEDRUM TRX-S2": ("5.TRX-S2",), "MACHINEDRUM EFM-SD": ("5.EFM-SD",),
    "MACHINEDRUM EFM-CB": ("5.EFM-CB",),
    "FASCIA (defaults)": ("36",), "ORGAN": ("37",), "SILT": ("38",), "LIGATURE": ("39",), "CONTOUR": ("41",),
    "SPALL": ("42",), "CONTACT": ("43",), "CHORUS": ("44",), "STRATA": ("47",),
    "JUNCTION KICK": ("40",), "JUNCTION TOM": ("40.TOM",), "JUNCTION HAT": ("40.HAT",), "JUNCTION SNARE": ("40.SNARE",),
    "JUNCTION CLAP": ("40.CLAP",), "JUNCTION CYMBAL": ("40.CYMBAL",),
}
RIFT_PANEL = ("36", "37", "38", "39", "40", "41", "42", "43", "44", "47")
BENCH = "BENCH"                                         # TYPE.BENCH: a RIFT machine at the bench kit's own sound
SWINGS = "swings"                                       # a note with it: two runs differed, the lower kept
TBD = "TBD"


def _rows() -> dict[str, V.Row]:
    return {r.id: r for r in V.rows()}


def _shown(r: V.Row) -> bool:
    return not r.note.startswith(DOUBT) and r.sound != "none"


def page_name(r: V.Row) -> str:
    """a machine as the page names it: a wide machine with its lamp (its lampise module's)"""
    if not r.wide:
        return r.name
    from dnfw.lampise import pack as P
    lamp = next(k for k, (mods, _o, _f) in P.LAMPS.items() if r.wide in mods)
    return "TERRAIN" if lamp == "terrain" else f"{lamp}'s {r.name}"


def _join(names: list[str]) -> str:
    return ", ".join(names)


# the no-glitch page: the blocks between <!-- voices:NAME --> and <!-- /voices:NAME --> (raw HTML: no blank line) ---------

def _and(names: list[str]) -> str:
    """A; A and B; A, B and C"""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def band(n: int | None) -> str:
    """the colour of a count: 16, 12-14, 8-10, fewer than 8 (vq: not measured)"""
    if n is None:
        return "vq"
    return "v16" if n >= 16 else "v12" if n >= 12 else "v8" if n >= 8 else "v0"


INIT = re.compile(r"init (?:model|type|drum) ([A-Z0-9-]+)")     # a machine's note: the model its count is measured at


def _places_of(r: V.Row) -> list[tuple[str, int | None, bool]]:
    """(name inside the machine, published count, swings) of machine r's place rows the page shows: no bench-kit row
    (one example sound, not a model), none in PAGE_SKIP, none in doubt"""
    out = []
    for q in V.places():
        if q.id.split(".")[0] != r.id or q.id in PAGE_SKIP or not _shown(q) or q.id.endswith("." + BENCH):
            continue
        what = q.name[len(r.name) + 1:] if q.name.startswith(r.name + " ") else q.name
        out.append((what, q.published, SWINGS in q.note))
    return out


def machine_lines(r: V.Row) -> tuple[int | None, list[tuple[str, int | None, str]]]:
    """(the machine line's count, None for none; the lines under it: names, count, the count as shown): only what does
    not play 16. A machine under 16 with lines under it: its init model joins its count's line."""
    places = _places_of(r)
    groups: dict[tuple[int | None, bool], list[str]] = {}
    for what, n, sw in places:
        if n is None or n < V.FULL:
            groups.setdefault((n, sw), []).append(what)
    n = r.published
    if groups:
        if n is not None and n < V.FULL and r.sound == "init":   # (a fewest-of-all count is its places' own)
            init = INIT.search(r.note)
            if not init:
                raise SystemExit(f"gen_voices: {r.name} plays {n} with models under it: its note needs 'init model X'")
            if init.group(1) not in {w for w, _n, _s in places}:
                groups.setdefault((n, False), []).append(init.group(1))
        n = None
    lines = []
    for pn, sw in sorted(groups, key=lambda k: -(k[0] or 0)):
        shown = ("?" if pn is None else str(pn)) + (" ~" if sw else "")
        lines.append((_join(sorted(groups[(pn, sw)])), pn, shown))
    return n, lines


def machines_block() -> str:
    """the machines and models that do not play 16, by lamp, A-Z within a lamp; the star when MACHINE SEL shows it"""
    groups: dict[str, list[tuple[V.Row, int | None, list]]] = {}
    for r in V.machines():
        if not _shown(r):
            continue
        n, lines = machine_lines(r)
        if lines or (n is not None and n < V.FULL):
            groups.setdefault(r.lamp, []).append((r, n, lines))
    out = ["<p>Every machine and model not listed plays 16 voices.</p>",
           '<div class="wrapt"><table class="vt"><thead><tr><th>Group</th><th>Machine / type</th><th>Voices</th>'
           "</tr></thead><tbody>"]
    for g, items in groups.items():
        items.sort(key=lambda x: page_name(x[0]).upper())
        span = sum(1 + len(lines) for _r, _n, lines in items)
        for k, (r, n, lines) in enumerate(items):
            grp = f'<td class="grp" rowspan="{span}">{html.escape(g)}</td>' if k == 0 else ""
            star = '<span class="star">*</span>' if r.published is not None and r.published < V.FULL else ""
            c = "vh" if n is None else band(n)
            out.append(f'<tr class="m">{grp}<td class="{c}">{html.escape(page_name(r))}{star}</td>'
                       f'<td class="n {c}">{"" if n is None else n}</td></tr>')
            out += [f'<tr class="t"><td class="{band(pn)}"><span class="ind">{html.escape(what)}</span></td>'
                    f'<td class="n {band(pn)}">{shown}</td></tr>' for what, pn, shown in lines]
    out.append("</tbody></table></div>")
    if any(sw for r in V.machines() if _shown(r) for _w, _n, sw in _places_of(r)):
        out.append("<p>~: two runs gave different counts; the lower one is shown.</p>")
    return "\n".join(out)


TABLE = ROOT / "src" / "dnfw" / "load" / "table.json"
F2_NAMES = P.F2_NAMES                                  # FILTER 2 SEL's TYPEs as the page names them (dnfw.load.points)


def voice_cycles() -> float:
    """one voice's share of the DSP, cycles a block: the voices' room (table.json avail) over 16"""
    return json.loads(TABLE.read_text())["avail"] / V.FULL


def filter2_block() -> str:
    """what each FILTER 2 TYPE adds to a voice, in % of a voice's share (table.json f2: the DSP model)"""
    f2 = json.loads(TABLE.read_text())["f2"][1:]
    if len(f2) != len(F2_NAMES):
        raise SystemExit(f"gen_voices: table.json has {len(f2)} FILTER 2 types, the page names {len(F2_NAMES)}")
    out = ['<div class="wrapt"><table class="vt"><thead><tr><th>FILTER 2 type</th><th>Adds to each voice</th></tr>'
           "</thead><tbody>"]
    for name, price in zip(F2_NAMES, f2):
        pct = round(100 * price / voice_cycles())
        c = "v16" if pct < 30 else "v12" if pct < 35 else "v8"
        out.append(f'<tr><td class="{c}">{html.escape(name)}</td><td class="n f2 {c}">+{pct} % of a voice</td></tr>')
    out.append("</tbody></table></div>")
    return "\n".join(out)


FX = ROOT / "src" / "dnfw" / "load" / "fx_costs.json"    # every FX number of the page, each with its source and date
RUNS = ("voice", "track")


def fx_costs() -> dict:
    """fx_costs.json, checked: every row named, with its source and date; a cost or a saving above 0"""
    doc = json.loads(FX.read_text())
    for part, key in (("insert", "cycles"), ("abc", "cycles"), ("send", "saving_pct")):
        for row in doc[part]["rows"]:
            missing = [k for k in ("name", key, "source", "date") if not row.get(k)]
            if missing or not row[key] > 0:
                raise SystemExit(f"gen_voices: fx_costs.json {part} row {row.get('name')!r}: {missing or key} wrong")
            if key == "cycles" and row.get("runs") not in RUNS:
                raise SystemExit(f"gen_voices: fx_costs.json {part} row {row['name']!r}: runs is not one of {RUNS}")
    return doc


def _pct(cycles: float, frame: int) -> str:
    """a share of the whole DSP: two decimals under 1 %"""
    v = 100 * cycles / frame
    return f"{v:.2f} %" if v < 1 else f"{v:.1f} %"


def _as_voices(v: float) -> str:
    n = f"{v:.1f}".removesuffix(".0")
    return f"as much as {n} {'voice' if n == '1' else 'voices'}"


def inserts_block() -> str:
    """the FX insert's costs on a track playing 16 voices, then the a/b/c inserts' share of the whole DSP"""
    doc = fx_costs()
    ins, abc, frame = doc["insert"], doc["abc"], doc["frame"]
    bus = [r["name"] for r in ins["rows"] if r["runs"] == "track"]
    out = [f"<p><b>The FX insert</b> and the <b>a/b/c inserts</b> (FX page 1's three stock slots, when one of ours "
           f"replaces BR, OVER or SRR) run the same code. Most run once on every voice, so their cost grows with the "
           f"voices; {_and(bus)} run once for the whole track. On the DN2, 16 FM TONE voices play with the dearest ones "
           f"(SUB, CHOR, TAPE, every knob at 127). The table: what each costs at its heaviest setting on a track playing "
           f"16 voices, {ins['basis']}.</p>",
           '<div class="wrapt"><table class="vt"><thead><tr><th>Insert</th><th>On a track playing 16 voices</th></tr>'
           "</thead><tbody>"]
    for r in sorted(ins["rows"], key=lambda r: r["name"]):
        if r["runs"] == "track":
            v, c = r["cycles"] / voice_cycles(), "v16"                       # once for the whole track
        else:
            v = V.FULL * r["cycles"] / voice_cycles()                          # once on every voice
            c = "v16" if v < 4.8 else "v12" if v < 5.6 else "v8"
        out.append(f'<tr><td class="{c}">{html.escape(r["name"])}</td><td class="n f2 {c}" style="width:auto">'
                   f"{_as_voices(v)}</td></tr>")
    out.append("</tbody></table></div>")
    if any(r["runs"] != "voice" or r["cycles"] * 100 >= 1.5 * frame for r in abc["rows"]):
        raise SystemExit("gen_voices: fx_costs.json abc: the page says one voice costs about 1 % of the DSP or less "
                         "(under 1.5 %)")
    out += [f"<p>In an a/b/c slot, the share of the whole DSP each one takes. One voice costs about 1 % of the DSP or "
            f"less, so it only adds up on a track playing many voices. Ours cost {abc['times_stock']} times stock's BR, "
            f"and stock's stage keeps running underneath ({abc['basis']}):</p>",
            '<div class="wrapt"><table class="vt"><thead><tr><th>a/b/c insert</th><th>One voice</th>'
            "<th>A track playing 16 voices</th></tr></thead><tbody>"]
    stock = [r for r in abc["rows"] if r.get("stock")]
    ours = sorted((r for r in abc["rows"] if not r.get("stock")), key=lambda r: r["name"])
    for r in stock + ours:
        c = "v16" if r.get("stock") else "v12" if V.FULL * r["cycles"] < 0.09 * frame else "v8"
        name = ("stock " if r.get("stock") else "") + r["name"]
        out.append(f'<tr><td class="{c}">{html.escape(name)}</td><td class="n f2 {c}">{_pct(r["cycles"], frame)}</td>'
                   f'<td class="n f2 {c}">{_pct(V.FULL * r["cycles"], frame)}</td></tr>')
    out.append("</tbody></table></div>")
    return "\n".join(out)


def send_block() -> str:
    """our send FX against stock's: each one's worst-case saving"""
    send = fx_costs()["send"]
    rows = send["rows"]
    stop = [r["name"] for r in rows if r.get("stops_unfed")]
    run = [r["name"] for r in rows if not r.get("stops_unfed")]
    runs = f"; {_and(run)} {'runs' if len(run) == 1 else 'run'} all the time, like stock's" if run else ""
    out = [f"<p>Stock's sends run all the time, fed or not. {_and(stop)} stop when nothing feeds them{runs}; all of ours "
           f"cost less than stock's even when fed. {send['basis']}</p>",
           '<div class="wrapt"><table class="vt"><thead><tr><th>Send</th><th>Ours</th>'
           "<th>Against stock, on the DN2</th></tr></thead><tbody>"]
    for k, r in enumerate(rows):
        less = f"{r['saving_pct']:g} % of the DSP less" if k == 0 else f"{r['saving_pct']:g} % less"
        out.append(f'<tr><td class="grp">{html.escape(r["send"])}</td><td class="v16">{html.escape(r["name"])}</td>'
                   f'<td class="v16">less ({less})</td></tr>')
    out.append("</tbody></table></div>")
    return "\n".join(out)


# the points card and the safe rules (dnfw.load.points; docs/design/ui/ready-page.md) ----------------------------------

def _pts(v: float) -> str:
    """points as the card shows them: two decimals under 1, one from 1"""
    return f"{v:.2f}" if v < 1 else f"{v:.1f}".removesuffix(".0")


def _half(v: float) -> str:
    """a rule's price in words: half, 1, 1.5 ..."""
    return "half a point" if v == P.HALF else f"{v:g} {'point' if v == 1 else 'points'}"


def _once(what: str) -> float:
    return next(p.rule for p in P.extras() if p.what == what)


def rules_block() -> str:
    """the three safe rules, their numbers from the card's"""
    P.check()
    stars = P.star_counts()
    eg = 8 if 8 in stars else stars[-1]
    send = {n: _once(f"the send {P.SENDS[n]} {n}") for n in P.SENDS}
    bus = max(p.rule for p in P.extras() if p.what.endswith("FX insert"))
    f2 = _once("FILTER 2 ON on any track")
    sends = _and([f"our {P.SENDS[n]} {n} {_half(v)}" for n, v in sorted(send.items(), key=lambda kv: -kv[1])])
    return "\n".join([
        "<ol>",
        "<li><b>Nothing to count:</b> machines without a star, FILTER 2 OFF, no FX insert and no a/b/c swap of ours, "
        "stock's send FX. Then every note plays, whatever you play.</li>",
        f"<li><b>Count the points.</b> A voice is 1 point on a machine without a star (some cost less: the card below), "
        f"16 / MAX on a starred machine (MAX {eg}: {_pts(P.voice_points(eg))} points). Each extra on a track adds "
        f"{_half(P.HALF)} to every voice of that track: FILTER 2 ON, an ANALOG 2 filter, the FX insert of ours, each a/b/c "
        f"slot swapped. Once for the project: FILTER 2 ON on any track {_half(f2)}, an FDN8 or XDLY FX insert "
        f"{_half(bus)} each, {sends}.</li>",
        "<li><b>Add up the 16 dearest voices</b> the project can play at once: each track up to its VOICES (DYN: up to "
        "16), the dearest first, then the once-only points. 16 or less: it fits, whatever you play. Over: give the "
        "dearest tracks fewer VOICES, or drop an extra. The system meter's READY page ([TEMPO] tapped twice, then RIGHT) "
        "does this sum for you and names the changes that gain the most.</li>",
        "</ol>"])


def points_block() -> str:
    """the points card: a voice's points, the extras with their sources, the worked examples"""
    pt = P.point()
    out = [f"<p>1 point is one voice's share of the DSP when 16 must fit ({pt:,.0f} DSP cycles a block). "
           "<b>DN2</b>: measured on the DN2 (a machine that plays n voices costs at most 16 / n points); <b>model</b>: the "
           "DSP model's price, which the VOICE BUDGET uses; where both exist, the higher one.</p>",
           '<div class="wrapt"><table class="vt"><thead><tr><th>A voice</th><th>Points</th><th>From</th></tr></thead>'
           "<tbody>",
           f'<tr><td class="v16">a machine without a star</td><td class="n v16">1 at most</td><td>{P.DN2}</td></tr>']
    out += [f'<tr><td class="{band(n)}">a starred machine, MAX {n}</td><td class="n {band(n)}">'
            f"{_pts(P.voice_points(n))}</td><td>{P.DN2}</td></tr>" for n in reversed(P.star_counts())]
    out += [f'<tr><td class="v16"><span class="ind">{html.escape(name)}</span></td><td class="n v16">{_pts(v)}</td>'
            f"<td>{src}</td></tr>" for name, v, src in P.machine_rows()]
    out += ["</tbody></table></div>",
            '<div class="wrapt"><table class="vt"><thead><tr><th>Extra</th><th>Points</th><th>Counts as</th>'
            "<th>From</th></tr></thead><tbody>"]
    for p in P.extras():
        pts = _pts(p.hi) if not p.dearest else f"{_pts(p.lo)} to {_pts(p.hi)} ({html.escape(p.dearest)})"
        per = "each voice" if p.per == "voice" else "once"
        out.append(f'<tr><td>{html.escape(p.what)}</td><td class="n f2" style="width:auto">{pts}, {per}</td>'
                   f'<td class="n f2">{p.rule:g}</td><td>{html.escape(p.source)}</td></tr>')
    out += ["</tbody></table></div>",
            '<div class="wrapt"><table class="vt"><thead><tr><th>Example</th><th>The 16 dearest voices</th>'
            "<th>READY page</th></tr></thead><tbody>"]
    for e in P.examples():
        parts, left = [], P.TOTAL
        for tr in sorted(e.tracks, key=lambda x: -x.voice):
            n = min(tr.voices, left)
            if n:
                parts.append(f"{n} x {_pts(tr.voice)} ({html.escape(tr.name)})")
            left -= n
        if e.once_what:
            parts.append(f"{_pts(e.once)} ({html.escape(e.once_what)})")
        w, k = P.worst(list(e.tracks), e.once), P.left_out(list(e.tracks), e.once)
        verdict = f"READY {P.shown(w)} / 16" if not k else f"OVER {P.shown(w)} / 16: up to {k} voices left out"
        c = "v16" if not k else "v0"
        out.append(f"<tr><td>{html.escape(e.what)}</td><td>{' + '.join(parts)}</td>"
                   f'<td class="{c}">{verdict}</td></tr>')
    out += ["</tbody></table></div>",
            "<p>Each count is the fewest voices the DN2 played at any sound measured: the machine's first sound, the "
            "bench kit's, the worst-settings kits'. The worst settings of every machine are still being searched, so a "
            "few counts may drop in a later update.</p>"]
    return "\n".join(out)


def put_block(text: str, name: str, body: str) -> str:
    a, b = f"<!-- voices:{name} -->", f"<!-- /voices:{name} -->"
    pat = re.compile(re.escape(a) + r"\n(?:.*?\n)?" + re.escape(b), re.S)
    if not pat.search(text):
        raise SystemExit(f"gen_voices: the markers {a} .. {b} are not in the file")
    return pat.sub(lambda _m: f"{a}\n{body}\n{b}", text, count=1)


BLOCKS = {"rules": rules_block, "points": points_block, "machines": machines_block, "filter2": filter2_block,
          "inserts": inserts_block, "send": send_block}


def page(text: str) -> str:
    for name, fn in BLOCKS.items():
        text = put_block(text, name, fn())
    return text


def app_stars(_old: str = "") -> str:
    """the Wishes app's copy of MACHINE SEL's star bytes: the starred machine types, every lampised wide machine's word
    (0: known, no star) and the FILTER 2 TYPEs FILTER 2 SEL stars"""
    from dnfw.waverider.msel import F2_TYPES
    doc = {"source": "scripts/gen_voices.py from src/dnfw/load/voices.csv (dnfw.load.voices.star_byte); do not edit",
           "full": V.FULL, "unknown": V.UNKNOWN,
           "machines": {str(t): b for t, n in sorted(V.by_type().items()) if (b := V.star_byte(n))},
           "filter2": sorted(V.f2_stars(range(F2_TYPES))),
           "wide": {str(w): V.star_byte(n, wide=True) for w, n in sorted(V.wide_words().items())}}
    return json.dumps(doc, indent=1) + "\n"


# the release notes ---------------------------------------------------------------------------------------------------

def sixteen() -> list[str]:
    return [page_name(r) for r in V.machines() if _shown(r) and r.published == V.FULL]


def with_star() -> list[str]:
    return [f"{page_name(r)} {r.published}" for r in V.machines()
            if _shown(r) and r.published is not None and r.published < V.FULL]


def split_text(escape: bool) -> dict[str, str]:
    """lamp family name ("RIFT", "RIFT*", "FM+", "FM+*") -> its machines, the second and third lamp of a group named"""
    import dn2lamps as T
    out: dict[str, list[str]] = {}
    for lid, (name, _fam, units) in T.split_lamps().items():
        base = name.rsplit(" ", 1)[0] if name[-1].isdigit() else name
        names = [u.replace("FM+", "FM+ ") if u.startswith("FM+") else u for u in units]
        part = _join(names) if base == name else f"{name}: {_join(names)}"
        out.setdefault(base, []).append(part)
    star = "\\*" if escape else "*"
    return {k.replace("*", star): "; ".join(v) for k, v in out.items()}


def _label_line(text: str, label: str, value: str) -> str:
    pat = re.compile(r"^(" + re.escape(label) + r") .*$", re.M)
    if not pat.search(text):
        raise SystemExit(f"gen_voices: no line starts with {label!r}")
    return pat.sub(lambda m: f"{m.group(1)} {value}", text, count=1)


def _families(escape: bool, short: bool) -> str:
    """the split lamps' machines: FIRMWARE.md's short form or the release notes' sentence"""
    s = split_text(escape)
    st = "\\*" if escape else "*"
    # a lamp with no machines is not packed (FM+: every FM+ machine has the star), so it is not named
    keys = [k for fam in ("RIFT", "FM+") for k in (fam, fam + st) if s.get(k)]
    if short:
        return " ".join(f"**{k}:** {s[k]}." for k in keys)
    return "; ".join(f"{k} (machines: {s[k]})" for k in keys)


def release_notes(text: str) -> str:
    text = _label_line(text, "- **machines that play 16 voices:**", _join(sixteen()))
    # the release notes no longer name the split lamps (the User, 2026-12-27); FIRMWARE.md still does
    return _label_line(text, "- **machines with the star (fewer than 16):**", _join(with_star()))


def _cell(ids: tuple[str, ...]) -> str:
    rows = _rows()
    vals = []
    for i in ids:
        r = rows.get(f"{i}.{BENCH}") if i in RIFT_PANEL and f"{i}.{BENCH}" in rows else rows.get(i)
        if r is None or r.measured is None or r.note.startswith(DOUBT):
            return TBD
        vals.append(r.measured)
    lo, hi = min(vals), max(vals)
    return str(lo) if lo == hi else f"{lo}-{hi}"


def firmware(text: str) -> str:
    text = _label_line(text, "- **Machines that play 16 voices:**", _join(sixteen()))
    text = _label_line(text, "- **Machines with the star (fewer than 16):**", _join(with_star()))
    text = re.sub(r"^- \*\*RIFT:\*\* .*$", lambda _m: "- " + _families(True, True), text, count=1, flags=re.M)
    for label, ids in TABLE21.items():
        pat = re.compile(r"^(\| " + re.escape(label) + r" \| [^|]* \| )[^|]*( \|)$", re.M)
        if not pat.search(text):
            raise SystemExit(f"gen_voices: FIRMWARE.md has no table row {label!r}")
        text = pat.sub(lambda m, v=_cell(ids): f"{m.group(1)}{v}{m.group(2)}", text, count=1)
    return text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--docs", type=pathlib.Path, help="a tree whose releases/v2.1.0.md and FIRMWARE.md get the lists")
    ap.add_argument("--check", action="store_true", help="write nothing; exit 1 when a file is not what the table gives")
    a = ap.parse_args()
    jobs = ([(a.docs / "releases" / "v2.1.0.md", release_notes), (a.docs / "FIRMWARE.md", firmware)] if a.docs
            else [(PAGE, page), (APP, app_stars)])
    stale = []
    for path, fn in jobs:
        old = path.read_text() if path.exists() else ""
        new = fn(old)
        if new != old:
            stale.append(path)
            if not a.check:
                path.write_text(new)
    for p in stale:
        print(f"{'stale' if a.check else 'wrote'}: {p}")
    return 1 if a.check and stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
