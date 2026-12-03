"use client";

import { useState, useSyncExternalStore } from "react";
import { Icon } from "@/components/Icons";
import { InstallTerminal } from "@/components/InstallTerminal";
import { detectPlatform, PLATFORMS, type Platform, REPO, TARBALL } from "@/lib/platform";

const noop = () => () => {};

// The static HTML is rendered as Windows; the visitor's OS takes over once the page hydrates.
function usePlatform(): Platform {
  return useSyncExternalStore(noop, detectPlatform, () => "windows");
}

const STEPS: Record<Exclude<Platform, "linux">, string[]> = {
  windows: [
    "Run KeyClick-Setup.exe from your Downloads folder.",
    "If SmartScreen appears, click More info, then Run anyway. The installer is not code-signed.",
    "Finish the installer. KeyClick opens and sits in the system tray.",
  ],
  mac: [
    "Open KeyClick.dmg and drag KeyClick into Applications.",
    "The app is not notarized: the first time, go to System Settings → Privacy & Security and click Open Anyway.",
    "Turn KeyClick on under Input Monitoring and Accessibility.",
  ],
};

export function HeroDownload() {
  const p = PLATFORMS[usePlatform()];
  return <a className="btn btn-primary btn-lg" href={p.file} download><Icon name="i-dl" />Download for {p.name}</a>;
}

export function DownloadSection() {
  const detected = usePlatform();
  const [chosen, setChosen] = useState<Platform | null>(null);
  const platform = chosen ?? detected;
  const p = PLATFORMS[platform];
  const others = (Object.keys(PLATFORMS) as Platform[]).filter(o => o !== platform);

  return (
    <div className="download">
      <div>
        <h2>Download KeyClick</h2>
        <p>{p.blurb}</p>
        <div className="actions">
          <a className="btn btn-primary btn-lg" href={p.file} download><Icon name="i-dl" />{p.button}</a>
        </div>
        <p className="alt">
          {platform === "linux" && <>Another distribution? <a href={TARBALL} download>Download the .tar.gz</a> and use the “Other Linux” steps. </>}
          Also for{" "}
          {others.map((o, i) => (
            <span key={o}>{i > 0 && " and "}<button className="link" onClick={() => setChosen(o)}>{PLATFORMS[o].name}</button></span>
          ))}
          . Prefer to build it yourself? <a href={REPO}>The source is on GitHub</a>.
        </p>
      </div>
      {platform === "linux" ? <InstallTerminal /> : (
        <div className="terminal">
          <div className="terminal-head"><span className="label">Install on {p.name}</span></div>
          <ol className="install-steps">
            {STEPS[platform].map(s => <li key={s}>{s}</li>)}
          </ol>
        </div>
      )}
    </div>
  );
}
