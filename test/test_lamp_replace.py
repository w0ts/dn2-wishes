"""2.0.1 (the User's choice): the newest lamp of an id replaces the older (csrc/sampler/lamps.c smp_lamp_replace, called
by lib.c's w_end). The emulator holds the behaviour (scripts/emu_lamps.py replace_lamp, link16 `lamps`); these hold the
code's shape: the replace runs only after the new entry's index sector was written and only for a lamp, deletes through
DELETE's own code, and reads a lamp's head as lamps.c checks it; and the room it takes: six small library routines
moved into the hot text's padding (lib.c LIB_G*, cpage.HOT), so .rodata and .data keep their
offsets in their 2 KiB windows (their cache sets) and the image its span.
Power-on keeps its one id, one lamp rule for what an older firmware left (test_lamp.py
test_one_id_one_lamp_in_the_earlier_in_lamp_order_wins)."""

from __future__ import annotations

import json
import pathlib
import re
import struct
import zlib

from dnfw.waverider import cpage

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIB = (ROOT / "csrc" / "sampler" / "lib.c").read_text()
LAMPS = (ROOT / "csrc" / "sampler" / "lamps.c").read_text()


def body(src: str, head: str) -> str:
    at = src.index(head)
    return src[at:src.index("\n}\n", at)]


def test_the_replace_runs_after_the_new_entry_is_written():
    end = body(LIB, "static int w_end(void)")
    assert end.index("index_sector_write(w_idx)") < end.index("smp_lamp_replace(w_idx, LSTAGE)")
    assert "if (!r && w_entry[12] == LIB_LAMP_FMT)\n        smp_lamp_replace(w_idx, LSTAGE);" in end


def test_the_replace_deletes_as_delete_does_and_only_lamps_of_its_id():
    rep = body(LAMPS, "void smp_lamp_replace(int k, u8 *f)\n{")
    # the new lamp's head first: read, its CRC-32, 'WLMP' (read big-endian)
    assert re.search(r"i < 0 \|\| smp_lib_lamp_read\(i, 0, 512u, f\) \|\| crc32\(f, 52u\) != le32\(f \+ 52\) "
                     r"\|\| w\[0\] != 0x574C4D50u\)\s*return;", rep)
    assert "u32 a = w[2], b = w[3], c = w[10];" in rep                  # the id: 8 bytes at +8; (2.1) the ABI word, +40
    assert "while (n-- > 0)" in rep                                     # down: a delete takes its index out
    assert ("n != i && !smp_lib_lamp_read(n, 0, 512u, f) && w[0] == 0x574C4D50u && w[2] == a && w[3] == b && w[10] == c" in rep
            and "smp_lib_delete(smp_lib_lamp_entry(n))" in rep)         # never itself; a failed read: kept
    assert struct.unpack(">I", b"WLMP")[0] == 0x574C4D50
    dele = body(LIB, "int smp_lib_delete(int k)\n{")
    assert "E(k)[b] = 0" in dele and "index_sector_write(k)" in dele and "used_all();" in dele


def test_a_packed_lamp_passes_the_head_check_and_names_its_id():
    from .test_lamp import lamp, record
    f = lamp("REPLACE", record(3, 0x000, [1]))
    assert f[:4] == b"WLMP" and struct.unpack_from("<I", f, 52)[0] == zlib.crc32(f[:52])
    assert f[8:16] == b"REPLACE\0"


def test_the_moved_routines_sit_in_the_padding_and_the_sections_keep_their_cache_sets():
    from dnfw.waverider import pages
    for g in ("lib_ga", "lib_gb", "lib_gc", "lib_gd", "lib_ge"):
        assert f"*(.text.{g})" in cpage.HOT.text
        assert f'#define LIB_{g[-2:].upper()} __attribute__((section(".text.{g}")))' in LIB
    lay = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    syms = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    start = lay["c_hot_start"]
    for name in ("smp_lib_folder_under", "smp_lib_lamps", "smp_lib_busy", "smp_lib_put_abort", "smp_lib_lamp_bytes"):
        assert start <= syms[name] < start + cpage.HOT.pins[-1], name
    # The rule the padding serves (cpage.HOT, cbuild.HotLayout): .rodata and .data start at rodata_at / data_at in a
    # 2 KiB window (the D-cache sets of the hot data), in order after .text, and the image stays inside the renderer's
    # span (pages.C_SPAN, which coldfire.py's compose also refuses past). Until 2026-12-25 this test also held 2.0.0's
    # addresses (.text below 0x46ABA200, .rodata's first window); 2.1 took .rodata and .data a window higher on
    # purpose (pages.STEREO_ROOM, XFER_ROOM: OCT, USB TRANSFER, USED IN), so they were a snapshot of 2.0.0, not a rule.
    hot, ro_end, da = cpage.HOT, lay["c_rodata_end"], lay["c_data_start"]
    ro = (lay["c_text_end"] - hot.rodata_at + hot.align - 1) // hot.align * hot.align + hot.rodata_at
    assert lay["c_text_end"] <= ro < ro_end <= da < lay["c_image_end"] <= pages.C_LOAD + pages.C_SPAN
    assert da % hot.align == hot.data_at
    assert da == (ro_end - hot.data_at + hot.align - 1) // hot.align * hot.align + hot.data_at   # no window skipped
