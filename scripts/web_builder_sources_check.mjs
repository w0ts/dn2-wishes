/**
 * The builder's source entries (the User, 2026-12-04: "add the option, with a warning to build from main, and
 * branches"), in a real headless Chrome (scripts/web_cdp.mjs) against a laid-out site whose wishes/src/sources.json
 * lists at least one source (scripts/source_bundles.py):
 *
 *   node scripts/web_builder_sources_check.mjs SITE_URL
 *
 *   the select: the releases first and the default (or, with none, a first entry that picks nothing), then one
 *   "<branch> (not cleared)" entry a source; picking a source shows the red banner's warning and a NOT CLEARED card;
 *   a source build's result (handed to the page's own done(), no Pyodide run) says NOT CLEARED with the build's
 *   sha256, keeps Save off and is kept for the slot install; picking the first entry again takes the warning away.
 * Prints one JSON report and exits 1 if a check fails, 2 if there is no Chrome.
 */
import { findChrome, openChrome } from "./web_cdp.mjs";

const base = process.argv[2];
const checks = [];
const check = (name, ok, detail = "") => checks.push({ name, ok: !!ok, detail: String(detail) });
const chrome = findChrome();
if (!base || !chrome) {
  console.log(JSON.stringify({ skip: !base ? "usage: SITE_URL" : "no Chrome", checks }));
  process.exit(2);
}

const STATE = `(() => {
  const sel = document.querySelector("#ver"), b = document.querySelector("#testBanner");
  return { opts: [...sel.options].map((o) => ({ v: o.value, t: o.textContent, d: o.disabled })), value: sel.value,
    rowHidden: document.querySelector("#verRow").hidden, banner: b.hidden ? "" : b.textContent,
    card: document.querySelector("#release").textContent.replace(/\\s+/g, " ").trim(),
    src: document.querySelector("#src").textContent, save: document.querySelector("#save").disabled,
    state: document.querySelector("#state").textContent, result: document.querySelector("#result").textContent.replace(/\\s+/g, " ").trim() };
})()`;
const pick = (v) => `(() => { const s = document.querySelector("#ver"); s.value = ${JSON.stringify(v)}; s.dispatchEvent(new Event("change")); return s.value; })()`;

let b = null;
try {
  b = await openChrome(chrome);
  await b.navigate(base + "builder.html");
  await b.waitFor("[...document.querySelectorAll('#ver option')].some((o) => o.value.startsWith('src:'))", 8000);
  const s0 = await b.evaluate(STATE);
  const srcOpts = s0.opts.filter((o) => o.v.startsWith("src:"));
  const first = s0.opts.findIndex((o) => o.v.startsWith("src:"));
  check("the select lists the sources, each '<branch> (not cleared)'", srcOpts.length > 0 && !s0.rowHidden
    && srcOpts.every((o) => o.t === `${o.v.slice(4)} (not cleared)`), JSON.stringify(s0.opts));
  check("the sources come after every release", first > 0 && s0.opts.slice(first).every((o) => o.v.startsWith("src:")), JSON.stringify(s0.opts));
  check("a source is never the default", !s0.value.startsWith("src:")
    && (s0.opts[0].d || s0.value === s0.opts[0].v), JSON.stringify({ value: s0.value, first: s0.opts[0] }));
  check("no source warning before one is picked", !s0.banner.startsWith("NOT CLEARED"), s0.banner);

  await b.evaluate(pick(srcOpts[0].v));
  await b.waitFor("document.querySelector('#release').textContent.includes('NOT CLEARED')", 3000);
  const s1 = await b.evaluate(STATE);
  const branch = srcOpts[0].v.slice(4);
  check("picking a source shows the warning in the banner", s1.banner.startsWith(`NOT CLEARED: this build comes from the source of ${branch} at `)
    && s1.banner.includes("It never ran the release gate: it may not boot, and it may harm the instrument.")
    && s1.banner.includes("The page installs it into a Multitone slot only, never as the OS: no Save."), s1.banner);
  check("its card says NOT CLEARED, its commit and no gate", s1.card.includes("NOT CLEARED") && /commit\s*[0-9a-f]{40}/.test(s1.card)
    && s1.card.includes("none ran on this build"), s1.card);
  check("the line under the title names the source", s1.src.includes(`${branch} at `) && s1.src.includes("not cleared"), s1.src);
  check("Save is off", s1.save, String(s1.save));

  const got = await b.evaluate(`(async () => {
    const syx = new Uint8Array([0xF0, 1, 2, 3, 0xF7]);
    await done(syx, release, null, 1, null);
    return { built: !!built && built.r === release, got: built && built.got };
  })()`);
  const s2 = await b.evaluate(STATE);
  check("a source build: NOT CLEARED with its sha256, no Save", s2.state === "NOT CLEARED" && s2.save
    && s2.result.includes(`Built from ${branch} `) && s2.result.includes("NOT CLEARED: no gate ran on this file")
    && s2.result.includes(got.got || "?") && s2.result.includes("not cleared"), JSON.stringify({ s2, got }));
  check("... and is kept for the slot install only", got.built, JSON.stringify(got));
  check("no 'cleared file, byte for byte' verdict for it", !s2.result.includes("The cleared file, byte for byte"), s2.result);

  await b.evaluate(pick(s0.opts[0].d ? srcOpts[0].v : s0.opts[0].v));
  if (!s0.opts[0].d) {
    const s3 = await b.evaluate(STATE);
    check("back on the release: the source warning goes", !s3.banner.startsWith("NOT CLEARED") && !s3.card.startsWith(`Wishes ${branch}`), s3.banner);
  }
  check("no uncaught error", b.errors.length === 0, b.errors.join(" | "));
} catch (e) {
  check("the run", false, e instanceof Error ? e.message : String(e));
} finally {
  if (b) await b.close();
}
console.log(JSON.stringify({ base, checks }, null, 1));
process.exit(checks.some((c) => !c.ok) ? 1 : 0);
