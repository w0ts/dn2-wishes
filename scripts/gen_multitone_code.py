"""Compile Multitone stage 1's kernel chunk ahead of time, for `dnfw mods` (docs/design/multitone/multiboot.md, stage 1).

    python scripts/gen_multitone_code.py [--check]

csrc/multitone/kernel.c (the half after the reset: mt_init, mt_read), stage1.c (the half before it: mt1_late), depack.S
(its depacker), list.c (the PLAY list's scan), menu.c (the fast PLAY menu: mt1_menu), msg.c (the boot messages),
s1hook.S (mt1_hook, the decision point's edit), s1rx.c and s1rxhook.S (the firmware receiver 7D 03, guestrx.c's code:
mt1_rx_hook, the SysEx router's edit), fmtguard.c and fgstate.c (the format guard: the question at the decision
point, mt1_fg_guard, and the boot task's check, mt_fg_state; docs/design/multitone/format-guard.md) and nobs.c (the chain without the reset: mt_nobs; its stock start-up bytes in
nobs_ref.h, scripts/gen_multitone_nobs_ref.py), and stage 1 as a member of the shared data rule (MEMBER below:
s1member.c, with mt1_poll, the UI loop's edit, and the shared csrc/mtdata C, with stage 1's MTFW descriptor, dnfw.multitone.mtfw.stock_descriptor, as MT_FW_DESC),
linked at MT_LOAD, into src/dnfw/mods/multitone_code.json (with "mt_date", the build date compiled in as MT1_DATE,
2026-11-28): the image (its head,
mt_head, first), the init entry
and the symbols the build and the gate check. --check writes nothing: exit 0 only if the committed file is what the
sources compile to now (the
gate's code-fresh step runs it).
"""

from __future__ import annotations

import importlib
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "multitone"
OUT = ROOT / "src/dnfw/mods/multitone_code.json"
MT_LOAD = 0x47F00000                              # csrc/multitone/mt.h MT_LOAD
MT_MARK = 0x47F0FF00                              # mt.h MT_MARK: the chunk (code, data, BSS) stays below it
MT_HEAD = 16                                      # mt.h struct mt_head: data (magic, build id, state, spare)
ENTRIES = ["mt_init", "mt_read", "mt1_hook", "mt1_late", "mt_head", "mt1_poll", "mt1_rx_hook", "mt_fg_state",
           "mt1_ps_load_stub", "mt1_ps_save_stub", "mt112_mram_store", "mt112_next", "mt112_slot_tail",
           "mt_slotchk_load_hook", "mt_ro_wp_hook", "mt1_pj_loaded_stub", "mt1_pj_new_stub"]
SYMBOLS = ENTRIES + ["mt_state", "mt1_state", "mt_tramp", "mt1_list", "mt_crc_init", "mt1_menu", "mt1_fm",
                     "mt1_list_scan", "mt1_msg", "mt1_font", "mt1_font_s", "mt1_show",
                     "mt1_panel_quiet", "mt1_quiet", "mt_rx_poll", "mt1_show_bar", "mt1_bar", "mt1_depack", "mt_rx",
                     "mt1_mem", "mt1_desc", "mt1_dma", "mt1_ps_load", "mt1_ps_save", "mt1_member_poll",
                     "mt112_armed", "mt112_state", "mt112_asked",
                     "mt112_verdict", "mt112_boot", "mt112_poll", "mt112_ws_writes", "mt112_slot_writes",
                     "mt1_member_late", "mt112_slot_written", "mt_ro_bits", "mt_sc_state", "mt_sc_checks",
                     "mt_sc_skips", "mt_slotchk_poll", "mt1_switches", "mt112_loads", "mt112_mram_d0",
                     "mt112_mram_held", "mt112_bank", "mt112_next_held", "mt_sc_line", "mt_sc_why", "mt_sc_asks",
                     "mt_sc_yes", "mt_sc_no", "mt_sc_loads", "mt_ro_refusals", "mt112_unsaved",
                     "mt1_q_dirty", "mt1_q_idle", "mt1_q_late", "mt1_fg", "mt1_fg_guard",
           "rx_next", "rx_why", "mt1_early", "mt1_early_st", "mt1_io_early", "mt1_decide", "mt1_dfr", "e_mmc_st",
           "e_keys_st", "e_panel_st", "e_before", "e_after", "mt1_early_leave", "mt_boot_staged", "mt1_rx_any", "mt1_dbg_poll"]
# stage 1 as a member of the shared data rule (the shared-data plan's section 14): s1member.c (its identity, the
# project stamp at settings SAVE, the settings' record and cells, mt1_poll: the member's UI-loop work), the
# shared C (csrc/mtdata: record.c, stamp.c, boot.c, boot112.c, slotchk.c, slotchk112.c through s1rec.c, s1stp.c,
# s1bootc.c, s1boot.c, s1slotc.c, s1slot.c) and its hooks (boot112.S, slotchk112.S)
# the early decision (nobs2 B2, docs/design/multitone/nobs2.md section 9): s1early.c and the three polled drivers (the
# +Drive read only: scripts/check_early_readonly.py), with MT1_EARLY defined for the whole chunk
EARLY = ["e_save.c", "e_keys.c", "e_panel.c", "e_mmc.c"]
MEMBER = ["s1member.c", "s1quest.c", "s1rec.c", "s1stp.c", "s1bootc.c", "s1boot.c", "s1slotc.c", "s1slot.c"]


# the debug channel (csrc/multitone/s1dbg.c, 2026-11-29): Wishes' test channel (csrc/devtest/devtest.c, whitelist.c,
# built with DT_STAGE1) in its own CODE chunk at DBG_LOAD (Wishes' C chunk's address: RAM stock 1.12 never writes,
# src/dnfw/mods/stock112_writes.json; the gate's rammap checks it), linked first: the kernel gets its bounds
DBG_LOAD, DBG_TOP = 0x46A40000, 0x46A50000
# (2026-12-01) and the type guard (s1type.c, s1type.S: the User's B1 + B2), which reads and writes five of the kernel's
# words: the kernel is linked first (its bound on the chunk's entries is the chunk's whole window, DBG_TOP), and the
# chunk gets their addresses
DBG_SRC = [SRC / "s1dbg.c", SRC / "s1type.c", SRC / "s1type.S", ROOT / "csrc/devtest/devtest.c",
           ROOT / "csrc/devtest/whitelist.c"]
DBG_SYMBOLS = ["s1dbg_head", "s1dbg_rx", "s1dbg_poll", "s1dbg_hlog", "dt_rx", "dt_poll", "dt_sw",
               "s1t_state", "s1t_mapped", "s1t_restored", "s1t_mismatch", "s1t_held", "s1t_asked", "s1t_asks",
               "s1t_next_held", "s1t_load", "s1t_save", "s1t_load_stub", "s1t_save_stub", "s1t_boot", "s1t_poll"]
DBG_KERNEL = {"S1T_MEMBER": "mt1_mem", "S1T_RO_BITS": "mt_ro_bits", "S1T_ARMED": "mt112_armed",
              "S1T_ASKED": "mt112_asked", "S1T_SC_STATE": "mt_sc_state"}


if DBG_LOAD & 0xFFFF or DBG_TOP - DBG_LOAD != 0x10000:
    raise SystemExit("the debug chunk's window must be 64 KiB at a 64 KiB boundary (s1rx.c s1dbg's one mask test)")


def build_dbg(cbuild, date: str, code):
    """the debug channel's chunk (its head, s1dbg_head, first), with the kernel CODE's addresses the type guard uses"""
    kernel = {k: f"0x{code[sym]:08x}u" for k, sym in DBG_KERNEL.items()}
    dbg = cbuild.build(DBG_SRC, base=DBG_LOAD, entries=["s1dbg_head"], include=[SRC, ROOT / "csrc/devtest"],
                       defines={"DT_STAGE1": "1", "MOD_VERSION": '"' + mt_release() + '"', **kernel})
    if dbg["s1dbg_head"] != DBG_LOAD:
        raise SystemExit(f"s1dbg_head is at 0x{dbg['s1dbg_head']:08x}, not the debug chunk's first byte")
    if dbg.end > DBG_TOP:
        raise SystemExit(f"the debug chunk ends at 0x{dbg.end:08x}, over 0x{DBG_TOP:08x}")
    return dbg


def mt_release() -> str:
    """s1.h MT1_RELEASE (BUILDINFO's version field)"""
    for line in (SRC / "s1.h").read_text().splitlines():
        if line.startswith("#define MT1_RELEASE"):
            return line.split('"')[1]
    raise SystemExit("s1.h has no MT1_RELEASE")


def mt_date(check: bool) -> str:
    """Multitone's build date (s1.h MT1_DATE, shown with MT1_RELEASE when stage 1 boots as itself; 2026-11-28): the
    source commit's, YYYY-MM-DD, as Wishes' (dnfw.modversion.mod_date: DNFW_MOD_DATE, else the tree's HEAD commit);
    --check takes the one recorded in the JSON, so the committed code is checked byte for byte"""
    modversion = importlib.import_module("dnfw.modversion")
    if check:
        try:
            os.environ[modversion.DATE_ENV] = json.loads(OUT.read_text())["mt_date"]
        except (OSError, ValueError, KeyError):
            raise SystemExit(f"{OUT.relative_to(ROOT)} records no build date: STALE (run scripts/gen_multitone_code.py)")
    return modversion.mod_date()


def main() -> int:
    sys.path.insert(0, str(ROOT / "src"))
    cbuild = importlib.import_module("dnfw.patch.cbuild")
    mtfw = importlib.import_module("dnfw.multitone.mtfw")
    date = mt_date("--check" in sys.argv[1:])
    code = cbuild.build([SRC / "kernel.c", SRC / "stage1.c", SRC / "depack.S", SRC / "list.c", SRC / "menu.c",
                         SRC / "msg.c", SRC / "s1hook.S", SRC / "s1rx.c", SRC / "s1rxhook.S",
                         SRC / "fmtguard.c", SRC / "fgstate.c", SRC / "s1early.c"]
                        + [SRC / "early" / f for f in EARLY]   # nobs.c left out since 2026-11-27: the route without the reset wipes the +Drive
                        + [SRC / f for f in MEMBER] + [ROOT / "csrc/mtdata/boot112.S", ROOT / "csrc/mtdata/slotchk112.S"],
                        base=MT_LOAD, entries=ENTRIES, include=[SRC],
                        defines={"MT_FW_DESC": mtfw.c_initializer(mtfw.stock_descriptor()),
                                 "MT1_DATE": f'"{date}"', "MT1_EARLY": "1",
                                 "S1DBG_LOAD": f"0x{DBG_LOAD:08x}u", "S1DBG_END": f"0x{DBG_TOP:08x}u"})
    dbg = build_dbg(cbuild, date, code)
    if code["mt_head"] != MT_LOAD:
        raise SystemExit(f"mt_head is at 0x{code['mt_head']:08x}, not the chunk's first byte")
    end = MT_LOAD + len(code.image) + code.bss
    if end > MT_MARK:
        raise SystemExit(f"the chunk ends at 0x{end:08x}, over the MBHO mark at 0x{MT_MARK:08x}")
    spec = {"os": "Digitone II 1.12", "mt_date": date, "load": MT_LOAD, "init": code["mt_init"], "bss": code.bss,
            "symbols": {k: code[k] for k in SYMBOLS},
            "const_end": code["__data_start"],    # head, code and constants: the RAM guard's constant span
            "code_start": MT_LOAD + MT_HEAD,      # after the head: what the ColdFire check scans (to text_end)
            "text_end": code["__text_end"],       # the code's end: its constants after it are data, never run (as
                                                  # ship_gate.py scans Wishes' C chunk to its __text_end)
            "code": code.image.hex(),
            "dbg": {"load": DBG_LOAD, "bss": dbg.bss, "end": dbg.end, "text_end": dbg["__text_end"],
                    "const_end": dbg["__data_start"], "symbols": {k: dbg[k] for k in DBG_SYMBOLS},
                    "code": dbg.image.hex()}}
    text = (json.dumps(spec, indent=1) + "\n").encode()
    if "--check" in sys.argv[1:]:
        same = OUT.exists() and OUT.read_bytes() == text
        print(f"{OUT.relative_to(ROOT)} {'matches' if same else 'is STALE against'} csrc/multitone")
        return 0 if same else 1
    OUT.write_bytes(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {len(code.image):,} B + {code.bss} B BSS at 0x{MT_LOAD:08x}, "
          f"init 0x{code['mt_init']:08x}, hook 0x{code['mt1_hook']:08x}; ends 0x{end:08x}, "
          f"{MT_MARK - end:,} B below the mark; debug channel {len(dbg.image):,} B + {dbg.bss} B BSS at "
          f"0x{DBG_LOAD:08x} (to 0x{dbg.end:08x}, {DBG_TOP - dbg.end:,} B free)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
