"""The voices each machine plays on the DN2, ONE table (2.1, the User 2026-12-26; src/dnfw/load/voices.csv): its reader
(dnfw.load.voices), what MACHINE SEL ("MAX n" and the star), the overviews' steady star and the lamp split read from it,
and the lists scripts/gen_voices.py writes."""
import importlib.util
import pathlib
import re

import pytest

from dnfw.load import ovstar as OS
from dnfw.load import voices as V
from dnfw.waverider import msel as M

ROOT = pathlib.Path(__file__).resolve().parents[1]
MLAMP = (ROOT / "csrc/msel/mlamp.c").read_text()
MGENIE = (ROOT / "csrc/msel/mgenie.c").read_text()


def _gen():
    spec = importlib.util.spec_from_file_location("gen_voices", ROOT / "scripts" / "gen_voices.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("n, shown", [(16, 16), (15, 14), (14, 14), (13, 12), (11, 10), (9, 8), (8, 8), (7, 7),
                                      (3, 3), (1, 1)])
def test_counts_are_published_rounded_down_from_8_up(n, shown):
    assert V.publish(n) == shown


@pytest.mark.parametrize("n", [0, 17, -1])
def test_a_count_out_of_range_is_refused(n):
    with pytest.raises(ValueError):
        V.publish(n)


def test_every_machine_machine_sel_lists_has_its_row_under_its_name():
    listed = M.listed_machines()
    V.check(listed)
    assert {r.type for r in V.machines() if r.wide is None} == set(listed)
    from dnfw.lampise import pack as P
    assert {r.wide for r in V.machines() if r.wide} == {m for mods, _o, _f in P.LAMPS.values() for m in mods}


def test_the_check_refuses_an_open_row_once_closed_and_a_missing_type():
    listed = M.listed_machines()
    assert not V.OPEN_ALLOWED and all(r.measured is not None for r in V.rows())   # every count in (main, 2026-12-26)
    with pytest.raises(ValueError, match="no row for types"):
        V.check({**listed, 63: "NEW"})


def test_rows_are_well_formed():
    for r in V.rows():
        assert r.measured is None or (r.sound in V.SOUNDS and r.date)
        assert r.sound != "none" or r.measured == V.FULL           # MIDI: no DSP voice, 16, never a MAX
    assert V.by_type()[4] == 16 and V.star_byte(V.by_type()[4]) == 0


def test_the_values_main_measured():
    """main 8cdf310f on the DN2, 2026-12-26, init sounds: FM+ all three under 16, SILT 9 -> 8, JUNCTION 6, FASCIA 2;
    every other RIFT machine 16. (2026-12-28, the coordinator's ruling B) a machine row is the fewest any measured sound
    played: on 2.1.0 SILT 4 and ORGAN, CONTOUR 12 (the 12-25 worst kits), LIGATURE 13, JUNCTION 4 and STRATA 14 (the
    bench kit). digikit's PLUCK: 4, then 16 with its line cleared lazily (claude/pluckfast, main
    544d41e5 on slot 5, 2026-12-26). SOPHIE (KICK): 13, then 16 held (claude/sophiefast 10505b4a, 2026-12-26)"""
    t = V.by_type()
    assert (t[18], t[19], t[20], t[53], t[38], t[40], t[36]) == (10, 8, 10, 16, 4, 4, 2)
    assert (t[37], t[39], t[41], t[47]) == (12, 12, 12, 14)          # LIGATURE 13: published 12
    assert all(t[ty] == 16 for ty in (42, 43, 44, 5, 6, 51, 55, 56, 57, 58))
    assert sorted(V.wide_words().values()) == [16] * 5                # PD, ANALOG, BD, PLUCK, TERRAIN
    assert t[17] == 16 and V.star_byte(t[17]) == 0                 # BOUNCE: not measured, 16, never a MAX


def test_filter2_has_one_row_for_every_type():
    """FILTER 2's one row (0.F2): FM TONE with FILTER 2 on each voice, every TYPE at its default knobs and the dearest at
    their heaviest corner, 16 each (2026-12-26); f2_stars gives every TYPE but OFF the star only under 16"""
    rows = {r.id: r for r in V.rows()}
    assert V.F2 in rows and rows[V.F2].place and rows[V.F2].type == 0 and V.filter2() == 16
    assert V.f2_stars(range(12)) == set()


def test_filter2_without_a_count_stops_the_build(monkeypatch):
    rows = tuple(r for r in V.rows() if r.id != V.F2)
    monkeypatch.setattr(V, "rows", lambda: rows)
    with pytest.raises(ValueError, match="no DN2 count for FILTER 2"):
        V.filter2()


def test_steady_star_is_max_under_16():
    assert OS.steady() == V.steady() == {ty for ty, n in V.by_type().items() if n is not None and n < 16}
    assert {18, 19, 20, 37, 38, 39, 40, 41, 47} <= OS.steady() and not {42, 43, 44, 53} & OS.steady()


def test_machine_sel_star_bytes_are_the_published_counts():
    h = M.c_header()
    star = [int(v) for v in re.search(r"msel_mstar\[\d+\] = \{(.*?)\};", h).group(1).split(",")]
    for ty, n in V.by_type().items():
        assert star[ty] == V.star_byte(n), ty
    assert {ty for ty, b in enumerate(star) if b} == OS.steady()  # the same machines as the overviews' steady star
    assert all(b == 0 or 1 <= b <= 15 for b in star)


def test_wide_machines_star_bytes_by_their_word():
    h = M.c_header()
    words = re.search(r"#define MSEL_WIDE_WORDS \{(.*)\}", h).group(1).split(", ")
    star = re.search(r"#define MSEL_WIDE_STAR \{(.*)\}", h).group(1).split(", ")
    want = M.wide_stars()
    assert words == [f"{w:#010x}u" for w in sorted(want)] and star == [str(want[w]) for w in sorted(want)]
    assert all(want[w] == V.star_byte(n, wide=True) for w, n in V.wide_words().items())
    assert V.star_byte(None, wide=True) == V.UNKNOWN == 255 and V.star_byte(None) == 0
    assert "return -1;" in MGENIE                                  # a word nobody measured: 255, the star alone


def test_max_label_geometry_is_mlamps():
    """mlamp.c draws "MAX n" on the highlighted machine's bar, right-aligned to RX1 - 1, inverted, only for 1..15 and
    only in MACHINE SEL's machine list; a starred name and its star end before it"""
    assert f'"{M.MAX_TEXT}"' in MLAMP
    assert "RX1 - 19 - 4 * (v > 9)" in MLAMP and M.max_x(12) == M.ENTRY_X[1] - 23 and M.max_x(5) == M.ENTRY_X[1] - 19
    assert "i == at && s == &msel_mset && v && v < 16" in MLAMP
    name_end = M.ENTRY_X[0] + 10 + 4 * (M.STARRED_NAME_MAX + 1)   # the name and "*", 4 pixels a character
    assert name_end <= M.max_x(10)
    listed = M.listed_machines()
    assert all(len(listed[ty]) <= M.STARRED_NAME_MAX for ty in OS.steady())


def test_the_lamp_split_follows_the_table():
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import dn2lamps as T
    split = T.split_lamps()
    star = OS.steady()
    for _lid, (name, fam, units) in split.items():
        types = {ty for u, ty in T._family_units(fam) if u in units}
        assert (types <= star) if "*" in name.split(" ")[0] else not types & star, name
    assert "fm16" not in split and set(split["fmx"][2]) == {"FM+PAR", "FM+STAT", "FM+DYN"}
    assert {"SPALL", "CONTACT", "CHORUS"} == set(split["rift16"][2])
    assert {"CONTOUR", "ORGAN", "STRATA", "LIGATURE"} <= set(split["riftx"][2])   # (2026-12-28: their counts dropped)


def test_the_page_is_what_the_table_gives():
    g = _gen()
    text = (ROOT / "site" / "glitches.md").read_text()
    assert g.page(text) == text, "site/glitches.md is stale: run scripts/gen_voices.py"
    assert "## Synth" in text and "### Machines" in text and "## FX" in text and "## With a star" not in text
    assert text.index("### FILTER 2") < text.index("## FX") < text.index("### Inserts") < text.index("### Send FX")
    assert "<p>Every machine and model not listed plays 16 voices.</p>" in text
    # the star (MACHINE SEL's) on FM+ PAR at 8; FASCIA alone at 2; JUNCTION's drums each at its fewest
    assert 'FM+ PAR<span class="star">*</span></td><td class="n v8">8<' in text
    assert 'FASCIA<span class="star">*</span></td><td class="n v0">2<' in text
    assert '<span class="ind">HAT</span></td><td class="n v0">6<' in text
    assert '<span class="ind">CLAP, KICK, TOM</span></td><td class="n v0">5<' in text
    assert '<span class="ind">EFM-HH, PI-HH, PI-RS, PI-SD, TRX-S2</span></td><td class="n v12">14<' in text
    # no bench-kit rows, no row being counted again, no 16 inside a machine
    assert "knobs turned up" not in text and "re-counting" not in text and text.count("ORGAN") == 1
    assert ">16<" not in g.machines_block() and "SOPHIE" not in g.machines_block()
    assert "estimate" not in text
    assert ("~:" in text) == any(g.SWINGS in r.note for r in V.places())   # the mark comes with a swinging row


def test_a_machine_under_16_with_models_needs_its_init_model(monkeypatch):
    g = _gen()
    junction = next(r for r in V.machines() if r.name == "JUNCTION")
    import dataclasses
    bare = dataclasses.replace(junction, note="6, repeat 6", sound="init", measured=6)
    with pytest.raises(SystemExit, match="init model"):
        g.machine_lines(bare)
    n, lines = g.machine_lines(junction)
    assert n is None and lines[0] == ("HAT", 6, "6")


def test_fx_costs_rows_have_their_source_and_date():
    import json
    doc = json.loads((ROOT / "src" / "dnfw" / "load" / "fx_costs.json").read_text())
    rows = [r for part in ("insert", "abc", "send") for r in doc[part]["rows"]]
    assert rows and all(r["source"] and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"]) for r in rows)
    assert {r["name"] for r in doc["abc"]["rows"] if r.get("stock")} == {"BR", "OVER", "SRR"}
    assert {r["name"] for r in doc["send"]["rows"] if not r["stops_unfed"]} == {"JUNO"}
    _gen().fx_costs()                                                          # its own checks pass


def test_the_fx_tables_read_fx_costs(monkeypatch):
    g = _gen()
    doc = g.fx_costs()
    ins = g.inserts_block()
    assert "<th>One voice</th><th>A track playing 16 voices</th>" in ins and "One voice costs about 1 % of the DSP or less" in ins
    br = next(r["cycles"] for r in doc["abc"]["rows"] if r["name"] == "BR")
    assert (f'<td class="v16">stock BR</td><td class="n f2 v16">{g._pct(br, doc["frame"])}</td>'
            f'<td class="n f2 v16">{g._pct(g.V.FULL * br, doc["frame"])}</td>') in ins
    assert f"Ours cost {doc['abc']['times_stock']} times stock's BR" in ins
    fdn8 = next(r["cycles"] for r in doc["insert"]["rows"] if r["name"] == "FDN8")
    assert "FDN8 and XDLY run once for the whole track" in ins and f">{g._as_voices(fdn8 / g.voice_cycles())}<" in ins
    assert f"16 voices, {doc['insert']['basis']}." in ins and f"({doc['abc']['basis']})" in ins
    send = g.send_block()
    assert "FDN8, LONG and XDLY stop when nothing feeds them; JUNO runs all the time" in send
    assert "less (2 % of the DSP less)" in send and "less (2.8 % less)" in send
    # a number the page's words would contradict stops it
    doc["abc"]["rows"][0]["cycles"] = 10100                       # 1.52 % of the frame
    monkeypatch.setattr(g, "fx_costs", lambda: doc)
    with pytest.raises(SystemExit, match="under 1.5 %"):
        g.inserts_block()


def test_fx_costs_refuses_a_row_without_its_source_or_a_saving(tmp_path, monkeypatch):
    import json
    g = _gen()
    good = json.loads(g.FX.read_text())
    for part, key, value in (("send", "saving_pct", 0), ("insert", "source", ""), ("abc", "runs", "bus")):
        bad = json.loads(json.dumps(good))
        bad[part]["rows"][0][key] = value
        f = tmp_path / f"{part}.json"
        f.write_text(json.dumps(bad))
        monkeypatch.setattr(g, "FX", f)
        with pytest.raises(SystemExit, match=f"fx_costs.json {part}"):
            g.fx_costs()


def test_the_apps_machine_stars_are_what_the_table_gives():
    import json
    g = _gen()
    text = (ROOT / "app" / "design" / "machine_voices.json").read_text()
    assert g.app_stars() == text, "app/design/machine_voices.json is stale: run scripts/gen_voices.py"
    doc = json.loads(text)
    # the same bytes as MACHINE SEL's msel_mstar and MSEL_WIDE_STAR
    assert doc["machines"] == {str(t): b for t, b in M.machine_stars().items() if b}
    assert doc["wide"] == {str(w): b for w, b in M.wide_stars().items()}
    assert doc["unknown"] == V.UNKNOWN and "55" not in doc["machines"] and "53" not in doc["machines"]
    assert doc["filter2"] == sorted(M.filter2_stars()) == []                    # FILTER 2: the DN2's count, 16
    # the old price stars are gone from the app's costs file: the machines' come from here only
    costs = json.loads((ROOT / "app" / "design" / "machine_costs.json").read_text())
    assert "stars" not in costs and "cost" not in costs and "w" not in costs["kinds"] and "f2" not in costs["kinds"]


def test_a_wide_machine_at_16_loses_its_star_in_the_app(monkeypatch):
    import json
    g = _gen()
    words = V.wide_words()
    pluck = next(iter(words))                                       # (PLUCK went from 4 to 16: any wide word serves)
    monkeypatch.setattr(V, "wide_words", lambda: {**words, pluck: 4})
    assert json.loads(g.app_stars())["wide"][str(pluck)] == V.star_byte(4, wide=True) != 0
    monkeypatch.setattr(V, "wide_words", lambda: {**words, pluck: 16})
    assert json.loads(g.app_stars())["wide"][str(pluck)] == 0


def test_the_page_lists_skip_doubtful_rows():
    g = _gen()
    body = g.machines_block()
    assert all(f">{r.name.split(' ')[-1]}<" not in body for r in V.rows() if r.note.startswith(g.DOUBT))
    assert not any(r.id in g.PAGE_SKIP for r in V.places() if f"{r.name} " in body)


def test_the_release_notes_lists(tmp_path):
    g = _gen()
    (tmp_path / "releases").mkdir()
    rel = tmp_path / "releases" / "v2.1.0.md"
    rel.write_text("- **machines that play 16 voices:** TBD\n- **machines with the star (fewer than 16):** TBD\n")
    rows = "".join(f"| {label} | 16 | TBD |\n" for label in g.TABLE21)
    fw = tmp_path / "FIRMWARE.md"
    fw.write_text("- **Machines that play 16 voices:** TBD\n- **Machines with the star (fewer than 16):** TBD\n"
                  "- **RIFT:** TBD. **RIFT\\*:** TBD. **FM+:** TBD. **FM+\\*:** TBD.\n\n| machine | 2.0 | 2.1 |\n"
                  "|---|---:|---:|\n" + rows)
    out = g.release_notes(rel.read_text())
    assert "FM+ PAR 8" in out and "(machines:" not in out
    f = g.firmware(fw.read_text())
    assert "| FM+ PAR | 16 | 8 |" in f and "| MACHINEDRUM EFM-CB | 16 | 12 |" in f and "**FM+\\*:** FM+ PAR" in f
    assert "| SOPHIE KICK | 16 | 16 |" in f and "| ORGAN | 16 | 12 |" in f   # the 2.0 column's sounds: RIFT's bench
