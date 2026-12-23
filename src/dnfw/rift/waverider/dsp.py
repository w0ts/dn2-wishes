"""Shim (ours): DN2-Rift dnfw.waverider.dsp, the addresses RIFT genies are linked at."""
from .. import walk as _W

CONTACT_RB_DDR = _W.FX_RB                  # CONTACT's once-a-block words (a word a track; DN2-Rift keeps them in DDR)
MNM_SCRATCH_L2, MNM_SCRATCH_BYTES = 0, 1 << 32   # (fascia.program.Layout checks its walk's words against it; none used here)
JUNCTION_METAL_L1 = 0                      # JUNCTION's METAL words: in the hot area; dnfw.rift.genie sets it for the layout at hand
