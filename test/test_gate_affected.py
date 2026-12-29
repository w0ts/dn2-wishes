"""2026-12-27 (the gate-cut plan, A): scripts/gate_affected.py names the gate steps a commit range can make stale.

The synthetic cases hold each rule: a step's own record only (a gate_parallel copy carries others), a broad file names
no step, ship_gate.py and the SHARC runner by the block a change lies in, the firmware by what the harness names. The
history cases hold the 2.1.0 clearing's four stale tests to the commits that made them stale (they need the repository's
history: run where it is)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gate_affected as A                                       # noqa: E402
import gate_affected_map as M                                   # noqa: E402

SHIP = '''
EMU = (("boot", "boot from reset"),
       ("mirror", "the mirror (ColdFire)"),
       ("noexits", "NO exits (ColdFire)"))
LOADER_STEPS = {"empty": "no lamp", "pick": "picked"}


def main():
    setup = 1
    try:
        b_cmd = ["python", "scripts/emu_boot.py"]
        later("boot", "boot from reset", "boot from reset", [b_cmd], None)
        m_cmd = ["python", "scripts/emu_mirror.py"]

        def m_body(t):
            return True, "ok"
        later("mirror", "the mirror (ColdFire)", "the mirror's cache name", [m_cmd], m_body)
        for case in LOADER_STEPS:
            later(f"loader-{case}", "x", f"loader {case}", [["python", "scripts/sharc_loader_step.py", case]], None)
        ne_what = "NO exits (ColdFire)"
        later("noexits", ne_what, ne_what, [["python", "scripts/emu_no_exits.py"]], None)
        tail = 2
    finally:
        pass
'''


def line_of(src: str, needle: str) -> int:
    return next(k + 1 for k, ln in enumerate(src.splitlines()) if needle in ln)


def test_ship_gate_blocks_cover_each_steps_own_lines():
    blocks, rows = M.ship_gate_blocks(SHIP)
    by_line = {ln: ids for s, e, ids in blocks for ln in range(s, e + 1)}
    assert by_line[line_of(SHIP, "m_cmd = [")] == ["mirror"]
    assert by_line[line_of(SHIP, 'return True, "ok"')] == ["mirror"]
    assert sorted(by_line[line_of(SHIP, "sharc_loader_step")]) == ["loader-empty", "loader-pick"]
    assert by_line[line_of(SHIP, 'ne_what = "NO')] == ["noexits"]
    assert line_of(SHIP, "setup = 1") not in by_line and line_of(SHIP, "tail = 2") not in by_line
    assert rows[line_of(SHIP, '("mirror", "the mirror')] == "mirror"


def test_record_names_map_to_their_step():
    names = M.ship_gate_names(SHIP)
    assert names["the mirror's cache name"] == "mirror" and names["NO exits (ColdFire)"] == "noexits"
    assert names["unit tests"] == "unit"


def rec(root: str, files: list[str], date: str, step: str | None = None) -> dict:
    r = {"cmds": [], "detail": "", "build": "b", "date": date,
         "inputs": {f"{root}/scripts/gate_cache.py": "f:0", "@WORK/build/section_3_MAIN_OS.bin": "f:1",
                    **{f"{root}/{f}": "f:2" for f in files}}}
    if step:
        r["step"] = step
    return r


def write(path: pathlib.Path, recs: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(recs))


def test_a_copy_counts_its_own_record_only(tmp_path):
    """gate_parallel's records/<step>/ holds the copy's whole out/gate_cache: the mirror record it was copied with is
    not boostui's (2.1.0: mirror's record sat in 18 copies)"""
    root = "/mnt/tree"
    mirror = rec(root, ["scripts/emu_mirror.py"], "2026-12-27T06:07:07")
    write(tmp_path / "boostui" / "the_mirror.json", [mirror])
    write(tmp_path / "boostui" / "BOOST.json", [rec(root, ["scripts/emu_boost.py"], "2026-12-27T06:15:31")])
    write(tmp_path / "mirror" / "the_mirror.json", [mirror])
    got = A.load_records([tmp_path], {"the mirror": "mirror"}, {"boostui", "mirror"})
    assert A.rel_inputs(got.own["boostui"]["inputs"]) == {"scripts/emu_boost.py", "scripts/gate_cache.py", "@BUILD"}
    assert "scripts/emu_mirror.py" in A.rel_inputs(got.own["mirror"]["inputs"])


def test_a_flat_folder_maps_by_step_then_by_name(tmp_path):
    write(tmp_path / "anything.json", [rec("/t", ["scripts/a.py"], "2026-12-27T01:00:00", step="noexits")])
    write(tmp_path / "the_mirror.json", [rec("/t", ["scripts/b.py"], "2026-12-27T01:00:00")])
    write(tmp_path / "nobody.json", [rec("/t", ["scripts/c.py"], "2026-12-27T01:00:00")])
    got = A.load_records([tmp_path], {"the mirror": "mirror"}, {"mirror", "noexits"})
    assert set(got.own) == {"mirror", "noexits"}
    assert any("nobody" in n for n in got.notes)


def test_parse_hunks_keeps_the_head_side_lines():
    diff = "@@ -10,2 +12,3 @@ int vc_one_voice(int ty)\n-a\n+b\n+c\n+d\n@@ -40 +44,0 @@\n-gone\n"
    hs = A.parse_hunks(diff)
    assert (hs[0].start, hs[0].count, hs[0].context) == (12, 3, "int vc_one_voice(int ty)")
    assert hs[0].lines == ("a", "b", "c", "d")
    assert list(A.hunk_lines(hs[1])) == [44]


def test_changed_symbols_are_the_firmwares_own_names():
    got = M.changed_symbols("csrc/x.c", ["int vc_one_voice(int ty)"],
                            ["static int snapshot(void)", "#define SOUND_AT(t) (KIT + 52u)", "        .globl  wish_type_load_stub",
                             "return mk2_type(t);"])
    assert {"vc_one_voice", "SOUND_AT", "wish_type_load_stub"} <= got
    assert "snapshot" not in got and "return" not in got


M5 = '''
def step_chords(init):
    return 1


def helper():
    return 2


def main():
    p.add_argument("--steps", default="chords,wipe,garbage")
    steps = set()
    if "chords" in steps:
        out = step_chords(1)
    if "wipe" in steps:
        out = 3
'''
GROUPS = 'GROUPS = (("wipe",), ("chords", "garbage"))\n'


def test_sharc_parts_and_runner_blocks():
    assert M.sharc_parts(GROUPS, M5) == {"sharc:wipe": ["wipe"], "sharc:chords+garbage": ["chords", "garbage"]}
    blocks = M.m5_blocks(M5)
    owner = {ln: b for s, e, b in blocks for ln in range(s, e + 1)}
    assert owner[line_of(M5, "return 1")] == {"chords"}
    assert owner[line_of(M5, "out = 3")] == {"wipe"}
    assert line_of(M5, "return 2") not in owner             # a helper: the runner's shared core


def test_static_closure_follows_scripts_not_dnfw():
    files = {"scripts/emu_a.py": "import emu_b\nfrom dnfw.mnm import machines\n",
             "scripts/emu_b.py": "import importlib\nX = importlib.import_module('emu_c')\n",
             "scripts/emu_c.py": "import dnfw.perc.program\n",
             "src/dnfw/mnm/machines.py": "import emu_never\n", "src/dnfw/perc/program.py": ""}
    scripts, mods = M.harness_closure(["scripts/emu_a.py"], files.get, files.__contains__)
    assert scripts == {"scripts/emu_a.py", "scripts/emu_b.py", "scripts/emu_c.py"}
    assert mods == {"src/dnfw/mnm/machines.py", "src/dnfw/perc/program.py"}


def test_firmware_tiers_and_the_broad_ones():
    ids = [f"s{k}" for k in range(20)] + ["mirror", "noexits"]
    text = {i: "csrc/sampler/rec.c" for i in ids[:19]}          # 19 of 22 name rec.c: broad
    text.update({"s19": "", "mirror": "SOUND_AT, SOUND_BYTES = 0x3C, 0x167 # csrc/wishes/wish.h",
                 "noexits": "the JANK row (csrc/livectl/jank.c)"})
    smap = A.StepMap(ids, [], {}, {}, {}, {}, text)
    out, loud = A.firmware_hits(["csrc/livectl/jank.c", "csrc/sampler/rec.c", "csrc/wishes/types.S"], None, None, smap)
    assert out["noexits"] == {"file": {"csrc/livectl/jank.c"}}
    assert out["mirror"] == {"area": {"csrc/wishes/"}}
    assert any("csrc/sampler/rec.c (file) is named by the harness of 19 steps" in x for x in loud)
    assert "s0" not in out


HISTORY = {"07c7a4ad": "mirror", "8ec29577": "paralive", "fda40dd7": "noexits", "a951deb3": "flexcore"}


def have(rev: str) -> bool:
    return subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", rev + "^{commit}"],
                          capture_output=True).returncode == 0


@pytest.mark.parametrize("commit,step", sorted(HISTORY.items()))
def test_the_2_1_0_stale_tests_come_out_of_their_commit(commit, step, capsys):
    """each of 2.1.0's stale tests is named by the commit that made it stale, from the static map alone (the reuse
    records of that night are not in the tree)"""
    assert have(commit), f"{commit} is not in this repository's history"
    A.main([commit, "--no-records", "--json"])
    got = json.loads(capsys.readouterr().out)
    assert step in got["run"], got["steps"].get(step)
