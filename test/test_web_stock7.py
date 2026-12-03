"""The builder's stock sound for SAFE MODE (site/wishes-stock7.js, wired in site/builder.html; the DN2's
side csrc/safemode/stock7rx.c, tested in test_stock7.py). Under node, against a played DN2 that answers as
stock7rx.c does (in order, the last sector again, header last): the whole section arrives byte for byte, lost
requests and lost replies are sent again without a gap or a double, a firmware without the channel is told apart,
and anything but stock 1.12's section 7 is refused before a byte is sent. The framing is the C's (8-in-7, the
same bit order as test_stock7.py's packer)."""

from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

import pytest

from .test_stock7 import STOCK_ZIP, _pack7, msg   # the same stock file and the C side's framing

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "site"

NODE = r"""
const S = require(process.argv[2]);
const fs = require("fs");
const stored = new Uint8Array(fs.readFileSync(process.argv[3]));
const out = {};
function device({ drop = () => false, channel = true } = {}) {
  // stock7rx.c as a model: BEGIN zeroes the header, WRITE in order (the last sector again), END checks the CRC
  const d = { img: new Uint8Array(S.C.LEN), next: 0, on: false, header: false, sent: [], writes: 0 };
  d.handle = (bytes, reply) => {
    d.sent.push(Array.from(bytes.slice(0, 6)));
    if (!channel) return;
    const b = S.unpack7(bytes.subarray(6, bytes.length - 1));
    const seq = (b[0] << 8) | b[1], cmd = b[2];
    const g = (i) => ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0;
    let st = 0, data = [];
    const be = (v) => [(v >>> 24) & 255, (v >>> 16) & 255, (v >>> 8) & 255, v & 255];
    if (cmd === 1) data = [...be(1), ...be(d.header ? 1 : d.on ? 2 : 0), ...be(d.next), ...be(S.C.LEN), ...be(S.C.CRC), ...be(0x5EE800)];
    else if (cmd === 2) { d.on = g(3) === S.C.LEN && g(7) === S.C.CRC; d.header = false; d.next = 0; st = d.on ? 0 : 1; }
    else if (cmd === 3) {
      const at = g(3), k = b.length - 7, again = d.next >= 512 && at === d.next - 512;
      if (!d.on || (at !== d.next && !again) || k !== Math.min(512, S.C.LEN - at)) st = 1;
      else { d.img.set(b.subarray(7), at); d.writes++; if (!again) d.next = at + k; }
      data = be(d.next);
    } else if (cmd === 4) {
      const crc = S.crc32(d.img);
      st = d.on && d.next === S.C.LEN && crc === S.C.CRC ? 0 : 3; d.header = st === 0; d.on = false; data = be(crc);
    }
    const body = [b[0], b[1], cmd | 0x80, st, ...data];
    if (drop(cmd, d)) return;
    reply(Uint8Array.from([...S.HEADER, ...S.pack7(body), 0xF7]));
  };
  return d;
}
function sender(d, o = {}) {
  let s;
  s = S.createSender(Object.assign({ send: (b) => d.handle(b, (r) => setImmediate(() => s.receive(r))),
    INFO_TIMEOUT_MS: 30, WRITE_TIMEOUT_MS: 30, END_TIMEOUT_MS: 30 }, o));
  return s;
}
(async () => {
  out.crc = S.crc32(stored).toString(16);
  out.check = S.check(stored).ok;
  const bad = stored.slice(); bad[100] ^= 1;
  out.check_bad = S.check(bad).ok;
  out.check_short = S.check(stored.subarray(0, 1000)).ok;
  out.pack = Array.from(S.pack7([0x80, 1, 0xFF, 2, 3, 4, 5, 0x81]));
  out.msg = Array.from(S.message(0x1234, 2, [1, 2, 0x90]));
  // a clean send
  let d = device();
  let r = await sender(d).install(stored);
  out.clean = { crc: r.crc.toString(16), equal: Buffer.compare(Buffer.from(d.img), Buffer.from(stored)) === 0, header: d.header,
                writes: d.writes, headers: [...new Set(d.sent.map(h => h.join(",")))] };
  // every 97th WRITE reply lost (the sector already written): sent again, taken again, no gap, no double
  let n = 0;
  d = device({ drop: (cmd) => cmd === 3 && (++n % 97 === 0) });
  r = await sender(d).install(stored);
  out.lost = { equal: Buffer.compare(Buffer.from(d.img), Buffer.from(stored)) === 0, header: d.header };
  // a firmware without the channel
  d = device({ channel: false });
  try { await sender(d).install(stored); out.nochannel = "sent"; } catch (e) { out.nochannel = e.code; out.nochannel_sent = d.sent.length; }
  // not stock's: refused before any message
  d = device();
  try { await sender(d).install(bad); out.refused = "sent"; } catch (e) { out.refused = e.code; out.refused_sent = d.sent.length; }
  // already there
  d = device(); await sender(d).install(stored);
  out.info = await sender(d).info();
  console.log(JSON.stringify(out));
})().catch((e) => { console.log(JSON.stringify({ error: String(e && e.stack || e) })); });
"""


@pytest.fixture(scope="module")
def report(tmp_path_factory):
    if STOCK_ZIP is None:
        pytest.skip("no stock 1.12 image in 00_Resources")
    node = shutil.which("node")
    if not node:                                   # (as test_js_platform.py: the farm has no node)
        pytest.skip("node is not on PATH; the page's module cannot be run")
    import sys
    import zipfile
    sys.path.insert(0, str(ROOT / "src"))
    from dnfw.firmware.load import load
    d = tmp_path_factory.mktemp("web_stock7")
    st = next(s for s in load(zipfile.ZipFile(STOCK_ZIP).read("Digitone_II_OS1.12.syx")).container.sections
              if s.id == 7).stored
    (d / "s7.bin").write_bytes(st)
    (d / "t.js").write_text(NODE)
    r = subprocess.run([node, str(d / "t.js"), str(WEB / "wishes-stock7.js"), str(d / "s7.bin")], capture_output=True,
                       text=True, timeout=600, check=True)
    rep = json.loads(r.stdout.strip().splitlines()[-1])
    assert "error" not in rep, rep.get("error")
    return rep


def test_the_constants_and_the_checks(report):
    assert report["crc"] == "a87e630" and report["check"] is True
    assert report["check_bad"] is False and report["check_short"] is False


def test_the_framing_is_the_c_sides(report):
    assert bytes(report["pack"]) == _pack7(bytes([0x80, 1, 0xFF, 2, 3, 4, 5, 0x81]))
    assert bytes(report["msg"]) == msg(0x1234, 2, bytes([1, 2, 0x90]))


def test_a_whole_send_arrives_byte_for_byte_on_our_channel_only(report):
    c = report["clean"]
    assert c["equal"] and c["header"] and c["crc"] == "a87e630" and c["writes"] == 1176
    assert c["headers"] == ["240,0,32,60,125,2"]


def test_lost_replies_are_sent_again_without_a_gap(report):
    assert report["lost"] == {"equal": True, "header": True}


def test_no_channel_and_not_stock(report):
    assert report["nochannel"] == "nochannel" and report["nochannel_sent"] == 4      # INFO, tried 4 times
    assert report["refused"] == "input" and report["refused_sent"] == 0
    assert report["info"]["state"] == 1 and report["info"]["sector"] == 0x5EE800


def test_the_builder_no_longer_sends_it():
    """the builder's flash is Multitone's flasher now (third_party/multitone): the SAFE MODE send that followed the
    builder's own flash is not on the page; the module and its protocol stay checked above"""
    page = (WEB / "builder.html").read_text(encoding="utf-8")
    assert "wishes-stock7.js" not in page and "WishesStock7" not in page
    assert "wishes-stock7.js" not in (ROOT / "scripts" / "make_site.sh").read_text()
