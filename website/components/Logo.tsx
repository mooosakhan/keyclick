"use client";

import { useKeyClick } from "./KeyClickProvider";

// The logo is a keycap: it sinks while any key is held, and can be pressed itself.
export function Logo() {
  const { logoPressed, press } = useKeyClick();

  const onPointerDown = (e: React.PointerEvent) => {
    e.preventDefault();
    press("Space", true);
    const up = () => {
      press("Space", false);
      removeEventListener("pointerup", up);
      removeEventListener("pointercancel", up);
    };
    addEventListener("pointerup", up);
    addEventListener("pointercancel", up);
  };

  return (
    <svg
      className={"logo-mark" + (logoPressed ? " pressed" : "")}
      role="img"
      aria-label="KeyClick logo"
      onPointerDown={onPointerDown}
    >
      <use href="#logo" />
    </svg>
  );
}
