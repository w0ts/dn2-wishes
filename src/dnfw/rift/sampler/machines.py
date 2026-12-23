"""Shim (ours, not vendored): DN2-Rift's `dnfw.sampler.machines` as RIFT's FX machines (CONTACT, CHORUS) use it: where
the input and the tracks' blocks are. Our sampler's own addresses, written out (test/test_rift_fx_genie.py holds them
equal): stock fills both buffers every block; no RIFT machine is needed for them and nothing of ours is added."""

IN_BUF = 0x268538                          # the engine's input block: L 32 floats, R at + 0x80
TRK_BUF = 0x259F68                         # track k's block (after its filter, amp and pan, the block before): L at
TRK_STRIDE = 0x100                         # + 0x100 k, R at + 0x80
