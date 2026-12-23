#!/usr/bin/env bash
# sandbox_crash.sh BUILD.syx [--tree DIR] [--snap DIR] [--units a,b,...] [--mem-gb G] [--cpus N] [--keep]   (on the Mac; 2026-11-25)
#   env: CRASH_CPUS, CRASH_MEM_GB (the caps together: --cpus, --mem-gb's defaults), CRASH_M2SNAP (a server path: the SHARC parts' m2_init snapshot)
# sandbox_crash.sh --setup
#
# The crash tests (CLAUDE.md rule 2: the brick-risk steps, on the build's own snapshot) side by side on the Linux
# server named in ~/.config/dn2-wishes/hosts.toml [sandbox] (docs/guides/gate/gate-speed.md, "Crash tests on a Linux server"):
#   1. copies the tree (default: the git worktree you are in; without .git, out/, worktrees/, scratch/) and BUILD
#      there, under DIR/runs/RUN (DIR: [sandbox] dir, default worktrees/dn2-wishes-gatefast in the server's home);
#      --snap DIR: the build's own snapshot made already (ui800M-v014.snap and its .section_3_MAIN_OS.bin), else the
#      server makes it first;
#   2. runs scripts/sandbox_crash_run.py there (itself in a capped user service, so a dropped ssh stops nothing):
#      each crash step one `ship_gate.py --only` in its own capped container, safeboot's parts side by side,
#      under half of what the server has free (memory and CPUs, measured as it starts);
#   3. prints one line per step (STEP name PASS|FAIL seconds peak verdict) as each ends, then CRASH_STEPS PASS|FAIL;
#   4. copies back each step's ship_gate logs and reuse records (out/gate_cache) and the results into
#      TREE/out/sandbox_crash/RUN/, and removes the run from the server (--keep: leaves it there).
# Exit 0 only when every step passed. Never a gate pass (--only never is) and never a clearance.
#
# --setup copies the bench's read-only inputs from this checkout's scratch/bench (as the Mac bench mounts them) to
# DIR/base on the server, and builds the bench image there (dn2-gatefast-bench, x86_64, the Mac image's pinned
# versions) if it is missing. selas/selmap must be built there for x86_64 once (tools/selache); it says so.
set -u
die() { echo "sandbox_crash: $*" >&2; exit 2; }
conf() {   # conf KEY DEFAULT: [sandbox] KEY from the hosts file (scripts/hostcfg.py's), else DEFAULT
  python3 -c 'import os,sys,tomllib,pathlib
p = pathlib.Path(os.environ.get("DN2_HOSTS_FILE", pathlib.Path.home() / ".config/dn2-wishes/hosts.toml")).expanduser()
d = tomllib.loads(p.read_text()).get("sandbox", {}) if p.is_file() else {}
print(d.get(sys.argv[1], sys.argv[2]))' "$1" "$2"
}
HOST="${DN2_SANDBOX_HOST:-$(conf host '')}"
[ -n "$HOST" ] || die "no server: set host under [sandbox] in ~/.config/dn2-wishes/hosts.toml (or DN2_SANDBOX_HOST)"
DIR="$(conf dir worktrees/dn2-wishes-gatefast)"
SSHO=(-o ServerAliveInterval=30 -o ServerAliveCountMax=6)
rsh() { ssh "${SSHO[@]}" "$HOST" "$@"; }
MAIN="$(cd "$(git rev-parse --path-format=absolute --git-common-dir)/.." && pwd)" || die "not in a git checkout"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"     # this script's own server half (any --tree)

if [ "${1:-}" = "--setup" ]; then
  B="$MAIN/scratch/bench"
  SKILL="$(conf skill "$(dirname "$MAIN")/digitone-2-modding-skill")"
  for d in "$B/digikit-up" "$B/digikit-wt-sharcemu" "$B/stock112dist" "$B/img" "$B/snap112b/boot400M.snap" \
           "$MAIN/scratch/sec112" "$MAIN/scratch/work" "$MAIN/scratch/os112/dl" "$SKILL"; do
    [ -e "$d" ] || die "missing bench input $d"
  done
  rsh "mkdir -p ~/$DIR/base/scratch/os112 ~/$DIR/base/fw ~/$DIR/base/snap112b ~/$DIR/bin ~/$DIR/runs" || exit 2
  X=(--exclude=.DS_Store --exclude=__pycache__ --exclude=.ruff_cache --exclude=.git)
  rsync -a "${X[@]}" "$B/digikit-up" "$B/digikit-wt-sharcemu" "$B/stock112dist" "$B/img" "$SKILL" "$HOST:$DIR/base/" \
    && rsync -a "${X[@]}" "$MAIN/scratch/sec112" "$MAIN/scratch/work" "$HOST:$DIR/base/scratch/" \
    && rsync -a "${X[@]}" "$MAIN/scratch/os112/dl" "$HOST:$DIR/base/scratch/os112/" \
    && rsync -aL "$MAIN/00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip" \
         "$MAIN/00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip" "$HOST:$DIR/base/fw/" \
    && rsync -a "$B/snap112b/boot400M.snap" "$B/snap112b/ui1200M.snap" "$HOST:$DIR/base/snap112b/" \
    || die "copying the inputs failed"
  # the Mac image's versions (pip freeze in dn2mk2-bench, 2026-11-25)
  rsh "cd ~/$DIR/base/img && sed -i -e 's/networkx==3.4.2 numpy pytest pytest-xdist/networkx==3.4.2 numpy==2.5.4 pytest==9.2.0 pytest-xdist==3.8.0/' -e 's/install --no-cache-dir pillow$/install --no-cache-dir pillow==13.0.0/' Dockerfile && (docker image inspect dn2-gatefast-bench > /dev/null 2>&1 || nice -n 19 docker build -t dn2-gatefast-bench .)" \
    || die "the bench image did not build"
  rsh "test -x ~/$DIR/base/cargo-out/selache-target/release/selas && test -x ~/$DIR/base/cargo-out/selmap-target/release/selmap" \
    || die "selas/selmap for x86_64 missing under $DIR/base/cargo-out/{selache,selmap}-target/release: build them there with tools/selache/apply.sh (a rust container)"
  echo "sandbox_crash: setup done on the server ($DIR/base)"
  exit 0
fi

BUILD="${1:?BUILD.syx}"; shift
[ -f "$BUILD" ] || die "no file $BUILD"
BUILD="$(cd "$(dirname "$BUILD")" && pwd)/$(basename "$BUILD")"
TREE="$(git rev-parse --show-toplevel)"; SNAP=""; UNITS=""; KEEP=0; MEMGB="${CRASH_MEM_GB:-}"; NCPUS="${CRASH_CPUS:-}"   # (--mem-gb, --cpus: the run's own budget, else the runner's rule)
while [ $# -gt 0 ]; do
  case "$1" in
    --tree) TREE="$(cd "$2" && pwd)"; shift 2;;
    --snap) SNAP="$(cd "$2" && pwd)"; shift 2;;
    --units) UNITS="$2"; shift 2;;
    --mem-gb) MEMGB="$2"; shift 2;;
    --cpus) NCPUS="$2"; shift 2;;
    --keep) KEEP=1; shift;;
    *) die "unknown option $1";;
  esac
done
sha="$(shasum -a 256 "$BUILD" | cut -c1-8)"
RUN="$(date +%Y%m%d-%H%M%S)-$sha"
RD="$DIR/runs/$RUN"
OUT="$TREE/out/sandbox_crash/$RUN"
echo "sandbox_crash: $(basename "$BUILD") ($sha), tree $TREE, run $RUN"
rsh "test -d ~/$DIR/base/digikit-up && docker image inspect dn2-gatefast-bench > /dev/null 2>&1" \
  || die "the server has no bench yet: run sandbox_crash.sh --setup first"
rsh "mkdir -p ~/$RD/tree ~/$RD/snap ~/$DIR/bin && ln -f ~/$DIR/base/snap112b/boot400M.snap ~/$DIR/base/snap112b/ui1200M.snap ~/$RD/snap/" \
  && rsync -a --exclude=/.git --exclude=__pycache__/ --exclude=.ruff_cache/ --exclude=.DS_Store --exclude=/out/ \
       --exclude=/worktrees/ --exclude=/scratch/ "$TREE/" "$HOST:$RD/tree/" \
  && rsync -a "$BUILD" "$HOST:$RD/build.syx" \
  && rsync -a "$HERE/sandbox_bench.sh" "$HERE/sandbox_crash_run.py" "$HOST:$DIR/bin/" \
  || die "copying to the server failed"
if [ -n "${CRASH_M2SNAP:-}" ]; then   # (the SHARC runner's engine-init snapshot, a path on the server: out/ is not copied)
  rsh "mkdir -p ~/$RD/tree/out/waverider && cp $CRASH_M2SNAP ~/$RD/tree/out/waverider/" || die "copying the m2_init snapshot failed"
fi
if [ -n "$SNAP" ]; then
  rsync -a "$SNAP/ui800M-v014.snap" "$SNAP/ui800M-v014.snap.section_3_MAIN_OS.bin" "$HOST:$RD/snap/" \
    || die "copying the snapshot failed"
fi
ARGS="${UNITS:+--units $UNITS}${MEMGB:+ --mem-gb $MEMGB}${NCPUS:+ --cpus $NCPUS}"
RH="$(rsh 'printf %s "$HOME"')" || die "the server does not answer"
rsh "systemd-run --user --quiet --collect --unit=gf-$RUN-driver -p MemoryMax=1G -p StandardOutput=file:$RH/$RD/driver.log -p StandardError=inherit nice -n 19 python3 $RH/$DIR/bin/sandbox_crash_run.py $RH/$RD $ARGS" \
  || die "the run did not start on the server"
# follow the driver's log until its last line (CRASH_STEPS ...), printing each line once
n=0
while true; do
  new="$(rsh "tail -n +$((n + 1)) ~/$RD/driver.log 2>/dev/null")" || { sleep 30; continue; }
  if [ -n "$new" ]; then
    printf '%s\n' "$new"
    n=$((n + $(printf '%s\n' "$new" | wc -l)))
  fi
  printf '%s\n' "$new" | grep -q '^CRASH_STEPS ' && break
  if ! rsh "systemctl --user is-active --quiet gf-$RUN-driver.service"; then
    rsh "tail -n +$((n + 1)) ~/$RD/driver.log" 2>/dev/null
    rsh "grep -q '^CRASH_STEPS ' ~/$RD/driver.log" || { echo "sandbox_crash: the driver ended without a verdict"; break; }
    break
  fi
  sleep 20
done
mkdir -p "$OUT"
rsh "cd ~/$RD && tar cf - driver.log results.tsv logs kept 2>/dev/null" | tar xf - -C "$OUT" \
  || echo "sandbox_crash: fetching the logs failed (they stay on the server: $RD)" >&2
verdict="$(grep '^CRASH_STEPS ' "$OUT/driver.log" 2>/dev/null)"
if [ "$KEEP" = 0 ] && [ -n "$verdict" ]; then   # (files a stopped container left as root are given back first)
  rsh "docker run --rm -v ~/$RD:/x dn2-gatefast-bench chown -R \$(id -u):\$(id -g) /x; rm -rf ~/$RD"
fi
echo "sandbox_crash: logs and reuse records in $OUT"
echo "${verdict:-CRASH_STEPS FAIL (no verdict)}"
case "$verdict" in "CRASH_STEPS PASS"*) exit 0;; *) exit 1;; esac
