"""SAFE MODE with the stock DSP program (csrc/safemode/stock7*.c, docs/design/system/safe-mode-stock-dsp.md, stage 1).

stock7rx.c (the copy's way in, normal boot) and stock7load.c (the kernel's checked read, SAFE boot) compiled for
the host, the stock block driver played by a fake +Drive that holds only the copy's reservation, and stock's aPLib
depack played by its known answer (the stream, only for exactly stock's stored section). Each harness run is one
boot: it replays the SysEx messages in a file through s7_rx, then (optionally) calls sm_stock7 as the uploader
does. Proven here: only stock 1.12's section 7 is accepted, its header is written last, a cut, damaged or foreign
copy is never used, and the SAFE boot's read writes nothing."""

from __future__ import annotations

import pathlib
import shutil
import struct
import subprocess
import zipfile
import zlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
S7_HDR, S7_SPAN = 0x5EE800, 1 + 2048
STORED_LEN, STORED_CRC, STREAM_LEN, STREAM_CRC = 602_076, 0x0A87E630, 836_956, 0xB11C7D76
REFUSE = 0x100000
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x02])


def _stock_zip() -> pathlib.Path | None:
    """Elektron's file: in this tree's 00_Resources, or the main checkout's (a worktree has none of its own)."""
    rel = "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip"
    common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--git-common-dir"], capture_output=True,
                            text=True).stdout.strip()
    for base in (ROOT, (ROOT / common).resolve().parent if common else ROOT):
        if (base / rel).exists():
            return base / rel
    return None


STOCK_ZIP = _stock_zip()
pytestmark = pytest.mark.skipif(STOCK_ZIP is None, reason="no stock 1.12 image in 00_Resources")

HARNESS = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern int s7_rx(const uint8_t *msg, uint32_t len, uint32_t source);
extern long sm_stock7(uint8_t *src, uint8_t *dst);
extern volatile uint32_t s7_state;
static uint8_t disk[2049u * 512u];
uint32_t host_ready = 1, host_sectors = 48340992, host_locked = 0;
static long reads, writes, write_fail_at = -1, read_fail_at = -1, bad = 0, sends = 0;
static uint8_t *stored, *stream;
static long stored_n, stream_n;
static FILE *replies;
static int span_ok(uint32_t s, uint32_t n)
{
    if (s < 0x5EE800u || n == 0 || n > 0x10000u || (n & 511u) || s + n / 512u > 0x5EE800u + 2049u) { bad++; return 0; }
    return 1;
}
int host_read(uint32_t s, uint32_t n, void *buf)
{
    if (reads++ == read_fail_at || !span_ok(s, n)) return -1;
    memcpy(buf, disk + (s - 0x5EE800u) * 512u, n);
    return 0;
}
int host_write(uint32_t s, uint32_t n, const void *buf)
{
    if (writes++ == write_fail_at || !span_ok(s, n)) return -1;
    memcpy(disk + (s - 0x5EE800u) * 512u, buf, n);
    return 0;
}
long host_depack(const uint8_t *src, uint8_t *dst)     /* stock's aPLib: its known answer, for its exact input */
{
    if (memcmp(src, stored, (size_t)stored_n)) return 0x100000;
    memcpy(dst, stream, (size_t)stream_n);
    return stream_n;
}
void host_send(const uint8_t *b, uint32_t n) { sends++; fwrite(&n, 4, 1, replies); fwrite(b, 1, n, replies); }
static uint8_t *slurp(const char *p, long *n)
{
    FILE *f = fopen(p, "rb"); if (!f) { *n = 0; return 0; }
    fseek(f, 0, SEEK_END); *n = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *b = malloc((size_t)*n + 1); fread(b, 1, (size_t)*n, f); fclose(f); return b;
}
/* argv: disk msgs replies stored stream safe(0/1) write_fail_at read_fail_at ready out */
int main(int argc, char **argv)
{
    long dn, mn;
    uint8_t *d = slurp(argv[1], &dn);
    if (d) { memcpy(disk, d, (size_t)dn); free(d); }
    uint8_t *m = slurp(argv[2], &mn);
    replies = fopen(argv[3], "wb");
    stored = slurp(argv[4], &stored_n);
    stream = slurp(argv[5], &stream_n);
    write_fail_at = atol(argv[7]);
    read_fail_at = atol(argv[8]);
    host_ready = (uint32_t)atoi(argv[9]);
    host_locked = (uint32_t)atoi(argv[11]);
    for (long i = 0; i + 4 <= mn;) {
        uint32_t n; memcpy(&n, m + i, 4); i += 4;
        if (!s7_rx(m + i, n, 2)) { fprintf(stderr, "not taken\n"); return 2; }
        i += n;
    }
    fclose(replies);
    long got = -1, wr0 = writes;
    if (atoi(argv[6])) {
        static uint8_t src[0x100000], buf[0x100000];
        memset(src, 0xA5, sizeof src);                  /* OUR section 7, as the uploader read it from flash */
        buf[0] = 3;
        got = sm_stock7(src, buf + 1);
        FILE *o = fopen(argv[10], "wb");
        if (got > 0 && got < 0x100000) fwrite(buf + 1, 1, (size_t)got, o);
        fclose(o);
    }
    FILE *f = fopen(argv[1], "wb"); fwrite(disk, 1, sizeof disk, f); fclose(f);
    printf("%ld %u %ld %ld %ld %ld\n", got, (unsigned)s7_state, reads, writes - wr0, bad, sends);
    return 0;
}
"""


def _pack7(data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 7):
        chunk = data[i:i + 7]
        top = 0
        for k, b in enumerate(chunk):
            if b & 0x80:
                top |= 0x40 >> k
        out.append(top)
        out += bytes(b & 0x7F for b in chunk)
    return bytes(out)


def _unpack7(data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 8):
        top = data[i]
        for k, b in enumerate(data[i + 1:i + 8]):
            out.append(b | (0x80 if top & (0x40 >> k) else 0))
    return bytes(out)


def msg(seq: int, cmd: int, args: bytes = b"") -> bytes:
    return HDR + _pack7(struct.pack(">HB", seq, cmd) + args) + b"\xF7"


@pytest.fixture(scope="module")
def stock() -> tuple[bytes, bytes]:
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from dnfw.codec import aplib
    from dnfw.firmware.load import load
    fw = load(zipfile.ZipFile(STOCK_ZIP).read("Digitone_II_OS1.12.syx"))
    st = next(s for s in fw.container.sections if s.id == 7).stored
    stream = aplib.depack(st[8:8 + int.from_bytes(st[:4], "big")])
    return st, stream


def test_the_constants_are_elektrons_section_7(stock):
    st, stream = stock
    assert (len(st), zlib.crc32(st), len(stream), zlib.crc32(stream)) == (STORED_LEN, STORED_CRC, STREAM_LEN,
                                                                           STREAM_CRC)


@pytest.fixture(scope="module")
def boot(tmp_path_factory, stock):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    assert cc, "no host C compiler"
    d = tmp_path_factory.mktemp("stock7")
    (d / "h.c").write_text(HARNESS)
    (d / "stub.h").write_text("#include <stdint.h>\n"
                              "int host_read(uint32_t s, uint32_t n, void *buf);\n"
                              "int host_write(uint32_t s, uint32_t n, const void *buf);\n"
                              "long host_depack(const uint8_t *src, uint8_t *dst);\n"
                              "void host_send(const uint8_t *b, uint32_t n);\n"
                              "extern uint32_t host_ready, host_sectors, host_locked;\n")
    (d / "stored.bin").write_bytes(stock[0])
    (d / "stream.bin").write_bytes(stock[1])
    exe = d / "h"
    defines = ["-DS7_READ=host_read", "-DS7_WRITE=host_write", "-DS7_READY=host_ready",
               "-DS7_DEV_SECTORS=host_sectors", "-DS7_DEPACK=host_depack", "-DS7_SEND=host_send",
               "-DS7_LOCKED=host_locked"]
    r = subprocess.run([cc, "-O1", "-Wall", "-Dsection(x)=aligned(4)", *defines, "-include", str(d / "stub.h"),
                        "-o", str(exe), str(d / "h.c"), str(ROOT / "csrc/safemode/stock7rx.c"),
                        str(ROOT / "csrc/safemode/stock7load.c")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr

    def run(disk: pathlib.Path, msgs: list[bytes] = (), *, safe=False, write_fail_at=-1, read_fail_at=-1,
            ready=1, locked=0) -> dict:
        (d / "m.bin").write_bytes(b"".join(struct.pack("<I", len(m)) + m for m in msgs))
        out = d / "out.bin"
        res = subprocess.run([str(exe), str(disk), str(d / "m.bin"), str(d / "r.bin"), str(d / "stored.bin"),
                              str(d / "stream.bin"), str(int(safe)), str(write_fail_at), str(read_fail_at),
                              str(ready), str(out), str(locked)], capture_output=True, text=True, check=True).stdout.split()
        got, state, reads, safe_writes, bad, sends = map(int, res)
        assert bad == 0, "a driver call outside the copy's reservation, unaligned or over 64 KB"
        raw, replies = (d / "r.bin").read_bytes(), []
        i = 0
        while i < len(raw):
            n = struct.unpack("<I", raw[i:i + 4])[0]
            m = raw[i + 4:i + 4 + n]
            assert m[:6] == HDR and m[-1] == 0xF7
            body = _unpack7(m[6:-1])
            replies.append({"cmd": body[2], "status": body[3], "data": body[4:]})
            i += 4 + n
        return {"got": got, "state": state, "safe_writes": safe_writes, "replies": replies,
                "out": out.read_bytes() if safe and out.exists() else None}
    return run


def _send_all(st: bytes, *, skip_end=False, start=0) -> list[bytes]:
    out = [] if start else [msg(1, 2, struct.pack(">II", len(st), zlib.crc32(st)))]
    for off in range(start, len(st), 512):
        out.append(msg(2, 3, struct.pack(">I", off) + st[off:off + 512]))
    return out if skip_end else out + [msg(3, 4)]


def test_a_whole_copy_header_last_then_the_safe_boot_gets_stocks_stream(boot, stock, tmp_path):
    st, stream = stock
    disk = tmp_path / "disk.bin"
    r = boot(disk, _send_all(st))
    assert [x["status"] for x in r["replies"]] == [0] * len(r["replies"])
    assert r["replies"][-1]["data"] == struct.pack(">I", STORED_CRC)
    img = disk.read_bytes()
    assert img[512:512 + STORED_LEN] == st
    assert img[:4] == b"DN7S" and struct.unpack(">6I", img[4:28])[:5] == (1, STORED_LEN, STORED_CRC, STREAM_LEN,
                                                                          STREAM_CRC)
    r = boot(disk, [msg(9, 1)], safe=True)
    info = struct.unpack(">6I", r["replies"][0]["data"])
    assert info == (1, 1, 0, STORED_LEN, STORED_CRC, S7_HDR)   # a new boot: nothing being received
    assert (r["got"], r["state"], r["safe_writes"], r["out"]) == (STREAM_LEN, 1, 0, stream)


def test_no_copy_cut_copy_and_failed_reads_answer_refuse_and_write_nothing(boot, stock, tmp_path):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    r = boot(disk, safe=True)                                       # no copy at all (an erased range)
    assert (r["got"], r["state"], r["safe_writes"]) == (REFUSE, 4, 0)
    r = boot(disk, _send_all(st, skip_end=True), safe=True)         # every sector, no END: the header is zero
    assert (r["got"], r["state"], r["safe_writes"]) == (REFUSE, 4, 0)
    boot(disk, [msg(3, 4)])                                         # END after a restart: refused (not receiving)
    r = boot(disk, safe=True)
    assert r["got"] == REFUSE
    boot(disk, _send_all(st))
    for fail_at, state in ((0, 3), (1, 5), (5, 5)):                 # the header's read, the first and a later span
        r = boot(disk, safe=True, read_fail_at=fail_at)
        assert (r["got"], r["state"], r["safe_writes"]) == (REFUSE, state, 0)
    r = boot(disk, safe=True, ready=0)
    assert (r["got"], r["state"]) == (REFUSE, 2)


@pytest.mark.parametrize("where,state", [("magic", 4), ("length", 4), ("check", 4), ("body", 6), ("last", 6),
                                         ("pad", 6)])
def test_a_damaged_copy_is_refused(boot, stock, tmp_path, where, state):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    boot(disk, _send_all(st))
    img = bytearray(disk.read_bytes())
    at = {"magic": 0, "length": 9, "check": 25, "body": 512 + STORED_LEN // 2, "last": 512 + STORED_LEN - 2,
          "pad": 512 + STORED_LEN - 1}[where]
    img[at] ^= 0x10
    disk.write_bytes(bytes(img))
    r = boot(disk, safe=True)
    assert (r["got"], r["state"], r["safe_writes"]) == (REFUSE, state, 0)


def test_only_stocks_section_is_taken(boot, stock, tmp_path):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    r = boot(disk, [msg(1, 2, struct.pack(">II", len(st) + 4, zlib.crc32(st))),
                    msg(1, 2, struct.pack(">II", len(st), zlib.crc32(st) ^ 1))])
    assert [x["status"] for x in r["replies"]] == [1, 1]
    # the right length and CRC announced, but other bytes sent: END reads back, the CRC is not stock's, no header
    other = bytearray(st)
    other[1000] ^= 0xFF
    r = boot(disk, [msg(1, 2, struct.pack(">II", len(st), zlib.crc32(st)))] + _send_all(bytes(other))[1:])
    assert r["replies"][-1]["status"] == 3
    assert disk.read_bytes()[:512] == bytes(512)
    r = boot(disk, safe=True)
    assert r["got"] == REFUSE


def test_a_new_begin_unmakes_the_old_copy_first(boot, stock, tmp_path):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    boot(disk, _send_all(st))
    r = boot(disk, _send_all(st)[:3], safe=True)                    # BEGIN and two sectors, then the cut
    assert r["got"] == REFUSE and disk.read_bytes()[:512] == bytes(512)


def test_out_of_order_and_a_resend_of_the_last_sector(boot, stock, tmp_path):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    begin = msg(1, 2, struct.pack(">II", len(st), zlib.crc32(st)))
    w = [msg(2, 3, struct.pack(">I", o) + st[o:o + 512]) for o in (0, 512, 512, 2048, 0)]
    r = boot(disk, [begin] + w + [msg(3, 1)])
    sts = [(x["status"], struct.unpack(">I", x["data"][:4])[0]) for x in r["replies"][1:6]]
    assert sts == [(0, 512), (0, 1024), (0, 1024), (1, 1024), (1, 1024)]
    assert struct.unpack(">6I", r["replies"][-1]["data"])[1:3] == (2, 1024)   # INFO: receiving, next 1,024


def test_a_resume_within_one_boot(boot, stock, tmp_path):
    st, stream = stock
    disk = tmp_path / "disk.bin"
    half = (len(st) // 2) & ~511
    msgs = _send_all(st, skip_end=True)[:1 + half // 512]
    msgs += [msg(5, 1)] + _send_all(st, start=half)
    r = boot(disk, msgs, safe=True)
    info = struct.unpack(">6I", r["replies"][1 + half // 512]["data"])
    assert info[1:3] == (2, half)
    assert (r["got"], r["out"]) == (STREAM_LEN, stream)


@pytest.mark.parametrize("fail_at", [0, 1, 600, 1176])
def test_a_failed_write_never_leaves_a_header(boot, stock, tmp_path, fail_at):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    r = boot(disk, _send_all(st), write_fail_at=fail_at, safe=True)
    assert any(x["status"] == 3 for x in r["replies"])
    assert r["got"] == REFUSE and disk.read_bytes()[:512] == bytes(512)


def test_forget_and_other_channels(boot, stock, tmp_path):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    boot(disk, _send_all(st))
    r = boot(disk, [msg(4, 5), msg(5, 1), msg(6, 77)], safe=True)
    assert [x["status"] for x in r["replies"]] == [0, 0, 2]
    assert struct.unpack(">6I", r["replies"][1]["data"])[1] == 0
    assert r["got"] == REFUSE


def test_nothing_is_written_while_erase_mod_data_runs(boot, stock, tmp_path):
    st, _ = stock
    disk = tmp_path / "disk.bin"
    r = boot(disk, _send_all(st), locked=1, safe=True)
    assert {x["status"] for x in r["replies"]} == {4} and r["got"] == REFUSE
    assert not disk.read_bytes().strip(b"\0")


def test_the_cli_frames_as_the_c_and_refuses_anything_but_stock(tmp_path):
    """scripts/stock7_cli.py (the User's route for a build the page does not offer): the same 8-in-7 as the C side,
    stock's section accepted, any other file refused before a MIDI port is opened"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("stock7_cli", ROOT / "scripts" / "stock7_cli.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    data = bytes(range(256)) * 3
    assert cli.pack7(data) == _pack7(data) and cli.unpack7(cli.pack7(data)) == data
    assert (cli.LEN, cli.CRC) == (STORED_LEN, STORED_CRC)
    assert len(cli.section7(STOCK_ZIP)) == STORED_LEN
    bad = tmp_path / "other.syx"
    bad.write_bytes(b"\xF0\x00\xF7")
    with pytest.raises(BaseException):
        cli.section7(bad)
