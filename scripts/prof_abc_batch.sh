#!/usr/bin/env bash
# prof_abc_batch.sh DIR   (on the sandbox server; 2026-12-26, abcfast): scripts/prof_abc_runner.py's cases in parallel,
# one capped container each (scripts/sandbox_bench.sh: 1 CPU, 4 GB, nice 19), DIR/tree the tree, DIR/run the logs,
# DIR/tree/out/abc/*.json the results. The measured peak of one case: 1.7 GB.
set -u
D="$1"; T="$D/tree"; R="$D/run"
IMG=/scratch/os112/dl/Digitone_II_OS1.12.syx
DK=/mnt/d/01_Code/Z_Personal/digikit-wt-sharcemu
cd "$D" || exit 2
run() {   # run NAME WHICH CASES
  bash "$T/scripts/sandbox_bench.sh" "abcfast-$1" 1 4 "$T" "$R" \
    "python -u scripts/prof_abc_runner.py --image $IMG --digikit $DK --which $2 --cases $3 --blocks 7 --skip 3 --out out/abc/$1.json" \
    > "$R/$1.log" 2>&1
}
run stock stock bare,br,srr,over,srr_post,over_post &
run b0 build bare,br,srr,over,srr_post,over_post &
run b1 build DIST@0,DIST@64,DIST@127,FILT@0,FILT@64 &
run b2 build FILT@127,FLNG@0,FLNG@64,FLNG@127,FOLD@0 &
run b3 build FOLD@64,FOLD@127,FUZZ@0,FUZZ@64,FUZZ@127 &
run b4 build GATER@0,GATER@64,GATER@127,HARM@0,HARM@64 &
run b5 build HARM@127,RECT@0,RECT@64,RECT@127,RING@0 &
run b6 build RING@64,RING@127,SUB@0,SUB@64,SUB@127 &
run b7 build TAPE@0,TAPE@64,TAPE@127,SUB@127:1,SUB@127:2 &
wait
echo BATCH_DONE
