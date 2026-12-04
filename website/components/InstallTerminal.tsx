"use client";

import { useState } from "react";

// Lines starting with "# " are comments; the rest are commands, and only those are copied.
export type Panel = { label: string; lines: string[]; note?: string };

const LINUX: Panel[] = [
  { label: "Ubuntu / Debian", lines: ["# In the folder you downloaded to", "cd ~/Downloads", "sudo apt install ./keyclick.deb"] },
  { label: "Other Linux", lines: ["# In the folder you downloaded to", "cd ~/Downloads", "tar xzf keyclick-linux.tar.gz", "keyclick/app/install.sh"] },
];

const isComment = (line: string) => line.startsWith("# ");

export function InstallTerminal({ panels = LINUX }: { panels?: Panel[] }) {
  const [tab, setTab] = useState(0);
  const [copyLabel, setCopyLabel] = useState("Copy");
  const panel = panels[tab];

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(panel.lines.filter(l => !isComment(l)).join("\n"));
      setCopyLabel("Copied");
    } catch {
      setCopyLabel("Select to copy");
    }
    setTimeout(() => setCopyLabel("Copy"), 1600);
  };

  return (
    <div className="terminal">
      <div className="terminal-head">
        <div className="tabs" role="tablist" aria-label="Install steps">
          {panels.map((p, i) => (
            <button key={p.label} className="tab" role="tab" aria-selected={i === tab} onClick={() => setTab(i)}>
              {p.label}
            </button>
          ))}
        </div>
        <button className="btn btn-secondary btn-sm" onClick={copy}>{copyLabel}</button>
      </div>
      <pre>
        {panel.lines.map((l, i) => (
          <span key={l}>
            {i > 0 && "\n"}
            {isComment(l) ? <span className="c">{l}</span> : <><span className="p">$ </span>{l}</>}
          </span>
        ))}
      </pre>
      {panel.note && <p className="terminal-note">{panel.note}</p>}
    </div>
  );
}
