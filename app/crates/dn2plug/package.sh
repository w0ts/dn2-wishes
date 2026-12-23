#!/bin/bash
# Build, sign and (optionally) install DN2 as VST3, CLAP and AUv2 (design/vst-plugin.md).
#   crates/dn2plug/package.sh            -> target/dist/DN2.{vst3,clap,component}, signed
#   crates/dn2plug/package.sh --install  -> also copies them to ~/Library/Audio/Plug-Ins/{VST3,CLAP,Components}
#   crates/dn2plug/package.sh --no-helper -> bundles WITHOUT Contents/Helpers/dn2d (they can never start a dn2d:
#                                            for validating with a fake dn2d while someone else uses the DN2)
# Each bundle carries a signed copy of dn2d in Contents/Helpers/dn2d; the plugin starts it when no dn2d runs.
set -euo pipefail
INSTALL=0
HELPER=1
for a in "$@"; do
    case "$a" in
        --install) INSTALL=1 ;;
        --no-helper) HELPER=0 ;;
        *) echo "unknown argument $a" >&2; exit 2 ;;
    esac
done

here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
. ../../packaging/common.sh
out="target/dist"
CMAKE=${CMAKE:-/opt/homebrew/bin/cmake}

nice -n 19 cargo xtask bundle dn2plug --release -j 6
nice -n 19 cargo build --release -j 6 -p dn2d --bin dn2d

# $1 bundle, $2 bundle identifier
prepare() {
    local b="$1"
    /usr/libexec/PlistBuddy -c "Set :CFBundleIdentifier $2" -c "Set :CFBundleShortVersionString $VERSION" -c "Set :CFBundleVersion $VERSION" "$b/Contents/Info.plist"
    rm -rf "$b/Contents/_CodeSignature" "$b/Contents/Helpers"
    if [ "$HELPER" = 1 ]; then
        mkdir -p "$b/Contents/Helpers"
        cp target/release/dn2d "$b/Contents/Helpers/dn2d"
        sign --identifier com.github.w0ts.dn2d "$b/Contents/Helpers/dn2d"
    fi
    sign "$b"
}

rm -rf "$out"
mkdir -p "$out"
ditto target/bundled/Wishes.vst3 "$out/Wishes.vst3"
ditto target/bundled/Wishes.clap "$out/Wishes.clap"
prepare "$out/Wishes.vst3" com.github.w0ts.dn2.vst3
prepare "$out/Wishes.clap" com.github.w0ts.dn2.clap

# AU: clap-wrapper around the signed CLAP, embedded as Contents/PlugIns/Wishes.clap
# from scratch: a second run configures again but skips the step that writes AudioComponents into Info.plist
rm -rf target/au
nice -n 19 "$CMAKE" -S au -B target/au -G Ninja -DCMAKE_BUILD_TYPE=Release -DWISHES_VERSION="$VERSION" -DDN2_CLAP="$here/$out/Wishes.clap" > target/au-configure.log
nice -n 19 "$CMAKE" --build target/au -j 6 > target/au-build.log
ditto target/au/Wishes.component "$out/Wishes.component"
rm -rf "$out/Wishes.component/Contents/PlugIns/Wishes.clap"
ditto "$out/Wishes.clap" "$out/Wishes.component/Contents/PlugIns/Wishes.clap"
# not sandbox-safe: it starts dn2d and talks to it through a socket and shared memory outside any container
/usr/libexec/PlistBuddy -c "Set :AudioComponents:0:sandboxSafe false" "$out/Wishes.component/Contents/Info.plist"
rm -rf "$out/Wishes.component/Contents/_CodeSignature"
sign "$out/Wishes.component"

for b in Wishes.vst3 Wishes.clap Wishes.component; do
    codesign --verify --deep --strict --verbose=2 "$out/$b"
done

if [ "$INSTALL" = 1 ]; then
    plugins="$HOME/Library/Audio/Plug-Ins"
    mkdir -p "$plugins/VST3" "$plugins/CLAP" "$plugins/Components"
    for pair in "Wishes.vst3:VST3" "Wishes.clap:CLAP" "Wishes.component:Components"; do
        b="${pair%%:*}"
        dest="$plugins/${pair##*:}/$b"
        rm -rf "$dest"
        # its name until 2026-12-19; the same ids, so a host must not find both
        old="$plugins/${pair##*:}/DN2.${b##*.}"
        if [ -d "$old" ] && /usr/libexec/PlistBuddy -c "Print :CFBundleIdentifier" "$old/Contents/Info.plist" | grep -q "^com\.github\.w0ts\.dn2"; then
            rm -rf "$old"
            echo "removed $old"
        fi
        ditto "$out/$b" "$dest"
        echo "installed $dest"
    done
fi
