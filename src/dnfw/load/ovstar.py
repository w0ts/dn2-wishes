"""The overviews' star (2.1, 2026-12-26; docs/design/ui/overview-star.md): which machines cannot play 16 voices at their
init sound, and what a voice costs where the kit load check (csrc/load/load.c) has no price of its own.

The SYN and FILTER overviews mark a track number with a star when its machine cannot play 16 voices: steady when the
machine cannot at its init sound (the DN2's count, dnfw.load.voices: the same table as MACHINE SEL's "MAX n" and star,
fixed at build time), blinking when the machine could but the track's settings in this project make 16 voices not fit
(csrc/load/load.c load_ovs, from the costs load_poll already keeps). The blink's test is the prices' below:

The test is the lists' own (load.c load_fit, MACHINE SEL's "N VOICES" tag and its star, dnfw.waverider.msel.stars): 16 x
a voice's price over LOAD_AVAIL (table.json "avail"), less the send FX and bus inserts for the blink. A voice's price at
its init sound is the kit load check's table at the machine's default choices (no filter type of ours, no insert, FILTER
2 OFF); for RIFT's machines, which the check does not price (their notes are the frame guard's alone), the frame guard's
ask of a strike (dnfw.rift.asks.floor_of: by type, JUNCTION by its init panel) where the machine has an ask of its own,
else its measured dearest strike on the table's scale (MACHINE SEL's star cost: FASCIA, SPALL, CONTACT ask only the
guard's shared FLOOR, which is not their cost). Stock's machines and MIDI never get a star: the check never refuses a
stock note and stock renders its 16 voices itself. A wide machine (64..95, given at power-on) has MACHINE SEL's own star
(csrc/msel/mgenie.c fill3), not this table's.

(2.1, the User 2026-12-26: "Cap prices at the DN2 count") A RIFT machine the DN2 plays 16 voices of at its init sound
(dnfw.load.voices) has its price capped at cap(): 16 of it alone never blink, what it runs beside it still adds on top
(own_prices). Every other machine is priced by load.c's own table; check_counts stops the build if one of those the DN2
plays 16 of would blink at its init sound.
"""

from __future__ import annotations

TYPES = 64                                      # the stored types 0..63 (a wide machine's 64..95: MACHINE SEL's star)
VOICES = 16
STOCK = (0, 1, 2, 3, 4)                         # FM TONE, WAVETONE, FM DRUM, SWARMER, MIDI: never a star
U16 = 65535


def _plaits_default(t: dict) -> int:
    """PLAITS at its init sound: its MODL's default choice, as load.c choice() reads it"""
    from ..mnm import machines as MM
    from ..waverider import pages as PG
    names = [M.NAME for M in MM.CF_ALL]
    p = names.index("PLAITS")
    M = MM.CF_ALL[p]
    j = PG.mnm_pnames(M).index("MODL")
    w = PG.mnm_default_words(MM.CF_ALL_DEFAULTS[p], M)[j]
    _rec, _slot, lo, top = PG.MNM_RECS[j]
    n = len(t["plaits"])
    v = min(max((w >> 8) - lo, 0), top)
    return t["plaits"][min(((v * 128 // top) * n) >> 7, n - 1)]


def rift_price(ty: int) -> int:
    """a RIFT voice at its init sound: the guard's own ask, else its measured dearest strike on the table's scale"""
    from ..rift import asks
    from ..rift.junction import machines as JM
    from ..waverider import msel
    if ty == asks.DRUM_MACHINE:
        w = JM.default_words()
        return asks.floor_of(ty, {k: w[k] >> 8 for k in ("TYPE", *(p for p, _a, _b in asks.PARTS))})
    if ty in asks.FLOORS:
        return asks.FLOORS[ty]
    return msel.star_costs()["m"][ty]


def init_prices(t: dict | None = None) -> dict[int, int]:
    """type -> a voice's price at the machine's init sound, cycles, for every type that has one (not stock's, MIDI's,
    or a type with no measurement, FLEX). A type whose dearest choice fits 16 voices is priced at that dearest: it can
    have no star either way. One whose dearest does not fit must have its init choice worked out here, or this stops"""
    from . import load
    from ..engines.machines import RIFT_TYPES
    from ..waverider import msel
    t = t or load()
    dearest = msel.star_costs()["m"]
    out = {}
    for ty in range(TYPES):
        if ty in STOCK:
            continue
        if ty in RIFT_TYPES:
            out[ty] = rift_price(ty)
            continue
        c = dearest.get(ty)
        if not c:
            continue
        if VOICES * c > t["avail"]:
            if ty != 55:
                raise ValueError(f"dnfw.load.ovstar: type {ty}'s dearest choice does not fit 16 voices and its init "
                                 "choice is not worked out here")
            c = _plaits_default(t)
        out[ty] = c
    return out


def steady(t: dict | None = None) -> set[int]:
    """the types with the steady star: the DN2 counts fewer than 16 voices at the machine's init sound (dnfw.load.voices;
    T is not read: the blink's prices are)"""
    from . import voices
    return voices.steady()


def cap(t: dict) -> int:
    """(2.1, the User 2026-12-26: "Cap prices at the DN2 count") the dearest init price whose 16 voices never blink.
    load_ovs blinks when 16 x c > LOAD_AVAIL - load_fx. At a machine's init sound, alone, c is its price alone
    (voice_extras 0: no filter type of ours, no insert, FILTER 2 OFF) and load_fx is 0 (no send FX of ours, no bus
    insert, no FILTER 2 ON), so it never blinks while 16 x c <= avail: c <= avail // 16 (296,650 // 16 = 18,540). The
    MARGIN (0.15) is inside every table price already; load_ovs adds none"""
    return t["avail"] // VOICES


def own_prices(t: dict | None = None) -> dict[int, int]:
    """RIFT type -> load_ovs_own[type]: a voice's init price (u16), capped at cap(T) when the DN2 plays 16 of the
    machine at its init sound (dnfw.load.voices, the ONE table): 16 of it alone never blink, and anything it runs
    beside it (a filter, an insert, FILTER 2, the send FX) still adds on top"""
    from . import load, voices
    from ..engines.machines import RIFT_TYPES
    t = t or load()
    counts, top = voices.by_type(), cap(t)
    prices = init_prices(t)
    return {ty: min(prices[ty], U16, top) if counts.get(ty) == voices.FULL else min(prices[ty], U16)
            for ty in sorted(RIFT_TYPES)}


def check_counts(t: dict) -> None:
    """the blink's prices against the DN2's counts: a machine the DN2 plays 16 of at its init sound must not blink
    there. RIFT's are capped (own_prices); every other one is priced by load.c's own table (load_voice), which this
    must not change: its init price over cap(T) stops the build (the table and voices.csv disagree)"""
    from . import voices
    from ..engines.machines import RIFT_TYPES
    counts, top = voices.by_type(), cap(t)
    over = {ty: c for ty, c in init_prices(t).items()
            if ty not in RIFT_TYPES and counts.get(ty) == voices.FULL and c > top}
    if over:
        raise ValueError(f"dnfw.load.ovstar: the DN2 plays 16 voices of types {sorted(over)} at their init sound, but "
                         f"their prices {over} blink (16 x a price over {t['avail']}): table.json and voices.csv disagree")


def c_lines(t: dict) -> list[str]:
    """load_ovs_def[type] (1: the steady star) and load_ovs_own[type] (a voice's init price where load.c has none:
    RIFT's machines, capped by the DN2's count, own_prices; 0 elsewhere), for csrc/load/load.c load_ovs"""
    check_counts(t)
    prices, star = own_prices(t), steady(t)
    own = [prices.get(ty, 0) for ty in range(TYPES)]
    return [f"#define LOAD_OVS_TYPES {TYPES}",
            f"static const unsigned char load_ovs_def[{TYPES}] = {{{', '.join('1' if ty in star else '0' for ty in range(TYPES))}}};",
            f"static const unsigned short load_ovs_own[{TYPES}] = {{{', '.join(map(str, own))}}};"]
