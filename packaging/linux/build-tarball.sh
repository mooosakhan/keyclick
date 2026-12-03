#!/usr/bin/env bash
# Build keyclick-<version>-linux.tar.gz into dist/ for distributions without apt.
# Unpacks to keyclick/{app,sounds}; the person runs keyclick/app/install.sh.
set -euo pipefail

VERSION="${VERSION:-1.0.3}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$ROOT/dist"
BUILD="$(mktemp -d)"
trap 'rm -rf "$BUILD"' EXIT

install -d "$BUILD/keyclick/app"
install -m 644 "$ROOT"/app/*.py "$ROOT/app/requirements.txt" "$BUILD/keyclick/app/"
install -m 755 "$ROOT/app/install.sh" "$BUILD/keyclick/app/"
cp -r "$ROOT/sounds" "$BUILD/keyclick/"
install -m 644 "$ROOT/LICENSE" "$ROOT/README.md" "$BUILD/keyclick/"

mkdir -p "$OUT"
tar -C "$BUILD" -czf "$OUT/keyclick-${VERSION}-linux.tar.gz" keyclick
# Stable name for the website's download link.
cp "$OUT/keyclick-${VERSION}-linux.tar.gz" "$OUT/keyclick-linux.tar.gz"
echo "$OUT/keyclick-${VERSION}-linux.tar.gz"
