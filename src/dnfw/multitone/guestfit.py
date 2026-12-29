"""Does a build fit a Multitone slot, as stage 1 and the installer check it? (the User, 2026-12-12: from Wishes 1.1.0
on, Wishes ships only as a Multitone guest; docs/design/multitone/multiboot.md, "guests leave the 2 MiB USB limit")

A guest is never received by stock's USB OS upgrade, so the 2 MiB of that buffer (dnfw.safety.USB_UPGRADE_BUFFER,
docs/research/os-file/usb-upgrade-limit.md) does not bind it. What binds it is what the installer sends and what
stage 1 takes:

- the kit's installer (scripts/mt_cli.py install) refuses a container over its span in the SPI NOR (NOR_SPAN; a
  format v1 slot, the container staged whole, only up to mt_slot.V1_ROOM), then builds the format v2 slot with
  scripts/mt_slot.py slot_v2: section 3 unpacked by stage 1's own bounded depacker (depack.S, into at most
  MT1_IMG_MAX), then the container's other bytes as ranges;
- stage 1 stages a guest in its RAM window (mt.h MT_WIN..MT_WIN_END), split in two (s1.h): the unpacked MAIN OS
  at MT1_IMG_AT, up to MT1_IMG_MAX (5 MiB since stage 1 1.3.0; 4 MiB until 1.2.x), and the container's staged bytes
  (a v2 slot's ranges) at MT1_CONT_AT, up to MT1_CONT_MAX (2 MiB - 64 KiB since 1.3.0; 3 MiB - 64 KiB before).
  These two are what bind a guest (the Multitone session, which owns stage 1, 2026-12-12);
- the receiver (csrc/multitone/guestrx.c, BEGIN2) and stage 1 (stage1.c) refuse a slot that fails
  csrc/multitone/s1.h mt1_slot2_room: the unpacked MAIN OS within MT_IMG_MIN..MT1_IMG_MAX, 1..MT1_RANGES ranges,
  their padded bytes within MT1_V2_ROOM (MT1_CONT_MAX - 512), each range's offset and length inside
  MT_CONT_HI - MT_CONT_LO (mt.h: the SPI NOR's OS container, which binds a flashed OS; for a guest it is only
  this sanity bound on the offsets, far above what the staging room allows).

The limits are read from the C headers here (limits()), never written down a second time; kit_drift() says where
the kit's own constants (scripts/mt_slot.py, scripts/mt_cli.py) differ from them. measure() runs the kit's layout
(mt_slot.slot_v2) and its copy of mt1_slot2_room (mt_slot.room) on the build.

target() says which bound a build answers to: a build whose MAIN OS carries one MTFW descriptor of a registry line
other than 0 (Wishes: line 3) is a Multitone guest; a build with none (stock, upstream's mods) or line 0 (Multitone
stage 1, which IS flashed) is a flashed OS, and keeps the 2 MiB bound.
"""
from __future__ import annotations

import ast
import functools
import importlib.util
import operator
import pathlib
import re
import sys
from dataclasses import dataclass

ROOT = pathlib.Path(__file__).resolve().parents[3]
HEADERS = (ROOT / "csrc" / "multitone" / "mt.h", ROOT / "csrc" / "multitone" / "s1.h")
KIT = ROOT / "scripts" / "mt_slot.py"
KIT_CLI = ROOT / "scripts" / "mt_cli.py"
ELE3 = b"ELE3"
# the names the guest check reads from the headers
NAMES = ("MT_WIN", "MT_WIN_END", "MT1_IMG_AT", "MT1_IMG_MAX", "MT1_CONT_AT", "MT1_CONT_MAX", "MT1_V2_ROOM",
         "MT_IMG_MIN", "MT_CONT_LO", "MT_CONT_HI", "MT_RANGES")
GUEST, OS = "guest", "os"

_DEFINE = re.compile(r"^\s*#\s*define\s+([A-Z0-9_]+)\s+(.+?)\s*(?:/\*.*)?$")
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.LShift: operator.lshift,
        ast.RShift: operator.rshift, ast.BitAnd: operator.and_, ast.BitOr: operator.or_}


class LimitsError(ValueError):
    """the headers do not give a limit the guest check needs"""


def _eval(expr: str, defs: dict[str, str], seen: tuple[str, ...]) -> int:
    """a #define's value: integer literals (a u/U suffix), other defines, + - * << >> & | ~ and parentheses"""
    text = re.sub(r"\b(0[xX][0-9a-fA-F]+|\d+)[uU]?[lL]*\b", r"\1", expr)

    def ev(node) -> int:
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return node.value
        if isinstance(node, ast.Name):
            return value(node.id, defs, seen)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right)) & 0xFFFFFFFF
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Invert):
            return ~ev(node.operand) & 0xFFFFFFFF
        raise LimitsError(f"cannot evaluate {expr!r}")
    try:
        return ev(ast.parse(text, mode="eval"))
    except SyntaxError as e:
        raise LimitsError(f"cannot evaluate {expr!r}: {e}") from e


def value(name: str, defs: dict[str, str], seen: tuple[str, ...] = ()) -> int:
    if name in seen:
        raise LimitsError(f"{name} is defined through itself")
    if name not in defs:
        raise LimitsError(f"{name} is not defined in {', '.join(p.name for p in HEADERS)}")
    return _eval(defs[name], defs, seen + (name,))


def defines(paths=HEADERS) -> dict[str, str]:
    """every object-like #define of PATHS (function-like ones and #if branches are left out: none of NAMES is one)"""
    out: dict[str, str] = {}
    for p in paths:
        for line in pathlib.Path(p).read_text(encoding="utf-8").splitlines():
            m = _DEFINE.match(line)
            if m and "(" not in m.group(1) and not line.split(m.group(1), 1)[1].startswith("("):
                out.setdefault(m.group(1), m.group(2))
    return out


@functools.lru_cache(maxsize=None)
def limits() -> dict[str, int]:
    """NAMES -> their values, from csrc/multitone/mt.h and s1.h (LimitsError when a header or a name is missing)"""
    try:
        defs = defines()
    except OSError as e:
        raise LimitsError(f"the stage 1 headers are not readable: {e}") from e
    return {n: value(n, defs) for n in NAMES}


def window_errors(L: dict[str, int]) -> list[str]:
    """the staging split as s1.h lays it out: the image part, then the container part, both inside the window"""
    bad = []
    if L["MT1_IMG_AT"] < L["MT_WIN"] or L["MT1_IMG_AT"] + L["MT1_IMG_MAX"] > L["MT1_CONT_AT"]:
        bad.append(f"the image part {L['MT1_IMG_AT']:#x}+{L['MT1_IMG_MAX']:#x} is not below the container part "
                   f"{L['MT1_CONT_AT']:#x} inside the window from {L['MT_WIN']:#x}")
    if L["MT1_CONT_AT"] + L["MT1_CONT_MAX"] > L["MT_WIN_END"]:
        bad.append(f"the container part {L['MT1_CONT_AT']:#x}+{L['MT1_CONT_MAX']:#x} runs past the window's end "
                   f"{L['MT_WIN_END']:#x}")
    if L["MT1_V2_ROOM"] > L["MT1_CONT_MAX"]:
        bad.append(f"MT1_V2_ROOM {L['MT1_V2_ROOM']:#x} is over MT1_CONT_MAX {L['MT1_CONT_MAX']:#x}")
    return bad


def _load(path: pathlib.Path, name: str):
    """PATH as a module: the one already imported as NAME when it is that file, else a private copy (never put under
    NAME: a different module of that name stays as it is)"""
    have = sys.modules.get(name)
    if have is not None and getattr(have, "__file__", None) and pathlib.Path(have.__file__).resolve() == path.resolve():
        return have
    name = f"_dnfw_guestfit_{name}"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise LimitsError(f"the kit is not readable: {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                   # (before it runs: its dataclasses look their module up there)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:                    # the kit's own failure, named: the check then fails, it never passes silently
        sys.modules.pop(name, None)
        raise LimitsError(f"the kit {path.name} does not load: {type(e).__name__}: {e}") from e
    return mod


@functools.lru_cache(maxsize=None)
def kit():
    """scripts/mt_slot.py: the slot layout the kit's installer (scripts/mt_cli.py) sends"""
    return _load(KIT, "mt_slot")


def kit_drift() -> list[str]:
    """where the kit's constants differ from the headers' (an empty list: they agree)"""
    L, k = limits(), kit()
    want = {"IMG_MIN": L["MT_IMG_MIN"], "IMG_MAX": L["MT1_IMG_MAX"], "CONT_MAX": L["MT1_CONT_MAX"],
            "V1_ROOM": L["MT1_CONT_MAX"] - 512, "V2_ROOM": L["MT1_V2_ROOM"],
            "NOR_SPAN": L["MT_CONT_HI"] - L["MT_CONT_LO"], "RANGES": L["MT_RANGES"]}
    return [f"mt_slot.{n} {getattr(k, n, None)!r}, the headers {v!r}" for n, v in want.items()
            if getattr(k, n, None) != v]


def container_of(built_bytes: bytes) -> bytes:
    """a firmware file -> its OS container from its ELE3 magic, as the kit's installer reads it (mt_slot.container)"""
    from ..firmware.load import load
    raw = load(built_bytes).raw_container
    at = raw.find(ELE3)
    if at < 0:
        raise ValueError("no ELE3 container in the file")
    return bytes(raw[at:])


@dataclass(frozen=True)
class Identity:
    number: int
    brand: str
    name: str


def identity(built_bytes: bytes) -> Identity | None:
    """the build's one MTFW descriptor (dnfw.multitone.identity), None when it carries none or more than one"""
    from ..firmware.load import load
    from .identity import find
    sec = load(built_bytes).container.find(3)
    img = sec.unpack() if sec is not None else None
    if not img:
        return None
    good, _bad = find(img)
    if len(good) != 1:
        return None
    i = good[0][1].identity
    return Identity(i.number, i.brand, i.name)


def target(built_bytes: bytes) -> str:
    """GUEST for a build that carries a registry line other than 0 (a Multitone guest), else OS"""
    i = identity(built_bytes)
    return GUEST if i is not None and i.number != 0 else OS


@dataclass(frozen=True)
class Fit:
    """the build as the installer sends it and stage 1 takes it"""
    container_len: int
    img_len: int | None                       # section 3 unpacked by stage 1's bounds (None: it does not unpack)
    ranges: tuple[tuple[int, int, int], ...]  # (offset in the container, length, CRC-32), as BEGIN2 sends them
    staged: int                               # mt1_slot2_room's result: the ranges' padded bytes (0: refused)
    payload_len: int
    error: str = ""                           # why the kit refused the slot ("" when it built it)


def measure(built_bytes: bytes) -> Fit:
    """the build's container as the kit reads it -> measure_container"""
    return measure_container(container_of(built_bytes))


def measure_container(c: bytes) -> Fit:
    """an OS container (from its ELE3 magic) -> its v2 slot (mt_slot.slot_v2) and mt1_slot2_room's answer on it"""
    k = kit()
    found = k.main_os(c)
    img = k.depack(found[0], k.IMG_MAX) if found is not None else None
    img_len = len(img) if img is not None else None
    try:
        s = k.slot_v2(c)
    except ValueError as e:
        return Fit(len(c), img_len, (), 0, 0, str(e))
    return Fit(len(c), s.img_len, tuple(s.ranges), k.room(s.img_len, s.ranges, s.length), s.length)
