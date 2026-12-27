# SPDX-License-Identifier: AGPL-3.0-or-later
"""The voice chain's map: stock's stages, their state in the engine, our lanes (docs/design/dsp-load/voice-chain.md).

A **lane** is one mono signal through the chain: a mono voice has one, a stereo voice two (L and R). A lane is described
by LANE_WORDS words (its stages' state addresses); lanes 0..15 are the voices' own (stock's state, stock's buffers), lanes
16..31 the right sides. Every address here was measured in the SHARC runner on stock 1.12 (each call's R4 / R8 / R12,
16 voices, 2026-12-24) and read in its disassembly (section 7, sha256 336e340a...).
"""

from __future__ import annotations

from typing import NamedTuple

VOICES, BLOCK = 16, 32
ENGINE = 0x241298                               # the chain's I9


class Stage(NamedTuple):
    """one of stock's stages: its function (R4 state, R8 and R12 the block, the length pushed), voice 0's state, the
    bytes from one voice's state to the next"""
    fn: int
    state: int
    stride: int


STAGES = {
    "BR": Stage(0xB8251B, 0x250020, 0x14),
    "OVER": Stage(0x1CDB56, 0x24FA20, 0x60),
    "DC": Stage(0xB80C39, 0x24F320, 0x70),
    "SRR": Stage(0xB8265B, 0x250160, 0x14),
    "BW": Stage(0xB81368, 0x2533E0, 0x20),
}
# the filter by the DSP's own type number (the word at FILTER_TYPES + 4 v; dnfw.waverider.frame.FILTER_TO_DSP)
FILTERS = {
    1: Stage(0xB82342, 0x2505A0, 0xCC),         # MULTI-MODE
    2: Stage(0xB81A16, 0x251260, 0x12C),        # EQUALIZER
    3: Stage(0xB80F2E, 0x252520, 0xEC),         # LOWPASS 4
    4: Stage(0xB806F5, 0x2535E0, 0x48),         # COMB -
    5: Stage(0xB81526, 0x253A60, 0xD4),         # LEGACY LP/HP: into LEG_SCRATCH, then the crossfade
    6: Stage(0xB806F5, 0x2535E0, 0x48),         # COMB + (COMB -'s function and state)
}
LEGACY = 5
MM_SCRATCH = (48, 49, 50)                       # MULTI-MODE writes its last sample's inner values there; nothing reads them
LEG_XF, LEG_XF_STRIDE = 0x255134, 0x38          # LEGACY's crossfade words, a voice (0: a, 2: a's step, 7: b, 9: b's step)
LEG_SCRATCH = 0x254AA0                          # the word that points at the filters' scratch block

BUFFERS = 0x254A60                              # 16 pointers: the voices' blocks (trackbuf.asm re-points them)
# the routing, a BYTE a voice: 0 before the filter, 1 after it
SRR_ROUTE, OVER_ROUTE, BW_ROUTE = 0x254AA4, 0x254AB4, 0x254AC4
FILTER_TYPES = 0x254AD4                         # a word a voice

GAIN_IN = 0x3FCADE01                            # x 1.585 (+4 dB) after bit reduction
OVER_UP, OVER_DOWN = 0x41800000, 0x3D800000     # x 16 before, x 1/16 after an overdrive that comes after the filter

# where we take over and give back
TAKE_SW, TAKE_BACK_SW = 0x1C9448, 0x1C944C      # after the machines: `I5 = DM(-24, I6); R10 = DM(-34, I6)`
TAKE_DISPLACED = ("I5 = DM(-24, I6);", "R10 = DM(-34, I6);")
GIVE_SW = 0x1C99B2                              # `I4 = I9`, before the amp: our inserts' and FILTER 2's hooks come after it

# a lane's words
LANE_WORDS = 21
BR, OVER, DC, SRR, BW, FILTER0, XF = 0, 1, 2, 3, 4, 4, 11     # FILTER0 + type (1..6): words 5..10
# where a stage of pairs.py finds the lane's settings (a right side's are the left's state; its history is in its own, above)
SETTINGS_AT: dict[str | int, int] = {"OVER": 12, "BW": 13, 1: 14, 2: 15, 3: 16, 5: 17, 4: 18, "SRR": 19, "BR": 20}
LANE_BYTES = 4 * LANE_WORDS


def lane(v: int) -> list[int]:
    """voice V's own lane: stock's state"""
    words = [s.state + s.stride * v for s in STAGES.values()]
    words += [FILTERS[t].state + FILTERS[t].stride * v for t in sorted(FILTERS)]
    words.append(LEG_XF + LEG_XF_STRIDE * v)
    return words + _settings_at(v)


def _settings_at(v: int) -> list[int]:
    """voice V's own states, in SETTINGS_AT's order"""
    out = []
    for key in SETTINGS_AT:
        st = STAGES[key] if isinstance(key, str) else FILTERS[key]
        out.append(st.state + st.stride * v)
    return out


def lane_table() -> bytes:
    """the 16 voices' own lanes, as the DSP loads them"""
    return b"".join(w.to_bytes(4, "little") for v in range(VOICES) for w in lane(v))


# -- the right sides (2026-12-24) ------------------------------------------------------------------------------------
# Which words of a stage's state its audio function keeps from one block to the next (HISTORY: the right side's own), and
# which the parameter code writes (SETTINGS, runs of (offset, words): the map only, a right side reads the left's). Traced in the
# runner (every write and read of all 16 voices' states by phase, plain, routed and random frames). The other words are
# written by the inits only, or are scratch.
Key = str | int                                 # a stage's name, or a filter's DSP type
HISTORY: dict[Key, tuple[int, ...]] = {
    "BR": (), "OVER": (0x14, 0x30), "DC": (0x60, 0x64), "SRR": (0x04, 0x08, 0x0C, 0x10), "BW": (0x18, 0x1C),
    1: (0x0C, 0x10), 2: (0x28, 0x2C), 3: (0x14, 0x24, 0x28, 0x2C, 0x30, 0x48, 0x64, 0x80, 0x9C, 0xB8, 0xD4),
    4: (0x00, 0x10, 0x34, 0x38, 0x44), 5: (0x24, 0x28),
}
SETTINGS: dict[Key, tuple[tuple[int, int], ...]] = {
    "BR": ((0x00, 2),), "OVER": ((0x00, 3),), "DC": (), "SRR": ((0x00, 1),), "BW": ((0x00, 6),),
    1: ((0x14, 41),), 2: ((0x04, 9), (0x30, 59)), 3: ((0x00, 5), (0x38, 3)), 4: ((0x08, 1), (0x28, 2), (0x3C, 1)),
    5: ((0x0C, 6), (0x2C, 38)),
}
COMB_RING_WORD, COMB_RING_BYTES = 0x40, 0x8000  # the comb's one pointer: its delay, a right side's own
COMB_CLEAR = ((0x00, 0), (0x38, 0), (0x44, 1))  # stock's clear (0xb805d8): from the start, the delay not filled yet
# 2026-12-25 (voice-chain.md section 25, the combs' cache clash): the voices' delays 0x8200 apart, not stock's 0x8000. The data cache
# (16 KiB, 2 lines a set, 64 B lines) turns every 8 KiB, so in stock's places the same place in any two delays is the same set, and a
# pair of combs near a delay of 2,048, 4,096 or 6,144 samples misses nearly every access. 0x200 more a voice is 8 sets on, and each
# kind of delay starts 2 sets from the others: voice v's left delay (stock's comb states point at them; wr_vc sets the 16 pointers
# every block) in set 8v + 6 (from 102), its right side's 8v + 2 (live.RINGS), FILTER 2's 8v and its right side's 8v + 4
# (filter2.design). Voices 0..14 stay inside stock's own 512 KB (from 0x804ad790), voice 15's is a place of ours (Right.left15).
# The comb reaches its delay only through the pointer: every word it computes is the same.
COMB_SPACING = 0x8200
LEFT_RING0, STOCK_RINGS, STOCK_RINGS_END = 0x804AD980, 0x804AD790, 0x8052D790   # (stock's boot: 0x804ad790 + 0x8000 v)
RIGHT_SHIFT = 0x80                              # the right sides' delays: set 2 of a voice's 8

# stock's amp and what follows it, a voice (engine words the chain's tail reads)
AMP = Stage(0xB80345, 0x2547A0, 0x2C)
AMP_BYTES = (0x254BA4, 0x254BB4)                # two byte tables: the amp's stack arguments
FADE_FLAG, FADE_ON, FADE_ON_STRIDE = 0x254B94, 0x2547B4, 0x2C     # a byte a voice; a word a voice: both set, it fades out
FADE_STEP = 0xBD042108                          # -1/31
VOL, PAN_R, RAMP_STRIDE = 0x254BF4, 0x254F74, 0x1C                # word 0 the start, word 2 the step a sample
TAIL_SW, TAIL_BACK_SW = 0x1C9B33, 0x1C9B37      # after the pan: `M0 = DM(-57, I6); M1 = DM(-56, I6)`
TAIL_DISPLACED = ("M0 = DM(-57, I6);", "M1 = DM(-56, I6);")
OUT_FRAME, OUT_WORD = -30, 3                    # DM(DM(-30, I6) + 3 words): 16 pairs of pointers, each voice's L and R blocks

# a right side's own block of memory: only the words it uses (HISTORY, and what right.START copies besides), the stages' packed into each
# other's gaps, so that all 16 are 4 KB. R_STATE: where a stage's state would start
R_EXTRA: dict[Key, tuple[int, ...]] = {"DC": (0x54, 0x58, 0x5C), 4: (COMB_RING_WORD,)}


def _packed() -> tuple[dict[Key, int], int]:
    """a place for each stage, the longest first, none of its words on another's"""
    used: set[int] = set()
    out: dict[Key, int] = {}
    words = {k: (*w, *R_EXTRA.get(k, ())) for k, w in HISTORY.items()}
    for key in sorted(words, key=lambda k: (-max(words[k], default=0), str(k))):
        at = 0
        while used & {at + w for w in words[key]}:
            at += 4
        used |= {at + w for w in words[key]}
        out[key] = at
    return out, max(used) + 4


R_STATE, _R_END = _packed()
R_TYPE = _R_END                                 # the filter type the right side ran last (0: the voice was mono)
R_SRR = R_TYPE + 4                              # the rate reduction's routing byte then
R_AMP = R_SRR + 4                               # the left's amp state before its amp ran
R_ARGS = R_AMP + AMP.stride                     # the amp's two arguments, the fade flag
R_BYTES = (R_ARGS + 12 + 0xF) & ~0xF
BASE = ("BR", "OVER", "DC", "SRR", "BW")


class Right(NamedTuple):
    """where the right sides live: the word of their mask (bit v: voice v is stereo), their lanes, memory, blocks, delays, the
    memory two lanes are worked on in and the one the voices are matched in. The mask, the memory and the last one start as zeros"""
    mask: int
    lanes: int
    memory: int
    blocks: int
    rings: int
    work: int                   # pairs.WORK_BYTES of L1
    match: int                  # match.MATCH_BYTES
    left15: int = 0             # voice 15's left delay (COMB_SPACING): 0, the combs' pointers left as stock's boot set them


def left_ring(at: Right, v: int) -> int:
    """voice V's left delay (COMB_SPACING)"""
    return LEFT_RING0 + COMB_SPACING * v if v < VOICES - 1 else at.left15


def right_ring(at: Right, v: int) -> int:
    """voice V's right side's delay"""
    return at.rings + COMB_SPACING * v


def left15_at(below: int) -> int:
    """the highest place for voice 15's left delay that ends at or below BELOW and starts in the set COMB_SPACING gives it"""
    r = (LEFT_RING0 + COMB_SPACING * (VOICES - 1)) & 0x1FFF
    return ((below - COMB_RING_BYTES - r) & ~0x1FFF) + r


assert LEFT_RING0 % 64 == 0 and STOCK_RINGS <= LEFT_RING0 and LEFT_RING0 + COMB_SPACING * (VOICES - 2) + COMB_RING_BYTES <= STOCK_RINGS_END


def right_table(at: Right) -> bytes:
    """the 16 right sides' lanes"""
    out = []
    for v in range(VOICES):
        m = at.memory + R_BYTES * v
        words = [m + R_STATE[s] for s in BASE] + [m + R_STATE[4 if t == 6 else t] for t in sorted(FILTERS)]
        words.append(LEG_XF + LEG_XF_STRIDE * v)     # LEGACY's crossfade is settings only: the left's own words
        out += words + _settings_at(v)
    return b"".join(w.to_bytes(4, "little") for w in out)
