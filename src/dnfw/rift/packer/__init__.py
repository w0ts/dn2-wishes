# SPDX-License-Identifier: AGPL-3.0-or-later
"""RIFT's generated SHARC text rewritten for the same bits in fewer instructions (ours). RIFT's generators write one operation
an instruction and keep every value in a memory word between two expressions; here the finished text of a unit is read back
(text), its values are followed through registers and words (flow, passes), and it is written again with several operations an
instruction (sched). `execute` runs a unit's text as the core would: the proof holds the new text to DN2-Rift's model."""
