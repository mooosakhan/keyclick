import { useSyncExternalStore } from "react";
import { detectPlatform, type Platform } from "@/lib/platform";

const noop = () => () => {};

// The static HTML is rendered as Windows; the visitor's OS takes over once the page hydrates.
export function usePlatform(): Platform {
  return useSyncExternalStore(noop, detectPlatform, () => "windows");
}
