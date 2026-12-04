"use client";

import { useState } from "react";
import { Icon } from "@/components/Icons";
import { InstallTerminal, type Panel } from "@/components/InstallTerminal";
import { PLATFORMS, type Platform, REPO, TARBALL } from "@/lib/platform";
import { usePlatform } from "@/lib/usePlatform";

const WINDOWS_STEPS = [
  "Run KeyClick-Setup.exe from your Downloads folder.",
  "If SmartScreen appears, click More info, then Run anyway. The installer is not code-signed.",
  "Finish the installer. KeyClick opens and sits in the system tray.",
];

const PERMISSIONS = "Then turn KeyClick on in System Settings → Privacy & Security, under Input Monitoring and Accessibility.";

const MAC: Panel[] = [
  {
    label: "Terminal",
    lines: [
      "# Recommended: installs the latest KeyClick into Applications and opens it",
      "curl -fsSL https://raw.githubusercontent.com/mooosakhan/keyclick/main/packaging/macos/install.sh | bash",
    ],
    note: `No .dmg needed, and no “can’t verify” warning. ${PERMISSIONS}`,
  },
  {
    label: ".dmg",
    lines: [
      "# 1. Open KeyClick.dmg and drag KeyClick into Applications",
      "# 2. In Terminal, let KeyClick open (it isn't notarized by Apple)",
      "xattr -dr com.apple.quarantine /Applications/KeyClick.app",
      "# 3. Open KeyClick from Applications",
    ],
    note: `Skip step 2 and macOS says it “can’t verify KeyClick is free of malware”. ${PERMISSIONS}`,
  },
];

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
      {platform === "linux" ? <InstallTerminal key="linux" /> : platform === "mac" ? <InstallTerminal key="mac" panels={MAC} /> : (
        <div className="terminal">
          <div className="terminal-head"><span className="label">Install on {p.name}</span></div>
          <ol className="install-steps">
            {WINDOWS_STEPS.map(s => <li key={s}>{s}</li>)}
          </ol>
        </div>
      )}
    </div>
  );
}
