"""A Wishes guest chained by Multitone stage 1, run LONG: past its UI, as the gate's chain cases never do (guest-hang,
2026-11-27). Emulator only.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1)
    python scripts/emu_guest_long.py STAGE1.syx GUEST.syx --syms WR.json --mode chain|direct|fallback|stop
        --total N --chunk N --json OUT [--png-dir DIR]

  chain     scripts/emu_multitone_s1.py's chain2 run 1 (stage 1 stages the guest, our soft reset), then stage 1 boots
            again over that window and mark WITH run 1's +Drive (the card and what run 1 wrote; run 2 of the gate
            has no card), and the guest runs on for N instructions
  direct    the control: GUEST from its entry, the same card, the same hooks and length
  fallback  stage 1 with the root at pending 1, tries 2: FAILED TWICE, stock 1.12 goes on for N instructions
  stop      stage 1 with STOP held: 1.12 + MULTITONE, stock goes on (the control of fallback)
  safe      three chains of GUEST, the +Drive and SAFE MODE's RAM mark kept from boot to boot (safe_mode below;
            --sm-syms: the guest commit's safemode_code.json)
  guest2x   the gate's s1:guest2x (2026-11-27): two chains in one power-on, the +Drive and the RAM kept, and an
            older build's SAFE mark before the second: the second must boot the guest normally (guest2x below);
            and in both the guest's bar keeps moving from its DSP upload to 100 % at its UI (bar_checks, 2026-12-02)

WR.json is the guest's own src/dnfw/mods/waverider_code.json (its source commit's): the text symbols hooked.
Stock's panel UART ring is drained as stock's TX-done interrupt (0x40001e7c) does it, each time stock's sender waits
for room and at every chunk's end (the emulator runs no eDMA to its end). What is recorded: every call of the hooked
routines with its instruction count, stock's panel frames (panel_diff) and groups and shows, the glass after each
show (the panel as the groups make it), soft resets (RCR), stock's fault reporter, and the PC at every chunk's end
(a hang shows as one place). Not modelled: the panel controller (its protocol state, its keys), real time (the
timers run by instruction count), the +Drive's real contents (a sparse card: the root, the slot, zeros elsewhere).
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import shutil
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

import emu_multitone_p1 as P1
import emu_multitone_p3 as P3
import emu_multitone_s1 as S1
from emu import dspboot
from emulib import quickboot
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_PC, UC_M68K_REG_SR

R_BUSY, R_END, R_QUEUED, R_SENT, R_BASE, R_PREV = 0x4058E5BC, 0x4058E5D0, 0x4058E5D8, 0x4058E5DC, 0x4058E5C4, \
    0x4058E5C0
R1K_COUNT = 0x4058E5E8
T_SADDR, T_CITER, T_BITER = 0xFC045460, 0xFC045474, 0xFC04547C
RING_WAIT = 0x4000221C
REPORTER = 0x4011ED4A
RCR = 0xEC090000
PANEL_DIFF = 0x40131FD2                          # stock 1.12 panel_diff (display-path.md)
HOOKED = ("sm_late", "sm_poll", "sm_reset_safe", "mt_healthy", "mt_prog_guest", "mt_prog_step", "mt112_boot",
          "mt_prog_uploaded",
          "mt112_poll", "wr_poll", "mt112_switched")
S1_HOOKED = ("mt1_late", "mt1_poll", "mt1_show", "mt112_boot", "mt112_poll", "mt1_member_poll", "mt1_member_late")
S1_DATA = ("mt112_state", "mt112_asked", "mt112_armed", "mt112_verdict", "mt112_loads", "mt112_ws_writes",
           "mt112_next_held", "mt112_mram_held")
STOCK_CALLS = {"stock_ask_window": 0x40112D0E, "stock_open_view": 0x4011CB9E, "drv_read": 0x4012C87A,
               "drv_write": 0x4012CA60, "full_frame": 0x40131F54}


def u32(uc, a):
    return struct.unpack(">I", bytes(uc.mem_read(a, 4)))[0]


def complete(uc, log):
    """stock's panel UART TX-done interrupts (0x40001e7c; the 1 KiB ring's end, 0x40001d80), until nothing is in flight"""
    for _ in range(4):
        busy = u32(uc, R_BUSY)
        if busy == 2:                                   # the 1 KiB ring (interrupt-driven bytes): its end
            uc.mem_write(R1K_COUNT, bytes(4))
            uc.mem_write(R_BUSY, struct.pack(">I", u32(uc, R_PREV)))
            log["ring1k_done"] += 1
            continue
        if busy != 1:
            return
        end, queued = u32(uc, R_END), struct.unpack(">i", bytes(uc.mem_read(R_QUEUED, 4)))[0]
        uc.mem_write(R_SENT, struct.pack(">I", end))
        log["dma_done"] += 1
        if queued > 0:
            uc.mem_write(T_SADDR, struct.pack(">I", (end + u32(uc, R_BASE)) & 0xFFFFFFFF))
            uc.mem_write(T_CITER, struct.pack(">H", queued & 0xFFFF))
            uc.mem_write(T_BITER, struct.pack(">H", queued & 0xFFFF))
            uc.mem_write(R_END, struct.pack(">I", (end + queued) & 0xFFF))
            uc.mem_write(R_QUEUED, bytes(4))
        else:
            uc.mem_write(R_BUSY, bytes(4))
            return


def bar_pct(glass) -> int | None:
    """the boot frame's bar on GLASS (emu_multitone_s1.render: a frame from x 13 to 114 on rows 28..35, PCT of its 100
    inner columns filled on rows 30..33) -> PCT, or None when the glass holds no such frame"""
    def px(x, y):
        return glass[(7 - y // 8) + 8 * x] >> (y % 8) & 1
    y0 = S1.BAR_Y
    if not all(px(x, y) for x in (13, 114) for y in range(y0, y0 + 8)):
        return None
    filled = [px(x, y0 + 2) for x in range(14, 114)]
    pct = sum(filled)
    return pct if filled == [1] * pct + [0] * (100 - pct) else None


BAR_MAX_WAIT = 20                                  # % of the stretch after the upload, the longest the bar may stand
BAR_MIN_LAST = 95                                  # % the bar shows before the first UI pass's 100


def bar_checks(rec: dict, tag: str) -> tuple[dict, list]:
    """the guest's bar from its DSP upload to its first UI pass (csrc/multitone/guestbar.c, 2026-12-02; the User: "the
    progress bar in wishes stops at about 70%, and then we go to the UI after a pause"): every frame shown a bar, only
    rising; it keeps moving through stock's boot (no wait longer than BAR_MAX_WAIT % of that stretch, by instruction
    count: the emulator's, not the DN2's time), stands at BAR_MIN_LAST % or more before the UI, 100 % at the UI pass.
    -> (checks, [(instructions after the upload, pct)])"""
    first = {}
    for n_, name, k, _ in rec.get("events") or []:
        if k == 1:
            first.setdefault(name, n_)
    up, ui = first.get("mt_prog_uploaded"), first.get("sm_poll")
    if up is None or ui is None or ui <= up:
        return {f"{tag}: the guest's bar: its DSP upload and its first UI pass reached": False}, []
    shows = [(n_, p, at_ui) for n_, p, at_ui in rec.get("bar_shows") or [] if n_ >= up]
    upto = next((k for k, (_, _, at_ui) in enumerate(shows) if at_ui), None)  # the UI pass's frame: the first in it
    seq = shows[:upto + 1] if upto is not None else shows
    pcts = [p for _, p, _ in seq]
    marks = [up] + [n_ for n_, _, _ in seq[:-1]] + [ui]
    wait = max(b - a for a, b in zip(marks, marks[1:]))
    span = ui - up
    c = {f"{tag}: the guest's bar after its DSP upload: {len(pcts)} frames, each a bar, only rising "
         f"({pcts[:1]} .. {pcts[-2:]})": bool(pcts) and None not in pcts and all(a < b for a, b in zip(pcts, pcts[1:])),
         f"{tag}: ... it keeps moving to the UI: the longest wait {100 * wait // span} % of the {span / 1e6:.0f} M "
         f"instructions (at most {BAR_MAX_WAIT} %)": 100 * wait <= BAR_MAX_WAIT * span,
         f"{tag}: ... at {pcts[-2] if len(pcts) > 1 else None} % just before the UI (at least {BAR_MIN_LAST} %)":
             len(pcts) > 1 and pcts[-2] is not None and pcts[-2] >= BAR_MIN_LAST,
         f"{tag}: ... 100 % at the first UI pass": upto is not None and pcts[-1] == 100}
    return c, [(n_ - up, p) for n_, p, _ in seq]


def card_with(src: pathlib.Path, overlay: dict, dst: pathlib.Path) -> None:
    """SRC with run 1's writes (the emulated card's overlay: byte offset -> value) applied, as the next boot reads it"""
    shutil.copyfile(src, dst)
    with open(dst, "r+b") as f:
        for off in sorted(overlay):
            f.seek(off)
            f.write(bytes([overlay[off]]))


def run_long(rec, uc, start, total, chunk, syms, img, png_dir, tag):
    """the hooks, then the run in chunks; RECORD gets the timeline"""
    n = [0]
    glass = bytearray(1024)
    calls = collections.Counter()
    ours = (min(syms.values()), max(syms.values()) + 0x1000) if syms else (0, 0)   # our C chunk's code
    rec.update({"events": [], "pcs": [], "faults": [], "resets": [], "shows": 0, "groups": 0, "frames": 0,
                "dma_done": 0, "ring1k_done": 0, "ring_waits": 0, "glass_at": [], "bar_shows": []})

    def ev(name):
        def h(u, a, s, d):
            calls[name] += 1
            if calls[name] <= 3 or name in ("sm_reset_safe", "mt_healthy", "mt112_boot", "mt_prog_guest",
                                            "stock_ask_window"):
                rec["events"].append((n[0], name, calls[name], hex(u.reg_read(UC_M68K_REG_SR))))
        return h

    for name in HOOKED:
        a = syms.get(name)
        if a:
            uc.hook_add(UC_HOOK_CODE, ev(name), begin=a, end=a)
    for name, a in STOCK_CALLS.items():
        uc.hook_add(UC_HOOK_CODE, ev(name), begin=a, end=a)

    def on_group(u, a, s, d):
        sp = u.reg_read(UC_M68K_REG_A7)
        col, page, ptr = struct.unpack(">III", bytes(u.mem_read(sp + 4, 12)))
        data = bytes(u.mem_read(ptr, 8))
        for k in range(8):
            if col + k < 128 and page < 8:
                glass[page + 8 * (col + k)] = data[k]
        rec["groups"] += 1

    def on_show(u, a, s, d):
        rec["shows"] += 1
        rec["last_show_n"] = n[0]
        ret = u32(u, u.reg_read(UC_M68K_REG_A7))
        if calls["sm_poll"] <= 1 and ours[0] <= ret < ours[1] and len(rec["bar_shows"]) < 600:
            rec["bar_shows"].append((n[0], bar_pct(glass), calls["sm_poll"]))   # the guest's own shows: its bar
        if png_dir is not None and (rec["shows"] <= 12 or rec["shows"] % 25 == 0):
            from emu import panel
            p = png_dir / f"{tag}_show{rec['shows']:04d}_{n[0] // 1_000_000}M.png"
            panel.write_png(bytes(glass), str(p))
            rec["glass_at"].append((n[0], rec["shows"], p.name))

    def on_frame(u, a, s, d):
        rec["frames"] += 1
        if rec["frames"] <= 3:
            rec["events"].append((n[0], "panel_diff", rec["frames"], ""))

    def on_fault(u, a, s, d):
        from unicorn.m68k_const import UC_M68K_REG_A2
        a2 = u.reg_read(UC_M68K_REG_A2)
        try:
            what = bytes(u.mem_read(a2, 16)).hex()
        except UcError:
            what = ""
        rec["faults"].append((n[0], hex(a2), what))
        u.emu_stop()

    def on_rcr(u, acc, a, size, v, d):
        if v & 0x80:
            ring = {k: u32(u, ad) for k, ad in (("busy", R_BUSY), ("end", R_END), ("queued", R_QUEUED),
                                                ("sent", R_SENT))}
            ring["dma_count"] = struct.unpack(">H", bytes(u.mem_read(T_CITER, 2)))[0]
            rec["resets"].append((n[0], hex(u.reg_read(UC_M68K_REG_PC)), ring, rec.get("last_show_n")))
            u.emu_stop()

    def on_wait(u, a, s, d):
        rec["ring_waits"] += 1
        complete(u, rec)

    uc.hook_add(UC_HOOK_CODE, on_group, begin=S1.P_GROUP, end=S1.P_GROUP)
    uc.hook_add(UC_HOOK_CODE, on_show, begin=S1.P_SHOW, end=S1.P_SHOW)
    uc.hook_add(UC_HOOK_CODE, on_frame, begin=PANEL_DIFF, end=PANEL_DIFF)
    uc.hook_add(UC_HOOK_CODE, on_fault, begin=REPORTER, end=REPORTER)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=RCR, end=RCR)
    uc.hook_add(UC_HOOK_CODE, on_wait, begin=RING_WAIT, end=RING_WAIT)
    pc = start
    stop = "limit"
    while n[0] < total:
        try:
            uc.emu_start(pc, 0, count=chunk)
        except UcError as e:
            stop = f"emulator: {e} at {hex(uc.reg_read(UC_M68K_REG_PC))}"
            break
        n[0] += chunk
        pc = uc.reg_read(UC_M68K_REG_PC)
        rec["pcs"].append((n[0], hex(pc), hex(uc.reg_read(UC_M68K_REG_SR))))
        complete(uc, rec)
        if rec["faults"] or rec["resets"]:
            stop = "fault" if rec["faults"] else "soft reset"
            break
        if n[0] % (chunk * 20) == 0:
            print(f"  [{tag}] {n[0] // 1_000_000} M: frames {rec['frames']} shows {rec['shows']} calls "
                  f"{dict(calls)} pc {hex(pc)}", flush=True)
    rec["stop"], rec["n"], rec["calls"] = stop, n[0], dict(calls)
    rec["glass_end"] = bytes(glass).hex()
    if png_dir is not None:
        from emu import panel
        panel.write_png(bytes(glass), str(png_dir / f"{tag}_end.png"))
    tail = rec["pcs"][-20:]
    rec["pc_tail_distinct"] = sorted({p for _, p, _ in tail})
    return rec


def boot(stage1, guest, card, mode, window=None, mark=None, prog=None):
    """-> (uc, start, img): a machine ready to run (dspboot.prepare without its per-instruction hook)"""
    restore, keep = quickboot._alias_ddr()
    try:
        if mode == "direct":
            img = P1.sections(guest)[1]
            m, st, start = dspboot.prepare(str(guest), img, card_image=str(card), coverage=False)
            m.uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))
        else:
            img = P1.sections(stage1)[1]
            with P3._Swap(P3.flash_of(stage1, False), S1.SYM["mt_tramp"]):
                m, st, start = dspboot.prepare(str(stage1), img, card_image=str(card), coverage=False)
            m.uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))
            if window is not None:
                m.uc.mem_write(S1.MT_WIN, window)
                m.uc.mem_write(S1.MT_MARK, mark)
                m.uc.mem_write(S1.PROG_AT, prog)
    finally:
        restore()
    m.ddr_alias = keep
    if mode in ("chain", "direct"):
        g_img = P1.sections(guest)[1]
        P3.play_jedec(m.uc, P3.base_of(g_img), [])
    return m, start, img


SM_RAM, SM_RAM_LEN = 0x476F8000, 0x100             # SAFE MODE's RAM mark (csrc/safemode/sm.h): survives SOFTRST
SM_LOAD = SM_RAM + 0x100                           # its kernel chunk: the head (magic, build, ...)


def chain_once(a, card_in, card_out, syms, total, tag, out, sm_mark=None, sm_syms=None, peek=None):
    """stage 1 chains the guest from CARD_IN (run 1), then the kernel boots it with run 1's root and SM_MARK (the RAM
    SAFE MODE's mark lives in, as the last reset left it: the DDR keeps it); -> (rec, overlay, the mark's RAM after)"""
    r1 = S1.run1(a.stage1, card_in, 1_000_000_000, 0)
    out[f"{tag}_run1"] = {"stop": r1["stop"], "why": r1["state"]["why"], "tries": r1["state"]["tries"],
                          "root_after": r1["root_after"]}
    print(f"{tag} run 1: {r1['stop']}, stage 1 {r1['state']['why']}, root {r1['root_after']}", flush=True)
    if r1["stop"] != "soft reset":
        return None, {}, None
    root = bytes.fromhex(r1["root_after"])
    card_with(card_in, {S1.DRV_BASE * 512 + i: b for i, b in enumerate(root)}, card_out)
    m, start, img = boot(a.stage1, a.guest, card_out, "chain", r1["window"], r1["mark"], r1["prog"])
    if sm_mark is not None:
        m.uc.mem_write(SM_RAM, sm_mark)
    rec = {}
    run_long(rec, m.uc, start, total, 1_000_000, {**syms, **(sm_syms or {})}, img, a.png_dir, tag)
    if sm_syms:
        rec["sm_why"] = u32(m.uc, sm_syms["sm_why"]) if "sm_why" in sm_syms else None
    rec["peek"] = {k: u32(m.uc, v) for k, v in (peek or {}).items()}
    rec["sm_head"] = bytes(m.uc.mem_read(SM_LOAD, 16)).hex()
    return rec, dict(m.esdhc.card.overlay), bytes(m.uc.mem_read(SM_RAM, SM_RAM_LEN))


def safe_mode(a, out, syms, wr) -> int:
    """fact 4's power-on in the emulator, SAFE MODE's own counter beside the root's (the RAM kept across our resets):
    A  an earlier boot of this guest that never became healthy: chained, its sm_late writes SAFE MODE's record
       (pending 1); cut off there (the freeze, a power-off);
    B  a fresh PICK (root: pending 0, tries 0), a power-on: stage 1 chains (tries 1); the guest's sm_late meets its
       pending record;
    C  after B's reset, in the same power-on (the DDR as B left it): stage 1 chains again (tries 2)"""
    sm = json.loads(a.sm_syms.read_text())["symbols"] if a.sm_syms else {}
    sm_syms = {k: sm[k] for k in ("sm_init", "sm_isdirty", "sm_why") if k in sm}
    c = [a.work / f"card{k}_safe.img" for k in range(6)]
    out["card"] = S1.make_card(c[0], a.guest, "chain2")
    keys = ("stop", "n", "calls", "resets", "faults", "events", "sm_why", "shows", "frames")
    recA, ovA, _ = chain_once(a, c[0], c[1], syms, a.total, "bootA", out, None, sm_syms)
    out["bootA"] = {k: recA.get(k) for k in keys} if recA else None
    if recA is None:
        a.json.write_text(json.dumps(out, indent=1, default=str))
        return 1
    card_with(c[1], {**ovA, **{S1.DRV_BASE * 512 + i: b for i, b in enumerate(S1.root_bytes(1, 0, 0))}}, c[2])
    recB, ovB, markB = chain_once(a, c[2], c[3], syms, a.total, "bootB", out, None, sm_syms)
    out["bootB"] = {k: recB.get(k) for k in keys} if recB else None
    if recB is not None:
        out["bootB_sm_mark"] = markB[:32].hex()
        card_with(c[3], ovB, c[4])
        recC, _, _ = chain_once(a, c[4], c[5], syms, a.total * 4, "bootC", out, markB, sm_syms)
        out["bootC"] = {k: recC.get(k) for k in keys} if recC else None
    for t in ("bootA", "bootB", "bootC"):
        r = out.get(t) or {}
        print(f"  {t}: stop {r.get('stop')} n {r.get('n')} resets {r.get('resets')} sm_why {r.get('sm_why')} "
              f"calls {r.get('calls')}", flush=True)
        for e in (r.get("events") or [])[:30]:
            print(f"    event {e}", flush=True)
    print(f"  bootB's SAFE MODE mark: {out.get('bootB_sm_mark')}", flush=True)
    a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0


def sm_mark_bytes(kind: int, build: int, why: int = 1, stock: int = 0) -> bytes:
    """a SAFE MODE RAM mark (csrc/safemode/sm.h struct sm_mark, as emu_safeboot.mark_bytes): 32 B"""
    import zlib
    body = struct.pack(">7I", 0x534D4D4B, kind, build, why, stock, 0, 0)
    return body + struct.pack(">I", zlib.crc32(body))


def guest2x(a, out, syms, wr) -> int:
    """s1:guest2x (guest-hang 2026-11-27, cause B): two chains of GUEST in one power-on, the +Drive and the RAM kept.
    chain 1  a PICK and a power-on: stage 1 chains (root pending 1, tries 1); the guest boots and runs to --total:
             no soft reset of its own, its UI reached, SAFE MODE stood down (sm_state 10: no record, no reset);
    chain 2  the reset a RESTART makes (the RAM kept, the +Drive as chain 1 left it, plus a SAFE mark of this guest's
             build in SAFE MODE's RAM, as an older build left it): stage 1 chains again (tries 2); the guest boots
             NORMALLY: the mark ignored (sm_why 6, not SAFE MODE), no soft reset, its UI reached, sm_state 10.
    Both: the guest's bar (bar_checks, 2026-12-02): chain 1 decodes the DSP program (a blank copy), chain 2 reads the
    copy chain 1 wrote (every later boot on the DN2); in each the bar keeps moving from the upload to 100 % at the UI.
    PASS only when every check holds; the old code reset in chain 2 at its decision point and then ran SAFE MODE."""
    sm = json.loads((a.sm_syms or HERE.parent / "src/dnfw/mods/safemode_code.json").read_text())["symbols"]
    sm_syms = {k: sm[k] for k in ("sm_init", "sm_isdirty", "sm_why") if k in sm}
    lay = wr["layout"]
    peek = {k: lay[k] for k in ("sm_state", "mt112_state") if isinstance(lay.get(k), int)}
    c = [a.work / f"card{k}_guest2x.img" for k in range(4)]
    out["card"] = S1.make_card(c[0], a.guest, "chain2")
    keys = ("stop", "n", "calls", "resets", "faults", "sm_why", "peek", "sm_head", "shows", "frames")
    checks = {}
    rec1, ov1, ram1 = chain_once(a, c[0], c[1], syms, a.total, "chain1", out, None, sm_syms, peek)
    out["chain1"] = {k: rec1.get(k) for k in keys} if rec1 else None
    checks["chain 1: stage 1 chained the guest (root pending 1, tries 1)"] = \
        out["chain1_run1"]["root_after"] == S1.root_bytes_with_why(1, 1, 1).hex()
    r = rec1 or {}
    checks["chain 1: the guest ran on, no soft reset of its own, no fault"] = \
        r.get("stop") == "limit" and not r.get("resets") and not r.get("faults")
    checks["chain 1: the guest's UI ran (wr_poll)"] = (r.get("calls") or {}).get("wr_poll", 0) > 0
    checks["chain 1: SAFE MODE stood down (sm_state 10), not applied (sm_why 0)"] = \
        (r.get("peek") or {}).get("sm_state") == 10 and r.get("sm_why") == 0
    bc, out["chain1_bar"] = bar_checks(r, "chain 1 (the DSP program decoded)")
    checks.update(bc)
    if rec1 is not None:
        build = struct.unpack(">I", bytes.fromhex(rec1["sm_head"])[4:8])[0]
        mark2 = sm_mark_bytes(1, build) + ram1[32:]
        out["chain2_mark"] = mark2[:32].hex()
        card_with(c[1], ov1, c[2])
        rec2, _, ram2 = chain_once(a, c[2], c[3], syms, a.total, "chain2", out, mark2, sm_syms, peek)
        out["chain2"] = {k: rec2.get(k) for k in keys} if rec2 else None
        r = rec2 or {}
        checks["chain 2: stage 1 chained the guest again (root pending 1, tries 2)"] = \
            out["chain2_run1"]["root_after"] == S1.root_bytes_with_why(1, 1, 2).hex()
        checks["chain 2: the older build's SAFE mark ignored (sm_why 6), no SAFE MODE"] = r.get("sm_why") == 6
        checks["chain 2: the guest booted normally: no soft reset, no fault, ran on"] = \
            r.get("stop") == "limit" and not r.get("resets") and not r.get("faults")
        checks["chain 2: the guest's UI ran (wr_poll), SAFE MODE stood down (sm_state 10)"] = \
            (r.get("calls") or {}).get("wr_poll", 0) > 0 and (r.get("peek") or {}).get("sm_state") == 10
        checks["chain 2: the mark wiped by the kernel's init (a mark lasts one boot)"] = \
            ram2 is not None and ram2[:32] == bytes(32)
        bc, out["chain2_bar"] = bar_checks(r, "chain 2 (the +Drive's copy read)")
        checks.update(bc)
    for p in c:
        p.unlink(missing_ok=True)
    out["checks"] = checks
    for t in ("chain1", "chain2"):
        rr = out.get(t) or {}
        print(f"  {t}: stop {rr.get('stop')} n {rr.get('n')} resets {rr.get('resets')} sm_why {rr.get('sm_why')} "
              f"peek {rr.get('peek')} calls {rr.get('calls')}", flush=True)
    for k, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'} {k}", flush=True)
    ok = bool(checks) and all(checks.values())
    out["pass"] = ok
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--syms", type=pathlib.Path, required=True)
    ap.add_argument("--mode", choices=("chain", "direct", "fallback", "stop", "safe", "guest2x"), required=True)
    ap.add_argument("--total", type=int, default=2_000_000_000)
    ap.add_argument("--chunk", type=int, default=10_000_000)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--png-dir", type=pathlib.Path)
    ap.add_argument("--sm-syms", type=pathlib.Path, help="safe: the guest commit's src/dnfw/mods/safemode_code.json")
    ap.add_argument("--work", type=pathlib.Path, required=True, help="a folder for the cards")
    a = ap.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    if a.png_dir:
        a.png_dir.mkdir(parents=True, exist_ok=True)
    wr = json.loads(a.syms.read_text())
    head = bytes.fromhex(wr["c_chunk"]["code"])[:256]
    is_wishes = head in P1.sections(a.guest)[1]
    syms = wr["c_text_symbols"] if is_wishes else {}
    out = {"mode": a.mode, "guest": a.guest.name, "stage1": a.stage1.name, "syms_match_guest": is_wishes,
           "total": a.total, "chunk": a.chunk}
    card0 = a.work / f"card0_{a.mode}.img"
    card1 = a.work / f"card1_{a.mode}.img"
    if a.mode == "guest2x":                    # (its own cards)
        if not is_wishes:
            print("FAIL guest2x: GUEST is not a Wishes build of this tree (--syms)", flush=True)
            return 1
        return guest2x(a, out, syms, wr)
    case = {"chain": "chain2", "direct": "chain2", "fallback": "fallback", "stop": "stop", "safe": "chain2"}[a.mode]
    out["card"] = S1.make_card(card0, a.guest, case)
    if a.mode == "safe":
        return safe_mode(a, out, syms, wr)
    if a.mode in ("chain", "direct"):
        r1 = S1.run1(a.stage1, card0, 1_000_000_000, 0)
        out["run1"] = {"stop": r1["stop"], "why": r1["state"]["why"], "n": r1["n"], "root_after": r1["root_after"]}
        print(f"run 1: {r1['stop']}, stage 1 {r1['state']['why']}, n={r1['n']:,}", flush=True)
        if r1["stop"] != "soft reset":
            a.json.write_text(json.dumps(out, indent=1, default=str))
            return 1
        # run 1's one write (the root: pending 1, tries 1; the gate checks it is the only one) is on the card the
        # guest boots with
        root = bytes.fromhex(r1["root_after"])
        card_with(card0, {S1.DRV_BASE * 512 + i: b for i, b in enumerate(root)}, card1)
        if a.mode == "chain":
            m, start, img = boot(a.stage1, a.guest, card1, "chain", r1["window"], r1["mark"], r1["prog"])
        else:
            m, start, img = boot(a.stage1, a.guest, card1, "direct")
    else:
        m, start, img = boot(a.stage1, a.guest, card0, a.mode)
        if a.mode == "stop":
            def held(u, ad, s, d):
                u.mem_write(S1.KEYS2, bytes([0x10]))
            m.uc.hook_add(UC_HOOK_CODE, held, begin=S1.SYM["mt1_late"], end=S1.SYM["mt1_late"])
        syms = {k: S1.SYM[k] for k in S1_HOOKED if k in S1.SYM}
    rec = {}
    run_long(rec, m.uc, start, a.total, a.chunk, syms, img, a.png_dir, a.mode)
    out["run"] = rec
    data = {k: S1.SYM[k] for k in S1_DATA} if a.mode in ("fallback", "stop") else \
        {k: wr["layout"][k] for k in S1_DATA if isinstance(wr["layout"].get(k), int)}
    rec["data"] = {k: u32(m.uc, v) for k, v in data.items()}
    rec["data"]["boot_flags_0x40287a60"] = hex(u32(m.uc, 0x40287A60))
    print(f"  data: {rec['data']}", flush=True)
    for k in ("stop", "n", "frames", "groups", "shows", "dma_done", "ring1k_done", "ring_waits", "calls", "faults",
              "resets", "pc_tail_distinct"):
        print(f"  {k}: {rec.get(k)}", flush=True)
    for e in rec["events"][:80]:
        print(f"  event {e}", flush=True)
    a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
