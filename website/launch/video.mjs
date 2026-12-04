#!/usr/bin/env node
// Render a video page to MP4 (1920x1080, 30 fps) with the real switch sounds.
//   node launch/video.mjs                     video.html    -> assets/demo.mp4
//   node launch/video.mjs switches            switches.html -> assets/switches.mp4
//   node launch/video.mjs [page] --stills     a few PNG stills in assets/<page>-stills/, no video
// Drives headless Chrome over the DevTools protocol: seek(t), screenshot, pipe into ffmpeg.
import { spawn, execFileSync } from "node:child_process";
import { mkdirSync, mkdtempSync, writeFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const FPS = 30, PORT = 9339;
const stills = process.argv.includes("--stills");
const page = process.argv.slice(2).find(a => !a.startsWith("--")) || "video";
const outName = page === "video" ? "demo" : page;
const CHROME = process.env.CHROME || ["google-chrome", "chromium", "chromium-browser"].find(c => {
  try { execFileSync("which", [c], { stdio: "ignore" }); return true; } catch { return false; }
});

const profile = mkdtempSync(join(tmpdir(), "keyclick-video-"));
const chrome = spawn(CHROME, [
  "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--mute-audio",
  `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, "--window-size=1920,1080", "about:blank",
], { stdio: "ignore" });

async function target() {
  for (let i = 0; i < 100; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const page = list.find(t => t.type === "page");
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await new Promise(r => setTimeout(r, 100));
  }
  throw new Error("Chrome did not start");
}

const ws = new WebSocket(await target());
await new Promise(r => ws.addEventListener("open", r, { once: true }));
let nextId = 0;
const pending = new Map();
ws.addEventListener("message", e => {
  const m = JSON.parse(e.data);
  if (m.id && pending.has(m.id)) {
    const { resolve, reject } = pending.get(m.id);
    pending.delete(m.id);
    m.error ? reject(new Error(m.error.message)) : resolve(m.result);
  }
});
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++nextId;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params }));
});
const evaluate = async expr => (await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result.value;

await send("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url: `file://${here}/${page}.html?render` });
for (let i = 0; !(await evaluate("window.ready === true").catch(() => false)); i++) {
  if (i > 300) throw new Error("video.html never became ready");
  await new Promise(r => setTimeout(r, 100));
}
const duration = await evaluate("DURATION");
const shot = async t => {
  await evaluate(`seek(${t}); new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))`);
  const { data } = await send("Page.captureScreenshot", { format: stills ? "png" : "jpeg", quality: stills ? undefined : 95 });
  return Buffer.from(data, "base64");
};

const assets = join(here, "assets");
if (stills) {
  const dir = join(assets, `${page}-stills`);
  mkdirSync(dir, { recursive: true });
  for (let i = 1; i <= 9; i++) {
    const t = Math.round((duration * i) / 10 * 10) / 10;
    writeFileSync(join(dir, `t${t}.png`), await shot(t));
    console.log(`assets/${page}-stills/t${t}.png`);
  }
} else {
  const work = mkdtempSync(join(tmpdir(), "keyclick-frames-"));
  const silent = join(work, "video.mp4"), audio = join(work, "audio.wav"), events = join(work, "events.json");
  writeFileSync(events, JSON.stringify(await evaluate("EVENTS")));
  const ff = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(FPS), "-c:v", "mjpeg", "-i", "-",
    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", silent], { stdio: ["pipe", "inherit", "inherit"] });
  const frames = Math.round(duration * FPS);
  for (let f = 0; f < frames; f++) {
    const buf = await shot(f / FPS);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once("drain", r));
    if (f % FPS === 0) process.stdout.write(`\rframe ${f}/${frames}`);
  }
  ff.stdin.end();
  await new Promise((r, j) => ff.on("close", c => (c ? j(new Error("ffmpeg failed")) : r())));
  console.log(`\rframe ${frames}/${frames}`);

  const py = join(here, "..", "..", ".venv", "bin", "python");
  execFileSync(py, ["-I", join(here, "video_audio.py"), events, audio, String(duration)], { stdio: "inherit" });
  const out = join(assets, `${outName}.mp4`);
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", silent, "-i", audio, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", "-shortest", out], { stdio: "inherit" });
  rmSync(work, { recursive: true, force: true });
  console.log(`assets/${outName}.mp4`);
}

ws.close();
chrome.kill();
setTimeout(() => rmSync(profile, { recursive: true, force: true }), 300);
