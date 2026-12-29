"""The preflight: what a build must be before it may be written, let alone flashed.

`verify` asks whether an image is *well formed*: checksums, padding, signature.
This asks whether it is *safe for this project to hand to an instrument*, which
is a narrower thing, decided by what can and cannot be undone.

What can always be undone is MAIN OS (section 3) and the DSP program
(section 7): if either is wrong, the instrument still reaches the Early
Start-up Menu, and recovery re-flashes stock over DIN MIDI. That works because
recovery is run by the **bootstrap**, section 2, which is the one part of the
image that must never change: a damaged bootstrap takes the recovery route
with it (`docs/research/os-file/bootstrap.md`, `docs/guides/process/flashing.md`). The updater (4), the build
metadata (5) and the Outbox 8 firmware (8) have no reason to change either.

So, as rules:

1. The input is stock Digitone II OS 1.12 or 1.11, by the hash of every section
   of that version (1.11 only until the port, docs/design/system/os112-port.md). Each mod then
   refuses a version it was not made for by its own stock-bytes guards.
2. The build has exactly stock's sections, in stock's order, with stock's
   product, version and build string (a different version string could make
   the device decide its bootstrap needs upgrading).
3. Every section other than 3 and 7 is byte-identical to stock.
4. The DSP program fits the buffers MAIN OS uploads it through: stored size at
   most 1 MiB, unpacked size at most 1 MiB less the one-byte header the uploader
   writes first (read from `0x400cf34c`; see SHARC_MAX_UNPACKED).
5. The build verifies: checksums, padding, Elektron's limits, the HMAC.
6. The image fits the way it reaches the instrument. A flashed OS (stock, upstream's mods, Multitone stage 1)
   goes through stock's USB OS upgrade: at most the 2 MiB of its receive buffer (USB_UPGRADE_BUFFER). A
   Multitone guest (a build carrying a registry line other than 0 in its MTFW descriptor: Wishes from 1.1.0,
   the User 2026-12-12) is never flashed: it is installed into a +Drive slot, so what binds it is what the
   kit's installer sends and stage 1 takes (dnfw.multitone.guestfit): stage 1's staging split, the unpacked
   MAIN OS up to MT1_IMG_MAX and the container's bytes up to MT1_CONT_MAX, and what mt1_slot2_room checks on
   the ranges the installer sends, read from csrc/multitone/mt.h and s1.h; its 2 MiB figure is printed as
   information only.

Nothing here reads an instrument or sends anything. It is a gate on bytes.
"""

from __future__ import annotations

import dataclasses
import hashlib

from .firmware.load import load
from .firmware.verify import verify
from .multitone import guestfit

PRODUCT = 52                 # Digitone II
VERSION = "1.12"
BUILD = "0062"

# sha256 of each section's stored payload in Elektron's Digitone II OS 1.11
# (file sha256 2af43e65e3d8390b41c9f66222620f8cce027d73ed87db00c80b440f628472e0).
# Hashes only: no Elektron bytes are in this repository.
STOCK_111 = {
    5: "becc493e90833ee87cde7a942db1faad859b2cf3c662eb225e1070f199125fab",
    2: "669d8c50e9dd028662538016817d841dfac74cf68b2662e7de41b3927bc3275e",
    3: "69296d74cf0ab17f57a88e47244f4d4e654aefec71e322830d8cd866ec3ed6b2",
    4: "e0020c6b65357c2175d1939952924a010ab943364eade497d80b4c8afa65def4",
    7: "5ff93df8747bdf9eb28acf50391fb484d6aa6782bfe969b2b3807a8412645660",
    8: "764f169834ac9ebcdbc1fd883e9f941be1eb43c2d57e4ff02e04685550838b06",
}
# The same for Elektron's Digitone II OS 1.12 (file sha256
# 7e5b8a733d4ab1fdf7e5d22757f7d8eddaa3cbf71d0858874a791844c02ceb35), measured 2026-11-07:
# sections 2, 4, 7 and 8 are 1.11's byte for byte; only 5 (metadata) and 3 (MAIN OS) differ.
STOCK_112 = {
    5: "22d60a9b383a6bbc378afd799e20ecae12b0e57fae970289ec8751de248df1ea",
    2: "669d8c50e9dd028662538016817d841dfac74cf68b2662e7de41b3927bc3275e",
    3: "091d3312d704229b0fb2177bd00e07637fcd0f99fc9c29dc26bd1bfb19eaf364",
    4: "e0020c6b65357c2175d1939952924a010ab943364eade497d80b4c8afa65def4",
    7: "5ff93df8747bdf9eb28acf50391fb484d6aa6782bfe969b2b3807a8412645660",
    8: "764f169834ac9ebcdbc1fd883e9f941be1eb43c2d57e4ff02e04685550838b06",
}
STOCK = STOCK_112            # what this build targets
# Every stock input the preflight accepts: version -> (build string, section hashes).
# 1.11 stays for upstream's 1.11 mods (lfo4, lfowaves, bootscreen, fxmod, ...).
STOCKS = {VERSION: (BUILD, STOCK_112), "1.11": ("0059", STOCK_111)}
ORDER = (5, 2, 3, 4, 7, 8)

MAY_CHANGE = {3: "MAIN OS", 7: "DSP program"}
NEVER = {2: "bootstrap: runs recovery; a damaged one can brick the instrument",
         4: "updater", 5: "build metadata", 8: "Outbox 8 firmware"}

SHARC_BUFFER = 1 << 20       # MAIN OS mallocs 1 MiB to push section 7 to the SHARC
# The uploader (0x400cf34c) checks the *stored* length against 1 MiB (0x400cf5ac), then
# depacks into a second 1 MiB buffer after a one-byte 0x03 header (0x400cf5ce) and only
# then compares length + 1 with 1 MiB (0x400cf5e4). The depack has already written by
# then, so an image over the limit overruns the heap before the check can refuse it.
SHARC_MAX_UNPACKED = SHARC_BUFFER - 1

# The OS's USB upgrade (Elektron Transfer, OsUpgradeStart/Write/End) decodes every
# 0x7E data packet's 101 bytes into a static buffer at 0x4038aed4 (the receive state
# 0x4038aec0, + 20), indexed by packet number, with NO bound: the next global is at
# 0x4058aee0, so the buffer is 0x200000 bytes. A larger image overruns RAM near the
# end of the transfer, which then stalls (owner, 2026-10-18: v0.7 hung twice at the
# same spot; stock went through). docs/research/os-file/usb-upgrade-limit.md. The firmware slot the
# image is then written to is erased from flash 0x80000 in 256 KB blocks; 0x80000 +
# 2 MiB is that slot's natural end, so the same bound keeps the image inside it.
USB_UPGRADE_BUFFER = 0x200000
USB_PACKET_BYTES = 101


def usb_upgrade_bytes(syx: bytes) -> int:
    """The bytes the USB receiver decodes: 101 per SysEx data packet (0x7E)."""
    n, i = 0, 0
    while True:
        i = syx.find(b"\xf0", i)
        if i < 0:
            return n * USB_PACKET_BYTES
        if i + 6 < len(syx) and syx[i + 6] == 0x7E:
            n += 1
        i += 1


@dataclasses.dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def stock_checks(stock) -> list[Check]:
    """Rule 1: the input is a stock file (1.12, or 1.11), section by section,
    against that version's hashes; any other version is checked against 1.12's."""
    c = stock.container
    version = c.version if c.version in STOCKS else VERSION
    build, hashes = STOCKS[version]
    out = [Check(f"input is Digitone II OS {version}",
                 c.product == PRODUCT and c.version == version and c.build == build,
                 f"product {c.product}, version {c.version}, build {c.build}")]
    ids = tuple(s.id for s in c.sections)
    out.append(Check(f"input has stock {version}'s sections", ids == ORDER, f"{ids}"))
    for s in c.sections:
        want = hashes.get(s.id)
        out.append(Check(f"input section {s.id} is stock {version}'s",
                         want is not None and _sha(s.raw_payload) == want,
                         _sha(s.raw_payload)[:16]))
    return out


def build_checks(stock, built_bytes: bytes, target: str | None = None) -> list[Check]:
    """Rules 2-6, comparing a build with the stock image it was made from. TARGET (rule 6): guestfit.GUEST or
    guestfit.OS; None: the build's own MTFW descriptor decides (guestfit.target)."""
    built = load(built_bytes)
    b, s = built.container, stock.container
    out = [Check("build keeps product, version and build string",
                 (b.product, b.version, b.build) == (s.product, s.version, s.build),
                 f"{b.product} {b.version} {b.build}")]
    ids = tuple(x.id for x in b.sections)
    out.append(Check("build has stock's sections, in stock's order",
                     ids == tuple(x.id for x in s.sections), f"{ids}"))
    out += size_checks(built_bytes, target)
    stock_by_id = {x.id: x for x in s.sections}
    for x in b.sections:
        if x.id in MAY_CHANGE:
            continue
        same = x.id in stock_by_id and x.raw_payload == stock_by_id[x.id].raw_payload
        out.append(Check(f"section {x.id} untouched ({NEVER.get(x.id, '?')})", same,
                         "" if same else "DIFFERS FROM STOCK"))
    dsp = b.find(7)
    if dsp is not None:
        n = len(dsp.unpack())
        stored = len(dsp.raw_payload)
        out.append(Check("DSP program fits the 1 MiB upload buffer",
                         n <= SHARC_MAX_UNPACKED and stored <= SHARC_BUFFER,
                         f"{n:,} unpacked of {SHARC_MAX_UNPACKED:,}; {stored:,} stored of {SHARC_BUFFER:,}"))
    report = verify(built)
    bad = [c.name for c in report.checks if not c.ok]
    out.append(Check("integrity and signature", not bad,
                     f"{len(report.checks) - len(bad)}/{len(report.checks)}"
                     + (f"; failed: {', '.join(bad)}" if bad else "")))
    out.append(Check("signed", built.key is not None, ""))
    return out


def _usb_check(built_bytes: bytes, binding: bool) -> Check:
    """the 2 MiB USB upgrade buffer: binding for a flashed OS, information only for a Multitone guest"""
    n = usb_upgrade_bytes(built_bytes) if built_bytes[:1] == b"\xf0" else None
    if binding:
        return Check("image fits the 2 MiB USB upgrade buffer (no bound in the receiver)",
                     n is not None and 0 < n <= USB_UPGRADE_BUFFER,
                     "not a SysEx image: cannot check" if n is None else
                     f"{n:,} of {USB_UPGRADE_BUFFER:,} bytes, {USB_UPGRADE_BUFFER - n:+,}")
    return Check("information: the 2 MiB USB upgrade buffer binds a flashed OS only, not a Multitone guest", True,
                 "not a SysEx image" if n is None else
                 f"{n:,} of {USB_UPGRADE_BUFFER:,} bytes, {USB_UPGRADE_BUFFER - n:+,}")


def guest_checks(built_bytes: bytes) -> list[Check]:
    """a Multitone guest: the kit's limits are stage 1's (the headers), its MAIN OS unpacks within stage 1's bounds,
    the container fits a slot as the kit sends it, and the ranges the installer sends pass mt1_slot2_room"""
    try:
        L = guestfit.limits()
        drift = guestfit.kit_drift()
    except (guestfit.LimitsError, OSError) as e:
        return [Check("guest limits readable (csrc/multitone/mt.h, s1.h; scripts/mt_slot.py)", False, str(e))]
    bad = drift + guestfit.window_errors(L)
    out = [Check("guest: stage 1's staging split (csrc/multitone/mt.h, s1.h), and the kit's limits "
                 "(scripts/mt_slot.py) equal to it", not bad,
                 "; ".join(bad) if bad else
                 f"MAIN OS at {L['MT1_IMG_AT']:#x} up to {L['MT1_IMG_MAX']:,} B (at least {L['MT_IMG_MIN']:,}); "
                 f"container at {L['MT1_CONT_AT']:#x} up to {L['MT1_CONT_MAX']:,} B (ranges {L['MT1_V2_ROOM']:,} B, "
                 f"{L['MT_RANGES']} at most); window {L['MT_WIN']:#x}..{L['MT_WIN_END']:#x}")]
    try:
        f = guestfit.measure(built_bytes)
    except ValueError as e:
        return out + [Check("guest: the kit reads the build's OS container", False, str(e))]
    return out + fit_checks(f, L)


def fit_checks(f: guestfit.Fit, L: dict[str, int]) -> list[Check]:
    """a measured slot (guestfit.Fit) against stage 1's limits L (guestfit.limits())"""
    out = []
    lo, hi = L["MT_IMG_MIN"], L["MT1_IMG_MAX"]
    out.append(Check("guest: MAIN OS unpacked as stage 1 unpacks it (depack.S) fits its part, MT1_IMG_MAX "
                     "(and at least MT_IMG_MIN)",
                     f.img_len is not None and lo <= f.img_len <= hi,
                     f"does not unpack within {hi:,} B (no MAIN OS stage 1 takes, or larger)" if f.img_len is None
                     else f"{f.img_len:,} of {hi:,} B, {hi - f.img_len:+,} (at least {lo:,})"))
    # (stage 1 1.3.0: the kit installs format v2, which stages only the container's ranges; the container itself is
    # bound by its span in the SPI NOR, MT_CONT_HI - MT_CONT_LO; MT1_CONT_MAX - 512 binds only a v1 slot, which no
    # receiver since protocol 4 installs)
    span, v2 = L["MT_CONT_HI"] - L["MT_CONT_LO"], L["MT1_V2_ROOM"]
    out.append(Check("guest: the OS container fits its span as the kit's installer sends it (MT_CONT_HI - MT_CONT_LO; "
                     "format v2)", f.container_len <= span,
                     f"{f.container_len:,} of {span:,} B, {span - f.container_len:+,} (a v1 slot would take "
                     f"{L['MT1_CONT_MAX'] - 512:,} B)"))
    end = max((o + n for o, n, _ in f.ranges), default=0)
    out.append(Check("guest: the installer's ranges (mt_slot.slot_v2) pass mt1_slot2_room (staged within "
                     "MT1_V2_ROOM = MT1_CONT_MAX - 512; offsets inside MT_CONT_HI - MT_CONT_LO)",
                     not f.error and f.staged > 0,
                     f.error or ("mt1_slot2_room refuses them" if not f.staged else
                                 ", ".join(f"{o:#x}+{n:,}" for o, n, _ in f.ranges)
                                 + f"; staged {f.staged:,} of {v2:,} B, {v2 - f.staged:+,}; last end {end:#x} "
                                 f"of {span:#x}; slot payload {f.payload_len:,} B")))
    return out


def size_checks(built_bytes: bytes, target: str | None = None) -> list[Check]:
    """rule 6: the 2 MiB USB bound for a flashed OS; stage 1's and the installer's bounds for a Multitone guest"""
    if target not in (None, guestfit.GUEST, guestfit.OS):
        raise ValueError(f"target {target!r}: {guestfit.GUEST!r}, {guestfit.OS!r} or None")
    try:
        ident = guestfit.identity(built_bytes)
    except ValueError:
        ident = None
    if target is None:
        target = guestfit.GUEST if ident is not None and ident.number != 0 else guestfit.OS
    if target == guestfit.OS:
        return [_usb_check(built_bytes, True)]
    who = (f"its MTFW descriptor: line {ident.number}, {ident.brand} {ident.name}" if ident is not None
           else "named by the caller")
    return ([Check("build is a Multitone guest: installed into a +Drive slot, never flashed", True, who)]
            + guest_checks(built_bytes) + [_usb_check(built_bytes, False)])


def preflight(stock, built_bytes: bytes, target: str | None = None) -> list[Check]:
    return stock_checks(stock) + build_checks(stock, built_bytes, target)


def report(checks: list[Check]) -> tuple[bool, str]:
    lines = [f"  [{'ok ' if c.ok else 'BAD'}] {c.name}" + (f"  ({c.detail})" if c.detail else "")
             for c in checks]
    ok = all(c.ok for c in checks)
    return ok, "\n".join(lines)
