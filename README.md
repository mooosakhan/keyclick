<p align="center">
  <img src="website/public/assets/logo.svg" width="72" alt="KeyClick logo">
</p>

<h1 align="center">KeyClick</h1>

<p align="center">
  Mechanical keyboard sounds for any keyboard, in every app.
  <br>
  <a href="https://github.com/mooosakhan/keyclick/releases/latest">Download</a> ·
  <a href="docs/BUILDING.md">Build from source</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <a href="https://github.com/mooosakhan/keyclick/actions/workflows/ci.yml"><img src="https://github.com/mooosakhan/keyclick/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/mooosakhan/keyclick/releases/latest"><img src="https://img.shields.io/github/v/release/mooosakhan/keyclick" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/mooosakhan/keyclick" alt="License"></a>
</p>

<p align="center">
  <img src="website/public/assets/app.png" width="720" alt="KeyClick window">
</p>

KeyClick plays a recorded mechanical switch on every keypress, system-wide,
with low latency and stereo placement that follows where the key sits on the
keyboard.

- **47 switches**, each with several press variations and matching release sounds
- **Stereo placement**: keys on the left sound from the left
- **Natural variation**: random variation and slight pitch changes on every keystroke
- **Mute shortcut** (Ctrl+Alt+K by default), **quiet hours**, tray / menu bar icon
- **Launch at login**, light and dark themes
- Linux (X11 and Wayland), Windows and macOS

## Install

Get the latest build from the [Releases page](https://github.com/mooosakhan/keyclick/releases/latest).

### Ubuntu / Debian

```bash
sudo apt install ./keyclick.deb
```

The installer gives your user keyboard access (the `input` group). Log out and
back in once so KeyClick hears typing in every app.

### Other Linux

```bash
tar xzf keyclick-linux.tar.gz
keyclick/app/install.sh
```

### macOS

Open `KeyClick-<version>.dmg` and drag KeyClick into Applications. The app is
not notarized by Apple, so macOS will say it "can't verify KeyClick is free of
malware" or that it is "damaged". To allow it, open Terminal and run:

```bash
xattr -dr com.apple.quarantine /Applications/KeyClick.app
```

This only removes the downloaded-from-internet flag from KeyClick. Then open
KeyClick and turn it on under **System Settings → Privacy & Security → Input
Monitoring** and **Accessibility**.

### Windows

Run `KeyClick-Setup-<version>.exe`. If SmartScreen appears, click **More info →
Run anyway** (the installer is not code-signed).

## Run from source

```bash
git clone https://github.com/mooosakhan/keyclick
cd keyclick
python3 -m venv .venv
.venv/bin/pip install -r app/requirements.txt
.venv/bin/python app/main.py
```

On Linux you also need `sudo apt install libportaudio2` and
`sudo usermod -aG input $USER` (then log out and back in).

## Project layout

```
app/          the application (Python / PyQt6)
sounds/       switch recordings: wavtrim/ (press) and wavrel/ (release)
packaging/    build scripts for .deb, .tar.gz, macOS .dmg and Windows installer
website/      the Next.js landing page with an in-browser demo
docs/         architecture, building and release notes
.github/      CI, release automation, issue and PR templates
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for how the modules fit together.

## Adding sounds

Each switch is a set of 48 kHz mono or stereo WAV files:

```
sounds/wavtrim/<switch>_v0.wav, <switch>_v1.wav, …        press variations
sounds/wavrel/<switch>_v0_rel.wav, <switch>_v1_rel.wav, … release sounds (optional)
```

You can also point KeyClick at a folder of your own under **General → Sound library → Change…**.

## Contributing

Bug reports, sound packs and pull requests are welcome. Read
[CONTRIBUTING.md](CONTRIBUTING.md) first, and please follow the
[Code of Conduct](CODE_OF_CONDUCT.md).

## License

[MIT](LICENSE) © 2026 Moosa Khan
