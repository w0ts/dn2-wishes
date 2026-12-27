/**
 * The builder page's lamp step (site/wishes-lamps.js on Multitone's mt/multitone-lamps.js) in node, no browser, no port:
 * a model DN2 behind a model connection. RESTART drops its port and brings it back; a power-on reads the library (only
 * lamps of the running base are accepted); the sample link answers LAMPS STATUS, BEGIN / WRITE / END, DELETE and ORDER as
 * csrc/sampler/lamps.c and lib.c do.
 *
 *   node scripts/web_lamps_step_check.mjs
 *
 * Checks: after PICK the page restarts the DN2, waits for Wishes, deletes our old lamps, asks about a dead lamp not ours
 * (one by one), sends every lamp, restarts and shows each accepted; RESTART refused -> the user's hands (the page waits
 * for the port to go and come back); a file that is not the one listed stops before anything is sent; a DN2 that does
 * not run Wishes 2.0 stops with a plain reason; a lamp that fails its CRC at the check's power-on is sent again once.
 * (ABI 1.0, 2026-12-22) the lamps are ABI lamps (format 2, key 0, the lamp ABI at +40); the model DN2 accepts a lamp whose
 * ABI it fits (state 10 otherwise, 5 for an old keyed lamp); the checklist: some lamps unticked, or all declined.
 * (2026-12-25, several Wishes versions) the ABI must be the DN2's exactly; a lamp of another ABI is another Wishes' and is
 * kept, never asked about; MT_LAMPS runs it on Multitone's claude/lamps21 component (or the pin once it moves).
 * Prints one JSON report and exits 1 if a check fails.
 *
 * MT_LAMPS=path/to/multitone-lamps.js runs it on another copy of Multitone's component (a change not yet in the pin).
 */
import { createRequire } from "node:module";
import crypto from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
globalThis.MultitoneLamps = require(process.env.MT_LAMPS || path.join(ROOT, "third_party", "multitone", "site", "multitone-lamps.js"));
const W = require(path.join(ROOT, "site", "wishes-lamps.js"));
Object.assign(W.T, { DOWN_MS: 400, DOWN_HAND_MS: 600, UP_MS: 600, WISHES_MS: 600, POLL_MS: 5, RETRY_MS: 10 });
const M = globalThis.MultitoneLamps, L = M.DN2Lamps;
const checks = [];
const check = (name, ok, detail = "") => checks.push({ name, ok: !!ok, detail: String(detail) });
const KEY = 0x89e6be3e, OLD = 0x8a423132, ABI = "1.0";
const abiWord = (a) => { const [x, y] = a.split(".").map(Number); return (x << 16 | y) >>> 0; };
const u32 = (v) => [v & 255, (v >>> 8) & 255, (v >>> 16) & 255, (v >>> 24) & 255];
const le16 = (p, o) => p[o] | p[o + 1] << 8, le32 = (p, o) => (p[o] | p[o + 1] << 8 | p[o + 2] << 16 | p[o + 3] << 24) >>> 0;
const sha = async (b) => crypto.createHash("sha256").update(b).digest("hex");

/** a lamp file (dnfw.waverider.lamp.pack's header): NEED "X.Y" an ABI lamp (format 2, key 0), a number a keyed one */
function lampFile(id, need, n = 900) {
  const body = Buffer.from(Array.from({ length: n }, (_, i) => (i * 13 + id.length) & 255)), head = Buffer.alloc(64);
  const abi = typeof need === "string";
  head.writeUInt32LE(0x504D4C57, 0); head.writeUInt16LE(abi ? 2 : 1, 4); head.writeUInt16LE(64, 6); head.write(id, 8, "latin1");
  head.writeUInt16LE(0, 16); head.writeUInt16LE(3, 18); head.write(id.toUpperCase().slice(0, 12), 20, "latin1");
  head.writeUInt32LE(abi ? 0 : need >>> 0, 36); head.writeUInt32LE(abi ? abiWord(need) : 0, 40); head.writeUInt32LE(64 + n, 44);
  head.writeUInt32LE(L.crc32(body), 48); head.writeUInt32LE(L.crc32(head.subarray(0, 52)), 52);
  return new Uint8Array(Buffer.concat([head, body]));
}

/** the DN2: its library ({k, data, order}), the base it runs and its lamp ABI, whether it runs Wishes 2.0, RESTART's answer */
function dn2({ lib = [], key = KEY, abi = ABI, wishes = true, restart = 0, corrupt = null, stay = [], late = 0, blip = false } = {}) {
  const d = { lib, key, abi, wishes, restart, corrupt, stay, late, blip, watchers: [], recs: [], next: 900, open: null, deleted: [], up: true, listeners: new Set(), boots: 0 };
  function boot() {                       // the power-on: lamps.c reads the library; ABI lamps it fits, keyed ones of its base
    d.boots++;
    d.recs = d.lib.map((e) => {
      const h = L.read(e.data), bad = d.corrupt && d.corrupt.boot === d.boots && h.id === d.corrupt.id;
      const ok = h.abi ? L.fits(h.abi, d.abi) : h.key === d.key;
      return { k: e.k, state: bad ? 4 : ok ? 0 : h.abi ? 10 : 5, id: h.id, name: h.name, key: h.key, abi: h.abi, bytes: e.data.length, order: e.order };
    }).sort((a, b) => a.order - b.order || a.k - b.k);
    d.listed = d.lib.length;
    d.lateLeft = d.late;                  // the first LATE summaries after a power-on: the library not read yet
  }
  boot();
  const reply = (seq, cmd, status, payload = []) => {
    const body = [(seq >> 8) & 255, seq & 255, cmd | 0x80, status, ...payload], out = [];
    for (let i = 0; i < body.length; i += 7) {
      const g = body.slice(i, i + 7); let h = 0;
      g.forEach((b, j) => { if (b & 0x80) h |= 1 << (6 - j); });
      out.push(h, ...g.map((b) => b & 0x7F));
    }
    const data = Uint8Array.from([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01, ...out, 0xF7]);
    queueMicrotask(() => d.listeners.forEach((f) => f({ data })));
  };
  function onLink(bytes) {
    if (!d.up) return;
    const r = M.parseReply(bytes);
    if (!r) return;
    const seq = r.seq, cmd = r.cmd, p = [r.status, ...r.payload];
    if (!d.wishes) return reply(seq, cmd, 2);
    if (cmd === 84) {
      if (p[0] === 0 && d.lateLeft > 0) { d.lateLeft--; return reply(seq, cmd, 0, [...u32(0), 0, 0, 0, 0, 0, 0, ...u32(0), 2, 0, ...u32(abiWord(d.abi))]); }
      if (p[0] === 0) return reply(seq, cmd, 0, [...u32(d.key), 0, 0, 0, 0, d.recs.length, 0, ...u32(1000), 2, d.lib.length - d.listed + d.recs.length, ...u32(abiWord(d.abi))]);
      const x = d.recs[p[1]], q = new Uint8Array(52), dv = new DataView(q.buffer);
      dv.setUint16(0, x.k, true); q[2] = x.state; q[3] = 1; q[4] = x.state <= 1 ? 1 : 0; dv.setUint16(8, 3, true); dv.setUint32(12, x.order, true);
      [...x.id].forEach((c, i) => { q[16 + i] = c.charCodeAt(0); }); [...x.name].forEach((c, i) => { q[24 + i] = c.charCodeAt(0); });
      dv.setUint32(36, x.key, true); dv.setUint32(40, x.bytes, true); dv.setUint32(48, x.abi ? abiWord(x.abi) : 0, true);
      return reply(seq, cmd, 0, [...q]);
    }
    if (cmd === 22) { const k = le16(p, 0); d.deleted.push(k); d.lib = d.lib.filter((e) => e.k !== k); d.listed--; return reply(seq, cmd, 0); }
    if (cmd === 18) { if (d.lib.length >= 32) return reply(seq, cmd, 2); d.open = { k: d.next++, n: le32(p, 0), data: [] }; return reply(seq, cmd, 0, [...u32(d.open.k), 0, 0, 0, 0]); }
    if (cmd === 19) { d.open.data.push(...p.slice(4)); return reply(seq, cmd, 0, u32(d.open.data.length)); }
    if (cmd === 20) {
      const o = d.open; d.open = null;
      if (o.data.length !== o.n || le32(p, 0) !== L.adler(Uint8Array.from(o.data))) return reply(seq, cmd, 1);
      d.lib.push({ k: o.k, data: Uint8Array.from(o.data), order: 0 });
      return reply(seq, cmd, 0, u32(o.k));
    }
    if (cmd === 85) { const e = d.lib.find((x) => x.k === le16(p, 0)); if (e) e.order = le32(p, 2); return reply(seq, cmd, 0); }
    return reply(seq, cmd, 2);
  }
  const input = { addEventListener: (_t, f) => d.listeners.add(f), removeEventListener: (_t, f) => d.listeners.delete(f) };
  const tell = (up) => d.watchers.forEach((f) => f({ connected: up }));
  const conn = { get connected() { return d.up; }, get ports() { return d.up ? { input, output: { send: onLink } } : null; },
    on(f) { d.watchers.push(f); if (d.up) f({ connected: true }); } };
  // BLIP: the port goes and comes back within the same tick, never seen by a poll (the DN2: about 0.3 s, 2026-12-24)
  const powerCycle = () => { d.up = false; tell(false); if (d.blip) { boot(); d.up = true; tell(true); return; } setTimeout(() => { boot(); d.up = true; tell(true); }, 50); };
  const mt = { restart: async () => {
    if (d.restart !== 0) return { ok: false, status: d.restart, why: "this firmware has no RESTART" };
    d.restarts = (d.restarts || 0) + 1;
    if ((d.stay || []).includes(d.restarts)) return { ok: true, status: 0, why: "" };   // answered, but it stays up
    setTimeout(powerCycle, 20);
    return { ok: true, status: 0, why: "" };
  } };
  return { d, conn, mt, powerCycle };
}

function ctxOf(dev, row, extra = {}) {
  const log = [], steps = {}, asked = [];
  return {
    logs: log, steps, asked, shown: null,
    row, base: "", sha, conn: dev.conn, mt: () => dev.mt, restartFirst: true,
    step: (k, st, text) => { steps[k] = st; }, bar: () => {}, log: (t) => log.push(t),
    ask: async (t) => { asked.push(t); return false; }, show(rows, notes) { this.shown = { rows, notes }; }, ...extra,
  };
}

const files = { wishes: lampFile("wishes", ABI, 1500), md: lampFile("md", ABI, 800) };
const urls = {};
globalThis.fetch = async (u) => ({ ok: !!urls[u], status: urls[u] ? 200 : 404, arrayBuffer: async () => urls[u].buffer.slice(0) });
let rowN = 0;
async function rowOf(fs = files, abi = ABI) {
  const dir = `v2-${++rowN}`;
  const lamps = [];
  for (const [id, b] of Object.entries(fs)) {
    urls[`${dir}/lamps/${id}.lamp`] = b;
    lamps.push({ id, name: id.toUpperCase(), file: `${dir}/lamps/${id}.lamp`, sha256: await sha(b), bytes: b.length, version: "0.3",
      ...(id === "md" ? { info: { notes: "a notice", license: "AGPL-3.0-or-later", source: "https://example.invalid" } } : {}) });
  }
  return { release: "2.0.0", lamp_abi: abi, lamps };
}

async function main() {
  const row = await rowOf();
  {
    const dev = dn2({ lib: [{ k: 3, data: lampFile("wishes", OLD), order: 0 }, { k: 4, data: lampFile("terra", OLD), order: 1 },
      { k: 5, data: lampFile("mine", ABI), order: 0 }, { k: 6, data: lampFile("newer", "1.4"), order: 2 }] });
    const ctx = ctxOf(dev, row);
    const r = await W.run(ctx);
    check("after PICK: restart, our old lamp deleted, every lamp sent, restart, each accepted",
      r.rows.length === 2 && r.rows.every((x) => x.ok) && dev.d.deleted.includes(3) && dev.d.boots === 3, JSON.stringify(r.rows) + " boots " + dev.d.boots);
    check("a dead lamp not ours (another base): asked, kept on no; a lamp of another lamp ABI (another Wishes'): kept, never asked",
      ctx.asked.length === 1 && /TERRA/.test(ctx.asked[0]) && !dev.d.deleted.includes(4) && !dev.d.deleted.includes(6), ctx.asked.join("|"));
    const ours = dev.d.recs.filter((x) => x.id === "wishes" || x.id === "md").map((x) => x.order), mine = dev.d.recs.find((x) => x.id === "mine");
    check("ours first in the order", ours.join() === "0,1" && mine.order >= 2, JSON.stringify(dev.d.recs.map((x) => [x.id, x.order])));
    check("the steps are shown, the notices passed on", ctx.steps.boot === "done" && ctx.steps.lamps === "done" && ctx.steps.check === "done"
      && ctx.shown.notes.length === 1 && ctx.shown.notes[0].name === "MD");
  }
  {
    const dev = dn2({ restart: 2 });
    const ctx = ctxOf(dev, row);
    setTimeout(() => dev.powerCycle(), 60);           // the user's hands, for the first restart
    setTimeout(() => dev.powerCycle(), 300);          // ... and the second
    const r = await W.run(ctx);
    check("RESTART refused: the page waits for the user's off and on", r.rows.every((x) => x.ok) && ctx.logs.some((t) => /switch the DN2 off and on/.test(t)), ctx.logs.join("|"));
  }
  {
    const dev = dn2({ lib: [{ k: 3, data: lampFile("wishes", OLD), order: 0 }], late: 3 });   // read too early after each power-on
    const ctx = ctxOf(dev, row);
    const r = await W.run(ctx);
    check("just after a power-on the library is not read yet: the page waits, deletes our old lamp, then checks",
      r.rows.length === 2 && r.rows.every((x) => x.ok) && dev.d.deleted.includes(3) && ctx.steps.check === "done",
      JSON.stringify(r.rows) + " deleted " + JSON.stringify(dev.d.deleted));
  }
  {
    const dev = dn2({ lib: [{ k: 3, data: lampFile("wishes", OLD), order: 0 }], blip: true });   // each restart shorter than a poll
    const ctx = ctxOf(dev, row);
    const r = await W.run(ctx);
    check("a restart whose port drop is shorter than a poll: the page sees it (no off and on asked), then checks",
      r.rows.length === 2 && r.rows.every((x) => x.ok) && dev.d.restarts === 2 && !ctx.logs.some((l) => /switch the DN2 off and on/.test(l)),
      JSON.stringify(r.rows) + " restarts " + dev.d.restarts + " " + JSON.stringify(ctx.logs.slice(-6)));
  }
  {
    const dev = dn2({ stay: [2] });                   // the restart after the lamps is answered, but the DN2 stays up
    const ctx = ctxOf(dev, row);
    const log = ctx.log;
    ctx.log = (t) => { log(t); if (/did not restart by itself/.test(t)) setTimeout(() => dev.powerCycle(), 30); };   // the user's hands
    const r = await W.run(ctx);
    check("RESTART answered but the DN2 stays up: the page asks for off and on, then checks",
      r.rows.length === 2 && r.rows.every((x) => x.ok) && ctx.steps.check === "done" && ctx.logs.some((t) => /did not restart by itself/.test(t)),
      JSON.stringify(r.rows) + " " + ctx.logs.join("|"));
  }
  {
    const bad = await rowOf();
    bad.lamps[1].sha256 = "0".repeat(64);
    const dev = dn2();
    let err = null;
    try { await W.run(ctxOf(dev, bad)); } catch (e) { err = e; }
    check("a file not the one listed: stops before anything is sent", err && /not the file listed/.test(err.message) && dev.d.boots === 1, err && err.message);
    const other = await rowOf({ wishes: lampFile("wishes", OLD) });
    let err2 = null;
    try { await W.run(ctxOf(dn2(), other)); } catch (e) { err2 = e; }
    check("a keyed file: stops before anything is sent", err2 && /for base 0x8a423132/.test(err2.message), err2 && err2.message);
    const minor = await rowOf({ wishes: lampFile("wishes", "1.1") });
    let err3 = null;
    try { await W.run(ctxOf(dn2(), minor)); } catch (e) { err3 = e; }
    check("a file for another lamp ABI than the row's: stops", err3 && /needing lamp ABI 1\.1/.test(err3.message), err3 && err3.message);
  }
  {
    let err = null;
    try { await W.run(ctxOf(dn2({ wishes: false }), row)); } catch (e) { err = e; }
    check("not Wishes 2.0: a plain reason", err && /does not run Wishes 2.0/.test(err.message), err && err.message);
    let err2 = null;
    const old = dn2({ abi: "0.22" });
    try { await W.run(ctxOf(old, row)); } catch (e) { err2 = e; }
    check("a Wishes of another lamp ABI: refused, nothing sent", err2 && /runs lamp ABI 0\.22, these lamps need 1\.0/.test(err2.message)
      && !old.d.lib.length, err2 && err2.message);
    let err3 = null;
    const newer = dn2({ abi: "1.3", key: OLD });
    try { await W.run(ctxOf(newer, row)); } catch (e) { err3 = e; }
    check("a later 1.x Wishes (lamp ABI 1.3): refused, nothing sent (the exact ABI: the User, 2026-12-25)",
      err3 && /runs lamp ABI 1\.3, these lamps need 1\.0/.test(err3.message) && !newer.d.lib.length, err3 && err3.message);
    const same = dn2({ abi: "1.0", key: OLD });
    const r4 = await W.run(ctxOf(same, row));
    check("a Wishes of the same lamp ABI and another base key: the lamps go in", r4.rows.length === 2 && r4.rows.every((x) => x.ok), JSON.stringify(r4.rows));
  }
  {
    const dev = dn2({ corrupt: { boot: 3, id: "md" } });
    const r = await W.run(ctxOf(dev, row));
    check("a CRC failure at the check: sent again once, then accepted", r.rows.every((x) => x.ok) && dev.d.boots === 4, `${JSON.stringify(r.rows)} boots ${dev.d.boots}`);
  }
  {
    const r = await W.run(ctxOf(dn2(), { release: "1.1.0" }));
    check("a build without lamps: the step says so", r.rows.length === 0);
  }
  {
    const dev = dn2();
    const offered = [];
    const ctx = ctxOf(dev, row, { choose: async (l) => { offered.push(...l.map((x) => x.id)); return ["md"]; } });
    const r = await W.run(ctx);
    check("the checklist: every lamp offered, only the ticked one sent", offered.join() === "wishes,md" && r.rows.length === 1
      && r.rows[0].id === "md" && r.rows[0].ok && dev.d.lib.length === 1, JSON.stringify(r.rows));
    const dev2 = dn2();
    const r2 = await W.run(ctxOf(dev2, row, { choose: async () => null }));
    check("the checklist declined: nothing sent, no restart", r2.declined && r2.rows.length === 0 && dev2.d.boots === 1 && !dev2.d.lib.length);
  }
}

main().catch((e) => check("ran", false, e.stack)).finally(() => {
  const bad = checks.filter((c) => !c.ok);
  console.log(JSON.stringify({ ok: !bad.length, checks }, null, 1));
  process.exit(bad.length ? 1 : 0);
});
