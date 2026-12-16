# The optimal packer (v0.65)

**Why.** v0.64 HOLD left 291 bytes of the 2 MiB the USB upgrade can take
(`docs/research/os-file/usb-upgrade-limit.md`); every feature after it needed room. The image's size is the
*compressed* size of the sections the build changes (MAIN OS, 3, and the DSP program, 7), and
they were packed by `codec/aplibpack.py`: greedy matching with one step of lookahead, chosen in
2026-09 because a full parse was out of reach in Python.

**What.** `codec/apopt.c` chooses the tokens by a forward dynamic program over every byte (the
least bits to reach each position; the last offset carried along each best path; a 1,024-deep
2-byte hash chain, nearest offset first for each length). Same format, same cost model, same
limits as aplibpack (offset at most 1,044,480, inside Elektron's 1 MiB window; length at most
2,048; min 3 past offset 3,328). The bits are still written by aplibpack's own `_Writer`
(`codec/aplibopt.py`). `container.section.compress` uses it and depacks every stream it makes
before using it.

| v0.64 HOLD's sections | greedy (v0.64) | optimal | |
|---|---|---|---|
| 3 MAIN OS (3,449,156 B) | 1,291,136 | 1,219,072 | -72,064 |
| 7 DSP (1,018,432 B) | 653,056 | 637,984 | -15,072 |
| USB bytes free | 291 | **87,454** | |

**One source, three runs, the same tokens.** The build runs natively (the gate) and in the
browser under Pyodide (the patcher, which must make the cleared file byte for byte):
- native: apopt.c compiled with the system's `cc` into a cached shared library, through ctypes;
- pyodide: `codec/apopt.wasm` (`scripts/build_apopt_wasm.py`: clang wasm32, no libc), through
  the browser's WebAssembly;
- node: the same apopt.wasm under node (`DNFW_APOPT=node`): web_bundle's rebuild from the zip
  alone uses it, so a bundle is refused unless the WebAssembly planner rebuilds the cleared file.

Integer arithmetic on fixed-width types only, so the two agree (`test/test_apopt.py`: native =
wasm on every case; the wasm is the committed C's build). Measured 2026-11-20 on v0.65-dev:
native, node, and the whole patcher build under Pyodide 0.27.7 in node
(`scripts/pyodide_rebuild.mjs`, 87 s; v0.24's took 3.4 min) all give sha256 355fa022....

**The instrument's own depacker agrees.** The gate's new step `depack`
(`scripts/emu_depack_check.py`) runs the bootstrap's aPLib routine (0x80000432, digikit's
emu.oracle, from stock's untouched section 2) on every compressed section the build changed:
it must give exactly our bytes (v0.65-dev: section 3 in 98 s, section 7 in 42 s, both
identical). Negative control: one flipped byte in a stream does not give its content back.
The preflight's existing check (`firmware.verify._limits`) still holds every stream to the
window and the match cap.

**What it does not change.** The token types and their bit layout are the ones every build since
v0.3 has used; only which matches are taken. Sections the build does not touch (2, 4, 5, 8)
are stock's bytes, as before. `aplibpack.pack` stays (the JS port's test pins its bytes).

## Four arrivals a position (2026-11-30)

**Why.** lists2col + usbfs on main left the image over the 2 MiB USB upgrade buffer. The v0.65
parse keeps one way to reach each byte (the cheapest) and its last offset, so the 2-bit reuse of
the last offset is only tried from that one path.

**What.** `apopt.c` now keeps up to `ARRIVALS` (4) ways to reach each position, the cheapest for
each distinct last offset (a full set drops its dearest). A literal and the last offset again
are tried from every arrival; a new offset from the chain from the cheapest one. `ARRIVALS 1`
gives v0.65's tokens exactly (checked on lists2col's C chunk and MAIN OS).

| lists2col 9b99d361's MAIN OS (3,822,904 B) | v0.65 | 4 arrivals | |
|---|---|---|---|
| section 3 stream | 1,391,449 | 1,374,983 | **-16,466** |
| (2 arrivals: 1,380,265; 8: 1,373,669) | | | |

**Cost.** Memory 3 x 4 x 4 B a position (about 233 MB for MAIN OS, was 110 MB); native about 21 s
for MAIN OS (was 9 s). The format, the limits and the depacker are unchanged: the gate's `depack`
step still runs the bootstrap's own routine on the section. `apopt.wasm` rebuilt from it (Homebrew
clang 23 + wasm-ld 22; `--check` compares bytes, so it holds only under that toolchain).

## A 2,048-deep chain (2026-12-10)

**Why.** The Multitone services (claude/sidecar2) left the image 214 bytes over the 2 MiB USB
upgrade buffer. The User: no feature dropped; find the bytes without changing behaviour.

**What.** `aplibopt.DEPTH` 1,024 -> 2,048: the chain offers each position more earlier matches. The
format, the cost model, the limits, `ARRIVALS` and `apopt.wasm` are unchanged (the depth is an
argument, so the wasm is not rebuilt).

| claude/sidecar2 bdf33921's MAIN OS (3,842,348 B) | depth 1,024 | 2,048 | 4,096 |
|---|---|---|---|
| section 3 stream | 1,393,841 | 1,392,428 | 1,391,639 |
| native time (this Mac, loaded) | 12.5 s | 17.5 s | 24.4 s |
| USB bytes free | -214 | **+1,200** | |

Checked: section 3's content is byte for byte the same; native and wasm (node) give the same
1,853,614 tokens on it; `test/test_apopt.py` and `test/test_aplib.py` pass; the gate's `depack`
step runs the bootstrap's own routine on the new stream.
