#!/bin/bash
# The release for macOS (Apple silicon): the app and the plugin (VST3, AU, CLAP), signed, in one disk image.
#   packaging/macos.sh  -> target/release-macos/Wishes-VERSION-macos-arm64.dmg and its .sha256
# With NOTARY_APPLE_ID, NOTARY_TEAM_ID and NOTARY_PASSWORD set, Apple's notary service checks everything and its ticket is
# attached; without them the image is signed only, and macOS refuses a downloaded copy.
set -euo pipefail
cd "$(dirname "$0")/.."
. packaging/common.sh
crates/dn2app/package.sh
crates/dn2plug/package.sh

out=target/release-macos
name="Wishes-$VERSION-macos-arm64"
image="$out/image"
rm -rf "$out"
mkdir -p "$image/Plug-ins"
ditto target/dist/Wishes.app "$image/Wishes.app"
for b in Wishes.vst3 Wishes.component Wishes.clap; do
    ditto "crates/dn2plug/target/dist/$b" "$image/Plug-ins/$b"
done
ln -s /Applications "$image/Applications"
sed "s/@VERSION@/$VERSION/" packaging/readme-macos.txt > "$image/Read me.txt"
(cd crates/dn2plug && cargo xtask licences "$app_root/$image/Licences.txt")

notarizing() { [ -n "${NOTARY_APPLE_ID:-}" ] && [ -n "${NOTARY_TEAM_ID:-}" ] && [ -n "${NOTARY_PASSWORD:-}" ]; }
notary() { xcrun notarytool "$@" --apple-id "$NOTARY_APPLE_ID" --team-id "$NOTARY_TEAM_ID" --password "$NOTARY_PASSWORD"; }
submit() {
    local result id status
    result=$(notary submit "$1" --wait --output-format json)
    id=$(plutil -extract id raw -o - - <<< "$result")
    status=$(plutil -extract status raw -o - - <<< "$result")
    echo "notary service, $(basename "$1"): $status"
    if [ "$status" != Accepted ]; then
        notary log "$id" || true
        exit 1
    fi
}

if notarizing; then
    # the bundles first: each carries its own ticket, also after it was copied out of the image on a Mac that is offline
    ditto -c -k --keepParent "$image" "$out/bundles.zip"
    submit "$out/bundles.zip"
    rm "$out/bundles.zip"
    for b in "$image/Wishes.app" "$image/Plug-ins/Wishes.vst3" "$image/Plug-ins/Wishes.component" "$image/Plug-ins/Wishes.clap"; do
        xcrun stapler staple "$b"
    done
    spctl --assess --type execute --verbose=2 "$image/Wishes.app"
fi
hdiutil create -quiet -volname "Wishes $VERSION" -srcfolder "$image" -fs HFS+ -format UDZO "$out/$name.dmg"
sign "$out/$name.dmg"
if notarizing; then
    submit "$out/$name.dmg"
    xcrun stapler staple "$out/$name.dmg"
    spctl --assess --type open --context context:primary-signature --verbose=2 "$out/$name.dmg"
else
    echo "not notarized: NOTARY_APPLE_ID, NOTARY_TEAM_ID or NOTARY_PASSWORD is not set"
fi
rm -rf "$image"
(cd "$out" && shasum -a 256 "$name.dmg" | tee "$name.dmg.sha256")
