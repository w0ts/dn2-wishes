/**
 * The builder's install flow (the User, 2026-11-25: "wishes does not recommend to flash multitone. we force it"; "we
 * dont offer to flash wishes, only to drive+"; "Remove it now"), in a real headless Chrome
 * (scripts/web_cdp.mjs) against the laid-out site, with a PRETEND Digitone II made in the page: a fake Web MIDI whose
 * ports answer Ping/SoftwareVersion and, as asked, Multitone's 7D 03 receiver (INFO, SLOT, BEGIN, WRITE, END, PICK).
 * Nothing opens a MIDI port; the browser is never granted MIDI.
 *
 *   node scripts/web_builder_install_check.mjs SITE_URL
 *
 *   Multitone present: the build goes into a slot (byte for byte, its CRC read back) and is picked; no installer.
 *   Multitone absent: the installer mounts with the step 1 stock file (blocked while no stage 1 is cleared); after the
 *   DN2 restarts with Multitone, the build goes into a slot and is picked.
 * Prints one JSON report and exits 1 if a check fails, 2 if there is no Chrome.
 */
import { findChrome, openChrome, sleep } from "./web_cdp.mjs";

const base = process.argv[2];
const checks = [];
const check = (name, ok, detail = "") => checks.push({ name, ok: !!ok, detail: String(detail) });
const chrome = findChrome();
if (!base || !chrome) {
  console.log(JSON.stringify({ skip: !base ? "usage: SITE_URL" : "no Chrome", checks }));
  process.exit(2);
}

// the pretend DN2 and its Web MIDI, installed before the page's own scripts
const FAKE = `(() => {
  const be = (v) => [(v >>> 24) & 255, (v >>> 16) & 255, (v >>> 8) & 255, v & 255];
  const g32 = (b, i) => ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0;
  const ascii = (s) => Array.from(s, (c) => c.charCodeAt(0));
  const D = { mode: "none", slots: new Map(), pick: 0, rx: null, plugged: false, log: [] };
  const msgL = new Set(), stateL = new Set();
  const port = (id, extra) => Object.assign({ id, name: "Digitone II", get state() { return D.plugged ? "connected" : "disconnected"; },
    connection: "open", open: async () => {}, close: async () => {} }, extra);
  const reply = (b) => setTimeout(() => msgL.forEach((f) => f({ data: Uint8Array.from(b) })), 2);
  const input = port("in", { addEventListener(t, f) { if (t === "midimessage") msgL.add(f); }, removeEventListener(t, f) { msgL.delete(f); },
    set onmidimessage(f) { if (f) msgL.add(f); } });
  function rx7d03(b) {
    const W = window.MultitoneFw;
    const q = W.unpack7(b.subarray(6, b.length - 1)), cmd = q[2], a = q.subarray(3);
    let st = 0, data = [];
    if (cmd === 1) data = [1, D.rx ? 1 : 0, D.rx ? D.rx.slot : 0, 0, D.pick, 0, 0, 0, 63, 0, 0].flatMap(be);
    else if (cmd === 7) data = new Array(128).fill(0);
    else if (cmd === 2) { D.rx = { slot: g32(a, 0), len: g32(a, 4), crc: g32(a, 8), name: String.fromCharCode(...a.subarray(16, 48)).replace(/\\0+$/, ""), buf: new Uint8Array(g32(a, 4)) }; }
    else if (cmd === 3) { const off = g32(a, 0), d = a.subarray(4); D.rx.buf.set(d, off); data = be(off + d.length); }
    else if (cmd === 4) { const c = W.crc32(D.rx.buf); data = be(c); D.slots.set(D.rx.slot, { name: D.rx.name, len: D.rx.len, crc: c, sent: D.rx.crc }); D.rx = null; }
    else if (cmd === 5) { D.pick = g32(a, 0); }
    else st = 2;
    D.log.push(cmd);
    reply([...W.HEADER, ...W.pack7([q[0], q[1], cmd | 0x80, st, ...data]), 0xF7]);
  }
  const output = port("out", { send(raw) {
    const b = Uint8Array.from(raw);
    if (b[4] === 0x10 && window.MultitoneFlash) {
      const F = window.MultitoneFlash, q = F.parse(b);
      let p = null;
      if (q.op === 0x01) p = [0x2B, 3, 0x50, 0x51, 0x52, ...ascii("Digitone II"), 0];
      if (q.op === 0x02) p = [...ascii("0062"), 0, ...ascii("1.12"), 0];
      if (p) reply([0xF0, 0, 0x20, 0x3C, 0x10, 0, ...F.encode87([0, 1, q.seq >> 8, q.seq & 255, q.op | 0x80, ...p]), 0xF7]);
    } else if (b[4] === 0x7D && b[5] === 0x03 && D.mode === "mt") rx7d03(b);
  } });
  const access = { sysexEnabled: true,
    get inputs() { return new Map(D.plugged ? [["in", input]] : []); }, get outputs() { return new Map(D.plugged ? [["out", output]] : []); },
    addEventListener(t, f) { if (t === "statechange") stateL.add(f); }, removeEventListener(t, f) { stateL.delete(f); } };
  const fire = () => { stateL.forEach((f) => f({ port: input })); stateL.forEach((f) => f({ port: output })); };
  D.plug = (mode) => { D.mode = mode; D.plugged = true; fire(); };
  D.reboot = async (mode) => { D.plugged = false; fire(); await new Promise((r) => setTimeout(r, 300)); D.mode = mode; D.plugged = true; fire(); };
  window.__dn2 = D;
  Object.defineProperty(navigator, "requestMIDIAccess", { value: async () => access, configurable: true });
  Object.defineProperty(navigator, "permissions", { value: { query: async () => ({ state: "granted" }) }, configurable: true });
  window.confirm = () => true;
  // a synthetic Digitone II OS file holding an ELE3 container (as Multitone's web_mt_check.mjs makes one)
  window.__syx = () => {
    const size = 4000, c = new Uint8Array(size);
    c.set([0x45, 0x4C, 0x45, 0x33, ...be(52)], 0); c.set(ascii("0062"), 0x08); c.set(ascii("1.12"), 0x13); c.set(be(2), 0x1C);
    [5, 3].forEach((id, k) => c.set([...be(id), ...be(0x100 + k * 0x200), ...be(0x200), ...be(0)], 0x20 + k * 16));
    for (let i = 0x100; i < size; i++) c[i] = (i * 7919) & 0xFF;
    const stream = new Uint8Array(8 + size); stream.set([...be(size), ...be(0)], 0); stream.set(c, 8);
    const count = Math.floor(stream.length / 101) + 1, padded = new Uint8Array(count * 101); padded.set(stream);
    const three = (v) => [(v >> 14) & 0x7F, (v >> 7) & 0x7F, v & 0x7F];
    const marker = (kind) => [0xF0, 0x00, 0x20, 0x3C, 0x15, 0x00, 0x7F, kind, 0x10, 0, 1, 114, ...three(count), 0xF7];
    const out = [...marker(1)];
    for (let k = 0; k < count; k++) {
      const cum = 114 + k, block = 1 + (cum >> 7);
      const body = [0x00, 0x20, 0x3C, 0x15, 0x00, 0x7E, (block >> 7) & 0x7F, block & 0x7F, cum & 0x7F];
      const chunk = padded.subarray(k * 101, (k + 1) * 101);
      for (let i = 0; i < 101; i += 7) { const gg = chunk.subarray(i, i + 7); let hi = 0; gg.forEach((x, n) => { if (x & 0x80) hi |= 1 << (6 - n); }); body.push(hi, ...Array.from(gg, (x) => x & 0x7F)); }
      let acc = 0; for (let i = 0; i < 119; i++) acc += body[6 + i] ^ ((0x10 + i) & 0xFF);
      body.push((0x10 + acc) & 0x7F); out.push(0xF0, ...body, 0xF7);
    }
    out.push(...marker(2));
    return { syx: Uint8Array.from(out), container: c };
  };
})();`;

// a pretend cleared build, as done() leaves it, handed to the install flow
const BUILT = `(async () => {
  const { syx } = window.__syx();
  const got = await hex(syx);
  built = { syx, got, r: { release: "9.9-check", file: "check.syx", sha256: got }, rec: { sha256: got, gates: { boot: "PASS" } }, stock: null };
  iDraw();
  return true;
})()`;
const st = (k) => `(document.querySelector('#iSteps li[data-k=${k}]').dataset.st || '')`;
const shown = (k) => `!document.querySelector('#iSteps li[data-k=${k}]').hidden`;

let b = null;
try {
  b = await openChrome(chrome);
  await b.send("Page.addScriptToEvaluateOnNewDocument", { source: FAKE });

  // -- Multitone present: into a slot, picked --
  await b.navigate(base + "builder.html");
  check("the install section, no flash section", await b.waitFor("!document.querySelector('#installSec').hidden && !document.querySelector('#flashSec')", 4000));
  await b.evaluate("window.__dn2.plug('mt')");
  check("Multitone answers: its step done, no installer", await b.waitFor(`${st("mt")} === 'done' && !${shown("mtinst")} && document.querySelector('#mtInstall').childElementCount === 0`, 6000), await b.evaluate(st("mt")));
  check("Install Wishes waits for a cleared build", await b.evaluate("document.querySelector('#iGo').disabled"));
  await b.evaluate(BUILT);
  check("... then opens", await b.waitFor("!document.querySelector('#iGo').disabled", 2000));
  await b.click("#iGo");
  const okA = await b.waitFor(`${st("pick")} === 'done'`, 15000);
  const dA = await b.evaluate("(() => { const s = window.__dn2.slots.get(1); const f = window.MultitoneFw.checkFirmware(window.__syx().syx); return { s, pick: window.__dn2.pick, crc: f.crc, len: f.len }; })()");
  check("into slot 1, the checked container byte for byte (its CRC read back), then PICK 1", okA && dA.s && dA.s.crc === dA.crc && dA.s.sent === dA.crc && dA.s.len === dA.len && dA.pick === 1 && /^Wishes v9\.9-check$/.test(dA.s.name), JSON.stringify(dA));
  check("never the OS update: no OsUpgrade message sent", await b.evaluate("!window.__dn2.log.includes(0x50)"));

  // -- Multitone absent: the installer with the step 1 stock file, then the DN2 restarts with Multitone --
  await b.navigate(base + "builder.html");
  await b.waitFor("!document.querySelector('#installSec').hidden", 4000);
  await b.evaluate("(() => { files.dn2 = new File([new Uint8Array([1, 2, 3, 4])], 'Digitone_II_OS1.12.syx'); return true; })()");
  await b.evaluate("window.__dn2.plug('none')");
  check("no Multitone: its step failed, Install Multitone shown", await b.waitFor(`${st("mt")} === 'fail' && ${shown("mtinst")}`, 8000), await b.evaluate(st("mt")));
  check("the installer mounts with the step 1 file (not asked twice)", await b.waitFor("/Digitone_II_OS1\\.12\\.syx/.test((document.querySelector('#mtInstall [data-r=sname]') || {}).textContent || '')", 4000));
  check("no cleared Multitone build yet: blocked", await b.waitFor("/no cleared Multitone build/.test(document.querySelector('#iState').textContent)", 3000), await b.evaluate("document.querySelector('#iState').textContent"));
  await b.evaluate(BUILT);
  check("Install Wishes stays off without Multitone", await b.evaluate("document.querySelector('#iGo').disabled"));
  await b.evaluate("window.__dn2.reboot('mt')");
  check("after the restart Multitone answers: Multitone and Restart done", await b.waitFor(`${st("mt")} === 'done' && ${st("back")} === 'done'`, 8000), await b.evaluate(`${st("mt")} + ' ' + ${st("back")}`));
  await b.waitFor("!document.querySelector('#iGo').disabled", 3000);
  await b.click("#iGo");
  check("... then into a slot and picked", await b.waitFor(`${st("pick")} === 'done'`, 15000) && await b.evaluate("window.__dn2.pick === 1 && window.__dn2.slots.has(1)"));

  await sleep(200);
  check("no uncaught error", b.errors.length === 0, b.errors.join(" | "));
} catch (e) {
  check("the run", false, e instanceof Error ? e.message : String(e));
} finally {
  if (b) await b.close();
}
console.log(JSON.stringify({ base, checks }, null, 1));
process.exit(checks.some((c) => !c.ok) ? 1 : 0);
