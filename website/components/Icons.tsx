// One inline sprite so each icon is defined once and referenced with <use>.
export function IconSprite() {
  return (
    <svg width="0" height="0" style={{ position: "absolute" }} aria-hidden="true">
      <symbol id="logo" viewBox="0 0 126 98" fill="none"><path d="M23 10H103A20 10.7 0 0 1 123 20.7V84.5A20 10.7 0 0 1 103 95.2H23A20 10.7 0 0 1 3 84.5V20.7A20 10.7 0 0 1 23 10Z" fill="var(--logo-ink)"/><path d="M23 11H103A19 10.17 0 0 1 122 21.16V63.04A19 10.17 0 0 1 103 73.2H23A19 10.17 0 0 1 4 63.04V21.16A19 10.17 0 0 1 23 11Z" fill="var(--logo-fill)" stroke="var(--logo-ink)" strokeWidth="2"/><g style={{ opacity: "var(--logo-up, 1)" }}><path d="M33 2H93A15 8.03 0 0 1 108 10.03V58.13A15 8.03 0 0 1 93 66.15H33A15 8.03 0 0 1 18 58.13V10.03A15 8.03 0 0 1 33 2Z" fill="var(--logo-ink)"/><path d="M33 3H93A14 7.49 0 0 1 107 10.49V41.66A14 7.49 0 0 1 93 49.15H33A14 7.49 0 0 1 19 41.66V10.49A14 7.49 0 0 1 33 3Z" fill="var(--logo-fill)" stroke="var(--logo-ink)" strokeWidth="2"/></g><path style={{ opacity: "var(--logo-down, 0)" }} d="M33.5 19.5H92.5A14 7.49 0 0 1 106.5 26.99V57.16A14 7.49 0 0 1 92.5 64.65H33.5A14 7.49 0 0 1 19.5 57.16V26.99A14 7.49 0 0 1 33.5 19.5Z" fill="var(--logo-fill)" stroke="var(--logo-ink)" strokeWidth="4"/></symbol>
      <symbol id="i-dl" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M8 2.5v8m0 0L4.75 7.25M8 10.5l3.25-3.25M3 13.5h10"/></symbol>
      <symbol id="i-star" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round"><path d="M8 1.75l1.93 3.9 4.32.63-3.13 3.05.74 4.3L8 11.6l-3.86 2.03.74-4.3L1.75 6.28l4.32-.63z"/></symbol>
      <symbol id="i-left" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M10 3 5 8l5 5"/></symbol>
      <symbol id="i-right" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m6 3 5 5-5 5"/></symbol>
      <symbol id="i-sound" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M2 6h2.6L8 3v10l-3.4-3H2zM10.6 5.8a3 3 0 0 1 0 4.4M12.6 3.8a6 6 0 0 1 0 8.4"/></symbol>
      <symbol id="i-muted" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M2 6h2.6L8 3v10l-3.4-3H2zM11 6l4 4M15 6l-4 4"/></symbol>
      <symbol id="i-del" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round"><path d="M10 5a2 2 0 0 0-1.344.519l-6.328 5.74a1 1 0 0 0 0 1.481l6.328 5.741A2 2 0 0 0 10 19h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2z"/><path d="m12 9 6 6"/><path d="m18 9-6 6"/></symbol>
      <symbol id="i-ret" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round"><path d="M20 4v7a4 4 0 0 1-4 4H4"/><path d="m9 10-5 5 5 5"/></symbol>
      <symbol id="i-shift" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round"><path d="M9 19a1 1 0 0 0 1 1h4a1 1 0 0 0 1-1v-6a1 1 0 0 1 1-1h3.293a.707.707 0 0 0 .5-1.207l-7.086-7.086a1 1 0 0 0-1.414 0l-7.086 7.086a.707.707 0 0 0 .5 1.207H8a1 1 0 0 1 1 1z"/></symbol>
    </svg>
  );
}

export type IconName = "i-dl" | "i-star" | "i-left" | "i-right" | "i-sound" | "i-muted" | "i-del" | "i-ret" | "i-shift";

export function Icon({ name }: { name: IconName }) {
  return <svg aria-hidden="true"><use href={`#${name}`} /></svg>;
}
