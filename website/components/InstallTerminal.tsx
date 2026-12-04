"use client";

import { useState } from "react";
import { Icon } from "@/components/Icons";

// Lines starting with "# " are comments; the rest are commands, and only those are copied.
// A panel shows either shell `lines` or plain `steps`, optionally after a file to download.
export type Panel = {
  label: string;
  download?: { href: string; label: string; size: string };
  lines?: string[];
  steps?: string[];
  note?: string;
  prompt?: string;
};

const isComment = (line: string) => line.startsWith("# ");

export function InstallTerminal({ panels }: { panels: Panel[] }) {
  const [tab, setTab] = useState(0);
  const [copyLabel, setCopyLabel] = useState("Copy");
  const panel = panels[tab];
  const cmds = (panel.lines ?? []).filter(l => !isComment(l));

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(cmds.join("\n"));
      setCopyLabel("Copied");
    } catch {
      setCopyLabel("Select to copy");
    }
    setTimeout(() => setCopyLabel("Copy"), 1600);
  };

  return (
    <div className="terminal">
      <div className="terminal-head">
        {panels.length > 1 ? (
          <div className="tabs" role="tablist" aria-label="Install steps">
            {panels.map((p, i) => (
              <button key={p.label} className="tab" role="tab" aria-selected={i === tab} onClick={() => setTab(i)}>
                {p.label}
              </button>
            ))}
          </div>
        ) : <span className="label">{panel.label}</span>}
        {cmds.length > 0 && <button className="btn btn-secondary btn-sm" onClick={copy}>{copyLabel}</button>}
      </div>
      {panel.download && (
        <div className="terminal-dl">
          <a className="btn btn-primary btn-sm" href={panel.download.href} download><Icon name="i-dl" />{panel.download.label}</a>
          <span>{panel.download.size}</span>
        </div>
      )}
      {panel.lines && (
        <pre>
          {panel.lines.map((l, i) => (
            <span key={l}>
              {i > 0 && "\n"}
              {isComment(l) ? <span className="c">{l}</span> : <><span className="p">{panel.prompt ?? "$"} </span>{l}</>}
            </span>
          ))}
        </pre>
      )}
      {panel.steps && (
        <ol className="install-steps">
          {panel.steps.map(s => <li key={s}>{s}</li>)}
        </ol>
      )}
      {panel.note && <p className="terminal-note">{panel.note}</p>}
    </div>
  );
}
