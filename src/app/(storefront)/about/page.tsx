import type { Metadata } from "next";
import Link from "next/link";
import { GiftingCta, Testimonials } from "@/components/home/Sections";
import { MediaSplit, SplitStack, splitRhythm } from "@/components/layout/MediaSplit";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";

export const metadata: Metadata = {
  title: "Our story",
  description: "Why we started Sakhi Sukoon — a little box of care, comfort and love.",
};

/** Approved reviews are re-read from Supabase every five minutes. */
export const revalidate = 300;

const values = [
  { t: "Comfort first", d: "Every item earns its place by making the hard days a little easier." },
  { t: "Made to feel special", d: "Blush wrapping, a handwritten-style note, the joy of opening something beautiful." },
  { t: "No awkwardness", d: "Period care should feel as normal and lovely as any other gift." },
];

export default function AboutPage() {
  return (
    <>
      <PageHero
        eyebrow="Our story"
        title={<>From one sakhi <em className="text-shimmer">to another.</em></>}
      />

      <section aria-label="Why we started" className="bg-ivory pb-24">
        <SplitStack>
          <MediaSplit
            media={{ type: "image", src: "/images/lifestyle/peonies-candle.webp", alt: "Pink peonies in a glass vase", position: "50% 0%" }}
            {...splitRhythm(0)}
          >
            <h2 className="font-display text-3xl leading-snug text-cocoa sm:text-4xl">
              <em>Sakhi</em> means a close friend. <em>Sukoon</em> means peace — the deep, exhale kind.
            </h2>
            <p className="mt-5 text-base leading-relaxed text-cocoa/75">
              We started Sakhi Sukoon because periods are still treated as something to get through quietly.
              We think they deserve care — the kind a best friend would bring over without being asked.
            </p>
          </MediaSplit>
          <MediaSplit
            media={{ type: "image", src: "/images/lifestyle/wrapped-in-blanket.webp", alt: "A woman wrapped in a knitted blanket with a warm mug" }}
            {...splitRhythm(1)}
          >
            <h2 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">
              Cramps. Mood swings. <em className="text-rose-deep">The whole mood.</em>
            </h2>
            <p className="mt-5 text-base leading-relaxed text-cocoa/75">
              Some days you just want to curl up and be looked after. Our boxes bring together the essentials and
              the little comforts — so she can rest, recharge and feel a little more like herself.
            </p>
          </MediaSplit>
          <MediaSplit
            media={{ type: "image", src: "/images/lifestyle/cosy-bed.webp", alt: "Feet in soft white socks on a pink linen bed" }}
            {...splitRhythm(2)}
          >
            <h2 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">
              A little box of care, comfort and love.
            </h2>
            <p className="mt-5 text-base leading-relaxed text-cocoa/75">
              Soft essentials, a warm cup of tea, something sweet, and a few little things that simply make her
              smile. All wrapped up beautifully, and delivered quickly across Pune.
            </p>
          </MediaSplit>
        </SplitStack>
      </section>

      <section aria-labelledby="values" className="bg-gradient-to-b from-lilac/60 to-ivory py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-8">
          <h2 id="values" className="sr-only">What we believe</h2>
          <div className="grid gap-6 md:grid-cols-3">
            {values.map((v, i) => (
              <Reveal key={v.t} delay={i * 120}>
                <div className="h-full rounded-[2rem] bg-ivory/80 p-8 ring-1 ring-cocoa/5">
                  <p className="font-display text-5xl italic text-petal">0{i + 1}</p>
                  <h3 className="mt-3 font-display text-3xl text-cocoa">{v.t}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-cocoa/70">{v.d}</p>
                </div>
              </Reveal>
            ))}
          </div>
          <div className="mt-14 text-center">
            <Link href="/shop" className="inline-block rounded-full bg-rose-deep px-8 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa">
              Explore the boxes
            </Link>
          </div>
        </div>
      </section>
      <Testimonials />
      <GiftingCta />
    </>
  );
}
