#!/bin/bash
# claude/guard7, DN2 check phase 1 (~8 min): on the guard-off build (slot 23, 3635ae84), the seven machines at the bench's
# panels, 14 and 16 notes at once (drums struck again every 0.25 s): the frame's stamps and every slot's own cost
# (scripts/guard7_dn2.py take), so the guard's line and its slack for the last voice are measured, not inferred.
# Kits as guard_rows.sh loads them (pattern, KIT LOAD from the library, the stock FX by CC). Only notes, CCs and peeks.
#   guard7_frames.sh OUT.json        (run from anywhere; the bench tools of worktrees/bench-plan)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
TREE="$(dirname "$HERE")"
BENCH="$TREE/../bench-plan"
OUT="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
P="$TREE/../../scratch/remoteui/venv/bin/python"
cd "$BENCH" || exit 1
take() {   # TRACK LABEL [extra args]
  t=$1; lab=$2; shift 2
  for n in 14 16; do
    [ -e PAUSE ] && { echo "=== PAUSE: stopped before T$t"; exit 10; }
    PYTHONPATH="$TREE/tools/dn2tools/src" $P -B "$TREE/scripts/guard7_dn2.py" take "$OUT" --ch "$t" --n $n --label "$lab x$n" "$@" 2>&1 | grep -v editable
  done
}
kit() {    # KITFILE PTN LIB
  echo "=== $(date +%H:%M:%S) $1 on A$(printf %02d $2), H$3"
  ./ui.sh --allow-destructive press "PTN+T$2" >/dev/null; sleep 1.5; ./ui.sh disarm >/dev/null
  $P -B setup_drive.py "$1" --load "H:$3" 2>&1 | grep -v editable
}
fx() { $P -B cc.py $1:78:24 $1:81:40 $1:79:24 $1:30:64 $1:31:64 $1:29:64 2>&1 | grep -v editable; }
PYTHONPATH="$TREE/tools/dn2tools/src" $P -B "$TREE/scripts/guard7_dn2.py" counters 2>&1 | grep -v editable
kit kits/bench-01.json 6 107; fx 11; fx 16
take 11 "BENCH 1 T11 SOPHIE STAK" --base 72
take 16 "BENCH 1 T16 SOPHIE KICK" --base 72 --retrig 0.25
kit kits/bench-02.json 7 108; fx 9
take 9 "BENCH 2 T9 PLAITS MDAL" --base 72
kit kits/bench-03.json 8 109; fx 13
take 13 "BENCH 3 T13 VO-6" --base 72
kit kits/bench-04.json 9 110; fx 14; fx 16
take 14 "BENCH 4 T14 MD TRX-S2" --base 72 --retrig 0.25
take 16 "BENCH 4 T16 MD EFM-SD" --base 72 --retrig 0.25
kit kits/bench-05.json 10 111; fx 4
take 4 "BENCH 5 T4 MD EFM-CB" --base 72 --retrig 0.25
echo "=== $(date +%H:%M:%S) done: $OUT"
