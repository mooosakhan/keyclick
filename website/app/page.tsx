import { DownloadSection, HeroDownload } from "@/components/Download";
import { Hero } from "@/components/Hero";
import { IconSprite } from "@/components/Icons";
import { KeyClickProvider } from "@/components/KeyClickProvider";
import { Logo } from "@/components/Logo";
import { StarButton } from "@/components/Star";
import { Tray } from "@/components/Tray";
import { Hold, MuteCombo, SoundToggle, Stereo } from "@/components/Tries";
import { SWITCHES } from "@/lib/keyboard";
import { REPO } from "@/lib/platform";

export default function Home() {
  return (
    <KeyClickProvider>
      <IconSprite />

      <div className="flood" id="top">
        <header className="nav wrap">
          <a className="brand" href="#top" aria-label="KeyClick home"><Logo />KeyClick</a>
          <nav aria-label="Primary">
            <a href="#switches">Switches</a>
            <a href="#app">The app</a>
            <a href={REPO}>GitHub</a>
            <SoundToggle />
          </nav>
        </header>

        <Hero>
          <div className="pitch">
            <p>KeyClick plays a switch sound on every keypress, in every app. Free and open source for Windows, macOS and Linux. Go on, type something.</p>
            <div className="actions">
              <HeroDownload />
              <StarButton />
            </div>
          </div>
        </Hero>
      </div>

      <main>
        <section className="wrap section" id="switches">
          <div className="section-head">
            <h2>{SWITCHES.length} switches, from deep to bright</h2>
            <p>Press one to hear it, then type to try it out. They’re in order of pitch, measured from the sounds themselves.</p>
          </div>
          <Tray />
        </section>

        <section className="wrap tries" aria-label="How it sounds">
          <div className="try try-stereo">
            <div>
              <h2>Left keys sound left</h2>
              <p>Every key plays from where it sits on the board. Put headphones on and press these.</p>
            </div>
            <Stereo />
          </div>
          <div className="try">
            <div>
              <h2>Letting go counts too</h2>
              <p>A real key makes a second, softer sound on the way back up. So does this one.</p>
            </div>
            <Hold />
          </div>
          <div className="try">
            <div>
              <h2>Quiet in one move</h2>
              <p>The shortcut mutes KeyClick from any app. You can change it to whatever you like.</p>
            </div>
            <MuteCombo />
          </div>
        </section>

        <section className="wrap section app" id="app">
          <div className="section-head">
            <h2>The app takes its colour from your switch</h2>
            <p>Pick a cap and close the window. KeyClick carries on in the system tray.</p>
          </div>
          <div className="windows">
            <img src="/assets/app-library.png" width={2160} height={1440} loading="lazy" alt="KeyClick’s library: the Thocky switch on a yellow panel with a keyboard, above a tray of coloured keycaps" />
            <img src="/assets/app-sound.png" width={2160} height={1440} loading="lazy" alt="KeyClick’s sound settings in the dark theme, with the Jade switch’s press and release waveforms" />
          </div>
          <dl className="facts">
            <div><dt>Quiet hours</dt><dd>Goes silent on a daily schedule you set.</dd></div>
            <div><dt>Launch at login</dt><dd>Starts in the tray, ready when you are.</dd></div>
            <div><dt>No two alike</dt><dd>Several takes per switch and tiny pitch shifts keep fast typing natural.</dd></div>
            <div><dt>Your own sounds</dt><dd>Point it at a folder of WAV files.</dd></div>
            <div><dt>Private</dt><dd>Nothing you type is saved or sent anywhere.</dd></div>
          </dl>
        </section>
      </main>

      <div className="flood last">
        <section className="wrap" id="download">
          <DownloadSection />
          <div className="after">
            <p>KeyClick opens as soon as it’s installed. Pick a switch, then type anywhere.</p>
            <p>Enjoying it? <a href={REPO}>A star on GitHub</a> helps other people find it.</p>
          </div>
        </section>

        <footer className="wrap">
          <span className="brand"><Logo />KeyClick</span>
          <span>Built with <span aria-label="love">♥</span> by <a href="https://github.com/mooosakhan">Moosa</a></span>
          <span>© 2026, <a href={`${REPO}/blob/main/LICENSE`}>MIT license</a></span>
        </footer>
      </div>
    </KeyClickProvider>
  );
}
