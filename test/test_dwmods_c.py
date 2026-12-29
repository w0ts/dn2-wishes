"""Digiwerk's Deja vu LFO waves and arp modes as Wishes runs them (csrc/dwmods), against Digiwerk's own C
(test/fixtures/digiwerk: lfo-dejavu-dn2 0.2's dejavu.c and arp-modes-dn2 0.4's am.c, unchanged, GPL-2.0-or-later), both
compiled for the host and driven through ctypes on the same inputs: every value, read position, octave and note bit for
bit, over random sequences. Where Wishes reads differently on purpose (docs/design/modulation/dejavu-tm.md), the inputs
are the ones where both readings agree, and the difference has its own test:
  - the waves' numbers: Wishes' WAVE = Digiwerk's + 7 (after lfowaves' 7..13);
  - the machine: Wishes reads the track's type in the playing kit (its copy of the machine records keeps only the bytes
    it reads), Digiwerk the frame copy's byte: both given the same type here;
  - KEY's key: arp-modes 0.4's reading (each of SCALE, ROOT, MODE from the track by its own bit; MODE CHORD MEMORY has
    no scale), where lfo-dejavu 0.2 took the root with the scale (bit 2) and had no CHORD MEMORY case;
  - the loops: 4 a track (the 4th LFO too), where Digiwerk has 3.
Stock's addresses are host memory on both sides."""
from __future__ import annotations

import ctypes
import pathlib
import random
import re
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
OURS = [ROOT / "csrc" / "dwmods" / f for f in ("key.c", "dejavu.c", "tmarp.c")]
FIX = ROOT / "test" / "fixtures" / "digiwerk"
CYCLE = 1_382_400_000
PAT_SIZE = 0x1DD40 + 0x40

OURS_HOST = r"""
#include "dw2.h"
u8 *dw2_host_playing, *dw2_host_kit;
s32 dw2_host_scales[35 * 8];
u32 dw2_host_clock, dw2_host_owner[16], dw2_host_note[16], dw2_host_held[64], dw2_host_heads[16];
u8 dw2_host_arpst[16 * 40];
"""

# Digiwerk's stock addresses as host memory (the reference's own #defines, replaced line by line)
REF_HOST = r"""
typedef unsigned int u32;
typedef int s32;
extern u32 ref_owner[16], ref_note[16], ref_clock, ref_held[64], ref_heads[16];
extern unsigned char ref_machine[0x99 * 16], *ref_playing, ref_arpst[16 * 40];
extern s32 ref_scales[35 * 8];
"""
REF_DEFS = {
    "OWNER": "(ref_owner)", "MACHINE": "(ref_machine)", "CLOCK": "(&ref_clock)", "PLAYING": "(&ref_playing)",
    "SCALE_TAB": "(ref_scales)", "VOICE_NOTE": "(ref_note)", "HELD": "(ref_held)", "HEADS": "(ref_heads)",
    "ARPST": "(ref_arpst)",
}
REF_TAIL = r"""
u32 ref_owner[16], ref_note[16], ref_clock, ref_held[64], ref_heads[16];
unsigned char ref_machine[0x99 * 16], *ref_playing, ref_arpst[16 * 40];
s32 ref_scales[35 * 8];
void am_addrow(void *menu, const void *const row[4], void *payload) { (void)menu; (void)row; (void)payload; }
void am_row_label(void) {}
"""


def _ref_source(path: pathlib.Path) -> str:
    s = path.read_text()
    s = s.replace("typedef unsigned long u32;", "").replace("typedef long s32;", "")
    for name, host in REF_DEFS.items():
        s, n = re.subn(rf"^#define {name}\s+\S.*$", f"#define {name} {host}", s, flags=re.M)
    return REF_HOST + s + (REF_TAIL if path.name == "am.c" else "")


def _build(d: pathlib.Path, name: str, sources: list[pathlib.Path], flags: list[str]) -> ctypes.CDLL:
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    out = d / f"lib{name}.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", *flags, *map(str, sources), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    return ctypes.CDLL(str(out), mode=ctypes.RTLD_LOCAL)


@pytest.fixture(scope="module")
def libs(tmp_path_factory):
    d = tmp_path_factory.mktemp("dwmods")
    (d / "host.c").write_text(OURS_HOST)
    ours = _build(d, "ours", [*OURS, d / "host.c"],
                  ["-Wall", "-Wextra", "-Werror", "-DDW2_HOST", f"-I{OURS[0].parent}"])
    refs = []
    for f in ("dejavu.c", "am.c"):
        (d / f"ref_{f}").write_text(_ref_source(FIX / f))
        refs.append(d / f"ref_{f}")
    # Digiwerk's files as they are: its own warnings are not ours to fix (int-to-pointer casts of stock's addresses)
    ref = _build(d, "ref", refs, ["-w"])
    for L, fns in ((ours, ("dv_wave_a", "dv_quant_a", "am_pick", "am_tm", "dw2_key")),
                   (ref, ("dv_wave_a", "dv_quant_a", "am_pick", "am_tm"))):
        for fn in fns:
            getattr(L, fn).restype = ctypes.c_int32
    return ours, ref


class Host:
    """the stock memory both sides read: the playing pattern, the kit, the scales, the voice rows' tracks and notes"""

    def __init__(self, ours, ref, rnd: random.Random):
        self.o, self.r, self.rnd = ours, ref, rnd
        self.pat = (ctypes.c_uint8 * PAT_SIZE)()
        self.kit = (ctypes.c_uint8 * (52 + 1163 * 16 + 0x100))()
        self.scales = [rnd.randrange(12) for _ in range(35 * 8)]
        for row in range(35):                       # a scale: its notes rising, -1 after the last (some rows full)
            n = rnd.randint(1, 8)
            notes = sorted(rnd.sample(range(12), n))
            self.scales[8 * row:8 * row + 8] = notes + [-1] * (8 - n)
        for L, name in ((ours, "dw2_host_scales"), (ref, "ref_scales")):
            (ctypes.c_int32 * 280).in_dll(L, name)[:] = self.scales
        ctypes.c_void_p.in_dll(ours, "dw2_host_playing").value = ctypes.addressof(self.pat)
        ctypes.c_void_p.in_dll(ref, "ref_playing").value = ctypes.addressof(self.pat)
        ctypes.c_void_p.in_dll(ours, "dw2_host_kit").value = ctypes.addressof(self.kit)

    def words(self, name_o, name_r, n, values):
        for L, name in ((self.o, name_o), (self.r, name_r)):
            (ctypes.c_uint32 * n).in_dll(L, name)[:] = values

    def owners(self, owner):
        self.words("dw2_host_owner", "ref_owner", 16, owner)

    def notes(self, notes):
        self.words("dw2_host_note", "ref_note", 16, [n << 16 for n in notes])

    def machines(self, owner, types):
        """track t's type in the kit (ours) and the frame copy's byte of each row (Digiwerk's) the same"""
        mach = (ctypes.c_uint8 * (0x99 * 16)).in_dll(self.r, "ref_machine")
        for t in range(16):
            self.kit[52 + 1163 * t + 0xDE] = types[t]
        for row in range(16):
            mach[0x99 * row] = types[owner[row] & 15]

    def key(self, per_track: int, sc: list[int], root: list[int], md: list[int]):
        """KEYBOARD SETUP: the per-track byte, track t's SCALE / MODE / ROOT and the pattern's (index 16)"""
        hd = 0x1DD40
        self.pat[hd + 0x21] = per_track
        self.pat[hd + 0x1D], self.pat[hd + 0x1E], self.pat[hd + 0x1F] = sc[16] & 0xFF, md[16] & 0xFF, root[16] & 0xFF
        for t in range(16):
            at = 0x6A5 * t
            self.pat[at + 0x492], self.pat[at + 0x493], self.pat[at + 0x494] = sc[t] & 0xFF, md[t] & 0xFF, root[t] & 0xFF

    def seed(self, ours_name, ref_name, v):
        ctypes.c_uint32.in_dll(self.o, ours_name).value = v
        ctypes.c_uint32.in_dll(self.r, ref_name).value = v


def _random_key(h: Host, rnd: random.Random, per_track: int, chord_memory: bool = False):
    sc = [rnd.choice([-1, rnd.randrange(35), rnd.randrange(35)]) for _ in range(17)]
    root = [rnd.randrange(-12, 24) for _ in range(17)]
    md = [rnd.choice([0, 1, 2, 3, 4, 6]) for _ in range(17)]
    if chord_memory:
        md = [5] * 17
    h.key(per_track, sc, root, md)


def test_dejavu_waves_bit_for_bit(libs):
    """dv_wave_a: every LFO's value, read position and DV-T's phase reset, frame by frame, as Digiwerk's"""
    ours, ref = libs
    rnd = random.Random(2212)
    h = Host(ours, ref, rnd)
    for run in range(24):
        owner = [rnd.randrange(16) for _ in range(16)]
        h.owners(owner)
        h.seed("dv_rng", "dv_rng_a", 0x1234567 + run)
        for L, name, n in ((ours, "dv_loop", 64 * 72), (ref, "dv_loop_a", 48 * 72)):
            ctypes.memset(ctypes.addressof(ctypes.c_uint8.in_dll(L, name)), 0, n)
        recs = {}
        for row in range(16):
            for lfo in range(3):
                start = rnd.randrange(CYCLE)
                recs[(row, lfo)] = [bytearray(40), bytearray(40), start, rnd.randrange(1, 60_000_000),
                                    rnd.randrange(7, 17), rnd.randrange(128) if run % 3 else 64, rnd.randrange(5)]
                for b in recs[(row, lfo)][:2]:
                    b[0:4] = start.to_bytes(4, sys.byteorder)
        for frame in range(160):
            ctypes.c_uint32.in_dll(ours, "dw2_host_frame").value = frame
            ctypes.c_uint32.in_dll(ref, "dv_frame").value = frame
            for (row, lfo), (ro, rr, ph, inc, wave, sph, mode) in recs.items():
                if frame % 37 == 5:                     # now and then another wave, SPH, MODE
                    wave, sph, mode = rnd.randrange(7, 17), rnd.randrange(128), rnd.randrange(-1, 7)
                    recs[(row, lfo)][4:7] = [wave, sph, mode]
                phase = (int.from_bytes(ro[0:4], sys.byteorder) + inc) % CYCLE
                trig = int(rnd.random() < 0.03)
                ro[0:4] = rr[0:4] = phase.to_bytes(4, sys.byteorder)
                bo, br = (ctypes.c_uint8 * 40).from_buffer(ro), (ctypes.c_uint8 * 40).from_buffer(rr)
                a = ours.dv_wave_a(bo, row, wave + 7, sph, mode, trig, 2 - lfo)
                b = ref.dv_wave_a(br, row, wave, sph, mode, trig, 2 - lfo)
                assert (a, bytes(ro)) == (b, bytes(rr)), (run, frame, row, lfo, wave, sph, mode, trig)


def test_dejavu_scales_bit_for_bit(libs):
    """dv_quant_a on every scale wave, every machine and DEST, values over the whole range, as Digiwerk's"""
    ours, ref = libs
    rnd = random.Random(1228)
    h = Host(ours, ref, rnd)
    for run in range(40):
        owner = [rnd.randrange(16) for _ in range(16)]
        types = [rnd.randrange(6) for _ in range(16)]
        h.owners(owner)
        h.notes([rnd.randrange(128) for _ in range(16)])
        h.machines(owner, types)
        _random_key(h, rnd, rnd.choice([0, 7]))         # the readings agree when the track's byte is all or none
        ctypes.c_uint32.in_dll(ours, "dw2_host_frame").value = 1000 + run   # a new frame: KEY reads the key again
        if run % 9 == 0:
            ctypes.c_void_p.in_dll(ours, "dw2_host_playing").value = None
            ctypes.c_void_p.in_dll(ref, "ref_playing").value = None
        else:
            ctypes.c_void_p.in_dll(ours, "dw2_host_playing").value = ctypes.addressof(h.pat)
            ctypes.c_void_p.in_dll(ref, "ref_playing").value = ctypes.addressof(h.pat)
        for _ in range(600):
            x, wave, row = rnd.randrange(0x7F01), rnd.randrange(7, 17), rnd.randrange(16)
            dest = rnd.choice([25, 31, 48, 50, rnd.randrange(-2, 101)])
            assert ours.dv_quant_a(x, wave + 7, dest, row) == ref.dv_quant_a(x, wave, dest, row), \
                (run, x, wave, dest, row, types[owner[row]])


def test_scale_waves_round_to_the_scale(libs):
    """the rounding's own property: PMAJ .. OCTA on a tuning DEST always a note of the scale (from TUNE 0), the nearest
    one to the unrounded value (the lower on a tie); in range; DV-F and DV-T never rounded"""
    ours, _ = libs
    classes = (0x295, 0x4A9, 0x18D, 0x555, 0x6AD, 0xAD5, 0x6DB)
    rnd = random.Random(7)
    h = Host(ours, libs[1], rnd)
    h.owners([0] * 16)
    h.machines([0] * 16, [1] * 16)                      # WAVETONE: TUN1 25, TUN2 31, MAST 48
    for x in range(0, 0x7F01, 37):
        assert ours.dv_quant_a(x, 14, 25, 0) == x and ours.dv_quant_a(x, 15, 25, 0) == x
        assert ours.dv_quant_a(x, 16, 26, 0) == x       # not a tuning row
        for sc, cls in enumerate(classes):
            y = ours.dv_quant_a(x, 16 + sc, 25, 0)
            assert 0 <= y <= 0x7F00 and (y - 0x4000) % 256 == 0
            notes = [q for q in range(-64, 64) if cls >> (q % 12) & 1 and 0 <= 0x4000 + 256 * q <= 0x7F00]
            best = min(notes, key=lambda q: (abs(0x4000 + 256 * q - x), q))
            assert (y - 0x4000) // 256 == best, (x, sc, y)


def test_key_reads_each_field_by_its_bit(libs):
    """dw2_key is arp-modes 0.4's reading: SCALE by bit 2, ROOT by bit 1, MODE by bit 0; CHORD MEMORY: all twelve"""
    ours, ref = libs
    rnd = random.Random(3)
    h = Host(ours, ref, rnd)
    for sw in range(8):
        for _ in range(20):
            _random_key(h, rnd, sw)
            t = rnd.randrange(16)
            root = ctypes.c_int()
            got = ours.dw2_key(t, ctypes.byref(root))
            hd = 0x1DD40
            pick = lambda bit, off, hoff: ctypes.c_int8(h.pat[0x6A5 * t + off] if sw & bit else h.pat[hd + hoff]).value
            sc, rt, md = pick(4, 0x492, 0x1D), pick(2, 0x494, 0x1F), pick(1, 0x493, 0x1E)
            want = 0
            if 0 <= sc <= 34 and md != 5:
                for n in h.scales[8 * sc:8 * sc + 8]:
                    if n < 0:
                        break
                    want |= 1 << (n % 12)
            assert got == (want or 0xFFF) and root.value == rt % 12, (sw, t, sc, rt, md)
    _random_key(h, rnd, 7, chord_memory=True)
    assert all(ours.dw2_key(t, ctypes.byref(ctypes.c_int())) == 0xFFF for t in range(16))


def _arp_case(h: Host, rnd: random.Random, t: int):
    notes = rnd.sample(range(0, 128), rnd.randint(0, 7))
    held = [0, 0, 0, 0]
    for n in notes:
        held[n >> 5] |= 1 << (n & 31)
    allheld = [0] * 64
    allheld[4 * t:4 * t + 4] = held
    h.words("dw2_host_held", "ref_held", 64, allheld)
    return notes


def test_arp_modes_bit_for_bit(libs):
    """am_pick (SHUF, RAND) and am_tm (TM, every LOOP CHANGE): each step's note, octave and note word, the orders
    and the loops, as Digiwerk's, over held sets, RANGE, LEN, keys and arp ids"""
    ours, ref = libs
    rnd = random.Random(108)
    h = Host(ours, ref, rnd)
    for run in range(60):
        t = rnd.randrange(16)
        _arp_case(h, rnd, t)
        _random_key(h, rnd, rnd.randrange(8), chord_memory=run % 11 == 0)
        h.seed("am_rng", "am_rng", 0xBEEF + run)
        for L in (ours, ref):
            ctypes.memset(ctypes.addressof(ctypes.c_uint8.in_dll(L, "am_tr")), 0, 16 * 72)
            ctypes.memset(ctypes.addressof(ctypes.c_uint8.in_dll(L, "am_tml")), 0, 16 * 20)
        sound = (ctypes.c_uint8 * 0x200)()
        sound[0x161] = rnd.randrange(-1, 11) & 0xFF
        mode = (5, 6, 7, 8, 57, 107, 106, 7 + rnd.randrange(101))[run % 8]
        so, sr = (ctypes.c_uint8 * 40)(), (ctypes.c_uint8 * 40)()
        arp_id = rnd.randrange(1, 9)
        for st in (so, sr):
            st[0x18:0x1C] = list(arp_id.to_bytes(4, "big"))
        for step in range(64):
            if step % 23 == 22:                         # now and then other notes held, another arp, RANGE
                _arp_case(h, rnd, t)
                arp_id = rnd.randrange(1, 9)
                sound[0x161] = rnd.randrange(-1, 11) & 0xFF
                for st in (so, sr):
                    st[0x18:0x1C] = list(arp_id.to_bytes(4, "big"))
            word = list((step % rnd.choice([16, 16, 5])).to_bytes(4, "big"))   # the step playing (the arp's)
            for st in (so, sr):
                st[0:4] = word
            fn = "am_pick" if mode in (5, 6) else "am_tm"
            a = getattr(ours, fn)(t, so, sound, mode)
            b = getattr(ref, fn)(t, sr, sound, mode)
            assert (a, bytes(so)) == (b, bytes(sr)), (run, step, mode, fn)
        for name, n in (("am_tr", 16 * 72), ("am_tml", 16 * 20)):
            assert ctypes.string_at(ctypes.addressof(ctypes.c_uint8.in_dll(ours, name)), n) == \
                ctypes.string_at(ctypes.addressof(ctypes.c_uint8.in_dll(ref, name)), n), (run, name)


def test_key_read_once_a_frame(libs):
    """KEY on a tuning row reads its track's key once a frame (the worst frame's 48 LFOs share it): a key changed
    within the frame is heard from the next frame on"""
    ours, ref = libs
    rnd = random.Random(5)
    h = Host(ours, ref, rnd)
    h.owners([0] * 16)
    h.notes([60] * 16)
    h.machines([0] * 16, [1] * 16)
    sc = [0] * 17
    for k, notes in enumerate(([0, 4, 7], [1, 6])):     # a scale of C E G, then one of C# F#
        h.scales[0:8] = notes + [-1] * (8 - len(notes))
        (ctypes.c_int32 * 280).in_dll(ours, "dw2_host_scales")[:] = h.scales
        if k == 0:
            h.key(0, sc, [0] * 17, [0] * 17)
            ctypes.c_uint32.in_dll(ours, "dw2_host_frame").value = 77
            first = ours.dv_quant_a(0x4000 + 256 * 2, 23, 25, 0)
    same_frame = ours.dv_quant_a(0x4000 + 256 * 2, 23, 25, 0)
    ctypes.c_uint32.in_dll(ours, "dw2_host_frame").value = 78
    next_frame = ours.dv_quant_a(0x4000 + 256 * 2, 23, 25, 0)
    assert (first - 0x4000) // 256 in (0, 4) and same_frame == first
    assert ((next_frame - 0x4000) // 256) % 12 in (1, 6)
