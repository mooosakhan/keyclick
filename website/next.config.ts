import type { NextConfig } from "next";

// The site is fully static: `next build` writes plain HTML, CSS and JS to out/.
const config: NextConfig = {
  output: "export",
  images: { unoptimized: true },
};

export default config;
