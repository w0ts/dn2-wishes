#!/bin/bash
# claude/guard7, DN2 check phase 2 (~8 min): on the guard-off build (slot 23), each machine's bench kit loaded as in phase 1,
# then its track's knobs turned to the worst setting (S: dearest strike, H: dearest held; scripts/guard7_kits.py), and
# 16 notes at once taken (scripts/guard7_dn2.py take: the frame's end vs the guard's line, slot costs, SLIPS).
# Only notes, CCs, knob turns and peeks; nothing saved (the project's RAM copy changes: reopen 005 BENCH without saving).
#   guard7_worst.sh KITDIR OUT.json
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
TREE="$(dirname "$HERE")"
BENCH="$TREE/../bench-plan"
KD="$(cd "$1" && pwd)"
OUT="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
P="$TREE/../../scratch/remoteui/venv/bin/python"
cd "$BENCH" || exit 1
kit() {    # KITFILE PTN LIB
  echo "=== $(date +%H:%M:%S) $1 on A$(printf %02d $2), H$3"
  ./ui.sh --allow-destructive press "PTN+T$2" >/dev/null; sleep 1.5; ./ui.sh disarm >/dev/null
  $P -B setup_drive.py "$1" --load "H:$3" 2>&1 | grep -v editable
}
fx() { $P -B cc.py $1:78:24 $1:81:40 $1:79:24 $1:30:64 $1:31:64 $1:29:64 2>&1 | grep -v editable; }
bench() {  # TRACK LABEL [take args]: the bench panel again, in this session's state (the lamps on the +Drive may have changed)
  t=$1; lab=$2; shift 2
  PYTHONPATH="$TREE/tools/dn2tools/src" $P -B "$TREE/scripts/guard7_dn2.py" take "$OUT" --ch "$t" --n 16 --base 72 \
    --label "$lab bench x16" "$@" 2>&1 | grep -v editable
}
one() {    # SLUG TRACK "TAGS" LABEL [take args]
  slug=$1; t=$2; tags=$3; lab=$4; shift 4
  for tag in $tags; do
    [ -e PAUSE ] && { echo "=== PAUSE: stopped before $slug $tag"; exit 10; }
    k="$KD/$slug-$tag.json"
    base=$(../../.venv/bin/python -B -c "import json; d=json.load(open('$k')); print(d['tracks']['$t']['base_note'])")
    $P -B setup_nrpn.py "$k" --tracks $t --no-machine 2>&1 | grep -v editable | tail -2
    PYTHONPATH="$TREE/tools/dn2tools/src" $P -B "$TREE/scripts/guard7_dn2.py" take "$OUT" --ch "$t" --n 16 --base "$base" \
      --label "$lab $tag x16" "$@" 2>&1 | grep -v editable
  done
}
# SOPHIE STAK / KICK and PLAITS MDAL: their dearest settings cost within 0.4 % of the bench panel (host model): phase 1 holds.
# MD: the dearest strike and the dearest held are the same setting (within 0.1 %): one take each.
kit kits/bench-03.json 8 109; fx 13
bench 13 "T13 VO-6"
one VO6 13 "S H" "WORST T13 VO-6"
kit kits/bench-04.json 9 110; fx 14; fx 16
bench 14 "T14 MD TRX-S2" --retrig 0.25
bench 16 "T16 MD EFM-SD" --retrig 0.25
one MD_TRXS2 14 H "WORST T14 MD TRX-S2" --retrig 0.25
one MD_EFMSD 16 H "WORST T16 MD EFM-SD" --retrig 0.25
kit kits/bench-05.json 10 111; fx 4
bench 4 "T4 MD EFM-CB" --retrig 0.25
one MD_EFMCB 4 H "WORST T4 MD EFM-CB" --retrig 0.25
echo "=== $(date +%H:%M:%S) done: $OUT"
