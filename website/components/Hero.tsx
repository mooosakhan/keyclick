"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { KEYS, PLATFORM_LABELS, ROWS, SWITCHES } from "@/lib/keyboard";
import { usePlatform } from "@/lib/usePlatform";
import { Icon, type IconName } from "./Icons";
import { useKeyClick } from "./KeyClickProvider";

const ICONS: Record<string, IconName> = { Backspace: "i-del", Enter: "i-ret", ShiftLeft: "i-shift", ShiftRight: "i-shift" };

const PREVENT = ["Space", "Quote", "Slash", "Tab", "Backspace", "Backquote"];

const isField = (el: EventTarget | null) =>
  el instanceof HTMLElement &&
  ((["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName) && (el as HTMLInputElement).type !== "checkbox") ||
    el.isContentEditable);

// Space and Enter on a focused control should work that control, not type.
const activates = (e: KeyboardEvent) =>
  (e.code === "Space" || e.code === "Enter") && e.target instanceof Element && !!e.target.closest("a, button");

/** The hero: a headline that turns into whatever you type, above a working keyboard. */
export function Hero({ children }: { children: React.ReactNode }) {
  const { current, step, press, releaseAll, toggleSound } = useKeyClick();
  const labels = PLATFORM_LABELS[usePlatform()];
  const [down, setDown] = useState<Set<string>>(() => new Set());
  const [text, setText] = useState("");
  const [wpm, setWpm] = useState(0);
  const stamps = useRef<number[]>([]);

  const keyDown = useCallback((code: string, on: boolean) => {
    setDown(prev => {
      const next = new Set(prev);
      if (on) next.add(code); else next.delete(code);
      return next;
    });
  }, []);

  const updateWpm = useCallback(() => {
    const now = performance.now();
    stamps.current = stamps.current.filter(t => now - t < 8000);
    if (stamps.current.length < 3) return setWpm(0);
    const span = Math.max(2000, now - stamps.current[0]);
    setWpm(Math.round(stamps.current.length / 5 / (span / 60000)));
  }, []);

  const type = useCallback((code: string) => {
    const ch = KEYS[code]?.char;
    if (ch) stamps.current.push(performance.now());
    setText(t => {
      if (code === "Backspace") return t.slice(0, -1);
      if (code === "Enter") return "";
      return t + (ch ?? "");
    });
    updateWpm();
  }, [updateWpm]);

  useEffect(() => {
    const id = setInterval(updateWpm, 1000);
    return () => clearInterval(id);
  }, [updateWpm]);

  // Physical keyboard
  useEffect(() => {
    const held = new Set<string>();
    const onDown = (e: KeyboardEvent) => {
      if (isField(e.target) || activates(e) || !KEYS[e.code]) return;
      if (e.ctrlKey && e.altKey && e.code === "KeyK" && !e.repeat) toggleSound(); // same as the app
      const shortcut = e.ctrlKey || e.metaKey || e.altKey;
      if (!shortcut && PREVENT.includes(e.code)) e.preventDefault();
      if (e.repeat || held.has(e.code)) return;
      held.add(e.code);
      keyDown(e.code, true);
      press(e.code, true);
      if (!shortcut) type(e.code);
    };
    const onUp = (e: KeyboardEvent) => {
      if (!held.delete(e.code)) return;
      keyDown(e.code, false);
      press(e.code, false);
    };
    const onBlur = () => {
      held.clear();
      setDown(new Set());
      releaseAll();
    };
    document.addEventListener("keydown", onDown);
    document.addEventListener("keyup", onUp);
    addEventListener("blur", onBlur);
    return () => {
      document.removeEventListener("keydown", onDown);
      document.removeEventListener("keyup", onUp);
      removeEventListener("blur", onBlur);
    };
  }, [keyDown, press, releaseAll, toggleSound, type]);

  // Pointer / touch on the on-screen keys
  const onKeyPointerDown = (e: React.PointerEvent<HTMLButtonElement>, code: string) => {
    e.preventDefault();
    const k = e.currentTarget;
    k.setPointerCapture?.(e.pointerId);
    keyDown(code, true);
    press(code, true);
    type(code);
    const up = () => {
      keyDown(code, false);
      press(code, false);
      k.removeEventListener("pointerup", up);
      k.removeEventListener("pointercancel", up);
    };
    k.addEventListener("pointerup", up);
    k.addEventListener("pointercancel", up);
  };

  return (
    <div className="wrap" id="demo">
      <div className="headline">
        <h1 className={text ? "away" : undefined}>Make any keyboard sound mechanical.</h1>
        {text && <p className="typed" aria-hidden="true"><span>{text.slice(-120)}<i className="caret" /></span></p>}
      </div>
      {children}

      <div className="board" aria-label="Interactive keyboard">
        <div className="strip">
          <button className="mini" onClick={() => step(-1)} aria-label="Previous switch"><Icon name="i-left" /></button>
          <button className="mini" onClick={() => step(1)} aria-label="Next switch"><Icon name="i-right" /></button>
          <p aria-live="polite"><b>{current.name}</b> {current.tone}, {current.takes} takes</p>
          {wpm > 0 && <span className="wpm">{wpm} wpm</span>}
          <a href="#switches">All {SWITCHES.length} switches</a>
        </div>
        {ROWS.map((row, i) => (
          <div className="row" key={i}>
            {row.map(k => {
              const label = labels[k.code] ?? k.label;
              const icon = ICONS[k.code];
              return (
                <button
                  key={k.code}
                  className={`key ${k.cls}${k.code.startsWith("Key") ? " letter" : ""}${k.code === "Space" ? " space" : ""}${down.has(k.code) ? " down" : ""}`}
                  style={{ "--w": k.width } as React.CSSProperties}
                  tabIndex={-1}
                  aria-label={label || "space"}
                  onPointerDown={e => onKeyPointerDown(e, k.code)}
                >
                  <span>{icon ? <Icon name={icon} /> : label}</span>
                </button>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}
