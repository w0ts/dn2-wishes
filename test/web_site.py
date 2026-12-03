"""The laid-out preview site, served as the User opens it, for the headless page checks (test_web_manager_tabs.py,
test_web_one_mode.py, test_web_flash.py): scripts/make_site.sh OUT --preview, then python's http.server on a port the OS picks (never a
reserved one), and the node + Chrome checks of scripts/web_cdp.mjs."""
from __future__ import annotations

import contextlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import threading
from collections.abc import Iterator

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def build_site(out: pathlib.Path) -> pathlib.Path:
    r = subprocess.run(["bash", str(ROOT / "scripts" / "make_site.sh"), str(out), "--preview"],
                       capture_output=True, text=True, timeout=600, check=False)
    assert r.returncode == 0, r.stderr
    return out


@contextlib.contextmanager
def served(site: pathlib.Path) -> Iterator[str]:
    """-> the site's root URL ("http://127.0.0.1:PORT/") while the server runs"""
    srv = subprocess.Popen([sys.executable, "-u", "-m", "http.server", "0", "--bind", "127.0.0.1", "--directory", str(site)],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        seen: list[str] = []
        m = None
        while m is None and len(seen) < 20:          # (a venv may print its own notes first)
            seen.append(srv.stdout.readline())
            m = re.search(r"port (\d+)", seen[-1])
        assert m, "".join(seen)
        # the server logs every request into that pipe: drain it, or a full pipe (~64 KB) stops the server mid-request
        threading.Thread(target=lambda: [None for _ in srv.stdout], daemon=True).start()
        yield f"http://127.0.0.1:{m.group(1)}/"
    finally:
        srv.terminate()
        srv.wait(timeout=10)


def run_check(script: str | pathlib.Path, *args: str, ignore: tuple[str, ...] = ()) -> dict:
    """runs scripts/SCRIPT (or a path) under node; skips without node or Chrome, fails on any failed check whose name
    does not start with one of IGNORE"""
    if not shutil.which("node"):
        pytest.skip("no node")
    path = script if isinstance(script, pathlib.Path) else ROOT / "scripts" / script
    r = subprocess.run(["node", str(path), *args], capture_output=True, text=True, timeout=180, check=False)
    assert r.stdout, r.stderr
    rep = json.loads(r.stdout)
    if r.returncode == 2:
        pytest.skip(rep.get("skip", "no Chrome"))
    bad = [f"{c['name']}: {c['detail']}" for c in rep["checks"] if not c["ok"] and not c["name"].startswith(ignore)]
    assert not bad and (r.returncode == 0 or ignore), "\n".join(bad) or r.stderr
    return rep
