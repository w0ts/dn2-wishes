# RIFT's engines (vendored)

The engine packages in this folder are RIFT, by the DN2-Rift project (De-Pattern), licensed under the GNU Affero
General Public License v3.0 (LICENSE here). Third-party code inside them keeps its own notices (THIRD-PARTY.md here).
They were copied unchanged from the fork w0ts/DN2-Rift by `scripts/rift_vendor.py`; VENDOR.json records the commit and
each file's sha256. Our own files here (this notice, `__init__.py`, and the shims under `perc/`, `waverider/`, `ping/`,
`mnm/`, `route/` and `sampler/` that stand in for DN2-Rift's base) are listed in `rift_vendor.SHIMS` and are never
overwritten; `walk.py`, `genie.py`, `own.py`, `desc.py` and `bench.py` are ours too. The `rift` and `rift2` lamps
built from these sources carry LICENSE, THIRD-PARTY.md and this authorship line.

The machines' pages in the base are RIFT's too, under the same licence: `csrc/rift/page.c` (the symbols, the cells, the
choice's box, LIGATURE's patch page, the value texts and the choices' knob steps) comes from DN2-Rift's
`csrc/sampler/smp_page.c` and `fmt.c` at VENDOR.json's commit, put on this base's screen code, and `pagetab.py` holds its
symbol tables (its `src/dnfw/waverider/pages.py`) beside what it reads from the engine packages here. A base firmware with
these pages therefore carries RIFT's LICENSE and THIRD-PARTY.md as the lamps do.
