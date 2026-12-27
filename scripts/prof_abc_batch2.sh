#!/usr/bin/env bash
# prof_abc_batch2.sh DIR (on the sandbox server; 2026-12-26, abcfast): the inserts that are not swaps (CHOR WIDE JUNO per
# voice, FDN8 XDLY on the track's bus) and SUB / TAPE as INSERT 1, every knob 127, as prof_abc_batch.sh runs its cases
set -u
D="$1"; T="$D/tree"; R="$D/run"
IMG=/scratch/os112/dl/Digitone_II_OS1.12.syx
DK=/mnt/d/01_Code/Z_Personal/digikit-wt-sharcemu
cd "$D" || exit 2
run() {   # run NAME CASES
  bash "$T/scripts/sandbox_bench.sh" "abcfast-$1" 1 4 "$T" "$R" \
    "python -u scripts/prof_abc_runner.py --image $IMG --digikit $DK --which build --cases $2 --blocks 7 --skip 3 --out out/abc/$1.json" \
    > "$R/$1.log" 2>&1
}
run i1 INS:CHOR,INS:WIDE &
run i2 INS:JUNO,INS:FDN8 &
run i3 INS:XDLY,bare &
run i4 INS:SUB,INS:TAPE &
wait
echo BATCH_DONE
