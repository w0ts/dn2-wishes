"""What the DSP's guard left out, since power-on (csrc/meter/skips.c; 2026-11-22, the User: the system meter's bottom
line, NOTE / CUT / FX): compiled for the host and driven through ctypes with a model of link.c's idle packets (its
stamps of the skipped slots and of the DSP's load, made after skc_packet as link.c makes them). What the meter draws
is the emulator's check (scripts/emu_line_redraw.py, bigmeter)."""

from __future__ import annotations

import ctypes
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKIPS = ROOT / "csrc" / "meter" / "skips.c"
NOTE_GAP = 150                             # skips.c SKC_NOTE_GAP: periods, 100 ms
SILENT = 1500                              # skips.c SKC_SILENT

STUBS = r"""
volatile unsigned int smp_skip_at[16];
volatile unsigned int smp_load_seen;
unsigned int mtr_start_done;
unsigned int load_over, load_keyups, load_stock_steals;
"""


@pytest.fixture()
def lib(tmp_path):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    assert cc, "no host C compiler"
    (tmp_path / "stubs.c").write_text(STUBS)
    so = tmp_path / "skips.so"
    subprocess.run([cc, "-O1", "-Wall", "-Werror", "-shared", "-fPIC", "-DSKC_HOST", str(SKIPS),
                    str(tmp_path / "stubs.c"), "-o", str(so)], check=True, capture_output=True, text=True)
    return ctypes.CDLL(str(so))


def u32(lib, name):
    return ctypes.c_uint.in_dll(lib, name)


class Link:
    """link.c's side: the packet's units, then the stamps link.c writes after skc_packet"""

    def __init__(self, lib, started: bool = True):
        self.lib, self.now = lib, 1000
        self.u = [0] * 64
        u32(lib, "mtr_start_done").value = int(started)

    def packet(self, dt: int = 2, mask: int = 0, load: bool = True):
        self.now += dt
        self.u[17] = mask
        v = (ctypes.c_ushort * 64)(*[x & 0xFFFF for x in self.u])
        self.lib.skc_packet(v, ctypes.c_uint(self.now))
        stamps = (ctypes.c_uint * 16).in_dll(self.lib, "smp_skip_at")
        for t in range(16):
            if mask >> t & 1:
                stamps[t] = self.now | 1
        if load:
            u32(self.lib, "smp_load_seen").value = self.now | 1

    def figures(self):
        f = (ctypes.c_uint * 3)()
        self.lib.skc_figures(f)
        return list(f)


def test_nothing_counted_during_the_start_up_or_before_the_dsp_reports(lib):
    k = Link(lib, started=False)
    k.u[23], k.u[42 + 3], k.u[42] = 500, 7, 9
    k.packet(mask=0b111)
    assert k.figures() == [0, 0, 0]
    u32(lib, "mtr_start_done").value = 1
    k.packet(mask=0b111000)                # the first packet with the start-up over (the DSP reported before it):
    assert k.figures() == [3, 0, 0]        # three new slots; the counts. baseline taken while starting, none counted


def test_a_new_note_left_out_counts_once_a_chord_once_a_voice(lib):
    k = Link(lib)
    k.packet()
    for _ in range(20):                    # one note's voice refused for 40 periods: one note
        k.packet(mask=1 << 4)
    assert k.figures()[0] == 1
    k.packet(dt=NOTE_GAP + 5)              # a gap past 100 ms, then the slot refused again: another note
    k.packet(mask=1 << 4)
    assert k.figures()[0] == 2
    k.packet(dt=NOTE_GAP + 5, mask=0b1110_0000_0000)    # a chord of three refused together: three
    assert k.figures()[0] == 5


def test_the_16_bit_counts_wrap_into_the_totals(lib):
    k = Link(lib)
    k.u[23], k.u[42 + 7], k.u[42] = 0xFFF0, 0xFFFE, 0xFFFF
    k.packet()                             # the baseline is the first packet (the start-up quiet's last)
    k.u[23] = (0xFFF0 + 40) & 0xFFFF       # 40 blocks left out, 3 FDN8 drops among them, over the wrap
    k.u[42 + 7] = (0xFFFE + 3) & 0xFFFF
    k.u[42] = (0xFFFF + 2) & 0xFFFF        # two voices cut short, over the wrap
    k.packet()
    assert u32(lib, "skc_ins_blocks").value == 40
    assert (ctypes.c_uint * 16).in_dll(lib, "skc_type")[7] == 3
    assert u32(lib, "skc_cuts").value == 2


def test_a_dsp_restart_takes_a_new_baseline(lib):
    k = Link(lib)
    k.u[23], k.u[42 + 1], k.u[22] = 30_000, 200, 5
    k.packet()
    k.packet(dt=SILENT + 10, load=False)   # the DSP silent over a second: its counts start again from 0
    k.u[23], k.u[42 + 1], k.u[22] = 4, 1, 0
    k.packet(load=False)                   # still silent: a baseline, not 4 - 30,000 blocks
    assert u32(lib, "skc_ins_blocks").value == 0 and u32(lib, "skc_wipes").value == 0
    k.packet(load=True)                    # reporting again (this packet's load stamped after it)
    k.u[23], k.u[42 + 1] = 10, 2
    k.packet()
    assert u32(lib, "skc_ins_blocks").value == 6
    assert (ctypes.c_uint * 16).in_dll(lib, "skc_type")[1] == 1
    assert u32(lib, "skc_rebase").value >= 2


def test_a2_voices_left_dry_count_as_runs(lib):
    k = Link(lib)
    k.packet()
    for _ in range(10):                    # 10 packets of 3 dry blocks each, no type: one run
        k.u[23] += 3
        k.packet()
    assert u32(lib, "skc_a2").value == 1 and u32(lib, "skc_a2_blocks").value == 30
    k.packet(dt=NOTE_GAP + 5)
    k.u[23] += 2                           # ... a second run after 100 ms without any
    k.u[42 + 2] += 1                       # with a TAPE drop in the same packet: 1 typed, 1 dry
    k.packet()
    assert u32(lib, "skc_a2").value == 2 and u32(lib, "skc_a2_blocks").value == 31
    assert k.figures()[2] == 3             # FX: two A2 runs and the TAPE drop


def test_the_three_figures(lib):
    k = Link(lib)
    k.packet()
    k.u[42] = 4                            # the guard cut 4 voices
    k.u[42 + 8] = 2                        # XDLY dropped twice (2026-12-12: a bus fade counts under its type too)
    k.u[42 + 14] = 3                       # RECT refused 3 times (word 14 since 2026-12-12, no longer blocks held out)
    k.u[42 + 15] = 1                       # FLNG or FILT refused (word 15 since 2026-12-12, no longer the bus fades)
    k.u[23] = 6                            # (the blocks held out after a refusal: the DSP's word 0, not in INS_SKIPS)
    k.packet(mask=1)
    u32(lib, "load_over").value = 5        # VOICE BUDGET: 5 notes made to steal, 2 more voices released for them
    u32(lib, "load_keyups").value = 2
    u32(lib, "load_stock_steals").value = 3
    assert k.figures() == [1, 4 + 5 + 2 + 3, 2 + 3 + 1]
    assert u32(lib, "skc_a2").value == 0   # every block typed (2 + 3 + 1 = 6): no A2 run


def test_the_guards_cut_count_and_its_unit():
    """the DSP side (dnfw.perc.guard STEALS, sent as unit 42 by dnfw.sampler.program): its own word, the second free
    word after PERC's scratch; counted where a voice is stolen and where a sample voice is stopped"""
    from dnfw.perc import guard as G
    assert G.STEALS == G.CLIPTRK + 4 and G.STEALS + 4 <= G.INS_LO
    src = (ROOT / "src/dnfw/perc/guard.py").read_text()
    around = src[src.index("def around("):src.index("def ins_start(")]
    assert around.count("count_steal(p)") == 2
    prog = (ROOT / "src/dnfw/sampler/program.py").read_text()
    i = prog.index("p.loop_r(11, G.INS_TSKIP_WORDS, tskip)")
    assert prog.index("p.ld(6, G.STEALS)", i) < prog.index("p.st(SM.LINK_BUF + 4 * 42, 6)", i) < prog.index("def room():", i)
