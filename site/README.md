# Wishes sample import (browser)

`index.html` (+ `wishes.css`, the look it shares with the builder) is the whole tool: one page, no server, no packages. It does what
`tools/dn2samples.py send` does, with a window: pick the Digitone II's MIDI ports, drop or
browse WAVs, see which slot each goes to and how much memory is used, sent and left, and
send them over USB (SysEx, sample link 4; firmware v0.22 or later).

- **Run it:** open `index.html` in Chrome or Edge (from disk works), or host it on any
  static site (GitHub Pages from a public repo). Allow MIDI with SysEx when asked.
- **What a send does:** your samples on the instrument are replaced by the list, in its
  order (SAMP 1, 2, ...); recordings stay. The samples go to the +Drive, then into the DSP,
  and load at every power-on.
- **Memory:** 368 MB for yours when the instrument's power-on RAM check passed, else 96 MB
  (`docs/design/sampling/sampler.md`, "400 MB, and a RAM check"). The 32 MB recordings area is skipped.
- `test/test_web_tool.py` runs the page's core under node and checks it builds the same
  image and SysEx as `dn2samples.py`, byte for byte.

## Icon

The page carries its own favicon (embedded in `index.html`, so it shows even when the
file is opened on its own). `icons/` holds the same mark for a desktop shortcut:

- **Windows:** right-click the desktop, **New > Shortcut**, point it at Chrome or Edge with
  the page, e.g. `"C:\Program Files\Google\Chrome\Application\chrome.exe" --app="file:///C:/path/to/site/index.html"`,
  then **Properties > Change Icon...** and pick `icons/wishes.ico`.
- `icons/wishes-512.png` and `icons/wishes-180.png` for anything else (macOS, a
  home-screen icon).

# Wishes builder (browser)

`builder.html` (+ `builder-worker.js`, `wishes-verdict.js`, `wishes.css`, Multitone's components in `mt/`) builds Wishes for
Digitone II OS 1.12 in the browser (Pyodide 0.27.7, numpy, lzma), from the user's own
Elektron files, by the command line's route: `tools/patcher/dn2patch.build(..., noboot=True)`,
which takes the DSP image the 1.12 build reads (`DT2_SECTIONS`) from the DN2 file itself.

**One build per release, nothing to choose** (the User, 2026-11-19: "we don't have any
customisation anymore, on purpose, everything fits"). The page has three steps, and two optional ones (4, 5):

1. **Stock files (.syx or .zip):** only the files the release's build reads (its `inputs`: today the
   Digitone II OS 1.12, Digitakt II OS 1.17/1.16, Machinedrum UW OS 1.63 and Monomachine
   OS 1.32B), remembered in the browser.
2. **Build:** one button. A release picker shows only when wishes.json lists more than one
   release (newest first). The release's box shows its file, sha256, gate verdict and room left
   (DSP upload, USB image).
   **Save** (under Build) **appears only when the build's sha256 is the one the release's
   gate record clears** (`wishes-verdict.js`); otherwise the page says "not the cleared file; do
   not flash" and shows both hashes.
3. **Install** (the User, 2026-11-25: "wishes does not recommend to flash multitone. we force it"; "we dont
   offer to flash wishes, only to drive+"): Wishes is never flashed. Steps with states: Connect (Multitone's
   connection, `mt/multitone-midi.js`), Multitone (7D 03 INFO, `mt/multitone-fw.js`), then the build into a +Drive slot
   (a slot named "Wishes ..." again, else the first free one) and PICK. Without Multitone: Install Multitone first, with
   Multitone's installer (`mt/multitone-install.js`) handed the step 1 stock file (it is not asked twice; blocked while
   `mt/multitone.json` lists no cleared stage 1), then Restart (the DN2 comes back with Multitone), then the slot and
   PICK. Checked with a pretend DN2 in the page (`scripts/web_builder_install_check.mjs`).

No release published (no `wishes/wishes.json`, or an empty list): the page says "No release
published yet." in a plain note. Any other load error (a bad response, bad JSON, rows it cannot
build) stays a red error.

**Source entries** (the User, 2026-12-04: "add the option, with a warning to build from main, and branches"; the
branches pushed to GitHub): after the releases, the Release picker lists "main (not cleared)" and one
"<branch> (not cleared)" a branch on GitHub (`wishes/src/sources.json`). Releases stay first and the default; with no
release, the picker's first entry picks nothing. Picking a source shows the red banner: "NOT CLEARED: this build comes
from the source of <branch> at <commit>. It never ran the release gate: it may not boot, and it may harm the
instrument. The page installs it into a Multitone slot only, never as the OS: no Save." Its build is never saved
(`wishes-verdict.js` `verdictSource`: no cleared sha256 exists); the result shows its own sha256 as "not cleared",
and Install asks again with the warning, then sends it into a slot with the note "NOT CLEARED <commit> <branch>" (the
slot of an earlier source build, else a free one; a release's slot only as the last choice).

- **Source bundles:** `python3 scripts/source_bundles.py OUTDIR [--ref REF ...]` zips each branch's own code from git
  (src/dnfw, csrc, dn2patch.py, noboot.py; no Elektron file, nothing built) into `OUTDIR/src/<branch>/code-<sha>.zip`
  and writes `OUTDIR/src/sources.json` afresh (a deleted branch goes); `--check OUTDIR` refuses any row that carries
  a sha256, a gate or a test mark. A site.json build step runs both in the workflow (not in a preview).
  Checked: `test/test_wishes_sources.py`, in Chrome `scripts/web_builder_sources_check.mjs`.

- **Bundle:** `python scripts/web_bundle.py --wishes BUILD.syx RELEASE wishes`
  (`DN2_OS112`, `DN2_STOCK_DIR` name Elektron's files) refuses a build without a CLEARED
  `BUILD.syx.gate.json`, rebuilds it the browser's way, then from the zip alone in a clean
  interpreter, and writes the release's row at the top of `wishes/wishes.json` (one build:
  `release, mod_version, os, file, sha256, gate, zip, zip_sha256, inputs, dn2_sha256, budgets`),
  `wishes/vRELEASE/code-<sha>.zip` and the record's verdicts (no paths). The saved file is
  `DN2wishes_vRELEASE.syx`. `--uncleared-test` runs the same pipeline with `"gate": null` (no
  Save; never published).
- **Publish:** `.github/workflows/wishes-pages.yml`, on a push to main, a branch deleted on GitHub, a push to any
  other branch (through `wishes-sources.yml`: the site stays main's) and by hand; it fetches every branch's tip, runs
  `web_bundle.py --check-site wishes` and stops unless a release is listed, every row is one build
  in that format (the old per-preset rows are refused), every zip is the one listed and every
  listed build has a record that clears it.
- **Try it locally:** `bash scripts/make_site.sh OUTDIR --preview`, copy a bundle into
  `OUTDIR/wishes/` if you have one, and serve OUTDIR over http (`python3 -m http.server`).
- `help.html` shows the version of the newest release in `wishes/wishes.json` (no version when
  none is published).
- Every page carries the shared header (site-style `common.css` + `wishes.css`, `header.site`): "w0ts / Wishes" and the
  tabs About, Builder, Manager, Presets, Ableton Link + Launchpad X (the controller pages), Help, GitHub. About is the front page (`about.md` via `scripts/make_about.py`).
- **The Manager** (`manager.html`) is Multitone's manager as Multitone's site shows it (the User, 2026-11-25: "manager
  moves in multitone and wishes just embeds it as submodule"): `third_party/multitone` (w0ts/multitone), its
  `scripts/make_components.sh` lays the components and DNX out in `mt/`, and `scripts/make_manager.py` fills
  `site/manager.html` (Multitone's `site/manager.html` in Wishes' header) with Wishes' own Sample import as its
  Samples tab (`index.html`'s marked parts, through Multitone's `vendor_samples.py` and `make_page.py`).
  `samples.html` sends to its Samples tab. Checked with Multitone's own tab check (`test/test_web_manager_tabs.py`).
- **One mode** (the User, 2026-11-25: "Remove it now"; "we will release everything at once"): Wishes is never flashed
  from any page; it goes into a Multitone slot. The Manager's Firmwares tab sends to the +Drive only. No flag, no box
  (`test/test_web_one_mode.py`). `wishes-flash.js` is not on the site; it stays as what `scripts/flash_cli.py` ports.
- The Controller pages (the Launchpad X + jank controller; the tab is 'Ableton Link + Launchpad X'): `controller.html` (About),
  `controller-link.html`, `controller-manual.html`, `controller-install.html`, `controller-hardware.html`, one page a part
  with its own row of links (`nav.manual`, as the Optimist manual), made by `scripts/make_controller.py` from
  `site/controller/*.html`; the Launchpad drawings in jank's colours are `scripts/controller_lp.py`;
  `test/test_controller_page.py`.
- `test/test_wishes_builder.py`: the refuse-unless-cleared rule (bundler, site check, page) and the
  page's one-build layout; `test/test_help_page.py`: the help page.
