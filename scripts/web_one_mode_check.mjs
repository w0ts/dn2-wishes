/**
 * The Wishes site in its one mode (the User, 2026-11-25: "Remove it now"; "we will release everything at once"): Wishes
 * is never flashed, it goes into a Multitone slot. In a real headless Chrome (scripts/web_cdp.mjs) on the laid-out site:
 *
 *   node scripts/web_one_mode_check.mjs BASE_URL
 *
 *   builder.html  the Install section; no Flash section, no flasher of its own, no OS update code loaded
 *   manager.html  the Firmwares tab first (Multitone's manager: Send to the +Drive only, no Flash target)
 *   samples.html  sends to the Manager's Samples tab
 *   every page    no box and no tab for Multitone, no wishes-flash.js
 * Prints one JSON report and exits 1 if a check fails, 2 if there is no Chrome.
 */
import { findChrome, openChrome } from "./web_cdp.mjs";

const base = process.argv[2];
const checks = [];
const check = (name, ok, detail = "") => checks.push({ name, ok: !!ok, detail: String(detail) });
const chrome = findChrome();
if (!base || !chrome) {
  console.log(JSON.stringify({ skip: !chrome ? "no Chrome" : "usage: BASE_URL", checks }));
  process.exit(2);
}
const PAGES = ["about.html", "builder.html", "manager.html", "samples.html", "presets.html", "help.html"];
const PROBE = `(async () => {
  const mgr = !!document.getElementById("manager");
  for (let i = 0; i < 80 && mgr && !document.querySelector(".mtab"); i++) await new Promise((r) => setTimeout(r, 50));
  for (let i = 0; i < 40 && mgr && !document.querySelector("#mtPanel .mfl"); i++) await new Promise((r) => setTimeout(r, 50));
  return {
    page: location.pathname.split("/").pop(),
    mgr,
    tabs: [...document.querySelectorAll(".mtab")].map((a) => a.dataset.panel).join(","),
    sel: document.querySelector(".mtab[aria-selected=true]")?.dataset.panel || "",
    box: document.querySelectorAll(".mt-box, [data-mt-box]").length,
    navTab: !!document.querySelector('nav.site a[href*="multitone" i]'),
    flashJs: [...document.scripts].some((s) => /wishes-flash\\.js$/.test(s.src)),
    install: !!document.querySelector("#installSec") && !document.querySelector("#installSec").hidden,
    flashSec: !!document.querySelector("#flashSec"),
    osUpdate: typeof window.WishesFlash !== "undefined",
  };
})()`;

let b = null;
try {
  b = await openChrome(chrome);
  for (const page of PAGES) {
    await b.navigate(base + page);
    const r = await b.evaluate(PROBE);
    check(`${page}: no box, no Multitone tab, no wishes-flash.js`, r.box === 0 && !r.navTab && !r.flashJs, JSON.stringify(r));
    if (page === "builder.html") check("builder.html: Install; no Flash section, no OS update code", r.install && !r.flashSec && !r.osUpdate, JSON.stringify(r));
    if (page === "manager.html") check("manager.html: the Firmwares tab first", r.tabs.startsWith("firmware,"), r.tabs);
    if (page === "samples.html") check("samples.html: sends to the Manager's Samples tab", r.page === "manager.html" && r.sel === "samples", JSON.stringify(r));
  }
  await b.navigate(base + "manager.html");
  await b.click(".mtab[data-panel=firmware]");
  const fw = await b.waitFor("!!document.querySelector('#mtPanel.mfl') && document.querySelector('#mtPanel [data-r=tFlashBox]').hidden && !document.querySelector('#mtPanel [data-r=tDriveBox]').hidden", 4000);
  check("the Firmwares tab: Send to the +Drive only, no Flash target", fw);
  check("no uncaught error", b.errors.length === 0, b.errors.join(" | "));
} catch (e) {
  check("the run", false, e instanceof Error ? e.message : String(e));
} finally {
  if (b) await b.close();
}
console.log(JSON.stringify({ base, checks }, null, 1));
process.exit(checks.some((c) => !c.ok) ? 1 : 0);
