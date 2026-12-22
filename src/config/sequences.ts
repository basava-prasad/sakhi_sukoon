/**
 * Scroll-driven frame sequences in public/frames. Filmed ones come from
 * `npm run frames` (scripts/extract-frames.mjs), pads and tea from
 * scripts/generate-scenes.py. Frame counts must match those scripts.
 */
export type Sequence = { name: string; frames: number };

export const sequences = {
  pads: { name: "pads", frames: 72 },
  tea: { name: "tea", frames: 72 },
  chocolate: { name: "chocolate", frames: 72 },
  mask: { name: "mask", frames: 72 },
  candle: { name: "candle", frames: 72 },
} satisfies Record<string, Sequence>;

export const frameSrc = (name: string, index: number) =>
  `/frames/${name}/${String(index + 1).padStart(4, "0")}.webp`;
