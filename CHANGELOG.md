# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Every switch has its own keycap colour, and the window takes its accent and
  keyboard colourway from the active one.
- Sort the library from deep to bright (measured from the samples) or A to Z.
- The Sound page draws the active switch's press and release waveforms.

### Changed
- Redesigned the app: a top bar replaces the sidebar, and the library is a tray
  of keycaps instead of cards.
- Redesigned the website around the same switch colours, with all 55 switches
  playable in the browser.
- Reorganized the repository for open source: `app/`, `sounds/`,
  `packaging/`, `website/`, `docs/`.
- Release builds are produced by GitHub Actions and published on GitHub Releases.

## [1.0.3] - 2026-12-03

### Added
- 47 switches with press variations and release sounds.
- Stereo placement, per-keystroke variation and pitch changes.
- Mute shortcut, quiet hours, favorites, launch at login, tray icon.
- Linux `.deb` and `.tar.gz`, macOS `.dmg`, Windows installer.

[Unreleased]: https://github.com/mooosakhan/keyclick/compare/v1.0.3...HEAD
[1.0.3]: https://github.com/mooosakhan/keyclick/releases/tag/v1.0.3
