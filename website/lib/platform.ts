export const REPO = "https://github.com/mooosakhan/keyclick";
// Release assets with stable names, so these always point at the newest version.
const latest = (file: string) => `${REPO}/releases/latest/download/${file}`;
export const DEB = latest("keyclick.deb");
export const TARBALL = latest("keyclick-linux.tar.gz");
export const WINDOWS_SETUP = latest("KeyClick-Setup.exe");
export const MAC_DMG = latest("KeyClick.dmg");

export type Platform = "linux" | "windows" | "mac";

export const PLATFORMS: Record<Platform, { name: string; file: string; button: string; blurb: string }> = {
  linux: { name: "Linux", file: DEB, button: "Download .deb", blurb: "Version 1.0 for Ubuntu 24.04 and later, and Debian. 1.2 MB. Works on X11 and Wayland." },
  windows: { name: "Windows", file: WINDOWS_SETUP, button: "Download for Windows", blurb: "Version 1.0 for Windows 10 and 11. 39 MB installer." },
  mac: { name: "macOS", file: MAC_DMG, button: "Download for macOS", blurb: "Version 1.0 for Apple Silicon Macs on macOS 11 and later. 42 MB." },
};

export function detectPlatform(): Platform {
  const nav = navigator as Navigator & { userAgentData?: { platform?: string } };
  const ua = `${nav.userAgentData?.platform ?? ""} ${nav.userAgent}`;
  if (/mac/i.test(ua) && !/iphone|ipad/i.test(ua) && navigator.maxTouchPoints < 2) return "mac";
  if (/linux|x11|cros/i.test(ua) && !/android/i.test(ua)) return "linux";
  // Windows, plus anything we can't run on (phones, tablets): show the most common download.
  return "windows";
}

