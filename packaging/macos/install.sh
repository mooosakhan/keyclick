#!/usr/bin/env bash
# Install or update KeyClick on macOS:
#   curl -fsSL https://raw.githubusercontent.com/mooosakhan/keyclick/main/packaging/macos/install.sh | bash
# Files fetched with curl carry no quarantine flag, so macOS opens the app
# without the "can't verify KeyClick is free of malware" warning.
set -euo pipefail

DMG_URL="https://github.com/mooosakhan/keyclick/releases/latest/download/KeyClick.dmg"
APP="/Applications/KeyClick.app"

if [ "$(uname -s)" != "Darwin" ]; then
  echo "This installer is for macOS. See https://github.com/mooosakhan/keyclick for other systems."
  exit 1
fi
if [ "$(uname -m)" != "arm64" ]; then
  echo "KeyClick for macOS needs an Apple Silicon Mac (M1 or later). Intel Macs aren't supported yet."
  exit 1
fi

TMP="$(mktemp -d)"
MOUNT="$TMP/mount"
cleanup() {
  hdiutil detach -quiet "$MOUNT" 2>/dev/null || true
  rm -rf "$TMP"
}
trap cleanup EXIT

echo "Downloading KeyClick..."
curl -fL --progress-bar -o "$TMP/KeyClick.dmg" "$DMG_URL"

echo "Installing to /Applications..."
mkdir -p "$MOUNT"
hdiutil attach -quiet -nobrowse -readonly -mountpoint "$MOUNT" "$TMP/KeyClick.dmg"
osascript -e 'quit app "KeyClick"' 2>/dev/null || true
rm -rf "$APP"
ditto "$MOUNT/KeyClick.app" "$APP"
xattr -dr com.apple.quarantine "$APP" 2>/dev/null || true

echo "Opening KeyClick..."
open "$APP"
echo
echo "Done. Last step: turn KeyClick on in System Settings → Privacy & Security,"
echo "under Input Monitoring and Accessibility, so it can hear your typing."
echo
echo "Enjoying KeyClick? A star on GitHub helps other people find it:"
echo "  https://github.com/mooosakhan/keyclick"
