"""Multitone stage 1's install box (csrc/multitone/s1ipbox.c, 1.0.1; the User, 2026-12-05: "this EXISTS IN WISHES. im
asking you to back port it to multitone") on stock 1.12's UI, in the ColdFire emulator: the gate's stage-1 step
`rx-box`. Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1 DNFW_EMU_FLAGS='{"weakptr": false}')
    python scripts/emu_multitone_ipbox.py STAGE1.syx STOCK_1.12.syx --png-dir DIR [--json OUT]

The machine is emu_wsguard.py's ui_machine: the stock 1.12 UI snapshot (ui1200M) with every MAIN OS edit of the build
(the UI loop's redraw test -> mt1_poll, its draw of the screen -> mt1_screen, ...) and its chunks (the kernel, the
debug chunk) where the loader puts them, the +Drive played by Python at stock's block driver; mt1_state as mt1_late
leaves a boot with no pick (the receiver not held). The UI loop runs; FRAMES follows stock's panel tick. Each 7D 03
message is handed to the kernel's mt1_rx_any (the SysEx router hook's C entry: the debug chunk's rx, which runs the
kernel's mt_rx with the box's phases around it) as a call; the replies are read at stock's sender (stubbed to return:
no USB host here).

  1  before: no box; the frame kept as the reference
  2  stock 1.12's container installed into slot SLOT in format v2 (BEGIN2, every sector a WRITE, the UI running
     between batches): after BEGIN2 phase 1; mid-write (about a third, then two thirds) the box on the glass, Wishes'
     one-line box (x 2..125, canvas y 22..38) holding INSTALLING SLOT n  p%, p the receiver's next offset over its
     length (ipbox.h ip_active), and the glass changed as p moved; the screen marked dirty once a change (ip_dirty),
     never on the passes between (a pass with the line unchanged marks nothing)
  3  a window of stage 1's up (mt112_asked 1): the box gone; down again: back
  4  10 s with no message (IP_QUIET): still shown at 9 s, gone by 11 s (the screen exactly the reference); the next WRITE
     takes it again (nothing latched)
  5  CHECKING: the phase END's read-back holds (s1ip_rx's ip_set(2), called as END calls it, the UI run: the box with
     CHECKING SLOT n); then END itself: phase 2 at every +Drive read of its read-back, status 0, the CRC the payload's,
     INSTALLED SLOT n (phase 3) shown, still at 1.5 s, gone by 2.5 s (IP_SHOW), the screen exactly the reference
  6  a refused install (a synthetic 1 MiB image: END's checks refuse it, status 1): INSTALL FAILED shown, gone by 2.5 s
  7  no fault, every 7D 03 message one reply
Exit 0 and "IPBOX OK" when every fact holds; the PNGs in --png-dir (ipbox-*.png).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import types
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

MT_HEAD = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x03])
WRITE, END, BEGIN2 = 3, 4, 8
RX_BLOCKS = 400_000_000                            # a message's block limit (END reads the install back: the count a
                                                  # sector depends on where the CRC loop lies, emu_s1_dma_secs.py)
SYSEX_SEND = 0x401236D2                           # stock's SysEx sender: the receiver's replies (MT_SEND)
BLK_READ = 0x4012C87A                             # stock's +Drive block read (emu_wsguard.py stubs it)
FRAMES = 0x4058F8D4
TICKS_S = 121                                     # stock's panel ticks a second
WHY_NO_PICK = 6
SLOT, BAD_SLOT = 3, 9
BOX = (2, 125, 22, 38)
GLASS_MAX = TICKS_S // 2                          # a line changed: on the glass within half a second                            # ipbox.h BOX_X0, BOX_X1, BOX_Y0, BOX_Y1 (the canvas: y up)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(("  ok    " if ok else "  FAIL  ") + what + (f"  ({detail})" if detail else ""), flush=True)


def box_on_glass(frame: bytes) -> tuple[bool, int]:
    """-> (Wishes' one-line box is on the glass: its four edges lit, the ring just inside them dark; the lit pixels
    inside it, its text). The glass's row 0 is the canvas's y 63"""
    from emu import panel as P
    px = P.lit(frame)
    x0, x1, cy0, cy1 = BOX
    r0, r1 = 63 - cy1, 63 - cy0
    edges = all((x, r0) in px and (x, r1) in px for x in range(x0, x1 + 1)) \
        and all((x0, r) in px and (x1, r) in px for r in range(r0, r1 + 1))
    ring = [(x, r0 + 1) for x in range(x0 + 1, x1)] + [(x, r1 - 1) for x in range(x0 + 1, x1)] \
        + [(x0 + 1, r) for r in range(r0 + 1, r1)] + [(x1 - 1, r) for r in range(r0 + 1, r1)]
    inside = sum(1 for (x, r) in px if x0 + 1 < x < x1 - 1 and r0 + 1 < r < r1 - 1)
    return edges and not any(q in px for q in ring), inside


def glyph_widths() -> list[int]:
    """csrc/livectl/glyphw.h GLYPH_W: each character's width (0x21..0x7e) in stock's grid label font"""
    import re
    body = (HERE.parent / "csrc/livectl/glyphw.h").read_text().split("{", 1)[1].split("}", 1)[0]
    w = [int(x) for x in re.findall(r"\b\d+\b", re.sub(r"/\*.*?\*/", "", body, flags=re.S))]
    if len(w) != 94:
        raise SystemExit(f"glyphw.h: {len(w)} widths, not 94")
    return w


def text_span(line: str, gw: list[int]) -> tuple[int, int]:
    """-> the first and last pixel columns LINE takes when s1ipbox.c centres it (its text_width: each character's
    width + 1, a space 2, less 1)"""
    w = sum(gw[ord(c) - 0x21] + 1 if 0x21 <= ord(c) <= 0x7E else 2 for c in line) - 1
    x = (128 - w) // 2
    return x, x + w - 1


def inside_span(frame: bytes) -> tuple[int, int] | None:
    """-> the first and last lit columns inside the box (its text), None when none"""
    from emu import panel as P
    x0, x1, cy0, cy1 = BOX
    r0, r1 = 63 - cy1, 63 - cy0
    xs = [x for (x, r) in P.lit(frame) if x0 + 1 < x < x1 - 1 and r0 + 1 < r < r1 - 1]
    return (min(xs), max(xs)) if xs else None


def diff(a: bytes, b: bytes) -> int:
    from emu import panel as P
    return len(P.lit(a) ^ P.lit(b))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("stock", type=pathlib.Path)
    ap.add_argument("--png-dir", type=pathlib.Path, default=pathlib.Path("out/ipbox"))
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    try:
        out = run(a)
    except Exception as e:                        # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
        out = {}
    good = bool(FACTS) and all(FACTS.values())
    if a.json:
        a.json.write_text(json.dumps({"facts": FACTS, **out}, indent=1, default=str))
    print("IPBOX OK" if good else "IPBOX FAILED")
    return 0 if good else 1


def run(a) -> dict:
    import emu_wsguard as W
    import mt_cli
    import mt_slot
    from dnfw.mods import multitone as M
    from emu_multitone_rx import mt_decode, mt_request
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K

    sym, dsym = M.SPEC["symbols"], M.SPEC["dbg"]["symbols"]
    b = types.SimpleNamespace(stock3=W.load(W.read_image(a.stock)).container.find(3).unpack(),
                              sec3=W.load(W.read_image(a.build)).container.find(3).unpack(), sym=sym, member=None)
    want = bytes.fromhex("4eb9") + struct.pack(">I", sym["mt1_screen"])
    at = M.SCREEN_SITE - 0x40000400
    fact("the build's UI-loop draw edit: jsr mt1_screen", b.sec3[at:at + 6] == want, b.sec3[at:at + 6].hex())
    m, panel, disk, io = W.ui_machine(b, a.png_dir)
    m.write(sym["mt1_state"], struct.pack(">I", WHY_NO_PICK))
    m.write(SYSEX_SEND, bytes.fromhex("70004e75"))          # moveq #0,%d0 ; rts (the replies read below)
    m.flush()
    replies: list[bytes] = []
    phases_at_read: list[int] = []
    reading = [False]

    def at_send(uc, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        buf, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
        replies.append(bytes(uc.mem_read(buf, n)) if 0 < n < 8192 else b"")

    def at_read(uc, address, size, user):
        if reading[0]:
            phases_at_read.append(struct.unpack(">I", bytes(uc.mem_read(dsym["ip_phase"], 4)))[0])
    m.uc.hook_add(UC_HOOK_CODE, at_send, begin=SYSEX_SEND, end=SYSEX_SEND)
    m.uc.hook_add(UC_HOOK_CODE, at_read, begin=BLK_READ, end=BLK_READ)
    polls = [0]
    draws: list[tuple[str, int]] = []                        # each box drawn: (its line, the frames captured before)

    def at_draw(uc, address, size, user):
        if struct.unpack(">I", bytes(uc.mem_read(dsym["ip_key"], 4)))[0]:
            line = bytes(uc.mem_read(dsym["ip_text"], 24)).split(b"\0")[0].decode("ascii", "replace")
            draws.append((line, len(panel.capture.frames)))
    m.uc.hook_add(UC_HOOK_CODE, at_draw, begin=dsym["s1ip_screen"], end=dsym["s1ip_screen"])
    m.uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: polls.__setitem__(0, polls[0] + 1),
                  begin=sym["mt1_poll"], end=sym["mt1_poll"])
    buf = 0x47A00000                                         # the staged guest's window: unused at the UI
    seq = [0x200]
    bad: list[str] = []

    def d(name: str) -> int:
        return m.long(dsym[name])

    def text() -> str:
        return bytes(m.read(dsym["ip_text"], 24)).split(b"\0")[0].decode("ascii", "replace")

    def mt(cmd: int, args: bytes = b"") -> dict:
        seq[0] += 1
        msg = mt_request(seq[0], cmd, args)
        m.write(buf, msg)
        m.flush()
        n0 = len(replies)
        took = W.guest(m, sym["mt1_rx_any"], buf, len(msg), 2, limit=RX_BLOCKS) & 0xFF
        got = [mt_decode(r) for r in replies[n0:]]
        r = got[0] if len(got) == 1 and got[0] else {}
        if not took or len(got) != 1 or r.get("seq") != seq[0] or r.get("cmd") != cmd | 0x80:
            bad.append(f"cmd {cmd}: took {took}, {len(got)} replies")
        return r

    def frame() -> bytes:
        return bytes(panel.capture.frames[-1]) if panel.capture.frames else b""

    def ticks(n: int) -> bytes:
        panel.run_ticks(n)
        return frame()

    out: dict = {"shots": [], "waits": {}}
    gw = glyph_widths()

    def on_glass(line: str, f: bytes) -> bool:
        """the box drawn last held LINE (s1ip_screen's ip_text, read as it drew), a frame went to the glass after that
        draw, and F (the last one) shows the box with its text's first and last columns where s1ipbox.c centres it"""
        return bool(draws) and draws[-1][0] == line and len(panel.capture.frames) > draws[-1][1] \
            and box_on_glass(f)[0] and inside_span(f) == text_span(line, gw)

    def glass(line: str, tag: str) -> tuple[bytes, bool]:
        """the UI run (2 ticks at a time, at most GLASS_MAX) until LINE is on the glass (on_glass) -> (the frame, shown);
        the ticks it took in out["waits"]"""
        t, f = 0, frame()
        while not on_glass(line, f) and t < GLASS_MAX:
            f = ticks(2)
            t += 2
        out["waits"][tag] = t
        return f, on_glass(line, f)

    def shot(name: str) -> bytes:
        out["shots"].append(panel.screen(f"ipbox-{name}"))
        return frame()

    panel.settle(20_000_000)
    panel.tick_clock(FRAMES)
    ref = ticks(TICKS_S)
    shot("0-before")
    on, _ = box_on_glass(ref)
    fact("1 before an install: no box on the glass, the box's line empty", ref and not on and d("ip_key") == 0,
         f"{len(panel.capture.frames)} frames")

    # 2 the install, the UI running between batches
    s2 = mt_slot.slot_v2(mt_cli.container(a.stock))
    pay = s2.payload
    n = -(-len(pay) // 512)
    r = mt(BEGIN2, s2.begin2_args(SLOT, b"STOCK 1.12", note=b"ipbox"))
    fact(f"2 BEGIN2 slot {SLOT}: status 0, phase 1 (installing), started once",
         r.get("status") == 0 and d("ip_phase") == 1 and d("ip_starts") == 1 and d("ip_slot") == SLOT,
         f"status {r.get('status')} phase {d('ip_phase')} starts {d('ip_starts')} slot {d('ip_slot')}")
    stops, shots, texts = (n // 3, 2 * n // 3), [], []
    k = 0
    for stop in stops:
        while k < stop:
            r = mt(WRITE, struct.pack(">I", k * 512) + pay[k * 512:(k + 1) * 512])
            k += 1
            if k % 300 == 0:
                ticks(2)
        p = k * 512 // (len(pay) // 100 + 1)
        line = f"INSTALLING SLOT {SLOT}  {p}%"
        f, seen = glass(line, f"installing{len(shots) + 1}")
        texts.append((text(), line, seen))
        shots.append(shot(f"1-installing-{len(shots) + 1}"))
    boxes = [box_on_glass(s) for s in shots]
    fact("2 mid-write: Wishes' one-line box on the glass with INSTALLING SLOT n  p% (p the receiver's next over its "
         "length; the text's columns where it is centred), at a third and at two thirds",
         all(t == w and seen for t, w, seen in texts) and all(on and ins > 40 for on, ins in boxes),
         f"{texts} {boxes} waits {out['waits']}")
    fact("2 ... the glass changed as the percent moved", diff(shots[0], shots[1]) > 0, f"{diff(shots[0], shots[1])} px")
    d0, p0 = d("ip_dirty"), polls[0]
    same = ticks(TICKS_S // 2)
    fact("2 ... the screen marked dirty once a change: half a second of passes with the line unchanged marks nothing, "
         "the frame unchanged",
         d("ip_dirty") == d0 and polls[0] > p0 + 10 and diff(same, shots[1]) == 0,
         f"dirty {d('ip_dirty') - d0} over {polls[0] - p0} passes, {diff(same, shots[1])} px")

    # 3 a window of stage 1's up: no box
    m.write(sym["mt112_asked"], struct.pack(">I", 1))
    m.flush()
    hid = ticks(8)
    m.write(sym["mt112_asked"], struct.pack(">I", 0))
    m.flush()
    back = ticks(8)
    fact("3 the LOAD / NEW question's window up (mt112_asked 1): no box; down again: the box back",
         not box_on_glass(hid)[0] and box_on_glass(back)[0])

    # 4 ten seconds of silence, then a WRITE again
    at9 = box_on_glass(ticks(TICKS_S * 9))[0]
    quiet = ticks(TICKS_S * 2)
    shot("2-quiet-released")
    fact("4 10 s without a message (IP_QUIET): still shown at 9 s, gone by 11 s, the screen exactly as before",
         at9 and not box_on_glass(quiet)[0] and d("ip_key") == 0 and diff(quiet, ref) == 0,
         f"at 9 s {at9}, {diff(quiet, ref)} px")
    while k < n - 1:
        r = mt(WRITE, struct.pack(">I", k * 512) + pay[k * 512:(k + 1) * 512])
        k += 1
        if k % 300 == 0:
            ticks(2)
    line = f"INSTALLING SLOT {SLOT}  {min(99, k * 512 // (len(pay) // 100 + 1))}%"
    again, seen = glass(line, "again")
    fact("4 ... the next WRITEs take it again (nothing latched)", seen and d("ip_phase") == 1 and text() == line,
         f"{text()!r}, {line!r}")
    r = mt(WRITE, struct.pack(">I", k * 512) + pay[k * 512:(k + 1) * 512])
    k += 1

    # 5 CHECKING, END, INSTALLED
    W.guest(m, dsym["ip_set"], 2, 0)                         # (s1ip_rx's IP_END_START, as END calls it)
    chk, seen = glass(f"CHECKING SLOT {SLOT}", "checking")
    shot("3-checking")
    fact(f"5 CHECKING (phase 2, as END's read-back holds it): the box with CHECKING SLOT {SLOT}",
         seen and text() == f"CHECKING SLOT {SLOT}", text())
    reading[0] = True
    e0 = d("ip_ends")
    r = mt(END)
    reading[0] = False
    words = struct.unpack(">2I", r.get("data", b"")[:8]) if len(r.get("data", b"")) >= 8 else ()
    fact("5 END: phase 2 at every +Drive read of its read-back, status 0, the CRC read back the payload's, then "
         "phase 3 (installed)",
         len(phases_at_read) >= n and set(phases_at_read) == {2} and r.get("status") == 0
         and words[:1] == (zlib.crc32(pay),) and d("ip_phase") == 3 and d("ip_ends") == e0 + 1,
         f"{len(phases_at_read)} reads, phases {sorted(set(phases_at_read))}, status {r.get('status')}, "
         f"phase {d('ip_phase')}")
    done, seen = glass(f"INSTALLED SLOT {SLOT}", "installed")
    shot("4-installed")
    mid = ticks(int(TICKS_S * 1.5) - out["waits"]["installed"])
    gone = ticks(TICKS_S)
    shot("5-installed-gone")
    fact(f"5 INSTALLED SLOT {SLOT} shown, still at 1.5 s, gone by 2.5 s (IP_SHOW), the screen exactly as before",
         seen and text() == f"INSTALLED SLOT {SLOT}" and box_on_glass(mid)[0]
         and not box_on_glass(gone)[0] and d("ip_key") == 0 and diff(gone, ref) == 0, f"{diff(gone, ref)} px")

    # 6 a refused install: INSTALL FAILED
    from emu_xfer_pause import install_payload
    args, bpay = install_payload()
    args = struct.pack(">I", BAD_SLOT) + args[4:]
    r = mt(BEGIN2, args)
    ok_begin = r.get("status") == 0 and d("ip_phase") == 1 and d("ip_slot") == BAD_SLOT
    for off in range(0, len(bpay), 512):
        mt(WRITE, struct.pack(">I", off) + bpay[off:off + 512])
    r = mt(END)
    fail, seen = glass("INSTALL FAILED", "failed")
    shot("6-failed")
    gone2 = ticks(int(TICKS_S * 2.5) - out["waits"]["failed"])
    fact("6 a refused install (END status 1): INSTALL FAILED shown (phase 4), gone by 2.5 s, the screen as before",
         ok_begin and r.get("status") == 1 and d("ip_phase") == 4 and seen
         and not box_on_glass(gone2)[0] and diff(gone2, ref) == 0,
         f"begin {ok_begin} status {r.get('status')} phase {d('ip_phase')} {diff(gone2, ref)} px")

    fact("7 every 7D 03 message one reply, ours; no fault", not bad and not io["faults"],
         f"{bad[:3]} {io['faults'][:3]}")
    out.update(writes=k, sectors=n, dirty=d("ip_dirty"), draws=d("ip_draws"), polls=polls[0], texts=texts)
    return out


if __name__ == "__main__":
    sys.exit(main())
