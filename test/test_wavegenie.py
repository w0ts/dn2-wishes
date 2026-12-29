"""(2.2) the Waverider genie (dnfw.wavegenie): its vendored v0.10 model and tables, its page, its unit's text, its step."""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from dnfw.wavegenie import genie as G  # noqa: E402
from dnfw.wavegenie import lamp as WL  # noqa: E402
from dnfw.wavegenie.v010 import factory  # noqa: E402

V010_TABLES_SHA = "c3ef580d6da38855ab3001d9fbda48d4248a06e7add70dd54ea45c2f70a8d6fd"   # the v0.10 build's DDR tables


def test_the_vendored_files_are_v010_s() -> None:
    """every file NOTICE.md lists: unchanged ones by their sha256, the two changed ones by their one import line"""
    base = ROOT / "src/dnfw/wavegenie/v010"
    rows = re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \| (no|one import line.*) \|$", (base / "NOTICE.md").read_text(), re.M)
    assert len(rows) == 7
    for name, sha, changed in rows:
        data = (base / name).read_bytes()
        if changed == "no":
            assert hashlib.sha256(data).hexdigest() == sha, name
        else:
            back = data.replace(b"from ...wavetable import", b"from ..wavetable import")
            assert back != data and hashlib.sha256(back).hexdigest() == sha, name


def test_the_tables_are_the_v010_build_s() -> None:
    """the const area's tables, the guard samples left out, are the v0.10 build's 147,456 B; each row's guard its first"""
    c = G.const_bytes()
    tabs = c[G.C_TAB:]
    assert len(tabs) == G.TABLES * G.TABLE_BYTES and len(c) == G.CONST_BYTES
    rows = [tabs[k:k + G.ROW] for k in range(0, len(tabs), G.ROW)]
    assert all(r[-2:] == r[:2] for r in rows)
    assert hashlib.sha256(b"".join(r[:-2] for r in rows)).hexdigest() == V010_TABLES_SHA
    assert G.TABLE_NAMES == tuple(n.strip() for n in factory.names()) and len(G.TABLE_NAMES) == 9


def test_the_page() -> None:
    """14 knobs on v0.10's pages, each on its own wide record; the choices fall on their names; the description packs"""
    from dnfw.engines.machines import WIDE_RECORD_MAP
    from dnfw.waverider import lampdesc as LDS
    labels = [k.label for k in G.KNOBS]
    assert labels == ["TUNE", "LEV", "POS", "TBL", "RATE", "MPOS", "MLEV", "MOVE", "DETN", "LEV", "POS", "TBL", "MPOS", "MLEV"]
    slots = [k.slot for k in G.KNOBS]
    assert slots == list(range(25, 39)) and all(s in WIDE_RECORD_MAP for s in slots)
    for k in G.KNOBS:
        n = len(k.choices)
        if n:
            assert min((k.default * n) >> 7, n - 1) == 0
            assert all(min((G.choice_middle(i, n) * n) >> 7, n - 1) == i for i in range(n))
    d = WL.desc3()
    assert len(d.knobs) == 14 and len(WL.NAME) <= 6 and len(WL.SHORT) <= 3
    assert len(LDS.pack_wide(d, WL.OWNER, WL.MACHINE)) > 0


def test_the_unit_text() -> None:
    """one return, no CALL or RTS; only the registers the genie contract lets a genie change; the 16-bit loads M4 only
    (selas's Type 3b form), never among a DO body's last two instructions"""
    text = G.text()
    code = [ln.split("//")[0].strip() for ln in text.splitlines()]
    code = [c for c in code if c and not c.startswith(".") and not c.endswith(":")]
    assert sum("JUMP (M14, I12)" in c for c in code) == 1
    assert not any(re.match(r"(IF \w+ )?(CALL|RTS)\b", c) for c in code)
    regs = set(re.findall(r"\b([IM]\d+)\b", " ".join(code)))
    assert regs <= {"I0", "I1", "I2", "I3", "I4", "I5", "I12", "M3", "M4", "M6", "M14"}, regs
    assert all("DM(M4, I" in c for c in code if "(SWSE)" in c)
    body = text.split("UNTIL LCE;")[1].split("\n")
    last = next(n for n, ln in enumerate(body) if ln.endswith(":"))
    tail = [ln for ln in body[last - 1:last + 2] if ln.strip() and not ln.endswith(":")]
    assert not any("SWSE" in ln for ln in tail)
    refs = [int(h, 16) for h in re.findall(r"= (0x9[01][0-9a-f]{6});", text)]
    assert refs and all(0x90000000 <= r < 0x90000000 + 16 * G.STRIDE or 0x91000000 <= r < 0x91000000 + G.CONST_BYTES for r in refs)


def test_the_voice_words_fit() -> None:
    assert max(G.V.values()) + 4 <= G.STRIDE and max(v for k, v in G.V.items() if k in ("ph1", "gp2")) < 4 * G.STATE_WORDS
    assert struct.calcsize(f"<{G.POINTS + 1}h") == G.ROW


def test_the_gate_step_and_the_release() -> None:
    gate = (ROOT / "scripts/ship_gate.py").read_text()
    assert '("waverider", "the Waverider genie' in gate
    assert '"scripts/waverider_genie_check.py", "gate", "--digikit"' in gate
    assert "waverider" in json.loads((ROOT / "scripts/gate_times.json").read_text())["steps"]
    import wishes_lamps as W
    assert ("waverid", "pack-waverider") in W.RELEASE_GROUPS
    reg = (ROOT / "third_party/multitone/registry/lamps.txt").read_text()
    assert re.search(r"^0x2008 \| waverid +\| w0ts \|", reg, re.M)


def _semis_text(w: int) -> str:
    """the model of wv_text.c's semis: the word / 256 - 64, whole ones as "+12", a fine part in tenths, rounded"""
    d = (w & 0xFFFF) - 0x4000
    a = abs(d)
    sign = "" if d == 0 else ("-" if d < 0 else "+")
    if not a & 0xFF:
        return f"{sign}{a >> 8}"
    t = (a * 10 + 128) >> 8
    return f"{sign}{t // 10}.{t % 10}"


def test_the_cf_text_module_on_the_host(tmp_path: pathlib.Path) -> None:
    """csrc/wavegenie/wv_text.c with its generated header, built for the host: the claim of Waverider's word only, TUNE
    and DETN in semitones for every word 0..0xFFFF (7 characters at most), 0 for every other knob and machine"""
    import shutil
    import subprocess

    import pytest
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    shutil.copyfile(WL.CF_SRC, tmp_path / "wv_text.c")
    (tmp_path / "wv_text_gen.h").write_text(WL.cf_header(), encoding="utf-8")
    (tmp_path / "buf.h").write_text("extern char wv_buf[16];\n", encoding="utf-8")
    (tmp_path / "drive.c").write_text(
        '#include <stdio.h>\n#include <string.h>\nint wv_text(int, int, int, int);\nchar wv_buf[16];\n'
        'int main(void) {\n  char *b = wv_buf;\n'
        '  printf("claim %d %d\\n", wv_text((int)WV, -1, -1, 0), wv_text((int)WV + 1, -1, -1, 0));\n'
        '  for (int j = 0; j < 14; j++) { memset(b, 0x55, sizeof wv_buf); int r = wv_text((int)WV, j, 0x4000, 0);'
        ' printf("knob %d %d\\n", j, r); }\n'
        '  for (int w = 0; w < 0x10000; w++) { memset(b, 0x55, sizeof wv_buf); wv_text((int)WV, TJ, w, 0);'
        ' printf("%s\\n", b); }\n  return 0;\n}\n', encoding="utf-8")
    word = re.search(r"#define WV_WORD (0x[0-9a-f]+)u", WL.cf_header()).group(1)
    tj = re.search(r"#define WV_J_TUNE (\d+)", WL.cf_header()).group(1)
    exe = tmp_path / "drive"
    r = subprocess.run([cc, "-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-DWV_OUT(o)=(wv_buf + (o))",
                        "-include", str(tmp_path / "buf.h"), f"-DWV={word}u", f"-DTJ={tj}", "-I", str(tmp_path),
                        str(tmp_path / "drive.c"), str(tmp_path / "wv_text.c"), "-o", str(exe)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    lines = subprocess.run([str(exe)], capture_output=True, text=True, check=True).stdout.splitlines()
    assert lines[0] == "claim 1 0"
    labels = [k.label for k in G.KNOBS]
    assert lines[1:15] == [f"knob {j} {int(labels[j] in ('TUNE', 'DETN'))}" for j in range(14)]
    got = lines[15:]
    assert got == [_semis_text(w) for w in range(0x10000)]
    assert max(len(s) for s in got) <= 7 and (got[0x4000], got[0x4C00], got[0x3B00], got[0x4080]) == ("0", "+12", "-5", "+0.5")
