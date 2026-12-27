# SPDX-License-Identifier: AGPL-3.0-or-later
"""The voice chain in an ordinary build: its switch, its memory and its hooks (docs/design/dsp-load/voice-chain.md). On since
2026-12-25: the tree's generated DSP code has it, and the build takes it from there (dnfw.switches). DN2_CHAIN=0 when the DSP code is generated
makes a tree without it, byte for byte what it was.

  wr_vc  from wr_ping's end, in the place of stock's chain (0x1c944c): the voices in pairs, a stereo voice's two sides, up to stock's amp
  wr_vp  in the place of stock's pan (ramps.py)
  wr_vt  after the pan: the right sides' amp, ramps and pan

The addresses are used by name only (the sampler writes MASK and the right blocks, the chain and FILTER 2 read them): they may move."""

from __future__ import annotations

import json
import pathlib

from .. import switches
from . import design as D, driver, match as M, pairs as PR

# L2: the end of PERC's span (the lamp pool's block B), below the loader's: the code, then the right sides' histories and blocks
ROOM = 0x4400                                   # (on 0x100, as the lamps' places: lou.PLACE_ALIGN)
AT = 0x200E9000 - ROOM
CODE, CODE_ROOM = AT, 0x2A00
MEMORY = CODE + CODE_ROOM
BLOCKS = MEMORY + ((D.R_BYTES * D.VOICES + 0x3F) & ~0x3F)       # 128 B a voice
END = BLOCKS + 0x80 * D.VOICES
AFTER = 128 - 2 * driver.AFTER                  # zeros after the code's own NOPs: 128 B past its last branch, as before them
LANES, LANES_END = 0x200A7580, 0x200A8000       # L2, the end of PERC's scratch claim (dsp.MNM_SCRATCH_L2): the 16 left lanes, then the 16 right
# L1 block 2, between the SHARC runner harness's frame and MACHINEDRUM's delay lines (it ran there on the DN2: the load tests)
WORK = 0x301A80                                 # pairs.WORK_BYTES
MASK = WORK + PR.WORK_BYTES                     # bit v: voice v plays a stereo sample this block
MATCH = MASK + 0x20                             # match.MATCH_BYTES, zeros at power-on
L1_END = MATCH + ((M.MATCH_BYTES + 0x1F) & ~0x1F)
# DDR, the end of lou.DDR_POOL: the right combs' delays (D.COMB_SPACING apart, from set 2: D.RIGHT_SHIFT), below them voice 15's left delay
RINGS_END = 0x82000000
RINGS = RINGS_END - D.COMB_SPACING * D.VOICES + D.RIGHT_SHIFT
LEFT15 = D.left15_at(RINGS)
DDR_LOW = LEFT15 & ~0xFFF                       # the chain's lowest DDR byte: lou.DDR_POOL ends here (filter2.sides below it)
RING_BYTES = RINGS_END - DDR_LOW
assert RINGS % 0x2000 == D.RIGHT_SHIFT and RINGS + D.COMB_SPACING * (D.VOICES - 1) + D.COMB_RING_BYTES <= RINGS_END
assert LANES + 2 * D.VOICES * D.LANE_BYTES <= LANES_END and END <= AT + ROOM and L1_END <= 0x302000
TAIL_STOCK = bytes.fromhex("089c4710089cc810")  # the two instructions at design.TAIL_SW
PAN_STOCK = bytes.fromhex("041600005403")  # the one at ramps.PAN_SW, `I4 = MODIFY(I4, 0x354)`
JSON = pathlib.Path(__file__).with_name("live.json")


def chain_on() -> bool:
    return switches.on("DN2_CHAIN")


def right() -> D.Right:
    return D.Right(mask=MASK, lanes=LANES + D.VOICES * D.LANE_BYTES, memory=MEMORY, blocks=BLOCKS, rings=RINGS, work=WORK, match=MATCH,
                   left15=LEFT15)


def spec() -> dict:
    """where the assembled code's entries are, and the two JUMPs to them"""
    return json.loads(JSON.read_text(encoding="utf-8"))


def patches() -> list[tuple[int, bytes, bytes]]:
    """(sw, stock's bytes, ours): stock's instructions that become JUMPs to wr_vp and wr_vt"""
    at = spec()
    return [(at["pan_site"], PAN_STOCK, bytes.fromhex(at["pan_jump"])),
            (at["tail_site"], TAIL_STOCK, bytes.fromhex(at["tail_jump"]) + bytes.fromhex("0100"))]


def memory_bytes() -> bytes:
    """the right sides' memory at power-on: zeros but for the combs' delay pointers"""
    out = bytearray(D.R_BYTES * D.VOICES)
    for v in range(D.VOICES):
        at = D.R_BYTES * v + D.R_STATE[4] + D.COMB_RING_WORD
        out[at:at + 4] = D.right_ring(right(), v).to_bytes(4, "little")
    return bytes(out)


def l2_spans(code: bytes) -> list[tuple[str, int, bytes]]:
    """(what, DM address, bytes), its code first"""
    if len(code) + AFTER > CODE_ROOM:
        raise ValueError(f"the voice chain's code ({len(code)} bytes) does not fit its {CODE_ROOM}")
    return [("voicechain.asm (wr_vc, wr_vt: the voice chain), in L2", CODE, code + bytes(AFTER)),
            ("the voice chain's right sides: histories, in L2", MEMORY, memory_bytes()),
            ("the voice chain's right sides: blocks (zeros), in L2", BLOCKS, bytes(0x80 * D.VOICES))]


def lanes_bytes() -> bytes:
    """what the DSP loads at LANES (inside the span dsp._mnm_scratch makes)"""
    return D.lane_table() + D.right_table(right())


def ddr_spans() -> list[tuple[str, int, bytes]]:
    """(what, address, zeros): loaded at power-on, as stock's boot clears its own combs' delays"""
    return [("the voice chain's combs' delays: voice 15's left, the 16 right sides' (zeros)", DDR_LOW, bytes(RING_BYTES))] if chain_on() else []


def l1_spans() -> list[tuple[str, int, bytes]]:
    return [("the voice chain's work, mask and matching (zeros), in L1 block 2", WORK, bytes(L1_END - WORK))]
