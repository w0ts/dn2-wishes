# mod-fast (2026-11-29): dropped. The lesson

Emulator instruction counts plus a modelled cold-cache miss count CANNOT rank ColdFire optimisations. Only a DN2
profile A/B is the truth.

DN2 A/B (same project, back to back, 20 s each, Overbridge streaming in both; scratch/flash/dn2test-2026-11-29/prof/
ab_main.json vs ab_modfast.json; CPU saturated, idle 0-1.6 %):
- mx_eval 11.40 % -> 13.37 % (+1.97, worse): item 1, route tables in 4 bytes (DN2_ROUTE4). Emulator: +1,850
  instructions a frame, modelled DDR misses 486 -> 274. The miss saving did not show up.
- mods_fast 5.70 -> 6.06 (+0.36, worse): item 2, kernels in pairs. Emulator: +17 instructions.
- lfo_fast 7.33 -> 7.87 (no change made to it).

Likely causes (analysis, not measured):
- The route tables mostly stay in the cache. The model assumed 8 KB, cold every frame, and neither was measured.
  The 11-21 probe (scratch/unit-now/cpuwc/prof/v6701A.txt: 2.57 % for 320 lines) gives at most 0.008 % a line,
  not the 0.016 % used.
- Load-use / address-index stalls: a loaded byte used at once as an index, `movea.w %d6` right after the msac that
  loads %d6. The emulator counts none of them.

Also: item 3 (the half-rate catch-up as a double step) was bit-identical only with a guard that cost +150 instructions
in the worst case (LFOs of 375 Hz and up): dropped. Item 4 (inline mod_wb_cell) had been done since 11-21.
The JUNO failure of the gate's modulation step fails the same on main bb55d4af (not mod-fast's).
Before any more ColdFire cycle work: a cycle-true measure first (DN2 A/B, or timed microbenchmarks on the unit).
