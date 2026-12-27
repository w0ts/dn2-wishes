"""A real project on the planner (csrc/sampler/lou.c through test/lou_host.c, the real library and pool): the song of the Live
test of 2026-12-19. On that build (h: no tables' room) the DN2 refused exactly FASCIA (36, T8) and JUNO (57, T16), and the
planner must too; with stock's WAVETONE and SWARMER tables lent (csrc/sampler/lou_tab.h) all 16 machines must get in."""
from __future__ import annotations

import shutil
import subprocess

import pytest
from . import test_lou_c as T

from dnfw.waverider import loader as LD
from dnfw.waverider import lou

SONG = (39, 38, 39, 40, 41, 42, 47, 36, 10, 11, 12, 17, 8, 13, 9, 57)      # T1..T16
AREAS = 4                                                                    # reloc.AREA_MAX


def library() -> str:
    """the units as lamps.c's table has them: genie word, code words, each area's word and key"""
    lines = [str(len(LD.all_units()))]
    for k in range(len(LD.all_units())):
        rec, areas = LD.unit_record(k), LD.unit_areas(k)[0]
        cells = [(lou.area_word(a), a.key) for a in areas] + [(0, 0)] * (AREAS - len(areas))
        lines.append(" ".join(str(x) for x in (rec[1], rec[3], *(v for c in cells for v in c))))
    return "\n".join([*lines, " ".join(map(str, SONG))]) + "\n"


@pytest.fixture(scope="module")
def play(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc")
    assert cc, "no host C compiler"
    d = tmp_path_factory.mktemp("song")
    (d / "song.txt").write_text(library(), encoding="utf-8")
    a0, b0 = lou.blocks()[0]

    def go(grow: int, mode: str) -> str:
        pool = [(a0 - lou.GROW + grow, b0), *lou.blocks()[1:]]
        exe = d / f"song_{grow:x}"
        flags = T.defines(pool, lou.TAB)
        subprocess.run([cc, "-O2", "-std=gnu11", *flags, str(T.DRIVER), "-o", str(exe)], check=True)
        r = subprocess.run([str(exe), "song", str(d / "song.txt"), mode], capture_output=True, text=True, timeout=120)
        print(r.stdout)
        assert r.returncode == 0, r.stdout
        return r.stdout
    return go


def refused(out: str) -> set[int]:
    return {int(x) for x in out.splitlines()[0].split()[1:]}


def test_the_songs_machines_are_refused_as_the_dn2_refused_them(play):
    """(2.1) with the sample engines a lamp (dnfw.sampler.dt2lamp) the song's six sample tracks need DT2's 22.7 KB of the
    pool too. This mode is the tables' copy failed at power-on (lou_host h_nocopy: the DSP never says the tables are LIVE,
    so lou_tab_seen stays 0 and the room is never lent): the planner then also refuses DT2 (the pool's holes hold 23.7 KB in
    all, none 22.7 KB long), beside FASCIA and JUNO (the User, 2026-12-26: "it does not fit, we just dont load"). At a
    normal power-on the tables are LIVE before the first plan (lou_period: lou_tab_seen |= tab_in(), then plan_due) and all
    16 get in (the next test)"""
    from dnfw.sampler import dt2lamp as DT
    assert refused(play(0x1000, "copy-failed")) == ({8, 36, 57} if DT.on() else {36, 57})


def test_the_song_gets_all_its_machines_with_the_tables_lent(play):
    out = play(lou.GROW, "lent")
    assert refused(out) == set() and " tables out " in out
