#!/usr/bin/env bash
# sandbox_bench.sh UNIT CPUS MEM_G TREE RUN CMD   (runs ON the sandbox server; scripts/sandbox_crash.sh calls it)
#
# One command in the gate's bench container (the Mac bench's dn2mk2-bench image, built for x86_64 from
# scratch/bench/img/Dockerfile with the Mac image's pinned versions), capped twice: the container by
# `docker run --cpus CPUS --memory MEM_G` (dockerd puts it in its own cgroup: that is the cap that holds the
# emulator) and the docker client by `systemd-run --user --scope --unit=UNIT -p MemoryMax=MEM_G`, all at nice 19.
# The mounts and environment are the Mac bench's (scratch/bench/run112.sh): TREE at the tree's path, the read-only
# inputs from $GF_BASE (default ~/worktrees/dn2-wishes-gatefast/base), the snapshots from $GF_SNAP (default
# RUN/snap), RUN as /gf. Threads (OMP & co.) = CPUS: the server reports 128 CPUs to nproc, its limit is lower.
# Prints CONTAINER_MEM_PEAK (bytes, the container's cgroup memory.peak) and exits with CMD's status. Files the
# container wrote (as root) are given back to the caller afterwards. Stop a run: `systemctl --user stop UNIT.scope`.
set -u
U="$1"; CPUS="$2"; MEM="$3"; TREE="$4"; RUN="$5"; CMD="$6"
B="${GF_BASE:-$HOME/worktrees/dn2-wishes-gatefast/base}"
SNAP="${GF_SNAP:-$RUN/snap}"
IMG="${GF_IMAGE:-dn2-gatefast-bench}"
Z=/mnt/d/01_Code/Z_Personal
[[ "$U" =~ ^[A-Za-z0-9_.-]+$ ]] || { echo "sandbox_bench: bad unit name $U" >&2; exit 2; }
mkdir -p "$RUN/tmp/$U"
INNER="export TMPDIR=/gf/tmp/$U; cd $Z/dn2_firmware; nice -n 19 bash -c \"\$GF_CMD\"; rc=\$?; echo CONTAINER_MEM_PEAK \$(cat /sys/fs/cgroup/memory.peak 2>/dev/null || echo ?); exit \$rc"
systemd-run --user --scope --quiet --collect --unit="$U" -p MemoryMax="${MEM}G" nice -n 19 \
  docker run --rm --init --name "$U" --cpus "$CPUS" --memory "${MEM}g" --memory-swap "${MEM}g" --cpu-shares 128 \
  -v "$TREE:$Z/dn2_firmware" \
  -v "$B/fw/Digitone_II_OS1.12_dist.zip:$Z/dn2_firmware/00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip:ro" \
  -v "$B/fw/Digitone_II_OS1.11_dist.zip:$Z/dn2_firmware/00_Resources/00_Firmware/Digitone_II_OS1.11_dist.zip:ro" \
  -v "$B/stock112dist:$Z/dn2_firmware/00_Resources/00_Firmware/Digitone_II_OS1.11_dist:ro" \
  -v "$B/digikit-up:$Z/digikit-up" \
  -v "$B/digikit-up:$Z/digikit" \
  -v "$SNAP:$Z/digikit/out/snapshots/dn2-1.11" \
  -v "$SNAP:/root/dn2-snapshots/Digitone_II_OS1.11" \
  -v "$B/digikit-wt-sharcemu:$Z/digikit-wt-sharcemu" \
  -v "$B/digitone-2-modding-skill:$Z/digitone-2-modding-skill:ro" \
  -v "$B/scratch:/scratch" \
  -v "$RUN:/gf" \
  -v "$B/cargo-out/selache-target:/root/selache-target:ro" \
  -v "$B/cargo-out/selmap-target:/root/selmap-target:ro" \
  -e DT2_SECTIONS=/scratch/sec112 \
  -e DT2_SYX=/scratch/os112/dl/Digitone_II_OS1.12.syx \
  -e MD_OS_BIN=/scratch/work/md_os163.bin -e MNM_OS=/scratch/work/mnm_os132b.syx \
  -e DT2_SECTION7=/scratch/work/dt2_section7.bin \
  -e PYTHONPATH="$Z/dn2_firmware/src" \
  -e DNFW_DIGIKIT_SHARC="$Z/digikit-wt-sharcemu" \
  -e PYTHONDONTWRITEBYTECODE=1 \
  -e OMP_NUM_THREADS="$CPUS" -e OPENBLAS_NUM_THREADS="$CPUS" -e MKL_NUM_THREADS="$CPUS" \
  -e NUMBA_NUM_THREADS="$CPUS" -e VECLIB_MAXIMUM_THREADS="$CPUS" \
  -e GF_CMD="$CMD" \
  -w "$Z/dn2_firmware" "$IMG" bash -c "$INNER"
rc=$?
docker run --rm -v "$RUN:/x" -v "$TREE:/y" "$IMG" chown -R "$(id -u):$(id -g)" /x /y > /dev/null 2>&1
exit $rc
