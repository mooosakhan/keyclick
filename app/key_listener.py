"""System-wide key capture.

Backends report keys with platform-neutral names ("A", "SPACE", "LEFTSHIFT"
...) through a single callback: on_key(name: str, pressed: bool). Autorepeat
is filtered out here so consumers only see real presses and releases.

Linux: evdev reads /dev/input directly, which works on both X11 and Wayland
but requires membership in the `input` group.
Windows and macOS: pynput (a low-level keyboard hook / a Quartz event tap). On
macOS that needs the Input Monitoring and Accessibility permissions.
"""
from __future__ import annotations

import select
import sys
import threading
import time
from collections.abc import Callable

KeyCallback = Callable[[str, bool], None]

PERMISSION_HINT = (
    "Can't read the keyboard. Run:  sudo usermod -aG input $USER  "
    "then log out and back in."
)


class KeyListener:
    """Interface. Subclasses call self._emit(name, pressed)."""

    def __init__(self, on_key: KeyCallback):
        self._on_key = on_key
        self.error: str | None = None

    def start(self) -> bool:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    @property
    def device_names(self) -> list[str]:
        return []

    def _emit(self, name: str, pressed: bool) -> None:
        try:
            self._on_key(name, pressed)
        except Exception as e:  # never let a consumer bug kill the listener thread
            print(f"key callback error: {e}", file=sys.stderr)


class EvdevKeyListener(KeyListener):
    RESCAN_SECONDS = 3.0

    def __init__(self, on_key: KeyCallback):
        super().__init__(on_key)
        self._devices: dict[str, object] = {}  # path -> InputDevice
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def device_names(self) -> list[str]:
        return sorted({d.name for d in list(self._devices.values())})

    def start(self) -> bool:
        try:
            import evdev  # noqa: F401
        except ImportError:
            self.error = "python-evdev is not installed."
            return False
        self._rescan()
        if not self._devices:
            self.error = PERMISSION_HINT
            return False
        self.error = None
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="evdev-listener", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1.0)
        for d in self._devices.values():
            try:
                d.close()
            except Exception:
                pass
        self._devices.clear()

    def _rescan(self) -> None:
        import evdev
        from evdev import ecodes

        for path in evdev.list_devices():
            if path in self._devices:
                continue
            try:
                dev = evdev.InputDevice(path)
            except OSError:
                continue  # no permission or vanished
            keys = dev.capabilities().get(ecodes.EV_KEY, [])
            # A real keyboard has letter keys; this skips mice, power buttons, etc.
            if ecodes.KEY_A in keys and ecodes.KEY_Z in keys and ecodes.KEY_SPACE in keys:
                self._devices[path] = dev
            else:
                dev.close()

    def _run(self) -> None:
        from evdev import ecodes

        next_scan = time.monotonic() + self.RESCAN_SECONDS
        while not self._stop.is_set():
            devs = list(self._devices.values())
            try:
                ready, _, _ = select.select(devs, [], [], 0.5)
            except (OSError, ValueError):
                ready = []
                self._drop_dead()
            for dev in ready:
                try:
                    for ev in dev.read():
                        # value: 1 = down, 0 = up, 2 = autorepeat (ignored)
                        if ev.type == ecodes.EV_KEY and ev.value in (0, 1):
                            self._emit(_key_name(ev.code), ev.value == 1)
                except OSError:  # unplugged
                    self._devices.pop(dev.path, None)
            if time.monotonic() >= next_scan:
                self._rescan()
                next_scan = time.monotonic() + self.RESCAN_SECONDS

    def _drop_dead(self) -> None:
        for path, dev in list(self._devices.items()):
            try:
                dev.fileno()
                select.select([dev], [], [], 0)
            except (OSError, ValueError):
                self._devices.pop(path, None)


def _key_name(code: int) -> str:
    from evdev import ecodes

    name = ecodes.KEY.get(code) or ecodes.BTN.get(code) or f"KEY_{code}"
    if isinstance(name, list):
        name = name[0]
    return name[4:] if name.startswith("KEY_") else name


class PynputKeyListener(KeyListener):
    """Windows (low-level keyboard hook) and macOS (Quartz event tap) via pynput.

    Keys are reported by physical position (virtual key code), so names match
    the evdev backend regardless of keyboard layout or modifiers.
    """

    def __init__(self, on_key: KeyCallback):
        super().__init__(on_key)
        self._listener = None
        self._held: set[str] = set()  # pynput repeats presses while held; filter them

    @property
    def device_names(self) -> list[str]:
        return ["System keyboard"] if self._listener and not self.error else []

    def start(self) -> bool:
        try:
            from pynput import keyboard
        except ImportError:
            self.error = "pynput is not installed."
            return False
        self._listener = keyboard.Listener(on_press=self._press, on_release=self._release)
        self._listener.daemon = True
        self._listener.start()
        if sys.platform == "darwin" and not getattr(self._listener, "IS_TRUSTED", True):
            self.error = (
                "macOS hasn't allowed KeyClick to read the keyboard yet. Open System Settings → "
                "Privacy & Security → Input Monitoring (and Accessibility), turn on KeyClick, "
                "then quit and reopen it."
            )
            return False
        self.error = None
        return True

    def stop(self) -> None:
        if self._listener:
            self._listener.stop()
            self._listener = None

    def _press(self, key):
        name = _pynput_name(key)
        if name and name not in self._held:
            self._held.add(name)
            self._emit(name, True)

    def _release(self, key):
        name = _pynput_name(key)
        if name and name in self._held:
            self._held.discard(name)
            self._emit(name, False)


# pynput Key enum name -> our key name
_PYNPUT_SPECIAL = {
    "space": "SPACE", "enter": "ENTER", "backspace": "BACKSPACE", "tab": "TAB", "esc": "ESC",
    "caps_lock": "CAPSLOCK", "shift": "LEFTSHIFT", "shift_l": "LEFTSHIFT", "shift_r": "RIGHTSHIFT",
    "ctrl": "LEFTCTRL", "ctrl_l": "LEFTCTRL", "ctrl_r": "RIGHTCTRL",
    "alt": "LEFTALT", "alt_l": "LEFTALT", "alt_r": "RIGHTALT", "alt_gr": "RIGHTALT",
    "cmd": "LEFTMETA", "cmd_l": "LEFTMETA", "cmd_r": "RIGHTMETA", "menu": "COMPOSE",
    "up": "UP", "down": "DOWN", "left": "LEFT", "right": "RIGHT", "delete": "DELETE",
    "home": "HOME", "end": "END", "page_up": "PAGEUP", "page_down": "PAGEDOWN", "insert": "INSERT",
    **{f"f{i}": f"F{i}" for i in range(1, 13)},
}

# Windows virtual-key codes for the main block
_WIN_VK = {
    **{0x41 + i: chr(0x41 + i) for i in range(26)}, **{0x30 + i: str(i) for i in range(10)},
    0xBA: "SEMICOLON", 0xBB: "EQUAL", 0xBC: "COMMA", 0xBD: "MINUS", 0xBE: "DOT", 0xBF: "SLASH",
    0xC0: "GRAVE", 0xDB: "LEFTBRACE", 0xDC: "BACKSLASH", 0xDD: "RIGHTBRACE", 0xDE: "APOSTROPHE",
}

# macOS kVK_ANSI_* codes (physical positions on an ANSI keyboard)
_MAC_VK = {
    0: "A", 1: "S", 2: "D", 3: "F", 4: "H", 5: "G", 6: "Z", 7: "X", 8: "C", 9: "V", 11: "B",
    12: "Q", 13: "W", 14: "E", 15: "R", 16: "Y", 17: "T", 18: "1", 19: "2", 20: "3", 21: "4",
    22: "6", 23: "5", 24: "EQUAL", 25: "9", 26: "7", 27: "MINUS", 28: "8", 29: "0",
    30: "RIGHTBRACE", 31: "O", 32: "U", 33: "LEFTBRACE", 34: "I", 35: "P", 37: "L", 38: "J",
    39: "APOSTROPHE", 40: "K", 41: "SEMICOLON", 42: "BACKSLASH", 43: "COMMA", 44: "SLASH",
    45: "N", 46: "M", 47: "DOT", 50: "GRAVE", 36: "ENTER", 48: "TAB", 49: "SPACE",
    51: "BACKSPACE", 53: "ESC",
}


def _pynput_name(key) -> str:
    name = getattr(key, "name", None)  # pynput.keyboard.Key members
    if name:
        return _PYNPUT_SPECIAL.get(name, name.upper())
    vk = getattr(key, "vk", None)
    table = _MAC_VK if sys.platform == "darwin" else _WIN_VK
    if vk is not None and vk in table:
        return table[vk]
    ch = getattr(key, "char", None)
    return ch.upper() if ch and ch.isalnum() else ""


def create_listener(on_key: KeyCallback) -> KeyListener:
    if sys.platform.startswith("linux"):
        return EvdevKeyListener(on_key)
    if sys.platform in ("win32", "darwin"):
        return PynputKeyListener(on_key)
    raise NotImplementedError(f"No key listener for {sys.platform} yet")
