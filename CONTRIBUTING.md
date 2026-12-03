# Contributing to KeyClick

Thanks for helping. Bug reports, new sound packs, fixes and features are all welcome.

## Getting set up

```bash
git clone https://github.com/mooosakhan/keyclick
cd keyclick
python3 -m venv .venv
.venv/bin/pip install -r app/requirements.txt ruff
.venv/bin/python app/main.py
```

On Linux, KeyClick reads the keyboard through `/dev/input`. Install
`libportaudio2` and add yourself to the `input` group
(`sudo usermod -aG input $USER`), then log out and back in.

## Before you open a pull request

- Run `.venv/bin/ruff check app packaging` and fix what it reports.
- Start the app and check your change: the window opens, sounds play while typing
  in other apps, and the mute shortcut works.
- Keep platform code where it belongs: only `key_listener.py` and
  `autostart.py` know about the OS; only `theme.py`, `widgets.py`, `pages.py`
  and `main.py` import Qt. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
- Add a line under **Unreleased** in [CHANGELOG.md](CHANGELOG.md) for anything
  a user would notice.

## Contributing sounds

Add WAV files under `sounds/wavtrim/<switch>_v<N>.wav` (press) and, optionally,
`sounds/wavrel/<switch>_v<N>_rel.wav` (release). Use 48 kHz 16-bit PCM, trim
leading silence, and keep each file to a single keystroke. Only submit
recordings you made yourself or that have a license allowing redistribution,
and say which in the pull request.

## Commit messages

Write short, imperative subjects ("Add quiet hours to tray menu"). Reference
issues with `Fixes #123` where it applies.

## Reporting bugs

Use the bug report template. Include your OS and version, desktop session
(X11 / Wayland), KeyClick version, and the output of running
`app/main.py` from a terminal if there is an error.
