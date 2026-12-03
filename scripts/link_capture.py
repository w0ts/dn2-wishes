"""Read-only: is the ColdFire -> SHARC SPI frame link alive? (2026-11-26, t9: track 9's DRUM buzz; docs/design/machines/drum.md
"A frame played twice"). The test channel's PEEK only: no arm, keys, switches or resets; safe while playing.

Ten samples about 0.2 s apart of:
  frames       0x4058f8d4, the audio frames since power-on (1,500 a second)
  skl_*        the link record skl_fill keeps (csrc/stocklink): pushes made, the frame count at the last one, the most
               frames between two pushes, the replies that carried no new DSP block count (now, in a row, the most);
               from the build's layout (LAYOUT_JSON: default this tree's src/dnfw/mods/waverider_code.json, which must
               be the installed build's)
  holdoff      0x40287c38, stock's push hold-off (1,500 frames from power-on, then 0; nonzero skips every push)
  linklen      0x42441958, the link's length (2,748 from the DSP's boot; 0 skips every push)
  reply_w2     0x800053ac, the DSP's block count in the reply as the ColdFire copied it (changes every frame while the
               SHARC replies)
  frame_head   0x80005e60, the frame the audio interrupt builds (word 0 the command; +34 the note-on bits)
  skl_fcount, skl_wd_*   2026-11-26 (link-wd): the frame counter the last push sent, and the push watchdog's record
               (csrc/stocklink 9.): skips in a row now, re-arms, resumes, the last re-arm's frame count, k and its two
               counts, and the DSPI / eDMA registers it found (SR, MCR, ES, ERRL, eDMA 29's CITER and CSR, TCR)
  smp_lk       2026-11-26 (link-wd): the DSP's own record (dnfw.perc.fresh), from its link packet on the TDM link (it
               comes with the SPI link dead): DROPS, DROP_MASK, SAME, SPI_PAGE, SPI_NEW, SPI_RUN, SPI_RUN_MAX, the last
               frame counter it saw, blocks with no new frame now and the most, STALE, FADES, FADE_MASK, IN_MASK (each
               held at 0xFFFF);
               smp_lk_at (the period of the last packet), smp_lk_n (packets)
Then a verdict: pushes going on (frames since the last push 1..2), or stopped since N frames (N / 1,500 s); the
watchdog's re-arms; the DSP's view (frames arriving or not, voices released).

    scratch/remoteui/venv/bin/python scripts/link_capture.py [LAYOUT_JSON] [--out FILE.json]
"""

from __future__ import annotations

import json
import pathlib
import struct
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools/dn2tools/src"))

from dn2tools.linkrec import FRAMES, HOLDOFF, LINKLEN, REPLY_W2, FRAME, SKL, LK_NAMES, u32  # shared with `dn2test snapshot`


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    if out in args:
        args.remove(out)
    lay_path = pathlib.Path(args[0]) if args else ROOT / "src/dnfw/mods/waverider_code.json"
    lay = json.loads(lay_path.read_text())["layout"]
    words = {"frames": FRAMES, "holdoff": HOLDOFF, "linklen": LINKLEN, "reply_w2": REPLY_W2}
    words.update({k: lay[k] for k in SKL if k in lay})
    missing = [k for k in SKL if k not in lay]
    from dn2tools.channel import TestChannel   # noqa: PLC0415
    from dn2tools.unit import MidoUnit         # noqa: PLC0415
    u = MidoUnit()
    ch = TestChannel(u)
    snaps = []
    try:
        for _ in range(10):
            s = {"t": time.time()}
            for name, a in words.items():
                try:
                    s[name] = u32(ch.peek(a, 4))
                except Exception as e:  # keep going: a refused address is itself a finding
                    s[name] = f"FAIL {e!r}"
            try:
                s["frame_head"] = ch.peek(FRAME, 48).hex()
            except Exception as e:
                s["frame_head"] = f"FAIL {e!r}"
            if "smp_lk" in lay:                  # (2026-11-26, link-wd: the DSP's record, u16 each)
                try:
                    raw = ch.peek(lay["smp_lk"], 2 * len(LK_NAMES))
                    s["dsp"] = dict(zip(LK_NAMES, struct.unpack(f">{len(LK_NAMES)}H", raw)))
                except Exception as e:
                    s["dsp"] = f"FAIL {e!r}"
            snaps.append(s)
            time.sleep(0.2)
    finally:
        u.close()
    path = pathlib.Path(out or time.strftime("link_%Y%m%d_%H%M%S.json"))
    path.write_text(json.dumps(snaps, indent=1))
    print("saved", path)
    for name in list(words) + ["frame_head"]:
        vals = [s[name] for s in snaps]
        last = vals[-1]
        print(f"{name:13s} {'MOVES' if len(set(map(str, vals))) > 1 else 'same '} "
              f"{hex(last) if isinstance(last, int) else last[:96]}")
    if isinstance(snaps[-1].get("dsp"), dict):
        print("dsp          ", " ".join(f"{k} {v}" for k, v in snaps[-1]["dsp"].items()))
    if missing:
        print("this build has no link record (", ", ".join(missing), "): DN2_STOCK_LINK_FAST off, or an older build")
    last = snaps[-1]
    if all(isinstance(last.get(k), int) for k in ("frames", "skl_push_at", "skl_pushes")):
        since = (last["frames"] - last["skl_push_at"]) & 0xFFFFFFFF
        moving = len({s["skl_pushes"] for s in snaps}) > 1
        print(f"pushes {last['skl_pushes']}, most frames between two {last.get('skl_push_gap')}; "
              f"replies with no new DSP count {last.get('skl_rx_same')} (most in a row {last.get('skl_rx_runmax')})")
        if moving:
            print(f"VERDICT link pushing (frames since the last push: {since})")
        else:
            print(f"VERDICT pushes STOPPED {since} frames ago ({since / 1500:.1f} s); holdoff {last['holdoff']}, "
                  f"linklen {last['linklen']} (both 0 / 2748 mean the SR test is what skips: DSPI SR bit 28 clear)")
    if isinstance(last.get("skl_wd_fires"), int):
        print(f"WATCHDOG re-arms {last['skl_wd_fires']} (resumes {last.get('skl_wd_resumes')}), skips in a row now "
              f"{last.get('skl_wd_run')}; the last at frame {last.get('skl_wd_at')}: k {last.get('skl_wd_k')} "
              f"(TCNT {last.get('skl_wd_kt')}, eDMA {last.get('skl_wd_kd')}), SR {last.get('skl_wd_sr')}, "
              f"ES {last.get('skl_wd_es')}, ERRL {last.get('skl_wd_err')}")
    d = last.get("dsp")
    if isinstance(d, dict) and isinstance(last.get("smp_lk_n"), int):
        moving = len({s.get("smp_lk_n") for s in snaps}) > 1
        print(f"DSP {'reporting' if moving else 'NOT reporting (no TDM link packet in 2 s)'}: blocks with no new "
              f"frame now {d['no_new_run']} (most {d['no_new_max']}), note-ons dropped "
              f"{d['drops']}, releases {d['fades']} (released slots {d['fade_mask']:#06x})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
