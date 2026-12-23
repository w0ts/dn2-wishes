#!/usr/bin/env python3
"""Copy dn2-wishes' machine costs and heavy-machine stars into design/machine_costs.json (the app embeds it).

Every list the DN2 stars (msel.c_header): the machines ("m"), FILTER 1's types ("f"), the INSERT types ("i"), FILTER 2's
TYPEs ("f2"), and the lampised wide machines by their word ("w": 0x80000000 | owner << 9 | machine; a wide machine whose
word has no cost gets the star on the DN2, csrc/msel/mgenie.c).

The rule, the costs and the final set are wishes' own (dnfw.waverider.msel star_costs / stars, docs/design/dsp-load/
plugins.md 7.1), asked from its code, so the app shows the stars the DN2 shows: "NAME*" when 16 voices of a machine do
not fit. A cost of null is a machine nobody has measured that wishes counts as over; a machine not in the file has no star.

    python3 tools/sync_costs.py [path/to/a/dn2-wishes/checkout]     (reads it only, writes nothing there)

wishes' modules read two Elektron OS files of the User's when they are imported: give MD_OS_BIN and MNM_OS, as its builds do, and a python with numpy
(dn2-wishes' .venv).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ASK = """
import json
from dnfw.waverider import msel
sc = msel.star_costs()
c = sc["m"]
kinds = {k: {"cost": {str(t): v for t, v in sorted(sc[k].items())}, "stars": sorted(msel.stars(sc[k]))} for k in ("f", "i", "f2", "w")}
print(json.dumps({"budget": msel.STAR_BUDGET, "voices": msel.STAR_VOICES, "cost": c, "stars": sorted(msel.stars(c)), "kinds": kinds}))
"""


def main() -> int:
    wishes = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "dn2-wishes").resolve()
    env = {**os.environ, "PYTHONPATH": str(wishes / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    r = subprocess.run([sys.executable, "-c", ASK], cwd=wishes, env=env, capture_output=True, text=True)
    if r.returncode:
        print(f"{wishes}: star_costs() failed\n{r.stderr}", file=sys.stderr)
        return 1
    t = json.loads(r.stdout.splitlines()[-1])
    git = lambda *a: subprocess.run(["git", "-C", str(wishes), *a], capture_output=True, text=True).stdout.strip()
    rev = git("log", "-1", "--format=%h %cs") + (", with uncommitted changes" if git("status", "--porcelain", "--", "src") else "")
    doc = {"source": f"dn2-wishes dnfw.waverider.msel star_costs(), stars() ({rev})", "star_budget": t["budget"],
           "star_voices": t["voices"], "stars": t["stars"],
           "cost": {k: t["cost"][k] for k in sorted(t["cost"], key=int)}, "kinds": t["kinds"]}
    out = Path(__file__).resolve().parents[1] / "design/machine_costs.json"
    out.write_text(json.dumps(doc, indent=1) + "\n")
    more = ", ".join(f"{k} {v['stars']}" for k, v in t["kinds"].items())
    print(f"{out}: {len(doc['cost'])} machine types, stars on {doc['stars']}; {more} ({rev})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
