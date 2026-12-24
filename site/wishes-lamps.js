/* SPDX-License-Identifier: AGPL-3.0-or-later
 * wishes-lamps.js: the builder page's lamp step (the User, 2026-12-20: "Installer step, all lamps"; ours first in the
 * order; a dead lamp that is not ours is deleted only on a yes, one by one). After Wishes is in its slot and picked,
 * the page offers the release's lamps as a checklist (Q7 of plugins.md 12: the user can decline, or untick some), then
 * restarts the DN2 into it, installs the lamps ticked (wishes.json's row: "lamps", "lamp_abi", scripts/wishes_lamps.py),
 * restarts once more and shows what the power-on made of each. From 2.0 every lamp is an ABI lamp (format 2, base key
 * 0, the lamp ABI it needs at +40): it loads on every Wishes whose lamp ABI has its major and at least its minor. The lamp code is Multitone's
 * shared component (mt/multitone-lamps.js: the sample link, plan, apply, verify); the restart is its receiver's
 * RESTART (multitone-fw.js restart, as scripts/mt_cli.py restart), or the user's hands when it is refused.
 *
 *   WishesLamps.fetchLamps(row, base, sha) -> {files: {id: bytes}, lamps, abi}; throws when a file is not the one listed
 *   WishesLamps.run(ctx) -> {rows, declined}; ctx: {row, base, sha(buf), conn, mt(), step(k, st, text),
 *                                   bar(what, n, total, note), log(text), ask(text) -> Promise<bool>, show(rows, notes),
 *                                   restartFirst, choose(lamps) -> Promise<[id] | null> (the checklist; null: declined;
 *                                   none given: every lamp)}
 */
"use strict";
(function (root) {
  const ML = () => globalThis.MultitoneLamps;     // mt/multitone-lamps.js, loaded before this file
  const T = { DOWN_MS: 90000, DOWN_HAND_MS: 600000, UP_MS: 120000, WISHES_MS: 90000, POLL_MS: 1000, RETRY_MS: 2000 };
  const RETRY_STATES = new Set([2, 3, 4, 8]);    // the +Drive refused the read, not a lamp, a CRC, not read: send again
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  /** the release's lamp files, each checked before anything is sent: its sha256 (the row's), a whole lamp file of its
   *  id, an ABI lamp needing the row's lamp_abi */
  async function fetchLamps(row, base, sha) {
    const L = ML().DN2Lamps, abi = String(row.lamp_abi || ""), files = {};
    if (!/^[1-9]\d*\.\d+$/.test(abi)) throw new Error(`this build's lamps name no lamp ABI (${abi || "none"})`);
    for (const e of row.lamps) {
      const r = await fetch(base + e.file, { cache: "no-cache" });
      if (!r.ok) throw new Error(`${e.name || e.id}: ${e.file} ${r.status}`);
      const b = new Uint8Array(await r.arrayBuffer()), h = L.read(b);
      if ((await sha(b)) !== e.sha256) throw new Error(`${e.name || e.id}: not the file listed (sha256)`);
      if (h.bad) throw new Error(`${e.name || e.id}: ${h.bad}`);
      if (h.id !== e.id || h.abi !== abi) throw new Error(`${e.name || e.id}: the file is ${h.id} ${h.abi ? `needing lamp ABI ${h.abi}` : `for base ${L.hex(h.key)}`}, the row says ${e.id} for lamp ABI ${abi}`);
      files[e.id] = b;
    }
    return { files, abi, lamps: row.lamps.map((e) => ({ id: e.id, name: e.name, bytes: e.bytes })) };
  }

  async function until(test, ms) {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) { if (test()) return true; await sleep(T.POLL_MS); }
    return test();
  }

  // the port's drops, counted from the connection's own events: a restart takes the DN2's port away for only about
  // 0.3 s (measured 2026-12-24), shorter than one poll, so a poll of `connected` alone missed it and the page asked for
  // off and on after the DN2 had already restarted
  const seen = new WeakMap();
  function drops(conn) {
    let s = seen.get(conn);
    if (!s) {
      s = { n: 0 };
      seen.set(conn, s);
      if (typeof conn.on === "function") conn.on((st) => { if (!st.connected) s.n++; });
    }
    return s;
  }

  /** the DN2 restarted: RESTART first, the user's hands when it is refused; then its port goes and comes back */
  async function cycle(ctx, k) {
    let r = { ok: false, why: "no Multitone receiver" };
    const watch = drops(ctx.conn), n0 = watch.n, gone = () => !ctx.conn.connected || watch.n > n0;
    const mt = ctx.mt();
    if (mt && ctx.conn.connected) r = await mt.restart();
    ctx.log(r.ok ? "RESTART: the DN2 restarts in 200 ms" : `RESTART not taken (${r.why}): switch the DN2 off and on`);
    ctx.bar(r.ok ? "The DN2 restarts" : "Switch the DN2 off and on", 0, 0,
      r.ok ? "Wait: its port goes and comes back (about 30 to 45 s)." : `The page could not restart it (${r.why}). Switch it off, then on; the page waits.`);
    ctx.step(k, "on", r.ok ? "restarting" : "switch the DN2 off and on");
    let down = await until(gone, r.ok ? T.DOWN_MS : T.DOWN_HAND_MS);
    if (!down && r.ok) {      // RESTART answered but the DN2 stayed up (2.0, after the lamps are written: 2026-12-24)
      ctx.log("the DN2 did not restart by itself: switch the DN2 off and on");
      ctx.bar("Switch the DN2 off and on", 0, 0, "It did not restart by itself. Switch it off, then on; the page waits.");
      ctx.step(k, "on", "switch the DN2 off and on");
      down = await until(gone, T.DOWN_HAND_MS);
    }
    if (!down) throw new Error("the DN2 was not switched off and on");
    ctx.bar("Waiting for the DN2", 0, 0, "Its port comes back when it has started.");
    if (!(await until(() => ctx.conn.connected, T.UP_MS))) throw new Error("the DN2's port did not come back in 2 minutes: connect it, then Install the lamps");
  }

  /** a sample link on the connection's port and LAMPS STATUS through it, once Wishes answers -> {link, sum, recs, off} */
  async function wishes(ctx) {
    const t0 = Date.now();
    let last = "";
    while (Date.now() - t0 < T.WISHES_MS) {
      const p = ctx.conn.ports;
      if (p) {
        const link = ML().createLink({ send: (b) => p.output.send(b) });
        const on = (e) => link.receive(e.data);
        p.input.addEventListener("midimessage", on);
        const off = () => p.input.removeEventListener("midimessage", on);
        try {
          const st = await ML().readStatus(link);
          // just after a power-on Wishes answers before it has read its lamp library: key 0, no lamps (lamps.c's
          // smp_lamps_key, smp_lib_lamps); taken as read, the page deleted nothing and found nothing (2026-12-24)
          if (!(st.sum.key >>> 0)) { off(); last = "the DN2 has not read its lamps yet"; await sleep(T.RETRY_MS); continue; }
          return { link, off, ...st };
        } catch (e) {
          off();
          if (e.code === "device" && e.status === 2) throw new Error("the DN2 does not run Wishes 2.0 (no LAMPS STATUS): the slot did not start; hold STOP at power-on for stock, then install again");
          last = e.message;
        }
      }
      await sleep(T.RETRY_MS);
    }
    throw new Error(`Wishes did not answer LAMPS STATUS in ${T.WISHES_MS / 1000} s${last ? ` (${last})` : ""}`);
  }

  function progressOf(ctx) {
    return (n, total) => ctx.bar(`Sending the lamps · ${total ? Math.floor(100 * n / total) : 0} %`, n, total,
      `${n.toLocaleString("en-US")} of ${total.toLocaleString("en-US")} bytes. Keep the DN2 connected.`);
  }

  async function installOnce(ctx, release, files) {
    let st = await wishes(ctx);
    try {
      let p = ML().plan(st.sum, st.recs, release);
      if (p.error === "unlisted") {                 // lamps changed since its power-on: they show after a restart
        st.off(); await cycle(ctx, "lamps"); st = await wishes(ctx);
        p = ML().plan(st.sum, st.recs, release);
      }
      if (p.error) throw new Error(p.text);
      ctx.step("lamps", "on", `${p.send.length} to send`);
      const out = await ML().apply(st.link, p, files, { log: ctx.log, ask: ctx.ask, progress: progressOf(ctx) });
      ctx.step("lamps", "done", `${out.sent.length} sent${out.deleted.length ? `, ${out.deleted.length} deleted` : ""}`);
      return out;
    } finally { st.off(); }
  }

  /** after the check's restart: lamps refused for a reason a new send can mend are sent again, once */
  async function mend(ctx, release, files, st, rows) {
    const bad = rows.filter((r) => !r.ok && r.k !== undefined && RETRY_STATES.has(st.recs.find((x) => x.k === r.k).state));
    if (!bad.length) return rows;
    ctx.log(`sent again: ${bad.map((r) => r.name).join(", ")}`);
    const again = { drop: bad.map((r) => st.recs.find((x) => x.k === r.k)), dead: [], others: [], need: 0,
      send: release.lamps.filter((l) => bad.some((r) => r.id === l.id)) };
    await ML().apply(st.link, again, files, { log: ctx.log, progress: progressOf(ctx) });
    st.off();
    await cycle(ctx, "check");
    const st2 = await wishes(ctx);
    try { return ML().verify(st2.sum, st2.recs, release); } finally { st2.off(); }
  }

  async function run(ctx) {
    const row = ctx.row;
    if (!row || !Array.isArray(row.lamps) || !row.lamps.length) {
      ctx.step("lamps", "done", "no lamps listed for this build");
      return { rows: [] };
    }
    const offer = row.lamps.map((e) => ({ id: e.id, name: e.name || e.id, bytes: e.bytes, info: e.info || null }));
    const picked = ctx.choose ? await ctx.choose(offer) : offer.map((e) => e.id);
    const ids = new Set(picked || []);
    if (!ids.size) {
      ctx.step("lamps", "done", "declined");
      return { rows: [], declined: true };
    }
    const chosen = { ...row, lamps: row.lamps.filter((e) => ids.has(e.id)) };
    ctx.bar("Reading the lamps", 0, 0, "Each file is checked before anything is sent.");
    const { files, abi, lamps } = await fetchLamps(chosen, ctx.base, ctx.sha);
    const release = { abi, lamps };
    if (ctx.restartFirst) await cycle(ctx, "boot");
    ctx.step("boot", "on", "waiting for Wishes");
    ctx.bar("Waiting for Wishes", 0, 0, "Wishes answers LAMPS STATUS once it has started.");
    (await wishes(ctx)).off();
    ctx.step("boot", "done");
    await installOnce(ctx, release, files);
    await cycle(ctx, "check");
    const st = await wishes(ctx);
    let rows;
    try { rows = await mend(ctx, release, files, st, ML().verify(st.sum, st.recs, release)); } finally { st.off(); }
    const ok = rows.every((r) => r.ok);
    ctx.step("check", ok ? "done" : "fail", ok ? `${rows.length} lamps in` : `${rows.filter((r) => !r.ok).length} refused`);
    ctx.show(rows, chosen.lamps.filter((e) => e.info).map((e) => ({ name: e.name || e.id, ...e.info })));
    return { rows, declined: false };
  }

  const api = { fetchLamps, run, T };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.WishesLamps = api;
})(typeof self !== "undefined" ? self : this);
