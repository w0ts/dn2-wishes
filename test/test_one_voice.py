"""The one-voice rule's types: one list (dnfw.mnm.machines ONE_VOICE_TYPES), the C generated from it (wr_gen.h
vc_one_voice_type), csrc/sampler/rec.c vc_one_voice reading only that. 2.1 (the User, 2026-12-26: "single voice makes sense
for drums, tb-303, plaits, sophie and drone, but not for juno and analog"). The compiled rule is asked for every type 0..95
by the gate's voices1 run C."""

from __future__ import annotations

import pathlib
import re

from dnfw.engines import machines as E
from dnfw.mnm import machines as M
from dnfw.waverider import pages as P

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _type_of(module) -> int:
    return next(t for m, t, _p in M._ALL if m is module)


def test_the_users_list():
    engines = {_type_of(m) for m in (E.drum, E.tb303, E.plaits, E.sophie, E.drone)}
    want = {5, 13, M.MONO_TYPE, *M.FM_TYPES} | engines
    assert M.ONE_VOICE_TYPES == frozenset(want)
    assert engines == {52, 53, 54, 55, 56} and set(M.FM_TYPES) == {18, 19, 20} and M.MONO_TYPE == 6


def test_many_voices_for_the_rest():
    many = {_type_of(E.analog2), _type_of(E.juno), *E.RIFT_TYPES, *E.GENIE_TYPES, *M.RESERVED, *E.WIDE_SLOTS}
    assert {51, 57} <= many
    assert not many & M.ONE_VOICE_TYPES


def test_the_c_is_generated_from_the_list():
    h = P.mnm_c_header()
    body = re.search(r"static inline int vc_one_voice_type\(int ty\)\s*\{\s*return ([^;]*);", h)
    assert body, "wr_gen.h has no vc_one_voice_type"
    assert {int(x) for x in re.findall(r"ty == (\d+)", body.group(1))} == set(M.ONE_VOICE_TYPES)


def test_rec_c_reads_only_the_generated_list():
    src = (ROOT / "csrc/sampler/rec.c").read_text()
    fn = re.search(r"int vc_one_voice\(int ty\)\s*\{(.*?)\n\}", src, re.S)
    assert fn and "vc_one_voice_type(ty)" in fn.group(1) and "mnm_index" not in fn.group(1)
