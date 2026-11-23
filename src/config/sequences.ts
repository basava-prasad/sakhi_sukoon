/**
 * Scroll-scrubbed frame sequences, extracted from the source videos by
 * `npm run frames` (scripts/extract-frames.mjs). Frame counts must match.
 */
export type Sequence = { name: string; frames: number };

export const sequences = {
  logoOpening: { name: "logo-opening", frames: 110 },
  boxLevitation: { name: "box-levitation", frames: 90 },
  boxUnboxing: { name: "box-unboxing", frames: 150 },
  padsTracking: { name: "pads-tracking", frames: 72 },
  herbalTea: { name: "herbal-tea", frames: 72 },
  chocolate: { name: "chocolate", frames: 72 },
  faceMask: { name: "face-mask", frames: 72 },
  candle: { name: "candle", frames: 72 },
} satisfies Record<string, Sequence>;

export const frameSrc = (name: string, index: number) =>
  `/frames/${name}/${String(index + 1).padStart(4, "0")}.webp`;
