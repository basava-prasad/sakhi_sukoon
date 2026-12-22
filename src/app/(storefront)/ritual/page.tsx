import type { Metadata } from "next";
import Link from "next/link";
import { MediaSplit, SplitStack, splitRhythm } from "@/components/layout/MediaSplit";
import { PageHero } from "@/components/layout/PageHero";

export const metadata: Metadata = {
  title: "The Sukoon ritual",
  description: "Unwrap, sip, glow, rest — how an evening with a Sakhi Sukoon box unfolds.",
};

const ritual: { t: string; d: string; video: string; label: string; position?: string }[] = [
  { t: "Unwrap", d: "Start with the note. It was written for a day like this.", video: "unwrap", label: "Hands opening an envelope with a card inside" },
  { t: "Sip", d: "Something warm, both hands around the cup.", video: "sip", label: "Steam rising from a cup of herbal tea beside a tulip" },
  { t: "Glow", d: "Fifteen quiet minutes that belong only to you.", video: "glow", label: "A woman in a bathrobe caring for her skin at the mirror", position: "50% 12%" },
  { t: "Rest", d: "Socks on, a good book, nowhere to be.", video: "rest", label: "A woman reading by a window", position: "50% 8%" },
];

export default function RitualPage() {
  return (
    <>
      <PageHero
        eyebrow="The Sukoon ritual"
        title={<>An evening, <em className="text-shimmer">just for her.</em></>}
      />
      <section aria-label="The ritual, step by step" className="bg-ivory pb-28">
        <SplitStack>
          {ritual.map((r, i) => (
            <MediaSplit key={r.t} media={{ type: "video", name: r.video, label: r.label, position: r.position }} {...splitRhythm(i)}>
              <h2 className="font-display text-5xl leading-tight text-cocoa sm:text-6xl">{r.t}</h2>
              <p className="mt-4 max-w-sm text-lg leading-relaxed text-cocoa/75">{r.d}</p>
            </MediaSplit>
          ))}
          <MediaSplit
            media={{ type: "video", name: "morning", label: "A woman slowly waking up among soft pillows" }}
            {...splitRhythm(ritual.length)}
          >
            <h2 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">
              <em className="text-rose-deep">Rest</em> is productive too.
            </h2>
            <p className="mt-4 max-w-sm text-base leading-relaxed text-cocoa/75">One of the little cards waiting inside the box.</p>
            <Link href="/shop" className="mt-8 inline-block rounded-full bg-rose-deep px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa">
              Choose her box
            </Link>
          </MediaSplit>
        </SplitStack>
      </section>
    </>
  );
}
