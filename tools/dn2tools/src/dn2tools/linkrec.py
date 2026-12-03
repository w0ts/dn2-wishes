"""The ColdFire -> DSP link record, read by PEEK (shared by scripts/link_capture.py and `dn2test snapshot`).

The words and what they mean: scripts/link_capture.py's docstring (2026-11-26, t9). Read only: PEEK.

    sample(ch, layout)        -> one reading: every word (an int, or "FAIL ..."), the frame head, the DSP's record
    capture(ch, layout, n, s) -> n readings s seconds apart (the unit's own clock: virtual on the simulator)
    verdict(samples)          -> dict: pushes moving / stopped, the watchdog, the DSP's view, plain-text lines
"""

from __future__ import annotations

import struct

FRAMES, HOLDOFF, LINKLEN, REPLY_W2, FRAME = 0x4058F8D4, 0x40287C38, 0x42441958, 0x800053AC, 0x80005E60
SKL = ("skl_pushes", "skl_push_at", "skl_push_gap", "skl_rx_last", "skl_rx_same", "skl_rx_run", "skl_rx_runmax",
       # 2026-11-26 (link-wd): the frame counter and the push watchdog (csrc/stocklink 9.)
       "skl_fcount", "skl_wd_run", "skl_wd_fires", "skl_wd_resumes", "skl_wd_at", "skl_wd_k", "skl_wd_kt", "skl_wd_kd",
       "skl_wd_sr", "skl_wd_mcr", "skl_wd_es", "skl_wd_err", "skl_wd_citer", "skl_wd_csr", "skl_wd_tcnt",
       "smp_lk_at", "smp_lk_n")
LK_NAMES = ("drops", "drop_mask", "same", "spi_page", "spi_new", "spi_run", "spi_run_max", "last_cnt", "no_new_run",
            "no_new_max", "stale", "fades", "fade_mask", "in_mask")    # smp_lk[] (dnfw.sampler.machines LK_*)
FPS = 1500.0


def u32(b: bytes) -> int:
    return struct.unpack(">I", b[:4])[0]


def words_of(layout: dict) -> dict[str, int]:
    """the addresses to read: the fixed ones, plus the build's own link record names found in LAYOUT"""
    w = {"frames": FRAMES, "holdoff": HOLDOFF, "linklen": LINKLEN, "reply_w2": REPLY_W2}
    w.update({k: layout[k] for k in SKL if k in layout})
    return w


def missing(layout: dict) -> list[str]:
    return [k for k in SKL if k not in layout]


def sample(ch, layout: dict) -> dict:
    s: dict = {"t": ch.unit.clock()}
    for name, a in words_of(layout).items():
        try:
            s[name] = u32(ch.peek(a, 4))
        except Exception as e:  # a refused address is itself a finding; recorded, not hidden
            s[name] = f"FAIL {e!r}"
    try:
        s["frame_head"] = ch.peek(FRAME, 48).hex()
    except Exception as e:
        s["frame_head"] = f"FAIL {e!r}"
    if "smp_lk" in layout:
        try:
            raw = ch.peek(layout["smp_lk"], 2 * len(LK_NAMES))
            s["dsp"] = dict(zip(LK_NAMES, struct.unpack(f">{len(LK_NAMES)}H", raw)))
        except Exception as e:
            s["dsp"] = f"FAIL {e!r}"
    return s


def capture(ch, layout: dict, n: int = 5, gap_s: float = 0.2) -> list[dict]:
    out = []
    for k in range(n):
        out.append(sample(ch, layout))
        if k + 1 < n:
            ch.unit.wait(gap_s)
    return out


def _moves(samples: list[dict], key: str) -> bool | None:
    vals = [s.get(key) for s in samples]
    if not all(isinstance(v, int) for v in vals):
        return None
    return len(set(vals)) > 1


def verdict(samples: list[dict]) -> dict:
    """what the readings say; None where the build has no such word"""
    last = samples[-1]
    out: dict = {"frames_moving": _moves(samples, "frames"), "pushes_moving": _moves(samples, "skl_pushes"),
                 "dsp_reporting": _moves(samples, "smp_lk_n")}
    if all(isinstance(last.get(k), int) for k in ("frames", "skl_push_at")):
        out["frames_since_push"] = (last["frames"] - last["skl_push_at"]) & 0xFFFFFFFF
    for k in ("skl_pushes", "skl_push_gap", "skl_rx_same", "skl_rx_runmax", "skl_wd_fires", "skl_wd_resumes",
              "skl_wd_run", "holdoff", "linklen"):
        if isinstance(last.get(k), int):
            out[k] = last[k]
    d = last.get("dsp")
    if isinstance(d, dict):
        out["dsp"] = d
    return out
