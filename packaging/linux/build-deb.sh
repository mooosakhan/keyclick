#!/usr/bin/env bash
# Build keyclick_<version>_all.deb for Ubuntu/Debian into dist/.
#
# Layout inside the package:
#   /usr/bin/keyclick                         launcher command
#   /usr/lib/keyclick/app/                    the Python app (+ vendor/ for sounddevice)
#   /usr/lib/keyclick/sounds/                 switch sounds (the app looks next to app/)
#   /usr/share/applications/keyclick.desktop  app grid entry
#   /usr/share/icons/hicolor/scalable/apps/keyclick.svg
set -euo pipefail

VERSION="${VERSION:-1.0.3}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
APP="$ROOT/app"
PY="${PYTHON:-$ROOT/.venv/bin/python}"   # only used at build time, to render the icon and desktop entry
# Locate sounddevice without importing it: importing starts PortAudio, which fails on machines without audio (CI).
SITE="$("$PY" -c 'import importlib.util, os; print(os.path.dirname(importlib.util.find_spec("sounddevice").origin))')"
OUT="$ROOT/dist"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT
PKG="$BUILD/keyclick"

install -d "$PKG/DEBIAN" "$PKG/usr/bin" "$PKG/usr/lib/keyclick/app/vendor" \
  "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/scalable/apps" "$PKG/usr/share/doc/keyclick"

# App code and sounds
install -m 644 "$APP"/*.py "$PKG/usr/lib/keyclick/app/"
cp -r "$ROOT/sounds" "$PKG/usr/lib/keyclick/"
# Ubuntu 24.04 has no python3-sounddevice; it is pure Python (cffi ABI mode), so ship it.
install -m 644 "$SITE/sounddevice.py" "$SITE/_sounddevice.py" "$PKG/usr/lib/keyclick/app/vendor/"

# Launcher command
cat > "$PKG/usr/bin/keyclick" <<'SH'
#!/bin/sh
exec /usr/bin/python3 /usr/lib/keyclick/app/main.py "$@"
SH
chmod 755 "$PKG/usr/bin/keyclick"

# Desktop entry and icon, generated from the app's own code so they never drift
(cd "$APP" && "$PY" -c "
import autostart, logo
from pathlib import Path
Path('$PKG/usr/share/applications/keyclick.desktop').write_text(autostart._entry(Path('/usr/lib/keyclick/app/main.py')))
Path('$PKG/usr/share/icons/hicolor/scalable/apps/keyclick.svg').write_text(logo.svg())
")

LICENSE_SRC="$SITE/sounddevice-$("$PY" -c 'import importlib.metadata as m; print(m.version("sounddevice"))').dist-info/licenses/LICENSE"
{
  echo "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/"
  echo "Upstream-Name: KeyClick"
  echo
  echo "Files: usr/lib/keyclick/app/vendor/*"
  echo "Copyright: Matthias Geier and contributors"
  echo "License: MIT"
  [ -f "$LICENSE_SRC" ] && sed 's/^/ /; s/^ $/ ./' "$LICENSE_SRC"
} > "$PKG/usr/share/doc/keyclick/copyright"

# Maintainer scripts
cat > "$PKG/DEBIAN/postinst" <<'SH'
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
  # The person who ran the install (sudo, or pkexec from a graphical installer).
  U="${SUDO_USER:-}"
  if [ -z "$U" ] && [ -n "${PKEXEC_UID:-}" ]; then
    U="$(getent passwd "$PKEXEC_UID" | cut -d: -f1)"
  fi
  if [ -n "$U" ] && [ "$U" != "root" ]; then
    # KeyClick reads the keyboard through /dev/input, which needs the 'input' group.
    if ! id -nG "$U" | grep -qw input; then
      usermod -aG input "$U"
      echo "KeyClick: gave $U keyboard access. Log out and back in once so it hears every app."
    fi
    # Open KeyClick in that person's desktop session. Any older running copy
    # (an upgrade, or a .tar.gz install) quits first so the new version starts.
    UID_="$(id -u "$U")"
    if [ -S "/run/user/$UID_/bus" ] && command -v systemd-run >/dev/null; then
      pkill -TERM -u "$U" -f "keyclick(_app|/app)/main.py" 2>/dev/null && sleep 1 || true
      systemd-run --user --machine="$U@" --quiet --collect /usr/bin/keyclick >/dev/null 2>&1 \
        && echo "KeyClick: opened. Find it any time in your apps." || true
    fi
  fi
fi
exit 0
SH
chmod 755 "$PKG/DEBIAN/postinst"

cat > "$PKG/DEBIAN/prerm" <<'SH'
#!/bin/sh
set -e
# Quit running copies on uninstall so nothing keeps playing from deleted files.
if [ "$1" = "remove" ]; then
  pkill -TERM -f "/usr/lib/keyclick/app/main.py" 2>/dev/null || true
fi
exit 0
SH
chmod 755 "$PKG/DEBIAN/prerm"

# Debian policy: no group/world-writable files; 755 dirs, 644 files (except scripts).
find "$PKG" -type d -exec chmod 755 {} +
find "$PKG/usr" -type f ! -path "$PKG/usr/bin/*" -exec chmod 644 {} +

SIZE_KB="$(du -sk "$PKG/usr" | cut -f1)"
cat > "$PKG/DEBIAN/control" <<EOF
Package: keyclick
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Installed-Size: $SIZE_KB
Depends: python3 (>= 3.10), python3-pyqt6, python3-pyqt6.qtsvg, python3-numpy, python3-evdev, python3-cffi, libportaudio2
Maintainer: Moosa Khan <moosa.khan@saylaniwelfare.com>
Homepage: https://github.com/mooosakhan/keyclick
Description: Mechanical keyboard sounds for any keyboard
 KeyClick plays a recorded mechanical switch on every keypress, in every app,
 with stereo placement and low latency. 47 switches, quiet hours, a mute
 shortcut and a tray icon. Works on X11 and Wayland.
EOF

mkdir -p "$OUT"
rm -f "$OUT"/keyclick_*_all.deb
dpkg-deb --root-owner-group -Zxz --build "$PKG" "$OUT/keyclick_${VERSION}_all.deb" >/dev/null
# Stable name for the website's download button and install command.
cp "$OUT/keyclick_${VERSION}_all.deb" "$OUT/keyclick.deb"
echo "$OUT/keyclick_${VERSION}_all.deb"
