#!/usr/bin/env python3
"""Export switch names, colours and measured tone from the app to website/lib/switches.json.

    .venv/bin/python website/scripts/switches.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app"))

import switches  # noqa: E402
from sound_library import SoundLibrary  # noqa: E402

lib = SoundLibrary(ROOT / "sounds").load()
hz = {n: switches.pitch_hz(lib.get(n).press) for n in lib.names}
rows = [
    {"id": n, "name": switches.nice_name(n), "color": switches.color(n), "ink": switches.ink_on(switches.color(n)),
     "modInk": switches.ink_on(switches.mix(switches.color(n), switches.INK, 0.42)), "tone": switches.tone_word(hz[n]), "takes": len(lib.get(n).press)}
    for n in sorted(hz, key=hz.get)
]
out = ROOT / "website" / "lib" / "switches.json"
out.write_text("[\n" + ",\n".join("  " + json.dumps(r) for r in rows) + "\n]\n")
print(f"{len(rows)} switches -> {out.relative_to(ROOT)}")
