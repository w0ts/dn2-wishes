"""gate_stage1.py --jobs N (2026-11-26, the User: "speed things up"): the emulator steps run N at once, longest first,
and the gate's verdicts are still printed in its own order; any failure fails the gate. Fake steps, no emulator."""
import ast
import hashlib
import importlib
import json
import pathlib
import subprocess
import sys
import threading
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

G = importlib.import_module("gate_stage1")    # (scripts/ is not a package: its path first)


def _judge(rc: int, out: str) -> tuple[bool, str]:
    return rc == 0, out.strip() or "ok"


def _step(name: str, *, after: str | None = None, files: tuple = ()) -> G.Step:
    return G.Step(name, ("fake", name) + files, _judge, after=after)


class Fake:
    """run(): each step sleeps a given time and exits with a given code; records when each ran"""

    def __init__(self, sleep: dict, rc: dict | None = None):
        self.sleep, self.rc = sleep, rc or {}
        self.started: list[str] = []
        self.running = 0
        self.most = 0
        self.lock = threading.Lock()
        self.env: dict[str, dict] = {}

    def __call__(self, name, cmd, timeout=7200, env=None):
        with self.lock:
            self.started.append(name)
            self.running += 1
            self.most = max(self.most, self.running)
            self.env[name] = dict(env or {})
        time.sleep(self.sleep.get(name, 0.01))
        with self.lock:
            self.running -= 1
        return self.rc.get(name, 0), f"{name} done"


class Gate:
    def __init__(self):
        self.lines: list[str] = []

    def __call__(self, name, ok, detail, halt=True):
        self.lines.append(f"[{'PASS' if ok else 'FAIL'}] {name}")
        if not ok and halt:
            raise G.Stop(name)


def _names(steps):
    return [s.name for s in steps]


def test_all_pass_in_the_gates_order(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "EXPECT_S", {"a": 1, "b": 50, "c": 10, "d": 30})
    steps = [_step("a"), _step("b"), _step("c"), _step("d")]
    run = Fake({"a": 0.05, "b": 0.3, "c": 0.01, "d": 0.2})      # they finish c, a, d, b
    gate, secs = Gate(), {}
    G.run_parallel(steps, 2, run, gate, secs, tmp_path / "tmp", say=lambda s: None)
    assert gate.lines == [f"[PASS] {n}" for n in "abcd"]          # the gate's order, not the finishing one
    assert [u[0].name for u in G.units_of(steps)] == list("bdca")   # longest first
    assert set(run.started[:2]) == {"b", "d"}                       # (two threads: either may start first)
    assert run.most == 2                                            # never more than --jobs at once
    assert set(secs) == set("abcd")
    tmps = {run.env[n]["TMPDIR"] for n in "abcd"}                   # a TMPDIR of its own each
    assert len(tmps) == 4 and all(pathlib.Path(t).is_dir() for t in tmps)


def test_a_failing_step_fails_the_gate(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "EXPECT_S", {"a": 40, "b": 30, "c": 20, "d": 10, "e": 5})
    steps = [_step(n) for n in "abcde"]
    run = Fake({"a": 0.2, "b": 0.01, "c": 0.01, "d": 0.01, "e": 0.01}, rc={"b": 1})
    gate = Gate()
    with pytest.raises(G.Stop) as e:
        G.run_parallel(steps, 2, run, gate, {}, tmp_path / "tmp", say=lambda s: None)
    assert str(e.value) == "b"                                      # the first failure in the gate's order
    assert [ln.split()[1] for ln in gate.lines] == list("abcde")    # every verdict, in order
    assert "[FAIL] b" in gate.lines
    assert "e" not in run.started                                   # no new launch after the failure
    assert "[FAIL] e" in gate.lines                                 # a step not run fails too


def test_the_failure_reported_is_the_first_in_order(tmp_path, monkeypatch):
    """d fails first in time, b later: the gate names b (its order), and both are FAIL"""
    monkeypatch.setattr(G, "EXPECT_S", {"a": 1, "b": 50, "c": 1, "d": 40})
    steps = [_step(n) for n in "abcd"]
    run = Fake({"b": 0.3, "d": 0.01}, rc={"b": 2, "d": 1})
    gate = Gate()
    with pytest.raises(G.Stop) as e:
        G.run_parallel(steps, 2, run, gate, {}, tmp_path / "tmp", say=lambda s: None)
    assert str(e.value) == "b"
    assert gate.lines[1] == "[FAIL] b" and gate.lines[3] == "[FAIL] d"


def test_a_step_runs_after_the_one_it_needs(tmp_path, monkeypatch):
    monkeypatch.setattr(G, "EXPECT_S", {"rx": 5, "x": 50, "y": 40})
    steps = [_step("rx"), _step("s1:rx-chain", after="rx"), _step("x"), _step("y")]
    run = Fake({"rx": 0.1})
    G.run_parallel(steps, 3, run, Gate(), {}, tmp_path / "tmp", say=lambda s: None)
    assert run.started.index("s1:rx-chain") > run.started.index("rx")


def test_a_failed_dependency_leaves_its_follower_not_run(tmp_path):
    steps = [_step("rx"), _step("s1:rx-chain", after="rx")]
    run = Fake({}, rc={"rx": 1})
    gate = Gate()
    with pytest.raises(G.Stop):
        G.run_parallel(steps, 2, run, gate, {}, tmp_path / "tmp", say=lambda s: None)
    assert gate.lines == ["[FAIL] rx", "[FAIL] s1:rx-chain"] and run.started == ["rx"]


def test_a_step_that_raises_or_times_out_fails(tmp_path):
    def run(name, cmd, timeout=7200, env=None):
        if name == "t":
            raise subprocess.TimeoutExpired(cmd, 1)
        raise OSError("no such program")
    gate = Gate()
    with pytest.raises(G.Stop):
        G.run_parallel([_step("t"), _step("o")], 2, run, gate, {}, tmp_path / "tmp", say=lambda s: None)
    assert gate.lines == ["[FAIL] t", "[FAIL] o"]


def test_two_groups_naming_the_same_file_are_refused(tmp_path):
    work = tmp_path
    card = work / "card_chain.img"
    steps = [_step("s1:chain", files=(card,)), _step("s1:wishes", files=(card,))]
    with pytest.raises(ValueError, match="card_chain.img"):
        G.run_parallel(steps, 2, Fake({}), Gate(), {}, work / "tmp", say=lambda s: None)


def test_serial_stops_at_the_first_failure(tmp_path):
    steps = [_step(n) for n in "abc"]
    run = Fake({}, rc={"b": 1})
    gate = Gate()
    with pytest.raises(G.Stop):
        G.run_serial(steps, run, gate, {})
    assert gate.lines == ["[PASS] a", "[FAIL] b"] and run.started == ["a", "b"]


def test_the_real_steps_name_no_file_twice(tmp_path):
    """the gate's own step list (with a guest): no two groups name the same card, JSON or PNG folder"""
    class A:
        stock, build, guest = tmp_path / "stock.syx", tmp_path / "s1.syx", tmp_path / "w.syx"
    work = tmp_path / "work"
    bdir = work / "build"
    steps = G.emu_steps(A, sys.executable, work, bdir)
    names = _names(steps)
    assert len(names) == len(set(names))
    wsg = [n for n, _ in G.wsguard_parts()]
    assert names[:len(wsg) + 1] == wsg + ["slotchk"] and names[-2:] == ["guest-p8:rpc", "guest-p8:fuzz"]
    assert G.shared_outputs(G.units_of(steps), work, (bdir,)) == []
    chain = next(s for s in steps if s.name == "s1:rx-chain")
    assert chain.after == "rx"


def _literal(path: pathlib.Path, name: str):
    """a module-level tuple's value, read without importing the script (it needs the emulator)"""
    tree = ast.parse(path.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def test_wsguard_is_one_step_per_part(tmp_path):
    """2026-11-26: wsguard split, one process per part (part h one per hostile case); every part of emu_wsguard.py
    is a step, none is left out, each keeps stage 1's arguments and has its own PNG folder and JSON"""
    script = ROOT / "scripts/emu_wsguard.py"
    assert G.WSG_PARTS == _literal(script, "PARTS") and G.WSG_H_CASES == _literal(script, "H_CASES")
    names = [n for n, _ in G.wsguard_parts()]
    assert names == (["wsguard:c", "wsguard:o", "wsguard:i"] + [f"wsguard:h-{k}" for k in G.WSG_H_CASES]
                     + ["wsguard:k", "wsguard:u", "wsguard:s", "wsguard:d", "wsguard:q", "wsguard:r"])

    class A:
        stock, build, guest = tmp_path / "stock.syx", tmp_path / "s1.syx", None
    work = tmp_path / "work"
    steps = [s for s in G.emu_steps(A, sys.executable, work, work / "build") if s.name.startswith("wsguard")]
    assert [s.name for s in steps] == names
    covered_parts, covered_h = set(), set()
    pngs, jsons = set(), set()
    for st in steps:
        cmd = [str(c) for c in st.cmd]
        assert cmd[2:5] == ["scripts/emu_wsguard.py", str(A.stock), str(A.build)]
        for flag, value in (("--symbols", "src/dnfw/mods/multitone_code.json"), ("--switched", "mt1_switches"),
                            ("--member", "mt1_mem")):
            assert cmd[cmd.index(flag) + 1] == value
        part = cmd[cmd.index("--parts") + 1]
        assert part in G.WSG_PARTS and "," not in part
        covered_parts.add(part)
        if part == "h":
            case = cmd[cmd.index("--h-cases") + 1]
            assert case in G.WSG_H_CASES
            covered_h.add(case)
        else:
            assert "--h-cases" not in cmd
        pngs.add(cmd[cmd.index("--png-dir") + 1])
        jsons.add(cmd[cmd.index("--json") + 1])
        assert st.judge is G.judge_checks
    assert covered_parts == set(G.WSG_PARTS) and covered_h == set(G.WSG_H_CASES)
    assert len(pngs) == len(jsons) == len(steps)


def test_a_wsguard_part_failing_fails_the_gate(tmp_path):
    """the gate passes only if every part passes: one failing part (here h's bank read) fails it"""
    class A:
        stock, build, guest = tmp_path / "stock.syx", tmp_path / "s1.syx", None
    steps = [s for s in G.emu_steps(A, sys.executable, tmp_path / "work", tmp_path / "work" / "build")
             if s.name.startswith("wsguard")]
    run = Fake({}, rc={"wsguard:h-bankread": 1})
    gate = Gate()
    with pytest.raises(G.Stop) as e:
        G.run_parallel(steps, 4, run, gate, {}, tmp_path / "work" / "tmp", say=lambda s: None)
    assert str(e.value) == "wsguard:h-bankread" and "[FAIL] wsguard:h-bankread" in gate.lines


def test_the_wsguard_parts_are_timed_from_gate_times():
    times = json.loads((ROOT / "scripts/gate_times.json").read_text())["steps"]
    for name, _ in G.wsguard_parts():
        assert G.expect_s(name) == int(times[name]["expect_s"])
        assert G.peak_gb(name) == float(times[name]["mem_gb"])


def test_run_capture_output_code_and_peak(tmp_path):
    prog = "import sys; b = bytearray(80 * 2**20); b[::4096] = b'x' * len(b[::4096]); print('out'); " \
           "print('err', file=sys.stderr); sys.exit(3)"
    rc, out, peak = G.run_capture([sys.executable, "-S", "-c", prog], tmp_path, None, 60)
    assert rc == 3 and out == "out\nerr\n"
    assert peak >= 80 * 2**20                                       # the child's own peak, not the gate's


def test_run_capture_times_out(tmp_path):
    with pytest.raises(subprocess.TimeoutExpired):
        G.run_capture([sys.executable, "-c", "import time; time.sleep(30)"], tmp_path, None, 0.5)


def test_format_guard_is_one_step_per_case(tmp_path):
    """2026-11-28 (the format guard): every case of emu_multitone_fg.py is a gate step fg:<case>, in its order, each
    with its own card, JSON and PNG; the Wishes guest's cases get --guest; rx-checks runs the receiver's checks"""
    tree = ast.parse((ROOT / "scripts/emu_multitone_fg.py").read_text())
    cases = next(node.value for node in tree.body if isinstance(node, ast.AnnAssign)
                 and getattr(node.target, "id", None) == "CASES")
    assert G.FG_CASES == tuple(k.value for k in cases.keys)

    class A:
        stock, build, guest = tmp_path / "stock.syx", tmp_path / "s1.syx", tmp_path / "w.syx"
    work = tmp_path / "work"
    steps = G.emu_steps(A, sys.executable, work, work / "build")
    fg = [s for s in steps if s.name.startswith("fg:")]
    assert [s.name for s in fg] == [f"fg:{c}" for c in G.FG_CASES]
    cards = set()
    for st in fg:
        cmd = [str(c) for c in st.cmd]
        assert cmd[2:5] == ["scripts/emu_multitone_fg.py", str(A.build), str(A.stock)]
        assert ("--guest" in cmd) == (st.name in ("fg:fg_guest_w", "fg:fg_guest_kept"))
        cards.add(cmd[cmd.index("--card") + 1])
        assert st.judge is G.judge_checks
    assert len(cards) == len(fg)
    rxc = next(s for s in steps if s.name == "rx-checks")
    cmd = [str(c) for c in rxc.cmd]
    assert "--checks" in cmd and cmd[cmd.index("--guest") + 1] == str(A.guest)
    assert G.shared_outputs(G.units_of(steps), work, (work / "build",)) == []


def test_the_111_guests_are_found_by_sha256_and_each_gets_three_steps(tmp_path, monkeypatch):
    """MT111 (2026-12-28): DNFW_GUESTS111's files are matched by sha256 (a renamed file still counts, another file
    does not); each found guest gets s1:g111-<g> (chain2, run 2 on run 1's +Drive), fg:g111-<g> and fg:g111kept-<g>
    on its own file; a missing guest is named"""
    names = sorted(G.GUESTS111.values())
    monkeypatch.setattr(G, "GUESTS111", {hashlib.sha256(n.encode()).hexdigest(): n for n in names})
    (tmp_path / "g").mkdir()
    for n in names[:2]:
        (tmp_path / "g" / f"renamed_{n}.syx").write_bytes(n.encode())
    (tmp_path / "g" / "other.syx").write_bytes(b"other")
    found, missing = G.guests111(str(tmp_path / "g"))
    assert sorted(found) == names[:2] and missing == [names[2]]
    assert G.guests111(None) == ({}, names)

    class A:
        stock, build, guest = tmp_path / "stock.syx", tmp_path / "s1.syx", tmp_path / "w.syx"
    monkeypatch.setenv("DNFW_GUESTS111", str(tmp_path / "g"))
    work = tmp_path / "work"
    steps = {s.name: s for s in G.emu_steps(A, sys.executable, work, work / "build")}
    for n in names[:2]:
        path = str(found[n])
        chain = [str(c) for c in steps[f"s1:g111-{n}"].cmd]
        assert chain[2:4] == ["scripts/emu_multitone_s1.py", str(A.build)] and chain[4] == path
        assert chain[chain.index("--case") + 1] == "chain2" and "--drive2" in chain
        for tag, case in (("g111", "fg_guest_w"), ("g111kept", "fg_guest_kept")):
            cmd = [str(c) for c in steps[f"fg:{tag}-{n}"].cmd]
            assert cmd[cmd.index("--case") + 1] == case and cmd[cmd.index("--guest") + 1] == path
        assert G.expect_s(f"s1:g111-{n}") == 950 and G.expect_s(f"fg:g111kept-{n}") == 900
    assert not [s for s in steps if names[2] in s]
    assert G.shared_outputs(G.units_of(list(steps.values())), work, (work / "build",)) == []


def test_every_emulator_step_runs_under_the_ram_guard(tmp_path):
    """2026-12-12 (the User, "guard + fix"): every emulator step gets the RAM guard and the alias; the quick
    non-emulator checks do not; a guard that cannot run fails the step"""
    rows = tmp_path / "rows.json"
    rows.write_text("[]")
    env, why = G.guard_env("s1:chain", {"PYTHONPATH": "src"}, {"rows": str(rows)}, tmp_path)
    assert why is None and env["DNFW_RAMGUARD"] == str(rows) and env["DNFW_DDR_ALIAS"] == "1"
    assert env["PYTHONPATH"].split(":")[0].endswith("gate_trace") and env["PYTHONPATH"].endswith("src")
    assert env["DNFW_RAMGUARD_LOG"] == str(tmp_path / "s1_chain_ramguard.jsonl")
    for name in G.NOT_EMULATOR:
        assert G.guard_env(name, {}, {"rows": str(rows)}, tmp_path) == ({}, None)
    _, why = G.guard_env("boot", {}, {"error": "ImportError: x"}, tmp_path)
    assert why.startswith(G.GUARD_FAIL)
    own = tmp_path / "own.json"                # a step's own rows (guest-p8): used when they exist, else it fails
    _, why = G.guard_env("guest-p8:rpc", {"DNFW_RAMGUARD": str(own)}, {"rows": str(rows)}, tmp_path)
    assert why.startswith(G.GUARD_FAIL)
    own.write_text("[]")
    env, why = G.guard_env("guest-p8:rpc", {"DNFW_RAMGUARD": str(own)}, {"rows": str(rows)}, tmp_path)
    assert why is None and env["DNFW_RAMGUARD"] == str(own)


def test_a_ram_guard_failure_fails_a_passing_step(tmp_path):
    def run(name, cmd, timeout=7200, env=None):
        return 0, "PASS every check\nCODEGUARD FAIL: 1 write(s) changed a chunk"
    ok, detail, _ = G.execute(_step("s"), run)
    assert not ok and detail.startswith("CODEGUARD FAIL")
