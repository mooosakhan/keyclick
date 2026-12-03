import { Demo } from "@/components/Demo";
import { Icon, IconSprite } from "@/components/Icons";
import { InstallTerminal } from "@/components/InstallTerminal";
import { KeyClickProvider } from "@/components/KeyClickProvider";
import { Logo } from "@/components/Logo";

const REPO = "https://github.com/mooosakhan/keyclick";
// Release assets with stable names, so these always point at the newest version.
const DEB = `${REPO}/releases/latest/download/keyclick.deb`;
const TARBALL = `${REPO}/releases/latest/download/keyclick-linux.tar.gz`;

export default function Home() {
  return (
    <KeyClickProvider>
      <IconSprite />

      <header className="nav">
        <div className="wrap">
          <a className="brand" href="#top" aria-label="KeyClick home"><Logo />KeyClick</a>
          <nav className="nav-links" aria-label="Primary">
            <a href="#demo">Demo</a>
            <a href="#features">Features</a>
            <a href={REPO}>GitHub</a>
            <a className="btn btn-primary btn-sm" href="#download">Download</a>
          </nav>
        </div>
      </header>

      <main id="top">
        <section className="hero">
          <div className="wrap">
            <div className="hero-head">
              <div>
                <span className="tag"><b>v1.0</b><span className="sep" />Open source<span className="sep" />Linux · X11 and Wayland</span>
                <h1>Mechanical keyboard sounds, on any keyboard.</h1>
              </div>
              <div className="hero-copy">
                <p>KeyClick plays a recorded switch on every keypress, in every app, with minimal latency. Free and open source under the MIT license. Try it below by typing or clicking the keys.</p>
                <div className="actions">
                  <a className="btn btn-primary btn-lg" href={DEB} download><Icon name="i-dl" />Download for Linux</a>
                  <a className="btn btn-secondary btn-lg" href={REPO}>View on GitHub</a>
                </div>
              </div>
            </div>

            <Demo />
          </div>
        </section>

        <section className="section" id="features">
          <div className="wrap">
            <p className="eyebrow">Features</p>
            <h2>Small, quiet when you need it, and fast.</h2>
            <figure className="shot">
              <img src="/assets/app.png" width={2160} height={1400} alt="The KeyClick app showing its sound library and settings" loading="lazy" />
            </figure>
            <div className="features">
              <div className="feature">
                <h3>47 recorded switches</h3>
                <p>Linear, tactile and clicky switches. Each key has several recorded takes and its own release sound, so repeats never sound looped.</p>
              </div>
              <div className="feature">
                <h3>Positioned in stereo</h3>
                <p>Keys on the left of your keyboard sound from the left, keys on the right from the right, just like a real board on your desk.</p>
              </div>
              <div className="feature">
                <h3>Runs in the background</h3>
                <p>Lives in the system tray. Mute from anywhere with <kbd>Ctrl</kbd> <kbd>Alt</kbd> <kbd>K</kbd>, set quiet hours, or launch it at login.</p>
              </div>
            </div>
          </div>
        </section>

        <section className="wrap" id="download">
          <div className="download">
            <div>
              <h2>Download KeyClick</h2>
              <p>Version 1.0 for Ubuntu 24.04 and later, and Debian. 1.2 MB. Works on X11 and Wayland.</p>
              <div className="actions">
                <a className="btn btn-primary btn-lg" href={DEB} download><Icon name="i-dl" />Download .deb</a>
              </div>
              <p className="alt">Another distribution? <a href={TARBALL} download>Download the .tar.gz</a> and use the “Other Linux” steps. Prefer to build it yourself? <a href={REPO}>The source is on GitHub</a>.</p>
            </div>
            <InstallTerminal />
          </div>

          <div className="after">
            <h3>After installing</h3>
            <ol className="steps">
              <li><b>KeyClick opens</b><span>It starts as soon as the install finishes, and lives in your apps after that. On a first install, log out and back in once so it hears typing in every app.</span></li>
              <li><b>Pick a sound</b><span>Choose a switch in the Library, then type anywhere: browser, editor, chat.</span></li>
              <li><b>Leave it running</b><span>Closing the window keeps it in the top bar. Mute from anywhere with <kbd>Ctrl</kbd> <kbd>Alt</kbd> <kbd>K</kbd>.</span></li>
            </ol>
          </div>
        </section>
      </main>

      <footer>
        <div className="wrap">
          <span className="brand"><Logo />KeyClick</span>
          <span>© 2026 KeyClick · Open source under the <a href={`${REPO}/blob/main/LICENSE`}>MIT license</a> · <a href={REPO}>GitHub</a></span>
        </div>
      </footer>
    </KeyClickProvider>
  );
}
