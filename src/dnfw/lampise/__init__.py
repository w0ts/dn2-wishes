"""Lampise: digikit machine modules (ElekLabs/digikit, AGPL-3.0) built into Wishes lamp genies, at build time.

docs/design/dsp-load/lampise.md. A digikit module (module.toml, the builder calls of its src/module.c, its DSP assembly)
becomes a wide machine of a lamp: its assembly behind a generated shim that speaks digikit's machine contract
(dk_voice_in, note_on, render) from the RIFT walk's genie contract, and a class 4 page description.

- dkmodule: reads a module (its parameters, its descriptor, its entries, its assembly).
- asm: its assembly made into one unit's text (labels prefixed, branches PC-relative) and the shim around it.
- pack: the unit assembled (selas), its lamp record and the lamp.
"""
