"""Mix the demo video's sound track from the recorded switch samples.

usage: video_audio.py events.json out.wav duration_seconds

Each event is {t, down, sw, pan}. Presses pick a random take, releases play the
matching release take, and every hit gets a slight pitch change and constant-power
stereo placement, the same way the app and the website demo play them.
"""

import json
import random
import sys
import wave
from pathlib import Path

import numpy as np

RATE = 44100
SOUNDS = Path(__file__).resolve().parent.parent / "public" / "sounds"


def load(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        assert w.getsampwidth() == 2
        rate = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        data = data.reshape(-1, w.getnchannels()).mean(axis=1)
    if rate != RATE:  # some packs are 48 kHz
        data = np.interp(np.arange(0, len(data) - 1, rate / RATE), np.arange(len(data)), data)
    return data


def main() -> None:
    events_path, out_path, duration = sys.argv[1], sys.argv[2], float(sys.argv[3])
    events = json.loads(Path(events_path).read_text())
    manifest = json.loads((SOUNDS / "manifest.json").read_text())
    cache: dict[str, np.ndarray] = {}
    rng = random.Random(7)

    def sample(sw: str, kind: str, i: int) -> np.ndarray:
        key = f"{sw}/{kind}{i}"
        if key not in cache:
            cache[key] = load(SOUNDS / sw / f"{kind}{i}.wav")
        return cache[key]

    mix = np.zeros((int((duration + 1) * RATE), 2), dtype=np.float32)
    last: dict[float, int] = {}  # pan -> last press take, so the release matches
    for e in events:
        presses, releases = manifest[e["sw"]]
        if e["down"]:
            i = rng.randrange(presses)
            last[e["pan"]] = i
            s, gain = sample(e["sw"], "p", i), 1.0
        else:
            i = min(last.get(e["pan"], 0), releases - 1)
            s, gain = sample(e["sw"], "r", i), 0.6
        # slight pitch change by resampling
        rate = 1 + rng.uniform(-0.03, 0.03)
        idx = np.arange(0, len(s) - 1, rate)
        s = np.interp(idx, np.arange(len(s)), s) * gain * rng.uniform(0.9, 1.0)
        angle = (e["pan"] * 0.8 + 1) * np.pi / 4
        start = int(e["t"] * RATE)
        end = min(start + len(s), len(mix))
        mix[start:end, 0] += s[: end - start] * np.cos(angle)
        mix[start:end, 1] += s[: end - start] * np.sin(angle)

    mix = mix[: int(duration * RATE)]
    peak = np.abs(mix).max()
    if peak > 0.89:
        mix *= 0.89 / peak
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    main()
