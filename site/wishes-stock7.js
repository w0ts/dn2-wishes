/* SPDX-License-Identifier: AGPL-3.0-or-later
 * The builder's "stock sound for SAFE MODE" step (docs/design/system/safe-mode-stock-dsp.md): after a flash from the page, the
 * page sends Elektron's stock Digitone II OS 1.12 DSP program (section 7, exactly as Elektron's .syx stores it, read
 * from the User's own stock file by the build's worker) to the +Drive, once, over the Wishes channel
 * F0 00 20 3C 7D 02 (csrc/safemode/stock7rx.c). In SAFE MODE the unit then starts that program, so SAFE MODE has
 * sound. The DN2 itself takes only stock 1.12's section (its length and CRC-32 are built into the firmware), reads
 * every sector back before it marks the copy good, and never uses a half-sent copy.
 *
 *   request  F0 00 20 3C 7D 02 <8-in-7 of: u16 seq, u8 cmd, args> F7
 *   reply    F0 00 20 3C 7D 02 <8-in-7 of: u16 seq, u8 cmd|0x80, u8 status, data> F7
 *   1 INFO  -> proto, state (0 none, 1 a stock copy there, 2 receiving), next offset, length, CRC, sector
 *   2 BEGIN u32 length, u32 CRC     3 WRITE u32 offset, 512 B     4 END -> u32 CRC read back     5 FORGET
 * Status: 0 ok, 1 refused (order, length, CRC), 2 unknown command, 3 a +Drive error, 4 no +Drive or ERASE MOD DATA.
 * Shared by builder.html and the tests (node: test/test_web_stock7.py).
 */
"use strict";
(function (root) {
  const HEADER = [0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x02];
  const CMD = { INFO: 1, BEGIN: 2, WRITE: 3, END: 4, FORGET: 5 };
  const C = {
    LEN: 602076,               // stock 1.12's section 7 as stored (csrc/safemode/stock7.h S7_STORED_LEN)
    CRC: 0x0A87E630,           // its CRC-32 (zlib's)
    SECTOR: 512,
    INFO_TIMEOUT_MS: 2000,
    WRITE_TIMEOUT_MS: 3000,    // one +Drive sector write
    END_TIMEOUT_MS: 20000,     // the DN2 reads all 1,176 sectors back
    TRIES: 4,                  // per message (a lost request or reply: the DN2 takes the last sector again)
  };

  function pack7(src) {
    const out = [];
    for (let j = 0; j < src.length; j += 7) {
      let top = 0;
      const n = Math.min(7, src.length - j);
      for (let k = 0; k < n; k++) if (src[j + k] & 0x80) top |= 0x40 >> k;
      out.push(top);
      for (let k = 0; k < n; k++) out.push(src[j + k] & 0x7F);
    }
    return out;
  }
  function unpack7(src) {
    const out = [];
    for (let i = 0; i < src.length; i += 8) {
      const top = src[i];
      for (let k = 0; k < 7 && i + 1 + k < src.length; k++) out.push(src[i + 1 + k] | ((top & (0x40 >> k)) ? 0x80 : 0));
    }
    return Uint8Array.from(out);
  }
  const TABLE = (() => {
    const t = new Uint32Array(256);
    for (let n = 0; n < 256; n++) {
      let c = n;
      for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
      t[n] = c >>> 0;
    }
    return t;
  })();
  /** zlib's CRC-32 */
  function crc32(data) {
    let c = 0xFFFFFFFF;
    for (let i = 0; i < data.length; i++) c = TABLE[(c ^ data[i]) & 0xFF] ^ (c >>> 8);
    return (c ^ 0xFFFFFFFF) >>> 0;
  }
  const be32 = (v) => [(v >>> 24) & 0xFF, (v >>> 16) & 0xFF, (v >>> 8) & 0xFF, v & 0xFF];
  const get32 = (b, i) => ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0;

  function message(seq, cmd, args) {
    return Uint8Array.from([...HEADER, ...pack7([(seq >> 8) & 0xFF, seq & 0xFF, cmd, ...args]), 0xF7]);
  }
  /** -> {seq, cmd, status, data} for one of our replies, else null */
  function parse(bytes) {
    if (!bytes || bytes.length < 8 || bytes[bytes.length - 1] !== 0xF7) return null;
    for (let k = 0; k < 6; k++) if (bytes[k] !== HEADER[k]) return null;
    const b = unpack7(bytes.subarray(6, bytes.length - 1));
    if (b.length < 4 || !(b[2] & 0x80)) return null;
    return { seq: (b[0] << 8) | b[1], cmd: b[2] & 0x7F, status: b[3], data: b.subarray(4) };
  }
  /** the section the page is about to send: stock 1.12's, or nothing */
  function check(stored) {
    const errors = [];
    if (!(stored instanceof Uint8Array)) errors.push("no stock section 7");
    else {
      if (stored.length !== C.LEN) errors.push(`section 7 is ${stored.length} B, not stock 1.12's ${C.LEN}`);
      else if (crc32(stored) !== C.CRC) errors.push("section 7 is not stock 1.12's (CRC)");
    }
    return { ok: !errors.length, errors };
  }
  class Stock7Error extends Error {
    constructor(code, message) { super(message); this.code = code; }
  }

  /** The session. opts: send(bytes), log(text), progress(done, total), setTimeout/clearTimeout and C's values.
   *  Feed every incoming 7D 02 message to receive(). */
  function createSender(opts) {
    const o = Object.assign({}, C, opts);
    const setT = o.setTimeout || ((f, ms) => setTimeout(f, ms));
    const clearT = o.clearTimeout || ((t) => clearTimeout(t));
    const log = o.log || (() => {});
    const progress = o.progress || (() => {});
    let seq = 0, pending = null, aborted = false;

    function settle(ok, v) {
      const p = pending; if (!p) return;
      pending = null; clearT(p.timer); ok ? p.resolve(v) : p.reject(v);
    }
    function once(cmd, args, ms) {
      seq = (seq + 1) & 0xFFFF;
      const s = seq;
      return new Promise((resolve, reject) => {
        pending = { seq: s, cmd, resolve, reject,
          timer: setT(() => settle(false, new Stock7Error("timeout", `no answer to command ${cmd} in ${ms} ms`)), ms) };
        try { o.send(message(s, cmd, args)); } catch (e) { settle(false, new Stock7Error("send", "the MIDI port refused the message")); }
      });
    }
    async function request(cmd, args, ms, tries = o.TRIES) {
      for (let k = 1; ; k++) {
        if (aborted) throw new Stock7Error("aborted", "stopped");
        try { return await once(cmd, args, ms); } catch (e) {
          if (e.code !== "timeout" || k >= tries) throw e;
          log(`${e.message}: sent again (${k + 1}/${tries})`);
        }
      }
    }
    function receive(bytes) {
      const r = parse(bytes);
      if (r && pending && r.seq === pending.seq && r.cmd === pending.cmd) settle(true, r);
    }
    /** -> {proto, state, next, len, crc, sector}; Stock7Error "nochannel" when the firmware has no 7D 02 */
    async function info(tries = 1) {
      let r;
      try { r = await request(CMD.INFO, [], o.INFO_TIMEOUT_MS, tries); } catch (e) {
        if (e.code === "timeout") throw new Stock7Error("nochannel", "the Digitone II did not answer the Wishes stock-DSP channel (a firmware without it, or not started yet)");
        throw e;
      }
      if (r.status !== 0) throw new Stock7Error("device", `the DN2 answered INFO with status ${r.status}` + (r.status === 4 ? " (no +Drive, or ERASE MOD DATA running)" : ""));
      const d = r.data;
      return { proto: get32(d, 0), state: get32(d, 4), next: get32(d, 8), len: get32(d, 12), crc: get32(d, 16), sector: get32(d, 20) };
    }
    /** sends STORED (stock 1.12's section 7) whole, header last on the DN2. -> {crc} */
    async function install(stored, from = 0) {
      const c = check(stored);
      if (!c.ok) throw new Stock7Error("input", c.errors.join("; "));
      aborted = false;
      const i = await info(o.TRIES);
      if (i.len !== C.LEN || i.crc !== C.CRC) throw new Stock7Error("device", "this firmware expects another section 7: not sent");
      let off = 0;
      if (i.state === 2 && from > 0 && i.next === from) { off = from; log(`resuming at ${off}`); }
      else {
        const b = await request(CMD.BEGIN, [...be32(C.LEN), ...be32(C.CRC)], o.WRITE_TIMEOUT_MS);
        if (b.status !== 0) throw new Stock7Error("device", `BEGIN refused (status ${b.status})`);
      }
      progress(off, C.LEN);
      while (off < C.LEN) {
        const n = Math.min(C.SECTOR, C.LEN - off);
        const w = await request(CMD.WRITE, [...be32(off), ...stored.subarray(off, off + n)], o.WRITE_TIMEOUT_MS);
        const next = get32(w.data, 0);
        if (w.status !== 0 || next !== off + n) throw new Stock7Error("device", `WRITE at ${off} answered status ${w.status}, next ${next}`);
        off = next;
        progress(off, C.LEN);
      }
      const e = await request(CMD.END, [], o.END_TIMEOUT_MS, 1);
      const got = get32(e.data, 0);
      if (e.status !== 0) throw new Stock7Error("device", `END: the copy read back is not stock's (status ${e.status}, CRC ${got.toString(16)}); not used`);
      log(`the DN2 read the copy back: CRC ${got.toString(16).padStart(8, "0")} (stock 1.12's)`);
      return { crc: got };
    }
    function abort() { aborted = true; settle(false, new Stock7Error("aborted", "stopped")); }
    function portLost() { aborted = true; settle(false, new Stock7Error("lost", "the MIDI port disconnected")); }
    return { info, install, abort, portLost, receive };
  }

  const api = { C, CMD, HEADER, pack7, unpack7, crc32, message, parse, check, createSender, Stock7Error };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.WishesStock7 = api;
})(typeof self !== "undefined" ? self : this);
