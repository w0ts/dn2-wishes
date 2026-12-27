#!/usr/bin/env bash
# prof_abc_batch3.sh DIR TAG (on the sandbox server; 2026-12-26, abcfast): every case of prof_abc_batch.sh and
# prof_abc_batch2.sh that the page shows (bare, the 11 swaps at 127, the stock stages, CHOR WIDE JUNO FDN8 XDLY) on the
# tree as it is, into out/abc/TAG-*.json: the same count before and after a change (4 containers, 1 CPU and 4 GB each)
set -u
D="$1"; TAG="$2"; T="$D/tree"; R="$D/run"
IMG=/scratch/os112/dl/Digitone_II_OS1.12.syx
DK=/mnt/d/01_Code/Z_Personal/digikit-wt-sharcemu
cd "$D" || exit 2
run() {   # run NAME CASES
  bash "$T/scripts/sandbox_bench.sh" "abcfast-$TAG-$1" 1 4 "$T" "$R" \
    "python -u scripts/prof_abc_runner.py --image $IMG --digikit $DK --which build --cases $2 --blocks 7 --skip 3 --out out/abc/$TAG-$1.json" \
    > "$R/$TAG-$1.log" 2>&1
}
run q1 bare,SUB@127,FOLD@127,FILT@127,INS:CHOR &
run q2 FUZZ@127,TAPE@127,GATER@127,DIST@127,INS:WIDE &
run q3 HARM@127,RING@127,RECT@127,FLNG@127,INS:JUNO &
run q4 br,over,srr,INS:FDN8,INS:XDLY &
wait
echo BATCH_DONE
