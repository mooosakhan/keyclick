"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { DEFAULT_SWITCH, FEATURED, KEYS, PLATFORM_LABELS, ROWS, niceName } from "@/lib/keyboard";
import { usePlatform } from "@/lib/usePlatform";
import { Icon, type IconName } from "./Icons";
import { useKeyClick } from "./KeyClickProvider";

const ICONS: Record<string, IconName> = { Backspace: "i-del", Enter: "i-ret", ShiftLeft: "i-shift", ShiftRight: "i-shift" };

const PREVENT = ["Space", "Quote", "Slash", "Tab", "Backspace", "Backquote"];

const isField = (el: EventTarget | null) =>
  el instanceof HTMLElement &&
  ((["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName) && (el as HTMLInputElement).type !== "checkbox") ||
    el.isContentEditable);

export function Demo() {
  const { audio, press, releaseAll } = useKeyClick();
  const labels = PLATFORM_LABELS[usePlatform()];
  const [current, setCurrent] = useState(DEFAULT_SWITCH);
  const [down, setDown] = useState<Set<string>>(() => new Set());
  const [text, setText] = useState<string | null>(null);
  const [wpm, setWpm] = useState(0);
  const [overflow, setOverflow] = useState(false);
  const stamps = useRef<number[]>([]);
  const typedRef = useRef<HTMLDivElement>(null);
  const textRef = useRef<HTMLSpanElement>(null);
  const caretRef = useRef<HTMLSpanElement>(null);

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
      t ??= "";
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

  // Start on the left; once the line is full, keep the newest characters in view.
  useLayoutEffect(() => {
    const box = typedRef.current, t = textRef.current, c = caretRef.current;
    if (box && t && c) setOverflow(t.offsetWidth + c.offsetWidth > box.clientWidth);
  }, [text]);

  // Physical keyboard
  useEffect(() => {
    const held = new Set<string>();
    const onDown = (e: KeyboardEvent) => {
      if (isField(e.target) || !KEYS[e.code]) return;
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
  }, [keyDown, press, releaseAll, type]);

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
    <div className="demo" id="demo">
      <div className="chips" role="group" aria-label="Switch sound">
        {FEATURED.map(n => (
          <button
            key={n}
            type="button"
            className="chip"
            aria-pressed={current === n}
            onClick={e => { setCurrent(n); e.currentTarget.blur(); audio.select(n); }}
          >
            {niceName(n)}
          </button>
        ))}
      </div>
      <div className="readout">
        <div className={"typed" + (overflow ? " overflow" : "")} ref={typedRef}>
          {text === null ? (
            <span className="hint">Start typing to hear it</span>
          ) : (
            <><span ref={textRef}>{text.slice(-80)}</span><span className="caret" ref={caretRef} /></>
          )}
        </div>
        {wpm > 0 && <span className="stat-wpm">{wpm} wpm</span>}
      </div>
      <div className="board-wrap">
        <div className="board-fit">
          <div className="board" aria-label="Interactive keyboard">
            {ROWS.map((row, i) => (
              <div className="row" key={i}>
                {row.map(k => {
                  const label = labels[k.code] ?? k.label;
                  const icon = ICONS[k.code];
                  return (
                    <button
                      key={k.code}
                      className={`key ${k.cls}${down.has(k.code) ? " down" : ""}`}
                      style={{ "--w": k.width } as React.CSSProperties}
                      tabIndex={-1}
                      aria-label={label || "space"}
                      onPointerDown={e => onKeyPointerDown(e, k.code)}
                    >
                      <span className="cap">{icon ? <Icon name={icon} /> : label}</span>
                    </button>
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
