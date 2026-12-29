"""Our +Drive sectors are never the C chunk's .data (2026-12-12, dnfw.waverider.pages DMA_SEC).

Stock 1.12's block read fills a 16-aligned whole-sector destination by eSDHC DMA, and the RAM guard refuses a DMA write
into a chunk the build places. The gate step `dmasecs` (scripts/emu_dma_secs.py) runs every such path we have; this
test holds the sources to the rule, so a new buffer cannot slip in on a path no step takes: every array of 512 B or
more in .data, in the C chunk's sources, that a +Drive read is handed, sits in the `#else` of an `#ifdef WR_SEC_<NAME>`
(its fixed place outside the chunk; lzma7cache.c's header, placed in v0.69.2, keeps its `#ifdef BANK_RAM`); and the
names the sources use are exactly pages.DMA_SECS.
"""

from __future__ import annotations

import pathlib
import re

from dnfw.waverider import pages

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSRC = ROOT / "csrc"
SIZES = {"u8": 1, "uint8_t": 1, "mt_u8": 1, "char": 1, "u16": 2, "uint16_t": 2, "u32": 4, "uint32_t": 4, "mt_u32": 4}
# (2026-12-27, cfcold) .data or BSS: both are inside the C chunk (its zero state is BSS now), and the RAM guard fails a
# DMA write into either; a file-scope or static array, or one placed in .data / by a D macro inside a function
DECL = re.compile(r"^(\s*)(static\s+)?(u8|u16|u32|uint8_t|uint16_t|uint32_t|mt_u8|mt_u32|char)\s+(\w+)\[(\d+)u?\]"
                  r"([^;]*);", re.M)
STATIC = re.compile(r"section\(\"\.data\"\)|\bD_?\b")
READ = re.compile(r"(?:READ|_RD|\brd\w*|_rd|image_read|lib_rd|pl_rd|hl_record|mt_sp_cmd)\s*\(")
PLACED = r"(?:WR_SEC|MT1_SEC)_"


def _included(out: list[pathlib.Path]) -> list[pathlib.Path]:
    """OUT and every file they include, resolved"""
    seen, todo = [], list(out)
    while todo:
        f = todo.pop().resolve()
        if f in seen or not f.is_file():
            continue
        seen.append(f)
        todo += [f.parent / i for i in re.findall(r'#include\s+"([^"]+)"', f.read_text(errors="replace"))]
    return seen


def image_sources() -> list[pathlib.Path]:
    """the C chunk's sources: csrc/waverider/page.c, cpage.LINK_SOURCES' C, and what they include"""
    text = (ROOT / "src/dnfw/waverider/cpage.py").read_text()
    out = [CSRC / "waverider" / "page.c"]
    for m in re.finditer(r'SOURCE\.(parents\[1\]|parent)\s*/\s*"([^"]+)"(?:\s*/\s*"([^"]+)")?', text):
        base = CSRC if m.group(1) == "parents[1]" else CSRC / "waverider"
        p = base / m.group(2) / m.group(3) if m.group(3) else base / m.group(2)
        if p.suffix == ".c":
            out.append(p)
    return _included(out)


def stage1_sources() -> list[pathlib.Path]:
    """stage 1's chunks' C (scripts/gen_multitone_code.py: the kernel, the debug channel), and what they include"""
    text = (ROOT / "scripts/gen_multitone_code.py").read_text()
    src = CSRC / "multitone"
    out = [src / n for n in re.findall(r'SRC\s*/\s*"([^"]+\.c)"', text)]
    out += [ROOT / n for n in re.findall(r'ROOT\s*/\s*"(csrc/[^"]+\.c)"', text)]
    for listed in re.findall(r'^(?:EARLY|MEMBER) = \[([^\]]*)\]', text, re.M):
        out += [src / n for n in re.findall(r'"([^"]+\.c)"', listed)]
    out += [src / "early" / n for n in re.findall(r'"(e_\w+\.c)"', text)]
    return _included([p for p in out if p.is_file()])


def drive_buffers(sources=None) -> list[tuple[pathlib.Path, int, str]]:
    """(file, line index, name) of every .data array of 512 B or more that a +Drive read is handed"""
    out = []
    for f in (image_sources() if sources is None else sources):
        text = f.read_text(errors="replace")
        lines = text.splitlines()
        for m in DECL.finditer(text):
            if m.group(1) and not m.group(2) and not STATIC.search(m.group(6)):   # a function's own array: its stack
                continue
            at = text.count("\n", 0, m.start())
            if next((ln.strip() for ln in reversed(lines[:at]) if ln.lstrip().startswith("#")), "") == GUEST_ELIF:
                continue                                              # the kit's guest-only branch (never ours)
            if int(m.group(5)) * SIZES[m.group(3)] < 512:
                continue
            name = m.group(4)
            if any(re.search(rf"\b{name}\b", ln) and READ.search(ln) and not ln.lstrip().startswith("#define")
                   for ln in lines):
                out.append((f, text.count("\n", 0, m.start()), name))
    return out


def test_the_scan_finds_the_buffers():
    """(the scan's own control: it finds the twelve it was written against)"""
    names = {(f.name, n) for f, _, n in drive_buffers()}
    assert {("guestrx.c", "sec"), ("slotchk112.c", "head"), ("slotchk112.c", "stamp"), ("erase.c", "er_buf"),
            ("eraseall.c", "fw_sec"), ("link.c", "hdr"), ("link.c", "pk_sec"), ("lib.c", "hi_sec"),
            ("lib.c", "x_sec"), ("jump.c", "sector"), ("perf.c", "rec"), ("tune.c", "rec")} <= names


# The kit's guest-only branch (Multitone kit, 2026-12-13: DigiRust and Overtone build the shared C with MT_SEC_BSS, the
# buffer in their BSS). It sits between a placed #ifdef and the .data #else; Wishes and stage 1 never define it
# (test_mt_sec_bss_is_never_ours), and their own #ifdef is taken first, so the #else's .data is never compiled for them.
GUEST_ELIF = "#elif defined(MT_SEC_BSS)"


def _opening(lines: list[str], i: int) -> tuple[int, list[str]] | None:
    """the line index of the #if that opens the #else at I, and the #elif lines between them (None if unmatched)"""
    depth, elifs = 0, []
    for k in range(i - 1, -1, -1):
        s = lines[k].strip()
        if s.startswith("#endif"):
            depth += 1
        elif s.startswith("#if"):
            if depth == 0:
                return k, elifs
            depth -= 1
        elif s.startswith("#elif") and depth == 0:
            elifs.append(s)
    return None


def _placed(lines: list[str], i: int, name: str) -> bool:
    """the .data declaration of NAME at line I is the #else of its fixed place: `#ifdef WR_SEC_<X>` (or MT1_SEC_)
    whose first line points NAME there, with at most the kit's guest-only BSS branch between; or lzma7cache.c's
    `#ifdef BANK_RAM` form (v0.69.2)"""
    if i < 3 or lines[i - 1].strip() != "#else":
        return False
    opened = _opening(lines, i - 1)
    if opened is None:
        return False
    k, elifs = opened
    if any(e != GUEST_ELIF for e in elifs):
        return False
    if re.match(rf"#ifdef {PLACED}", lines[k]):
        return bool(re.search(rf"\b{name}\s*=\s*\(\w+\s*\*\){PLACED}", lines[k + 1]))
    return (not elifs and k == i - 3 and lines[k].strip() == "#ifdef BANK_RAM"
            and bool(re.match(rf"#define {name} \(\(\w+ \*\)\(BANK_RAM \+ ", lines[k + 1])))   # lzma7cache.c


def _unplaced(found) -> list[str]:
    bad = []
    for f, i, name in found:
        if not _placed(f.read_text(errors="replace").splitlines(), i, name):
            bad.append(f"{f.relative_to(ROOT)}:{i + 1} {name}")
    return bad


_DATA = "static u8 buf[512] __attribute__((aligned(16)));"


def test_placed_forms():
    """(the shape check's own controls)"""
    def placed(src: str) -> bool:
        lines = src.strip().splitlines()
        return _placed(lines, next(k for k, ln in enumerate(lines) if ln == _DATA), "buf")
    ptr = "static u8 *const buf = (u8 *)WR_SEC_X;"
    assert placed(f"#ifdef WR_SEC_X\n{ptr}\n#else\n{_DATA}\n#endif")
    assert placed(f"#ifdef WR_SEC_X /* why */\n{ptr}\n{GUEST_ELIF}\n/* BSS */\nstatic u8 buf[512];\n#else\n{_DATA}\n#endif")
    assert placed(f"#ifdef BANK_RAM\n#define buf ((u8 *)(BANK_RAM + 0x10))\n#else\n{_DATA}\n#endif")
    assert not placed(f"#ifdef WR_SEC_X\n{ptr}\n#elif defined(OTHER)\nstatic u8 buf[512];\n#else\n{_DATA}\n#endif")
    assert not placed(f"#ifdef WR_SEC_X\n#if 1\n{ptr}\n#endif\n#else\n{_DATA}\n#endif")
    assert not placed(f"#ifdef WR_SEC_X\nstatic u8 *const other = (u8 *)WR_SEC_X;\n#else\n{_DATA}\n#endif")
    assert not placed(f"#ifdef SOMETHING\n{ptr}\n#else\n{_DATA}\n#endif")
    assert not placed(f"#ifdef BANK_RAM\n#define buf ((u8 *)(BANK_RAM + 0x10))\n{GUEST_ELIF}\nstatic u8 buf[512];\n"
                      f"#else\n{_DATA}\n#endif")
    assert not placed(f"{ptr}\n\n{_DATA}")


def test_mt_sec_bss_is_never_ours():
    """the kit's guest-only branch is never taken in Wishes' C chunk or stage 1's chunks: nothing of ours defines it"""
    ours = [ROOT / "src/dnfw/waverider/cpage.py", ROOT / "scripts/gen_multitone_code.py",
            ROOT / "src/dnfw/patch/cbuild.py", *image_sources(), *stage1_sources()]
    defining = [str(f.relative_to(ROOT)) for f in ours
                if re.search(r"[\"']MT_SEC_BSS[\"']|#\s*define\s+MT_SEC_BSS\b|-DMT_SEC_BSS\b",
                             f.read_text(errors="replace"))]
    assert not defining, defining


def test_every_drive_buffer_has_its_place_outside_the_chunk():
    bad = _unplaced(drive_buffers())
    assert not bad, f"in the C chunk's .data and handed to a +Drive read (stock's DMA): {bad}"


def test_the_names_are_pages_dma_secs():
    used = set()
    for f in image_sources():
        used |= set(re.findall(r"#ifdef WR_SEC_(\w+)", f.read_text(errors="replace")))
    assert used == set(pages.DMA_SECS)


def test_the_places():
    secs = sorted(pages.DMA_SEC.values())
    assert all(b - a == 0x200 for a, b in zip(secs, secs[1:])) and secs[0] % 16 == 0
    taken = [pages._smp.BANK_RAM + 0x80000 + o for o in (0x3F000, 0x3F200, 0x3F400, 0x3F800)]   # SAFE, DSP copy, inserts, MT112
    assert not [t for t in taken if pages.DMA_SEC_BASE - 0x200 < t < pages.DMA_SEC_BASE + pages.DMA_SEC_BYTES]
    assert pages.DMA_SEC_BASE >= pages._smp.BANK_RAM + 0x80000 + 464 * 512   # pools.c BL_W: BL_SPAN 464 sectors


# -- stage 1 (2026-12-12, Multitone 1.1.0: scripts/gen_multitone_code.py S1_SECS_KERNEL, S1_SECS_DBG) --------------------

def _gen():
    import importlib.util
    spec = importlib.util.spec_from_file_location("gen_multitone_code", ROOT / "scripts/gen_multitone_code.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_stage1_scan_finds_the_buffers():
    """(the scan's control: the stage-1 read buffers it was written against; s1member.c cwork and fgstate.c dfr_sec
    are only written from, never read into)"""
    names = {(f.name, n) for f, _, n in drive_buffers(stage1_sources())}
    assert {("guestrx.c", "sec"), ("slotchk112.c", "head"), ("slotchk112.c", "stamp"), ("stage1.c", "sector"),
            ("s1member.c", "csec"), ("fmtguard.c", "fgsec"), ("s1sp.c", "wsec"), ("s1sp.c", "rsec"),
            ("s1dbg.c", "hl_sec")} <= names
    assert not {("s1member.c", "cwork"), ("fgstate.c", "dfr_sec")} & names


def test_stage1_every_drive_buffer_has_its_place_outside_the_chunks():
    bad = _unplaced(drive_buffers(stage1_sources()))
    assert not bad, f"in a stage-1 chunk's .data and handed to a +Drive read (stock's DMA): {bad}"


def test_stage1_boot112_sector_is_placed():
    text = (CSRC / "multitone/s1boot.c").read_text()
    assert "#ifdef MT1_SEC_BOOT112" in text and "#define MT112_DMA MT1_SEC_BOOT112" in text


def test_stage1_names_and_places():
    g = _gen()
    used = set()
    for f in stage1_sources():
        used |= set(re.findall(rf"#ifdef ({PLACED}\w+)", f.read_text(errors="replace")))
    names = [n for n, _ in g.S1_SECS_KERNEL + g.S1_SECS_DBG]
    assert used == set(names), (sorted(used), names)
    k, d = g.s1_secs(g.S1_SECS_KERNEL, g.S1_SEC_KERNEL), g.s1_secs(g.S1_SECS_DBG, g.S1_SEC_DBG)
    assert max(k.values()) + 0x200 == g.MT_MARK and max(d.values()) + 0x200 == g.DBG_TOP
    assert g.S1_SEC_KERNEL % 16 == 0 and g.S1_SEC_DBG % 16 == 0
