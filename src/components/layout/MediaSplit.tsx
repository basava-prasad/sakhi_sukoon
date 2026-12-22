import Image from "next/image";
import type { ReactNode } from "react";
import { AmbientVideo } from "@/components/animations/AmbientVideo";
import { Reveal } from "@/components/animations/Reveal";
import { ScrollFrames } from "@/components/animations/ScrollFrames";
import type { Sequence } from "@/config/sequences";

export type SplitMedia =
  /** `position`: CSS object-position, for media whose subject is off-centre. */
  | { type: "image"; src: string; alt: string; position?: string }
  | { type: "video"; name: string; label: string; position?: string }
  /** `focus`: horizontal point (0–1) kept in view when the frame is cropped. */
  | { type: "frames"; sequence: Sequence; label: string; focus?: number };

const tones = {
  shell: "bg-shell",
  blush: "bg-blush/60",
  lilac: "bg-lavender/50",
} as const;

export type SplitTone = keyof typeof tones;
const toneOrder = Object.keys(tones) as SplitTone[];

/** Alternates side and panel colour down a list of rows. */
export const splitRhythm = (i: number) => ({
  side: i % 2 ? ("right" as const) : ("left" as const),
  tone: toneOrder[i % toneOrder.length],
});

/** Media on one half, text on the other. Stacks media-first on phones. */
export function MediaSplit({
  media,
  side = "left",
  tone = "shell",
  children,
}: {
  media: SplitMedia;
  /** Which side the media sits on from `md` up. */
  side?: "left" | "right";
  tone?: SplitTone;
  children: ReactNode;
}) {
  return (
    <Reveal className={`grid overflow-hidden rounded-[2rem] md:grid-cols-2 ${tones[tone]}`}>
      <div className={`relative aspect-[4/3] md:aspect-auto md:min-h-[28rem] ${side === "right" ? "md:order-2" : ""}`}>
        {media.type === "image" && (
          <Image src={media.src} alt={media.alt} fill sizes="(min-width: 1280px) 608px, (min-width: 768px) 50vw, 100vw" className="object-cover" style={{ objectPosition: media.position }} />
        )}
        {media.type === "video" && <AmbientVideo name={media.name} label={media.label} position={media.position} className="absolute inset-0" />}
        {media.type === "frames" && <ScrollFrames sequence={media.sequence} label={media.label} focus={media.focus} />}
      </div>
      <div className="self-center p-7 sm:p-10 lg:p-16">{children}</div>
    </Reveal>
  );
}

/** Page-width column that spaces out a run of MediaSplit rows. */
export function SplitStack({ children }: { children: ReactNode }) {
  return <div className="mx-auto max-w-7xl space-y-8 px-4 sm:px-8 md:space-y-14">{children}</div>;
}
