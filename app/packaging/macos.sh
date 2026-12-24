#!/bin/bash
# The release for macOS (Apple silicon): the app and the plugin (VST3, AU, CLAP), signed, in one disk image.
#   packaging/macos.sh  -> target/release-macos/Wishes-VERSION-macos-arm64.dmg and its .sha256
# With NOTARY_APPLE_ID, NOTARY_TEAM_ID and NOTARY_PASSWORD set, Apple's notary service checks everything and its ticket is
# attached; without them the image is signed only, and macOS refuses a downloaded copy.
# The image's window (layout, background, links to the system plug-in folders) and the "Open Plug-Ins folder" app come from the
# shared kit github.com/w0ts/mac-app-kit, pinned to the tag KIT_TAG below and cloned into target/mac-app-kit. MAC_APP_KIT=<path>
# uses a local checkout instead (not pinned: for trying a kit change). The window's places are in packaging/mac-app.json.
set -euo pipefail
cd "$(dirname "$0")/.."
. packaging/common.sh
crates/dn2app/package.sh
crates/dn2plug/package.sh

KIT_TAG=1.0.1
if [ -n "${MAC_APP_KIT:-}" ]; then
    kit=$(cd "$MAC_APP_KIT" && pwd)
    echo "mac-app-kit: $kit (not the pinned tag $KIT_TAG)"
else
    kit="$app_root/target/mac-app-kit"
    rm -rf "$kit"
    git clone --quiet --depth 1 --branch "$KIT_TAG" https://github.com/w0ts/mac-app-kit.git "$kit"
fi

out=target/release-macos
name="Wishes-$VERSION-macos-arm64"
image="$out/image"
rm -rf "$out"
mkdir -p "$image"
ditto target/dist/Wishes.app "$image/Wishes.app"
for b in Wishes.vst3 Wishes.component Wishes.clap; do
    ditto "crates/dn2plug/target/dist/$b" "$image/$b"
done
# the links to the system plug-in folders and the places are in mac-app.json; this app opens the plug-in folder in the home
"$kit/opener/make-opener.sh" "$image/Open Plug-Ins folder.app" com.github.w0ts.wishes.opener Library/Audio/Plug-Ins
# the kit's sign.sh notarizes on its own when the notary variables are set; this script does that, for everything at once
env -u NOTARY_APPLE_ID -u NOTARY_TEAM_ID -u NOTARY_PASSWORD ${identity:+DEVELOPER_ID_APP="$identity"} \
    "$kit/scripts/sign.sh" "$image/Open Plug-Ins folder.app" "$kit/opener/entitlements.plist"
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
    for b in "$image/Wishes.app" "$image/Open Plug-Ins folder.app" "$image/Wishes.vst3" "$image/Wishes.component" "$image/Wishes.clap"; do
        xcrun stapler staple "$b"
    done
    spctl --assess --type execute --verbose=2 "$image/Wishes.app"
fi
"$kit/dmg/make-dmg.sh" packaging/mac-app.json "$image" "$out/$name.dmg"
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
