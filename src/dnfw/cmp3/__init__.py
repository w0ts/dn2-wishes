# SPDX-License-Identifier: GPL-3.0-or-later
"""CMP3, a 3-band master compressor beside Elektron's (2.1.1 study, stage 1; docs/design/effects/cmp3.md).

Ported from Digiwerk (github.com/naturarum/dn2-cfw, fx/mbcomp.c, by naturarum and contributors, GPL-2.0-or-later,
used here under GPL-3.0-or-later; THIRD-PARTY.md). Its design: the master compressor's input split at two
Linkwitz-Riley crossovers into LOW, MID and HIGH, each band compressed by a copy of the stock DN2 compressor's law
(Digiwerk's map of it, notes/T6.4: a peak detector, a hard knee, the stock "smooth decoupled" release-then-attack
pair, makeup 0..+24 dB, the stock ATK, REL, ratio and MIX tables read in place), the bands summed back, the wet
clipped at +-1.0 as stock's, a dry/wet MIX per band with the stock one-poles.

- design.py: where everything lives, the knobs' laws, the stock tables;
- ref.py: the reference in numpy float32, every operation in the program's order;
- program.py: the DSP code (dnfw.perc.dsl), emitted as SHARC assembly and run as its own model.

With CMP3 off (its parameter block without MAGIC, every build until the ColdFire sends one) the master's CJUMP lands
on wr_cmp3, which gives every register back and JUMPs to the stock compressor: the stock output, bit for bit
(scripts/sharc_cmp3_step.py, its stockout case).
"""
