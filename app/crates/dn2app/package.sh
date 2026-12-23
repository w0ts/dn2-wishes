#!/bin/bash
# Build and sign the app as target/dist/Wishes.app. The program inside is dn2app (its commands work there too), with dn2d beside it.
#   crates/dn2app/package.sh --install  -> also into /Applications
set -euo pipefail
cd "$(dirname "$0")/../.."
. packaging/common.sh
nice -n 19 cargo build --release -p dn2app -p dn2d
app=target/dist/Wishes.app
icons=target/dist/Wishes.iconset
rm -rf "$app" "$icons"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources" "$icons"
# full bleed (icon-macos.svg): macOS 26 masks it to its own shape; the rounded icon-512.png got a grey frame there
art=crates/dn2ui/assets/icon-macos-1024.png
for n in 16 32 128 256 512; do
    sips -z $n $n "$art" --out "$icons/icon_${n}x${n}.png" > /dev/null
    sips -z $((2 * n)) $((2 * n)) "$art" --out "$icons/icon_${n}x${n}@2x.png" > /dev/null
done
iconutil -c icns "$icons" -o "$app/Contents/Resources/Wishes.icns"
rm -rf "$icons"
cp target/release/dn2app "$app/Contents/MacOS/Wishes"
cp target/release/dn2d "$app/Contents/MacOS/dn2d"
plist="$app/Contents/Info.plist"
for kv in "CFBundleName string Wishes" "CFBundleDisplayName string Wishes" "CFBundleExecutable string Wishes" "CFBundleIconFile string Wishes" \
    "CFBundleIdentifier string com.github.w0ts.wishes" "CFBundlePackageType string APPL" "CFBundleShortVersionString string $VERSION" \
    "CFBundleVersion string $VERSION" "LSMinimumSystemVersion string 11.0" "NSHighResolutionCapable bool true"; do
    /usr/libexec/PlistBuddy -c "Add :$kv" "$plist" > /dev/null
done
sign --identifier com.github.w0ts.dn2d "$app/Contents/MacOS/dn2d"
sign "$app"
codesign --verify --deep --strict --verbose=2 "$app"
if [ "${1:-}" = "--install" ]; then
    dest=/Applications/Wishes.app
    if [ -e "$dest" ] && [ "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$dest/Contents/Info.plist")" != com.github.w0ts.wishes ]; then
        echo "$dest is another program: not replaced" >&2
        exit 1
    fi
    rm -rf "$dest"
    ditto "$app" "$dest"
    echo "installed $dest"
fi
