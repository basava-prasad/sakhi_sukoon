import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { Reveal } from "@/components/animations/Reveal";
import { MediaSplit, SplitStack, splitRhythm } from "@/components/layout/MediaSplit";
import { PageHero } from "@/components/layout/PageHero";
import { items, type ItemKey } from "@/config/catalog";
import { sequences, type Sequence } from "@/config/sequences";

export const metadata: Metadata = {
  title: "What's inside",
  description: "Soft pads, calming tea, dark chocolate, a sheet mask, a candle and more — what goes into a Sakhi Sukoon box, and why.",
};

const scenes: { item: ItemKey; sequence: Sequence; focus?: number }[] = [
  { item: "pads", sequence: sequences.pads },
  { item: "tea", sequence: sequences.tea, focus: 0.67 },
  { item: "chocolate", sequence: sequences.chocolate },
  { item: "mask", sequence: sequences.mask },
  { item: "candle", sequence: sequences.candle },
];

const joys: ItemKey[] = ["socks", "scrunchies", "plushie", "cookies", "stickers", "wax", "giftCard"];

export default function InsidePage() {
  return (
    <>
      <PageHero
        eyebrow="What's inside"
        title={<>Every little thing, <em className="text-shimmer">chosen with care.</em></>}
        intro="Each piece in the box has a reason to be there."
      />

      <section aria-label="The essentials" className="bg-ivory pb-24">
        <SplitStack>
          {scenes.map(({ item, sequence, focus }, i) => {
            const it = items[item];
            return (
              <MediaSplit key={item} media={{ type: "frames", sequence, label: it.name, focus }} {...splitRhythm(i)}>
                <h2 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">{it.name}</h2>
                <p className="mt-4 text-base leading-relaxed text-cocoa/75">{it.blurb}</p>
                <p className="mt-5 border-t border-cocoa/10 pt-5 text-base text-rose-deep">{it.benefit}</p>
              </MediaSplit>
            );
          })}
        </SplitStack>
      </section>

      <section aria-labelledby="joys" className="bg-shell/50 py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-8">
          <Reveal>
            <h2 id="joys" className="max-w-2xl font-display text-4xl leading-tight text-cocoa sm:text-5xl">
              And a few little joys, to make her smile.
            </h2>
          </Reveal>
          <ul className="mt-12 grid gap-5 md:grid-cols-2">
            {joys.map((k, i) => {
              const it = items[k];
              return (
                <Reveal as="li" key={k} delay={(i % 2) * 90} className="grid grid-cols-2 overflow-hidden rounded-[1.75rem] bg-ivory md:last:odd:col-span-2">
                  <div className="relative min-h-52">
                    <Image src={it.image} alt="" fill sizes="(min-width: 768px) 25vw, 50vw" className="object-cover" />
                  </div>
                  <div className="self-center p-5 sm:p-7">
                    <h3 className="font-display text-2xl leading-tight text-cocoa sm:text-3xl">{it.name}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-cocoa/70">{it.benefit}</p>
                  </div>
                </Reveal>
              );
            })}
          </ul>
          <div className="mt-14 text-center">
            <Link href="/shop" className="inline-block rounded-full bg-rose-deep px-8 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa">
              Explore the boxes
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
