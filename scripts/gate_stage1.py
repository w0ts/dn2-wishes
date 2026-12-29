"""ship_gate.py's stage-1 profile (docs/design/multitone/multiboot.md, "Stage 1"): the gate for a Multitone stage-1 build, stock
Digitone II OS 1.12 + the Multitone kernel only (dnfw.mods.multitone). The User, 2026-11-25: "Add a stage-1 gate
profile". Run through ship_gate.py, never alone:

    DT2_SECTIONS=../sec112 DNFW_GUESTS111=DIR python scripts/ship_gate.py --profile stage1 STOCK_1.12.syx \
        STAGE1.syx --guest W.syx [--jobs N]

--guest (a Wishes build of this tree) is required (2026-11-27, the User: guest-hang): without one the gate fails.
DNFW_GUESTS111 (MT111, 2026-12-28: stage 1 boots guests built on stock 1.11) is required too: a folder holding the
three 1.11-based guests of GUESTS111 below (stock 1.11, dn2mk2 1.16, RIFT 0.61), found by their sha256; a missing
one fails the gate.

It stops at the first failure; only a pass of every step writes STAGE1.syx.gate.json and prints CLEARED TO FLASH.
Every emulator step (boot onwards, 2026-12-12, the User: "guard + fix") runs under the RAM guard
(scripts/emulib/ramguard.py, as ship_gate.py's steps): no one but our loader changes a byte of stage 1's kernel, debug
channel or services chunk, through the cached address, the uncached alias (mapped as the same memory) or DMA; each
step's guard record is logs/<step>_ramguard.jsonl, and a guard failure fails the step.
--jobs N (default 1: one step after another, as above; the User, 2026-11-26: "speed things up"): steps 1-6 still run
first, in order, stopping at the first failure; then the emulator steps (6b onwards) run as concurrent processes, at
most N at once, longest first (EXPECT_S below), each with its own log, card image, JSON and TMPDIR. A failure stops
new launches (the running ones finish; the others are "not run"), and the verdicts are printed in the order below
whatever order they finished in. Any failure, or a step not run, fails the gate. The checks are the same in both
modes. The container then needs about the N biggest step peaks (PEAK_GB below, printed at the start).
  1 preflight      dnfw.safety: bootstrap, updater, metadata and Outbox untouched, the signature, the DSP size
  2 code-fresh     src/dnfw/mods/multitone_code.json is what csrc/multitone compiles to now
  2b reset-quiet   every soft reset of ours in csrc/ (an RCR SOFTRST write, 0xEC090000) comes after mt1_panel_quiet
                   in its function (scripts/check_panel_quiet.py, its own samples first; guest-hang 2026-11-27)
  2c early-ro      the early decision's +Drive driver (csrc/multitone/early/) can only read the card: one XFERTYP
                   write behind its guard of read-only commands, DATPORT never written (scripts/check_early_readonly.py,
                   its own mutants first; nobs2 B2, option D)
  3 rebuild        `dnfw mods apply STOCK --mod multitone` here gives the build, byte for byte
  4 coldfire       the kernel's code to __text_end (after its 16-byte head), and the debug channel's chunk's (after
                   its head: gen_multitone_code.py dbg code_start), hold
                   no instruction the ColdFire cannot run (scale-8)
  5 rammap         the kernel's RAM (the window, the kernel, the mark: 0x47800000..0x47F10000) and the debug
                   channel's chunk (0x46A40000..) are clear of every RAM stock 1.12 writes
                   (src/dnfw/mods/stock112_writes.json)
  6 boot           the build boots from reset with an empty +Drive: stock goes on to its UI (scripts/emu_boot_check.py)
  6b wsguard:<part> the working project's boot check, hold, question and stamps (scripts/emu_wsguard.py, brick-risk, on
                   stage 1's symbols: --switched mt1_switches, --member mt1_mem), one step per part, each its own
                   process, PNG folder and JSON (2026-11-26: the whole script in one process set the gate's floor,
                   6,259 s): wsguard:c, :o, :i, :h-<case> (part h's six hostile boots, one step each: crc, tie,
                   erased, length, stampread, bankread), :u, :s, :d, :q (2026-11-29: the question shown cleanly:
                   it waits for a quiet main page, no undrawn buffer pushed, every key works after YES / NO), :k
                   and :r (2026-12-11, the kept stamp: a restart's claim over another firmware's kept stamp is held,
                   the claim alone boots as before; YES on a held project carries the other firmware's stamp in the
                   claim); the step passes only if every part passes
  6c slotchk       a slot project made by a firmware stock 1.12 does not open is asked about before it loads; YES
                   read-only (scripts/emu_slotchk.py --scenario load, on stage 1's symbols)
  6c' dmasecs      stage 1's +Drive sectors and stock's DMA (scripts/emu_s1_dma_secs.py, 2026-12-12): a slot load, a
                   7D 03 SLOT and install, the scheduled erase, stock's real block read into the sectors outside the
                   chunks (gen_multitone_code.py S1_SECS_*)
  6d early:<case>  stage 1's early decision at the loader's call (scripts/emu_multitone_early.py; csrc/multitone/s1early.c,
                   docs/design/multitone/nobs2.md section 9), the panel's side of UART8 and the honest eSDHC modelled:
                   stock (pick 0 and no root decided early, the frame replayed into stock's BACK, stock's start-up equal
                   to the boot with the early decision skipped; STOP and a card that never comes up deferred to the
                   late hook, which decides as before), jump (stock 1.12, v1, the root's NOBS bit: the jump without the
                   reset, the guest equal to its direct boot), jump2 (the --guest build, v2), reset (our soft reset
                   decided early; run 2 boots the guest), menu (PLAY: a pick, 1.12 + MULTITONE, NO). In every case:
                   no call into stock's code, every MMIO write in the drivers' declared set, read-only eSDHC commands,
                   the card IDLE and every pin as found at the end, nothing written to the +Drive early (the root's
                   new value written by the guest, or by the late hook, through stock's driver)
  7 s1:<case>      scripts/emu_multitone_s1.py with stock 1.12 as the guest: chain (stage 1 stages it, our soft
                   reset, the kernel boots it, equal to its direct boot), stop, nopick, badcrc, fallback (stock
                   goes on, nothing written); in every case the screen at the decision point (stage 1's boot
                   messages, csrc/multitone/msg.c; the layout of 2026-11-28): chain and badcrc MULTITONE + its
                   version over the bar, BOOTING SLOT 1 + the slot's label under it (2026-11-28: from its MTID
                   record only, scripts/mt_label.py; the stored name never shows; badmtid: a v1 chain whose
                   record's CRC fails, run 1 only: no label, SLOT 01 in the progress record); nopick (pick 0) MULTITONE + the
                   version + BOOTING + 1.12 + MULTITONE (no bar); stop 1.12 + MULTITONE + the version + RECOVERY
                   MODE (no bar); fallback MULTITONE + the version + SLOT 1 + the label + FAILED TWICE + BOOTING +
                   1.12 + MULTITONE (no bar), each the whole frame through stock's panel
                   sender; the others send nothing (PNGs in the work folder's screens/)
  7b s1:<PLAY>     the fast PLAY menu at the decision point (csrc/multitone/menu.c, scripts/emu_multitone_fm.py):
                   play, play0, play1, play3, play62, playbad (the scan of the +Drive: 0 to 62 firmwares, an unnamed
                   one, a damaged header left out; the list drawn, the cursor on the pick; NO: stock goes on,
                   nothing written; 2026-11-29: one line a slot in the 3 x 5 font, number, identity and note,
                   the notes of play1, play3, playbad (its CRC failing: none shown) and fm_move as list.c makes them), fm_move (DOWN, UP, the scroll), fm_pick (a firmware picked: the root written
                   and the chain at once, our soft reset), fm_stock (1.12 + MULTITONE picked: pick 0 written, stock goes
                   on), fm_no (moves then NO: nothing written; stock run on to its UI), fm_timeout (no key for 60 s
                   after PLAY's release: stock goes on, run on to its UI), fm_held (PLAY never let go: 60 s, then
                   stock), fm_deep (62 firmwares: scrolled to the last and to 1.12 + MULTITONE), fm_bounce (a bouncing
                   DOWN makes one move), fm_repeat (1.2.1: DOWN held repeats, UP held stops at the top); every update the menu sends checked on the glass. No save question before
                   a pick (the shared-data plan 14.2: the next firmware's power-on check holds the project)
  7d member:<case> stage 1 as a member of the shared data rule (scripts/emu_multitone_member.py): stop (a STOP
                   boot is plain stock: no stamp, no check, nothing on the +Drive), stamp (a stock project's first
                   stamped SAVE: the link, one cell, MADE = LAST = Elektron . DN2 . 1.12), keep (a Wishes project:
                   its section 3 and PID / MADE kept, LAST = stock 1.12; a missing cell: the link kept as loaded)
  7d typeguard:<case> the type guard (csrc/multitone/s1type.c, the User's B2, 2026-12-01; B1 removed 2026-12-04;
                   scripts/emu_multitone_typeguard.py, test/data/typeguard/sounds.json: Wishes' ANALOG 2, PLAITS, TB-303 sounds):
                   stop (a STOP boot: both sites stock's bytes, a Wishes sound saved as stock 1.12 saves it, no window),
                   member (the sites patched at mt1_member_late; stock's LOAD + SAVE gives each its type back, every
                   other byte as stock's round trip; a stock sound byte for byte; a paste saved as stock; no hold, no
                   window), project (a Wishes project through stock's LOAD with the UI loop running: a slot Wishes
                   stamped gets the slot check's window alone and on top, NO loads nothing, YES loads it with no
                   second window, that slot read-only: SAVE refused, SAVE AS keeps the machines; an unstamped slot: no
                   window, SAVE keeps the machines)
  7d' s1sidecar:<case> the sample sidecar (csrc/multitone/s1sp.c, 2026-12-10; scripts/emu_s1sidecar.py): stop (a STOP
                   boot: the slot write's exit stays the kernel's, nothing written outside the slot), member (the exit
                   pointed at s1sp_tail; stock's slot write: the stamp, then the empty sidecar tied to the slot;
                   7D 03 SIDECAR current / empty / none / stale, status 1 at place 129, status 4 held; INFO the kernel's)
  7c s1:<v2 case>  the same with slot 1 in format v2 (s1.h struct mt1_slot2: the MAIN OS stored unpacked, made by
                   scripts/mt_slot.py): chain2 (stage 1 reads and checks it, unpacks nothing; the kernel boots it,
                   equal to its direct boot, every guest read of its container from a staged range), badimg2 (an
                   image byte changed after its CRC: stock goes on), badhead2 (a header whose CRC holds over bounds
                   stage 1 refuses: stock goes on); the screen as for v1: chain2 and badimg2 the boot frame with
                   no label (no MTID record), badhead2 nothing
  7d depack-eq     scripts/emu_mt_depack_eq.py: the Mac's depacker (mt_slot.py, which makes v2) against stage 1's
                   (depack.S as ColdFire code): the same output and the same refusals, on section 3 of stock 1.12
                   (and of the guest) at three bounds and on 300 mutated streams
  7e rx            stage 1's own firmware receiver (7D 03) on the stock 1.12 UI (scripts/emu_multitone_rx.py): held
                   before the decision point; INFO; stock 1.12's container installed into slot 3 through the USB MIDI
                   receive path (BEGIN, every sector a WRITE, END: the CRC read back), SLOT, PICK 3, a second install
                   and FORGET; the slot's note (protocol 7): the install's note
                   written by END, NOTE rewrites it (the header untouched), removes it, keeps 32 bytes of a longer
                   one, refused for an empty slot, 0, 63 and an open install, an old slot (no note) takes one; the card holds the slot and the root exactly, nothing else; stock's Ping,
                   SoftwareVersion and OsUpgradeStart still answered by stock through the hook
  7e2 rx-box      the install's box (csrc/multitone/s1ipbox.c, 1.0.1; scripts/emu_multitone_ipbox.py) on the stock 1.12
                   UI, the UI loop running: Wishes' one-line box with INSTALLING SLOT n  p% mid-write (the screen
                   marked dirty once a change, never on the passes between), none under stage 1's question window,
                   released after 10 s without a message and taken again by the next WRITE, CHECKING SLOT n (END's
                   phase at every read of its read-back), INSTALLED SLOT n for 2 s then the page exactly as before,
                   INSTALL FAILED for a refused install; PNGs in the work folder's rx_box/
  7e' s1debug     the debug channel (Wishes' test channel 7D 01 on stage 1's stock 1.12, csrc/multitone/s1dbg.c;
                   scripts/emu_s1debug.py): BUILDINFO, PEEK of stage 1's own state (mt112_state) and a refusal
                   outside the whitelist, SCREEN (a whole frame, hash checked), KEY unarmed refused, ARM, SETTINGS
                   refused, a key played through stock's panel path by the UI loop's poll, DISARM; every reply ours,
                   and the firmware receiver (7D 03) still answers
  7f s1:rx-chain   scripts/emu_multitone_s1.py --case chain on the card the receiver wrote (--use-card --pick 3):
                   stage 1 stages slot 3, our soft reset, the kernel boots it, equal to stock 1.12's direct boot
                   (and ROUTE 1 / 0: the root's flags bit, read back by INFO)
  7g nobs-ref      csrc/multitone/nobs_ref.h is stock 1.12's start-up, from STOCK (scripts/gen_multitone_nobs_ref.py)
  7h nobs:<case>   the chain without the reset (scripts/emu_multitone_nobs.py, docs/design/multitone/multitone-nobs.md), stock
                   1.12 as the guest: jump (P-N1..P-N6: the guest on the host's machine equal to its direct boot),
                   jump2 (the same from a v2 slot), off, startup, uart, edma (the reset route taken, and why, in the
                   stamps and the mark)
  8 s1:wishes2     the chain with the --guest Wishes build as the guest, v2, run 2 booting it with the +Drive run 1
                   left (--drive2, 2026-11-27): no soft reset in its boot, its SAFE MODE stood down (sm_state 10);
                   nobs:wishes2 the same without the reset. Stage 1 1.3.0 (the User, 2026-12-27: MT1_IMG_MAX 5 MiB,
                   the window's container part 2 MiB - 64 KiB): s1:wishes-v1big, the guest in format v1 (its
                   container over the v1 room): stage 1 refuses it, stock goes on, nothing written; s1:big2, the guest
                   padded to a 5 MiB MAIN OS (scripts/emu_mt_big.py: over 1.2.x's 4 MiB), chained and booted as
                   s1:wishes2; rx-checks installs the same padded guest through the receiver (rx_big)
  8b s1:panelquiet:<case>  stage 1's soft reset with UART8's transmitter modelled (scripts/emu_panel_quiet.py;
                   guest-hang 2026-11-27, cause A): chain, chain2, fm_pick: at the RCR write mt1_panel_quiet ended
                   quiet, stock's panel ring idle and no byte left in UART8; cut (the control): without the wait the
                   model sees the bar's last bytes cut
  8c s1:guest2x    two chains of the --guest build in one power-on, the +Drive and the RAM kept, an older build's
                   SAFE mark before the second (scripts/emu_guest_long.py --mode guest2x; cause B): each guest boot
                   runs on to its UI with no soft reset of its own and SAFE MODE stood down; the mark ignored
  8d fg:<case>     the format guard (scripts/emu_multitone_fg.py; csrc/multitone/fmtguard.c, fgstate.c;
                   docs/design/multitone/format-guard.md 6.2): stage 1 asks before stock formats the +Drive or writes
                   its factory content (no header, FUNC + 3, the factory content alone, a service-armed record), the
                   question and its countdown on the glass, YES / NO / 60 s / keys held at power-on, the boot task's
                   check (mt_fg_state) when the prediction and stock disagree, STOP / PLAY / a pick: never a chain on
                   a guarded boot, the test question (STOP + NO: YES does not format), the kernel's patch in a stock
                   1.12 and a Wishes guest (no format at boot), a guest whose site was changed refused by the kernel
  7f lock          LOCK's stock setters (scripts/emu_lock.py, docs/design/multitone/lock.md): stock 1.12's own SET
                   for a sound, a kit and a project, sector 0x800 alone written; rx (7e) runs LOCK end to end through
                   the receiver and mt1_poll, and ERASE's scheduling (12, 13: the MTER record, its refusals, CANCEL)
  7g erase:CASE    stage 1's scheduled erase at power-on (scripts/emu_mt_erase.py, erase-split2.md): slot, samples,
                   data3 (the design's plan ids), resume (from a checkpoint), changed, refused, inuse, stop: each
                   write and TRIM inside the plan or the request's sectors, the result record, then stock boots on
  8e rx-checks     the receiver's install checks (protocol 4; scripts/emu_multitone_rx.py --checks): one firmware
                   per check of fgsites.h (the sites, the guard's anchors, the container's header, product, the entry,
                   the RAM; the header's version text taken since 1.3.0; with DNFW_GUESTS111 the 1.11 base's cases), each refused at END with its reason, the slot left empty; stock 1.12
                   (truncated) and the --guest build taken; then ROUTE in the --guest build's own receiver
                   (scripts/emu_mt_route.py, 2026-11-29): the jump only under an early stage 1, status 5 otherwise
  8f g111:<guest>  (MT111, 2026-12-28) each 1.11-based guest of DNFW_GUESTS111 (stock 1.11, dn2mk2 1.16, RIFT
                   0.61; its base read from its code): s1:g111-<guest> as s1:wishes2 (format v2, chained by stage 1,
                   booted by the kernel with its 1.11 sites, equal to its direct boot, run 2 on run 1's +Drive);
                   fg:g111-<guest> (fg_guest_w: no header on its +Drive, the kernel's FG patch calls mt_fg_state with
                   1.11's addresses: nothing formatted, nothing written into stock's store); fg:g111kept-<guest>
                   (fg_guest_kept: a formatted +Drive holding the User's project: mounted and kept, no job, no
                   format, no factory content, nothing written into the store, the project unchanged)
  9 guest-p8       the guest's protections on the stock 1.12 UI (scripts/emu_multitone_p8.py): the update request
                   refused, and the UI fuzz: no NOR program or erase command (the logger's self-test first)
The UI of stage 1 is stock 1.12's own; stage 1's code runs at the decision point (steps 6-8; the PLAY menu there,
step 7b), from the UI loop's redraw test for the member's work only (mt1_poll: steps 6b, 6c, 7d; it opens no list),
and its firmware receiver from the SysEx router, in the MIDI task (step 7e).
"""

from __future__ import annotations

import concurrent.futures
import dataclasses
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time
from typing import Callable

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
WIN_LO, WIN_HI = 0x47800000, 0x47F10000
CASES = ("chain", "stop", "nopick", "badcrc", "fallback", "play", "play0", "play1", "play3", "play62", "playbad",
         "fm_move", "fm_pick", "fm_stock", "fm_no", "fm_timeout", "fm_held", "fm_deep", "fm_bounce",
         "fm_repeat", "chain2", "badimg2", "badhead2", "badmtid")
MEMBER_CASES = ("stop", "stamp", "keep")       # stage 1 as a member (emu_multitone_member.py; STOP first: plain stock)
TYPEGUARD_CASES = ("stop", "member", "project")           # the type guard (emu_multitone_typeguard.py; STOP first)
SIDECAR_CASES = ("stop", "member", "badsv")   # the sample sidecar (emu_s1sidecar.py, 2026-12-10; STOP first;
                                                # badsv: the services broken, 1.1)
NOBS_CASES = ("jump", "jump2", "off")   # each now proves the reset route (the no-reset route wipes the +Drive, 2026-11-27)
QUICK = ("preflight", "code-fresh", "reset-quiet", "early-ro", "rebuild", "coldfire", "rammap", "boot")
EARLY_CASES = ("stock", "jump", "jump2", "reset", "menu")   # scripts/emu_multitone_early.py (nobs2 B2)   # always first, in order

# --jobs: each emulator step's expected seconds on sandbox (the order: longest first) and its memory peak (GB: the
# container's cap = the N biggest). The whole serial stage-1 gate's container 4.5 GB (2026-11-26), so 4.5 GB is the
# bound taken for every step not measured alone. Seconds measured on sandbox (2026-11-26, sh-final, two jobs at once):
# rx 1303, s1:rx-chain 942 (rx-box 90 s alone, 1.9 GB, 2026-12-05); the others are estimates. The wsguard parts'
# seconds and peaks are gate_times.json's ("wsguard:<part>", measured on sandbox under --jobs). Every run records each
# step's own seconds ("secs") and peak resident memory ("peak_gb") in the record to correct them.
EXPECT_S = {"dmasecs": 400, "rx": 2000, "rx-box": 120, "rx-checks": 1500, "guest-p8:fuzz": 600, "slotchk": 400, "guest-p8:rpc": 200, "depack-eq": 200, "nobs-ref": 10}
LONG_CASES = {"stock": 500, "menu": 310, "reset": 2300,     # early:* (measured on sandbox, 2026-11-28; jump 830)
              "chain": 950, "chain2": 950, "wishes2": 950, "big2": 1000, "rx-chain": 950, "jump": 950, "jump2": 2900,
              "fm_timeout": 300, "fm_held": 300, "fm_no": 300, "guest2x": 1500, "panelquiet:chain": 400,
              "panelquiet:chain2": 400, "panelquiet:fm_pick": 400, "panelquiet:cut": 400,
              "panelquiet:fm_cut": 400, "fg_yes": 900, "fg_timeout": 600, "fg_held": 600, "fg_guest": 900,
              "fg_guest_w": 900, "fg_guest_kept": 900, "fg_guest_site": 900, "fg_factory_yes": 600, "fg_no": 500}
PANELQUIET_CASES = ("chain", "chain2", "fm_pick", "cut", "fm_cut")
ERASE_CASES = ("slot", "samples", "data3", "resume", "changed", "refused", "inuse", "stop", "gone", "slotpick",
               "everything", "samplestop", "data4", "data5", "data6")   # scripts/emu_mt_erase.py (2026-12-12: the
                                                                        # registry's lines 4..6 and their top ranges)
# the format guard (scripts/emu_multitone_fg.py CASES, in its order; test/test_gate_stage1_jobs.py holds them equal)
FG_CASES = ("fg_ok", "fg_no", "fg_timeout", "fg_yes", "fg_empty", "fg_held", "fg_heldrel", "fg_func3", "fg_func3_yes",
            "fg_factory", "fg_factory_yes", "fg_factory_rec", "fg_record", "fg_late", "fg_late1", "fg_late4",
            "fg_noready", "fg_readfail", "fg_stop", "fg_play", "fg_pick", "fg_pick_yes", "fg_drill", "fg_guest",
            "fg_guest_w", "fg_guest_kept", "fg_guest_site")   # cut, fm_cut: the controls (no wait: the model must
                                                                # see the cut)
FG_WITH_GUEST = ("fg_guest_w", "fg_guest_kept")                # the cases run on --guest
# MT111 (2026-12-28): the 1.11-based guests the stage-1 gate boots (DNFW_GUESTS111), by sha256: step name, file
GUESTS111 = {"2af43e65e3d8390b41c9f66222620f8cce027d73ed87db00c80b440f628472e0": "stock111",    # Digitone_II_OS1.11
             "de031df44a9d7a08bc7d8e0e822d4fce951a5393c51f0ae72dd306a363a3712a": "dn2mk2-116",  # dn2mk2_v1.16
             "5acd66b896dcac86a7c9f3c847243352a93b2ff6a52b5eada7f16dd31fe5c60b": "rift-061"}    # RIFT_v0.61_SEED_OS1.11


def guests111(folder: str | None) -> tuple[dict[str, pathlib.Path], list[str]]:
    """DNFW_GUESTS111's 1.11 guests found by sha256 (name -> path), and the names missing"""
    found: dict[str, pathlib.Path] = {}
    if folder:
        for p in sorted(pathlib.Path(folder).glob("*.syx")):
            name = GUESTS111.get(hashlib.sha256(p.read_bytes()).hexdigest())
            if name is not None:
                found.setdefault(name, p)
    return found, [n for n in GUESTS111.values() if n not in found]
GUEST2X_TOTAL = 1_000_000_000                  # each guest boot of s1:guest2x: past its first UI pass
PEAK_GB: dict[str, float] = {}
DEFAULT_S, DEFAULT_GB = 120, 4.5
# wsguard's parts (scripts/emu_wsguard.py's PARTS and H_CASES, in its order; test/test_gate_stage1_jobs.py holds them
# equal): one step each, part h one step per hostile case
WSG_PARTS = ("c", "o", "i", "h", "k", "u", "s", "d", "q", "r")   # (2026-12-11 k, r: the kept stamp)
WSG_H_CASES = ("crc", "tie", "erased", "length", "stampread", "bankread")


def _measured() -> dict[str, dict]:
    """gate_times.json's entries for the stage-1 steps measured alone (the wsguard parts)"""
    steps = json.loads((HERE / "gate_times.json").read_text())["steps"]
    return {k: v for k, v in steps.items() if k.startswith("wsguard:")}


MEASURED = _measured()


def wsguard_parts() -> list[tuple[str, tuple]]:
    """(step name, the part's selection arguments), in emu_wsguard.py's order"""
    out = []
    for p in WSG_PARTS:
        if p == "h":
            out += [(f"wsguard:h-{k}", ("--parts", "h", "--h-cases", k)) for k in WSG_H_CASES]
        else:
            out.append((f"wsguard:{p}", ("--parts", p)))
    return out


def expect_s(name: str) -> int:
    if name in MEASURED:
        return int(MEASURED[name]["expect_s"])
    if name in EXPECT_S:
        return EXPECT_S[name]
    kind, _, case = name.partition(":")
    if case in LONG_CASES:
        return LONG_CASES[case]
    if case.startswith(("g111-", "g111kept-")):         # MT111: as s1:wishes2 and fg:fg_guest_w
        return LONG_CASES["chain2" if kind == "s1" else "fg_guest_w"]
    return 150 if kind == "member" else DEFAULT_S


def peak_gb(name: str) -> float:
    if name in MEASURED:
        return float(MEASURED[name]["mem_gb"])
    return PEAK_GB.get(name, DEFAULT_GB)


def run_capture(cmd: list, cwd, env: dict, timeout: float) -> tuple[int, str, int]:
    """CMD run to its end -> (exit code, its stdout then its stderr, its peak resident memory in bytes: wait4's
    ru_maxrss, the process and the children it waited for). Past TIMEOUT it is killed: subprocess.TimeoutExpired."""
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    got: dict[str, str] = {}
    readers = [threading.Thread(target=lambda k=k, f=f: got.__setitem__(k, f.read()), daemon=True)
               for k, f in (("out", p.stdout), ("err", p.stderr))]
    for t in readers:
        t.start()
    expired = threading.Event()

    def kill() -> None:
        expired.set()
        p.kill()
    timer = threading.Timer(timeout, kill)
    timer.start()
    try:
        _, status, ru = os.wait4(p.pid, 0)
    finally:
        timer.cancel()
    p.returncode = os.waitstatus_to_exitcode(status)     # (reaped here: Popen must not wait for it again)
    for t in readers:
        t.join()
    out = got.get("out", "") + got.get("err", "")
    if expired.is_set():
        raise subprocess.TimeoutExpired(cmd, timeout, output=out)
    return p.returncode, out, ru.ru_maxrss * (1 if sys.platform == "darwin" else 1024)


class Stop(Exception):
    pass


Judge = Callable[[int, str], "tuple[bool, str]"]


# 2026-12-03 (v1.0.0's stage-1 gate: guest-p8 and slotchk stopped at their first restore): every emulator step with
# weakptr off, as ship_gate.py's EMU_ENV: stock 1.12's snapshots (ui1200M, the per-build ones) are saved that way, and
# its weak-pointer patch is Digitakt II's, refused by 1.12
EMU_ENV = {"DNFW_EMU_FLAGS": '{"weakptr": false}'}

# 2026-12-12 (the User, "guard + fix"): every emulator step under the RAM guard (scripts/emulib/ramguard.py), as
# ship_gate.py's run() for Wishes' steps: no one but our loader changes a byte of stage 1's chunks (the kernel, the
# debug channel, the services: s1_guard_rows), through the cached address, the uncached alias (mapped as the same
# memory: DNFW_DDR_ALIAS) or DMA. The steps below run no ColdFire. A step whose output carries the guard's failure
# line has failed, whatever its own verdict (a harness may judge a child process by its output alone).
NOT_EMULATOR = frozenset({"code-fresh", "reset-quiet", "early-ro", "rebuild", "coldfire", "coldfire:dbg",
                          "coldfire:sv"})
GUARD_FAIL = "CODEGUARD FAIL"


def guard_env(name: str, env: dict, guard: dict, log_dir: pathlib.Path) -> tuple[dict, str | None]:
    """the environment of step NAME with the RAM guard -> (env, None), or (env, why) when the guard cannot run (an
    unguarded emulator step is a failed one). GUARD: {"rows": the rows' file} or {"error": why}. A step that places
    other chunks than stage 1's names its own rows' file in its env (DNFW_RAMGUARD: guest-p8, P8_ROWS)."""
    if name in NOT_EMULATOR:
        return env, None
    rows = env.get("DNFW_RAMGUARD") or guard.get("rows")
    if guard.get("error") or not rows or not pathlib.Path(rows).is_file():
        return env, f"{GUARD_FAIL}: the RAM guard cannot run: {guard.get('error') or f'no rows file {rows}'}"
    path = os.pathsep.join([str(HERE / "gate_trace")] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    return {**env, "DNFW_DDR_ALIAS": "1", "DNFW_RAMGUARD": str(rows),
            "DNFW_RAMGUARD_LOG": str(log_dir / f"{_safe(name)}_ramguard.jsonl"), "PYTHONPATH": path}, None


def guard_failures(out: str) -> list[str]:
    """the RAM guard's failure lines in a step's output"""
    return [ln.strip() for ln in out.splitlines() if GUARD_FAIL in ln]


@dataclasses.dataclass(frozen=True)
class Step:
    """one emulator step: its command, its verdict from (exit code, output), the files removed after it, and the step
    whose pass it needs first (with --jobs it runs right after that one, in the same worker)"""
    name: str
    cmd: tuple
    judge: Judge
    env: tuple = ()                            # (name, value) pairs
    cleanup: tuple = ()
    after: str | None = None


def _safe(name: str) -> str:
    return name.replace(":", "_")


def _fails(out: str) -> list[str]:
    return [ln.strip() for ln in out.splitlines() if ln.strip().startswith("FAIL")]


def judge_checks(rc: int, out: str, need_pass: bool = False) -> tuple[bool, str]:
    """an emulator script's verdict: exit 0, no FAIL line (and a PASS line when NEED_PASS)"""
    f = _fails(out)
    ok = rc == 0 and not f and (not need_pass or "PASS" in out)
    return ok, "every check passed" if ok else "; ".join(f)[:400] or out.strip()[-400:]


def judge_last_line(rc: int, out: str) -> tuple[bool, str]:
    f = _fails(out)
    ok = rc == 0 and not f
    return ok, out.strip().splitlines()[-1] if ok else "; ".join(f)[:400] or out.strip()[-400:]


def judge_rc(rc: int, out: str) -> tuple[bool, str]:
    return rc == 0, out.strip()[-200:]


def judge_p8(mode: str, js: pathlib.Path) -> Judge:
    def judge(rc: int, out: str) -> tuple[bool, str]:
        d = json.loads(js.read_text()) if js.exists() else {}
        st = d.get("state", {})
        ok = rc == 0 and st.get("logger_selftest", {}).get("pass") and d.get("nor_writes") == 0
        if mode == "rpc":
            ok = ok and (d.get("result", {}).get("start_replies") or [{}])[0].get("status") == 1
        else:
            ok = ok and all(not v.get("error") and v.get("steps") for v in d.get("result", {}).values())
        what = "the update request refused, " if mode == "rpc" else "the UI fuzz: "
        return bool(ok), what + "0 NOR commands, the logger's self-test passed" if ok else out.strip()[-400:]
    return judge


def s1_guard_rows(path: pathlib.Path) -> pathlib.Path:
    """the RAM guard's rows for every emulator step (emulib/ramguard.py chunks_file): stage 1's three chunks, each
    with its constant span (code and constants) -> PATH"""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from dnfw.mods import multitone as M
    from emulib import ramguard
    s = M.SPEC
    rows = [{"name": "stage 1's kernel (csrc/multitone)", "load": s["load"], "code": s["code"],
             "const_end": s["const_end"]},
            {"name": "stage 1's debug channel (s1dbg.c)", "load": s["dbg"]["load"], "code": s["dbg"]["code"],
             "const_end": s["dbg"]["const_end"]},
            {"name": "stage 1's services (csrc/mtdata)", "load": s["sv"]["load"], "code": s["sv"]["code"],
             "const_end": s["sv"]["const_end"]}]
    path.parent.mkdir(parents=True, exist_ok=True)
    ramguard.chunks_file(rows, path)
    return path


P8_ROWS = "p8ramguard.json"


def p8_guard_rows(path: pathlib.Path, s1_rows: pathlib.Path) -> pathlib.Path:
    """the RAM guard's rows for guest-p8 (2026-12-12): that step places no stage-1 build at 0x47F00000 but the
    kernel emu_multitone_p3.build_kernel links (kernel.c, msg.c, fgstate.c, its build id), and runs its patches; the
    row is that kernel, its constant span to its __data_start (as gen_multitone_code.py's), with stage 1's debug
    channel and services rows (S1_ROWS) -> PATH. (Against stage 1's kernel bytes, the bytes the two images happen
    to share were armed and the TEST kernel's own state writes read as foreign writes.)"""
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import emu_multitone_p3 as P3
    from emulib import ramguard
    k = P3.build_kernel()
    rows = [{"name": "the TEST kernel guest-p8 places (emu_multitone_p3.build_kernel)", "load": P3.MT_LOAD,
             "code": k.image.hex(), "const_end": k["__data_start"]}]
    rows += [r for r in json.loads(s1_rows.read_text()) if r["load"] != P3.MT_LOAD]
    ramguard.chunks_file(rows, path)
    return path


def judge_dmasecs(rc: int, out: str) -> tuple[bool, str]:
    """emu_s1_dma_secs.py: exit 0, DMA SECS OK, the RAM guard quiet"""
    ok = rc == 0 and "DMA SECS OK" in out and "CODEGUARD FAIL" not in out
    bad = [ln.strip() for ln in out.splitlines() if "BAD" in ln or "CODEGUARD" in ln]
    return ok, ("every path's reads by stock's own driver, none into a chunk; the RAM guard quiet" if ok
                else "; ".join(bad)[:600] or out.strip()[-400:])


def emu_steps(a, py: str, work: pathlib.Path, bdir: pathlib.Path) -> list[Step]:
    """the emulator steps after the quick checks, in the gate's order"""
    steps: list[Step] = []
    # wsguard (brick-risk, the User's decision of 2026-11-25): the working project's boot check and hold, the stamps
    # after stock's writes (csrc/mtdata/boot112.c), on stage 1's own symbols and counts; one step per part (each
    # part's checks as in one run of every part: the parts share no state, each builds its own machine)
    for name, sel in wsguard_parts():
        tag = name.split(":", 1)[1]
        steps.append(Step(name, (py, "-u", "scripts/emu_wsguard.py", a.stock, a.build, *sel,
                                 "--symbols", "src/dnfw/mods/multitone_code.json", "--switched", "mt1_switches",
                                 "--member", "mt1_mem", "--png-dir", work / f"wsguard_{tag}",
                                 "--json", work / f"wsguard_{tag}.json"),
                          judge_checks))
    # slotchk (A2's): a slot project not compatible with stock 1.12 is asked about before it loads (stock's
    # ConfirmWindow), YES opens it read-only (stock's own WRITE PROTECTED); stage 1 has no erases (load only)
    snap = os.environ.get("DNFW_UI_SNAP", "/root/dn2-snapshots/Digitone_II_OS1.11/ui1200M.snap")
    steps.append(Step("slotchk", (py, "-u", "scripts/emu_slotchk.py", "--build", bdir, "--snapshot", snap,
                                  "--scenario", "load", "--layout", "src/dnfw/mods/multitone_code.json",
                                  "--member", "mt1_mem", "--png-dir", work / "slotchk",
                                  "--json", work / "slotchk.json"),
                      lambda rc, out: judge_checks(rc, out, need_pass=True)))

    # 2026-12-12 (the User via the Multitone session, Multitone 1.1.0): stage 1's +Drive sectors and stock's DMA, under
    # the RAM guard as every emulator step (guard_env): a slot load, a 7D 03 SLOT and install, the scheduled erase,
    # with stock's real block read into the sectors (gen_multitone_code.py S1_SECS_*), scripts/emu_s1_dma_secs.py
    steps.append(Step("dmasecs", (py, "-u", "scripts/emu_s1_dma_secs.py", a.build, "--snapshot", snap,
                                  "--work", work / "dmasecs"), judge_dmasecs))

    def s1(case: str, guest: pathlib.Path, name: str, card: pathlib.Path | None = None, pick: int = 1,
           after: str | None = None, drive2: bool = False, big: bool = False) -> Step:
        given = card is not None
        card = card or work / f"card_{_safe(name)}.img"     # (one card per step: two may run at once)
        cmd = (py, "-u", "scripts/emu_multitone_s1.py", a.build, guest, "--card", card, "--case", case,
               "--json", work / f"{_safe(name)}.json", "--png", work / "screens" / f"{_safe(name)}.png")
        return Step(name, cmd + (("--use-card", "--pick", str(pick)) if given else ()) + (("--drive2",) if drive2 else ())
                    + (("--big",) if big else ()), judge_checks,
                    cleanup=(card, card.with_name(card.stem + "_run2" + card.suffix))
                    + ((card.with_name(card.stem + "_guest_big.syx"),) if big else ()), after=after)

    def nobs(case: str, guest: pathlib.Path, name: str) -> Step:
        card = work / f"card_{_safe(name)}.img"
        return Step(name, (py, "-u", "scripts/emu_multitone_nobs.py", a.build, guest, "--card", card,
                           "--case", case, "--json", work / f"{_safe(name)}.json"), judge_checks, cleanup=(card,))

    # nobs2 B2 (docs/design/multitone/nobs2.md section 9): stage 1 decides at the loader's call with its own drivers
    for c in EARLY_CASES:
        name = f"early:{c}"
        card = work / f"card_{_safe(name)}.img"
        steps.append(Step(name, (py, "-u", "scripts/emu_multitone_early.py", a.build, a.guest, "--stock", a.stock,
                                 "--case", c, "--card", card, "--json", work / f"{_safe(name)}.json"), judge_checks,
                          cleanup=(card, card.with_name(card.stem + "_direct" + card.suffix))))
    steps += [s1(c, a.stock, f"s1:{c}") for c in CASES]
    steps += [Step(f"member:{c}", (py, "-u", "scripts/emu_multitone_member.py", a.build, "--case", c,
                                   "--json", work / f"member_{c}.json"), judge_checks) for c in MEMBER_CASES]
    steps += [Step(f"typeguard:{c}", (py, "-u", "scripts/emu_multitone_typeguard.py", a.build, "--case", c,
                                      "--json", work / f"typeguard_{c}.json", "--stock", a.stock,
                                      "--png-dir", work / f"typeguard_{c}"),
                   lambda rc, out: judge_checks(rc, out, need_pass=True)) for c in TYPEGUARD_CASES]
    # 2026-12-10: the sample sidecar (s1sp.c: the empty sidecar after a slot write, 7D 03 SIDECAR from the debug chunk)
    steps += [Step(f"s1sidecar:{c}", (py, "-u", "scripts/emu_s1sidecar.py", a.stock, a.build, "--case", c,
                                      "--json", work / f"s1sidecar_{c}.json", "--png-dir", work / f"s1sidecar_{c}"),
                   lambda rc, out: judge_checks(rc, out, need_pass=True)) for c in SIDECAR_CASES]
    syxes = (a.stock,) + ((a.guest,) if a.guest else ())
    steps.append(Step("depack-eq", (py, "-u", "scripts/emu_mt_depack_eq.py", *syxes, "--fuzz", "300"),
                      judge_last_line))
    rx_card = work / "card_rx.img"
    steps.append(Step("rx", (py, "-u", "scripts/emu_multitone_rx.py", a.build, a.stock, "--slot", "3",
                             "--card", rx_card, "--json", work / "rx.json"), judge_checks))
    steps.append(s1("chain", a.stock, "s1:rx-chain", card=rx_card, pick=3, after="rx"))
    # 2026-12-05 (Multitone 1.0.1, the User: "back port it to multitone"): the install's box on the glass
    steps.append(Step("rx-box", (py, "-u", "scripts/emu_multitone_ipbox.py", a.build, a.stock,
                                 "--png-dir", work / "rx_box", "--json", work / "rx_box.json"), judge_checks))
    # 2026-11-29: the debug channel (Wishes' test channel 7D 01 on stage 1's stock 1.12, csrc/multitone/s1dbg.c)
    steps.append(Step("s1debug", (py, "-u", "scripts/emu_s1debug.py", a.build, "--json", work / "s1debug.json",
                                  "--png", work / "screens" / "s1debug.png"), judge_checks))
    steps.append(Step("lock", (py, "-u", "scripts/emu_lock.py", "--snapshot", snap, "--json", work / "lock.json"),
                      judge_last_line))
    for c in ERASE_CASES:                      # 2026-11-28: a scheduled erase run at power-on (s1erase.c)
        name = f"erase:{c}"
        card = work / f"card_{_safe(name)}.img"
        steps.append(Step(name, (py, "-u", "scripts/emu_mt_erase.py", a.build, "--case", c, "--card", card,
                                 "--json", work / f"{_safe(name)}.json"), judge_checks, cleanup=(card,)))
    steps.append(Step("nobs-ref", (py, "scripts/gen_multitone_nobs_ref.py", a.stock, "--check"), judge_rc))
    steps += [nobs(c, a.stock, f"nobs:{c}") for c in NOBS_CASES]
    # the --guest Wishes build (required since 2026-11-27): run 2 with run 1's +Drive (--drive2). Stage 1 1.3.0 (the
    # User, 2026-12-27: MT1_IMG_MAX 5 MiB, the container part 2 MiB - 64 KiB): the guest's container (2.14 MB for
    # 2.1) is over the v1 room, so in format v1 it is the refusal (s1:wishes-v1big: stock goes on, nothing written;
    # nobs:wishes, its v1 jump, is gone: the v1 route is stock's nobs:jump, the guest's nobs:wishes2), and s1:big2
    # chains it padded to a 5 MiB MAIN OS (scripts/emu_mt_big.py), staged and booted like s1:wishes2
    steps += [s1("v1big", a.guest, "s1:wishes-v1big"), s1("chain2", a.guest, "s1:wishes2", drive2=True),
              s1("chain2", a.guest, "s1:big2", drive2=True, big=True), nobs("jump2", a.guest, "nobs:wishes2")]
    # 2026-11-27 (guest-hang): cause A, the panel link at our soft reset (UART8 modelled), and cause B, two chains
    for c in PANELQUIET_CASES:
        name = f"s1:panelquiet:{c}"
        card = work / f"card_{_safe(name)}.img"
        steps.append(Step(name, (py, "-u", "scripts/emu_panel_quiet.py", a.build, a.stock, "--case", c,
                                 "--card", card, "--json", work / f"{_safe(name)}.json"), judge_checks, cleanup=(card,)))
    for c in FG_CASES:                         # 2026-11-28: the format guard
        name = f"fg:{c}"
        card = work / f"card_{_safe(name)}.img"
        steps.append(Step(name, (py, "-u", "scripts/emu_multitone_fg.py", a.build, a.stock, "--case", c, "--card", card,
                                 "--json", work / f"{_safe(name)}.json", "--png", work / "screens" / f"{_safe(name)}.png")
                          + (("--guest", a.guest) if c in FG_WITH_GUEST else ()), judge_checks,
                          cleanup=(card, card.with_name(card.stem + "_run2" + card.suffix))))
    # MT111 (2026-12-28): the 1.11-based guests: the chain and boot, the format guard with no header, a kept +Drive
    for g, path in sorted(guests111(os.environ.get("DNFW_GUESTS111"))[0].items()):
        steps.append(s1("chain2", path, f"s1:g111-{g}", drive2=True))
        for c, tag in (("fg_guest_w", "g111"), ("fg_guest_kept", "g111kept")):
            name = f"fg:{tag}-{g}"
            card = work / f"card_{_safe(name)}.img"
            steps.append(Step(name, (py, "-u", "scripts/emu_multitone_fg.py", a.build, a.stock, "--case", c,
                                     "--card", card, "--guest", path, "--json", work / f"{_safe(name)}.json"),
                              judge_checks, cleanup=(card, card.with_name(card.stem + "_run2" + card.suffix))))
    s111 = guests111(os.environ.get("DNFW_GUESTS111"))[0].get("stock111")    # (MT111: the 1.11 base's cases)
    steps.append(Step("rx-checks", (py, "-u", "scripts/emu_multitone_rx.py", a.build, a.stock, "--checks", "--guest",
                                    a.guest, "--big", "--card", work / "card_rxc.img", "--json", work / "rx_checks.json")
                      + (("--stock111", s111) if s111 is not None else ()),
                      judge_checks, cleanup=(work / "card_rxc.img", work / "card_rxc_guest_big.syx")))
    g2x = work / "guest2x"
    steps.append(Step("s1:guest2x", (py, "-u", "scripts/emu_guest_long.py", a.build, a.guest, "--syms",
                                     "src/dnfw/mods/waverider_code.json", "--mode", "guest2x", "--total",
                                     str(GUEST2X_TOTAL), "--chunk", "10000000", "--work", g2x,
                                     "--json", work / "guest2x.json"),
                      lambda rc, out: judge_checks(rc, out, need_pass=True)))
    for mode in ("rpc", "fuzz"):
        js = work / f"p8_{mode}.json"
        steps.append(Step(f"guest-p8:{mode}", (py, "-u", "scripts/emu_multitone_p8.py", mode, "--json", js)
                          + (("--png-dir", work / "p8_fuzz") if mode == "fuzz" else ()), judge_p8(mode, js),
                          env=(("DNFW_RAMGUARD", str(work / P8_ROWS)),)))   # (its own rows: p8_guard_rows)
    return steps


def execute(step: Step, run, tmp_root: pathlib.Path | None = None) -> tuple[bool, str, float]:
    """one step: -> (passed, detail, seconds). A step that runs out of time or raises has failed."""
    t0 = time.monotonic()
    env = dict(step.env)
    if tmp_root is not None:                   # (--jobs: a TMPDIR of its own)
        tmp = tmp_root / _safe(step.name)
        tmp.mkdir(parents=True, exist_ok=True)
        env["TMPDIR"] = str(tmp)
    try:
        rc, out = run(step.name, list(step.cmd), env=env or None)
        ok, detail = step.judge(rc, out)
        guard = guard_failures(out)
        if guard:                              # (the RAM guard's failure fails the step, whatever its verdict)
            ok, detail = False, "; ".join(guard)[:600]
    except subprocess.TimeoutExpired:
        ok, detail = False, "ran out of time"
    except Exception as e:                     # (a step that cannot run has failed: never a pass)
        ok, detail = False, f"could not run: {e!r}"[:400]
    finally:
        for p in step.cleanup:
            pathlib.Path(p).unlink(missing_ok=True)
    return ok, detail, time.monotonic() - t0


def units_of(steps: list[Step]) -> list[list[Step]]:
    """the steps grouped so a step runs right after the one it needs (its `after`), longest group first"""
    units: list[list[Step]] = [[s] for s in steps if s.after is None]
    for s in steps:
        if s.after is not None:
            unit = next((u for u in units if any(t.name == s.after for t in u)), None)
            if unit is None:
                raise ValueError(f"{s.name} needs {s.after}, which is not a step")
            unit.append(s)
    order = {s.name: k for k, s in enumerate(steps)}
    return sorted(units, key=lambda u: (-sum(expect_s(s.name) for s in u), order[u[0].name]))


def shared_outputs(units: list[list[Step]], work: pathlib.Path, inputs: tuple = ()) -> list[str]:
    """the files under WORK that steps of two different groups name (a card, a JSON, a PNG folder): with --jobs two
    of them could run at once and write the same file. INPUTS (read only, e.g. the unpacked MAIN OS) are left out."""
    owner: dict[pathlib.Path, int] = {}
    clash = []
    skip = {pathlib.Path(p) for p in inputs}
    for k, unit in enumerate(units):
        for st in unit:
            for arg in st.cmd + st.cleanup:
                if not isinstance(arg, pathlib.Path) or arg in skip or work not in arg.parents:
                    continue
                if owner.setdefault(arg, k) != k:
                    clash.append(f"{arg.name} ({st.name})")
    return clash


def run_serial(steps: list[Step], run, gate, secs: dict) -> None:
    """--jobs 1: one after another, the gate stops at the first failure (gate raises Stop)"""
    for st in steps:
        ok, detail, s = execute(st, run)
        secs[st.name] = round(s, 1)
        gate(st.name, ok, detail)


def run_parallel(steps: list[Step], jobs: int, run, gate, secs: dict, tmp_root: pathlib.Path,
                 say: Callable[[str], None] | None = None, inputs: tuple = ()) -> None:
    """--jobs N: at most N steps at once, longest first; a failure stops new launches. The verdicts go to GATE in the
    gate's order once all are in, every one recorded (halt=False), then Stop at the first failure in that order.
    TMP_ROOT (a folder in the gate's work folder) holds each step's TMPDIR; steps of two groups must not name the
    same file under that work folder (INPUTS aside), else ValueError before anything runs."""
    if say is None:
        def say(line: str) -> None:            # (flushed: a container's stdout is a pipe, block-buffered)
            print(line, flush=True)
    verdicts: dict[str, tuple[bool, str, float, bool]] = {}
    failed = threading.Event()
    lock = threading.Lock()
    done = [0]

    def work(unit: list[Step]) -> None:
        for st in unit:
            if failed.is_set():
                verdicts[st.name] = (False, "not run: an earlier step failed", 0.0, False)
                continue
            ok, detail, s = execute(st, run, tmp_root)
            with lock:
                verdicts[st.name] = (ok, detail, s, True)
                done[0] += 1
                say(f"  [{done[0]}/{len(steps)}] {st.name}: {'PASS' if ok else 'FAIL'} ({s:.0f} s)")
            if not ok:
                failed.set()

    units = units_of(steps)
    clash = shared_outputs(units, tmp_root.parent, inputs)
    if clash:
        raise ValueError(f"--jobs: steps that may run at once name the same files: {', '.join(clash)}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:   # (its queue is FIFO: longest first)
        for f in [ex.submit(work, u) for u in units]:
            f.result()
    say("")
    failed_ran, not_run = [], []
    for st in steps:                           # the gate's order, whatever order they finished in
        ok, detail, s, ran = verdicts.get(st.name, (False, "not run", 0.0, False))
        if ran:
            secs[st.name] = round(s, 1)
        gate(st.name, ok, detail, halt=False)
        if not ok:
            (failed_ran if ran else not_run).append(st.name)
    if failed_ran or not_run:                  # (named: the first step that ran and failed, in the gate's order)
        raise Stop((failed_ran or not_run)[0])


def select_only(steps: list[Step], only: str | None) -> list[Step]:
    """--only STEP[,STEP...]: the quick checks always run first (in main); of the emulator steps just those named, and
    each step one of them needs (its `after`). An unknown name stops the run."""
    if only is None:
        return steps
    want = {n.strip() for n in only.split(",") if n.strip()} - set(QUICK)
    by_name = {s.name: s for s in steps}
    unknown = sorted(want - set(by_name))
    if unknown:
        raise SystemExit(f"--only: no such stage-1 step: {', '.join(unknown)} (--list prints them)")
    todo = set(want)
    for n in list(want):
        while by_name[n].after is not None:
            n = by_name[n].after
            todo.add(n)
    return [s for s in steps if s.name in todo]


def main(a) -> int:
    sys.path.insert(0, str(ROOT / "src"))
    from dnfw import safety
    from dnfw.firmware.load import load

    from dnfw.cli.files import read_image

    py = sys.executable
    jobs = max(1, int(getattr(a, "jobs", 1) or 1))
    build_bytes = read_image(a.build)           # (as ship_gate.py: the decoded image, for preflight and the RAM)
    sha = hashlib.sha256(a.build.read_bytes()).hexdigest()
    work = pathlib.Path(tempfile.mkdtemp(prefix="gate_stage1_", dir=ROOT / "out" if (ROOT / "out").is_dir() else None))
    logs = work / "logs"
    logs.mkdir()
    results: dict[str, str] = {}
    secs: dict[str, float] = {}
    peaks: dict[str, float] = {}                 # each step's peak resident memory (GB)
    t_start = time.monotonic()
    print(f"ship gate, stage-1 profile: {a.build.name}\n  sha256 {sha}\n  work {work}\n", flush=True)

    def gate(name, ok, detail, halt=True):
        results[name] = ("PASS: " if ok else "FAIL: ") + detail
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}\n", flush=True)
        if not ok and halt:
            raise Stop(name)

    guard: dict[str, str] = {}
    try:                                       # stage 1's chunks, for the RAM guard in every emulator step
        guard["rows"] = str(s1_guard_rows(work / "s1ramguard.json"))
    except Exception as e:                     # noqa: BLE001 -- an unguarded emulator step is a failed one
        guard["error"] = f"{type(e).__name__}: {e}"

    def run(name, cmd, timeout=7200, env=None):
        print(f"  $ {' '.join(str(c) for c in cmd)}", flush=True)
        full, why = guard_env(name, {**os.environ, "DNFW_DDR_ALIAS": "1", **EMU_ENV, **(env or {})}, guard, logs)
        if why is not None:
            print(f"  {why}", flush=True)
            (logs / f"{_safe(name)}.log").write_text(why)
            return 99, why
        rc, out, peak = run_capture([str(c) for c in cmd], ROOT, full, timeout)
        peaks[name] = round(peak / 1e9, 2)
        print(f"    {name}: rc {rc}, peak {peaks[name]:.2f} GB", flush=True)
        (logs / f"{_safe(name)}.log").write_text(out)
        return rc, out

    try:
        if not a.guest:                         # 2026-11-27 (the User, guest-hang): the stage-1 clearing needs a guest
            gate("guest", False, "--guest W.syx is required: a Wishes build of this tree to chain (s1:wishes2, "
                 "s1:guest2x)")
        missing = guests111(os.environ.get("DNFW_GUESTS111"))[1]
        if missing:                             # MT111 (2026-12-28): the 1.11-based guests are required too
            gate("guests111", False, "DNFW_GUESTS111 must name a folder holding the 1.11 guests (by sha256, "
                 f"GUESTS111): missing {', '.join(missing)}")
        ok, text = safety.report(safety.preflight(load(read_image(a.stock)), build_bytes))
        (logs / "preflight.log").write_text(text)
        gate("preflight", ok, "bootstrap/updater/meta/Outbox untouched, signature, DSP size" if ok else text[-400:])

        rc, out = run("code-fresh", [py, "scripts/gen_multitone_code.py", "--check"])
        gate("code-fresh", rc == 0, out.strip()[-200:])

        rc, out = run("reset-quiet", [py, "scripts/check_panel_quiet.py"])
        gate("reset-quiet", rc == 0, out.strip()[-400:])

        # nobs2 B2 (2026-11-28): the early decision's +Drive driver can only read the card (option D); code-fresh
        # above ties the built chunk to these sources
        rc, out = run("early-ro", [py, "scripts/check_early_readonly.py"])
        gate("early-ro", rc == 0, out.strip()[-400:])

        rebuilt = work / "rebuilt.syx"
        rc, out = run("rebuild", [py, "-m", "dnfw.cli.main", "mods", "apply", a.stock, "--mod", "multitone",
                                  "-o", rebuilt])
        same = rc == 0 and rebuilt.exists() and rebuilt.read_bytes() == a.build.read_bytes()
        gate("rebuild", same, "`dnfw mods apply STOCK --mod multitone` here gives the build byte for byte" if same
             else f"rc {rc}, not the same file: {out.strip()[-300:]}")

        spec = json.loads((ROOT / "src/dnfw/mods/multitone_code.json").read_text())
        # the kernel's code, after its 16-byte head (mt_head: magic, build id, a pointer: data the
        # build fills, which a scan reads as instructions; as ship_gate.py scans only SAFE MODE's kernel, 2026-11-21)
        # the code only, to __text_end (2026-11-27): the constants after it are data, never executed, and a table of
        # pointers there read as instructions (lea ...:l:8) is no instruction; ship_gate.py scans Wishes' C chunk the same
        code = bytes.fromhex(spec["code"])[spec["code_start"] - spec["load"]:spec["text_end"] - spec["load"]]
        sec3 = load(build_bytes).container.find(3).unpack()
        placed = sec3.find(bytes.fromhex(spec["code"])[8:64])          # (the head's build id differs: skip it)
        kbin = work / "kernel_text.bin"
        kbin.write_bytes(code)
        rc, out = run("coldfire", [py, "scripts/check_coldfire.py", "--base", hex(spec["code_start"]), kbin])
        # the debug channel's chunk (s1dbg.c, 2026-11-29): its code after its head (data: magic, version, the
        # entries; 24 bytes since 1.0.1's screen entry: gen_multitone_code.py's code_start), to its __text_end
        d = spec["dbg"]
        dbin = work / "dbg_text.bin"
        dbin.write_bytes(bytes.fromhex(d["code"])[d["code_start"] - d["load"]:d["text_end"] - d["load"]])
        drc, dout = run("coldfire:dbg", [py, "scripts/check_coldfire.py", "--base", hex(d["code_start"]), dbin])
        dplaced = sec3.find(bytes.fromhex(d["code"])) > 0
        # (2026-12-10, 1.1) the services' chunk: its code after the table, to its __text_end
        sv = spec["sv"]
        sbin = work / "sv_text.bin"
        sbin.write_bytes(bytes.fromhex(sv["code"])[sv["code_start"] - sv["load"]:sv["text_end"] - sv["load"]])
        src, sout = run("coldfire:sv", [py, "scripts/check_coldfire.py", "--base", hex(sv["code_start"]), sbin])
        splaced = sec3.find(bytes.fromhex(sv["code"])) > 0
        gate("coldfire", rc == 0 and placed > 0 and drc == 0 and dplaced and src == 0 and splaced,
             out.strip()[-200:] + "; debug channel: " + dout.strip()[-200:] + "; services: " + sout.strip()[-200:]
             + ("" if splaced else " (the services chunk was not found in the build's MAIN OS)")
             + ("" if placed > 0 else " (the kernel chunk was not found in the build's MAIN OS)")
             + ("" if dplaced else " (the debug chunk was not found in the build's MAIN OS)"))

        writes = json.loads((ROOT / "src/dnfw/mods/stock112_writes.json").read_text())["ranges"]
        dlo, dhi = spec["dbg"]["load"], spec["dbg"]["end"]     # the debug channel's chunk (s1dbg.c)
        ds = sorted(spec["secs"]["dbg"].values())              # (2026-12-12) its +Drive sectors, at its window's top
        slo, shi = ds[0], ds[-1] + 0x200
        hits = [r for r in writes for lo, hi in ((WIN_LO, WIN_HI), (dlo, dhi), (slo, shi))
                if int(r[0], 16) < hi and int(r[1], 16) > lo]
        gate("rammap", not hits, f"0x{WIN_LO:08x}..0x{WIN_HI:08x}, the debug channel's 0x{dlo:08x}..0x{dhi:08x} and "
             f"its sectors' 0x{slo:08x}..0x{shi:08x} "
             f"clear of stock 1.12's writes ({len(writes)} ranges, boots from reset and UI fuzz)" if not hits
             else f"stock writes {hits}")

        # as ship_gate's boot step: the unpacked MAIN OS, the RAM guard's code check, one stock +Drive read of 64 KiB
        # through the bounce buffer at power-on from a card that reads 0xff there (nothing at Multitone's root: no
        # pick, so stage 1 must let stock go on)
        from dnfw.mods.stockram import PROBE_READ
        b_sector, b_bytes, b_buf = PROBE_READ
        bdir = work / "build"
        bdir.mkdir()
        (bdir / "section_3_MAIN_OS.bin").write_bytes(sec3)
        card = work / "bounce_card.img"
        with open(card, "wb") as f:
            f.write(bytes.fromhex("beefbace00000001"))   # formatted (scripts/drive_card.py): else the format guard asks
            f.seek(b_sector * 512)
            f.write(b"\xff" * b_bytes)
        rc, out = run("boot", [py, "-u", "scripts/emu_boot_check.py", bdir / "section_3_MAIN_OS.bin"],
                      env={"DNFW_CODEGUARD": "1", "DNFW_CODEGUARD_SPEC": "multitone", "DNFW_CARD_IMAGE": str(card),
                           "DNFW_BOOT_BOUNCE": f"{b_sector:#x}:{b_bytes:#x}:{b_buf:#x}"})
        card.unlink(missing_ok=True)
        booted = rc == 0 and "booted and drew its UI" in out
        gate("boot", booted, "from reset (an empty +Drive: stock goes on), booted and drew its UI, no fault" if booted
             else out.strip()[-400:])

        (work / "screens").mkdir(exist_ok=True)
        steps = select_only(emu_steps(a, py, work, bdir), getattr(a, "only", None))
        if guard.get("rows") and any(dict(s.env).get("DNFW_RAMGUARD") == str(work / P8_ROWS) for s in steps):
            try:                               # (a step without its rows file fails: guard_env)
                p8_guard_rows(work / P8_ROWS, pathlib.Path(guard["rows"]))
            except Exception as e:             # noqa: BLE001
                print(f"  {GUARD_FAIL}: guest-p8's rows could not be made: {type(e).__name__}: {e}", flush=True)
        if jobs == 1:
            run_serial(steps, run, gate, secs)
        else:
            need = sum(sorted((peak_gb(s.name) for s in steps), reverse=True)[:jobs])
            print(f"--jobs {jobs}: {len(steps)} emulator steps, at most {jobs} at once, longest first; the container "
                  f"needs about {need:.1f} GB (the {jobs} biggest step peaks)\n", flush=True)
            run_parallel(steps, jobs, run, gate, secs, work / "tmp", inputs=(bdir,))
    except Stop as s:
        print(f"GATE FAILED at: {s}\n  DO NOT FLASH {a.build.name}.\n  Logs: {logs}")
        print(f"  wall time {time.monotonic() - t_start:.0f} s (--jobs {jobs})")
        return 1
    except subprocess.TimeoutExpired as e:
        print(f"GATE FAILED: a step ran out of time ({e.cmd[:3]})\n  DO NOT FLASH {a.build.name}.\n  Logs: {logs}")
        return 1

    wall = round(time.monotonic() - t_start, 1)
    if getattr(a, "only", None) is not None:      # a step-by-step run: never a clearing, never the build's record
        print(f"--only: every step run passed ({len(results)}): NOT a gate pass, no record written.\n"
              f"  wall time {wall:.0f} s (--jobs {jobs})")
        return 0
    record = {"build": a.build.name, "sha256": sha, "stock": a.stock.name, "profile": "stage1",
              "guest": a.guest.name if a.guest else None,
              "date": datetime.datetime.now().isoformat(timespec="seconds"), "gates": results, "logs": str(logs),
              "jobs": jobs, "wall_s": wall, "secs": secs, "peak_gb": peaks}
    out = a.build.with_name(a.build.name + ".gate.json")
    out.write_text(json.dumps(record, indent=2))
    print(f"ALL GATES PASS on sha256 {sha[:16]}… (the stage-1 profile)\n  record: {out}\n  wall time {wall:.0f} s "
          f"(--jobs {jobs})\n\n  CLEARED TO FLASH: {a.build.name}\n"
          "  (only this exact file; any change needs a new gate)")
    return 0
