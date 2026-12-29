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
import struct
import zlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "csrc" / "multitone"
OUT = ROOT / "src/dnfw/mods/multitone_code.json"
MT_LOAD = 0x47F00000                              # csrc/multitone/mt.h MT_LOAD
MT_MARK = 0x47F0FF00                              # mt.h MT_MARK: the chunk (code, data, BSS) stays below it
MT_HEAD = 16                                      # mt.h struct mt_head: data (magic, build id, state, spare)
# (2026-12-12, the User via the Multitone session: Multitone 1.1.0) the 512 B sectors stage 1 hands to stock's +Drive
# block read (0x4012c87a), outside every chunk: the read fills a 16-aligned whole-sector destination by eSDHC DMA, and
# the RAM guard (scripts/emulib/ramguard.py) refuses a DMA write into a chunk the build places. The kernel's at the top
# of its own RAM, below the MBHO mark (the chunk now ends below them: S1_SEC_KERNEL); the debug chunk's at the top of its
# window (DBG_TOP; the chunk ends below them). Each is read or cleared before it is looked at. The shared C takes the
# Wishes names (guestrx.c, slotchk112.c: WR_SEC_<NAME>), stage 1's own files MT1_SEC_<NAME>. The two buffers stage 1
# only writes from (s1member.c cwork, fgstate.c dfr_sec: a write's DMA reads RAM, it never changes it) stay .data.
S1_SECS_KERNEL = (("WR_SEC_GUESTRX", "guestrx.c sec (s1rx.c): the 7D 03 receiver"),
                  ("WR_SEC_SLOTCHK_HEAD", "slotchk112.c head (s1slot.c): a slot project's header"),
                  ("WR_SEC_SLOTCHK_STAMP", "slotchk112.c stamp: its stamp"),
                  ("MT1_SEC_STAGE1", "stage1.c sector: the root, the slots' headers"),
                  ("MT1_SEC_MEMBER", "s1member.c csec: the UI loop's cells"),
                  ("MT1_SEC_BOOT112", "boot112.c's sector (s1boot.c MT112_DMA; was s1member.c mt1_dma)"))
S1_SEC_KERNEL = MT_MARK - 0x200 * len(S1_SECS_KERNEL)          # 0x47F0F300
# (MT111, 2026-12-28: the 1.11 guests' tables needed 88 B the kernel did not have) the format guard's sector moved to the
# debug window's top: only stage 1's own decision reads into it (fmtguard.c, the host's power-on, never a guest), and the
# debug window is stage 1's RAM then. The kernel's build gets these addresses too.
S1_SECS_DBG = (("MT1_SEC_SP_W", "s1sp.c wsec: the sidecar, stock's saver task"),
               ("MT1_SEC_SP_R", "s1sp.c rsec: the sidecar, the MIDI task"),
               ("MT1_SEC_HLOG", "s1dbg.c hl_sec: the slot-header recorder"),
               ("MT1_SEC_FMTGUARD", "fmtguard.c fgsec (the kernel's): the format guard's reads"))
ENTRIES = ["mt_init", "mt_read", "mt1_hook", "mt1_late", "mt_head", "mt1_poll", "mt1_rx_hook", "mt_fg_state",
           "mt1_ps_load_stub", "mt1_ps_save_stub", "mt112_mram_store", "mt112_next", "mt112_slot_tail",
           "mt_slotchk_load_hook", "mt_ro_wp_hook", "mt1_pj_loaded_stub", "mt1_pj_new_stub", "mt1_screen"]
SYMBOLS = ENTRIES + ["mt_state", "mt1_state", "mt_tramp", "mt1_list", "mt_crc_init", "mt1_menu", "mt1_fm",
                     "mt1_list_scan", "mt1_msg", "mt1_font", "mt1_font_s", "mt1_show",
                     "mt1_panel_quiet", "mt1_quiet", "mt_rx_poll", "mt1_show_bar", "mt1_bar", "mt1_depack", "mt_rx",
                     "mt1_mem", "mt1_desc", "mt1_ps_load", "mt1_ps_save", "mt1_member_poll",
                     "mt112_armed", "mt112_state", "mt112_asked",
                     "mt112_verdict", "mt112_boot", "mt112_poll", "mt112_ws_writes", "mt112_slot_writes",
                     "mt1_member_late", "mt112_slot_written", "mt_ro_bits", "mt_sc_state", "mt_sc_checks",
                     "mt_sc_skips", "mt_slotchk_poll", "mt1_switches", "mt112_loads", "mt112_mram_d0",
                     "mt112_mram_held", "mt112_bank", "mt112_next_held", "mt_sc_line", "mt_sc_why", "mt_sc_asks",
                     "mt_sc_yes", "mt_sc_no", "mt_sc_loads", "mt_ro_refusals", "mt112_unsaved", "mt112_q_vt", "mt112_q_nos",
                     "mt1_q_dirty", "mt1_q_idle", "mt1_q_late", "mt1_fg", "mt1_fg_guard",
           "rx_next", "rx_why", "mt1_early", "mt1_early_st", "mt1_io_early", "mt1_decide", "mt1_dfr", "e_mmc_st",
           "e_keys_st", "e_panel_st", "e_before", "e_after", "mt1_early_leave", "mt_boot_staged", "mt1_rx_any", "mt1_dbg_poll",
           "rx_on", "rx_slot", "rx_len", "rp", "rx_busy", "rx_restart", "rx_restart_at",   # (1.2.2: emu_mt_restart.py)
           "mt_slotchk_load", "mt1_erase", "mt_slot_sector"]   # (2026-12-12: the dmasecs step calls them)
# stage 1 as a member of the shared data rule (the shared-data plan's section 14): s1member.c (its identity, the
# project stamp at settings SAVE, the settings' record and cells, mt1_poll: the member's UI-loop work), the
# shared C (csrc/mtdata: record.c, stamp.c, boot.c, boot112.c, slotchk.c, slotchk112.c through s1rec.c, s1stp.c,
# s1bootc.c, s1boot.c, s1slotc.c, s1slot.c) and its hooks (boot112.S, slotchk112.S)
# the early decision (nobs2 B2, docs/design/multitone/nobs2.md section 9): s1early.c and the three polled drivers (the
# +Drive read only: scripts/check_early_readonly.py), with MT1_EARLY defined for the whole chunk
# MT1_KERNEL (2026-12-11, the kept stamp: the chunk was 640 B over the mark): the helpers s1.h and fgsites.h define in
# every file that includes them (mt1_slot2_room, mt_fg_bytes, mt_fg_sites) are linked once, kernel.c's
EARLY = ["e_save.c", "e_keys.c", "e_panel.c", "e_mmc.c"]
MEMBER = ["s1member.c", "s1quest.c", "s1rec.c", "s1stp.c", "s1bootc.c", "s1boot.c", "s1slotc.c", "s1slot.c"]


# the debug channel (csrc/multitone/s1dbg.c, 2026-11-29): Wishes' test channel (csrc/devtest/devtest.c, whitelist.c,
# built with DT_STAGE1) in its own CODE chunk at DBG_LOAD (Wishes' C chunk's address: RAM stock 1.12 never writes,
# src/dnfw/mods/stock112_writes.json; the gate's rammap checks it), linked first: the kernel gets its bounds
DBG_LOAD, DBG_TOP = 0x46A40000, 0x46A50000
S1_SEC_DBG = DBG_TOP - 0x200 * len(S1_SECS_DBG)                # 0x46A4F800 (S1_SECS_KERNEL's comment)


def s1_secs(rows, base: int) -> dict[str, int]:
    """each sector's address, in order from BASE (16-aligned)"""
    assert base % 16 == 0
    return {name: base + 0x200 * k for k, (name, _what) in enumerate(rows)}
# its head (s1rx.c struct s1dbg_head): magic, version, then the entries rx, poll, hlog, screen (version 3, 2026-12-05);
# its code starts after it (the ColdFire check scans from there: dbg code_start)
DBG_VERSION, DBG_ENTRIES = 3, 4
DBG_HEAD = 8 + 4 * DBG_ENTRIES
# (2026-12-01) and the type guard (s1type.c, s1type.S: the User's B2; B1 and its question removed 2026-12-04), which
# reads and writes two of the kernel's words: the kernel is linked first (its bound on the chunk's entries is the
# chunk's whole window, DBG_TOP), and the chunk gets their addresses; (2026-12-05, 1.0.1) and the install's box
# (s1ipbox.c, head version 3: the kernel had 32 B left), which runs the kernel's mt_rx and reads its state
# (2026-12-10) and the sample sidecar (s1sp.c, s1sp.S: the empty sidecar after a slot write, 7D 03 SIDECAR; the kernel
# had 16 B left), with the shared C it runs (csrc/mtdata: sidecar.c, slotchk.c, stamp.c's mt_crc32)
# (2026-12-10, Multitone 1.1) the sidecar's code moved into the services chunk: s1sp reaches it through the forwarders
DBG_SRC = [SRC / "s1dbg.c", SRC / "s1type.c", SRC / "s1type.S", SRC / "s1ipbox.c", ROOT / "csrc/devtest/devtest.c",
           ROOT / "csrc/devtest/whitelist.c", SRC / "s1sp.c", SRC / "s1sp.S", ROOT / "csrc/mtdata/svstub.c",
           ROOT / "csrc/mtdata/svstub.S", ROOT / "csrc/mtdata/slotchk.c", ROOT / "csrc/mtdata/stamp.c"]
DBG_SYMBOLS = ["s1dbg_head", "s1dbg_rx", "s1dbg_poll", "s1dbg_hlog", "dt_rx", "dt_poll", "dt_sw",
               "s1t_state", "s1t_mapped", "s1t_restored", "s1t_mismatch", "s1t_boot_closed",
               "s1t_load", "s1t_save", "s1t_load_stub", "s1t_save_stub", "s1t_boot", "s1t_poll",
               "s1ip_rx", "s1ip_poll", "s1ip_screen", "ip_phase", "ip_last", "ip_slot", "ip_starts", "ip_ends", "ip_key",
               "ip_dirty", "ip_draws", "ip_text", "ip_set", "s1sp_state", "s1sp_writes", "s1sp_fails", "s1sp_cmds",
               "s1sp_written", "s1sp_tail", "s1sp_boot"]
DBG_KERNEL = {"S1T_MEMBER": "mt1_mem", "S1T_ASKED": "mt112_asked", "S1T_QVT": "mt112_q_vt",
              # (2026-12-05, 1.0.1) the install's box (s1ipbox.c): the kernel's receiver, run from the chunk, and its
              # state, read there (guestrx.c's statics: each name defined once in the kernel's sources), and the
              # kernel's two windows the box never covers
              "S1IP_MT_RX": "mt_rx", "S1IP_RX_ON": "rx_on", "S1IP_RX_SLOT": "rx_slot", "S1IP_RX_NEXT": "rx_next",
              "S1IP_RX_LEN": "rx_len", "S1IP_RP": "rp", "S1IP_ASKED": "mt112_asked", "S1IP_SC_STATE": "mt_sc_state",
              # (2026-12-10) the sample sidecar (s1sp.c): the kernel's slot tail it replaces and replays, and the
              # receiver's held state it answers SIDECAR by
              "S1SP_KTAIL": "mt112_slot_tail", "S1SP_KWRITTEN": "mt112_slot_written", "S1SP_STATE": "mt1_state",
              "S1SP_FORGETTING": "rx_forgetting"}


# (2026-12-10, Multitone 1.1) the services (csrc/mtdata/services.h, docs/design/multitone/services.md): code stage 1
# keeps resident for the guests it boots, in its own CODE chunk at SV_LOAD (mt.h MT_WIN_END: the window's top 64 KiB,
# below the kernel; nothing is staged there), loaded before the kernel's chunk. The table (mt_sv_head) first; no data,
# no BSS; its len and CRC (mt_crc32 from SV_BODY) are written into the linked bytes here.
SV_LOAD, SV_MAX, SV_BODY, SV_COUNT = 0x47EF0000, 0x10000, 24, 17
# (2026-12-12, services 1.1) entry 16 MT_SV_LIMITS is not code: struct mt_sv_limits (services.h), right after the
# table; the chunk's code starts after it (the ColdFire check scans from SV_FRONT)
SV_LIMITS, SV_LIM_WORDS, SV_LIM_MAGIC = 16, 16, 0x4D544C4D
SV_FRONT = SV_LOAD + SV_BODY + 8 * SV_COUNT + 4 * SV_LIM_WORDS
SV_SRC = [ROOT / "csrc/mtdata" / f for f in ("services.c", "ids.c", "lookup3_dt2.c", "sidecar.c", "slotchk.c", "stamp.c")]


def build_sv(cbuild) -> tuple[bytes, object]:
    """the services chunk: (its bytes with len and crc written in, the link)"""
    major, minor, patch = (int(x) for x in mt_release().split("."))
    sv = cbuild.build(SV_SRC, base=SV_LOAD, entries=["mt_sv_head"], include=[ROOT / "csrc/mtdata"],
                      defines={"MT_SV_RELEASE": f"0x{major << 16 | minor << 8 | patch:06x}u"})
    if sv["mt_sv_head"] != SV_LOAD:
        raise SystemExit(f"mt_sv_head is at 0x{sv['mt_sv_head']:08x}, not the services chunk's first byte")
    if sv.bss or sv["__image_end"] != sv["__data_start"]:
        raise SystemExit(f"the services chunk has {sv['__image_end'] - sv['__data_start']} B of data and {sv.bss} B "
                         "of BSS: its code keeps no state (services.h, THE RULES)")
    image = bytearray(sv.image)
    if len(image) > SV_MAX:
        raise SystemExit(f"the services chunk is {len(image):,} B, over {SV_MAX:,}")
    magic, _ver, count = struct.unpack_from(">3I", image, 0)
    fns = [struct.unpack_from(">2I", image, SV_BODY + 8 * k) for k in range(count)]
    lim = SV_LOAD + SV_BODY + 8 * SV_COUNT
    if magic != 0x4D545356 or count != SV_COUNT or fns[SV_LIMITS] != (lim, 1) or not all(
            SV_FRONT <= f < sv["__text_end"] and caps == 1 for k, (f, caps) in enumerate(fns) if k != SV_LIMITS):
        raise SystemExit("the services table is not MTSV with its entries in the chunk's code, the limits' record "
                         "right after it (services.c)")
    words = struct.unpack_from(f">{SV_LIM_WORDS}I", image, lim - SV_LOAD)
    x = 0
    for w in words[:-1]:
        x ^= w
    if words[0] != SV_LIM_MAGIC or words[2] != 4 * SV_LIM_WORDS or words[-1] != x ^ 0xFFFFFFFF:
        raise SystemExit("the services' limits record (MT_SV_LIMITS) is not MTLM with its size and check word")
    outside = [a for a in sv.abs32 if not SV_LOAD <= struct.unpack_from(">I", image, a - SV_LOAD)[0] < SV_LOAD + len(image)]
    if outside:
        raise SystemExit(f"the services chunk holds addresses outside itself at {[hex(a) for a in outside]}")
    struct.pack_into(">I", image, 12, len(image))
    struct.pack_into(">I", image, 16, zlib.crc32(bytes(image[SV_BODY:])) & 0xFFFFFFFF)   # = mt_crc32
    return bytes(image), sv


if DBG_LOAD & 0xFFFF or DBG_TOP - DBG_LOAD != 0x10000:
    raise SystemExit("the debug chunk's window must be 64 KiB at a 64 KiB boundary (s1rx.c s1dbg's one mask test)")


def build_dbg(cbuild, date: str, code):
    """the debug channel's chunk (its head, s1dbg_head, first), with the kernel CODE's addresses the type guard uses"""
    kernel = {k: f"0x{code[sym]:08x}u" for k, sym in DBG_KERNEL.items()}
    secs = {k: f"0x{v:08x}u" for k, v in s1_secs(S1_SECS_DBG, S1_SEC_DBG).items()}
    dbg = cbuild.build(DBG_SRC, base=DBG_LOAD, entries=["s1dbg_head"], include=[SRC, ROOT / "csrc/devtest"],
                       defines={"DT_STAGE1": "1", "MOD_VERSION": '"' + mt_release() + '"', **kernel, **secs})
    if dbg["s1dbg_head"] != DBG_LOAD:
        raise SystemExit(f"s1dbg_head is at 0x{dbg['s1dbg_head']:08x}, not the debug chunk's first byte")
    if dbg.end > S1_SEC_DBG:
        raise SystemExit(f"the debug chunk ends at 0x{dbg.end:08x}, over its sectors at 0x{S1_SEC_DBG:08x}")
    magic, ver = struct.unpack(">2I", dbg.image[:8])
    entries = struct.unpack(f">{DBG_ENTRIES}I", dbg.image[8:DBG_HEAD])
    if magic != 0x4D544442 or ver != DBG_VERSION or not all(DBG_LOAD + DBG_HEAD <= e < dbg["__text_end"] for e in entries):
        raise SystemExit(f"the debug chunk's head is not MTDB version {DBG_VERSION} with {DBG_ENTRIES} entries in its "
                         f"code (s1dbg.c S1DBG_VERSION, struct s1dbg_head)")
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
                                 "MT1_DATE": f'"{date}"', "MT1_EARLY": "1", "MT1_KERNEL": "1",
                                 "S1DBG_LOAD": f"0x{DBG_LOAD:08x}u", "S1DBG_END": f"0x{DBG_TOP:08x}u",
                                 **{k: f"0x{v:08x}u" for k, v in s1_secs(S1_SECS_KERNEL, S1_SEC_KERNEL).items()},
                                 **{k: f"0x{v:08x}u" for k, v in s1_secs(S1_SECS_DBG, S1_SEC_DBG).items()}})
    dbg = build_dbg(cbuild, date, code)
    sv_image, sv = build_sv(cbuild)
    if code["mt_head"] != MT_LOAD:
        raise SystemExit(f"mt_head is at 0x{code['mt_head']:08x}, not the chunk's first byte")
    end = MT_LOAD + len(code.image) + code.bss
    if end > S1_SEC_KERNEL:
        raise SystemExit(f"the chunk ends at 0x{end:08x}, over its sectors at 0x{S1_SEC_KERNEL:08x} (below the MBHO "
                         f"mark at 0x{MT_MARK:08x})")
    spec = {"os": "Digitone II 1.12", "mt_date": date, "load": MT_LOAD, "init": code["mt_init"], "bss": code.bss,
            "symbols": {k: code[k] for k in SYMBOLS},
            "const_end": code["__data_start"],    # head, code and constants: the RAM guard's constant span
            "code_start": MT_LOAD + MT_HEAD,      # after the head: what the ColdFire check scans (to text_end)
            "text_end": code["__text_end"],       # the code's end: its constants after it are data, never run (as
                                                  # ship_gate.py scans Wishes' C chunk to its __text_end)
            "code": code.image.hex(),
            "secs": {"kernel": s1_secs(S1_SECS_KERNEL, S1_SEC_KERNEL), "dbg": s1_secs(S1_SECS_DBG, S1_SEC_DBG)},
            "sv": {"load": SV_LOAD, "code_start": SV_FRONT, "end": SV_LOAD + len(sv_image),
                   "text_end": sv["__text_end"], "const_end": SV_LOAD + len(sv_image), "code": sv_image.hex()},
            "dbg": {"load": DBG_LOAD, "code_start": DBG_LOAD + DBG_HEAD, "bss": dbg.bss, "end": dbg.end, "text_end": dbg["__text_end"],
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
          f"{S1_SEC_KERNEL - end:,} B below its sectors; debug channel {len(dbg.image):,} B + {dbg.bss} B BSS at "
          f"0x{DBG_LOAD:08x} (to 0x{dbg.end:08x}, {S1_SEC_DBG - dbg.end:,} B free); services {len(sv_image):,} B at "
          f"0x{SV_LOAD:08x} ({SV_MAX - len(sv_image):,} B free)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
