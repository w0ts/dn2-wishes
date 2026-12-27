"""2.0 lamps in MACHINE SEL and the short lists (csrc/msel/mlamp.c, dnfw.waverider.msel; docs/design/dsp-load/plugins.md
section 7): the built-in lamps, the list stock reads, its groups and rows, the tables the C reads, the geometry the gate
reads the screens by."""
import pathlib
import re

from dnfw.waverider import coldfire as CF
from dnfw.waverider import msel as M

ROOT = pathlib.Path(__file__).resolve().parents[1]
MLAMP = (ROOT / "csrc/msel/mlamp.c").read_text()


def test_the_list_is_the_lamps_in_order():
    lamps = M.machine_lamps()
    assert [n for n, _ in lamps] == ["DN2", "WISHES", "DN2MK2", "DT2", "MD+MNM"]   # the User, 2026-12-12; one lamp: 12-19
    assert CF.LIST_NEW == tuple(t for _, ts in lamps for t in ts)
    assert len(set(CF.LIST_NEW)) == len(CF.LIST_NEW) <= CF.LIST_MAX
    assert dict(lamps)["DN2"] == (0, 2, 1, 3, 4)                                 # stock's machines, MIDI the fifth
    assert dict(lamps)[CF.MD_LAMP] == (5, 6)                                     # MACHINEDRUM, MONOMACHINE


def test_trxsd_joins_the_old_machines_lamp_and_its_sounds_name_the_file():
    """(the User, 2026-12-19: MD and MNM are one lamp) MACHINE SEL's lamp name is not what a sound keeps: that is the lamp
    file to install, as before"""
    h = "\n".join(M.mgenie_c())
    assert f"mg_lamp[MG_N] = {{{[n for n, _ in M.machine_lamps()].index(CF.MD_LAMP)}}}" in h
    assert CF.MD_LAMP_FILE == "MD" and '#define MG_LAMP_FILE "MD"' in h
    assert "put_text(v + F_LAMP, MG_LAMP_FILE, " in (ROOT / "csrc/msel/mgenie.c").read_text()


def test_a_divider_between_lamps_only():
    rows = M.machine_rows()
    assert rows.count(M.DIVIDER) == len(M.machine_lamps()) - 1
    assert [t for t in rows if t >= 0] == list(CF.LIST_NEW)
    for i, t in enumerate(rows):
        if t == M.DIVIDER:
            assert M._group(rows[i - 1]) != M._group(rows[i + 1])


def test_group_is_the_lamp():
    assert M._group(-1) == 0
    for k, (_, ts) in enumerate(M.machine_lamps()):
        assert all(M._group(t) == k + 1 for t in ts)


def test_group_function_jumps_to_mlamp():
    code = CF.group_function(0x46A41234)
    assert code[:6] == bytes.fromhex("4ef946a41234") and len(code) == len(CF.GROUP_STOCK) and not any(code[6:])


def test_header_carries_the_lamps():
    h = M.c_header()
    assert "#define MSEL_LIST_INIT {" + ", ".join(map(str, CF.LIST_NEW)) + "}" in h
    assert f"#define MSEL_LIST0 {len(CF.LIST_NEW)}" in h and f"#define MSEL_LIST_MAX {CF.LIST_MAX}" in h
    # (2026-12-18) the machines' last lamp is the wide machines': no row in the base (mgenie.c adds them, and shows it)
    for kind, lamps in (("m", (*M.machine_lamps(), ("RIFT", ()), ("OTHER", ()))), ("f", M.filter_lamps()), ("i", M.fx_lamps()), ("f2", M.f2_lamps())):
        names = re.search(rf"msel_{kind}lamp\[\d+\] = \{{(.*?)\}};", h).group(1)
        assert names == ", ".join(f'"{n}"' for n, _ in lamps)
        of = [int(v) for v in re.search(rf"msel_{kind}lamp_of\[\d+\] = \{{(.*?)\}};", h).group(1).split(",")]
        for k, (_, ts) in enumerate(lamps):
            assert all(of[t] == k for t in ts), kind
        assert sum(v != 255 for v in of) == sum(len(ts) for _, ts in lamps)


def test_short_lists_lamps_cover_their_rows():
    assert [t for _, ts in M.filter_lamps() for t in ts] == M.filter_rows()
    assert [t for _, ts in M.fx_lamps() for t in ts] == M.fx_rows()
    assert [t for _, ts in M.f2_lamps() for t in ts] == [t for t, _, _ in M.f2_rows()]
    assert all(n == "OFF" for n, _ in (M.fx_lamps()[0], M.f2_lamps()[0]))


def test_lamp_jump_and_screen():
    rows = M.machine_rows()
    lamps = M.machine_lamps()
    firsts = [rows.index(ts[0]) for _, ts in lamps]
    assert M.lamp_jump(rows, lamps, 0, 1) == firsts[1]
    assert M.lamp_jump(rows, lamps, firsts[1] + 3, 1) == firsts[2]
    assert M.lamp_jump(rows, lamps, len(rows) - 1, 1) == len(rows) - 1          # no lamp after: stays
    assert M.lamp_jump(rows, lamps, len(rows) - 1, -1) == firsts[-2]               # MONOMACHINE's row: back to DT2
    assert M.lamp_jump(rows, lamps, 2, -1) == 2                                 # no lamp before: stays
    # WISHES, its 7th entry: screen 2 (2026-12-12, DN2MK2 split: WISHES has 7 entries, so its 8th is no more)
    sc = M.lamp_screen(rows, lamps, firsts[1] + 6)
    assert len(lamps[1][1]) >= 7
    assert sc["lit"] == 1 and sc["first"] == 6 and sc["shown"] == len(lamps[1][1])
    assert sc["entries"][0] == (firsts[1] + 6, M.LAMP_TOP)
    assert [l_ for l_, _ in sc["lamps"]] == list(range(min(len(lamps), M.LAMP_ROWS)))


def test_an_empty_lamp_is_passed_and_not_drawn():
    """(2.1, the User 2026-12-26: "a group without anything is not a group") a lamp with no row in the list is not in the
    lamps' column and FUNC + UP / DOWN go past it, both ways (mlamp.c ml_jump, lamps; msel.py the gate's model)"""
    rows, lamps = M.machine_rows(), M.machine_lamps()
    gone = set(lamps[1][1]) | set(lamps[2][1])                                  # the second and third lamps empty
    left = [t for t in rows if t not in gone]
    left = [t for i, t in enumerate(left) if t >= 0 or (0 < i < len(left) - 1 and left[i - 1] >= 0 and left[i + 1] >= 0)]
    first3 = left.index(lamps[3][1][0])
    assert M.lamp_jump(left, lamps, 0, 1) == first3                             # lamp 0 -> lamp 3
    assert M.lamp_jump(left, lamps, first3, -1) == 0                            # and back
    sc = M.lamp_screen(left, lamps, first3)
    assert [l_ for l_, _ in sc["lamps"]] == [l_ for l_ in range(len(lamps)) if l_ not in (1, 2)][:M.LAMP_ROWS]
    assert dict(sc["lamps"])[3] == M.LAMP_TOP + 8                               # drawn second, no gap
    for need in ("first_row(rows, n, s, want)", "if (first_row(rows, n, s, l) < 0)", "shown_before(rows, n, s, lit)"):
        assert need in MLAMP, need


def test_mlamp_geometry_is_msels():
    """the gate reads the screens by msel.py's numbers: they are mlamp.c's"""
    for name, v in (("LX0", M.LAMP_X[0]), ("LX1", M.LAMP_X[1]), ("RX0", M.ENTRY_X[0]), ("RX1", M.ENTRY_X[1]),
                    ("TOP", M.LAMP_TOP), ("ROWS", M.LAMP_ROWS)):
        assert re.search(rf"#define {name} +{v}\b", MLAMP), name
    assert f'"%.{M.LAMP_NAME_MAX}s"' in MLAMP
    assert M.NAME_MAX + 1 <= 13                                                 # "NAME*" fits the entry's 13


def test_the_star_is_sixteen_voices_over_the_budget():
    """plugins.md 7.1: "NAME*" when STAR_VOICES x the dearest measured cost exceeds STAR_BUDGET (a placeholder until
    upstream's guard readout); a built-in type with no measurement has none. (2.1) The filters and inserts keep it; a
    machine's star and FILTER 2's are the DN2's counts (dnfw.load.voices, test_voices.py)"""
    costs = M.star_costs()
    h = M.c_header()
    assert "f2" not in costs                                                    # (2026-12-26) no cost star for FILTER 2
    for kind in ("f", "i"):
        star = [int(v) for v in re.search(rf"msel_{kind}star\[\d+\] = \{{(.*?)\}};", h).group(1).split(",")]
        want = M.stars(costs[kind])
        assert {t for t, v in enumerate(star) if v} == {t for t in want if t < len(star)}, kind
        assert all(costs[kind][t] is None or M.STAR_VOICES * costs[kind][t] > M.STAR_BUDGET for t in want)
    m = costs["m"]
    assert 55 in M.stars(m)                                                     # PLAITS's dearest model (no longer its star)
    assert 0 not in M.stars(m) and 4 not in M.stars(m)                         # FM TONE, MIDI
    assert not M.stars(costs["f"]) and not M.stars(costs["i"])                  # no filter or insert over it today
    assert f"#define MSEL_STAR_BUDGET {M.STAR_BUDGET}u" in h


def test_filter2_is_starred_by_the_dn2s_count():
    """(the User, 2026-12-26: FILTER 2's star is set by a DN2 count at the worst corner, not by the model's cost)
    msel_f2star is voices.csv's FILTER 2 row for every TYPE but OFF: 16 FM TONE voices with FILTER 2 at its heaviest play
    clean, so no TYPE has the star; a count under 16 would star every TYPE but OFF"""
    from dnfw.load import voices as V
    h = M.c_header()
    star = [int(v) for v in re.search(r"msel_f2star\[\d+\] = \{(.*?)\};", h).group(1).split(",")]
    assert V.filter2() == V.FULL and M.filter2_stars() == set() and not any(star)
    assert len(star) >= M.F2_TYPES and not hasattr(M, "f2_star_costs") and not hasattr(M, "F2_BESIDE")


def test_filter2_under_16_stars_every_type_but_off(monkeypatch):
    from dnfw.load import voices as V
    monkeypatch.setattr(V, "filter2", lambda: 14)
    assert M.filter2_stars() == set(range(1, M.F2_TYPES))
    star = [int(v) for v in re.search(r"msel_f2star\[\d+\] = \{(.*?)\};", M.c_header()).group(1).split(",")]
    assert {t for t, v in enumerate(star) if v} == set(range(1, M.F2_TYPES)) and set(star) == {0, 1}


def test_the_wide_machines_star_from_their_word():
    """(2026-12-21) types 64..95 are given at power-on: mgenie.c fill3 sets msel_mstar from MSEL_WIDE_WORDS / _STAR (2.1:
    the lampised machines' DN2 counts, dnfw.load.voices) and gives every other wide machine the star alone (255: unknown
    counts as over)"""
    from dnfw.lampise import cost as LC
    from dnfw.lampise import pack as P
    from dnfw.waverider import lampdesc as LDS
    h = M.c_header()
    w = M.wide_stars()
    mods = {**{m: (0x2005, k) for k, m in enumerate(P.DIGIKIT_LAMP)}, **{m: (0x2006, k) for k, m in enumerate(P.TERRAIN_LAMP)}}
    assert set(LC.RUNNER) == set(mods)                                          # every lampised machine measured
    assert set(w) == {LDS.wide_word(o, n) for o, n in mods.values()}
    assert f"#define MSEL_WIDE_KNOWN {len(w)}" in h
    words = re.search(r"#define MSEL_WIDE_WORDS \{(.*)\}", h).group(1).split(", ")
    star = re.search(r"#define MSEL_WIDE_STAR \{(.*)\}", h).group(1).split(", ")
    assert words == [f"{x:#010x}u" for x in sorted(w)] and star == [str(w[x]) for x in sorted(w)]
    src = (ROOT / "csrc" / "msel" / "mgenie.c").read_text()
    assert "msel_mstar[t] = (unsigned char)wide_star(smp_wide_word((u32)t));" in src and "return -1;" in src


def test_every_machine_has_a_cost_or_is_named_here():
    """(2026-12-19, the User: "we miss some stars next to engines": RIFT's ten and DRUM had no cost, so no star and no word
    of it) every machine MACHINE SEL can list, the built-in ones, the genie and RIFT's, has a measured cost, or stands here"""
    from dnfw.engines.machines import GENIE_TYPES, RIFT_TYPES
    from dnfw.sampler import machines as SM
    m = M.star_costs()["m"]
    unmeasured_built_in = {SM.BOUNCE_TYPE}                                      # FLEX: no star until it is measured
    every = {*CF.LIST_NEW, *GENIE_TYPES, *RIFT_TYPES}
    assert every - set(m) == unmeasured_built_in
    assert None not in m.values()                                               # (None: a lamp's machine with no cost, a star)
    assert set(RIFT_TYPES) & M.stars(m) == set(RIFT_TYPES) - {43}               # SPALL the nearest to the limit; CONTACT fits
    assert M.stars({43: None}) == {43}
    assert 56 not in M.stars(m) and 58 not in M.stars(m)                        # DRUM and TRX-SD: 16 voices fit


def test_mlamp_draws_the_star():
    assert '"%.12s%s", name, star ? "*" : ""' in MLAMP and "starred(s, type)" in MLAMP


def test_the_wide_machines_have_their_places_in_every_table():
    """(2026-12-18) types 64..95: a name, an icon, a lamp and a star's place each, all empty until a lamp's description"""
    from dnfw.engines.machines import WIDE_SLOTS
    h = M.c_header()
    assert f"msel_mname[{WIDE_SLOTS[-1] + 1}]" in h and f"msel_micon[{WIDE_SLOTS[-1] + 1}][5]" in h
    of = [int(v) for v in re.search(r"msel_mlamp_of\[\d+\] = \{(.*?)\};", h).group(1).split(",")]
    assert len(of) == WIDE_SLOTS[-1] + 1 and all(of[t] == 255 for t in WIDE_SLOTS)
    assert "MSEL_MLAMPS - 2, msel_mlamp_of" in MLAMP                            # RIFT and LAMPS hidden until one is in
    assert len(CF.LIST_NEW) + 2 * len(WIDE_SLOTS) // 2 <= CF.LIST_MAX            # room for all 32 rows


def test_rifts_machines_have_their_own_lamp_and_whole_names():
    """(the User, 2026-12-18: "why is \"contur\" on category MD ?") RIFT's types belong to no lamp of the base, the lamp
    RIFT is the last but one of the table, added by mgenie.c when the first machine is in, and the base names them"""
    from dnfw.engines.machines import RIFT_TYPES
    h = M.c_header()
    names = re.findall(r'"([^"]*)"', re.search(r"msel_mlamp\[[^\]]*\] = \{(.*?)\};", h).group(1))
    assert names[-2:] == ["RIFT", "OTHER"]
    of = [int(v) for v in re.search(r"msel_mlamp_of\[\d+\] = \{(.*?)\};", h).group(1).split(",")]
    assert all(of[t] == 255 for t in RIFT_TYPES)
    c = "\n".join(M.mgenie3_c())
    assert [f'"{n}"' in c for n in ("CONTOUR", "LIGATURE", "JUNCTION", "STRATA")] == [True] * 4
    assert '#define MSEL_RIFT_LAMP "RIFT"' in c and "MG3_LAMP" not in c
    mg = (ROOT / "csrc/msel/mgenie.c").read_text()
    assert "wide ? MSEL_WIDE_LAMP : MSEL_RIFT_LAMP" in mg
