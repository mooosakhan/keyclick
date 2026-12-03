#!/usr/bin/env bash
# Build KeyClick for macOS: packaging/dist/KeyClick.app and dist/KeyClick-<version>.dmg.
# Run on a Mac (Apple Silicon or Intel) from any folder:  bash packaging/macos/build.sh
# The app is built for the Mac's own chip (Apple Silicon builds don't run on Intel Macs and vice versa).
set -euo pipefail
VERSION="${KEYCLICK_VERSION:-1.0.3}"
export KEYCLICK_VERSION="$VERSION"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-python3}"
if ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
  echo "Python 3.10+ is needed (found: $("$PY" --version 2>&1))."
  echo "Install it with:  brew install python@3.12   or from https://www.python.org/downloads/macos/"
  echo "then run:  PYTHON=python3.12 bash packaging/macos/build.sh"
  exit 1
fi

echo "1/5  Python environment"
"$PY" -m venv .build-venv-mac
. .build-venv-mac/bin/activate
pip install -q --upgrade pip
pip install -q -r app/requirements.txt -r packaging/requirements-build.txt

echo "2/5  Icons"
python packaging/make_icons.py
iconutil -c icns packaging/build/keyclick.iconset -o packaging/build/keyclick.icns

echo "3/5  App (PyInstaller)"
pyinstaller --noconfirm --clean --distpath packaging/dist --workpath packaging/build/pyi packaging/keyclick.spec

echo "4/5  Signing (ad-hoc, so it runs on this and other Macs after 'Open Anyway')"
codesign --force --deep --sign - packaging/dist/KeyClick.app

echo "5/5  Disk image"
STAGE="$(mktemp -d)"
cp -R packaging/dist/KeyClick.app "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -quiet -volname KeyClick -srcfolder "$STAGE" -ov -format UDZO "packaging/dist/KeyClick-$VERSION.dmg"
rm -rf "$STAGE"
mkdir -p dist
cp "packaging/dist/KeyClick-$VERSION.dmg" dist/
echo "Done: dist/KeyClick-$VERSION.dmg  (app: packaging/dist/KeyClick.app)"
