"""(2026-12-19, found by overcarpet on the DN2: FASCIA chosen over Overbridge kept 23 of 32 values of the machine before it) a machine change that
comes from the host, on the ColdFire emulator, against the same change made in MACHINE SEL.

The host's message is the sound header, class 06 (125 bytes: the track, the name, the machine type at 22, the filter type at 23, settings), given to
stock's own message parser. On the world of emu_rift_pick.py:
  1. for each machine: every value word of the sound filled with 0x7F00, the machine picked as MACHINE SEL's YES picks it, the words kept; filled
     again, the machine chosen by a header: the same words;
  2. a header, then at once the host's own values (class 05), as a host restoring a sound sends them: the values stay;
  3. a header with the type the track has already: no value moves;
  4. the values first, then the header at once: each word is the host's value or the machine's default (the count is printed).
Every check prints PASS or FAIL; exit 0 when every one passes.

Usage (bench): python -u scripts/emu_ob_machine.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct

HERE = pathlib.Path(__file__).resolve().parent

OB_BASE, OB_PARSE, SESSION, HEAP_NEW, SEND = 0x4018FBA2, 0x40132DD8, 0x4019EBB6, 0x40120544, 0x40132EAE
SOUND_OF, FILTER_OF, OWNER_FN = 0x40030E66, 0x4004B860, 0x4018AC5A         # (model, track); the sound's filter type
HOST_IDS, HOST_IDS_N = 0x401F7D94, 388                                    # (0x400dc262) the host's number of a value -> its record
HEADER_LEN, TYPE_IN, FILTER_IN = 125, 22, 23
TO_DEVICE, CLASS_VALUE, CLASS_HEADER = 0x10, 0x05, 0x06
VALUES_N = 101                                                             # a sound's value words, from + 0x14
LEFT = 0x7F00
WRITTEN = 24_000_000                                                       # instructions: long enough for the task that writes the values
STOCK, OURS = (0, 1, 2, 3, 5), (51, 52, 53, 54, 55, 57, 58)             # (58: TRX-SD)


class Host:
    """messages of the host's, through stock's parser (scripts/emu_recall_panel.py send)"""

    def __init__(self, m, guest):
        self.m, self.guest = m, guest
        m.write(SEND, bytes.fromhex("70014e75"))                           # no host takes the DN2's answers: moveq #1,%d0 ; rts
        m.flush()
        self.rx = guest(m, OB_BASE) + 4 + 66_632
        self.session = guest(m, SESSION)
        self.buf = guest(m, HEAP_NEW, 1024)

    def send(self, cls: int, body: bytes) -> None:
        self.m.write(self.buf, struct.pack(">BBIIIBBHIHH2x", 0xE0, 2, 1, 0, 0, TO_DEVICE, cls, 0, len(body), len(body), sum(body) & 0xFFFF) + body)
        self.guest(self.m, OB_PARSE, self.rx, self.buf, 28 + len(body))

    def header(self, track: int, ty: int) -> None:
        model = self.guest(self.m, OWNER_FN) + 0xF4
        filt = self.guest(self.m, FILTER_OF, self.guest(self.m, SOUND_OF, model, track))
        body = bytearray(HEADER_LEN)
        body[1], body[TYPE_IN], body[FILTER_IN] = track, ty, filt & 0xFF
        body[6:10] = b"TEST"
        self.send(CLASS_HEADER, bytes(body))


def add_wide(m, guest, lay: dict) -> int:
    """one description more, a wide machine's as its lamp gives it (csrc/msel/mgenie.c: the same class 3, its type from WIDE_FIRST on): ORGAN's
    knobs with other defaults -> its type"""
    import dataclasses

    from dnfw.engines.machines import WIDE_FIRST
    from dnfw.rift import desc as RD
    from dnfw.waverider import lampdesc as LDS
    organ = RD.machine3(RD.describe("organ"))
    knobs = LDS.knobs_on_wide(tuple(k if k.choices else dataclasses.replace(k, default=min(k.default + 9, k.top))
                                    for k in organ.knobs))           # (2026-12-20: a wide machine's records, the same slots)
    more = LDS.pack_machine3(dataclasses.replace(organ, type=WIDE_FIRST, name="WIDE", knobs=knobs))
    n = m.long(lay["smp_lamps_ndesc3"])
    packed = [LDS.pack_machine3(RD.machine3(RD.describe(e))) for e in RD.ENGINES]
    assert n == len(packed)
    at = sum(map(len, packed))
    m.write(lay["smp_lamps_d3pool"] + at, more)
    m.write(lay["smp_lamps_d3at"] + 2 * n, struct.pack(">H", at))
    m.write(lay["smp_lamps_ndesc3"], struct.pack(">I", n + 1))
    guest(m, lay["mg_ready"])
    return WIDE_FIRST


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    import emu_rift_pick as RP
    from emu_encoder_trace import guest

    from dnfw.rift.fascia import machines as FM
    m, panel, lay, descs, kit, commit = RP.world(a, "ob_machine")
    wide = add_wide(m, guest, lay)
    host = Host(m, guest)
    t = 9 if (m.read(RP.UI_TRACK, 1)[0] & 0xF) != 9 else 8
    sound = kit + 52 + RP.STRIDE * t
    to_host = {r: k for k, r in reversed(list(enumerate(struct.unpack(f">{HOST_IDS_N}I", bytes(m.read(HOST_IDS, 4 * HOST_IDS_N))))))}
    id_of = {s: to_host[r] for r, s, _lo, _top in FM.SLOTS.values() if r in to_host}

    def words():
        return struct.unpack(f">{VALUES_N}H", bytes(m.read(sound + RP.VALUES, 2 * VALUES_N)))

    def fill():
        m.write(sound + RP.VALUES, struct.pack(">H", LEFT) * VALUES_N)

    def typ():
        return m.read(sound + RP.TYPE_AT, 1)[0]

    good, report = True, {}

    def say(ok: bool, what: str, bad=()):
        nonlocal good
        good = good and ok
        report[what] = [str(x) for x in bad] if not ok else []
        print(("PASS " if ok else "FAIL ") + what + "".join(f"\n     {x}" for x in bad), flush=True)

    names = {**{d.type: d.name for d in descs}, wide: "a wide machine"}
    for ty in (*STOCK, *OURS, *names):
        before = 1 if ty != 1 else 0
        got = []
        for change in (commit, host.header):
            commit(t, before)
            fill()
            change(t, ty)
            panel.settle(3_000_000)
            got.append((typ(), words()))
        (ty_a, want), (ty_b, has) = got
        bad = [f"slot {k}: {has[k]:#06x}, MACHINE SEL {want[k]:#06x}" for k in range(VALUES_N) if has[k] != want[k]]
        say(ty_a == ty_b == ty and not bad, f"type {ty} {names.get(ty, '')}: a header gives what MACHINE SEL gives ({len(bad)} of {VALUES_N} words differ)", bad[:6])

    # stock puts a value message in a queue and answers; a task of its own writes the word a little later (measured here: none is written
    # when the call returns). A header's type and defaults are written at once
    for ty in (1, 51, *names):
        before = 1 if ty != 1 else 0
        mine = {s: 0x1100 + 0x100 * k for k, s in enumerate(sorted(id_of)[:8])}

        def values(mine=mine):
            for s, v in mine.items():
                host.send(CLASS_VALUE, struct.pack(">HHH", t, id_of[s], v))

        def off(want, mine=mine):
            now = words()
            return [f"slot {s}: {now[s]:#06x}, not {want[s]:#06x}" for s in mine if now[s] != want[s]]
        commit(t, before)
        fill()
        commit(t, ty)
        default = words()
        commit(t, before)
        fill()
        host.header(t, ty)
        values()
        panel.settle(WRITTEN)
        late = off(mine)
        now = words()
        say(typ() == ty and not late, f"type {ty} {names.get(ty, '')}: a header, then the host's values at once: the values stay", late)
        host.header(t, ty)
        panel.settle(WRITTEN)
        say(words() == now, f"type {ty} {names.get(ty, '')}: the same type again in a header: no value moves")
        commit(t, before)
        fill()
        values()
        host.header(t, ty)
        panel.settle(WRITTEN)
        lost = off({s: v if words()[s] == v else default[s] for s, v in mine.items()})
        stay = sum(words()[s] == v for s, v in mine.items())
        say(typ() == ty and not lost, f"type {ty} {names.get(ty, '')}: the values, then the header at once: the host's value or the machine's "
            f"default, nothing else ({stay} of {len(mine)} the host's)", lost)

    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": report}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
