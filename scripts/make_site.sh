#!/usr/bin/env bash
# Lay out the Wishes site (About, the builder, the manager, the presets, the controller pages, the help) exactly as GitHub Pages serves it.
#
# usage: scripts/make_site.sh OUTDIR [--preview]
#   site.json through the shared w0ts site builder (w0ts/w0ts.github.io, builder/w0ts_site.py), which the
#   wishes-pages workflow runs too, into _site. It also fills the w0ts header and the site's tabs (site.json's "nav")
#   into each page's <!--w0ts:header-->. --preview is for looking at the pages locally: a missing wishes/ bundle is
#   allowed there (the builder then says "No release published yet."), never in the workflow; the Pages check
#   (web_bundle.py --check-site wishes) runs in a full build only. All the sites at once: `make serve` in w0ts.github.io.
# The front page is About (index.html = about.html); the manager is manager.html (Multitone's, third_party/multitone,
# its site.json's group "components" in mt/), samples.html sends to its Samples tab. The presets page lists presets/
# (the repository's folder) with one zip of all, made reproducibly by scripts/presets_zip.py into OUTDIR/presets/.
# The builder: $W0TS_SITE, else a w0ts.github.io checkout beside this repository (or beside the repository holding
# this worktree), else .w0ts-site/ (the Pages workflow's checkout).
set -eu
out="${1:?usage: scripts/make_site.sh OUTDIR [--preview]}"
here="$(cd "$(dirname "$0")/.." && pwd)"
real="$(cd -P "$(dirname "$0")/.." && pwd)"
builder="${W0TS_SITE:-}"
for b in "$here/../w0ts.github.io" "$here/../../../w0ts.github.io" "$real/../w0ts.github.io" "$real/../../../w0ts.github.io" "$here/.w0ts-site"; do
  [ -z "$builder" ] && [ -f "$b/builder/w0ts_site.py" ] && builder="$b/builder/w0ts_site.py"
done
if [ -z "$builder" ]; then
  echo "make_site: no w0ts site builder (git clone https://github.com/w0ts/w0ts.github.io beside this repository, or set W0TS_SITE)" >&2
  exit 1
fi
if [ "${2:-}" = "--preview" ]; then
  python3 "$builder" build "$here" "$out" --replace --preview
else
  python3 "$builder" build "$here" "$out" --replace
fi
