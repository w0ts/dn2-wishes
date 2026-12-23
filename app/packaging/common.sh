# Sourced by the macOS packaging scripts: the version (the repository's VERSION file: the app ships with a Wishes release)
# and the signing. The identity is never in this public repository: DEVELOPER_ID_APP (the release workflow's secret), else
# the file ~/.config/dn2-wishes/developer-id (its SHA-1, as `security find-identity -v -p codesigning` lists it).
app_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
VERSION=$(tr -d '[:space:]' < "$app_root/../VERSION")
export WISHES_VERSION="$VERSION"

identity="${DEVELOPER_ID_APP:-}"
if [ -z "$identity" ] && [ -f "$HOME/.config/dn2-wishes/developer-id" ]; then
    identity=$(tr -d '[:space:]' < "$HOME/.config/dn2-wishes/developer-id")
fi

sign() {
    if [ -z "$identity" ]; then
        codesign --force --sign - "$@" # ad hoc: runs on this Mac only
    else
        codesign --force --options runtime --timestamp ${CODESIGN_KEYCHAIN:+--keychain "$CODESIGN_KEYCHAIN"} --sign "$identity" "$@"
    fi
}
