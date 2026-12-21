"""2026-12-09 (the upstream v0.91 merge): the Monomachine-style slot's rest counter is decided by two rules that
come from two lines of work, and they must compose in one order:

1. v0.91's third strike (perc.program.STEAL_STRIKES, perc.guard.FORGIVE): a quiet block counts up the rest counter;
   a sounding block (2026-12-19: or one only turned down, _over) clears it, unless the slot is at STEAL_STRIKES strikes (stolen: it rests until its next note,
   the steal's own block may be a fade);
2. ours: PARA.quiet_as_leader may turn a quiet member's counter into its leader's (a no-op since 2026-11-16, the
   hook is kept), applied before the counter is stored.

The order in the emitted code is: the counter is loaded, the quiet test picks "count up" or `loud`, then the PARA hook,
then the store. The third strike and the guard's steal point must be the same number.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = (ROOT / "src/dnfw/perc/program.py").read_text(encoding="utf-8")


def test_the_steal_point_is_one_number():
    from dnfw.perc import guard as G
    from dnfw.perc import program as P
    assert P.STEAL_STRIKES == 3
    assert re.search(r"steal_at=STEAL_STRIKES", SRC)           # the guard's steal point
    assert G.FORGIVE == 64                                      # 43 ms of blocks run in a row clear the strikes


def test_loud_then_the_para_hook_then_the_store():
    i_if = SRC.index('p.ifz(14, "NE", count, loud)')
    i_def = SRC.index("def loud():")
    i_hook = SRC.index("PARA.quiet_as_leader(p, L.md.mnm.scratch, RESTS_OFF)")
    i_store = SRC.index("p.sti(RESTS_OFF // 4, 5, 0)", i_hook)
    assert i_def < i_if < i_hook < i_store
    body = SRC[i_def:i_if]
    assert "STRIKES_OFF" in body and "STEAL_STRIKES" in body    # a slot at its last strike keeps its counter
    assert 'p.if_(12, "LT", 13, lambda: p.iconst(0, 0), kind="i")' in body   # below it: a sounding block clears


def test_the_fade_words_clear_of_the_scratch_words_ours_uses():
    from dnfw.perc import guard as G
    from dnfw.perc import program as P
    used = sorted((v, k) for k, v in vars(P).items() if re.fullmatch(r"[A-Z0-9_]+_OFF", k) and isinstance(v, int)
                  and k != "LASTS_OFF" and 0x2000 <= v < 0x3800)
    lo, hi = P.LASTS_OFF, P.LASTS_OFF + G.RUN_OFF + 4 * 16      # LASTS, AT, RUN: 16 words each
    assert hi <= P.CUM_OFF
    for v, k in used:
        assert not (lo <= v < hi), f"{k} {v:#x} is inside the fade's words {lo:#x}..{hi:#x}"
