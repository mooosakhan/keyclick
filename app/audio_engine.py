"""Low-latency keyboard sound engine.

A single output stream with a fixed pool of voices mixed in the audio
callback. Triggering a sound only appends to a queue, so it is safe to call
from any thread (key listener, UI) and never blocks or allocates on disk.

Swift port: AVAudioEngine + AVAudioSourceNode render block with the same
voice-pool mixer, or a pool of AVAudioPlayerNode + AVAudioUnitVarispeed.
"""
from __future__ import annotations

import collections
import math
import random
import threading

import numpy as np

from sound_library import SAMPLE_RATE, SwitchSounds

MAX_VOICES = 32


class _Voice:
    __slots__ = ("buf", "pos", "rate", "gl", "gr", "delay")

    def __init__(self, buf, rate, gl, gr, delay):
        self.buf, self.pos, self.rate, self.gl, self.gr, self.delay = buf, 0.0, rate, gl, gr, delay


class AudioEngine:
    def __init__(self):
        self.volume = 0.8
        self.release_enabled = True
        self.release_volume = 0.6
        self.randomize_variations = True
        self.pitch_random_pct = 2.0

        self._sounds: SwitchSounds | None = None
        self._pending: collections.deque[_Voice] = collections.deque()
        self._voices: list[_Voice] = []
        self._stream = None
        self._lock = threading.Lock()  # guards stream start/stop only
        self._last_variation = 0
        self.error: str | None = None

    # ---- lifecycle -------------------------------------------------------
    def start(self, buffer_frames: int = 256) -> bool:
        with self._lock:
            self._close_stream()
            try:
                import sounddevice as sd  # lazy, so a missing PortAudio is reported, not fatal

                self._stream = sd.OutputStream(
                    samplerate=SAMPLE_RATE, channels=2, dtype="float32",
                    blocksize=buffer_frames, latency="low", callback=self._callback,
                )
                self._stream.start()
                self.error = None
                return True
            except Exception as e:  # device busy, no PortAudio, etc.
                self._stream = None
                self.error = str(e)
                return False

    def stop(self) -> None:
        with self._lock:
            self._close_stream()

    def _close_stream(self):
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    # ---- public API ------------------------------------------------------
    def set_sounds(self, sounds: SwitchSounds | None) -> None:
        self._sounds = sounds
        self._last_variation = 0

    def play_press(self, pan: float = 0.0) -> None:
        s = self._sounds
        if s and s.press:
            i = self._pick(len(s.press))
            self._last_variation = i
            self._trigger(s.press[i], 1.0, pan)

    def play_release(self, pan: float = 0.0, delay_s: float = 0.0) -> None:
        s = self._sounds
        if not (s and s.release and self.release_enabled):
            return
        # Prefer the release recorded with the last press variation.
        i = self._last_variation if self._last_variation < len(s.release) else self._pick(len(s.release))
        self._trigger(s.release[i], self.release_volume, pan, delay_s)

    def preview(self, sounds: SwitchSounds | None = None) -> None:
        """One demo keystroke: press now, release ~90 ms later. Plays `sounds`
        if given (auditioning a switch) without making it the active one."""
        s = sounds or self._sounds
        if not (s and s.press):
            return
        i = self._pick(len(s.press))
        self._trigger(s.press[i], 1.0, 0.0)
        if s.release and self.release_enabled:
            self._trigger(s.release[min(i, len(s.release) - 1)], self.release_volume, 0.0, 0.09)

    # ---- internals -------------------------------------------------------
    def _pick(self, n: int) -> int:
        return random.randrange(n) if self.randomize_variations else 0

    def _trigger(self, buf: np.ndarray, gain: float, pan: float, delay_s: float = 0.0) -> None:
        g = gain * self.volume
        if g <= 0.0:
            return
        pan = max(-1.0, min(1.0, pan))
        gl = g * (1.0 - max(0.0, pan))
        gr = g * (1.0 + min(0.0, pan))
        p = self.pitch_random_pct / 100.0
        rate = 1.0 + random.uniform(-p, p) if p > 0 else 1.0
        self._pending.append(_Voice(buf, rate, gl, gr, int(delay_s * SAMPLE_RATE)))

    def _callback(self, outdata, frames, _time, _status):
        out = outdata
        out.fill(0.0)
        voices = self._voices
        while self._pending:
            voices.append(self._pending.popleft())
        if len(voices) > MAX_VOICES:  # steal the oldest
            del voices[: len(voices) - MAX_VOICES]

        alive = []
        for v in voices:
            start = 0
            if v.delay:
                if v.delay >= frames:
                    v.delay -= frames
                    alive.append(v)
                    continue
                start, v.delay = v.delay, 0
            n_out = frames - start
            last = len(v.buf) - 1  # final sample is the zero pad
            if v.rate == 1.0:
                i0 = int(v.pos)
                n = min(n_out, last - i0)
                chunk = v.buf[i0:i0 + n]
            else:
                n = min(n_out, max(0, math.ceil((last - v.pos) / v.rate)))
                idx = v.pos + np.arange(n, dtype=np.float64) * v.rate
                i = idx.astype(np.int64)
                frac = (idx - i).astype(np.float32)
                b = v.buf
                chunk = b[i] + (b[i + 1] - b[i]) * frac
            if n > 0:
                out[start:start + n, 0] += chunk * v.gl
                out[start:start + n, 1] += chunk * v.gr
            v.pos += n * v.rate
            if v.pos < last:
                alive.append(v)
        self._voices = alive
        np.clip(out, -1.0, 1.0, out=out)
