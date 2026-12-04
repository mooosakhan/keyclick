#!/usr/bin/env bash
# Install or update KeyClick on Linux:
#   curl -fsSL https://raw.githubusercontent.com/mooosakhan/keyclick/main/packaging/linux/install.sh | bash
# Ubuntu and Debian get the .deb through apt; other distributions get the
# .tar.gz unpacked into ~/.local/share/keyclick.
set -euo pipefail

RELEASES="https://github.com/mooosakhan/keyclick/releases/latest/download"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/keyclick"

if [ "$(uname -s)" != "Linux" ]; then
  echo "This installer is for Linux. See https://github.com/mooosakhan/keyclick for other systems."
  exit 1
fi

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
chmod 755 "$TMP"  # apt reads the .deb as its own unprivileged user

if command -v apt-get >/dev/null && command -v dpkg >/dev/null; then
  echo "Downloading KeyClick..."
  curl -fL --progress-bar -o "$TMP/keyclick.deb" "$RELEASES/keyclick.deb"
  chmod 644 "$TMP/keyclick.deb"
  echo "Installing (your password may be asked for)..."
  # The package gives you keyboard access and opens KeyClick.
  sudo apt-get install -y "$TMP/keyclick.deb"
  echo
  echo "Done. KeyClick is in your apps (search for \"KeyClick\")."
  echo
  echo "Enjoying KeyClick? A star on GitHub helps other people find it:"
  echo "  https://github.com/mooosakhan/keyclick"
else
  echo "Downloading KeyClick..."
  curl -fL --progress-bar -o "$TMP/keyclick.tar.gz" "$RELEASES/keyclick-linux.tar.gz"
  tar -xzf "$TMP/keyclick.tar.gz" -C "$TMP"
  pkill -TERM -f "$DEST/app/main.py" 2>/dev/null || true
  # Replace the app and sounds, keeping the Python packages from an earlier install.
  mkdir -p "$DEST"
  [ -d "$DEST/app/.venv" ] && mv "$DEST/app/.venv" "$TMP/venv"
  rm -rf "$DEST/app" "$DEST/sounds"
  mv "$TMP/keyclick/app" "$TMP/keyclick/sounds" "$DEST/"
  [ -d "$TMP/venv" ] && mv "$TMP/venv" "$DEST/app/.venv"
  "$DEST/app/install.sh"
fi
