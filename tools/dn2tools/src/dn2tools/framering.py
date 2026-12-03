"""The frame record ring (csrc/stocklink skl_frring, docs/design/system/frame-ring.md): the frames the ColdFire pushed to the
DSP that carried a trigger mask (a note on, a note off, a filter envelope trig or off), kept in the unit's own RAM, read
with PEEK. A Claude session reads it to see what the DSP was told before a voice went wrong.

    from dn2tools.framering import read_ring, format_text
    ring = read_ring(channel, last=40)       # channel: anything with peek(address, length) -> bytes (TestChannel)
    print(format_text(ring))                 # or json.dumps(ring)

Independent of the other tools: only `peek` is needed. Layout (all big-endian, the ColdFire's own memory):

    ring   +0 magic 'FRR1'  +4 entry size  +8 entries  +12 total records since the load  +16 header bytes copied
           +20 where the slot-map copy starts in the frame  +24 its length; entries from +64
    entry  +0 sequence number (1-based; 0 while the entry is written)  +4 frame clock (1,500 a second)  +8 the frame
           counter the push sent  +12 pushes made (skl_pushes) when it was recorded  +16 the frame's bytes 0..219
           +236 the frame's bytes 2648..2683 (the slot map is the 16 words at 2650)
"""

from __future__ import annotations

import struct
from typing import Any, Protocol

FR_RAM = 0x476E5000                  # dnfw.waverider.pages.FR_RAM (test_framering holds the two equal)
MAGIC = 0x46525231
HEAD = 64
ENTRY = 272
FRAMES_PER_S = 1500
SLOTS = 16
# the frame's fields (dnfw.waverider.frame, ColdFire byte offsets, one big-endian word per slot/track)
NOTE, LEVEL, MACHINE, FILTER = 2, 116, 148, 180
MASKS = (("note_on", 34), ("note_off", 36), ("filter_trig", 38), ("filter_off", 40))
MAP_WORD0 = 2650                     # the slot map: the track of slot s at 2650 + 2 s


class Peekable(Protocol):
    def peek(self, address: int, length: int) -> bytes: ...


def _bits(mask: int) -> list[int]:
    return [s for s in range(SLOTS) if mask >> s & 1]


def decode_entry(raw: bytes, map_from: int = 2648, header_len: int = 220) -> dict[str, Any]:
    """one entry's bytes -> a dict (see read_ring); ValueError if it is too short"""
    if len(raw) < 16 + header_len:
        raise ValueError(f"a frame ring entry is {16 + header_len}+ bytes, got {len(raw)}")
    seq, frames, counter, pushes = struct.unpack_from(">4I", raw, 0)
    head = raw[16:16 + header_len]
    mp = raw[16 + header_len:]

    def word(buf: bytes, off: int) -> int:
        return struct.unpack_from(">H", buf, off)[0]

    masks = {name: word(head, off) for name, off in MASKS}
    slot_map = [word(mp, MAP_WORD0 - map_from + 2 * s) for s in range(SLOTS)] if len(mp) >= MAP_WORD0 - map_from + 32 else None
    return {
        "seq": seq, "frames": frames, "t_s": frames / FRAMES_PER_S, "counter": counter, "pushes": pushes,
        "masks": {k: f"{v:#06x}" for k, v in masks.items()},
        "slots": {k: _bits(v) for k, v in masks.items()},         # the DSP slots (voices) each mask names
        "slot_map": slot_map,                                       # the track of each slot
        "notes": [word(head, NOTE + 2 * t) for t in range(SLOTS)],  # per track: the trig note word (coarse << 8 | fine)
        "levels": [word(head, LEVEL + 2 * t) for t in range(SLOTS)],
        "machines": [word(head, MACHINE + 2 * t) for t in range(SLOTS)],
        "filters": [word(head, FILTER + 2 * t) for t in range(SLOTS)],
        "header_hex": head.hex(),
    }


def read_ring(channel: Peekable, last: int | None = None, base: int = FR_RAM, retries: int = 1) -> dict[str, Any]:
    """PEEK the ring and decode it. LAST: only the newest LAST records (None: every record the ring holds).
    -> {"present", "reason", "base", "entry_size", "entries", "total", "dropped" (records overwritten since the load),
    "newest_frames", "records" (oldest first), "skipped" (sequence numbers not read whole)}.
    An entry is trusted only by its sequence number: it must be the one its slot holds for the total, and unchanged
    when read again after its bytes (the unit writes the number last): a torn read is retried, then skipped."""
    out: dict[str, Any] = {"present": False, "reason": "", "base": base, "records": [], "skipped": []}
    head = channel.peek(base, HEAD)
    magic, esize, n, total, hlen, map_from, map_len = struct.unpack_from(">7I", head, 0)
    if magic != MAGIC:
        out["reason"] = (f"no ring at {base:#x} (magic {magic:#010x}): the build has no frame ring, or nothing has been "
                         "recorded since the load (the ring is made at the first record)")
        return out
    if esize != 16 + hlen + map_len or not 0 < n <= 4096:
        out["reason"] = f"an unknown layout: entry {esize} B, {n} entries, header {hlen} B, map {map_len} B"
        return out
    out.update(present=True, entry_size=esize, entries=n, total=total, dropped=max(0, total - n))
    first = max(1, total - n + 1)
    if last is not None:
        first = max(first, total - last + 1)
    for seq in range(first, total + 1):
        at = base + HEAD + ((seq - 1) % n) * esize
        for _ in range(retries + 1):
            raw = channel.peek(at, esize)
            again = struct.unpack(">I", channel.peek(at, 4))[0]
            if struct.unpack_from(">I", raw, 0)[0] == seq == again:
                out["records"].append(decode_entry(raw, map_from, hlen))
                break
        else:
            out["skipped"].append(seq)
    if out["records"]:
        out["newest_frames"] = out["records"][-1]["frames"]
    return out


def format_text(ring: dict[str, Any]) -> str:
    """a short report: one line a record, the newest last, times relative to the newest"""
    if not ring["present"]:
        return "frame ring: " + ring["reason"]
    recs = ring["records"]
    lines = [f"frame ring: {ring['total']} records since the load ({ring['entries']} kept, {ring['dropped']} overwritten), "
             f"showing {len(recs)}"]
    if ring["skipped"]:
        lines.append(f"  not read whole (overwritten while read): {ring['skipped']}")
    newest = recs[-1]["frames"] if recs else 0
    for r in recs:
        on = ",".join(f"s{s}>t{r['slot_map'][s]}" if r["slot_map"] else f"s{s}" for s in r["slots"]["note_on"]) or "-"
        parts = [f"{k.split('_', 1)[1] if k != 'note_on' else 'on'}={','.join(map(str, r['slots'][k]))}"
                 for k in ("note_off", "filter_trig", "filter_off") if r["slots"][k]]
        lines.append(f"  #{r['seq']:<6} {(r['frames'] - newest) / FRAMES_PER_S:+9.4f} s  frame {r['frames']}  counter "
                     f"{r['counter']:#06x}  push {r['pushes']}  on[{on}]" + ("  " + " ".join(parts) if parts else ""))
    return "\n".join(lines)
