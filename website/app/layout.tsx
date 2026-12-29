import type { Metadata, Viewport } from "next";
import { Geist_Mono, National_Park } from "next/font/google";
import "./globals.css";

// Drawn from the routed lettering on park signs, a close relative of engraved keycap legends.
const park = National_Park({ subsets: ["latin"], variable: "--font-park" });
const geistMono = Geist_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-geist-mono" });

const title = "KeyClick: Mechanical keyboard sounds for any keyboard";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : "http://localhost:3000")),
  title,
  description:
    "KeyClick plays a mechanical switch sound on every keypress, in every app. 55 switches, stereo placement, low latency. For Linux, Windows and macOS.",
  icons: {
    icon: [
      { url: "/assets/logo.svg", type: "image/svg+xml" },
      { url: "/favicon.ico", sizes: "48x48" },
      { url: "/icon-192.png", sizes: "192x192", type: "image/png" },
    ],
    apple: "/apple-touch-icon.png",
  },
  openGraph: {
    type: "website",
    siteName: "KeyClick",
    title,
    description: "55 switches, stereo placement and low latency. Try it in your browser.",
    images: [{ url: "/og.png", width: 1200, height: 630, alt: "KeyClick: mechanical keyboard sounds, on any keyboard" }],
  },
  twitter: {
    card: "summary_large_image",
    title,
    description: "55 switches, stereo placement and low latency. Try it in your browser.",
    images: ["/og.png"],
  },
};

export const viewport: Viewport = { themeColor: "#ffc02e" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${park.variable} ${geistMono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
