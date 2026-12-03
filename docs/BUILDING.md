# Building KeyClick

Each package has to be built on its own system. PyInstaller and Apple's tools
don't cross-compile.

| Platform | Built on | Command | Result |
|---|---|---|---|
| Ubuntu / Debian | Linux | `packaging/linux/build-deb.sh` | `dist/keyclick_<version>_all.deb` |
| Any Linux | Linux | `packaging/linux/build-tarball.sh` | `dist/keyclick-<version>-linux.tar.gz` |
| macOS | a Mac | `bash packaging/macos/build.sh` | `dist/KeyClick-<version>.dmg` |
| Windows | a Windows PC | `powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1` | `dist\KeyClick-Setup-<version>.exe` |

Set the version before a build: `VERSION=1.0.3` for the Linux scripts,
`KEYCLICK_VERSION=1.0.3` for macOS and Windows.

The Linux `.deb` build needs a Python with the app's requirements installed
(`python3 -m venv .venv && .venv/bin/pip install -r app/requirements.txt`), or
`PYTHON=/path/to/python`.

## Releases

You don't normally build by hand. Pushing a tag like `v1.0.4` runs
`.github/workflows/release.yml`, which builds the `.deb`, the `.tar.gz`, the
macOS `.dmg` and the Windows installer on GitHub's runners and attaches them to
a GitHub Release. See [RELEASING.md](RELEASING.md).

---

## macOS, step by step

You need the project folder on the Mac and an internet connection (about 300 MB
of Python packages are downloaded the first time).

1. **Get the project on the Mac.** `git clone https://github.com/mooosakhan/keyclick`,
   or download the source zip from GitHub and unzip it. The result is a
   `keyclick` folder.

2. **Open Terminal.** Press ⌘ Space, type `Terminal`, press Return.

3. **Install Apple's command-line tools** (they include `iconutil`, `codesign`
   and `hdiutil`). Skip this if they're already installed:
   ```bash
   xcode-select --install
   ```

4. **Check Python 3.10 or later.** Run `python3 --version`. If it prints 3.9 or
   older, or isn't found, install Python from
   <https://www.python.org/downloads/macos/> (the "macOS 64-bit universal2
   installer"), then open a new Terminal window.

5. **Build.** In Terminal, type `cd ` (with a space), drag the `keyclick` folder
   into the window, press Return, then run:
   ```bash
   bash packaging/macos/build.sh
   ```
   It takes a few minutes and ends with
   `Done: dist/KeyClick-<version>.dmg`.

6. **Try it on that Mac.**
   - Open `dist/KeyClick-<version>.dmg` and drag KeyClick into Applications.
   - Open KeyClick from Applications. The first time, macOS blocks it because
     it isn't from a registered developer. Open **System Settings → Privacy &
     Security**, scroll down, and click **Open Anyway** next to KeyClick.
   - KeyClick asks macOS to read the keyboard. In **System Settings → Privacy &
     Security**, turn KeyClick on under **Input Monitoring** and under
     **Accessibility**, then quit KeyClick (menu bar icon → Quit) and open it
     again.
   - Type anywhere. You should hear the sounds.


Things to check on the Mac: the window opens, the menu bar icon appears, sounds
play while typing in other apps, Ctrl+Alt+K mutes, and the System / Light /
Dark theme switch works.

**About Apple Silicon and Intel:** the build only runs on Macs with the same
chip as the one it was built on. An M1/M2/M3/M4 Mac builds for Apple Silicon
Macs, which covers nearly every Mac sold since 2021.

**About the "Open Anyway" step:** every user has to do it, because the app is
signed ad-hoc only. Removing it requires an Apple Developer account ($99/year),
a Developer ID certificate, and notarizing the app with `notarytool`.

---

## Windows, step by step

1. Install **Python 3.12** from <https://www.python.org/downloads/windows/>.
   Tick **"Add python.exe to PATH"** during setup.
2. Install **Inno Setup 6** from <https://jrsoftware.org/isdl.php>. It makes
   the installer.
3. Clone or download the project, then open **PowerShell** in the
   `keyclick` folder (Shift + right-click the folder → "Open PowerShell window
   here").
4. Run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
   ```
5. The result is `dist\KeyClick-Setup-<version>.exe`. Running it installs
   KeyClick for the current user (no admin prompt), adds it to the Start menu
   and opens it. KeyClick turns on "Launch at login" the first time it runs.

Windows shows a SmartScreen warning ("Windows protected your PC") because the
installer isn't code-signed: click **More info → Run anyway**. Removing it
requires a code-signing certificate.

Windows needs no keyboard permission. KeyClick hears every app straight away.
