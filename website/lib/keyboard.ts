// Switch list and keyboard layout for the in-browser demo.

import type { Platform } from "@/lib/platform";

const NAMES: Record<string, string> = {
  creme: "Crème", holythock: "Holy Thock", boxthunder: "Box Thunder", marbleclack: "Marble Clack",
  model87: "Model ’87", dome45: "Dome 45", blueleaf: "Blue Leaf", officeblue: "Office Blue", brownbump: "Brown Bump",
};

export const GROUPS: Record<string, string[]> = {
  Signature: ["creme", "holythock", "onyx", "tealwave", "cashmere", "marbleclack", "boxthunder", "model87", "dome45", "blueleaf", "officeblue", "brownbump"],
  Linear: ["pudding", "marble", "raindrop", "graphite", "velvet", "porcelain", "nougat", "obsidian", "jade", "silk", "glacier", "moss", "sonata"],
  Tactile: ["walnut", "bubble", "biscuit", "boulder", "panther", "truffle", "kumo", "ember"],
  Clicky: ["firefly", "switchblade", "telegraph", "ratchet", "beamline", "canary", "dynamo"],
  Playful: ["arcade", "pond", "pixel", "marimba", "bubblewrap", "raygun", "kalimba"],
};

export const DEFAULT_SWITCH = "creme";

export const niceName = (n: string) => NAMES[n] || n[0].toUpperCase() + n.slice(1);

export type Key = {
  code: string;
  label: string;
  width: number;
  cls: string;
  /** Stereo position from -1 (left) to 1 (right). */
  pan: number;
  /** Character it types into the readout, or "" for none. */
  char: string;
};

// [code, label, width, class]
type RawKey = [string, string, number?, string?];
const RAW: RawKey[][] = [
  [["Backquote","`"],["Digit1","1"],["Digit2","2"],["Digit3","3"],["Digit4","4"],["Digit5","5"],["Digit6","6"],["Digit7","7"],["Digit8","8"],["Digit9","9"],["Digit0","0"],["Minus","-"],["Equal","="],["Backspace","backspace",2,"mod"]],
  [["Tab","tab",1.5,"mod"],["KeyQ","Q"],["KeyW","W"],["KeyE","E"],["KeyR","R"],["KeyT","T"],["KeyY","Y"],["KeyU","U"],["KeyI","I"],["KeyO","O"],["KeyP","P"],["BracketLeft","["],["BracketRight","]"],["Backslash","\\",1.5]],
  [["CapsLock","caps",1.75,"mod"],["KeyA","A"],["KeyS","S"],["KeyD","D"],["KeyF","F",1,"home"],["KeyG","G"],["KeyH","H"],["KeyJ","J",1,"home"],["KeyK","K"],["KeyL","L"],["Semicolon",";"],["Quote","'"],["Enter","enter",2.25,"mod"]],
  [["ShiftLeft","shift",2.25,"mod"],["KeyZ","Z"],["KeyX","X"],["KeyC","C"],["KeyV","V"],["KeyB","B"],["KeyN","N"],["KeyM","M"],["Comma",","],["Period","."],["Slash","/"],["ShiftRight","shift",2.75,"mod"]],
  [["ControlLeft","ctrl",1.25,"mod"],["MetaLeft","super",1.25,"mod"],["AltLeft","alt",1.25,"mod"],["Space","",6.25,"mod"],["AltRight","alt",1.25,"mod"],["MetaRight","super",1.25,"mod"],["ContextMenu","menu",1.25,"mod"],["ControlRight","ctrl",1.25,"mod"]],
];

export const ROWS: Key[][] = RAW.map(row => {
  let x = 0;
  return row.map(([code, label, width = 1, cls = ""]) => {
    const key = {
      code, label, width, cls,
      pan: ((x + width / 2) / 15) * 2 - 1,
      char: code === "Space" ? " " : label.length === 1 ? label.toLowerCase() : "",
    };
    x += width;
    return key;
  });
});

// Modifier names as printed on each platform's keyboards; the layout itself defaults to Linux.
export const PLATFORM_LABELS: Record<Platform, Record<string, string>> = {
  windows: { MetaLeft: "win", MetaRight: "win" },
  mac: { MetaLeft: "cmd", MetaRight: "cmd", AltLeft: "opt", AltRight: "opt" },
  linux: {},
};

export const KEYS: Record<string, Key> = Object.fromEntries(ROWS.flat().map(k => [k.code, k]));
