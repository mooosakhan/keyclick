"use client";

type Props = React.ButtonHTMLAttributes<HTMLButtonElement> & { color?: string; latched?: boolean };

/** A keycap seen from slightly above. Without a colour it takes the chosen switch's. */
export function Cap({ color, latched, className = "", style, children, ...rest }: Props) {
  return (
    <button
      type="button"
      className={`cap${latched ? " latched" : ""} ${className}`}
      style={{ ...(color ? { "--c": color } : {}), ...style } as React.CSSProperties}
      {...rest}
    >
      <span>{children}</span>
    </button>
  );
}
