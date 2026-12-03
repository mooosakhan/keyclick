"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { KeyAudio } from "@/lib/audio";
import { DEFAULT_SWITCH, KEYS } from "@/lib/keyboard";

type KeyClick = {
  audio: KeyAudio;
  spatial: boolean;
  setSpatial: (on: boolean) => void;
  /** Current stereo position of the last key, -1 to 1. */
  pan: number;
  /** True while any key (or the logo) is held: the logo keycap sinks. */
  logoPressed: boolean;
  /** Play a key's press or release sound and track how many keys are held. */
  press: (code: string, down: boolean) => void;
  /** Forget every held key, e.g. when the window loses focus. */
  releaseAll: () => void;
};

const Ctx = createContext<KeyClick | null>(null);

export function useKeyClick() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useKeyClick must be used inside <KeyClickProvider>");
  return v;
}

export function KeyClickProvider({ children }: { children: React.ReactNode }) {
  const audio = useMemo(() => new KeyAudio(DEFAULT_SWITCH), []);
  const [spatial, setSpatialState] = useState(true);
  const [pan, setPan] = useState(0);
  const [held, setHeld] = useState(0);
  const spatialRef = useRef(spatial);

  const setSpatial = useCallback((on: boolean) => {
    spatialRef.current = on;
    setSpatialState(on);
    if (!on) setPan(0);
  }, []);

  const press = useCallback((code: string, down: boolean) => {
    const p = spatialRef.current ? (KEYS[code]?.pan ?? 0) * 0.75 : 0;
    if (down) setPan(p);
    setHeld(n => Math.max(0, n + (down ? 1 : -1)));
    audio.press(down, p);
  }, [audio]);

  const releaseAll = useCallback(() => setHeld(0), []);

  // Every button on the page is a keycap: it clicks on press and release, panned by
  // where it sits on screen. Chips play their own sample, so they only sink.
  useEffect(() => {
    const onDown = (e: PointerEvent) => {
      if (e.button !== 0) return;
      const el = (e.target as Element | null)?.closest<HTMLElement>(".btn, .tab");
      if (!el) return;
      const r = el.getBoundingClientRect();
      const p = spatialRef.current ? ((r.left + r.width / 2) / innerWidth * 2 - 1) * 0.75 : 0;
      audio.press(true, p);
      const up = () => {
        audio.press(false, p);
        removeEventListener("pointerup", up);
        removeEventListener("pointercancel", up);
      };
      addEventListener("pointerup", up);
      addEventListener("pointercancel", up);
    };
    addEventListener("pointerdown", onDown);
    return () => removeEventListener("pointerdown", onDown);
  }, [audio]);

  // Fetch the manifest early, and start audio on the first click anywhere so the
  // first keystroke already has sounds decoded.
  useEffect(() => {
    audio.getManifest().catch(() => {});
    const start = () => audio.ensure();
    addEventListener("pointerdown", start, { capture: true, once: true });
    return () => removeEventListener("pointerdown", start, { capture: true });
  }, [audio]);

  const value = useMemo(
    () => ({ audio, spatial, setSpatial, pan, logoPressed: held > 0, press, releaseAll }),
    [audio, spatial, setSpatial, pan, held, press, releaseAll],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
