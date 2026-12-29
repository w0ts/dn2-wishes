"""The voices each machine plays, measured on the DN2 (2.1, the User 2026-12-26: "a source that makes sense").

`voices.csv` beside this file is the ONE table: each machine as MACHINE SEL lists it, at its init sound, and the types,
models and drums inside a machine (place rows, for the page lists only). Everything that says how many voices a machine
plays reads it:

- MACHINE SEL's "MAX n" beside the star of the highlighted machine, and the star itself (dnfw.waverider.msel: msel_mstar
  holds the published count, 0 for 16; a wide machine's in MSEL_WIDE_STAR, set at power-on by csrc/msel/mgenie.c);
- FILTER 2 SEL's star (msel_f2star, the User 2026-12-26: set by a DN2 count at the worst corner, not by the model's
  cost): the one FILTER 2 row, 0.F2 (filter2 below), for every TYPE but OFF;
- the SYN and FILTER overviews' steady star (dnfw.load.ovstar.steady -> load_ovs_def);
- the lamp split (tools/dn2lamps.py split_lamps) and the lamps' star16 / short16, through ovstar.steady;
- the no-glitch page's lists and the release notes' (scripts/gen_voices.py).

The blink (this track's settings now) keeps the kit load check's prices (table.json, csrc/load/load.c).
"""

from __future__ import annotations

import dataclasses
import functools
import pathlib

CSV = pathlib.Path(__file__).with_name("voices.csv")
FULL = 16                       # a track's voices: no MAX, no star
STEPS = (16, 14, 12, 10, 8)     # the counts published from 8 up (the User, 2026-12-26: rounded down); under 8 as measured
UNKNOWN = 255                   # msel_mstar / MSEL_WIDE_STAR: the star, no count (a wide machine nobody has measured)
# (main, 2026-12-26) '?' rows are allowed until the DN2's counts for them come; then False: a machine with no count stops
# the build
OPEN_ALLOWED = False
SOUNDS = ("init", "bench", "worst", "none")   # worst: a worst-settings kit (dnfw.load worst_settings.json)
F2 = "0.F2"                     # FILTER 2's one row: FM TONE with FILTER 2 on each voice, every TYPE


@dataclasses.dataclass(frozen=True)
class Row:
    id: str
    lamp: str
    name: str
    measured: int | None        # None: '?', not measured yet
    sound: str
    run: str
    date: str
    note: str

    @property
    def place(self) -> bool:
        """a type, model or drum inside a machine (or another sound of it): the page lists only"""
        return "." in self.id and not self.id.startswith("w:")

    @property
    def wide(self) -> str | None:
        """a wide machine's lampise module (w:LAMP/MODULE), else None"""
        return self.id[2:] if self.id.startswith("w:") else None

    @property
    def type(self) -> int | None:
        """the machine's type (a place row: its machine's), None for a wide machine"""
        return None if self.wide else int(self.id.split(".")[0])

    @property
    def published(self) -> int | None:
        return None if self.measured is None else publish(self.measured)


def publish(n: int) -> int:
    """the count shown: 16, 14, 12, 10 or 8 rounded down, under 8 as measured"""
    if n < 1 or n > FULL:
        raise ValueError(f"dnfw.load.voices: {n} voices is not a count")
    return next((s for s in STEPS if n >= s), n)


def _row(line: str, k: int) -> Row:
    f = [x.strip() for x in line.split(",", 7)]
    if len(f) != 8:
        raise ValueError(f"voices.csv line {k}: 8 columns, got {len(f)}")
    meas = None if f[3] == "?" else int(f[3])
    r = Row(f[0], f[1], f[2], meas, f[4], f[5], f[6], f[7])
    if r.sound and r.sound not in SOUNDS:
        raise ValueError(f"voices.csv line {k}: sound {r.sound!r} is not one of {SOUNDS}")
    if meas is not None:
        publish(meas)
        if not (r.sound and r.date):
            raise ValueError(f"voices.csv line {k}: a count needs its sound and date")
        if r.sound != "none" and not r.run:
            raise ValueError(f"voices.csv line {k}: a measured count needs its run")
    return r


@functools.cache
def rows() -> tuple[Row, ...]:
    out, seen = [], set()
    header = False
    for k, line in enumerate(CSV.read_text().splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        if not header:
            if line.split(",") != ["id", "lamp", "name", "measured", "sound", "run", "date", "note"]:
                raise ValueError("voices.csv: the header row is not id,lamp,name,measured,sound,run,date,note")
            header = True
            continue
        r = _row(line, k)
        if r.id in seen:
            raise ValueError(f"voices.csv line {k}: {r.id} twice")
        seen.add(r.id)
        out.append(r)
    return tuple(out)


def machines() -> tuple[Row, ...]:
    """the machine rows, in MACHINE SEL's order"""
    return tuple(r for r in rows() if not r.place)


def places() -> tuple[Row, ...]:
    return tuple(r for r in rows() if r.place)


def by_type() -> dict[int, int | None]:
    """machine type -> its published count at its init sound (None: not measured yet)"""
    return {r.type: r.published for r in machines() if r.wide is None}


def wide_words() -> dict[int, int | None]:
    """a lampised wide machine's word (lampdesc.wide_word) -> its published count (None: not measured yet)"""
    from ..lampise import pack as P
    from ..waverider import lampdesc as LDS
    words = {m: LDS.wide_word(owner, first + k) for mods, owner, first in P.LAMPS.values() for k, m in enumerate(mods)}
    return {words[r.wide]: r.published for r in machines() if r.wide}


def star_byte(n: int | None, wide: bool = False) -> int:
    """MACHINE SEL's star byte for a published count: 0 for 16 (no star), the count under 16 (the star and "MAX n"); not
    measured: no star for a built-in machine, UNKNOWN (the star alone) for a wide one, as one nobody listed"""
    if n is None:
        return UNKNOWN if wide else 0
    return 0 if n >= FULL else n


def filter2() -> int:
    """FILTER 2's published count: its one row (F2), 16 FM TONE voices with FILTER 2 on each, the fewest any TYPE played
    (every TYPE at its default knobs, the dearest at their heaviest corner). One row, not one a TYPE: FILTER 2 runs beside
    a voice's machine, and no TYPE has come out under 16, so one count says it; the day one does, it gets its own row and
    this reads it. No count: the build stops, as for a machine (OPEN_ALLOWED)"""
    r = next((r for r in places() if r.id == F2), None)
    if r is None or r.published is None:
        raise ValueError(f"voices.csv: no DN2 count for FILTER 2 (row {F2}): measure it (bench_plus.py) before building")
    return r.published


def f2_stars(types: range) -> set[int]:
    """the FILTER 2 TYPEs (of TYPES) with FILTER 2 SEL's star: every TYPE but OFF (0, the machine alone) when FILTER 2's
    count is under 16; none at 16"""
    return {t for t in types if t} if filter2() < FULL else set()


def steady() -> set[int]:
    """the types (0..63) with the steady star: their init sound cannot play 16 voices"""
    return {ty for ty, n in by_type().items() if n is not None and n < FULL}


def check(listed: dict[int, str], open_allowed: bool = OPEN_ALLOWED) -> None:
    """the table against MACHINE SEL: every listed machine type (LISTED: type -> name) has one row under that name and
    no row names a type it does not list; a '?' machine row only while OPEN_ALLOWED"""
    mine = {r.type: r for r in machines() if r.wide is None}
    missing = sorted(set(listed) - set(mine))
    extra = sorted(set(mine) - set(listed))
    if missing or extra:
        raise ValueError(f"voices.csv against MACHINE SEL: no row for types {missing}, rows for unlisted types {extra}")
    wrong = {ty: (mine[ty].name, n) for ty, n in listed.items() if mine[ty].name != n}
    if wrong:
        raise ValueError(f"voices.csv names are not MACHINE SEL's: {wrong}")
    open_ = [r.name for r in machines() if r.measured is None]
    if open_ and not open_allowed:
        raise ValueError(f"voices.csv: no DN2 count for {open_}: measure them (bench_plus.py) before building")
    for r in places():
        if r.type not in mine:
            raise ValueError(f"voices.csv: place {r.id} of a type with no machine row")
