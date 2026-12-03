"""v0.39: the mod's own version (owner, 2026-11-02): one file, `VERSION` at the repository's
root (e.g. `0.39`), read when a build is composed. Each release bumps that file only.

It is shown on the instrument in two places, both drawn by our code: a small label, `MOD
0.39`, over the start-up animation's last (holding) frame (dnfw.bootanim.label_chunk, the
stamp's ANZL path: s!Rwa²'s frames stay as he drew them), and `MOD v0.39` under the two
stores at the sample browser's top (csrc/sampler/smp_page.c, MOD_VERSION from the C
renderer's header). Elektron's own OS version string is never touched (Transfer and the
updater read it).

A build without the file, or with anything but DIGITS.DIGITS (or DIGITS.DIGITS.DIGITS, a release
on an upstream base, e.g. 0.62.5: the User, 2026-11-19) in it, fails.

2026-11-26 (the User: "can you wishes builds always include version and date please ?"): the date too, the source
commit's (never the wall clock, so a rebuild is byte for byte): `MOD_DATE` beside `MOD_VERSION`, compiled into the C
chunk with it (csrc/multitone/guestbar.c: the build's name for Multitone's slot list and boot screen). 2026-11-28 (the
User: the guest's boot screen line 2, "0.76.1 yyyy-mm-dd"): the full date, `YYYY-MM-DD` (it was MM-DD); `MOD_MMDD`
keeps the slot-list name as it was ("WISHES 0.76.1 11-28").
scripts/gen_waverider_code.py takes it from DNFW_MOD_DATE or the tree's HEAD commit and records it in
waverider_code.json ("mod_date"); its --check compiles with the recorded date.
"""

from __future__ import annotations

import os
import pathlib
import re
import subprocess

FILE = pathlib.Path(__file__).resolve().parents[2] / "VERSION"


class VersionError(ValueError):
    """VERSION is missing or not DIGITS.DIGITS[.DIGITS]"""


def mod_version() -> str:
    try:
        text = FILE.read_text(encoding="ascii")
    except (OSError, UnicodeDecodeError) as e:
        raise VersionError(f"{FILE}: the mod's version file cannot be read ({e}): the build needs it") from None
    v = text.strip()
    if not re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}(\.[0-9]{1,3})?", v) or text not in (v, v + "\n"):
        raise VersionError(f"{FILE}: {text!r} is not a version like 0.39 or 0.62.5 (one line, digits and dots)")
    return v


DATE_ENV = "DNFW_MOD_DATE"


def mod_date() -> str:
    """the source commit's date, YYYY-MM-DD: DNFW_MOD_DATE when set (the code generator's --check sets the recorded
    one), else the date of the tree's HEAD commit (git)"""
    v = os.environ.get(DATE_ENV)
    if v is None:
        try:
            v = subprocess.run(["git", "-C", str(FILE.parent), "log", "-1", "--format=%cd", "--date=format:%Y-%m-%d"],
                               capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError) as e:
            raise VersionError(f"no source date: set {DATE_ENV}=YYYY-MM-DD (the source commit's date) or run in the git "
                               f"tree ({e})") from None
    if not re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])", v):
        raise VersionError(f"source date {v!r} is not YYYY-MM-DD")
    return v


def c_define() -> str:
    """the C renderer's header lines (dnfw.waverider.coldfire.compose)"""
    d = mod_date()
    return f'#define MOD_VERSION "{mod_version()}"\n#define MOD_DATE "{d}"\n#define MOD_MMDD "{d[5:]}"\n'
