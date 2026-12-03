"use client";

import { useState } from "react";

const PANELS = {
  deb: { label: "Ubuntu / Debian", cmds: ["cd ~/Downloads", "sudo apt install ./keyclick.deb"] },
  tar: { label: "Other Linux", cmds: ["cd ~/Downloads", "tar xzf keyclick-linux.tar.gz", "keyclick/app/install.sh"] },
};
type Tab = keyof typeof PANELS;

export function InstallTerminal() {
  const [tab, setTab] = useState<Tab>("deb");
  const [copyLabel, setCopyLabel] = useState("Copy");

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(PANELS[tab].cmds.join("\n"));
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
          {(Object.keys(PANELS) as Tab[]).map(t => (
            <button key={t} className="tab" role="tab" aria-selected={t === tab} onClick={() => setTab(t)}>
              {PANELS[t].label}
            </button>
          ))}
        </div>
        <button className="btn btn-secondary btn-sm" onClick={copy}>{copyLabel}</button>
      </div>
      <pre>
        <span className="c"># In the folder you downloaded to</span>
        {PANELS[tab].cmds.map(c => (
          <span key={c}>{"\n"}<span className="p">$ </span>{c}</span>
        ))}
      </pre>
    </div>
  );
}
