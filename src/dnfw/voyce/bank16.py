"""(2.1.x stage 2, the User 2026-12-27: "16-bit, 5.2 MB") Voyce's sound as 16-bit words at 48 kHz, and the packed bank the
genie unpacks into them.

Voyce stores its sound as 4-bit ADPCM (8-bit mu-law for Classic) at 24 kHz in four parts (vc_codec.py, FORMAT.md); its
reference decodes them to 16-bit whole numbers y and doubles the rate with (-1, 9, 9, -1) / 16 (vs_data.expand) into
32-bit floats: x[2n] = y[n] / 32768, x[2n+1] = (-y[n-1] + 9 y[n] + 9 y[n+1] - y[n+2]) / 524288 (indices clamped to the
piece). Here the 48 kHz sound is 16-bit: x16[2n] = y[n] exactly, x16[2n+1] = limit16((v + 8) >> 4), v the same sum: the
odd half of the samples loses its 4 lowest bits. The model plays x16 / 32768 (exact in float32), and so does the genie
(vy_mix16: a 16-bit load, FLOAT, the grain's fade scaled by 2^-15).

`pack(order)`: the genie's constant area (the lamp's data part), little-endian words:

    0  'VYP1'   1 pieces N   2 table words TW   3 pointer words P   4 x16 bytes   5..15 the byte offsets below
    TABLES  TW words: vy_tables at BASE 0 (a pointer word holds its offset in the genie's DDR area)
    PTRS    P words: the indices of the pointer words, rising (the unpack adds the DDR area's place to each)
    STEP    256 words, MOVE 8 words (vc_codec)
    RECS    N x 16 words: kind (4 / 8), ns, dst (byte offset of the piece's region in the DDR area), src (byte offset of its
            codes here), i0 (4-bit: the first step) or the byte offset of its mu table (8-bit), a[0..7] (4-bit)
    then each piece's codes (4-bit: two a byte, the low half first; 8-bit: a byte a sample), each padded to a word, and
    each 8-bit piece's mu table (256 words)

A piece's region in the DDR area: 350 zero words (the 700-sample guard), ns words of two samples (x16[2n] the low half),
350 zero words. Its place is vc_ref.Tables' own (T.at, in samples, times 2 bytes), after the tables.
"""
from __future__ import annotations

import dataclasses
import struct

import numpy as np

from . import ref

GUARD = 700
MAGIC = 0x31505956                    # 'VYP1'
HDR_WORDS = 16
REC_WORDS = 16


def _limit16(v):
    return np.clip(v, -32768, 32767)


def expand16(y) -> np.ndarray:
    """int y at 24 kHz -> int16 at 48 kHz: y on the even samples, the rounded (-1, 9, 9, -1) / 16 point on the odd ones"""
    y = np.asarray(y, np.int64)
    n = len(y)
    g = lambda k: y[np.clip(np.arange(n) + k, 0, n - 1)]                       # noqa: E731
    out = np.empty(2 * n, np.int64)
    out[0::2] = y
    out[1::2] = _limit16((-g(-1) + 9 * y + 9 * g(1) - g(2) + 8) >> 4)
    return out.astype(np.int16)


def x16_of(y) -> np.ndarray:
    """a piece's 48 kHz sound with its guards, int16"""
    z = np.zeros(GUARD, np.int16)
    return np.concatenate([z, expand16(y), z])


@dataclasses.dataclass(frozen=True)
class Raw:
    """one piece as its part stores it"""
    id: str
    bits: int
    ns: int
    i0: int
    g8: int
    a: tuple
    codes: bytes                      # 4-bit: (ns + 1) // 2 bytes; 8-bit: ns bytes


def raw_pieces(folder=None) -> dict:
    """{id: Raw} read from the parts (vc_bank.load's parse, the codes kept)"""
    ref.setup()
    import vc_bank as VB
    folder = ref.bank() if folder is None else folder
    out = {}
    for p in sorted(folder.glob("part*.vsb")):
        d = p.read_bytes()
        _mg, _pn, n, _ln, _crc, _ver, _, _ = VB.HEAD.unpack_from(d)
        for j in range(n):
            h = VB.PIECE.unpack_from(d, VB.HEAD.size + VB.PIECE.size * j)
            pid = h[0].rstrip(b"\0").decode()
            _kind, bits, i0, nm, ns, _v0, _lead, _un, at, g8 = h[1:11]
            a = tuple(int(x) for x in h[22:30])
            q = at + 3 * nm + (3 * nm & 1)
            codes = d[q:q + ((ns + 1) // 2 if bits == 4 else ns)]
            out[pid] = Raw(pid, bits, ns, i0, g8, a, codes)
    return out


def sixteen(bank: dict) -> dict:
    """Voyce's loaded bank (vc_bank.load) with every piece's x the 16-bit sound / 32768: a new dict of new pieces (one
    copy a piece, so the pieces the manifest shares stay shared); Voyce's own pieces are left as they were"""
    import copy
    new, out = {}, {}
    for name, k in bank.items():
        if id(k) not in new:
            c = copy.copy(k)
            c.x = (x16_of(k.y).astype(np.float32) * np.float32(1 / 32768)).astype(np.float32)
            new[id(k)] = c
        out[name] = new[id(k)]
    return out


def loaded16(folder=None) -> dict:
    ref.setup()
    import vc_bank as VB
    return sixteen(VB.load(ref.bank() if folder is None else folder))


def tables16(at: int, bank16: dict):
    """vy_tables at BASE AT for the 16-bit bank: its words (pointers into the sound 2 bytes a sample) and x16"""
    import vy_tables as VT
    VT.BASE = at
    return VT.tables(ref.bank(), loaded=bank16)


def pointer_words(bank16: dict) -> tuple[np.ndarray, list[int]]:
    """the tables at BASE 0 and the indices of the words that hold an address (the words a move of BASE changes)"""
    t0 = tables16(0, bank16).words
    t1 = tables16(0x1000000, bank16).words
    d = (t1.astype(np.int64) - t0.astype(np.int64)) & 0xFFFFFFFF
    idx = [int(i) for i in np.nonzero(d)[0]]
    assert all(int(d[i]) == 0x1000000 for i in idx), "a table word moved by another amount than BASE"
    return t0, idx


def _w(b: bytes) -> bytes:
    return b + bytes(-len(b) % 4)


def pack(bank16: dict, raws: dict) -> tuple[bytes, dict]:
    """the constant area and its facts (sizes, offsets)"""
    ref.setup()
    import vc_codec as VC
    T = tables16(0, bank16)
    words, ptrs = pointer_words(bank16)
    tw = len(words)
    xbytes = 2 * len(T.x)
    order = sorted(T.T.at.items(), key=lambda kv: kv[1])             # (id(piece), its place in samples)
    piece_of = {id(k): k for k in {id(k): k for k in bank16.values()}.values()}
    name_of = {}
    for name, k in bank16.items():
        name_of.setdefault(id(k), name)
    off_tables = 4 * HDR_WORDS
    off_ptrs = off_tables + 4 * tw
    off_step = off_ptrs + 4 * len(ptrs)
    off_move = off_step + 4 * 256
    off_recs = off_move + 4 * 8
    at = off_recs + 4 * REC_WORDS * len(order)
    recs, blobs = [], []
    for pid, place in order:
        k = piece_of[pid]
        r = raws[k.id]
        assert r.ns == len(k.y), (r.id, r.ns, len(k.y))
        src = at
        blobs.append(_w(r.codes))
        at += len(blobs[-1])
        if r.bits == 4:
            fifth = r.i0
        else:
            mu = VC.mu_table(r.g8).astype(np.int64)
            fifth = at
            blobs.append(struct.pack("<256i", *[int(v) for v in mu]))
            at += 1024
        dst = 4 * tw + 2 * place
        assert dst % 4 == 0
        a = r.a if r.bits == 4 else (0,) * 8
        recs.append(struct.pack("<16i", r.bits, r.ns, dst, src, fifth, *a, 0, 0, 0))
    head = struct.pack("<16I", MAGIC, len(order), tw, len(ptrs), xbytes, off_tables, off_ptrs, off_step, off_move,
                       off_recs, 0, 0, 0, 0, 0, 0)
    body = (head + words.astype("<u4").tobytes() + struct.pack(f"<{len(ptrs)}I", *ptrs)
            + struct.pack("<256i", *[int(v) for v in VC.STEP]) + struct.pack("<8i", *[int(v) for v in VC.MOVE])
            + b"".join(recs) + b"".join(blobs))
    assert len(body) == at
    facts = dict(bytes=len(body), pieces=len(order), table_words=tw, pointer_words=len(ptrs), x16_bytes=xbytes,
                 ddr_bytes=4 * tw + xbytes, codes_bytes=sum(len(b) for b in blobs))
    return body, facts


def ddr_image(at: int, bank16: dict) -> bytes:
    """what the unpacked DDR area holds at place AT: the tables there, then x16"""
    T = tables16(at, bank16)
    return T.words.astype("<u4").tobytes() + T.x16.astype("<i2").tobytes()
