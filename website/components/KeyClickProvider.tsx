"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { KeyAudio } from "@/lib/audio";
import { DEFAULT_SWITCH, KEYS, SWITCH, SWITCHES, type Switch } from "@/lib/keyboard";

type KeyClick = {
  audio: KeyAudio;
  /** The chosen switch. It sets the page's colours as well as the sound. */
  current: Switch;
  select: (id: string) => void;
  /** Move through the list, from deep to bright, wrapping at the ends. */
  step: (by: number) => void;
  soundOn: boolean;
  toggleSound: () => void;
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
  const [id, setId] = useState(DEFAULT_SWITCH);
  const [soundOn, setSoundOn] = useState(true);
  const [held, setHeld] = useState(0);
  const current = SWITCH[id];

  const select = useCallback((next: string) => {
    setId(next);
    audio.select(next);
  }, [audio]);

  const step = useCallback((by: number) => {
    const i = SWITCHES.findIndex(s => s.id === audio.current);
    select(SWITCHES[(i + by + SWITCHES.length) % SWITCHES.length].id);
  }, [audio, select]);

  const toggleSound = useCallback(() => {
    audio.soundOn = !audio.soundOn;
    setSoundOn(audio.soundOn);
  }, [audio]);

  // The whole page is painted from these; globals.css derives every other tone.
  useEffect(() => {
    const root = document.documentElement.style;
    root.setProperty("--sw", current.color);
    root.setProperty("--on", current.ink);
    root.setProperty("--mod-ink", current.modInk);
  }, [current]);

  const press = useCallback((code: string, down: boolean) => {
    setHeld(n => Math.max(0, n + (down ? 1 : -1)));
    audio.press(down, (KEYS[code]?.pan ?? 0) * 0.75);
  }, [audio]);

  const releaseAll = useCallback(() => setHeld(0), []);

  // Buttons click on press and release, panned by where they sit on screen. The caps in
  // the tray play their own sample instead.
  useEffect(() => {
    const onDown = (e: PointerEvent) => {
      if (e.button !== 0) return;
      const el = (e.target as Element | null)?.closest<HTMLElement>(".btn, .tab");
      if (!el) return;
      const r = el.getBoundingClientRect();
      const p = ((r.left + r.width / 2) / innerWidth * 2 - 1) * 0.75;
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

  // A mouse click leaves focus on the button, and the next space typed would click it again.
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (e.detail > 0) (e.target as Element | null)?.closest<HTMLElement>("button")?.blur();
    };
    addEventListener("click", onClick);
    return () => removeEventListener("click", onClick);
  }, []);

  // Fetch the manifest early, and start audio on the first click anywhere so the
  // first keystroke already has sounds decoded.
  useEffect(() => {
    audio.getManifest().catch(() => {});
    const start = () => audio.ensure();
    addEventListener("pointerdown", start, { capture: true, once: true });
    return () => removeEventListener("pointerdown", start, { capture: true });
  }, [audio]);

  const value = useMemo(
    () => ({ audio, current, select, step, soundOn, toggleSound, logoPressed: held > 0, press, releaseAll }),
    [audio, current, select, step, soundOn, toggleSound, held, press, releaseAll],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
