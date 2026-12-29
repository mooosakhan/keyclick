"""What version this is, and how a newer one is recognised and installed.

No Qt and no network here: main.py's UpdateChecker asks GitHub once a day and
hands the answer to the Controller. KeyClick never updates itself; it shows a
notice with the install command, which also updates.
"""
from __future__ import annotations

import re
import sys

VERSION = "1.1.0"
REPO = "mooosakhan/keyclick"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
CHECK_EVERY_S = 24 * 60 * 60

_RAW = f"https://raw.githubusercontent.com/{REPO}/main/packaging"
_VERSION_RE = re.compile(r"v?(\d{1,5})\.(\d{1,5})\.(\d{1,5})", re.ASCII)


def parse(text: object) -> tuple[int, int, int] | None:
    """"v1.2.0" or "1.2.0" → (1, 2, 0). Anything else, pre-releases included → None."""
    m = _VERSION_RE.fullmatch(text) if isinstance(text, str) else None
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


def is_newer(version: object, than: str = VERSION) -> bool:
    new, old = parse(version), parse(than)
    return bool(new and old and new > old)


def notes_url(version: str) -> str:
    return f"https://github.com/{REPO}/releases/tag/v{version}"


def command() -> tuple[str, str]:
    """(where to paste it, the command) for this system."""
    if sys.platform == "win32":
        return "PowerShell", f"irm {_RAW}/windows/install.ps1 | iex"
    system = "macos" if sys.platform == "darwin" else "linux"
    return ("Terminal" if system == "macos" else "a terminal"), f"curl -fsSL {_RAW}/{system}/install.sh | bash"
