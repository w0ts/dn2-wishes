"""Compile C (and GNU assembly) for the DN2's ColdFire, linked at a fixed address.

The new logic of a large mod -- LFO4's extension table, its save / load mapping,
its page -- is written in C (`docs/design/modulation/lfo4-build-plan.md` §8) and only the patch-site
stubs stay assembly. This module turns those sources into the bytes that will
sit at one address at run time, plus the symbol addresses the in-image hooks
need. One subject: sources in, linked bytes and symbols out.

The code calls firmware routines by address (`csrc/include/dn2_111.h`) and is
called by hooks, so it must share the firmware's calling convention. It does:
the firmware was built by GCC for ColdFire, and `m68k-linux-gnu-gcc` keeps the
same one -- arguments on the stack, result in `d0`, `d0`/`d1`/`a0`/`a1` scratch,
`d2`-`d7`/`a2`-`a6` preserved.

Freestanding: no libc, no startup files, no builtins turned into library calls.
`libgcc` is linked for the few helpers the compiler may still emit. Data and
BSS follow the code; BSS is not in the bytes, and `Linked.bss` says how much the
loader must zero after them.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .assemble import AssemblerMissing, AssemblyError, Toolchain, _clean, _find_native

CPU = "5475"                          # ColdFire V4e, the DN2's core
GCC_NAMES = ("m68k-linux-gnu-gcc", "m68k-elf-gcc", "m68k-none-elf-gcc")
NM_NAMES = ("m68k-linux-gnu-nm", "m68k-elf-nm", "m68k-none-elf-nm")
OBJCOPY_NAMES = ("m68k-linux-gnu-objcopy", "m68k-elf-objcopy", "m68k-none-elf-objcopy")
OBJDUMP_NAMES = ("m68k-linux-gnu-objdump", "m68k-elf-objdump", "m68k-none-elf-objdump")

# A scaled index of 8 is a 68020 addressing mode that the ColdFire V4e does
# not implement -- and nothing in this toolchain objects to it: GCC emits it
# for any 8-byte-strided array indexed by a variable, gas assembles it, and
# the emulator's generic m68k core runs it. Only the instrument refuses,
# with an address error (`lfo4-bridge`, 2026-09-20: V03 M0 P468004FC). So
# every build is disassembled and checked here, where it cannot be skipped.
SCALE8 = re.compile(r":[lw]:8\)")

# 2026-12-05 (Wishes 1.0.1, EXCEPTION V0B M5 at fxp_words + 2 on the DN2): the DN2's ColdFire is an MCF5441x, which
# has NO floating-point unit (NXP MCF5441x Reference Manual MCF54418RM rev. 5, Table 3-9, D0 hardware configuration:
# "FPU ... 0 FPU execute engine not present in core. (This is the value used for this device.)"). -mcpu=5475 names a
# V4e with an FPU, so GCC compiled float C to FPU instructions, gas assembled them and the emulator's generic m68k
# core ran them; the instrument took a Line-F trap (vector 11). Two guards, as for the scale factor of 8:
# - FPU_OP: an FPU instruction (F-line, coprocessor 1: its first word 0xF2xx or 0xF3xx) anywhere in the link's
#   disassembly is a build failure. Other F-line words the core has (cpushl, intouch, wddata, wdebug: 0xF4xx,
#   0xFBxx) are not matched;
# - SOFT_FLOAT: any of libgcc's soft-float helpers in the link is a build failure too (some float operations are
#   calls even with -mcpu=5475; this toolchain's libgcc is one multilib, built for the 68020: not ColdFire code).
# -mcpu stays 5475 and -msoft-float is NOT used: measured 2026-12-05 it changes integer code as well (the Wishes C
# chunk got a scale-8 instruction, Multitone's stage-1 kernel grew 16 bytes past its MBHO mark). No float in the C.
FPU_OP = re.compile(r"^\s*[0-9a-f]+:\s+f[23][0-9a-f]{2}\b", re.M)
# 2026-12-17 (lanezero, docs/design/system/wishes-lock.md): TAS_OP, a tas instruction anywhere in the link is a build
# failure. On the DN2's MCF5441x "a TAS data access that does not hit in the RAMBAR is non-cacheable and precise"
# (MCF54418RM, the MMU chapter) and stock's ACR0 makes DDR copyback: tas reads and sets DDR while plain accesses to the
# same byte go to the cache line, so a lock taken with tas and freed with a plain store stays taken in DDR (the wishes
# table's lock, stuck from boot on 1.1.0..2.0). The emulator has no cache: only this guard and the gate's see it.
TAS_OP = re.compile(r"^\s*[0-9a-f]+:\s+4a[c-f][0-9a-f]\b.*\ttas\b", re.M)
SOFT_FLOAT = re.compile(r"^__(?:\w+[sdxt]f[23]?|fix(?:uns)?[sdxt]f[sdt]i)$")   # __mulsf3, __floatsisf, __fixdfsi ...

CFLAGS = (
    f"-mcpu={CPU}", "-Os", "-std=gnu11", "-ffreestanding", "-fno-builtin", "-nostdlib",
    "-fno-pic", "-fno-common", "-fno-tree-loop-distribute-patterns",
    "-ffunction-sections", "-fdata-sections", "-fomit-frame-pointer",
    "-fno-asynchronous-unwind-tables", "-Wall", "-Wextra", "-Werror",
)

LINKER_SCRIPT = """\
SECTIONS
{{
  . = 0x{base:08x};
  __image_start = .;
  .text : {{ KEEP(*(.text.entry)){hot_text} *({x}.text {x}.text.*) }}
  __text_end = .;
  .rodata {rodata_place}{{ {hot_rodata}*({x}.rodata {x}.rodata.*) }}
  __rodata_end = .;
  .data {data_place}{{ __data_start = .; {hot_data}*({x}.data {x}.data.*) }}
  . = ALIGN(4);
  __image_end = .;
  .bss (NOLOAD) : ALIGN(4) {{ __bss_start = .; *({x}.bss {x}.bss.*) . = ALIGN(4); __bss_end = .; }}
{cold}  /DISCARD/ : {{ *(.comment) *(.note*) *(.eh_frame*) *(.gnu*) }}
}}
"""

# (2026-12-27, cfcold) the cold half of a link (HotLayout.cold): the named objects' code, constants, data and BSS at an
# address of their own, after everything else in the script so that the hot entries (placed first in .text) win
COLD_SCRIPT = """\
  .ctext 0x{cold_base:08x} : {{ __cold_start = .; {ct} }}
  __ctext_end = .;
  .crodata : ALIGN(4) {{ {cr} }}
  __crodata_end = .;
  .cdata : ALIGN(4) {{ __cdata_start = .; {cd} }}
  . = ALIGN(4);
  __cold_image_end = .;
  .cbss (NOLOAD) : ALIGN(4) {{ __cbss_start = .; {cb} . = ALIGN(4); __cbss_end = .; }}
"""
COLD_SECTIONS = (".ctext", ".crodata", ".cdata")




@dataclass(frozen=True)
class HotLayout:
    """(2026-12-02, hotalign) the audio frame's hot code and data at addresses no unrelated change can move.

    The ColdFire's caches (MCF5441x: 8 KB instruction, 8 KB data, 4-way, 16-byte lines: a way is 2 KiB, so an
    address's set is bits 4..10) are much smaller than the frame's hot code, so WHICH sets the hot routines and their
    data fall in decides how much of the frame is line fills. A merge that only grew an unrelated file used to move
    them all (up079, 2026-12-02: mx_eval byte for byte the same, 720 B further, +1.5 % of the CPU on the DN2).

    - `text`: input-section patterns placed first in .text, right after the entry, in this order: their
      addresses then depend only on themselves (`.text.NAME` for a C function, `*_DIR_STEM.o(.text)` for a whole
      assembly file; objects are named `INDEX_DIR_STEM.o`).
    - `rodata`, `data`: patterns placed first in .rodata and .data, and both sections start on a 2 KiB boundary
      (`align`): the absolute address may still move by whole ways, the cache sets of the hot data do not.
    A pattern that matches nothing places nothing (a build option that leaves a routine out).
    - `pins` (2026-12-17, load-2.0 cut 3): one offset from `__hot_start` per `text` entry, or none. Each entry then
      starts exactly there, whatever the entries before it became: a hot routine that grows can no longer move the
      ones after it (2.0's smp_tdm grew 232 B and moved every routine after it). An entry that grows past the next
      one's pin fails the link (`hot_pin_error`): re-pinning is a decision, never a side effect. Every entry gets
      the symbol `__hot_N` where it starts, pinned or not.
    - `rodata_at`, `data_at` (2026-12-22, cfcpu2 data packing): .rodata / .data start at this offset in an `align` window
      (the first address at or after the end of the section before them that is `at` above a multiple of `align`), not
      at its start: which cache sets the hot data falls in, chosen on purpose, and no padding where a smaller offset
      than the gap would be. 0: the window's start, as before."""

    text: tuple[str, ...] = ()
    rodata: tuple[str, ...] = ()
    data: tuple[str, ...] = ()
    align: int = 2048
    pins: tuple[int, ...] = ()
    rodata_at: int = 0
    data_at: int = 0
    # (2026-12-27, cfcold) the cold half: object patterns (`*_DIR_STEM.o`) whose code, constants, data and BSS link at
    # `cold_base` instead (a second CODE chunk, csrc/runtime/loader.S copies and zeroes it like the first). The hot
    # entries above stay where they are even when their object is cold; a hot rodata / data pattern's object may not be
    # cold (_cold_parts refuses it)
    cold: tuple[str, ...] = ()
    cold_base: int = 0


def _hot_text(hot: HotLayout) -> str:
    if hot.pins and (len(hot.pins) != len(hot.text) or list(hot.pins) != sorted(set(hot.pins)) or hot.pins[0] != 0
                     or any(p % 2 for p in hot.pins)):
        raise ValueError(f"hot pins {hot.pins}: one even offset per text entry, rising, from 0")
    out = []
    for i, p in enumerate(hot.text):
        if hot.pins:
            out.append(f" ASSERT(. <= __hot_start + 0x{hot.pins[i]:x}, \"hot pin {i}: the entries before it grew past"
                       f" its pin 0x{hot.pins[i]:x}\"); . = __hot_start + 0x{hot.pins[i]:x};")
        out.append(f" __hot_{i} = .; {p}")
    return "".join(out)


def hot_pin_error(hot: HotLayout, symbols: dict[str, int]) -> str | None:
    """(load-2.0 cut 3) after a link: None when every pinned entry starts at its pin and every `*(.text.NAME)`
    routine that was linked starts its entry; else what moved"""
    if not hot.pins:
        return None
    start = symbols["__hot_start"]
    for i, (p, off) in enumerate(zip(hot.text, hot.pins)):
        at = symbols.get(f"__hot_{i}")
        if at != start + off:
            return f"hot entry {i} {p} starts at {at and hex(at)}, its pin is __hot_start + 0x{off:x}"
        m = re.fullmatch(r"\*\(\.text\.(\w+)\)", p)
        if m and m.group(1) in symbols and symbols[m.group(1)] != at:
            return f"hot entry {i}: {m.group(1)} is at {symbols[m.group(1)]:#x}, not at its pin {at:#x}"
    return None


def _cold_parts(hot: HotLayout | None) -> tuple[str, str]:
    """-> (the EXCLUDE_FILE prefix for the resident rules, the cold sections' script) of a layout; ("", "") with no cold half"""
    if hot is None or not hot.cold:
        return "", ""
    if hot.cold_base % 16:
        raise ValueError(f"cold base {hot.cold_base:#x} is not on 16 bytes")
    clash = [p for p in hot.cold for q in (*hot.rodata, *hot.data) if q.startswith(p + "(")]
    if clash:
        raise ValueError(f"cold objects with hot data or constants: {clash}")
    files = " ".join(hot.cold)

    def rule(kind: str) -> str:
        return " ".join(f"{p}(.{kind} .{kind}.*)" for p in hot.cold)
    return (f"EXCLUDE_FILE({files}) ",
            COLD_SCRIPT.format(cold_base=hot.cold_base, ct=rule("text"), cr=rule("rodata"), cd=rule("data"),
                               cb=rule("bss")))


def _linker_script(base: int, hot: HotLayout | None) -> str:
    x, cold = _cold_parts(hot)
    if hot is None:
        return LINKER_SCRIPT.format(base=base, hot_text="", hot_rodata="", hot_data="", rodata_place=": ALIGN(4) ",
                                    data_place=": ALIGN(4) ", x=x, cold=cold)
    if hot.align < 4 or hot.align & (hot.align - 1):
        raise ValueError(f"hot alignment {hot.align} is not a power of two >= 4")
    text = _hot_text(hot)
    if not (0 <= hot.rodata_at < hot.align and 0 <= hot.data_at < hot.align and hot.rodata_at % 16 == 0
            and hot.data_at % 16 == 0):
        raise ValueError(f"hot rodata_at {hot.rodata_at:#x} / data_at {hot.data_at:#x}: a 16-byte multiple below {hot.align:#x}")

    def addr(at: int) -> str:
        return f"(ALIGN(. - 0x{at:x}, 0x{hot.align:x}) + 0x{at:x}) : " if at else f": ALIGN({hot.align}) "
    return LINKER_SCRIPT.format(base=base, hot_text=f" . = ALIGN(16); __hot_start = .;{text} . = ALIGN(16); __hot_end = .;",
                                hot_rodata="".join(f"{p} " for p in hot.rodata),
                                hot_data="".join(f"{p} " for p in hot.data),
                                rodata_place=addr(hot.rodata_at), data_place=addr(hot.data_at), x=x, cold=cold)


class CompilerMissing(AssemblerMissing):
    """No m68k GCC reachable, natively or through WSL."""


@dataclass(frozen=True)
class CToolchain:
    gcc: tuple[str, ...]
    nm: tuple[str, ...]
    objcopy: tuple[str, ...]
    via_wsl: bool
    objdump: tuple[str, ...] = ()

    def path_for(self, path: Path) -> str:
        return Toolchain((), (), (), self.via_wsl).path_for(path)

    def run(self, argv: tuple[str, ...], arguments: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run([*argv, *arguments], capture_output=True, text=True,
                              errors="replace", stdin=subprocess.DEVNULL)


@dataclass(frozen=True)
class Linked:
    """What a build produced: `image` loads at `base`, then `bss` zero bytes.

    `kinds` is `nm`'s own letter per symbol -- `t`/`T` for code, `b`/`d`/`r`
    for data. It exists because the boot gate reports which of a build's
    routines never ran, and a counter listed beside them as "NOT EXERCISED" is
    noise in the one place this project cannot afford any: `lfo4-table`'s gate
    named 24 symbols, and 15 of them were variables.
    """

    base: int
    image: bytes
    bss: int
    symbols: dict[str, int]
    kinds: dict[str, str] = field(default_factory=dict)
    # 2026-11-18 (dnfw.mods.ramcheck): where the link put a 32-bit absolute address outside the code (an initialised
    # pointer: the linker's R_68K_32 relocations, kept with -q); empty when objdump is missing
    abs32: tuple[int, ...] = ()
    # (2026-12-27, cfcold) the cold half (HotLayout.cold): its image loads at `cold_base`, then `cold_bss` zero bytes
    cold_base: int = 0
    cold_image: bytes = b""
    cold_bss: int = 0

    def routines(self) -> dict[str, int]:
        """-> only the symbols that are code, and so can be said to have run."""
        return {n: a for n, a in self.symbols.items() if self.kinds.get(n, "").lower() == "t"}

    def __getitem__(self, name: str) -> int:
        return self.symbols[name]

    @property
    def end(self) -> int:
        return self.base + len(self.image) + self.bss


def find_toolchain() -> CToolchain | None:
    # objdump is wanted, not required: it drives the ColdFire check, and a
    # missing checker must not stop a build that would otherwise work.
    native = [_find_native(n) for n in (GCC_NAMES, NM_NAMES, OBJCOPY_NAMES)]
    if all(native):
        dump = _find_native(OBJDUMP_NAMES)
        return CToolchain((native[0],), (native[1],), (native[2],), via_wsl=False,
                          objdump=(dump,) if dump else ())
    wsl = shutil.which("wsl")
    if wsl is None:
        return None

    def in_wsl(names):
        for name in names:
            probe = subprocess.run([wsl, "-e", name, "--version"], capture_output=True,
                                   text=True, errors="replace", stdin=subprocess.DEVNULL)
            if probe.returncode == 0:
                return name
        return None

    picked = [in_wsl(n) for n in (GCC_NAMES, NM_NAMES, OBJCOPY_NAMES)]
    if all(picked):
        dump = in_wsl(OBJDUMP_NAMES)
        return CToolchain(*((wsl, "-e", p) for p in picked), via_wsl=True,
                          objdump=(wsl, "-e", dump) if dump else ())
    return None


def _abs32(tool: CToolchain, elf: Path) -> tuple[int, ...]:
    """the addresses of the link's 32-bit absolute relocations outside the code (-Wl,-q keeps them in the ELF): each
    an initialised pointer in data. () when objdump is missing or cannot read them"""
    if not tool.objdump:
        return ()
    h = tool.run(tool.objdump, ["-h", tool.path_for(elf)])
    r = tool.run(tool.objdump, ["-r", tool.path_for(elf)])
    if h.returncode or r.returncode:
        return ()
    # objdump -r gives each offset from its section's start: + the section's VMA (-h: Idx Name Size VMA ...)
    vma = {m.group(1): int(m.group(2), 16)
           for m in re.finditer(r"^\s*\d+\s+(\S+)\s+[0-9a-fA-F]+\s+([0-9a-fA-F]+)\s", h.stdout, re.M)}
    out, section = [], ""
    for line in r.stdout.splitlines():
        m = re.match(r"RELOCATION RECORDS FOR \[([^\]]+)\]", line)
        if m:
            section = m.group(1)
            continue
        m = re.match(r"([0-9a-fA-F]{8}) R_68K_32\b", line.strip())
        if m and not section.startswith((".text", ".ctext")) and section in vma:
            out.append(vma[section] + int(m.group(1), 16))
    return tuple(sorted(set(out)))


def _refuse_unrunnable(tool: CToolchain, elf: Path) -> None:
    """Raise if the link contains an instruction the ColdFire cannot execute.

    The check reads the disassembly, not the bytes, so it sees what the CPU
    would decode rather than a pattern that happens to sit inside data.
    """
    if not tool.objdump:
        return
    r = tool.run(tool.objdump, ["-d", "-m", "m68k:cfv4e", tool.path_for(elf)])
    if r.returncode:
        return                     # a check that cannot run must not fail a build
    bad = [ln.strip() for ln in r.stdout.splitlines() if SCALE8.search(ln)]
    if bad:
        raise AssemblyError(
            "this build contains %d instruction(s) the ColdFire V4e cannot "
            "execute -- a scaled index of 8, which is a 68020 mode:\n    %s\n"
            "Split the 8-byte-strided array into parallel arrays, or index it "
            "through an explicit pointer (csrc/lfo4/carry.c has the worked case)."
            % (len(bad), ("\n    ").join(bad[:8])))
    tas = [ln.strip() for ln in r.stdout.splitlines() if TAS_OP.match(ln)]
    if tas:
        raise AssemblyError(
            "this build contains %d tas instruction(s); on the DN2 a tas on DDR bypasses the data cache (copyback) "
            "while plain accesses to the byte do not, so a lock taken with it is never seen freed:\n    %s\n"
            "Test and set with every interrupt masked (csrc/wishes/table.c try_take has the worked case)."
            % (len(tas), ("\n    ").join(tas[:8])))
    fpu = fpu_lines(r.stdout)
    if fpu:
        raise AssemblyError(
            "this build contains %d FPU instruction(s); the DN2's ColdFire (MCF5441x) has no FPU and "
            "traps on them (EXCEPTION V0B, Line-F):\n    %s\n"
            "Use integer or fixed-point arithmetic (csrc/fxpage/fxp.c has the worked case)."
            % (len(fpu), ("\n    ").join(fpu[:8])))


def fpu_lines(disassembly: str) -> list[str]:
    """-> the lines of an objdump disassembly whose instruction is an FPU one (FPU_OP)"""
    return [m.group(0).strip() + "  " + ln.split("\t")[-1].strip()
            for ln in disassembly.splitlines() for m in [FPU_OP.match(ln)] if m]


def require_toolchain() -> CToolchain:
    tool = find_toolchain()
    if tool is None:
        raise CompilerMissing(
            "no m68k GCC found, natively or in WSL. On Windows: "
            "`wsl -u root apt-get install -y gcc-m68k-linux-gnu`.")
    return tool


def available() -> bool:
    return find_toolchain() is not None


def undefined(sources: list[Path], *, include: list[Path] = (), defines: dict[str, int | str] | None = None,
              cflags: tuple[str, ...] = (), toolchain: CToolchain | None = None) -> set[str]:
    """(2.2.0, POOL22) the symbols SOURCES use and do not define, compiled as `build` would: what a ColdFire module needs
    the base's link to keep (dnfw.waverider.cfparts, cpage.compile_page's entries)"""
    tool = toolchain or require_toolchain()
    flags = list(CFLAGS) + list(cflags)
    flags += [f"-I{tool.path_for(Path(p))}" for p in include]
    flags += [f"-D{k}={v}" for k, v in (defines or {}).items()]
    need, have = set(), set()
    with tempfile.TemporaryDirectory(prefix="dnfw_cu_") as tmp:
        for i, src in enumerate(sources):
            obj = Path(tmp) / f"{i}_{Path(src).stem}.o"
            r = tool.run(tool.gcc, [*flags, "-c", tool.path_for(Path(src)), "-o", tool.path_for(obj)])
            if r.returncode:
                raise AssemblyError(f"{Path(src).name}: {_clean(r.stderr) or 'compile failed'}")
            r = tool.run(tool.nm, [tool.path_for(obj)])
            if r.returncode:
                raise AssemblyError(_clean(r.stderr) or "nm failed")
            for line in r.stdout.splitlines():
                parts = line.split()
                if len(parts) == 2 and parts[0] == "U":
                    need.add(parts[1])
                elif len(parts) == 3 and parts[1].isupper():
                    have.add(parts[2])
    return need - have


def build(sources: list[Path], *, base: int, entries: list[str] = (),
          include: list[Path] = (), defines: dict[str, int | str] | None = None,
          toolchain: CToolchain | None = None, hot: HotLayout | None = None,
          base_symbols: dict[str, int] | None = None, cflags: tuple[str, ...] = ()) -> Linked:
    """Compile and link `sources` (.c and .S) to run at `base`.

    `entries` are the symbols something outside the code reaches -- hooks, an
    init. Unreferenced sections are dropped, so anything not reachable from
    them (or from a `.text.entry` section) is not in the image.

    `base_symbols` (lamp ABI 1.2, a keyed ColdFire module: dnfw.waverider.cflamp.build): names the code may use that
    live outside it, at fixed addresses (the base's C link), as linker PROVIDEs: used only where the sources leave
    them undefined. `cflags`: compiler flags added after CFLAGS (a ColdFire module's -fno-optimize-sibling-calls:
    dnfw.waverider.cfparts).
    """
    if base % 4:
        raise ValueError(f"base 0x{base:08x} is not longword-aligned")
    tool = toolchain or require_toolchain()
    flags = list(CFLAGS) + list(cflags)
    flags += [f"-I{tool.path_for(Path(p))}" for p in include]
    flags += [f"-D{k}={v}" for k, v in (defines or {}).items()]
    with tempfile.TemporaryDirectory(prefix="dnfw_cc_") as tmp:
        d = Path(tmp)
        objects = []
        for i, src in enumerate(sources):
            obj = d / f"{i}_{Path(src).parent.name}_{Path(src).stem}.o"   # HotLayout's *_DIR_STEM.o patterns
            r = tool.run(tool.gcc, [*flags, "-c", tool.path_for(Path(src)), "-o", tool.path_for(obj)])
            if r.returncode:
                raise AssemblyError(f"{Path(src).name}: {_clean(r.stderr) or 'compile failed'}")
            objects.append(tool.path_for(obj))

        script = d / "link.ld"
        provides = "".join(f"PROVIDE({n} = 0x{a:08x});\n" for n, a in sorted((base_symbols or {}).items()))
        script.write_text(provides + _linker_script(base, hot), newline="\n")
        elf = d / "out.elf"
        r = tool.run(tool.gcc, [f"-mcpu={CPU}", "-nostdlib", "-static", "-Wl,--no-warn-rwx-segments", "-Wl,-q",
                                "-Wl,--gc-sections", *(f"-Wl,--undefined={e}" for e in entries),
                                "-T", tool.path_for(script), *objects,
                                "-lgcc", "-o", tool.path_for(elf)])
        if r.returncode:
            raise AssemblyError(_clean(r.stderr) or "link failed")

        binout, coldout = d / "out.bin", d / "cold.bin"
        r = tool.run(tool.objcopy, ["-O", "binary", "-R", ".bss", "-R", ".cbss",
                                    *(a for c in COLD_SECTIONS for a in ("-R", c)), tool.path_for(elf), tool.path_for(binout)])
        if r.returncode:
            raise AssemblyError(_clean(r.stderr) or "objcopy failed")
        if hot is not None and hot.cold:
            r = tool.run(tool.objcopy, ["-O", "binary", *(a for c in COLD_SECTIONS for a in ("-j", c)),
                                        tool.path_for(elf), tool.path_for(coldout)])
            if r.returncode:
                raise AssemblyError(_clean(r.stderr) or "objcopy (the cold half) failed")

        r = tool.run(tool.nm, ["--defined-only", tool.path_for(elf)])
        if r.returncode:
            raise AssemblyError(_clean(r.stderr) or "nm failed")
        symbols, kinds = {}, {}
        for line in r.stdout.splitlines():
            m = re.match(r"([0-9a-fA-F]+) (\w) (\S+)$", line.strip())
            if m:
                symbols[m.group(3)] = int(m.group(1), 16)
                kinds[m.group(3)] = m.group(2)
        soft = sorted(n for n in symbols if SOFT_FLOAT.match(n))
        if soft:
            raise AssemblyError(f"float arithmetic in the C: libgcc's soft-float helpers were linked ({', '.join(soft)}); "
                                "the DN2's ColdFire has no FPU and these are 68020 code: use integers "
                                "(csrc/fxpage/fxp.c has the worked case)")
        _refuse_unrunnable(tool, elf)          # (after: linked soft-float helpers would read as 68020 modes)

        image = binout.read_bytes() if binout.exists() else b""
        want = symbols["__image_end"] - base
        if len(image) > want:
            raise AssemblyError(f"image is {len(image)} B, past __image_end ({want} B)")
        image += bytes(want - len(image))
        missing = [e for e in entries if e not in symbols]
        if missing:
            raise AssemblyError(f"entries not defined: {', '.join(missing)}")
        moved = hot and hot_pin_error(hot, symbols)
        if moved:
            raise AssemblyError(f"the hot layout moved: {moved} (cbuild.HotLayout.pins)")
        cold, cold_bss = b"", 0
        if hot is not None and hot.cold:
            if symbols.get("__cold_start") != hot.cold_base:
                raise AssemblyError(f"the cold half starts at {symbols.get('__cold_start')}, not {hot.cold_base:#x}")
            cold = coldout.read_bytes() if coldout.exists() else b""
            want = symbols["__cold_image_end"] - hot.cold_base
            if len(cold) > want:
                raise AssemblyError(f"the cold image is {len(cold)} B, past __cold_image_end ({want} B)")
            cold += bytes(want - len(cold))
            cold_bss = symbols["__cbss_end"] - symbols["__cold_image_end"]
        return Linked(base, image, symbols["__bss_end"] - symbols["__bss_start"],
                      symbols, kinds, _abs32(tool, elf), hot.cold_base if hot is not None and hot.cold else 0,
                      cold, cold_bss)
