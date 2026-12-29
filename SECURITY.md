# Security Policy

KeyClick reads keyboard events system-wide in order to play sounds. It never
records, stores or sends what you type. It only uses which key was pressed to
choose the sound and stereo position.

Its only network request is a daily one to GitHub's public API, asking for the
latest version number. It carries nothing about you or your typing, and
**General → Updates** turns it off.

## Supported versions

Only the latest release receives fixes.

## Reporting a vulnerability

Please don't open a public issue. Use GitHub's
[private vulnerability reporting](https://github.com/mooosakhan/keyclick/security/advisories/new)
or email moosa.khan@saylaniwelfare.com. You'll get a reply within a week.
