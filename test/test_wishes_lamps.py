"""A release's lamps on the Wishes builder page (scripts/wishes_lamps.py; wishes_bundle.py and --check-site use it; the
page's half is site/wishes-lamps.js on Multitone's multitone-lamps.js).

The rule under test (ABI 1.0, plugins.md 12): a release's lamps are ABI lamps needing the lamp ABI of the build they come
with. Each lamp's header (+40), the tree's lamp ABI record and the cleared build's gate record must agree or nothing is
written; the site check refuses a 2.0 row without lamps, a lamp file that is not the one listed, or one for another ABI."""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import pathlib
import re
import struct
import sys
import zipfile
import zlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHA = "bc9018e3280e263140246a4f372f8ca116cc7f865432ba5e77801645fa9aaece"


def _load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def WL():
    return _load("wishes_lamps", ROOT / "scripts" / "wishes_lamps.py")


@pytest.fixture(scope="module")
def WB():
    return _load("wishes_bundle", ROOT / "scripts" / "wishes_bundle.py")


def lamp(lid: str, abi: str | int, name: str = "", body: bytes = b"\x01\x00\x00\x00" * 8, version=(0, 3)) -> bytes:
    """a lamp file's bytes, header as dnfw.waverider.lamp.pack writes it: ABI "X.Y" (format 2, key 0), or a keyed one (int)"""
    head = bytearray(64)
    keyed = isinstance(abi, int)
    struct.pack_into("<IHH", head, 0, 0x504D4C57, 1 if keyed else 2, 64)
    head[8:8 + len(lid)] = lid.encode()
    struct.pack_into("<HH", head, 16, *version)
    nm = (name or lid.upper())[:12].encode()
    head[20:20 + len(nm)] = nm
    if keyed:
        struct.pack_into("<I", head, 36, abi)
    else:
        a, b = (int(x) for x in abi.split("."))
        struct.pack_into("<II", head, 36, 0, a << 16 | b)
    struct.pack_into("<III", head, 44, 64 + len(body), zlib.crc32(body), 0)
    struct.pack_into("<I", head, 52, zlib.crc32(bytes(head[:52])))
    return bytes(head) + body


def test_the_header_is_checked_as_the_dn2_checks_it(WL):
    good = lamp("wishes", "1.0", "WISHES")
    assert WL.header(good) == {"id": "wishes", "name": "WISHES", "version": "0.3.0", "key": 0, "abi": "1.0", "bytes": len(good)}
    assert WL.header(lamp("wishes", 0x89E6BE3E))["abi"] is None                 # a keyed lamp names no ABI
    for bad, why in ((good[:-1], "cut short"), (good[:60], "not a lamp file"), (good[:-1] + b"\x07", "a CRC failed"),
                     (b"XXXX" + good[4:], "not a lamp file")):
        with pytest.raises(WL.LampError, match=why):
            WL.header(bad)


def test_the_one_abi_must_agree(WL):
    heads = [{"id": "a", "key": 0, "abi": "1.0"}, {"id": "b", "key": 0, "abi": "1.0"}]
    assert WL.abi_problems(heads, "1.0", None) == [] and WL.abi_problems(heads, "1.0", "1.0") == []
    assert WL.abi_problems(heads, "1.1", None)[0] == "a: needs lamp ABI 1.0, the tree's is 1.1"
    assert "the gate record's lamp ABI" in WL.abi_problems(heads, "1.0", "1.1")[0]
    assert "not an ABI lamp" in WL.abi_problems([{"id": "k", "key": 5, "abi": None}], "1.0", None)[0]
    assert WL.fits("1.2", "1.2") and not WL.fits("1.0", "1.2") and not WL.fits("1.3", "1.2") and not WL.fits("1.0", "2.0")


def test_the_gate_records_abi_is_its_abi_verdicts(WL):
    rec = {"gates": {"abi": "PASS: lamp ABI 1.0, base key 0x89e6be3e, the imports, ...: the record's last entry"}}
    assert WL.record_abi(rec) == "1.0"
    assert WL.record_abi({"gates": {"abi": "FAIL: lamp ABI 1.0"}}) is None
    assert WL.record_abi({"gates": {}}) is None and WL.record_abi(None) is None


def test_the_abi_record_gives_the_trees_abi(WL):
    assert WL.tree_abi() == json.loads(WL.ABI_RECORD.read_text())["versions"][-1]["version"]


def test_the_release_lists_every_shipped_lamp_once_and_fits_the_library(WL):
    ids = [lid for lid, _ in WL.RELEASE_LAMPS]
    assert ids[0] == "wishes" and ids[1].startswith("fm") and "digikit" in ids and len(set(ids)) == len(ids) <= WL.LIB_LAMPS_MAX
    import ast
    tree = ast.parse((ROOT / "tools" / "dn2lamps.py").read_text())
    cmds = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "add_argument"
                and n.args and getattr(n.args[0], "value", "") == "command")
    choices = next(k.value for k in cmds.keywords if k.arg == "choices")
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    known = {e.value for e in choices.elts if isinstance(e, ast.Constant)} | {f"pack-{i}" for i in T.SPLIT_IDS}
    assert all(cmd in known for _, cmd in WL.RELEASE_LAMPS)
    assert not any("test" in cmd or "poolfill" in cmd or "trxsd" in cmd or "rect" in cmd for _, cmd in WL.RELEASE_LAMPS)


def test_every_release_lamp_has_a_name_and_a_line_of_what_it_adds(WL):
    """(the User, 2026-12-24) the page shows each lamp's name (12 characters at most, lamp.py) and what it adds: RIFT TEST
    and RIFT TEST 2 are RIFT 1 and RIFT 2, WISHES is WISHES SYNTH"""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    names = {lid: T.lamp_name(T.PACK_IDS[cmd]) for lid, cmd in WL.RELEASE_LAMPS}
    assert names["wishes"] == "WISHES SYNTH" and names["rift16" if "rift16" in names else "riftx"].startswith("RIFT")
    assert all(0 < len(n) <= 12 and n.isascii() and "TEST" not in n for n in names.values()), names
    adds = {lid: T.lamp_adds(lid) for lid, _ in WL.RELEASE_LAMPS}
    assert adds["terrain"] == "1 machine: TERRAIN"
    assert adds["wish-ins"].startswith("11 inserts: RECT, ") and adds["md"] == "MACHINEDRUM and TRX-SD"
    assert all(a and "\n" not in a for a in adds.values()), adds


def test_each_lamps_short16_is_the_firmwares_steady_star(WL):
    """(2.1, the User 2026-12-26: users pick the 16-voice-ready lamps) a lamp's info "short16" names, as its "adds" line
    does, exactly its machines with the SYN overview's steady star (dnfw.load.ovstar, never a list kept by hand)"""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    from dnfw.engines.machines import RIFT_TYPES
    from dnfw.load import ovstar as OS
    star = OS.steady()
    for lid, _ in WL.RELEASE_LAMPS:
        short, adds = T.lamp_short16(lid), T.lamp_adds(lid)
        listed = adds.split(": ", 1)[-1].split(", ")
        assert all(n in listed for n in short), (lid, short, adds)
    rift = [n for lid in ("rift", "rift2") for n in T.lamp_short16(lid)]
    assert set(rift) == {RIFT_TYPES[ty] for ty in star if ty in RIFT_TYPES}
    split = [n for lid in T.split_lamps() for n in T.lamp_short16(lid)]
    assert set(rift) <= set(split)
    assert T.lamp_short16("wish-ins") == [] and T.lamp_short16("wish-fx") == []


def test_the_split_lamps_follow_the_star_table(WL):
    """(2.1, the User 2026-12-26) FM+ and RIFT in 16-voice lamps and starred ones ("RIFT*", "FM+*"), from the steady star
    (dnfw.load.ovstar) at build time: a starred lamp holds only starred machines, the others none; names of 12 characters
    at most; each lamp fits one lamp file"""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    from dnfw.load import ovstar as OS
    star = OS.steady()
    for lid, (name, fam, units) in T.split_lamps().items():
        types = {ty for u, ty in T._family_units(fam) if u in units}
        assert 0 < len(name) <= 12 and name.isascii(), name
        assert (types <= star) if "*" in name else not types & star, (lid, name, units)
        assert len(T.pack_split(lid)) <= T.L.FILE_MAX


def test_every_split_machine_type_lives_in_exactly_one_21_lamp(WL):
    """(2.1) a machine keeps its type when its lamp is split, so an old project finds its machine: every type of the 2.0
    lamps dn2mk2, rift and rift2 is in exactly one of the release's lamps, read from the lamp files themselves"""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    from dnfw.waverider import lamp as L
    old = [c.type for b in (T.pack_wishes((), "dn2mk2"), T.pack_rift("rift"), T.pack_rift("rift2")) for c in L.contents(b)]
    where: dict[int, list[str]] = {}
    for lid, _cmd in WL.RELEASE_LAMPS:
        if lid in T.SPLIT_IDS or lid in ("wishes", "md"):
            for c in L.contents(T.pack_split(lid) if lid in T.SPLIT_IDS else {"wishes": T.pack_wishes, "md": T.pack_md}[lid]()):
                where.setdefault(c.type, []).append(lid)
    assert len(old) == len(set(old)) == 13
    assert {ty: len(where.get(ty, [])) for ty in old} == {ty: 1 for ty in old}, where


def test_a_lamp_files_contents_are_read_from_its_bytes(WL):
    """(2.1, the User 2026-12-26: see what is in a lamp before installing it) dnfw.waverider.lamp.contents reads each
    description of this release's lamp files (the Manager and the builder page read them the same way): kind, type and
    the name the DN2 shows; star16 is the steady-star machines among them; a file cut short is refused"""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    from dnfw.load import ovstar as OS
    from dnfw.waverider import lamp as L
    md = L.contents(T.pack_md())
    assert [(c.kind, c.type, c.name) for c in md] == [(2, 5, "MD"), (2, 58, "TRX-SD")]
    ins = L.contents(T.pack_ins())
    assert ins and all(c.kind == 1 and 1 <= len(c.name) <= 4 for c in ins)
    star = OS.steady()
    for lid in T.split_lamps():
        data = T.pack_split(lid)
        got = L.contents(data)
        assert got and all(c.kind in (2, 3) for c in got)
        assert T.lamp_star16(data) == [c.name for c in got if c.type in star]
    with pytest.raises(ValueError):
        L.contents(T.pack_md()[:200])
    with pytest.raises(ValueError):
        L.contents(b"\0" * 64)


def _packed(tmp: pathlib.Path, key: str | int, ids=("wishes", "md"), info: bool = True) -> dict:
    tmp.mkdir(parents=True, exist_ok=True)
    out = {}
    for lid in ids:
        p = tmp / f"{lid}.lamp"
        p.write_bytes(lamp(lid, key))
        out[lid] = p
    if info:
        (tmp / "wishes.lamp.info.json").write_text(json.dumps({"id": "wishes", "name": "W", "adds": "7 machines: A, B", "notes": "n",
                                                               "license": "AGPL-3.0-or-later",
                                                               "source": "https://example.invalid/src"}))
    return out


def test_publish_writes_the_lamps_and_the_row_fields(WL, tmp_path):
    key = WL.tree_abi()
    rel = tmp_path / "site" / "v2.0.0"
    f = WL.publish(_packed(tmp_path / "p", key), rel, "2.0.0", {"gates": {"abi": f"PASS: lamp ABI {key}, base key 0x1"}})
    assert f["lamp_abi"] == key and [e["id"] for e in f["lamps"]] == ["wishes", "md"]
    w = f["lamps"][0]
    data = (tmp_path / "site" / w["file"]).read_bytes()
    assert w["file"].startswith("v2.0.0/lamps/wishes-") and w["sha256"] == hashlib.sha256(data).hexdigest()
    assert w["info"] == {"adds": "7 machines: A, B", "notes": "n", "license": "AGPL-3.0-or-later", "source": "https://example.invalid/src"}
    assert "info" not in f["lamps"][1]
    assert WL.check_row(tmp_path / "site", {"release": "2.0.0", **f}) == []


@pytest.mark.parametrize("case", ["lamp abi", "keyed lamp", "gate abi", "wrong id"])
def test_publish_refuses_and_writes_nothing(WL, tmp_path, case):
    key = WL.tree_abi()
    packed = _packed(tmp_path / "p", {"lamp abi": "1.99", "keyed lamp": 0x89E6BE3E}.get(case, key))
    if case == "wrong id":
        packed["md"].write_bytes(lamp("rift", key))
    rec = {"gates": {"abi": f"PASS: lamp ABI {'1.98' if case == 'gate abi' else key}"}}
    with pytest.raises(WL.LampError):
        WL.publish(packed, tmp_path / "v2.0.0", "2.0.0", rec)
    assert not (tmp_path / "v2.0.0").exists()


def test_a_packers_refusal_names_the_lamp(WL, tmp_path):
    with pytest.raises(WL.LampError, match="nope"):
        WL.pack_release(tmp_path, (("nope", "pack-nope"),))


def _site(tmp: pathlib.Path, release: str, lamps: dict | None) -> pathlib.Path:
    """a wishes/ folder with one cleared row (test_wishes_builder's shape), and LAMPS' fields"""
    out = tmp / "wishes"
    rel = out / f"v{release}"
    rel.mkdir(parents=True)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("dn2patch.py", "x = 1\n")
    zb = buf.getvalue()
    (rel / "code-0123456789ab.zip").write_bytes(zb)
    gate = f"v{release}/DN2wishes_v{release}.syx.gate.json"
    (out / gate).write_text(json.dumps({"build": "x.syx", "sha256": SHA, "date": "d",
                                        "gates": {"preflight": "PASS: ok", "unit": "PASS: 1 passed"}}))
    row = {"release": release, "mod_version": release, "os": "1.12", "file": f"DN2wishes_v{release}.syx", "sha256": SHA,
           "gate": gate, "zip": f"v{release}/code-0123456789ab.zip", "zip_sha256": hashlib.sha256(zb).hexdigest(),
           "inputs": ["dn2", "dt2", "md"], "dn2_sha256": "0" * 64, "budgets": {}, **(lamps or {})}
    (out / "wishes.json").write_text(json.dumps([row]))
    return out


def test_the_site_check_wants_the_lamps_from_2_0(WB, WL, tmp_path):
    assert WB.check_site(_site(tmp_path / "a", "1.1.0", None)) == 0          # 1.x: no lamps
    assert WB.check_site(_site(tmp_path / "b", "2.0.0", None)) == 1          # 2.0 without them
    key = WL.tree_abi()
    out = tmp_path / "c" / "wishes"
    f = WL.publish(_packed(tmp_path / "pc", key), out / "v2.0.0", "2.0.0", None)
    shutil_site = _site(tmp_path / "c2", "2.0.0", f)
    for e in f["lamps"]:                                                     # the lamp files beside the row
        (shutil_site / e["file"]).parent.mkdir(parents=True, exist_ok=True)
        (shutil_site / e["file"]).write_bytes((out / e["file"]).read_bytes())
    assert WB.check_site(shutil_site) == 0


def test_the_site_check_refuses_a_lamp_not_the_one_listed(WL, tmp_path):
    key = WL.tree_abi()
    out = tmp_path / "wishes"
    f = WL.publish(_packed(tmp_path / "p", key), out / "v2.0.0", "2.0.0", None)
    row = {"release": "2.0.0", **f}
    assert WL.check_row(out, row) == []
    other = json.loads(json.dumps(row))
    other["lamp_abi"] = "1.99"
    assert "needing lamp ABI" in WL.check_row(out, other)[0]
    tam = out / f["lamps"][1]["file"]
    tam.write_bytes(tam.read_bytes()[:-1] + b"\x09")
    assert "not the one listed" in WL.check_row(out, row)[0]
    dup = {"release": "2.0.0", "lamp_abi": f["lamp_abi"], "lamps": [f["lamps"][0], f["lamps"][0]]}
    assert "distinct ids" in WL.check_row(out, dup)[0]
    assert "go together" in WL.check_row(out, {"release": "2.0.0", "lamps": []})[0]


def test_a_row_of_two_number_versions_still_checks(WL, tmp_path):
    """the rows before 2.1 say "0.1" (the header's u16, u16 then): the file's 0.1.0 is that version"""
    key = WL.tree_abi()
    out = tmp_path / "wishes"
    f = WL.publish(_packed(tmp_path / "p", key), out / "v2.0.0", "2.0.0", None)
    assert f["lamps"][0]["version"] == "0.3.0"
    old = json.loads(json.dumps({"release": "2.0.0", **f}))
    old["lamps"][0]["version"] = "0.3"
    assert WL.check_row(out, old) == []
    old["lamps"][0]["version"] = "0.4"
    assert "the row says wishes 0.4" in WL.check_row(out, old)[0]
    assert WL.same_version("0.1", "0.1.0") and not WL.same_version("1.1", "1.1.1")


def test_a_lamp_changed_at_the_same_version_wants_its_build_raised(WL):
    """(2.1, the User: the build "we increment when we update the lamp for the same abi version") two rows with one id
    and one version need the same bytes; 2.0.1's lamps, 2.0.0's byte for byte, pass"""
    def row(rel, ver, sha):
        return {"release": rel, "lamps": [{"id": "wishes", "version": ver, "sha256": sha}]}
    assert WL.check_builds([row("2.0.1", "0.1", "a"), row("2.0.0", "0.1", "a")]) == []
    assert WL.check_builds([row("2.1.1", "1.1.1", "b"), row("2.1.0", "1.1.0", "a")]) == []
    bad = WL.check_builds([row("2.1.1", "1.1.0", "b"), row("2.1.0", "1.1.0", "a")])
    assert len(bad) == 1 and "v2.1.1 wishes 1.1.0: other bytes than v2.1.0's" in bad[0] and "raise its build" in bad[0]
    assert WL.check_builds([row("2.0.1", "0.1.0", "b"), row("2.0.0", "0.1", "a")]) != []    # "0.1" is "0.1.0"


def test_the_published_rows_pass_the_build_rule(WL):
    rows = json.loads((ROOT / "wishes" / "wishes.json").read_text())
    assert WL.check_builds(rows) == []


def test_a_local_bundle_goes_on_without_lamps_and_a_release_is_refused(WB, tmp_path, capsys):
    WB.LAMPS_PACKED.update(packed=None, err="the bench is missing")
    assert WB.lamp_fields(tmp_path, "2.0.0", None, loose=True) == {}
    assert "WARNING: no lamps" in capsys.readouterr().out
    assert WB.lamp_fields(tmp_path, "2.0.0", None, loose=False) is None
    assert "REFUSED: the release's lamps: the bench is missing" in capsys.readouterr().out


def test_the_page_step_against_a_model_dn2():
    """site/wishes-lamps.js on mt/multitone-lamps.js against a model DN2 that restarts (scripts/web_lamps_step_check.mjs)"""
    import shutil
    import subprocess
    if not shutil.which("node"):
        pytest.skip("no node")
    r = subprocess.run(["node", str(ROOT / "scripts" / "web_lamps_step_check.mjs")], capture_output=True, text=True,
                       timeout=120, check=False)
    rep = json.loads(r.stdout)
    bad = [f"{c['name']}: {c['detail']}" for c in rep["checks"] if not c["ok"]]
    assert not bad and r.returncode == 0 and len(rep["checks"]) >= 11, bad


def test_the_builder_page_carries_the_lamp_step():
    page = (ROOT / "site" / "builder.html").read_text(encoding="utf-8")
    assert page.index('<script src="mt/multitone-lamps.js"></script>') < page.index('<script src="wishes-lamps.js"></script>')
    for k in ("boot", "lamps", "check"):
        assert f'<li data-k="{k}" hidden>' in page
    assert "WishesLamps.run(" in page and 'id="iLampsGo"' in page
    site = json.loads((ROOT / "site.json").read_text())
    assert any("site/wishes-lamps.js" in (b.get("copy") or []) for b in site["build"])
    assert (ROOT / "site" / "manager.html").read_text().index("mt/multitone-lamps.js") < (ROOT / "site" / "manager.html").read_text().index("include:lamps")


def test_the_manager_gives_the_lamps_tab_its_releases():
    """(2026-12-25) Multitone's Lamps tab groups the lamps by the Wishes versions of each lamp ABI and adds a release's
    lamps: Wishes' manager.html gives it wishes.json's rows and fetchLamps (each file checked) before the part loads"""
    page = (ROOT / "site" / "manager.html").read_text(encoding="utf-8")
    at = [page.index(s) for s in ('<script src="mt/multitone-lamps.js"></script>', '<script src="wishes-lamps.js"></script>',
                                  "window.WishesLampReleases = {", "<!-- include:lamps -->")]
    assert at == sorted(at)
    assert 'fetch("wishes/wishes.json"' in page and 'WishesLamps.fetchLamps(row, "wishes/"' in page
    rows = json.loads((ROOT / "wishes" / "wishes.json").read_text())
    assert all(re.fullmatch(r"[1-9]\d*\.\d+", r["lamp_abi"]) for r in rows if r.get("lamps")), "a row with lamps names its lamp ABI"


def test_the_pages_read_a_lamp_files_contents_as_python_does(tmp_path):
    """(2.1) Multitone's DN2Lamps.contents (mt/multitone-lamps.js: the Manager's Lamps tab, the builder page) reads this
    release's split lamp files and the md lamp exactly as dnfw.waverider.lamp.contents does: kind, type, name, wide word"""
    import shutil
    import subprocess
    if not shutil.which("node"):
        pytest.skip("no node")
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps as T
    from dnfw.waverider import lamp as L
    files = {lid: T.pack_split(lid) for lid in T.split_lamps()} | {"md": T.pack_md(), "wish-ins": T.pack_ins()}
    for lid, data in files.items():
        (tmp_path / f"{lid}.lamp").write_bytes(data)
    js = ("const M = require(process.argv[1]), fs = require('fs'), out = {};"
          "for (const f of process.argv.slice(2)) { const b = new Uint8Array(fs.readFileSync(f));"
          " out[f.split('/').pop().replace(/\\.lamp$/, '')] = M.DN2Lamps.contents(b); }"
          "console.log(JSON.stringify(out));")
    lib = ROOT / "third_party" / "multitone" / "site" / "multitone-lamps.js"
    r = subprocess.run(["node", "-e", js, str(lib), *(str(tmp_path / f"{lid}.lamp") for lid in files)],
                       capture_output=True, text=True, timeout=60, check=True)
    got = json.loads(r.stdout)
    kinds = {1: "insert", 2: "machine", 3: "machine", 4: "wide machine"}
    for lid, data in files.items():
        want = [{"kind": kinds[c.kind], "type": c.type, "name": c.name, "word": c.word} for c in L.contents(data)]
        assert got[lid] == want, lid
