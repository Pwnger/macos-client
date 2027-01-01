#!/bin/sh
# Signs Pwnger.app and packs it: tools/dmg.sh <Pwnger.app> <file.dmg>
# With MACOS_CERTIFICATE_P12_BASE64 and MACOS_CERTIFICATE_PASSWORD it signs with the Developer ID certificate, and with
# APPSTORE_API_KEY_P8_BASE64, APPSTORE_API_KEY_ID and APPSTORE_API_ISSUER_ID Apple checks the image as well.
# Without them the signature names nobody: the program runs, but macOS warns at the first start.
set -eu
app=$1 image=$2
here=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'security delete-keychain "$work/keys.keychain-db" 2> /dev/null || true; rm -rf "$work"' EXIT
who=- how=
if [ -n "${MACOS_CERTIFICATE_P12_BASE64:-}" ]; then
    echo "$MACOS_CERTIFICATE_P12_BASE64" | base64 -d > "$work/given.p12"
    # A line break at the end of a secret is not a part of the password.
    given=$(printf %s "$MACOS_CERTIFICATE_PASSWORD") pass=$(openssl rand -hex 16)
    export given pass
    # `security` reads only the old form of these files, and calls the one that OpenSSL 3 writes a wrong password.
    old=$(openssl version | sed -n 's/^OpenSSL [3-9].*/-legacy/p')
    # shellcheck disable=SC2086
    openssl pkcs12 $old -in "$work/given.p12" -passin env:given -nodes -out "$work/key.pem" 2> "$work/answer" || {
        echo "MACOS_CERTIFICATE_PASSWORD does not open MACOS_CERTIFICATE_P12_BASE64, or that is not a .p12 file:" >&2
        cat "$work/answer" >&2
        exit 1
    }
    # shellcheck disable=SC2086
    openssl pkcs12 -export $old -macalg sha1 -in "$work/key.pem" -passout env:pass -out "$work/key.p12"
    security create-keychain -p "$pass" "$work/keys.keychain-db"
    security unlock-keychain -p "$pass" "$work/keys.keychain-db"
    # codesign looks only in the keychains of this list; the deleted one leaves it by itself.
    security list-keychains -d user | xargs security list-keychains -d user -s "$work/keys.keychain-db"
    security import "$work/key.p12" -k "$work/keys.keychain-db" -P "$pass" -T /usr/bin/codesign
    security set-key-partition-list -S apple-tool:,apple: -s -k "$pass" "$work/keys.keychain-db" > /dev/null
    # Outside the App Store macOS trusts no other kind.
    who=$(security find-identity -v -p codesigning "$work/keys.keychain-db" | awk '/"Developer ID Application:/ { print $2; exit }')
    [ -n "$who" ] || {
        echo "no valid Developer ID Application certificate with its key in MACOS_CERTIFICATE_P12_BASE64. There is:" >&2
        # Only the kinds: the log is public, and the names are not for it.
        security find-identity -p codesigning "$work/keys.keychain-db" | sed -n 's/^ *[0-9]*) [0-9A-F]* "\([^:]*\):.*"/\1/p' | sort -u >&2
        exit 1
    }
    how="--options runtime --timestamp --keychain $work/keys.keychain-db"
elif [ "${GITHUB_REF_TYPE:-}" = tag ]; then
    echo "a release is signed: MACOS_CERTIFICATE_P12_BASE64 is empty" >&2
    exit 1
fi
# From the inside out: the signature of the whole covers the parts. $how is empty or several words.
# shellcheck disable=SC2086
{
    find "$app/Contents/Frameworks" -name '*.dylib' -exec codesign --force --sign "$who" $how {} +
    codesign --force --sign "$who" $how "$app/Contents/MacOS/lyrebird"
    codesign --force --sign "$who" $how --entitlements "$here/assets/entitlements.plist" "$app"
}
codesign --verify --deep --strict "$app"
# Apple looks through a file and gives a ticket for it. The program gets one too: without it the first start asks the internet.
check() { # <what to send> <what to staple the ticket to>
    set -- "$1" "$2" --key "$work/key.p8" --key-id "$APPSTORE_API_KEY_ID" --issuer "$APPSTORE_API_ISSUER_ID"
    sent=$1 stapled=$2
    shift 2
    xcrun notarytool submit "$sent" "$@" 2>&1 | tee "$work/answer"
    id=$(awk '$1 == "id:" { print $2; exit }' "$work/answer")
    [ -n "$id" ] || exit 1
    # Usually minutes. The first programs of a new developer may wait for days: tools/notary.py tells when it is worth trying
    # again. Three times, because the Macs of GitHub lose the network now and then.
    for _ in 1 2 3; do
        xcrun notarytool wait "$id" --timeout 15m "$@" 2>&1 | tee "$work/answer"
        ! grep -qE '^ *status: (Accepted|Invalid|Rejected)' "$work/answer" || break
        sleep "${PAUSE:-60}"
    done
    # A refusal is not an error for the tool itself. Why, its log says.
    grep -q '^ *status: Accepted' "$work/answer" || {
        xcrun notarytool log "$id" "$@" || true
        exit 1
    }
    xcrun stapler staple "$stapled"
}
if [ "${GITHUB_REF_TYPE:-}" = tag ] && [ -z "${APPSTORE_API_KEY_P8_BASE64:-}" ]; then
    echo "a release is checked by Apple: APPSTORE_API_KEY_P8_BASE64 is empty" >&2
    exit 1
fi
apple=
if [ -n "${APPSTORE_API_KEY_P8_BASE64:-}" ] && [ "$who" != - ]; then
    apple=yes
    echo "$APPSTORE_API_KEY_P8_BASE64" | base64 -d > "$work/key.p8"
    ditto -c -k --keepParent "$app" "$work/app.zip"
    check "$work/app.zip" "$app"
fi
mkdir "$work/image"
cp -R "$app" "$work/image/"
ln -s /Applications "$work/image/Applications"
mkdir -p "$(dirname "$image")"
hdiutil create -quiet -volname Pwnger -srcfolder "$work/image" -fs HFS+ -format ULFO -ov "$image"
[ "$who" = - ] || codesign --force --sign "$who" --timestamp --keychain "$work/keys.keychain-db" "$image"
[ -z "$apple" ] || check "$image" "$image"
