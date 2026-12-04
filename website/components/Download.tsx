"use client";

import { useState } from "react";
import { Icon } from "@/components/Icons";
import { InstallTerminal, type Panel } from "@/components/InstallTerminal";
import { DEB, MAC_DMG, PLATFORMS, type Platform, REPO, TARBALL, WINDOWS_SETUP } from "@/lib/platform";
import { usePlatform } from "@/lib/usePlatform";

const SCRIPTS = `${REPO}/blob/main/packaging`;
const RAW = "https://raw.githubusercontent.com/mooosakhan/keyclick/main/packaging";
const PERMISSIONS = "Then turn KeyClick on in System Settings → Privacy & Security, under Input Monitoring and Accessibility.";
const RELOGIN = "After a first install, log out and back in once so KeyClick hears every app.";

// Every platform installs with one command; downloading a file is the fallback.
type Install = { command: { panel: Panel; script: string }; manual: Panel[] };

const INSTALL: Record<Platform, Install> = {
  mac: {
    command: {
      script: `${SCRIPTS}/macos/install.sh`,
      panel: {
        label: "Terminal",
        lines: ["# Installs the latest KeyClick into Applications and opens it", `curl -fsSL ${RAW}/macos/install.sh | bash`],
        note: `Nothing to download first, and no “can’t verify” warning. ${PERMISSIONS}`,
      },
    },
    manual: [{
      label: ".dmg",
      download: { href: MAC_DMG, label: "Download KeyClick.dmg", size: "42 MB · Apple Silicon" },
      lines: [
        "# 1. Open KeyClick.dmg and drag KeyClick into Applications",
        "# 2. In Terminal, let KeyClick open (it isn't notarized by Apple)",
        "xattr -dr com.apple.quarantine /Applications/KeyClick.app",
        "# 3. Open KeyClick from Applications",
      ],
      note: `Skip step 2 and macOS says it “can’t verify KeyClick is free of malware”. ${PERMISSIONS}`,
    }],
  },
  linux: {
    command: {
      script: `${SCRIPTS}/linux/install.sh`,
      panel: {
        label: "Terminal",
        lines: ["# Installs or updates KeyClick on any distribution", `curl -fsSL ${RAW}/linux/install.sh | bash`],
        note: `Nothing to download first: it uses the .deb on Ubuntu and Debian, or the .tar.gz elsewhere. ${RELOGIN}`,
      },
    },
    manual: [
      {
        label: ".deb",
        download: { href: DEB, label: "Download keyclick.deb", size: "1.2 MB · Ubuntu / Debian" },
        lines: ["# In the folder you downloaded to", "cd ~/Downloads", "sudo apt install ./keyclick.deb"],
        note: RELOGIN,
      },
      {
        label: ".tar.gz",
        download: { href: TARBALL, label: "Download keyclick-linux.tar.gz", size: "1.5 MB · Other Linux" },
        lines: ["# In the folder you downloaded to", "cd ~/Downloads", "tar xzf keyclick-linux.tar.gz", "keyclick/app/install.sh"],
        note: RELOGIN,
      },
    ],
  },
  windows: {
    command: {
      script: `${SCRIPTS}/windows/install.ps1`,
      panel: {
        label: "PowerShell",
        prompt: "PS>",
        lines: ["# Installs the latest KeyClick and opens it", `irm ${RAW}/windows/install.ps1 | iex`],
        note: "Nothing to download first, no SmartScreen warning and no admin prompt. Open PowerShell from the Start menu, paste this and press Enter.",
      },
    },
    manual: [{
      label: "Installer",
      download: { href: WINDOWS_SETUP, label: "Download KeyClick-Setup.exe", size: "39 MB · Windows 10 and 11" },
      steps: [
        "Run KeyClick-Setup.exe from your Downloads folder.",
        "If SmartScreen appears, click More info, then Run anyway. The installer is not code-signed.",
        "Finish the installer. KeyClick opens and sits in the system tray.",
      ],
    }],
  },
};

// Goes to the install command rather than downloading, so the command stays the main way in.
export function HeroDownload() {
  const p = PLATFORMS[usePlatform()];
  return <a className="btn btn-primary btn-lg" href="#download"><Icon name="i-dl" />Install on {p.name}</a>;
}

function PlatformInstall({ install }: { install: Install }) {
  const [manual, setManual] = useState(false);
  const { command } = install;

  return (
    <div className="install">
      {manual ? <InstallTerminal panels={install.manual} /> : <InstallTerminal panels={[command.panel]} />}
      <p className="install-switch">
        {manual
          ? <button className="link" onClick={() => setManual(false)}>← Back to the one-line install</button>
          : <><button className="link" onClick={() => setManual(true)}>Download manually</button> · <a href={command.script}>View the script</a></>}
      </p>
    </div>
  );
}

export function DownloadSection() {
  const detected = usePlatform();
  const [chosen, setChosen] = useState<Platform | null>(null);
  const platform = chosen ?? detected;

  return (
    <div className="download">
      <div>
        <h2>Install KeyClick</h2>
        <p>{PLATFORMS[platform].blurb}</p>
        <div className="tabs os-tabs" role="tablist" aria-label="Operating system">
          {(["mac", "windows", "linux"] as Platform[]).map(o => (
            <button key={o} className="tab" role="tab" aria-selected={o === platform} onClick={() => setChosen(o)}>
              {PLATFORMS[o].name}
            </button>
          ))}
        </div>
        <p className="alt">Prefer to build it yourself? <a href={REPO}>The source is on GitHub</a>.</p>
      </div>
      <PlatformInstall key={platform} install={INSTALL[platform]} />
    </div>
  );
}
