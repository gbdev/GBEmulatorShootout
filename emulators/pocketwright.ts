// Runs one ROM in Pocketwright at normal Game Boy speed, without a window.
// Every byte received on stdin is answered with the current 160x144 RGB frame.
// Usage: bun pocketwright.ts <core index.ts> <rom> <DMG|CGB|SGB>
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const [core, rom, model] = process.argv.slice(2);
const { GameBoy } = await import(pathToFileURL(core).href);
const gb = new GameBoy({ model });
await gb.loadRom(new Uint8Array(readFileSync(rom)));

let requests = 0;
process.stdin.on("data", (data: Buffer) => { requests += data.length; });
process.stdin.on("end", () => process.exit(0));

function sendFrame() {
  const rgba = gb.framebuffer(); // for SGB, the area inside the border
  const rgb = Buffer.alloc(160 * 144 * 3);
  for (let from = 0, to = 0; from < rgba.length; from += 4) {
    rgb[to++] = rgba[from];
    rgb[to++] = rgba[from + 1];
    rgb[to++] = rgba[from + 2];
  }
  process.stdout.write(rgb);
}

process.stdout.write("R");

const FRAME_MS = 70224 / 4194.304;
const start = performance.now();
let frames = 0;

function loop() {
  // Never run ahead of real time. When behind, catch up a few frames at a time
  // so that requests are still answered.
  for (let i = 0; i < 4 && frames * FRAME_MS <= performance.now() - start; i++) {
    gb.runFrame();
    frames++;
  }
  for (; requests > 0; requests--) sendFrame();
  setTimeout(loop, Math.max(0, frames * FRAME_MS - (performance.now() - start)));
}
loop();
