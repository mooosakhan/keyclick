"use client";

import { SWITCHES, TONES } from "@/lib/keyboard";
import { Cap } from "./Cap";
import { useKeyClick } from "./KeyClickProvider";

/** Every switch as a keycap, in rows from the deepest sound to the brightest. */
export function Tray() {
  const { current, select } = useKeyClick();
  return (
    <div className="tray">
      {TONES.map(tone => (
        <div className="tone" key={tone}>
          <h3>{tone}</h3>
          <ul>
            {SWITCHES.filter(s => s.tone === tone).map(s => (
              <li key={s.id}>
                <Cap
                  id={`sw-${s.id}`}
                  color={s.color}
                  latched={s.id === current.id}
                  aria-pressed={s.id === current.id}
                  aria-labelledby={`nm-${s.id}`}
                  onClick={() => select(s.id)}
                />
                <label id={`nm-${s.id}`} htmlFor={`sw-${s.id}`}>{s.name}</label>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
