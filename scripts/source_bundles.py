"""The Wishes builder page's SOURCE bundles: main and every other branch of the GitHub repository, NOT CLEARED.

    python3 scripts/source_bundles.py OUTDIR [--remote origin] [--ref REF ...]
    python3 scripts/source_bundles.py --check OUTDIR

The User, 2026-12-04: "for the wished builder, add the option, with a warning to build from main, and branches";
which branches: "Branches pushed to GitHub". The wishes-pages workflow fetches the tip of every branch of the
repository (refs/remotes/origin/*) and runs this on each deploy, so the list is made afresh every time: a branch
deleted on GitHub is gone from the next run, nothing is kept. Nothing local goes public by itself: only what the User
pushed is listed.

A source bundle is the tree's own code, not a traced build: no Elektron file is read here (the workflow has none), so
nothing is built and there is no sha256 to clear. It zips, from the branch's commit (git objects, not a checkout):
src/dnfw/** (as dnfw/...), csrc/** (as _root/csrc/..., which builder-worker.js copies beside the code, where the tree
has it), tools/patcher/dn2patch.py and scripts/noboot.py: everything the tree's own build reads, as
scripts/wishes_bundle.py's traced zip holds a part of. A branch without those files (e.g. `builds`) is left out.
csrc's links into the Multitone kit (csrc/multitone, mtdata, devtest and four headers, into third_party/multitone;
2026-12-13) are followed: the zip holds their files, read at the submodule commit the branch pins, under the links'
paths. A link that leads elsewhere, or a pin the submodule cannot give, leaves the branch out.

OUTDIR/src/sources.json (main first, then the branches, newest commit first), one row each:

    {"source": "main" | "branch", "branch", "commit" (40 hex), "date" (the commit's), "mod_version" (its VERSION),
     "os": "1.12", "zip": "src/<dir>/code-<zip sha 12>.zip", "zip_sha256", "inputs", "dn2_sha256"}

No row has a "sha256", a "gate" or a "test": the page (site/builder.html, wishes-verdict.js verdictSource) shows the
build's own sha256 as NOT CLEARED, offers no Save, and installs it into a Multitone slot only. --check refuses any
other row, a zip that is missing or not the one listed, and a path outside OUTDIR/src.
"""

from __future__ import annotations

import hashlib
import io
import json
import pathlib
import posixpath
import re
import subprocess
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAMP = (2026, 1, 1, 0, 0, 0)
# Elektron's Digitone II OS 1.12 .syx (src/dnfw/safety.py, measured 2026-11-07): the page checks the user's file
DN2_OS112_SHA256 = "7e5b8a733d4ab1fdf7e5d22757f7d8eddaa3cbf71d0858874a791844c02ceb35"
# the four stock files (the build passes the Monomachine OS whenever it is given: a build without MNM machines ignores it)
INPUTS = ["dn2", "dt2", "md", "mnm"]
OS = "1.12"
SOURCE_KEYS = ("source", "branch", "commit", "date", "mod_version", "os", "zip", "zip_sha256", "inputs", "dn2_sha256")
# tree path -> zip path; a tree without the REQUIRED ones is not a Wishes source
PREFIXES = {"src/dnfw/": "dnfw/", "csrc/": "_root/csrc/"}
FILES = {"tools/patcher/dn2patch.py": "dn2patch.py", "scripts/noboot.py": "noboot.py"}
REQUIRED = ("src/dnfw/__init__.py", "tools/patcher/dn2patch.py", "scripts/noboot.py", "VERSION")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
VERSION_RE = re.compile(r"^[0-9A-Za-z.+-]{1,32}$")
BRANCH_RE = re.compile(r"^[\x21-\x7e]{1,200}$")       # printable ASCII, no space (git refs may hold no space)


def git(*args: str, data: bytes | None = None, repo: pathlib.Path = ROOT) -> bytes:
    r = subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True, check=False)
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout


def remote_branches(remote: str) -> dict[str, str]:
    """every branch the remote's tracking refs hold (refs/remotes/REMOTE/*, its HEAD left out) -> {branch: ref}"""
    out = git("for-each-ref", "--format=%(refname)", f"refs/remotes/{remote}/").decode().split()
    pre = f"refs/remotes/{remote}/"
    return {r[len(pre):]: r for r in out if r[len(pre):] != "HEAD"}


def named_refs(refs: list[str], remote: str) -> dict[str, str]:
    """--ref REF ...: a local branch, a remote's branch or a commit -> {branch name: ref}"""
    out = {}
    for ref in refs:
        name = ref
        for pre in ("refs/heads/", f"refs/remotes/{remote}/", f"{remote}/"):
            if name.startswith(pre):
                name = name[len(pre):]
                break
        out[name] = ref
    return out


def _ls(commit: str, paths: list[str], repo: pathlib.Path = ROOT) -> list[tuple[str, str, str]]:
    """the commit's entries under PATHS, recursively -> [(mode, sha, path)]"""
    listing = git("ls-tree", "-r", "-z", "--full-tree", commit, "--", *paths, repo=repo)
    out = []
    for entry in listing.decode("utf-8", errors="surrogateescape").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            mode, _kind, sha = meta.split()
            out.append((mode, sha, path))
    return out


def _blobs(wanted: list[tuple[str, str]], repo: pathlib.Path = ROOT) -> dict[str, bytes]:
    """[(path, blob sha)] -> {path: bytes}, one `git cat-file --batch` ("<sha> blob <size>\\n<bytes>\\n" each)"""
    if not wanted:
        return {}
    raw = git("cat-file", "--batch", data="".join(f"{sha}\n" for _, sha in wanted).encode(), repo=repo)
    files, at = {}, 0
    for path, sha in wanted:
        nl = raw.index(b"\n", at)
        head = raw[at:nl].split()
        if len(head) != 3 or head[0].decode() != sha or head[1] != b"blob":
            raise RuntimeError(f"git cat-file: unexpected answer for {path}")
        size = int(head[2])
        files[path] = raw[nl + 1:nl + 1 + size]
        at = nl + 1 + size + 1
    return files


def _kept(path: str) -> bool:
    return "__pycache__" not in path.split("/") and not path.endswith(".pyc")


def _submodule_repo(sub: str, sha: str) -> pathlib.Path:
    """the checkout of the submodule at SUB, holding its commit SHA (fetched from its remote if it lacks it, as the
    pages workflow's shallow checkout does for a branch with another pin)"""
    repo = ROOT / sub
    if not (repo / ".git").exists():
        raise RuntimeError(f"{sub}: the submodule is not checked out (git submodule update --init {sub})")
    try:
        git("cat-file", "-e", f"{sha}^{{commit}}", repo=repo)
    except RuntimeError:
        git("fetch", "--no-tags", "--depth=1", "origin", sha, repo=repo)
        git("cat-file", "-e", f"{sha}^{{commit}}", repo=repo)
    return repo


def _linked(commit: str, links: list[tuple[str, str]]) -> dict[str, bytes]:
    """2026-12-13 (the Multitone kit, b66d4af3): csrc's links (csrc/multitone, mtdata, devtest; four headers) point into
    the submodule third_party/multitone. Each link's files, read at the submodule commit THIS commit pins, under the
    link's own path (as the tree's build reads them through the link). A link that leads anywhere but into a pinned
    submodule, a link inside the kit, or a commit the submodule cannot give: the branch is left out (never zipped
    without the kit's C)"""
    if not links:
        return {}
    pins = {path: sha for mode, sha, path in _ls(commit, ["third_party"]) if mode == "160000"}
    targets = _blobs(links)
    files: dict[str, bytes] = {}
    for link, _sha in links:
        to = posixpath.normpath(posixpath.join(posixpath.dirname(link), targets[link].decode()))
        sub = next((s for s in pins if to.startswith(s + "/")), None)
        if sub is None or to.startswith("../"):
            raise RuntimeError(f"{link} -> {to}: a link that does not lead into a pinned submodule")
        repo = _submodule_repo(sub, pins[sub])
        inner = to[len(sub) + 1:]
        entries = _ls(pins[sub], [inner], repo=repo)
        if not entries:
            raise RuntimeError(f"{link} -> {to}: nothing there at {sub} {pins[sub][:12]}")
        wanted = []
        for mode, sha, path in entries:
            if mode not in ("100644", "100755"):
                raise RuntimeError(f"{link}: {sub}/{path} is not a plain file ({mode})")
            if _kept(path):
                wanted.append((link + path[len(inner):], sha))
        files.update(_blobs(wanted, repo=repo))
    return files


def tree_files(commit: str) -> dict[str, bytes]:
    """the commit's files under PREFIXES and FILES -> {tree path: bytes}: regular files, and (2026-12-13) what csrc's
    links into the Multitone kit lead to (_linked); no submodule otherwise"""
    paths = list(PREFIXES) + list(FILES) + ["VERSION"]
    wanted: list[tuple[str, str]] = []
    links: list[tuple[str, str]] = []
    for mode, sha, path in _ls(commit, [p.rstrip("/") for p in paths]):
        if mode == "120000" and path.startswith("csrc/"):
            links.append((path, sha))
        elif mode in ("100644", "100755") and _kept(path):
            wanted.append((path, sha))
    if not wanted:
        return {}
    files = _blobs(wanted)
    for path, data in _linked(commit, links).items():
        if path in files:
            raise RuntimeError(f"{path}: both a file of the tree and a file through a link")
        files[path] = data
    return files


def zip_of(files: dict[str, bytes]) -> bytes:
    """the code zip, as builder-worker.js unpacks it (fixed time stamps, sorted: the same tree gives the same bytes)"""
    entries = {}
    for path, data in files.items():
        if path in FILES:
            entries[FILES[path]] = data
            continue
        for pre, to in PREFIXES.items():
            if path.startswith(pre):
                entries[to + path[len(pre):]] = data
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(entries):
            z.writestr(zipfile.ZipInfo(name, STAMP), entries[name], compress_type=zipfile.ZIP_DEFLATED)
    return buf.getvalue()


def folder_names(branches: list[str]) -> dict[str, str]:
    """a folder name for each branch: its name with anything but [A-Za-z0-9._-] as "-"; two names that meet get the
    first 8 hex of their name's sha256 after it"""
    slug = {b: re.sub(r"[^A-Za-z0-9._-]+", "-", b).strip("-.") or "branch" for b in branches}
    seen: dict[str, int] = {}
    for s in slug.values():
        seen[s] = seen.get(s, 0) + 1
    return {b: s if seen[s] == 1 else f"{s}-{hashlib.sha256(b.encode()).hexdigest()[:8]}" for b, s in slug.items()}


def bundle(branch: str, ref: str, folder: str, outdir: pathlib.Path) -> tuple[dict | None, str]:
    """-> (its row, what was done) or (None, why it was left out)"""
    if not BRANCH_RE.match(branch):
        return None, "a branch name this page does not show"
    commit = git("rev-parse", "--verify", f"{ref}^{{commit}}").decode().strip()
    date = git("log", "-1", "--format=%cI", commit).decode().strip()
    files = tree_files(commit)
    missing = [p for p in REQUIRED if p not in files]
    if missing:
        return None, f"not a Wishes source tree (no {', '.join(missing)})"
    mod_version = files.pop("VERSION").decode("utf-8", errors="replace").strip()
    if not VERSION_RE.match(mod_version):
        return None, f"its VERSION is not a version ({mod_version[:40]!r})"
    zbytes = zip_of(files)
    zsha = hashlib.sha256(zbytes).hexdigest()
    rel = f"src/{folder}/code-{zsha[:12]}.zip"
    (outdir / rel).parent.mkdir(parents=True, exist_ok=True)
    (outdir / rel).write_bytes(zbytes)
    row = {"source": "main" if branch == "main" else "branch", "branch": branch, "commit": commit, "date": date,
           "mod_version": mod_version, "os": OS, "zip": rel, "zip_sha256": zsha, "inputs": list(INPUTS),
           "dn2_sha256": DN2_OS112_SHA256}
    return row, f"{commit[:12]} ({date}), {len(files)} files, {len(zbytes):,} bytes"


def make(outdir: pathlib.Path, refs: dict[str, str]) -> int:
    src = outdir / "src"
    if src.exists():
        # made afresh every run: a deleted branch's bundle never stays (only this script writes OUTDIR/src)
        for p in sorted(src.rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
    src.mkdir(parents=True, exist_ok=True)
    names = folder_names(sorted(refs))
    rows = []
    for branch in sorted(refs):
        try:
            row, said = bundle(branch, refs[branch], names[branch], outdir)
        except RuntimeError as e:
            row, said = None, str(e)
        print(f"source_bundles: {branch}: {said if row else 'left out: ' + said}")
        if row:
            rows.append(row)
    rows.sort(key=lambda r: r["date"], reverse=True)
    rows.sort(key=lambda r: r["source"] != "main")          # main first, then the branches, newest commit first
    (src / "sources.json").write_text(json.dumps(rows, indent=1) + "\n")
    print(f"source_bundles: {len(rows)} source(s) in {src / 'sources.json'} (NOT CLEARED: no Save on the page)")
    return 0


def check(outdir: pathlib.Path) -> int:
    """the rows are source rows in this format and nothing else (no sha256, gate or test: nothing that could pass for a
    cleared build), every zip is under OUTDIR/src and is the one listed"""
    man = outdir / "src" / "sources.json"
    if not man.is_file():
        print(f"no {man}: no source listed")
        return 0
    rows = json.loads(man.read_text())
    bad = [] if isinstance(rows, list) else ["sources.json is not a list"]
    seen = set()
    for row in rows if isinstance(rows, list) else []:
        what = f"source {row.get('branch') if isinstance(row, dict) else row!r}"
        if not isinstance(row, dict) or set(row) != set(SOURCE_KEYS):
            bad.append(f"{what}: not a source row ({', '.join(SOURCE_KEYS)})")
            continue
        zp = str(row["zip"])
        ok = (row["source"] == ("main" if row["branch"] == "main" else "branch") and BRANCH_RE.match(str(row["branch"]))
              and HEX40.match(str(row["commit"])) and VERSION_RE.match(str(row["mod_version"])) and row["os"] == OS
              and row["inputs"] == INPUTS and row["dn2_sha256"] == DN2_OS112_SHA256 and HEX64.match(str(row["zip_sha256"]))
              and zp.startswith("src/") and ".." not in zp.split("/") and row["branch"] not in seen)
        if not ok:
            bad.append(f"{what}: a field is not what a source row holds")
            continue
        seen.add(row["branch"])
        z = outdir / zp
        if not z.is_file() or hashlib.sha256(z.read_bytes()).hexdigest() != row["zip_sha256"]:
            bad.append(f"{what}: its zip is missing or not the one listed")
    for b in bad:
        print("REFUSED: " + b)
    if not bad:
        print(f"{man}: {len(rows)} source row(s), every zip the one listed, none marked cleared")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--check"] and len(argv) == 2:
        return check(pathlib.Path(argv[1]))
    remote, refs, rest = "origin", [], []
    it = iter(argv)
    for a in it:
        if a == "--remote":
            remote = next(it, "")
        elif a == "--ref":
            refs.append(next(it, ""))
        else:
            rest.append(a)
    if len(rest) != 1 or not remote or "" in refs:
        print(__doc__)
        return 2
    found = named_refs(refs, remote) if refs else remote_branches(remote)
    if not found:
        print(f"source_bundles: no branch found (refs/remotes/{remote}/*: fetch them first); none listed")
    return make(pathlib.Path(rest[0]), found)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
