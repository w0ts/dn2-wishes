#!/usr/bin/env bash
# shots.sh NAME   (in the bench image, in the tree, RUN at /gf with /gf/build.syx: MDUI, 2026-12-28)
# The build's own UI snapshot (stock 1.12's boot400M with the build installed, saved at 800M), then the MONOMACHINE
# pages on DPRO-DDRW (WAV1 S01, WAV2 S21) and DPRO-DENS (WAVE S14): the words written, as the mnmpages step does;
# each page as a PNG in /gf/shots/NAME.
set -eu
export DNFW_EMU_FLAGS='{"weakptr": false}'
N="$1"
mkdir -p /gf/b /gf/own
python -B -c "import sys, pathlib; sys.path.insert(0, 'src'); from dnfw.cli.files import read_image; from dnfw.firmware.load import load; pathlib.Path('/gf/b/section_3_MAIN_OS.bin').write_bytes(load(read_image(pathlib.Path('/gf/build.syx'))).container.find(3).unpack())"
if [ ! -f /gf/own/ui800M.snap ]; then
  python -u scripts/emu_install_snapshot.py --build /gf/b --stock /scratch/sec112/section_3_MAIN_OS.bin \
    --snapshot /gf/boot400M.snap --save-at 800000000 --out /gf/own/ui800M.snap
  cp /gf/b/section_3_MAIN_OS.bin /gf/own/ui800M.snap.section_3_MAIN_OS.bin
fi
S="func-src,wait:20,func-down,wait:3,func-down,wait:3,func-down,wait:3,func-down,wait:3,down,wait:3,yes,wait:30"
S="$S,tap:2,wait:10,tap:2,wait:10,png:sid"
S="$S,psound:0:0x4e:3200,psound:0:0x46:0400,psound:0:0x66:2800,tap:2,wait:10,png:ddrw_p2,tap:2,wait:10,png:ddrw"
S="$S,psound:0:0x4e:4600,psound:0:0x50:5a00,tap:2,wait:10,png:dens_p2,tap:2,wait:10,png:dens"
python -u scripts/emu_waverider_menu.py --build /gf/b --snapshot /gf/own/ui800M.snap --steps "$S" \
  --png-dir "/gf/shots/$N" --json "/gf/shots/$N.json"
