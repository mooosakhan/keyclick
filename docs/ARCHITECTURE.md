# Architecture

KeyClick is a Python / PyQt6 desktop app. The code is in `app/`; the switch
sounds are in `sounds/`.

## One-time setup

```bash
sudo apt install libportaudio2          # audio backend used by sounddevice
sudo usermod -aG input $USER            # lets evdev read keyboards; log out and back in
python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt
```

## Run

```bash
.venv/bin/python app/main.py            # window + tray icon
.venv/bin/python app/main.py --hidden   # start in the tray
```

Sounds are read from `sounds/wavtrim` and `sounds/wavrel`,
or from `sound_dir` in the config. Settings persist in
`~/.config/keyclick/config.json`.

## Using it

- **Library** (Ctrl+1): search (Ctrl+F) and browse every switch with its real waveform.
  Click a card to use it, ▶ to audition without switching, ★ to pin it to Favorites.
  The keyboard in the "Now playing" panel lights up as you type anywhere.
- **Sound** (Ctrl+2): volume, stereo width, release sounds, per-keystroke variation,
  pitch variation and output latency.
- **General** (Ctrl+3): record the mute shortcut, launch at login, open in tray,
  quiet hours, sound folder, and keyboard/audio status.
- The top bar shows whether KeyClick is listening and has the master on/off switch
  and volume. The tray menu can switch sounds (favorites first) without opening the window.

## Modules

| File | Role | Swift counterpart |
|---|---|---|
| `config.py` | dataclass ⇄ JSON | `Codable` struct in `UserDefaults` |
| `sound_library.py` | scan + preload WAVs as float32, trim end-of-file bleed | `AVAudioPCMBuffer` cache |
| `audio_engine.py` | 32-voice mixer, pan, pitch jitter, release, audition | `AVAudioEngine` + source node |
| `key_listener.py` | evdev backend → `on_key(name, pressed)` | `CGEventTap` |
| `controller.py` | app state, key→pan map, hotkey, quiet hours, favorites, observers | `ObservableObject` |
| `autostart.py` | launch at login (`~/.config/autostart`) | `SMAppService` |
| `updates.py` | this version, version comparison, the update command | `Bundle` version + a small struct |
| `theme.py` | light/dark colour tokens + stylesheet | asset-catalog colours |
| `widgets.py` | custom-painted controls (keycaps, toggle, keyboard view…) | SwiftUI views |
| `pages.py` | Library / Sound / General screens | SwiftUI views |
| `main.py` | window, top bar, tray, app wiring | `App` + `MenuBarExtra` |

Only the UI files (`theme.py`, `widgets.py`, `pages.py`, `main.py`) import Qt;
only `key_listener.py` and `autostart.py` know about Linux.
