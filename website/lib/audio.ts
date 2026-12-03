// Plays the recorded switch samples with Web Audio. Samples live in
// public/sounds/<switch>/{p,r}<n>.wav, with counts listed in manifest.json.

type Switch = { press: AudioBuffer[]; release: AudioBuffer[]; last: number };

export class KeyAudio {
  current: string;
  soundOn = true;
  private ctx: AudioContext | null = null;
  private master!: GainNode;
  private sounds: Record<string, Switch> = {};
  private loading: Record<string, Promise<Switch | null>> = {};
  private manifest: Promise<Record<string, [number, number]>> | null = null;

  constructor(initial: string) {
    this.current = initial;
  }

  /** Create or resume the audio context. Browsers only allow this after a user gesture. */
  ensure() {
    if (!this.ctx) {
      const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      this.ctx = new Ctor({ latencyHint: "interactive" });
      this.master = this.ctx.createGain();
      this.master.gain.value = 0.9;
      this.master.connect(this.ctx.destination);
      this.load(this.current);
    }
    if (this.ctx.state === "suspended") this.ctx.resume();
  }

  getManifest() {
    return (this.manifest ??= fetch("/sounds/manifest.json").then(r => r.json()));
  }

  select(name: string) {
    this.current = name;
    this.sample();
  }

  press(down: boolean, pan: number) {
    this.ensure();
    const s = this.sounds[this.current];
    if (!this.soundOn || !s) return;
    if (down && s.press.length) {
      s.last = Math.floor(Math.random() * s.press.length);
      this.play(s.press[s.last], 1, pan);
    } else if (!down && s.release.length) {
      this.play(s.release[Math.min(s.last, s.release.length - 1)], 0.6, pan);
    }
  }

  sample() {
    this.ensure();
    this.load(this.current).then(s => {
      if (!s || !this.soundOn || !s.press.length) return;
      const i = Math.floor(Math.random() * s.press.length);
      this.play(s.press[i], 1, 0);
      if (s.release.length) this.play(s.release[Math.min(i, s.release.length - 1)], 0.6, 0, 0.09);
    });
  }

  private load(name: string) {
    if (!this.ctx) return Promise.resolve(null);
    return (this.loading[name] ??= this.fetchSwitch(name));
  }

  private async fetchSwitch(name: string) {
    const ctx = this.ctx!;
    const [np, nr] = (await this.getManifest())[name] || [0, 0];
    const get = (f: string) =>
      fetch(`/sounds/${name}/${f}.wav`).then(r => r.arrayBuffer()).then(b => ctx.decodeAudioData(b));
    const s: Switch = {
      press: await Promise.all([...Array(np).keys()].map(i => get("p" + i))),
      release: await Promise.all([...Array(nr).keys()].map(i => get("r" + i))),
      last: 0,
    };
    this.sounds[name] = s;
    return s;
  }

  private play(buf: AudioBuffer, gain: number, pan: number, delay = 0) {
    const ctx = this.ctx!;
    const src = ctx.createBufferSource();
    src.buffer = buf;
    src.playbackRate.value = 1 + (Math.random() * 2 - 1) * 0.02;
    const g = ctx.createGain();
    g.gain.value = gain;
    src.connect(g);
    if (ctx.createStereoPanner) {
      const p = ctx.createStereoPanner();
      p.pan.value = pan;
      g.connect(p);
      p.connect(this.master);
    } else {
      g.connect(this.master);
    }
    src.start(ctx.currentTime + delay);
  }
}
