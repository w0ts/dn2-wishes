"""The USB black box and stock 1.12's USB words, decoded (USBBOX 39, csrc/livectl/usbbox.c; docs/research/coldfire/usb-stall.md).

Shared by scripts/usb_snapshot.py, scripts/emu_usb_stall.py and `dn2test snapshot`. Pure decoders: no MIDI import.
"""

from __future__ import annotations

import struct

USBBOX = 39
FPS = 1500.0                                   # audio frames a second (the box's ages are in frames)
WAITS = ("wait_writer_mutex", "wait_storage_mutex", "wait_dtd_event", "wait_rpc_event", "wait_sx_sem", "wait_block_event")
REGIONS = {                                    # stock 1.12 (docs/research/coldfire/usb-stall.md "The words")
    "usb_tx": (0x4058F200, 0x40),              # f214 watchdog id, f220 state, f224 queued, f228 woff, f234 RX posted
    "pool": (0x4058F350, 0x18),                # f350 dTD event, f358 its mutex, f364 free list head
    "writer_mutex": (0x4664BDE4, 12),
    "rpc_event": (0x445FB6B0, 8),
    "sx": (0x4664C37C, 8),                     # message semaphore: count, waiter
    "sx_bitmap": (0x4664C384, 128),
    "blk_event": (0x4664C804, 8),
    "parser": (0x445090AC, 20),
    "midi_wait": (0x445F03B8, 8),
}


def be32(b: bytes, o: int) -> int:
    return struct.unpack(">I", b[o:o + 4])[0]


def be16(b: bytes, o: int) -> int:
    return struct.unpack(">H", b[o:o + 2])[0]


def secs(frames: int) -> float | None:
    return None if frames == 0xFFFFFFFF else round(frames / FPS, 2)


def summary(d: bytes) -> dict:
    """USBBOX sub 0 (156 bytes, docs/research/coldfire/usb-stall.md "USBBOX")"""
    out = {"magic": d[0:4].decode(errors="replace"), "frames": be32(d, 4), "usb_state": d[8], "rx_posted": d[9],
           "dtd_free": d[10], "dtd_free_min": d[11], "queued": be16(d, 12), "queued_max": be16(d, 14),
           "woff": be16(d, 16), "sx_blocks": be16(d, 18), "sx_blocks_max": be16(d, 20), "sx_sem": be16(d, 22),
           "sx_sem_min": be16(d, 24), "parser_status": hex(d[26]), "midi_idle": bool(d[27] & 1),
           "in_our_send": bool(d[27] & 2), "midi_busy_s": secs(be32(d, 28)), "rx": be32(d, 32), "rx_ours": be32(d, 36),
           "rx_rpc": be32(d, 40), "replies": be32(d, 44), "reply_skips": be32(d, 48), "pushes": be32(d, 52),
           "push_waits": be32(d, 56), "watchdog_trips": be16(d, 60), "configs": be16(d, 62),
           "lone_f7": be32(d, 64), "cut_sysex": be32(d, 68), "blocks_freed": be32(d, 72), "full_drops": be32(d, 76)}
    for k, name in enumerate(WAITS):
        who, age = be32(d, 80 + 8 * k), be32(d, 84 + 8 * k)
        out[name] = {"who": hex(who), "s": secs(age)} if who else None
    out["our_send_s"] = secs(be32(d, 128))
    out["last_in"] = {"cmd": d[132], "kind": ("ours", "rpc", "other")[min(d[133] >> 4, 2)], "src": d[133] & 15,
                      "len": be16(d, 134), "s": secs(be32(d, 136))}
    out["last_reply"] = {"cmd": d[140], "len": be16(d, 142), "s": secs(be32(d, 144))}
    out["ui_samples"], out["ui_sample_s"] = be32(d, 148), secs(be32(d, 152))
    return out


def history(d: bytes) -> list[dict]:
    """USBBOX sub 1: u32 count, then 16 x (u32 age, u32 len << 16 | kind << 12 | source << 8 | cmd), oldest first"""
    out = []
    for k in range(16):
        age, w = be32(d, 4 + 8 * k), be32(d, 8 + 8 * k)
        if age != 0xFFFFFFFF:
            out.append({"s": secs(age), "len": w >> 16, "kind": ("ours", "rpc", "other")[min(w >> 12 & 15, 2)],
                        "src": w >> 8 & 15, "cmd": w & 0xFF})
    return out


def peeks(ch) -> dict:
    raw = {k: ch.peek(a, n) for k, (a, n) in REGIONS.items()}
    tx = raw["usb_tx"]
    return {"wdog_id": hex(be32(tx, 0x14)), "usb_state": be32(tx, 0x20), "queued": be32(tx, 0x24),
            "woff": be32(tx, 0x28), "rx_posted": be32(tx, 0x34), "dtd_event": raw["pool"][0:8].hex(),
            "dtd_free_head": hex(be32(raw["pool"], 0x14)), "writer_mutex": raw["writer_mutex"].hex(),
            "rpc_event": raw["rpc_event"].hex(), "sx_sem": raw["sx"].hex(),
            "sx_blocks": sum(bin(be32(raw["sx_bitmap"], 4 * k)).count("1") for k in range(32)),
            "blk_event": raw["blk_event"].hex(), "parser": raw["parser"].hex(), "midi_wait": raw["midi_wait"].hex()}
