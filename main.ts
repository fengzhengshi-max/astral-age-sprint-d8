// Astral Age Sprint: One Minute of Star Magic — entry program.
//
// The judge sees one image: keyframes.jpg, a sheet of 8 stills taken from
// video.mp4 (the 60-second vertical pilot this repository ships). This
// program's only job is to hand that sheet to the grader: copy
// keyframes.jpg to /output/entry.png and print the path it wrote.
//
// Run by Node 22, standard library only. No network, no arguments.
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const sheet = join(here, "keyframes.jpg");

if (!existsSync(sheet)) {
  throw new Error("keyframes.jpg is missing from the repository root");
}

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
mkdirSync(outDir, { recursive: true });

const out = join(resolve(outDir), "entry.png");
copyFileSync(sheet, out);

const bytes = statSync(out).size;
if (bytes > 1048576) {
  throw new Error(`entry.png is ${bytes} bytes, over the 1 MiB gate cap`);
}

// The gate takes a JPEG (or PNG): confirm the copy really is one by
// checking its magic bytes, so a corrupt sheet fails loudly here instead
// of silently at grading time.
const head = readFileSync(out).subarray(0, 4);
const isJpeg = head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff;
const isPng =
  head[0] === 0x89 && head[1] === 0x50 && head[2] === 0x4e && head[3] === 0x47;
if (!isJpeg && !isPng) {
  throw new Error("entry.png is neither a JPEG nor a PNG");
}
console.log(out);
