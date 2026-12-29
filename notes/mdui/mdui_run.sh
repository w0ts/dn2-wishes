#!/usr/bin/env bash
# mdui_run.sh UNIT TREE SECDIR STOCKDIR CMD   (runs ON sandbox; MDUI agent, 2026-12-28: look-and-compare only)
# One command in the gate's bench image, like scripts/sandbox_bench.sh, but every input from this agent's own
# folder R (a copy of the gatefast base, never the original): TREE (tw210 = Wishes 2.1.0, tmk116 = dn2mk2 v1.16)
# at the tree path, SECDIR (sec111 / base/scratch/sec112) as DT2_SECTIONS. Capped: 4 CPUs, 8 GiB, nice 19.
set -u
U="$1"; TREE="$2"; SECD="$3"; STK="$4"; CMD="$5"   # STK: stock111dist (real 1.11) or base/stock112dist (1.12 under the 1.11 name, as the gate mounts it)
R="$HOME/worktrees/dn2-wishes-mdui"
B="$R/base"
Z=/mnt/d/01_Code/Z_Personal
[[ "$U" =~ ^[A-Za-z0-9_.-]+$ ]] || { echo "bad unit $U" >&2; exit 2; }
mkdir -p "$R/run/tmp/$U"
INNER="export TMPDIR=/gf/tmp/$U; cd $Z/dn2_firmware; nice -n 19 bash -c \"\$GF_CMD\"; rc=\$?; echo CONTAINER_MEM_PEAK \$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || echo ?); exit \$rc"
systemd-run --user --scope --quiet --collect --unit="$U" -p MemoryMax=8G nice -n 19 \
  docker run --rm --init --name "$U" --cpus 4 --memory 8g --memory-swap 8g --cpu-shares 128 \
  -v "$R/$TREE:$Z/dn2_firmware" \
  -v "$B/digikit-up:$Z/digikit-up" \
  -v "$B/digikit-up:$Z/digikit" \
  -v "$B/scratch:/scratch" -v "$R/$STK:$Z/dn2_firmware/00_Resources/00_Firmware/Digitone_II_OS1.11_dist:ro" \
  -v "$R/$SECD:/secd:ro" \
  -v "$R/snap111:/snap111" -v "$R/snap112:/snap112" \
  -v "$R/bw210:/bw210:ro" -v "$R/bmk116:/bmk116:ro" \
  -v "$R/run:/gf" \
  -e DT2_SECTIONS=/secd -e DT2_MAIN_IMG=/secd/section_3_MAIN_OS.bin -e DT2_SYX="$Z/dn2_firmware/00_Resources/00_Firmware/Digitone_II_OS1.11_dist/Digitone_II_OS1.11.syx" \
  -e MD_OS_BIN=/scratch/work/md_os163.bin -e MNM_OS=/scratch/work/mnm_os132b.syx \
  -e DT2_SECTION7=/scratch/work/dt2_section7.bin \
  -e DNFW_EMU_FLAGS='{"weakptr": false}' \
  -e PYTHONPATH="$Z/dn2_firmware/src" -e PYTHONDONTWRITEBYTECODE=1 \
  -e OMP_NUM_THREADS=1 -e OPENBLAS_NUM_THREADS=1 -e MKL_NUM_THREADS=1 -e NUMBA_NUM_THREADS=1 \
  -e GF_CMD="$CMD" \
  -w "$Z/dn2_firmware" dn2-gatefast-bench bash -c "$INNER"
rc=$?
docker run --rm -v "$R/run:/x" -v "$R/snap111:/s1" -v "$R/snap112:/s2" dn2-gatefast-bench chown -R "$(id -u):$(id -g)" /x /s1 /s2 > /dev/null 2>&1
exit $rc
