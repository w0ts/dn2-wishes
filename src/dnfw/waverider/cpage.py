"""Compile Waverider's C page renderer (`csrc/waverider/page.c`) for `coldfire.compose`.

One subject: the generated header and the source in, the linked bytes out. The
header (`wr_gen.h`: the control table and the wave spans) is written beside a
temporary copy of nothing else; `page.c` is compiled from the repository.

Only `scripts/gen_waverider_code.py` (and the test that replays it) need this and the
m68k GCC it drives; applying the mod reads the committed bytes.
"""

from __future__ import annotations

import dataclasses
import pathlib
import tempfile

from ..patch import cbuild

SOURCE = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "page.c"
ENTRY = "wr_page_draw"
POLL = "wr_poll"                        # the UI loop's redraw test (coldfire.POLL_SITE)
OVERLAY = "wr_cell"                     # after each stock cell widget: parameter slides' marks
# 2026-12-13 (the User: a Wishes flashed without Multitone keeps the sample record on SAVE and USED IN): Wishes links its
# own copy of the sample identity engine (the kit's csrc/mtdata sidecar.c, ids.c, lookup3_dt2.c; MT_SV_OWN: svstub.S builds
# no forwarders, guestrx.c always offers SIDECAR, ident.c needs no service). Stage 1's services stay what they were for
# stage 1; Wishes still reads their guest-size limits (MT_SV_LIMITS, svstub.c) when stage 1 is there. False: the services
# route of 2026-12-10 (bdf33921), with svneed.c's messages
SV_OWN = True
# v0.14: the sample link (csrc/sampler), linked into the same chunk
LINK_SOURCES = [SOURCE.parents[1] / "sampler" / "link.c", SOURCE.parents[1] / "sampler" / "hooks.S",
                SOURCE.parents[1] / "sampler" / "smp_page.c", SOURCE.parents[1] / "sampler" / "rec.c",
                SOURCE.parents[1] / "sampler" / "rec_dt2.c",        # the RECORDER as the DT2's screens
                SOURCE.parents[1] / "sampler" / "fmt.c", SOURCE.parent / "md_page.c",
                SOURCE.parent / "md_draw.c",                         # (2.2.0) PERC's pages: the md lamp's module
                SOURCE.parents[1] / "rift" / "page.c",              # 2026-12-19: RIFT's machines' pages (AGPL-3.0, dnfw.rift)
                SOURCE.parents[1] / "rift" / "core.c",              # ... (2.2.0) their resident part (page.c: the RIFT lamps' module)
                SOURCE.parents[1] / "sampler" / "slice.c",
                SOURCE.parents[1] / "sampler" / "lib.c",
                SOURCE.parents[1] / "sampler" / "lamps.c",            # 2.0 lamps: their DSP units after the tables (stage 2 M2)
                SOURCE.parents[1] / "sampler" / "lampgen.c",          # 2.0 LAMPS STATUS op 3: the genies' records
                SOURCE.parents[1] / "sampler" / "cfmods.c",           # (lamp ABI 1.2) kind 3: ColdFire modules, the hooks table
                SOURCE.parents[1] / "cmp3" / "cmp3.c",                # (2.2.0) CMP3's resident part: its record, its module's hook
                SOURCE.parents[1] / "sampler" / "lou.c",              # 2.0 load on use: the pool's plan, wr_ld's requests
                SOURCE.parents[1] / "sampler" / "locks.c",            # ... the machines the patterns' sound locks play
                SOURCE.parents[1] / "sampler" / "usedin.c",           # ... which projects use each library sample, for the link (2026-12-25)
                SOURCE.parents[1] / "sampler" / "ident.c",            # the sample identity, the sidecar, USED IN (2026-12-10)
                SOURCE.parents[1] / "sampler" / "peaks.c",            # 2.1: the stored analysis by the sample's identity (DN2Y)
                SOURCE.parents[1] / "mtdata" / "svstub.c",            # ... stage 1's services: the check, its limits (MT_SV_LIMITS)
                SOURCE.parents[1] / "mtdata" / "svstub.S",            # ... its forwarders, 8 bytes each (none with SV_OWN)
                *((SOURCE.parents[1] / "mtdata" / "sidecar.c",        # 2026-12-13 (SV_OWN): Wishes' own copy of the services'
                   SOURCE.parents[1] / "mtdata" / "ids.c",            # code, from the Multitone kit (third_party/multitone/kit):
                   SOURCE.parents[1] / "mtdata" / "lookup3_dt2.c")    # the identity and the sidecar without stage 1
                  if SV_OWN else
                  (SOURCE.parents[1] / "multitone" / "svneed.c",)),   # ... else what the User is told without the services
                SOURCE.parents[1] / "sampler" / "pools.c",          # v0.38: per-project pools
                SOURCE.parents[1] / "sampler" / "linkread.c",       # link 8: reading back (backup), a list put back
                SOURCE.parents[1] / "sampler" / "erase.c",          # v0.39: ERASE MOD DATA
                SOURCE.parents[1] / "sampler" / "rectrig.c",        # v0.41: REC trigs, buffers, QREC/QPLAY
                SOURCE.parents[1] / "sampler" / "tune.c",           # v0.61: microtuning
                SOURCE.parents[1] / "srcsel" / "pick.c",            # (2.2) the CUST picker (dnfw.srcsel's taps)
                SOURCE.parents[1] / "sampler" / "perf.c",           # v0.69: PERFORM (upstream)
                SOURCE.parents[1] / "sampler" / "dmove.c",          # v0.69.2: our +Drive data out of upstream's places (once)
                SOURCE.parents[1] / "sampler" / "pause.c",          # 2026-11-28: the transfer pause (prototype)
                SOURCE.parent / "lzma7.c",                          # 2026-11-11: section 7 as LZMA (docs/design/system/lzma7.md)
                SOURCE.parent / "lzma7cache.c", SOURCE.parent / "lzma7late.S",   # ... decoded once, kept on the +Drive
                SOURCE.parents[1] / "safemode" / "normal.c",           # 2026-11-21: SAFE MODE's normal-boot half (docs/design/system/safe-mode.md)
                SOURCE.parents[1] / "multitone" / "guestrx.c",         # 2026-11-25: Multitone's guest receiver (7D 03), healthy report
                SOURCE.parents[1] / "multitone" / "msg.c",             # 2026-11-25: Multitone's progress bar, the guest's half
                SOURCE.parents[1] / "multitone" / "guestbar.c",        # 2026-11-26: ... its steps, no logo on a guest boot, the build's name
                SOURCE.parents[1] / "multitone" / "guestbar.S",        # 2026-12-02: ... and through stock's boot after the upload
                SOURCE.parents[1] / "jump" / "jump.c", SOURCE.parents[1] / "jump" / "hooks.S",   # DIRECT JUMP
                SOURCE.parents[1] / "slides" / "slide.c", SOURCE.parents[1] / "slides" / "hooks.S", SOURCE.parents[1] / "modulation" / "snap.S",   # parameter slides
                SOURCE.parents[1] / "meter" / "meter.c", SOURCE.parents[1] / "meter" / "hooks.S",   # the system meter
                SOURCE.parents[1] / "meter" / "quiet.c",              # ... the CPU label quiet while stock loads or upgrades
                SOURCE.parents[1] / "meter" / "mixer.c",              # ... the MIXER pages' meters and the CLIP label (2026-11-20)
                SOURCE.parents[1] / "meter" / "startup.c",            # ... DSP and CLIP quiet while the DN2 starts (2026-11-20)
                SOURCE.parents[1] / "meter" / "skips.c",              # ... what the guard left out, since power-on (2026-11-22)
                SOURCE.parents[1] / "meter" / "ready.c",              # ... the READY page: will the project fit (2.1.1, 2026-12-27)
                SOURCE.parents[1] / "meter" / "lamps_page.c",         # ... the LAMPS page: each genie in or not, and why (issue 10)
                SOURCE.parents[1] / "fdn8" / "ui.c",                 # FDN8's TYPE knob and names (docs/design/effects/fdn8.md)
                SOURCE.parents[1] / "fdn8" / "state.c",              # ... (2.2.0) its state, resident (ui.c: wish-fx's module)
                SOURCE.parents[1] / "xdly" / "ui.c",                 # XDLY's TYPE knob and names (docs/design/effects/xdly.md)
                SOURCE.parents[1] / "xdly" / "state.c",              # ... (2.2.0) its state, resident (ui.c: wish-fx's module)
                SOURCE.parents[1] / "fxpage" / "fxp.c",               # the send pages' second page (docs/design/effects/fxpage.md)
                SOURCE.parents[1] / "inserts" / "ins.c",              # the per-track inserts' page (docs/design/effects/inserts.md)
                SOURCE.parents[1] / "inserts" / "genies.c",           # ... the insert genies' descriptions from the lamps (2.0 stage 3)
                SOURCE.parents[1] / "inserts" / "store.c",            # ... saved with the project (2026-11-10)
                SOURCE.parents[1] / "inserts" / "snd.c",              # ... and with the sound (2026-12-22)
                SOURCE.parents[1] / "inserts" / "ovw.c",              # ... FX on release, the overview held (2026-11-17)
                SOURCE.parents[1] / "inserts" / "ovw_draw.c",         # ... the page keys' overviews drawn (2026-11-17)
                SOURCE.parents[1] / "inserts" / "hooks.S",
                SOURCE.parents[1] / "scope" / "scope.c",              # AMP page 2's oscilloscope (2026-11-11)
                SOURCE.parents[1] / "hold" / "hold.c",                # DRONE's HOLD latch (2026-11-10)
                SOURCE.parents[1] / "hold" / "hooks.S",
                SOURCE.parents[1] / "para" / "vmenu.c",               # PARA on the VOICE menu's B (2026-11-15)
                SOURCE.parents[1] / "para" / "hooks.S",
                SOURCE.parents[1] / "para" / "one.c",                 # PARA as one voice (2026-11-16)
                SOURCE.parents[1] / "para" / "led.c",                 # PARA on the VOICE key's LED (2026-11-19)
                SOURCE.parent / "popup.c",                            # the list popup (2026-11-09)
                SOURCE.parents[1] / "msel" / "msel.c",               # MACHINE SEL in two columns (2026-11-11)
                SOURCE.parents[1] / "msel" / "mlamp.c",              # ... 2.0: its lamps, the list stock reads in RAM
                SOURCE.parents[1] / "msel" / "mgenie.c",             # ... (2.0 stage 3 item 7) the machine genies
                SOURCE.parents[1] / "msel" / "lmiss.c",              # ... (2.0, 10.9) the missing-lamp dialog after a LOAD
                SOURCE.parents[1] / "msel" / "live.c",               # ... LIVE SELECT, its PERSONALIZE row (2026-11-12)
                SOURCE.parents[1] / "msel" / "ampsw.c",              # AMP ON/OFF for the drum machines (2026-11-20)
                SOURCE.parents[1] / "fxswap" / "fxs.c",              # FX 1/3's BR / OVER / SRR swaps (2026-11-28)
                SOURCE.parents[1] / "fxswap" / "core.c",             # ... (2.2.0) its resident part (fxs.c: wish-fx's module)
                SOURCE.parents[1] / "cue" / "cue.c",                 # CUE to USB: FUNC tapped / held + [TRIG] (2026-11-30)
                SOURCE.parents[1] / "cue" / "page.c",                # ... the cue screen: MIX and VOL (v1.0.1, 2026-12-04)
                SOURCE.parents[1] / "groove" / "rt.c",               # GROOVE: the step's offset, in the tick (2.2.0)
                SOURCE.parents[1] / "groove" / "hooks.S",            # ... its hook in the tick ISR
                SOURCE.parents[1] / "groove" / "page.c",             # ... its page: [PTN] held + [TEMPO]
                SOURCE.parents[1] / "follow" / "fol.c",              # the envelope followers FOL1 / FOL2 (2.2.0)
                SOURCE.parents[1] / "follow" / "page.c",             # ... FOLLOW, their MOD page (2.2.0)
                SOURCE.parents[1] / "modeled" / "led.c",             # the play mode dim on PTN / SONG (2026-12-02)
                SOURCE.parents[1] / "macros" / "mac.c",              # MACROS: FUNC + [FLTR] twice (2026-12-01)
                SOURCE.parents[1] / "filter2" / "f2.c",              # FILTER 2's values and words (2026-11-22)
                SOURCE.parents[1] / "filter2" / "f2_page.c",         # ... its pages FLTR 3/4, 4/4 (2026-11-26)
                SOURCE.parents[1] / "load" / "load.c",               # the DSP load budget at note-on (2026-11-12)
                SOURCE.parents[1] / "load" / "hooks.S",
                SOURCE.parents[1] / "msel" / "live.S",
                SOURCE.parent / "popup_stock.c",                      # ... on stock parameters' lists
                SOURCE.parent / "dots.c",                             # the overview's star in the page dots (2026-12-01)
                SOURCE.parents[1] / "devtest" / "devtest.c",          # the test channel (docs/guides/tools/remote-ui.md, 2026-11-11)
                SOURCE.parents[1] / "devtest" / "whitelist.c",        # ... its one whitelist
                SOURCE.parents[1] / "livectl" / "live.c",             # live control: a USB host follows the sequencer (docs/design/live-control/live-control.md, 2026-11-23)
                SOURCE.parents[1] / "livectl" / "rt.c",               # ... the notes and the playhead on stock's MIDI-out schedule (2026-12-03)
                SOURCE.parents[1] / "livectl" / "hooks.S",
                SOURCE.parents[1] / "livectl" / "edit.c",             # stage 2: ERASE, STEP, TRACK (2026-11-24)
                SOURCE.parents[1] / "livectl" / "info.c",             # stage 4: SCALE, PATTERNS, SONG, read-only (2026-11-24)
                SOURCE.parents[1] / "livectl" / "play.c",             # stage 5: PLAY, notes as the keyboard plays them (2026-11-24)
                SOURCE.parents[1] / "livectl" / "msg.c",              # ... MESSAGE, a text over the page
                SOURCE.parents[1] / "livectl" / "set.c",              # stage 6: SCALE / MIXER / MUTE SET (2026-11-24)
                SOURCE.parents[1] / "livectl" / "rec.c",              # stage 7: RECORD, stock's live recording (2026-11-24)
                SOURCE.parents[1] / "livectl" / "seq.c",              # stage 8: CHAIN / PATTERN / TRANSPORT (2026-11-25)
                SOURCE.parents[1] / "livectl" / "jank.c",             # stage 9: JANK MENU, its SETTINGS row and page (2026-11-25)
                SOURCE.parents[1] / "livectl" / "jank.S",
                SOURCE.parents[1] / "livectl" / "linkmode.c",         # ... LINK MODE, [PLAY] / [STOP] asked of the host
                SOURCE.parents[1] / "livectl" / "chg.c",              # stage 12: change signals, LIVE STATUS protocol 11 (2026-11-30)
                SOURCE.parents[1] / "livectl" / "preset.c",           # stage 13: PRESET (72), Load in current track (2026-11-30)
                SOURCE.parents[1] / "livectl" / "usbbox.c",           # the USB black box (docs/research/coldfire/usb-stall.md, 2026-11-26)
                SOURCE.parents[1] / "sampler" / "recclear.S",          # v0.96: live recording's step clear in one call (PR #6)
                SOURCE.parents[1] / "livectl" / "dbglog.c",           # 100 DEBUG LOG: a host's lines and ours, in RAM, read over USB (2026-12-11)
                SOURCE.parents[1] / "livectl" / "usbrx.c",            # ... stock's USB MIDI receive parser: three faults closed
                SOURCE.parents[1] / "livectl" / "usbrx.S",
                SOURCE.parents[1] / "livectl" / "tfill.c",            # per-track FILL: CC 15, 94 TRACK FILL (2026-12-21)
                SOURCE.parents[1] / "livectl" / "tfill.S",
                SOURCE.parents[1] / "livectl" / "pagefill.c",         # the fill mode on [PAGE] (2026-12-21)
                SOURCE.parents[1] / "wishes" / "table.c",             # the wishes record (docs/design/system/wishes-record.md)
                SOURCE.parents[1] / "wishes" / "tlv.c",
                SOURCE.parents[1] / "wishes" / "store.c",
                SOURCE.parents[1] / "wishes" / "hooks.S",
                SOURCE.parents[1] / "wishes" / "item.c",              # ... on kits and patterns (2026-11-12)
                SOURCE.parents[1] / "wishes" / "init.c",              # ... a sound cleared or INIT (2026-12-18)
                SOURCE.parents[1] / "wishes" / "items.S",
                SOURCE.parents[1] / "wishes" / "types.S",             # ... the machine's byte, a wide type's (2026-12-18)
                SOURCE.parents[1] / "mtdata" / "record.c",            # Multitone's shared record (2026-11-25)
                SOURCE.parents[1] / "mtdata" / "stamp.c",             # ... the project stamp and its check
                SOURCE.parents[1] / "mtdata" / "wtype.c",             # ... wide machine types (2026-12-18)
                SOURCE.parents[1] / "wishes" / "wide.c",              # ... their runtime types (2026-12-18)
                SOURCE.parents[1] / "wishes" / "mk2.c",               # ... a dn2mk2 project: converted, read-only, said (2026-12-26)
                SOURCE.parents[1] / "wishes" / "stampw.c",            # ... Wishes' side: its descriptor, the stamp at SAVE
                SOURCE.parents[1] / "mtdata" / "boot.c",              # ... the boot check, the +Drive stamps (2026-11-26)
                SOURCE.parents[1] / "mtdata" / "boot112.c",           # ... on stock 1.12: the hold, LOAD / NEW, the stamps
                SOURCE.parents[1] / "mtdata" / "boot112.S",
                SOURCE.parent / "wquest.c",                           # ... its question on a quiet main page (2026-11-29)
                SOURCE.parents[1] / "wishes" / "bootw.c",             # ... Wishes' identity and uses for them
                SOURCE.parents[1] / "mtdata" / "slotchk.c",           # ... a slot project checked before it loads (2026-11-26)
                SOURCE.parents[1] / "mtdata" / "slotchk112.c",        # ... stock 1.12's glue: the question, read-only slots
                SOURCE.parents[1] / "mtdata" / "slotchk112.S",
                SOURCE.parents[1] / "mtdata" / "slotchk_wishes.c",    # ... Wishes' identity for it
                SOURCE.parents[1] / "sampler" / "eraseall.c",         # ERASE ALL MOD DATA, REMOVE FIRMWARE (2026-11-26)
                SOURCE.parents[1] / "matrix" / "matrix.c",          # the matrix's routes (docs/design/modulation/matrix.md)
                SOURCE.parents[1] / "matrix" / "env2_page.c",       # ... AMP's ENV2 page
                SOURCE.parents[1] / "matrix" / "l4mod.c",           # ... LFO 4 as the MOD key's 4th page (2026-12-08)
                SOURCE.parents[1] / "matrix" / "routes_pop.c",      # ... the routes popup (FUNC + push)
                SOURCE.parents[1] / "matrix" / "dest_pop.c",        # ... the DEST popup (an LFO's routes)
                SOURCE.parents[1] / "matrix" / "routes.c",          # ... an LFO's routes as the popups edit them (one set of rules)
                SOURCE.parents[1] / "matrix" / "mxedit.c",          # ... MATRIX EDIT, link command 88 (2026-12-17)
                SOURCE.parents[1] / "livectl" / "wedit.c",          # ... WISHES EDIT, link command 90 (2026-12-17)
                SOURCE.parents[1] / "kitcmd" / "kitcmd.c",          # KIT (92) and PRESET STORE (93) (2026-12-20)
                SOURCE.parents[1] / "kitcmd" / "hooks.S",           # ... its directory serials (wire 2)
                SOURCE.parents[1] / "matrix" / "atten.c",           # ... DEP, the LFO's attenuverter (2026-11-19)
                SOURCE.parents[1] / "matrix" / "setup.c",           # ... MOD SETUP's entries from the popup (2026-11-21)
                SOURCE.parents[1] / "matrix" / "setup.S",
                SOURCE.parents[1] / "matrix" / "spread.S",          # ... SPREAD's answer to stock's unison loop (2026-11-25)
                SOURCE.parents[1] / "knobs" / "notch.c",            # knob notches, our popups' slow turns (2026-11-19)
                SOURCE.parents[1] / "modulation" / "cascade.c",       # LFOs on the LFOs above them (2026-11-11)
                SOURCE.parents[1] / "modulation" / "hooks.S",
                SOURCE.parents[1] / "modulation" / "moving.c",        # controls that move (2026-11-11)
                SOURCE.parents[1] / "dwmods" / "key.c",               # (2.2.0) Digiwerk's Deja vu LFO waves and arp
                SOURCE.parents[1] / "dwmods" / "dejavu.c",            # ... modes SHUF RAND TM (docs/design/modulation/
                SOURCE.parents[1] / "dwmods" / "dejavu.S",            # ... dejavu-tm.md)
                SOURCE.parents[1] / "dwmods" / "tmarp.c",
                SOURCE.parents[1] / "dwmods" / "tmarp.S",
                SOURCE.parents[1] / "dwmods" / "tmarp_ui.c",
                SOURCE.parents[1] / "devtest" / "prof.c",             # ... the CPU profiler (PROFILE, remoteui-5)
                SOURCE.parents[1] / "devtest" / "monitor.c",          # ... the debug monitor (command 80, 2026-11-28)
                SOURCE.parents[1] / "devtest" / "dumps.c",            # ... its DUMP layer
                SOURCE.parents[1] / "devtest" / "fault.c",            # ... the fault record (2026-11-28)
                SOURCE.parents[1] / "devtest" / "fault.S",
                SOURCE.parents[1] / "devtest" / "prof.S",
                SOURCE.parents[1] / "devtest" / "glass.S",            # ... the glass inverted while armed
                SOURCE.parents[1] / "presets" / "engfilt.c",          # the preset browser's ENGINE filter (2026-11-12)
                SOURCE.parents[1] / "presets" / "hooks.S",
                SOURCE.parents[1] / "presets" / "bankstep.c",         # ... bank step: FUNC + LEFT / RIGHT (2026-12-22)
                SOURCE.parents[1] / "devtest" / "usbcfg.c",           # ... REMOTE CONTROL in USB CONFIG (2026-11-12)
                SOURCE.parents[1] / "devtest" / "usbcfg.S",
                SOURCE.parents[1] / "stocklink" / "hooks.S",        # stock link/USB passes, less work
                SOURCE.parents[1] / "obfast" / "hooks.S",           # Overbridge path, less work (DN2_OB_FAST)
                SOURCE.parents[1] / "obrate" / "obrate.c",          # the parameter reports at one fixed rate (2026-12-20)
                SOURCE.parents[1] / "obrate" / "hooks.S",
                SOURCE.parents[1] / "usbfs" / "usbfs.c",            # full-speed USB AUDIO/MIDI: stage 1, enumeration (docs/design/system/usb-fs-audio.md)
                SOURCE.parents[1] / "usbfs" / "usbfs.S",
                SOURCE.parents[1] / "usbfs" / "usbnote.c",          # what the USB link switched to, in live control's MESSAGE box (2026-12-02)
                SOURCE.parents[1] / "usbfs" / "usbxfer.c",          # USB TRANSFER: a mode of our own, raw blocks (2026-12-25, docs/design/system/usb-transfer-mode.md)
                SOURCE.parents[1] / "usbfs" / "usbtmp.c",           # 87 USB MODE: a host's temporary USB mode (2026-12-17, docs/design/system/usb-temp-mode.md)
                SOURCE.parents[1] / "recall" / "mtrl.c",            # Total Recall with our data (2026-12-18, docs/design/system/recall-records.md)
                SOURCE.parents[1] / "recall" / "collect.c",
                SOURCE.parents[1] / "recall" / "ours.c",
                SOURCE.parents[1] / "recall" / "samples.c",
                SOURCE.parents[1] / "recall" / "get.c",
                SOURCE.parents[1] / "recall" / "set.c",
                SOURCE.parents[1] / "recall" / "pool.c",
                SOURCE.parents[1] / "recall" / "unsaved.c",
                SOURCE.parents[1] / "recall" / "ask.c", SOURCE.parents[1] / "recall" / "host.c"]
# 2026-12-27 (cfcold, layer A; the User: "both now"): the objects whose code, constants, data and BSS link in the cold
# half (pages.C_COLD_LOAD, its own CODE chunk), out of the C span. Picked on 2.1.0's main (ca117643), measured: none of
# their routines ran in the audio interrupt or the sequencer tick (scripts/dcache_trace.py, 16 tracks of held notes,
# stopped, playing: its isr_seq_pc_ranges), none of their data was read or written by the interrupt (its .ddr trace),
# and none is reached by a direct call or a code address taken from a routine that ran there or from any assembly
# file (the hooks stock jumps into, from any context). The gate's isrcold step fails a build whose interrupt runs a PC
# in the cold half. An object added here is checked the same way first; a new object is resident until it is.
COLD = (
    "*_cue_page.o", "*_follow_page.o", "*_groove_page.o", "*_devtest_devtest.o", "*_devtest_dumps.o", "*_filter2_f2_page.o",
    "*_inserts_ovw.o", "*_inserts_snd.o", "*_inserts_store.o", "*_livectl_chg.o", "*_livectl_dbglog.o",
    "*_livectl_edit.o", "*_livectl_info.o", "*_livectl_linkmode.o", "*_livectl_pagefill.o", "*_livectl_play.o",
    "*_livectl_preset.o", "*_livectl_rec.o", "*_livectl_seq.o", "*_livectl_set.o", "*_livectl_wedit.o",
    "*_macros_mac.o", "*_matrix_env2_page.o", "*_matrix_l4mod.o", "*_matrix_mxedit.o", "*_matrix_routes_pop.o",
    "*_meter_meter.o", "*_meter_quiet.o", "*_meter_ready.o", "*_meter_lamps_page.o", "*_meter_startup.o", "*_modeled_led.o",
    "*_modulation_moving.o", "*_msel_ampsw.o", "*_msel_lmiss.o", "*_msel_mgenie.o", "*_msel_mlamp.o",
    "*_msel_msel.o", "*_mtdata_ids.o", "*_mtdata_lookup3_dt2.o", "*_mtdata_sidecar.o", "*_multitone_guestrx.o",
    "*_obrate_obrate.o", "*_para_led.o", "*_presets_bankstep.o", "*_presets_engfilt.o", "*_recall_get.o",
    "*_recall_host.o", "*_recall_mtrl.o", "*_recall_ours.o", "*_recall_pool.o", "*_recall_unsaved.o",
    "*_safemode_normal.o", "*_sampler_dmove.o", "*_sampler_erase.o", "*_sampler_eraseall.o", "*_sampler_lampgen.o",
    "*_sampler_linkread.o", "*_sampler_locks.o", "*_sampler_pause.o", "*_sampler_peaks.o", "*_sampler_rec_dt2.o",
    "*_sampler_slice.o", "*_sampler_usedin.o", "*_srcsel_pick.o", "*_usbfs_usbnote.o", "*_usbfs_usbxfer.o", "*_waverider_dots.o",
    "*_waverider_lzma7.o", "*_waverider_lzma7cache.o", "*_waverider_md_page.o", "*_waverider_popup.o",
    "*_waverider_popup_stock.o", "*_waverider_wquest.o", "*_wishes_init.o", "*_wishes_item.o", "*_wishes_mk2.o",
)
# 2026-12-02 (hotalign): the audio frame's hot code and data first in their sections, in this order (hottest first,
# by the DN2's profile of 16 tracks of held notes, worktrees/up079-scratch), so an unrelated change cannot move them
# into other cache sets (cbuild.HotLayout: up079 moved mx_eval 720 B and cost 1.5 % of the CPU with the same bytes).
# Each name is one routine (.text.NAME) or one whole assembly file (*_DIR_STEM.o); keep it to routines the frame
# runs, a new hot routine goes in at its weight.
HOT = cbuild.HotLayout(
    text=("*(.text.mx_eval)", "*(.text.fxp_gd)", "*(.text.lib_ga)", "*_modulation_hooks.o(.text)", "*(.text.smp_tdm)", "*(.text.lib_gd)", "*_stocklink_hooks.o(.text)", "*(.text.lib_gb)",
          "*(.text.pv_final)", "*_wishes_hooks.o(.text)", "*(.text.pack_group)", "*(.text.f2_prep)",
          # (1.1.1's ". = __hot_start + 0x477c" after pv_final, its fix for pv_final 84 B shorter, is the pins' job here)
          "*(.text.f2_frame)", "*(.text.ms_frame)", "*(.text.places_out)", "*(.text.smp_mod_apply)", "*(.text.fxp_gc)", "*(.text.lib_ge)",
          "*(.text.sl_smooth)", "*(.text.pv_out)", "*_sampler_hooks.o(.text)", "*(.text.skc_packet)",
          "*(.text.rt_frame)", "*(.text.ins_period)", "*(.text.lh_args)", "*(.text.lh_lists)",
          "*(.text.smp_pos_in)", "*(.text.smp_lfo_fix)", "*(.text.mx_m_of)", "*(.text.swap_type)",
          "*_matrix_spread.o(.text)", "*(.text.pf_apply)", "*(.text.fxp_gb)", "*(.text.lib_gc)", "*(.text.hold_final)", "*(.text.mod_eval_pre)",
          "*(.text.mx_env_off)", "*(.text.mix_clip_in)", "*_obfast_hooks.o(.text)", "*(.text.lou_ride)",
          "*(.text.skl_reply)",    # 2026-12-02 (reply2x): csrc/stocklink 10., last: nothing before it moved
          # (2026-12-17, load-2.0 cut 3) the rest of what the audio interrupt ran in our C (emu_cpu_ab --isr-trace,
          # 16 tracks of held notes: 15 were outside the list, 161 instructions a frame), heaviest first, and
          # the loader's two (lou_take, lou_in: only while a load is asked); appended, so nothing before them moved.
          # Not csrc/livectl/hooks.S (lc_isr, 5 a frame): the live control harnesses (emu_live_ctl.py, _ctl8.py) take
          # live.c's code as [put_note, the routine after lc_start): moved here, it left that range (presettrack FAILED)
          "*(.text.cue_frame)", "*(.text.rt_take)", "*(.text.hold_keys)", "*(.text.tn_retune)", "*(.text.mk_tabs)",
          "*_hold_hooks.o(.text)", "*(.text.cue_fade)", "*(.text.fxs_frame)", "*(.text.ins_take)",
          "*(.text.scope_tap)", "*(.text.ins_next_group)", "*_meter_hooks.o(.text)",
          "*(.text.ins_defaults)", "*(.text.fall_samples)", "*(.text.lou_take)", "*(.text.lou_in)",
          "*(.text.smp_list_up)",
          "*(.text.obf_bad)",     # (2026-12-18) a host's broken block: hardly ever run, last, in a word branch's reach
          "*(.text.smp_question_up)",   # (2026-12-27) from after f2_prep: cold, in obf_bad's padding
          "*(.text.wish_voice_type)"),  # (2026-12-22, speed20) each voice's type, all-MIDI kits: wishes_hooks.o is full
    # (2026-12-17, load-2.0 cut 3) each entry above at this offset from __hot_start, where 2.0 (claude/v2-next ee723b8c)
    # put it (the appended ones where they first went): an entry that grows past the next pin fails the link. To move
    # them, change these on purpose (the cache sets: docs/guides/cpu-speed.md section 3, scripts/icache_sim.py) and
    # say so in the commit.
    # (2026-12-23, revboost) four entries of cold code in the padding before four pins (fxp_gd after mx_eval, fxp_ga after
    # modulation_hooks, fxp_gc after smp_mod_apply, fxp_gb after pf_apply; csrc/fxpage/fxp.c FXP_G*): every hot routine
    # where it was, and the reverb BOOST's ColdFire part adds nothing to .text after the hot entries, so .rodata / .data
    # keep their offsets (rodata_at / data_at below) and their measured cache sets.
    # (2.0.1, lamp replace) five entries of cold code in the padding before five pins (csrc/sampler/lib.c LIB_G*:
    # lib_ga after fxp_gd, lib_gd after smp_tdm, lib_gb after stocklink_hooks, lib_gc after f2_prep, lib_ge after
    # fxp_gc): six small library routines out of the cold text, so the lamp replace (lamps.c smp_lamp_replace) adds
    # nothing past 2.0.0's .text end below .rodata's window. Every hot routine where it was, .rodata / .data at
    # their offsets.
    # (2026-12-25, SLICE's and GRID's OCT) two more small cold routines in the padding, smp_question_up (rec.c) after lib_gc
    # and smp_list_up (the sample list) after lou_in, for the same reason: OCT's code would have ended .text 26 B past
    # .rodata's window. Every other entry, .rodata and .data where they were.
    # (2026-12-27, FILTER 2's urgent packet) lib_gc and smp_question_up from the padding after f2_prep to other padding
    # (lib_gc after fxp_gb, smp_question_up after obf_bad): f2_prep finds a voice's new note there (34 B more). Every
    # other entry at its pin, .text no longer; smp_tdm's share (the urgent packet first) fits its own pin: the frame
    # guard record's copy left it (link.c lk_in, cold).
    # (2.2.0, Digiwerk's Deja vu waves) fxp_ga out of the padding after modulation_hooks (into the ordinary .text, where it ran
    # before revboost: the reverb BOOST's UI routine): lfo_fast takes that room (MODE read as FREE on WAVE 14..23, the
    # Deja vu waves' call and their scale rounding at the DEST write, 60 B). Every other entry at its pin; lfo_fast's
    # own words after its first change sit up to 60 B later (their cache sets: not searched again).
    # (2026-12-23, loufix) link.c lou_ride (load on use's page in place of an inserts' refresh) in the padding after
    # obfast's hooks: smp_tdm keeps its pin's room.
    pins=(0x0, 0xc76, 0xc96, 0xcd8, 0x2956, 0x36cc, 0x36e4, 0x4526, 0x4576, 0x4864, 0x49ba, 0x4e34, 0x4f24,
          0x5218, 0x547c, 0x567e, 0x597a, 0x59d6, 0x59f2, 0x5b84, 0x5c70, 0x5ef4, 0x608c, 0x642c, 0x662c, 0x670e, 0x676c, 0x67e4, 0x6832, 0x684a,
          0x68a0, 0x68ca, 0x6a56, 0x6b20, 0x6b34, 0x6be0, 0x6cd8, 0x6d22, 0x6dba, 0x7080, 0x70d2, 0x728a, 0x74ea, 0x753c, 0x7542, 0x762e, 0x765c, 0x76ba,
          0x774e, 0x7812, 0x78b2, 0x7a16, 0x7a22, 0x7abc, 0x7bd8, 0x7c24, 0x7c46, 0x7cd4, 0x7cf0, 0x7d26, 0x7d40),
    rodata=("*_matrix_matrix.o(.rodata .rodata.*)", "*_modulation_hooks.o(.rodata .rodata.*)",
            "*_modulation_cascade.o(.rodata .rodata.*)"),
    data=("*_matrix_matrix.o(.data .data.*)", "*_modulation_hooks.o(.data .data.*)",
          "*_modulation_cascade.o(.data .data.*)", "*_inserts_ins.o(.data .data.*)", "*_fxswap_core.o(.data .data.*)",   # (2.2.0: fxs.c's data, now core.c's: fxs.c is a module)
          "*_filter2_f2.o(.data .data.*)", "*_slides_slide.o(.data .data.*)", "*_para_one.o(.data .data.*)"),
    # (2026-12-22, cfcpu2 data packing) .rodata and .data at these offsets in their 2 KiB window: the D-cache sets (address
    # bits 4..10) the frame's hot data falls in (mx_atab, mx_l4b, mnm_fmts; ins_*, f2_pkt, tobj_val, sl_*, rt_*), so it
    # and stock's hot frame data stop evicting each other. A model of the 8 KB 4-way data cache over the audio
    # interrupt's traced DDR data accesses (16 tracks of held notes, stopped, playing) picks them; the optimum is sharp
    # (16 bytes off costs 10-35 fills). When .text, .rodata or .data change size, search again: scripts/dcache_trace.py
    # (the three traces, on a build that fits) then scripts/dcache_search.py, which keeps both sections in the window
    # before them (no window skipped: the image does not grow) and the image inside pages.C_SPAN.
    # cfcpu2 (0x2C0 / 0x470): ~141 -> 117.7 / 67.2 / 89.3 fills a frame (notes, stopped, playing).
    # 2026-12-23 (lamp ABI 1.0 + combo + main: .text 576 B longer, .rodata ends at 0x58F of its window, past 0x470, so .data
    # skipped a window and the renderer was 1,192 B over its span): 0x200 / 0x4F0, 118.5 / 78.5 / 86.1 in the model on
    # that merge's traces (0x2C0 / 0x470 there: 124.9 / 71.5 / 96.3, but 1,192 B too big).
    # (MX_RAM was not moved: the 4th LFO's lfowaves instance key is its record's address bits 1..10, the same bits as the
    # cache set, so moving it changes that LFO's custom waves' output.)
    rodata_at=0x200, data_at=0x4F0)

LINK_ENTRIES = ["rc_batch", "rc_batched", "rc_native", "pf_ui", "pf_refused", "pf_sel", "pf_col", "pf_mute", "pf_opens", "pf_frames", "pf_writes", "pf_reads", "pf_bad", "pf_owner", "pf", "pf_set", "pf_tab", "pf_tsel", "pf_dbg", "pf_poll", "pf_publish", "pf_apply", "pf_mark", "vc_track_voices", "vc_cfg_seen", "vc_one_voice", "vc_keep", "vc_was", "vc_poll_on", "vc_poll_rules", "vc_seen_now", "smp_rx_hook", "smp_lfo_hook", "smp_lfo_fix", "smp_bank_live", "smp_bank_count", "smp_bank_blocked", "smp_lp_bank", "smp_row_step", "smp_word_row", "smp_row_word", "smp_name", "smp_discard", "smp_set_samp_word", "smp_samp_word", "kb_rec_hook", "smp_hi", "smp_walk", "smp_booted", "smp_key", "smp_cmds", "smp_quant_hook", "fx_type_hook", "smp_tdm_hook", "smp_tdm_sent", "smp_tdm_heard", "smp_retries", "smp_saved", "smp_boot", "smp_save_recording", "smp_save_mark", "smp_load", "smp_lstate", "smp_ui_pop", "wr_screen", "rec_combo", "wr_lfo_mask", "rec_overlay", "rec_src", "rec_dest", "smp_ram", "rec_phase", "trim_slot", "trim_n", "trim_s", "trim_e", "nm_cur", "nm_text", "slc_state", "slc_page_seen", "smp_analyse", "smp_analysis", "smp_onsets", "smp_slices_set", "smp_slices_get", "slc_keynotes", "slc_nfr", "slc_sl", "slc_ns", "slc_cur", "slc_grid_n", "smp_pos", "smp_pos_at", "smp_periods", "smp_mod_apply", "smp_dir_ok", "smp_meta_ok", "smp_lst_open", "smp_fb_open", "smp_fb_folder", "smp_fb_cur", "rec_pv_on", "smp_func_held", "smp_question_up", "sl_readouts", "sn_opens", "sn_results", "sn_up", "smp_machine_commit", "smp_fb_store", "smp_lib_refresh", "smp_lib_pending", "smp_lp_queued", "smp_lib_load", "smp_fb_load_project", "smp_fb_load_poll", "smp_fb_mark", "smp_lib_slot_of", "smp_lib_preview", "smp_lib_preview_stop", "smp_fb_rowtext", "smp_mq_off", "smp_fb_mcur", "smp_lp_done", "smp_lp_full", "smp_fb_auto", "smp_fb_auto_starts", "smp_lp_skipped", "smp_lib_state", "smp_lib_writes", "smp_held_lo", "smp_held_hi", "smp_knob_d", "smp_knob_at", "smp_dsp_load", "smp_load_peak", "smp_load_seen", "smp_load_at", "rec_state", "rec_heard", "slc_kb_c", "slc_fold_n", "slc_alloc_n", "smp_tables", "smp_pv_state", "trim_zoom", "trim_head_x", "sl_ui_table_now", "smp_push_slot", "sl_rec_knob", "sl_rec_held", "sl_rec_table", "rec_view", "rec_rlen", "rec_link", "rec_room", "as_done", "rec_saved_slot", "rec_rstrt", "rec_thres", "rec_src", "rec_chan", "sl_rec_page", "smp_rec_place", "smp_pl_reload", "smp_pl_soft", "smp_pl_soft_used", "smp_pool_room", "smp_pl_res_soft", "smp_bk_queued", "smp_bk_back", "smp_bk_lost", "smp_bk_told", "smp_bk_busy", "smp_pl_res_count", "smp_bk_why", "smp_pl_again", "smp_slot_empty", "smp_pl_dirp", "rec_combo", "rec_overlay", "rt_on", "rt_play", "rt_rplace", "rt_rbytes", "rt_pend", "rt_cur", "rt_manual", "rt_qrec", "rt_qplay", "rt_pos", "rt_steps", "rt_nx_place", "rt_nx_room", "rt_nx_need", "rt_w", "rt_gen", "q_gen", "q_fire", "q_cancel", "rt_fired", "rt_refused", "rt_swaps", "rt_qfired", "rt_why", "rt_trig", "rt_cur_end", "rt_bounce_samp", "rt_is_bounce", "rt_buf_of", "rt_trig_get", "rt_trig_toggle", "rt_rearm", "rt_count", "rt_take_handover", "rt_regions", "rt_rsteps", "rt_last_step", "rt_used", "rt_fired_at", "rt_fired_trk", "rt_why_trk", "rt_last_key", "rt_late", "bn_page", "bn_yes_at", "bn_active", "bn_led_walk", "bn_led_poll", "bn_led_claims", "bn_open", "bn_save", "bn_pages", "bn_said_at", "bn_said_n", "bn_nothing_at", "rt_frame", "rt_poll", "rt_cut", "smp_rt_sent", "rec_rt_take", "rt_q_set", "rt_q_waiting", "rt_knob", "rt_state", "rt_arm", "rt_req", "bn_sub", "rt_flex_req", "rt_req_waiting", "rt_buf_value", "rt_buf_code", "rt_samp_buf", "smp_samp_direct", "rec_gain", "sl_knob_push", "rt_clear", "bn_clear_ask", "bn_cleared", "bn_cleared_at", "fx_get", "fx_set", "fx_valid", "ms_frame", "ms_mask", "ms_frames", "ms_playing_mask", "ms_play_force", "rt_mute_knob", "bn_mute", "rec_peak", "rec_mon", "rec_sent_chan", "slc_view0", "slc_fv_n", "slc_fv_lo", "slc_fv_hi", "slc_fine_views", "slc_live_sends", "slc_grid_jumps", "smp_save_keep", "smp_save_head", "kh_on", "kh_close", "kh_set", "slc_follows", "slc_snaps", "smp_fine_reads", "smp_frames_read", "tn_retune", "tn_poll", "tn_pop", "tn_draw", "tn_kb_draw", "tn_kb_up", "tn_visible", "tn_set", "tn_offset", "tn_publish", "tn_cur", "tn_root", "tn_mask", "tn_ui", "tn_user", "tn_snap", "tn_sel", "tn_frames", "tn_writes", "tn_reads", "tn_bad", "tn_owner", "tn_opens", "tn_note", "tn_from",
                # DIRECT JUMP (csrc/jump, docs/design/ui/jump.md)
                "jmp_cue", "jmp_tick", "jmp_arm", "jmp_switch", "jmp_tracks", "jmp_key", "jmp_poll", "gr_tick", "gr_offset", "gr_nudge", "gr_cur", "gr_tabs", "gr_ticks", "gr_clamped", "gr_poll", "gr_key", "gr_visible", "gr_draw", "gr_layouts", "gr_puts", "gr_refused", "gr_opens", "fol_pre", "fol_frame", "fol_poll", "fol_tap", "fol_rows", "fol_out", "fol_cfg", "fol_frames", "fol_layouts", "fol_want", "fol_lvls", "fol_lvl_in", "fol_mask", "fpg_visible", "fpg_key", "fpg_draw", "fpg_turns", "fpg_draws", "l4m_fol_visible", "l4m_pages", "ssp_visible",
                "jmp_on", "jmp_armed", "jmp_pending", "jmp_count", "jmp_last", "jmp_loaded", "jmp_dirty", "boot_rec", "boot_shown", "smp_lp_told", "smp_lp_left",
                "jmp_reads", "jmp_writes", "jmp_to", "jmp_from",
                "set_move", "set_moves",   # 2026-11-25: the WSET move (jump.c; gate: jump)
                # v0.38: per-project pools (pools.c, hooks.S)
                "smp_pj_begin_hook", "smp_pj_loaded_hook", "smp_pj_end_hook", "smp_pj_new_hook", "smp_pj_begins", "smp_pj_ends", "smp_pj_loads", "smp_pj_news", "smp_pj_slot", "smp_pj_newslot", "smp_pj_last", "smp_blank_req", "smp_blank_sent", "smp_pl_on", "smp_pl_owner", "smp_pl_state", "smp_pl_writes", "smp_pl_switches", "smp_pl_lists_written", "smp_pl_events", "smp_pl_src", "smp_pl_boot_case", "smp_pl_gen", "smp_pl_skipped", "smp_pl_mismatch", "smp_discard", "smp_rename",
                 # v0.38: the count to the DSP after a live add (link.c K_HEAD)
                 "smp_heads", "smp_head_due", "smp_head_min", "smp_count_cover",
                 # v0.39: ERASE MOD DATA (erase.c)
                 "smp_er_lock", "smp_er_req", "smp_er_state", "smp_er_err", "smp_er_sector", "smp_er_value",
                 "smp_er_done", "smp_er_total", "smp_er_trims", "smp_er_reads", "smp_er_checks", "smp_er_nchecks",
                 "smp_er_job", "smp_er_start", "smp_er_poll", "smp_fb_menu",
                 "smp_er_retries", "smp_er_waits", "smp_er_resume",   # v0.41
                 "smp_er_kept_cells",   # 2026-11-25: the cells kept for another firmware (gate: erase)
                 # v0.40: the slice menus' wait, LINKED points, the playhead's redraw (gate: slice, samplist)
                 "slc_pop", "slc_poll", "slc_stock_asked", "slc_fails", "slc_linked", "smp_norm_state",
                 "smp_pl_quiesce", "smp_analysis_slot", "smp_slot_frames", "wr_draws", "smp_pos_in", "smp_playhead",
                 # v0.40: folders inside folders (lib.c, smp_page.c)
                 "smp_fb_titletext", "smp_fb_delete",
                 # 2.0 lamps (lamps.c; gate: link16 lamps)
                 "smp_lamps_build", "smp_lamps_noroom", "smp_lamps_lib", "smp_lamps_key", "smp_lamps_units", "smp_lamps_ngen", "smp_lamps_n",
                 "smp_lamps_desc", "smp_lamps_ndesc",          # (2.0 stage 3 item 3) the insert descriptions taken
                 "smp_lamps_umach", "smp_lamps_ucode",         # (2.0 load on use) the units in, lou.c's table
                 # 2.0 load on use (lou.c; gate: link16 lou): the DSP's answer, the request, the counts the checks read
                 "lou_period", "lou_poll", "lou_in", "lou_st", "lou_done", "lou_live", "lou_loading", "lou_why",
                 "lou_inuse", "lou_refd", "lou_pages", "lou_req", "lou_req_n", "lou_seq", "lou_reqs", "lou_full",
                 "lou_type_refused", "u_key", "note_new", "lc_msg_end",   # (2026-12-19) POOL FULL on the machine's page, and its box
                 "lou_dead_told", "smp_lamps_reread", "smp_lamps_lib_bad",   # (issue 10)
                 "lou_notes", "lou_noslot", "lou_noslots",      # (2026-12-29) refused for want of a slot (gate: link16 lou)
                 "cf_mods_in", "cf_pool_used", "cf_key", "cf_hook", "cf_stub",   # (lamp ABI 1.2) the ColdFire modules (gate: link16 cf)
                 "cf_chain_n", "cf_chain_id", "cf_chain_fn", "cf_ask",   # (2.2.0, POOL22) the shared hooks' chain
                 # (2026-12-16) the preset list's preview wanted (lou.c "The preset preview"; gate: pvlamp)
                 "lou_pv_type", "lou_pv_wants", "lou_new",
                 # the sound locks' machines (locks.c; gate: link16 lou)
                 "slk_poll", "slk_types", "slk_gen", "lc_next_addr",
                 # the RECORDER as the DT2's screens (rec_dt2.c): the DSP's status the checks set
                 "rec_room", "rec_frames", "rec_peak", "rec_wave", "rec_thres", "rec_link",
                 # AMP page 2's oscilloscope (csrc/scope, docs/design/ui/scope.md): the state the checks read
                 "scope_up", "scope_taps", "scope_ring", "scope_pos", "smp_rx_sh", "scope_draw", "scope_poll", "scope_end", "scope_frames", "scope_alone", "scope_dropped", "scope_gain", "scope_auto", "scope_zoom", "scope_set_taken"]
# Total Recall with our data (csrc/recall): its hook and the state the checks read
RECALL_ENTRIES = ["trc_get", "trc_gets", "trc_refreshed", "trc_why", "trc_sent", "trc_records", "trc_lost", "trc_set", "trc_load", "trc_poll", "trc_sets",
                  "trc_result", "trc_given", "trc_missing", "trc_state", "trc_hold", "uns_id", "uns_writes", "uns_fails", "uns_booted", "uns_poll",
                  "trc_q_state", "trc_q_last", "trc_q_asks", "trc_q_line", "trc_loads", "lc_msg_poll"]
# parameter slides (csrc/slides, dnfw.slides): the hooks and the state the checks read
SLIDE_ENTRIES = ["sl_ui_table", "sl_cell", "sl_knob", "sl_screen", "sl_page_up", "sl_page_seen", "sl_pre_hook", "sl_pre", "sl_apply", "sl_smooth", "sl_build", "sl_clear", "sl_load", "sl_save",
                 "sl_lock_get", "sl_lock_set", "sl_on", "sl_started", "sl_nxt_last", "sl_ticks"]
# the system meter (csrc/meter, docs/design/ui/meter.md): its three hooks and the figures the checks read
METER_ENTRIES = ["mtr_isr_out", "mtr_switch", "mtr_poll", "mtr_draw"]
# FDN8 (csrc/fdn8, docs/design/effects/fdn8.md): its poll and the state the checks read
FDN8_ENTRIES = ["rvt_poll", "rvt_cell", "rvt_state", "rvt_placed", "rvt_seen"]
# XDLY (csrc/xdly, docs/design/effects/xdly.md): the Delay page's TYPE, the same way
XDLY_ENTRIES = ["dlt_poll", "dlt_cell", "dlt_state", "dlt_placed", "dlt_seen"]
CUE_ENTRIES = ["cue_key", "cue_frame", "cue_led", "cue_poll", "cue_rx", "cue_status", "cue_set", "cue_state", "cue_sets",
               "cue_frames", "cue_led_claims", "cue_usb", "cue_on", "cue_vol", "cue_bal", "cue_out", "cue_usbon", "cue_outs", "cue_dac", "cue_refused", "cue_drops", "cue_saves", "cue_trk_claims", "cue_visible", "cue_draw", "cue_route", "cue_fade_g", "cue_fade_mask", "cue_fades", "cue_fade", "cue_avail", "cue_setm", "cue_md", "cue_rmask", "cue_msks"]   # CUE to USB (csrc/cue, 2026-11-30): the state the cue check reads
FXP_ENTRIES = ["fxp_pop", "fxp_draw", "fxp_begin", "fxp_seen", "fxp_words", "fxp_active", "fxp_gen", "fxp_up", "fxp_v", "fxp_record", "fxp_set_record", "fxp_defaults"]
# (2.2.0) CMP3's door for its ColdFire module (csrc/cmp3/cmp3.c cmp3_ptr): nothing in the base calls it, and a keyed module
# links only against the C link's text symbols (dnfw.cmp3.cfmod BASE_NAMES), so the link keeps it
FXP_ENTRIES = FXP_ENTRIES + ["cmp3_ptr"]
# the per-track inserts (csrc/inserts, docs/design/effects/inserts.md): the page's hooks and the values the checks read
INS_ENTRIES = ["ins_period", "ins_take", "ins_trig", "ins_ui_poll", "ins_knob_now", "ins_route_dest", "ins_pkt", "ins_chg",
               "ins_pkts", "ins_urgents", "ins_trigs", "ins_lk", "ins_moff", "ins_keep", "ins_rr", "ins_due",
               "ins_hdirty", "ins_tpg_gen", "ins_tpg_w", "sl_ins_held", "sl_ins_set", "sl_ins_record", "mx_ins_routes",   # 2026-11-20: live inserts
               "ttl_off", "ttl_draws", "ins_title_icon", "isel_open", "isel_at", "isel_slot", "isel_opens", "isel_picks", 
               "ins_pop", "ins_draw", "ins_visible", "ins_words", "ins_gen", "ins_up", "ins_sel", "ins_selv", "ins_mod", "ins_kv", "ins_fza", "ins_hdr_tail", "ins_ttl_tail",
               "ins_inst", "ins_edits", "ins_pj_write_hook", "ins_store_poll", "ins_wr_ring", "ins_wr_head",
               "ins_st_writes", "ins_st_loads", "ins_st_fails", "ins_st_moved", "ins_st_copied", "ins_st_booted", "dm_ok", "dm_run", "dm_bits", "dm_tried", "dm_runs", "dm_fails", "dm_copied"]
HOLD_ENTRIES = ["hold_note_hook", "hold_final_hook", "hold_final", "hold_len", "hold_keys", "hold_poll", "hold_seq", "hold_key", "hold_count", "hold_drops", "hold_rel",
                "para_live", "para_kept", "para_count",
                "hold_locked", "hold_lock", "hold_nosl", "hold_latch", "hold_sus_seen"]   # DRONE's HOLD (csrc/hold); ANALOG 2's PARA legato (2026-11-15); the latches kept from other notes (2026-11-19)
# 2026-12-01: MACROS (csrc/macros/mac.c): its hooks and the state the emulator check reads
MAC_ENTRIES = ["mac_pop", "mac_poll", "mac_draw", "mac_src", "mac_up", "mac_pend", "mac_opens", "mac_doubles",
               "mac_moves", "mac_draws"]
PARA_ENTRIES = ["vm_seen_hook", "vm_begin", "vm_draw", "vm_pop", "vm_seen", "vm_sets",
                "pv_rel_hook", "pv_stop_hook", "pv_pre", "pv_post", "pv_rel", "pv_final", "pv_row", "pv_leaders", "pv_ch", "pv_live", "pv_cur",
                "pv_kept", "pv_ends", "pv_now", "pv_joins", "pv_starts", "pv_rels", "pv_lens", "pv_nets", "pv_drops",
                "pv_lost", "pv_hidden", "pv_taken", "pv_grp", "pv_copies", "pv_cjoins", "pv_pool_steals", "pv_pool_drops", "pv_pool_used",   # (2026-11-25: UNISON copies, the pool)
                "pu_voice_led", "pu_led_poll", "pu_led_sets", "pu_led_marks", "pu_led_state"]   # PARA as one voice (csrc/para/one.c, 2026-11-16)   # PARA on the VOICE menu (csrc/para)
DEVTEST_ENTRIES = ["dt_rx", "dt_poll", "dt_sw", "smp_bulk_at", "prof_isr", "prof_audio", "dt_fault_hook",
                   "dt_glass", "dt_present", "dt_inv", "dt_knob",   # the test channel (csrc/devtest; dt_knob 2026-12-17)
                   "dt_usb_rebuild", "dt_usb_items", "dt_usb_changes", "set_remote", "set_reset_seen",
                   "dt_usb_draw_ob", "dt_usb_draw_midi", "dt_usb_draw_am", "dt_usb_cue_label"]       # 2026-12-05: USB CUE (the rows' ticks, its label)
LZMA7_ENTRIES = ["dn_depack7", "dn7_status", "dn7_length", "dn7_late", "dn7c_state", "dn7c_why"]    # 2026-11-11 (docs/design/system/lzma7.md)
MOD_ENTRIES = ["mod_mask_hook", "mod_lfo_mask", "mod_eval", "mod_eval_pre", "mod_wb", "mod_wb_cell", "sm_fast", "sm_snap", "lfo_fast", "mods_fast", "sp_kbad",   # csrc/modulation
               "mv_begin", "mv_cell", "mv_cell_span", "mv_knob", "mv_poll", "mv_end"]
# the wishes record (csrc/wishes, docs/design/system/wishes-record.md): its four stubs and the state the checks read
WISH_ENTRIES = ["wish_memcpy_stub", "wish_voice_copy", "wish_voice_type", "wish_vt_midi", "wish_post_copy", "wish_memset_stub", "wish_load_stub", "wish_save_stub", "wish_poll",
                "wish_n", "wish_ready", "wish_busy", "wish_reentered", "wish_full", "wish_wants",
                "wish_loads", "wish_links_in", "wish_saves", "wish_links_out", "wish_copies", "wish_carries",
                "wish_clears", "wish_cells_written", "wish_cells_found", "wish_cells_read", "wish_resolved",
                "wish_missing", "wish_pend_head", "wish_pend_tail", "wish_pend_lost", "wish_io_fails",
                "wish_get", "wish_put", "wish_find", "wish_edits",
                "wish_type_load_stub", "wish_type_save_stub", "wish_wide", "wish_wide_set", "smp_wide", "smp_wide_n", "smp_wide_gen", "smp_wide_d3", "msel_mset", "msel_mlamp", "wish_project_wuses", "msel_row_names", "msel_row_attrs", "wish_project_uses", "wish_wide_in", "wish_wide_out",
                "wish_wide_lost", "wish_wide_fresh",      # 2026-12-18: wide machine types (wish.h WT_UNKNOWN); 2.2.0 fresh
                "wish_save_busy", "wish_save_lost", "wish_save_stale", "wish_save_noname", "wish_wseq", "mx_take_fails",   # 2026-12-17: the lock (lanezero)
                "wish_item", "wish_new_stub", "wish_new_end", "wish_newing", "wish_sound_init", "wish_kit_init", "wish_pat_init",
                "wish_kit_load_stub", "wish_kit_save_stub", "wish_pat_load_stub", "wish_pat_save_stub",
                "wish_song_load_stub", "wish_song_save_stub", "wish_ps_load_stub", "wish_ps_save_stub",
                "wish_item_loads", "wish_item_saves", "wish_item_nolane", "wish_item_dropped",
                "mx_poll", "mx_eval", "mx_lay", "mx_compiles", "mx_env_on", "mx_env_off",
                "mk_arm", "mk_home", "mk_arms", "mk_aborts", "mk_drops", "mk_bad", "mk_bad_at", "sp2_homed",   # 2026-12-02: round 2 B (matrix.c)
                "mxp_pop", "mxp_poll", "mxp_draw", "mxp_visible", "mxp_placed",
                "mxp_pushes", "mxp_opens", "mxp_refusals", "mxp_why", "mxp_rid", "mxp_turns", "mxp_keys", "mxp_detents", "mxp_page_key", "mxp_page_keys",
                "env2_visible", "mx_env2_locks", "sl_e2_held", "sl_e2_set",     # the matrix (csrc/matrix)
                "env2_amp_draw", "wr_turn_held", "wr_drawn_at",                 # 2026-11-18: ENV2's draw, turns drawn together
                "mxp_setup_dep", "mxp_setup_rows", "mxp_erased", "ins_title_now",
                "mxp_order", "mxp_setup_hint", "mxp_rows_drawn", "mxp_lit",                 # the routes popup's sort, hint, rows
                "mxp_end", "mxp_fulls", "mxp_parts", "mxp_same", "mxp_dropped", "mxp_groups",   # its redraws (2026-11-18)
                "mxs_copy", "mxs_mark", "mxs_copies", "mxs_refresh",   # 2026-11-21: MOD SETUP's
                "mxs_set", "mxs_mute", "mxs_delete", "mxs_offers", "mxp_dims", "mxp_ticks",   # rows edited from the popup (csrc/matrix/setup.c)
                "mxp_note", "mxp_per_note",                     # 2026-11-20: PER NOTE in its header (the checks read it)
                "sp_get", "sp_hits", "vm_visible", "vm_route_dest",   # 2026-11-25: SPREAD as a destination
                "ldp_pop", "ldp_poll", "ldp_draw", "ldp_visible", "ldp_p", "ldp_rows", "ldp_opens", "ldp_refusals",
                "ldp_turns", "ldp_keys", "ldp_erased", "ldp_full", "ldp_alone", "ldp_dropped", "ldp_built",
                "ldp_routes_drawn", "ldp_valid", "ldp_checks", "ldp_detents", "ldp_track",    # the DEST popup (csrc/matrix/dest_pop.c)
                "mxp_track", "mxe_rx", "mxe_poll", "mxe_reqs", "mxe_queued", "mxe_applied", "mxe_notices", "mxe_waits",
                "mxe_scans", "mxr_add", "mxr_depth", "mxr_mute", "mxr_remove", "mxr_dest_ok", "mxr_editable", "mxr_stock",
                "mxr_dest", "mxr_pool",   # MATRIX EDIT (mxedit.c)
                "kc_rx", "ps_rx", "kc_poll", "kc_menu_up", "kc_wait", "kc_reqs", "kc_jobs", "kc_done", "kc_refused", "kc_waits", "kc_lists",   # KIT / PRESET STORE (kitcmd.c)
                "kc_kdir_hook", "kc_pdir_hook", "kc_kser", "kc_pser",   # ... its directory serials (kitcmd/hooks.S, wire 2)
                "we_rx", "we_poll", "we_reqs", "we_queued", "we_applied", "we_done", "we_notices", "we_waits", "we_scans",
                "we_supers", "env2_host_set", "fxs_host_pick", "fxs_list_track", "ins_host_set", "ins_host_read",
                "fxp_host_set", "fxp_host_read", "msel_list_track", "pt_track", "smp_overlay_dirty", "mxr_sound", "env2_get",   # WISHES EDIT (livectl/wedit.c)
                "wish_rx", "wish_put_wait", "wish_puts",                         # travel (store.c: PUT, GET)
                "mx_eow", "mx_l4b", "mx_m_of", "mx_atab", "mx_lay_first", "mxa_convert", "mxa_compat", "mxa_converted", "mxa_changed",
                "mxa_saved", "mx_loaded", "mx_route_level", "wish_drop", "mxa_stored", "wish_att_head", "wish_att_lost",
                "kn_cur", "kn_tcb", "kn_d", "kn_items", "kn_seen", "kn_catches", "kn_held", "kn_passes", "kn_releases", "kn_locks",
                "kn_item", "kn_value", "kn_units", "kn_lock_snd", "kn_lock_kit",
                # 2026-11-26, Multitone's slot check and read-only slots (csrc/mtdata/slotchk*), ERASE ALL MOD DATA and
                # REMOVE FIRMWARE (csrc/sampler/eraseall.c)
                "mt_slotchk_load_hook", "mt_ro_wp_hook", "mt_slotchk_poll", "mt_ro_bits", "mt_sc_state", "mt_sc_slot",
                "mt_sc_why", "mt_sc_checks", "mt_sc_asks", "mt_sc_yes", "mt_sc_no", "mt_sc_loads", "mt_sc_skips",
                "mk2_type", "mk2_opened", "mk2_poll", "mk2_ro", "mk2_converted", "set_mk2", "mk2_found", "mk2_said", "dm_first",  # 2026-12-26 (csrc/wishes/mk2.c)
                "mt_ro_refusals", "mt_sc_line", "wish_mt_desc", "smp_er_mode", "smp_er_slot", "smp_er_start_mode", "smp_er_all_n", "smp_er_forget", "smp_er_booted",
                "smp_er_req_slot", "smp_er_pick", "smp_er_fw"]   # knob notches (csrc/knobs)                      # DEP the attenuverter (csrc/matrix/atten.c)
# the preset browser's ENGINE filter (csrc/presets, dnfw.waverider.engfilt): its hooks and the state the checks read
ENG_ENTRIES = ["eng_test_hook", "eng_sort_hook", "eng_ctor_hook", "eng_label", "eng_title", "eng_list", "eng_sort_row",
               "eng_clear", "eng_toggle", "eng_tick", "eng_match", "eng_mask", "eng_tests", "eng_lists", "eng_n",
               "eng_other", "eng_other_in", "eng_shown",
               "bks_left_hook", "bks_right_hook", "bks_key", "bks_next", "bks_steps", "bks_own"]   # bank step (bankstep.c)
# LIVE SELECT (csrc/msel/msel.c, live.c, live.S): its hooks and the state the checks read
LIVE_ENTRIES = ["live_menu_hook", "live_label", "live_box", "live_yes", "live_delta", "live_row", "live_on", "live_rows",
                "msel_poll", "ls_commits", "ls_reverts", "set_bits",
                "msel_group", "msel_list", "msel_list_end",   # 2.0 lamps (csrc/msel/mlamp.c; coldfire's list and group edits)
                # (2.0 stage 3 item 7) a machine genie's place, filled from its description (csrc/msel/mgenie.c; gate: link16 lamps)
                "msel_mlamp_of", "msel_mname", "msel_micon", "mnm_labels", "mnm_default", "mnm_widget", "mnm_name_short",
                "mnm_name_upper",
                "lm_shown", "lm_yes", "lm_no", "lm_n", "lm_poll", "lm_key", "lm_field", "lm_lines", "lm_back", "lm_visible", "lm_reloads", "lm_reload_ran", "lm_reload_rc", "lm_told",   # (10.9) the missing-lamp dialog
                "mg3_npages", "mg3_page", "mg3_active", "wr_grid3",   # (RIFT's lamps) a class 3 machine's pages (pages.C3_ENTRIES)
                "rift_page_draw", "rift_page_of", "rift_quant", "rift_label",   # (2026-12-19) RIFT's pages (csrc/rift/page.c)
                "mg_missing", "wish_save",   # (item 8) "?NAME": the name MACHINE SEL shows, the saver that keeps it (gate: link16 lamps)
                "flt_commit", "flt_defaults",   # 2026-12-04: an A2 filter machine picked: filter 2 transparent (msel.c; gate: a2fdef)
                # 2026-11-20: AMP ON/OFF for the drum machines (csrc/msel/ampsw.c): the state the drumamp check reads
                "as_mask", "as_gen", "as_turns", "as_draws", "as_drum", "as_on", "as_set", "as_poll", "as_pop", "as_draw",
                "as_sent",
                # 2026-11-28: FX 1/3's swaps (csrc/fxswap/fxs.c): the state the fx1swap check reads
                "fxs_poll", "fxs_pop", "fxs_frame", "fxs_set", "fxs_get", "fxs_pick", "fxs_and", "fxs_vcell", "fxs_open",
                "fxs_at", "fxs_opens", "fxs_picks", "fxs_frames", "fxs_cell", "ins_swamt", "ins_pkt2", "ins_migrated", "ins_dropped", "fxs_migrate", "fxs_knobs", "fxs_kseen", "fxs_draw", "fxs_draws", "fxs_any", "fxs_fxcloses", "fxs_fx_key", "msel_swap_list", "fxs_pends", "fxs_cancels", "fxs_pknobs", "fxs_pkseen", "fxs_filt_sets", "mxp_cancel_plain",
                # 2026-11-22: FILTER 2 (csrc/filter2/f2.c): the state the checks read
                "f2_up", "f2_gen", "f2_pkt", "f2_vlk", "f2_par", "f2_on", "f2_type", "f2_turns",
                "f2_opens", "f2_packs", "f2_toggles", "f2_pop", "f2_draw", "f2_dots", "f2_poll", "f2_frame", "f2_prep",
                "f2_trig", "f2_get", "f2_sent", "sl_f2_held", "sl_f2_set",
                # 2026-11-25: FILTER 2 like filter 1 (f2.c, msel.c FILTER 2 SEL)
                "f2_rset", "f2_converts", "f2_a1f_dels", "f2_picks", "f2_sel_row", "f2_sel_pick", "f2sel_open", "f2sel_at",
                "f2sel_opens", "f2sel_picks",
                # 2026-11-26: the same as filter 1 (f2.c, f2_page.c)
                "f2_bwrt", "f2_tbw", "f2_draws", "f2_field_drawn", "f2_put"]
# 2026-11-12: the DSP load budget (csrc/load): its hook and the state the emulator check reads
LOAD_ENTRIES = ["load_alloc_hook", "load_poll", "load_voice", "load_stock", "load_fx", "load_off", "load_checks",
                "load_over", "load_keyups", "load_sp_min", "load_last_sum", "load_last_need", "load_rows",
                # 2026-11-13: the budget by the DSP's room, the release tails (the checks set and read them)
                "load_meas", "load_extra", "load_busins", "load_pend", "load_pend_at", "load_tails", "load_by_room", "load_last_free",
                "load_last_vfree", "smp_ins_tail",  # 2026-11-25: the voices' own room (voicefix)
                "smp_tlm_cost", "smp_room_now", "smp_room_at", "smp_periods",
                "smp_lk", "smp_lk_at", "smp_lk_n"]         # 2026-11-26 (link-wd): the DSP's link packet
STOCKLINK_ENTRIES = ["skl_fill", "skl_rcopy", "skl_mode5", "skl_modex", "skl_tx_after", "skl_isr_install",
                     "skl_usbout", "skl_rxclr", "skl_wd"]                      # (only with DN2_STOCK_LINK_FAST: compile_page)
REPLY2X_ENTRIES = ["skl_daddr", "skl_rlea", "skl_rlea16", "skl_rpea", "skl_rw11", "skl_rpub", "skl_rdst"]   # (DN2_REPLY2X)
OBFAST_ENTRIES = ["obf_build_pair", "obf_in_loop", "obf_clr", "obf_cue", "obf_cue_runs"]   # (only with DN2_OB_FAST: compile_page)
# the parameter reports at one fixed rate (csrc/obrate, 2026-12-20): SEND's hook, the UI pass, the switch, the counters
OBRATE_ENTRIES = ["obr_send", "obr_real_send", "obr_take", "obr_poll", "obr_on", "obr_queued", "obr_merged", "obr_sent",
                  "obr_full", "obr_before"]
# full-speed USB AUDIO/MIDI, stage 1 (csrc/usbfs; only with DN2_USB_FS: compile_page): hook P, our entry 5, the setup copy,
# the record the monitor's PEEK reads
USBFS_ENTRIES = ["usbfs_speed_hook", "usbfs_speed", "usbfs_setup", "usbfs_entry", "usbfs_rec", "usbfs_on",
                 "usbfs_in_reset", "usbfs_in_slot", "usbfs_in_rate", "usbfs_in_start", "usbfs_in_prime", "usbfs_cb_mask",
                 "usbfs_out_tok", "usbfs_out_slot", "usbfs_out_len", "usbfs_fb_value", "usbfs_fb_tok", "usbfs_fb_len", "usbfs_out_rd", "usbfs_note",      # stage 2: the audio path
                 "usbfs_mode_hook", "usbfs_ob_left",    # a host sync's hold ends with mode 6 (2026-12-18)
                 "usbfs_hand_hook", "usbfs_hand", "usbcue_hands", "usbcue_on", "usbcue_chosen", "usbcue_choose",   # USB CUE (2026-12-05)
                 "usbcue4", "usbcue_out4", "usbfs_silent",
                 "xf_request_hook", "xf_request", "xf_on", "xf_entry", "xf_state", "xf_err", "xf_main", "xf_work", "xf_rx"]   # USB TRANSFER (2026-12-25)                                              # ... its 4 channels
# live control (csrc/livectl, docs/design/live-control/live-control.md): the sequencer's two hooks, the requests, the state the checks read
LC_ENTRIES = ["lc_tick", "lc_start", "lc_note", "lc_poll", "lc_ins", "lc_isr", "lc_mout", "lc_built", "lc_due",
              "lc_rt_isr", "lc_rt_mout", "lc_rt_rdy", "lc_rt_seen", "lc_rt_posts", "lc_rt_late", "lc_rt_age_max",
              "lc_rt_steps", "lc_rt_smsgs", "lc_rt_over", "lc_rt_passes", "lc_ring", "lc_rx", "lc_on", "lc_at", "lc_head", "lc_tail",
              "lc_made", "lc_sent", "lc_lost", "lc_msgs", "lc_waits", "lc_dropped",
              "lc_pre", "lc_erase", "lc_erm", "lc_erased", "lc_cleared", "lc_eskip", "lc_ops", "lc_orefused",
              "lc_play_poll", "lc_held", "lc_plays", "lc_pdrop", "lc_msg_up", "lc_msgs_shown", "lc_msg_local",
              "lc_set_poll", "lc_sets", "lc_srefused", "lc_rec_poll", "lc_recs", "lc_rrefused",
              "lc_seq_poll", "lc_qdone", "lc_qrefused", "lc_ptnv",
              "jk_menu_hook", "jk_row", "jk_yes", "jk_pop", "jk_poll", "jk_draw", "jk_visible", "jk_yield", "jk_push",
              "jk_off", "jk_open", "jk_reason", "jk_have", "jk_drawn", "jk_pages", "jk_keys", "jk_klost", "jk_rows",
              "jk_opens", "jk_built", "jk_rebuilds", "lk_pop", "slk_poll", "lk_push", "lk_led", "lk_on", "lk_pend", "lk_id", "lk_acked", "lk_reqs",
              "lk_pushes", "lk_claims", "lk_says", "lk_ms", "lc_push",
              # the USB black box (csrc/livectl/usbbox.c, docs/research/coldfire/usb-stall.md)
              "ubx_rx", "ubx_sample", "ubx_send_ok", "ubx_req", "ubx_view", "ubx_draw", "ubx_draws", "ubx_rx_n",
              "ubx_replies", "ubx_reply_skips", "ubx_push_skips", "ubx_send_at", "ubx_lone_f7", "ubx_abandoned",
              "ubx_freed", "ubx_full_drops", "mtr_big_at", "smp_rx", "ubx_status_hook", "ubx_take_hook",
              # per-track FILL (csrc/livectl/tfill.c, tfill.S, 2026-12-21)
              "tf_tst", "tf_ui", "tf_cc", "tf_stop", "tf_switch", "tf_poll", "tf_rx", "tf_on", "tf_ccs", "tf_stops", "tf_switches",
              # the fill mode on [PAGE] (csrc/livectl/pagefill.c, 2026-12-21)
              "pfl_due", "pfl_key", "pfl_led", "pfl_poll", "pfl_state", "pfl_sel", "pfl_taps", "pfl_holds", "pfl_modes",
              "pfl_toggles", "pfl_ends", "pfl_hold_ticks",
              # [TRK] double press: TRK SELECT NORMAL / SILENT (csrc/livectl/pagefill.c, 2026-12-22)
              "tsl_toggles", "tsl_taps"]
# 2026-11-26 Multitone on stock 1.12 (csrc/mtdata/boot112.c): its hooks, and what the wsguard step reads
MT112_ENTRIES = ["mt112_boot", "mt112_poll", "mt112_slot_written", "mt112_mram_store", "mt112_next", "mt112_slot_tail",
                 "mt112_armed", "mt112_state", "mt112_asked", "mt112_mram_d0", "mt112_verdict", "mt112_bank", "mt112_unsaved",
                 "mt112_mram_held", "mt112_next_held", "mt112_loads", "mt112_ws_writes", "mt112_slot_writes",
                 "mt112_fails", "mt112_ws_last",
                 "mt_prog_step", "mt_prog_dsp", "mt_prog_uploaded",
                 "mt_bar_t", "mt_bar_base", "mt_bar_steps", "mt_build_name",   # 2026-11-26: csrc/multitone/guestbar.c
                 "mt_guest_lines",                    # 2026-11-28: the guest's own boot lines (guestbar.c)
                 "mt_prog_at", "mt_prog_item", "mt_prog_decode", "mt_bar_dec", "mt_bar_items",   # 2026-12-02: the bar
                 "mt_bar_s1", "mt_bar_s2", "mt_bar_s3", "mt_bar_s4", "mt_bar_s5",     # ... through stock's boot (guestbar.S)
                 "sm_state", "mt1_quiet"]   # 2026-11-27 (guest-hang): SAFE MODE stood down in a guest; the last quiet
# the USB link's pop-ups (csrc/usbfs/usbnote.c, from page.c wr_poll; always built: it reads usbfs.c's state, which is too)
UN_ENTRIES = ["un_poll", "un_count", "un_last", "ut_rx", "ut_sent", "ut_poll", "ut_unplug", "ut_hand"]   # (2026-12-17: usbtmp.c)
# (2.2.0) Digiwerk's Deja vu LFO waves and arp modes (csrc/dwmods): what the composer points stock at, and what the
# gate's dejavu and tmarp steps read
DW2_ENTRIES = ["dv_wave_s", "dv_quant_s", "dv_mode_b", "dv_glyph", "dv_fmt", "dv_fmt_short", "dv_wave_a", "dv_quant_a",
               "dv_loop", "dv_rng", "dv_calls", "dv_steps", "dv_names", "am_mode", "am_s_tm", "am_menu_draw",
               "am_menu_tick", "am_mode_name", "am_knob_mode", "am_knob_e", "am_pick", "am_tm", "am_tml", "am_tr",
               "am_chg", "am_rng", "am_picks", "am_tms", "dw2_key"]
LINK_ENTRIES = LINK_ENTRIES + DW2_ENTRIES + UN_ENTRIES + USBFS_ENTRIES + MT112_ENTRIES + LC_ENTRIES + STOCKLINK_ENTRIES + REPLY2X_ENTRIES + OBFAST_ENTRIES + OBRATE_ENTRIES + WISH_ENTRIES + LOAD_ENTRIES + LIVE_ENTRIES + ENG_ENTRIES + DEVTEST_ENTRIES + LZMA7_ENTRIES + MOD_ENTRIES + SLIDE_ENTRIES + METER_ENTRIES + FDN8_ENTRIES + XDLY_ENTRIES + FXP_ENTRIES + CUE_ENTRIES + INS_ENTRIES + HOLD_ENTRIES + PARA_ENTRIES + MAC_ENTRIES + RECALL_ENTRIES


# the list popup (csrc/waverider/popup.c, docs/design/ui/popups.md): on our machines' and FX's list parameters,
# and on stock parameters' lists (popup_stock.c); each part ships alone
POPUP_OURS = True
POPUP_STOCK = True
POPUP_MIN = 4          # the shortest list that pops up: 2 or 3 entries (a switch, FDN8's TYPE) do not (the User)


def available() -> bool:
    return cbuild.available()


def page_defines() -> dict:
    """the constants page.c and its sources are built with (-D; test/lamps3_host.c builds lamps.c with them too)"""
    from ..sampler import machines as SM
    from . import dsp
    defines = {"SMP_MIRROR": hex(SM.MIRROR), "SMP_MIRROR_BYTES": hex(SM.MIRROR_BYTES),
               "SMP_POOL_DDR": hex(dsp.SMP_POOL_DDR), "LINK_SEED": hex(SM.LINK_SEED),
               "POOL_MAGIC": hex(SM.POOL_MAGIC) + "u", "NAMES_OFFSET": SM.NAMES_OFFSET,
               "NAME_BYTES": SM.NAME_BYTES, "DATA_OFFSET": hex(SM.DATA_OFFSET),
               "POOL_SLOTS": SM.POOL_SLOTS}
    from . import pages as PG
    defines["METER_RAM"] = hex(PG.METER_RAM)      # the system meter's block (csrc/meter)
    defines["WISH_AREA"] = hex(PG.WISH_RAM) + "u"  # the wishes record's RAM (csrc/wishes/wish.h)
    defines["MX_RAM"] = hex(PG.MX_RAM) + "u"      # the matrix's tables (csrc/matrix/matrix.c)
    defines["MX_BYTES"] = PG.MX_BYTES
    defines["WR_LOAD_BOUND"] = PG.STORED_LAST + 2   # the stored-sound LOAD's machine bound (csrc/wishes/hooks.S replays it)
    from ..multitone import mtfw as _mtfw         # 2026-11-25: what this build is, for Multitone (csrc/wishes/stampw.c)
    from .. import modversion as _mv              # 2026-11-28: layout 2, the build date (the slot's MTID shows it)
    defines["MT_FW_DESC"] = _mtfw.c_initializer(_mtfw.descriptor(date=_mv.mod_date()))
    defines["MT_ERASE_ALL"] = _mtfw.erase_all_initializer()   # 2026-11-26: ERASE ALL MOD DATA's spans (eraseall.c)
    defines["MT112_SIDECAR"] = 1                  # 2026-12-10: boot112.c notes each slot written for the sidecar (ident.c)
    if SV_OWN:
        defines["MT_SV_OWN"] = 1                  # 2026-12-13: Wishes' own identity engine (SV_OWN above)
    defines["MOD_RAM"] = hex(PG.MOD_RAM) + "u"    # csrc/modulation's state (2026-11-11)
    defines["MOD_RAM_A"] = hex(PG.MOD_RAM)        # the same for the assembler (2026-11-21: hooks.S's mod_wb_cell, inline)
    defines["MOD_CASCADE_BYTES"] = PG.MOD_CASCADE_BYTES
    defines["MOD_MOVING_RAM"] = hex(PG.MOD_RAM + PG.MOD_CASCADE_BYTES) + "u"
    defines["MOD_MOVING_BYTES"] = PG.MOD_BYTES - PG.MOD_CASCADE_BYTES
    defines["PROF_RAM"] = hex(PG.PROF_RAM)        # the CPU profiler's state and ring (csrc/devtest/prof.c)
    defines["FR_RAM"] = hex(PG.FR_RAM)            # the frame record ring (csrc/stocklink skl_fill)
    defines["FR_N"] = PG.FR_N
    defines["FR_ENTRY"] = PG.FR_ENTRY
    defines["PROF_BYTES"] = hex(PG.PROF_BYTES)
    defines["LAMP_LIB_RAM"] = hex(PG.LAMP_LIB_RAM)   # (2026-12-19) the lamps' store at power-on: the profiler's ring
    defines["LAMP_LIB_BYTES"] = hex(PG.LAMP_LIB_BYTES) + "u"
    for name, va in PG.DMA_SEC.items():       # 2026-12-12: the +Drive sectors stock's DMA fills, outside the chunk
        defines["WR_SEC_" + name] = hex(va) + "u"
    defines["WPOP_OURS"] = int(POPUP_OURS)        # the list popup's two parts (csrc/waverider/popup.c)
    defines["WPOP_STOCK"] = int(POPUP_STOCK)
    defines["WPOP_MIN"] = int(POPUP_MIN)
    for name in ("POOL_BYTES", "REC_OFFSET", "REC_END", "RAM_PROVEN", "SLICE_AREA", "TABLE_AREA", "TABLE_ROOM", "TABLE_READY", "TABLE_MAGIC", "TABLE_SUM_AT", "TABLE_LOAD", "PV_TABLE", "CMD_OFFSET", "STATUS_MAGIC", "TDM_TAG",
                 "RX_MAGIC", "TX_MAGIC", "POS_MAGIC", "POS_NONE", "POS_ONE", "META_PTR", "META_PTR_MAGIC", "META_MAGIC", "META_FOLDERS",
                 "META_FOLDER_BYTES", "META_SLOT_BYTES", "META_NAME_BYTES", "META_BYTES", "LIBID_OFFSET",
                 "LV_MAGIC", "CLIP_MAGIC", "LK_MAGIC", "MBX_MAGIC", "LK_UNITS", "LK_VERSION", "LV_ONE", "LV_WANT_OFF", "LV_WANT", "LV_REPLY_AT", "LV_REPLY_MAGIC",
                 "BANK_AREA", "BANK_PAGE", "BANK_MAGIC", "BANK_META", "BANK_SLICES", "BANK_RAM", "TABLE_RAM_MAX", "LIB_AREA", "LIB_STORE"):   # v0.16; v0.25 POS; 2026-11-20 the mixer meters
        defines[name] = hex(getattr(SM, name)) + "u"
    from . import ampsw as _as                  # 2026-11-20: AMP ON/OFF's word for the DSP (csrc/sampler/link.c)
    defines["AS_POOL_OFF"] = hex(_as.pool_off()) + "u"
    defines["AS_MAGIC"] = hex(_as.MAGIC) + "u"
    from . import loader as _ld                  # 2.0 lamps (csrc/sampler/lamps.c): the DSP loader's library format
    for name in ("POOL_DM", "POOL_BYTES", "LIB_MAGIC", "UNIT_MAGIC", "MAX_PATCHES", "MAX_UNITS", "VERSION", "LIB_HDR", "UNIT_HDR",
                 "LIB_READY", "LIB_READY_AT", "PAD_ALIGN", "OUT_TAG"):
        defines["LD_" + name] = hex(getattr(_ld, name)) + "u"
    from ..engines.machines import WIDE_FIRST as _wf, WIDE_N as _wn   # (2026-12-18) the wide machines' runtime slots
    defines["WIDE_FIRST"], defines["WIDE_N"], defines["WIDE_FIRST_A"] = f"{_wf}u", f"{_wn}u", _wf   # (_A: the assembler's)
    defines["MT_WIDE_RUNS"] = "wish_wide_runs"    # (csrc/mtdata) which wide machines a project may name without a question
    defines["LD_WIDE_GTAB"] = hex(_ld.wide_gtab_dm()) + "u"   # slot WIDE_FIRST's JUMP in the walk's table (lamps.c wide_patch)
    from . import lou as _lou                    # 2.0 load on use (csrc/sampler/lou.c): the request page, its answer
    assert SM.POOL_DDR % _ld.PAD_ALIGN == 0      # (lamps.c pads each record from its offset in the pool)
    for name in ("AREA", "REQ_MAGIC", "SEED", "LOAD", "UNLOAD", "SLOTS", "OPS_MAX", "HDR_WORDS", "PLACE_ALIGN",
                 "SPAN_ALIGN", "REQ_OFF", "INS_KEY", "W_INUSE", "LAMP_SLOTS", "TAB_SLOT", "ALIAS", "ALIAS_KEY"):
        defines["LOU_" + name] = hex(getattr(_lou, name)) + "u"
    defines["LOU_TAB_LO"], defines["LOU_TAB_HI"] = (hex(v) + "u" for v in _lou.TAB)     # (csrc/sampler/lou_tab.h)
    _blk = _lou.blocks()                         # the pool's blocks in L2 (DM byte addresses), as many as it has
    defines["LOU_BLK"] = "{" + ", ".join(f"{{{lo:#x}u, {hi:#x}u}}" for lo, hi in _blk) + "}"
    defines["LOU_BLOCKS"] = str(len(_blk))
    from . import dspmem as _dm                  # (2026-12-17) the meter's " RAM" row: the DSP's fast memory, the build's use
    _dm_total, _dm_static, _dm_pool = _dm.figures()
    defines["DSPM_TOTAL"] = hex(_dm_total) + "u"
    defines["DSPM_STATIC"] = hex(_dm_static) + "u"
    for name in ("MACH_ID", "MACH_SPAN", "ID_MASK", "PART_SHIFT", "PARTS_MAX", "KEY_PAGE", "KEY_MASK"):   # (stage 2) genie words
        defines["LOU_" + name] = hex(getattr(_lou, name)) + "u"
    for name in ("AREA_OP", "AREA_BIG", "AW_WORDS_MASK", "AW_ALIGN_SHIFT", "AW_FALLBACK", "AW_KIND_SHIFT"):   # (10.9) areas
        defines["LOU_" + name] = hex(getattr(_lou, name)) + "u"
    for pname, pool in (("DDR", _lou.DDR_POOL), ("L1", _lou.L1_POOL)):    # (10.9) the areas' pools besides L2's
        defines[f"LOU_{pname}_BLK"] = "{" + ", ".join(f"{{{lo:#x}u, {hi:#x}u}}" for lo, hi in pool or ((0, 0),)) + "}"
        defines[f"LOU_{pname}_BLOCKS"] = str(len(pool))
    from . import reloc as _rl                   # (2.0 stage 3 item 4) a unit placed first-fit and moved there
    for name in ("UNIT_ENTRY_VERSION", "UNIT_ENTRY_ABI", "RELOC_MAX", "PLACE_ALIGN", "VISA_DM", "VISA_SW", "AREA_MAX", "A_L2", "A_DDR", "A_L1",
                 "A_CONST", "F_PERVOICE", "F_NOZERO", "F_FALLBACK", "F_SHARED", "F_ALL", "ALIGN_LOG_MIN", "ALIGN_LOG_MAX", "VOICES",
                 "AREA_SPAN", "AREA_LINK0", "DATA_BIT", "AREA_SHIFT", "OFF_MASK", "KIND_SHIFT", "FLAGS_SHIFT",
                 "ALIGN_SHIFT", "KEY_MASK"):   # (10.9) a unit's areas
        defines["LD_" + name] = hex(getattr(_rl, name)) + "u"
    from . import lamp as _lamp                  # the base's lamp ABI version (lamp_abi.json), in LAMPS STATUS
    defines["LD_ABI"] = hex(_lamp.abi()[0] << 16 | _lamp.abi()[1]) + "u"
    from . import cflamp as _cfl                 # (lamp ABI 1.2) kind 3: the ColdFire module pool and the hooks (cfmods.c)
    defines["CF_POOL"], defines["CF_POOL_BYTES"] = hex(_cfl.POOL) + "u", hex(_cfl.POOL_BYTES) + "u"
    defines["CF_HOOK_N"], defines["CF_HOOK_PROBE"] = f"{_cfl.HOOK_N}u", f"{_cfl.HOOK_PROBE}u"
    defines["CF_HOOK_WIDE_TEXT"] = f"{_cfl.HOOK_WIDE_TEXT}u"
    defines["CF_HOOK_FRAME"] = f"{_cfl.HOOK_FRAME}u"
    # (2.2.0, POOL22) the shared hooks (a bit per id: cfmods.c cf_ask's chain) and the chain's length
    defines["CF_HOOK_SHARED"] = hex(sum(1 << h for h in _cfl.SHARED)) + "u"
    defines["CF_CHAIN_MAX"] = f"{_cfl.CHAIN_MAX}u"
    # (2.2.0) CMP3 (csrc/cmp3/cmp3.c): its module's hook, its record (dnfw.cmp3.design REC_*), its words for the DSP
    from ..cmp3 import design as _c3
    defines["CF_HOOK_CMP3"] = f"{_cfl.HOOK_CMP3}u"
    defines["CMP3_REC_BYTES"], defines["CMP3_PAR_WORDS"] = f"{_c3.REC_BYTES}u", f"{len(_c3.PAR_NAMES)}u"
    defines["CMP3_DEF"] = "{" + ", ".join(str(b) for b in _c3.record_defaults()) + "}"
    defines["CMP3_POOL_OFF"] = hex(_c3.ready_off()) + "u"
    from . import abi1 as _abi1, abirec as _abr, imports as _im, sites as _st   # (ABI 1.0) lamps.c abi_resolve's tables
    _imp, _ext, _sites = _abr.build_tables()
    defines["LD_NIMPORTS"], defines["LD_NSITES"] = str(len(_imp)), str(len(_sites))
    defines["LD_IMPORTS"] = "{" + ", ".join(f"{v:#x}u" for v in _imp) + "}"
    defines["LD_IMPORT_EXT"] = "{" + ", ".join(f"{v:#x}u" for v in _ext) + "}"
    defines["LD_SITES"] = "{" + ", ".join(f"{a:#x}u" for a, _n in _sites) + "}"      # (two arrays: the V4e has no
    defines["LD_SITE_N"] = "{" + ", ".join(f"{n}u" for _a, n in _sites) + "}"           # scaled index of 8)
    defines["LD_SITE_STRIDE"] = "{" + ", ".join(f"{k.stride}u" for k in _st.KINDS) + "}"
    defines["LD_IMPORTS_MAX"] = f"{_abi1.IMPORTS_MAX}u"
    defines["LD_SITE_LINK"], defines["LD_SITE_KIND_SHIFT"] = hex(_st.SITE_LINK) + "u", f"{_st.KIND_SHIFT}u"
    defines["LD_IMP_IDX_SHIFT"], defines["LD_IMP_IDX_MAX"] = f"{_im.IDX_SHIFT}u", hex(_im.IDX_MAX) + "u"
    defines["LD_IMP_OFF_MASK"], defines["LD_CODE_LINK"] = hex(_im.OFF_MASK) + "u", hex(_im.CODE_LINK) + "u"
    defines["LD_DATA_LINK"], defines["LD_DATA_SHIFT"] = hex(_im.DATA_LINK) + "u", f"{_im.DATA_SHIFT}u"
    from ..inserts import design as _insd        # (2.0 stage 3 item 3) the insert types the base runs as genies: a lamp's
    defines["INS_GENIE_MASK"] = hex(sum(1 << y for y in _insd.GENIE)) + "u"   # description of another is refused
    defines["INS_GDESC_MASK"] = hex(sum(1 << y for y in _insd.GDESC)) + "u"   # (stage 4) those whose data it carries
    # (stage 4 family 2) the chorus send's TYPE JUNO wants JUNO's unit (genies.c fxg_wants_global): its genie key, the
    # loader's insert genie word (loader.INS_GENIE_ID + type); 0: JUNO is no genie
    # (family 6) and the reverb and delay sends' TYPE, FDN8's and XDLY's
    for _n in ("JUNO", "FDN8", "XDLY"):
        _y = getattr(_insd, _n)
        defines[f"INS_{_n}_KEY"] = hex(0x100 + _y if _y in _insd.GENIE else 0) + "u"
    # (2.2.0) and the master's TYPE CMP3, CMP3's unit (its key: lou.CMP3_KEY; 0: no unit)
    from . import loader as _ldr
    defines["INS_CMP3_KEY"] = hex(_lou.CMP3_KEY if _ldr.CMP3_UNITS else 0) + "u"
    # (stage 4 family 4) the A2 models as genies (genies.c fxg_wants_track): their filter types, the key's base
    from ..inserts import host_c as _hc
    defines.update(_hc.a2f_defines())
    from . import lampdesc as _lds               # (item 6) a description's size (72: the place map since item 6)
    defines["INS_DESC_BYTES"] = hex(_lds.BYTES) + "u"
    from ..engines.machines import FIXED_LAMP_TYPES as _ftypes   # the types kept for lamps' machines (TRX-SD, RIFT's, MACHINEDRUM):
    from . import syngenie as _sg                # (2.0 stage 4) and the wishes lamp's engines' (presence descriptions)
    from ..sampler import dt2lamp as _dt2        # (2.1) and the dt2 lamp's one, ONESHOT's type (the type alias)
    _kept = {*_ftypes, *_sg.TYPES, *((_dt2.KEY_TYPE,) if _dt2.on() else ())}   # another is refused
    defines["MACH_GENIE_HI"] = hex(sum(1 << (t - 32) for t in _kept if t >= 32)) + "u"
    defines["MACH_GENIE_LO"] = hex(sum(1 << t for t in _kept if t < 32)) + "u"
    _recs3 = _lds.MACHINE_RECORDS                # (10.9 #6) the records a class 3 knob may name (lamps.c desc3_bad)
    assert all(208 <= r < 272 for r in _recs3)
    defines["MACH_REC3_LO"] = hex(sum(1 << (r - 208) for r in _recs3 if r < 240)) + "u"
    defines["MACH_REC3_HI"] = hex(sum(1 << (r - 240) for r in _recs3 if r >= 240)) + "u"
    # (2026-12-20, docs/design/dsp-load/wide-40.md) the records a wide machine's knob may name (lamps.c knob3_bad): bit r - 206
    # of MACH_WREC0 (206..237), r - 238 of MACH_WREC1 (238..269), r - 270 of MACH_WREC2 (270..301)
    assert all(206 <= r < 302 for r in _lds.WIDE_RECORDS)
    for _k in range(3):
        defines[f"MACH_WREC{_k}"] = hex(sum(1 << (r - 206 - 32 * _k) for r in _lds.WIDE_RECORDS
                                            if 206 + 32 * _k <= r < 238 + 32 * _k)) + "u"
    defines["MACH_DESC3_KNOBS"] = f"{_lds.KNOBS3_MAX}u"         # (2026-12-20) 40 knobs, 5 pages
    defines["MACH_DESC3_BYTES"] = hex(_lds.BYTES3_MAX) + "u"   # (10.9 #6) a class 3 description at most: 936
    from . import storeprobe as _sp              # 2.0's store probe (a test build): 86 STORE PROBE, K_PROBE (csrc/sampler/link.c)
    defines["WR_STOREPROBE"] = int(_sp.ENABLED)
    from . import mbx as _mbx                    # 2026-11-28: the debug monitor's DSP mailbox request words (csrc/sampler/link.c)
    defines["MBX_POOL_OFF"] = hex(_mbx.pool_off()) + "u"
    from ..filter2 import design as _f2          # 2026-11-22: FILTER 2's words for the DSP (csrc/sampler/link.c)
    defines["F2_POOL_OFF"] = hex(_f2.pool_off()) + "u"
    # 2026-11-26: the header (PKT_WORDS at pool_off) and the slots' words (4 a slot at slots_off), sent slots first
    defines["F2_HDR_WORDS"] = _f2.PKT_WORDS
    defines["F2_SLOTS_OFF"] = hex(_f2.slots_off()) + "u"
    defines["F2_SLOT_WORDS"] = _f2.SLOT_WORDS_ALL
    defines["F2_WORDS"] = _f2.PKT_WORDS + _f2.SLOT_WORDS_ALL
    defines["F2_MAGIC"] = hex(_f2.MAGIC) + "u"
    defines["F2_TAG_SHIFT"] = _f2.TAG_SHIFT     # 2026-12-29 (F2ATK): each voice's words tagged with its track + 1
    defines["F2_TAG_NONE"] = _f2.TAG_NONE
    for name in ("LV_CH", "LV_BIT_MAIN_OB", "LV_BIT_DAC", "LV_BIT_IN", "LV_BIT_REC"):
        defines[name] = int(getattr(SM, name))
    for name in ("REC_FIRST", "REC_SLOTS", "REC_SLOT_SHIFT", "CMD_SEND", "CMD_VERIFY", "CMD_PROBE", "CMD_PREVIEW", "CMD_SCAN",
                 "RX_WORDS", "TX_WORDS", "CMD_WORDS", "PV_ROW_WORDS",
                 "BUF_N", "BUF_HALVES", "BUF_ENTRY", "BUF_DIR", "BUF_SLOT0", "BOUNCE_TYPE", "BANK_N"):   # v0.44 BOUNCE; v0.65
        defines[name] = int(getattr(SM, name))
    import os
    if PG.stock_units_on():
        defines["DN2_STOCK_UNITS"] = 1            # the stock records' units (md_page.c, page.c): a build option
    if PG.ob_fast_on():
        defines["DN2_OB_FAST"] = 1                # csrc/obfast: stock's Overbridge path, less work (an option)
    if PG.ob_ring12_on():
        defines["DN2_OB_RING12"] = 1              # stock's Overbridge ring of 12: home A in mode 6 (matrix.c mk_poll)
    if PG.stock_link_fast_on():
        defines["DN2_STOCK_LINK_FAST"] = 1        # csrc/stocklink: stock's link and USB passes, less work (an option)
    if PG.reply2x_on():
        defines["DN2_REPLY2X"] = 1                # csrc/stocklink 10.: the reply double buffer, no copy (an option)
    if PG.lfo_halfrate_on():
        defines["DN2_LFO_HALFRATE"] = 1           # half the voices' LFOs a frame (cascade.c lh_args): an option
    if PG.route8_on():
        defines["DN2_ROUTE8"] = 1                 # the route tables in 8 bytes a route (matrix.c): an option
    from ..perc import guard as _guard
    if _guard.guard_off():
        defines["DN2_GUARD_OFF"] = 1             # a measuring build: every voice limit off, VOICE BUDGET too (load.c)
    if PG.route_probe_on():
        defines["DN2_ROUTE_PROBE"] = 1            # mx_probe before mx_eval (matrix.c, hooks.S): a test build's
    defines["STEREO"] = int(PG.stereo_on())       # stereo samples (csrc/sampler/frame.h): the tree's switch (dnfw.switches)
    if PG.stereo_on():
        defines["MT_IDS_STEREO"] = 1              # their identities (the kit's ids.c, from the kit that knows it)
    # where stock reads the parameter records and the LFOs' live state: every one of our C sources reads them
    # through these (2026-11-29: LFO4, which moved both behind DN2_LFO4, was removed)
    defines.update({k: f"{v:#x}u" for k, v in PG.stock_bases().items()})
    # 2026-11-17: lfo_fast (csrc/modulation/hooks.S), stock's LFO evaluator as the build runs it: lfowaves'
    # addresses in it, read out of its edits (dnfw.waverider.lfofast checks them word for word); hooks.S defines
    # LF_LIVE / LF_BACKUP itself (stock's)
    from . import lfofast as _lf
    defines.update({k: v for k, v in _lf.defines(_lf.specs()).items() if k not in ("LF_LIVE", "LF_BACKUP")})
    if os.environ.get("DNFW_SMP_STORE_TEST"):
        # an emulator-only build: the +Drive region inside the emulator's 15 MB device
        # (never shipped: scripts/gen_waverider_code.py refuses to write it)
        sector, floor = os.environ["DNFW_SMP_STORE_TEST"].split(",")
        defines.update({"STORE_SECTOR": sector + "u", "STORE_FLOOR": floor + "u"})
    return defines


def compile_page(header: str, *, base: int) -> tuple:
    """-> (image, symbols, bss, abs32, cold) of page.c linked at BASE, with HEADER as wr_gen.h; cold = the cold half's
    {load, code, bss} (cpage.COLD)"""
    with tempfile.TemporaryDirectory(prefix="wr_gen_", dir=SOURCE.parent) as tmp:
        (pathlib.Path(tmp) / "wr_gen.h").write_bytes(header.encode())
        defines = page_defines()
        from . import pages as PG
        from . import cfparts
        # (2.2.0, POOL22) our lamps' ColdFire parts leave the base: their sources are their lamps' modules, and the base
        # links one trampoline per routine of theirs it calls (dnfw.waverider.cfparts)
        tramps = pathlib.Path(tmp) / "cf_tramps.S"
        tramps.write_text(cfparts.tramps_source())
        moved = cfparts.moved_sources()
        extra = [tramps]
        needs = sorted(cfparts.base_needs(pathlib.Path(tmp), defines))   # (what the modules call: kept in the base)
        linked = cbuild.build([s for s in (SOURCE, *LINK_SOURCES) if s not in moved] + extra, base=base,
                              entries=[ENTRY, POLL, OVERLAY, *(e for e in LINK_ENTRIES
                                                               if (PG.stock_link_fast_on() or e not in STOCKLINK_ENTRIES)
                                                               and (PG.reply2x_on() or e not in REPLY2X_ENTRIES)
                                                               and (PG.ob_fast_on() or e not in OBFAST_ENTRIES)
                                                               and (PG.usb_fs_on() or e not in USBFS_ENTRIES)), *needs],
                              include=[pathlib.Path(tmp)], defines=defines,
                              hot=dataclasses.replace(HOT, cold=COLD, cold_base=PG.C_COLD_LOAD))
    # libgcc's 64-bit helpers use instructions the ColdFire lacks (an illegal-instruction
    # exception on the instrument, found in the emulator in v0.16): none may be linked
    wide = sorted(n for n in linked.symbols if n.endswith("di3") or n.endswith("di4"))
    if wide:
        raise RuntimeError(f"the page renderer links libgcc's 64-bit helpers {wide}: use 32-bit arithmetic")
    # (2026-12-27, cfcold) the cold half: a CODE chunk of its own (dnfw.waverider.coldfire, dnfw.mods.waverider)
    cold = {"load": linked.cold_base, "code": linked.cold_image, "bss": linked.cold_bss}
    # (2.2.0, POOL22) the global symbols of both halves (a keyed module links against them: dnfw.waverider.cfparts)
    cold["globals"] = sorted(n for n, k in linked.kinds.items() if k.isupper() and k not in "AU" and not n.startswith("__"))
    return linked.image, linked.symbols, linked.bss, linked.abs32, cold
