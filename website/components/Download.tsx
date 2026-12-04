"use client";

import { useState } from "react";
import { Icon } from "@/components/Icons";
import { InstallTerminal } from "@/components/InstallTerminal";
import { PLATFORMS, type Platform, REPO, TARBALL } from "@/lib/platform";
import { usePlatform } from "@/lib/usePlatform";

const WINDOWS_STEPS = [
  "Run KeyClick-Setup.exe from your Downloads folder.",
  "If SmartScreen appears, click More info, then Run anyway. The installer is not code-signed.",
  "Finish the installer. KeyClick opens and sits in the system tray.",
];

const MAC_UNBLOCK = "xattr -dr com.apple.quarantine /Applications/KeyClick.app";

function MacSteps() {
  const [copyLabel, setCopyLabel] = useState("Copy");

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(MAC_UNBLOCK);
      setCopyLabel("Copied");
    } catch {
      setCopyLabel("Select to copy");
    }
    setTimeout(() => setCopyLabel("Copy"), 1600);
  };

  return (
    <ol className="install-steps">
      <li>Open KeyClick.dmg and drag KeyClick into Applications.</li>
      <li>
        Open Terminal (press ⌘ Space, type Terminal) and paste this command, then press Return:
        <div className="cmd">
          <code>{MAC_UNBLOCK}</code>
          <button className="btn btn-secondary btn-sm" onClick={copy}>{copyLabel}</button>
        </div>
        <span className="note">
          KeyClick isn’t notarized by Apple, so without this step macOS says it “can’t verify KeyClick is free of malware”
          or that it is “damaged”. The command only removes the downloaded-from-internet flag from KeyClick.
        </span>
      </li>
      <li>Open KeyClick, then turn it on under System Settings → Privacy & Security → Input Monitoring and Accessibility.</li>
    </ol>
  );
}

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
          {platform === "mac" ? <MacSteps /> : (
            <ol className="install-steps">
              {WINDOWS_STEPS.map(s => <li key={s}>{s}</li>)}
            </ol>
          )}
        </div>
      )}
    </div>
  );
}
