// Extracts scroll-animation frame sequences from the source videos into
// public/frames/<name>/0001.webp … Run with: npm run frames
// Frame counts here MUST match src/config/sequences.ts.
import { execFileSync } from "node:child_process";
import { mkdirSync, rmSync, readdirSync } from "node:fs";
import path from "node:path";
import ffmpeg from "ffmpeg-static";

const root = path.resolve(import.meta.dirname, "..");
const pub = path.join(root, "public");

/** name → { src (relative to public), frames, width } */
const SEQUENCES = {
  "logo-opening": { src: "videos/logo-opening.mp4", frames: 110, width: 1280 },
  "box-levitation": { src: "videos/box-levitation.mp4", frames: 90, width: 1176 },
  "box-unboxing": { src: "videos/box-unboxing.mp4", frames: 150, width: 1280 },
  "pads-tracking": { src: "images/inside_box/videos/tracking_days.mp4", frames: 72, width: 1280 },
  "herbal-tea": { src: "images/inside_box/herbal_tea/videos/herbal_tea.mp4", frames: 72, width: 1280 },
  "chocolate": { src: "images/inside_box/chocolates/videos/dark_chocolate.mp4", frames: 72, width: 1280 },
  "face-mask": { src: "images/inside_box/extras/uhd_25fps.mp4", frames: 72, width: 1280 },
  "candle": { src: "images/inside_box/extras/7615797-hd_1920_1080_24fps.mp4", frames: 72, width: 1280 },
};

function duration(src) {
  try {
    execFileSync(ffmpeg, ["-hide_banner", "-i", src], { stdio: "pipe" });
  } catch (e) {
    const m = /Duration: (\d+):(\d+):([\d.]+)/.exec(String(e.stderr));
    if (m) return +m[1] * 3600 + +m[2] * 60 + +m[3];
  }
  throw new Error(`Could not read duration of ${src}`);
}

const only = process.argv.slice(2);
for (const [name, cfg] of Object.entries(SEQUENCES)) {
  if (only.length && !only.includes(name)) continue;
  const src = path.join(pub, cfg.src);
  const out = path.join(pub, "frames", name);
  rmSync(out, { recursive: true, force: true });
  mkdirSync(out, { recursive: true });
  const fps = cfg.frames / duration(src);
  execFileSync(
    ffmpeg,
    [
      "-nostdin", "-v", "error", "-y", "-i", src,
      "-vf", `fps=${fps.toFixed(4)},scale=${cfg.width}:-2:flags=lanczos`,
      "-frames:v", String(cfg.frames),
      "-c:v", "libwebp", "-quality", "72", "-compression_level", "5",
      path.join(out, "%04d.webp"),
    ],
    { stdio: "inherit" }
  );
  console.log(`${name}: ${readdirSync(out).length} frames`);
}
