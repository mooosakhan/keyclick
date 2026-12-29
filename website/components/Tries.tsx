"use client";

import { useState } from "react";
import { Cap } from "./Cap";
import { useKeyClick } from "./KeyClickProvider";

const isPress = (e: React.KeyboardEvent) => (e.code === "Space" || e.code === "Enter") && !e.repeat;

/** Handlers that play the press on the way down and the release on the way up. */
function useHold(pan: number, onChange?: (down: boolean) => void) {
  const { audio } = useKeyClick();
  const set = (down: boolean) => { audio.press(down, pan); onChange?.(down); };
  return {
    onPointerDown: () => {
      set(true);
      const up = () => {
        set(false);
        removeEventListener("pointerup", up);
        removeEventListener("pointercancel", up);
      };
      addEventListener("pointerup", up);
      addEventListener("pointercancel", up);
    },
    onKeyDown: (e: React.KeyboardEvent) => { if (isPress(e)) set(true); },
    onKeyUp: (e: React.KeyboardEvent) => { if (isPress(e)) set(false); },
  };
}

export function Stereo() {
  const left = useHold(-0.9), middle = useHold(0), right = useHold(0.9);
  return (
    <div className="stereo">
      <Cap aria-label="Play on the left" {...left}>A</Cap>
      <Cap aria-label="Play in the middle" className="wide" {...middle} />
      <Cap aria-label="Play on the right" {...right}>L</Cap>
    </div>
  );
}

export function Hold() {
  const [state, setState] = useState<"idle" | "down" | "up">("idle");
  const hold = useHold(0, d => setState(d ? "down" : "up"));
  return (
    <div className="hold">
      <Cap aria-label="Hold and let go" {...hold} />
      <p aria-hidden="true">{state === "down" ? "Now let go" : state === "up" ? "Two sounds" : "Hold me"}</p>
    </div>
  );
}

export function MuteCombo() {
  const { soundOn, toggleSound } = useKeyClick();
  return (
    <div className="combo">
      <button type="button" aria-pressed={!soundOn} aria-label="Mute or unmute this page" className={soundOn ? "" : "latched"} onClick={toggleSound}>
        {["Ctrl", "Alt", "K"].map(k => <span className="cap as-span" key={k}><span>{k}</span></span>)}
      </button>
      <p aria-live="polite">{soundOn ? "This page is on" : "This page is muted"}</p>
    </div>
  );
}

export function SoundToggle() {
  const { soundOn, toggleSound } = useKeyClick();
  return (
    <button type="button" className="sound" aria-pressed={soundOn} onClick={toggleSound}>
      <svg aria-hidden="true"><use href={soundOn ? "#i-sound" : "#i-muted"} /></svg>
      Sound {soundOn ? "on" : "off"}
    </button>
  );
}
