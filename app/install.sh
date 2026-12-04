#!/usr/bin/env bash
# One-time setup for KeyClick on Linux. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")"
APP_DIR="$(pwd)"

if command -v apt >/dev/null && ! dpkg -s libportaudio2 >/dev/null 2>&1; then
  echo "Installing the audio backend (libportaudio2)…"
  sudo apt install -y libportaudio2
fi

if ! id -nG "$USER" | grep -qw input; then
  echo "Giving $USER keyboard access (input group)…"
  sudo usermod -aG input "$USER"
  RELOGIN=1
fi

echo "Setting up Python packages…"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

echo "Adding KeyClick to your apps…"
.venv/bin/python -c "
import autostart, logo
from pathlib import Path
autostart.integrate(Path('$APP_DIR/main.py'), logo.svg())
"
command -v update-desktop-database >/dev/null && update-desktop-database -q ~/.local/share/applications || true

echo "Starting KeyClick…"
setsid .venv/bin/python "$APP_DIR/main.py" >/dev/null 2>&1 < /dev/null &

echo
echo "Done. KeyClick is running and is in your apps (search for \"KeyClick\")."
echo "To start it from a terminal:  \"$APP_DIR/.venv/bin/python\" \"$APP_DIR/main.py\""
if [ "${RELOGIN:-0}" = 1 ]; then
  echo "Log out and back in once so KeyClick can hear typing in every app."
fi
echo
echo "Enjoying KeyClick? A star on GitHub helps other people find it:"
echo "  https://github.com/mooosakhan/keyclick"
