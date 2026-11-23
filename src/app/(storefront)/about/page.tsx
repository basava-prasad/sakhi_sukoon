import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";

export const metadata: Metadata = {
  title: "Our story",
  description: "Why we started Sakhi Sukoon — a little box of care, comfort and love.",
};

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

      <section className="bg-ivory pb-24">
        <div className="mx-auto grid max-w-7xl items-center gap-14 px-4 sm:px-8 lg:grid-cols-2">
          <Reveal>
            <div className="relative aspect-[4/5] overflow-hidden rounded-[2.5rem]">
              <Image src="/images/lifestyle/book-candle.webp" alt="A candle, an open book and flowers" fill sizes="(min-width: 1024px) 50vw, 100vw" className="object-cover" />
            </div>
          </Reveal>
          <Reveal delay={120} className="space-y-6 text-lg leading-relaxed text-cocoa/80">
            <p className="font-display text-3xl leading-snug text-cocoa">
              <em>Sakhi</em> means a close friend. <em>Sukoon</em> means peace — the deep, exhale kind.
            </p>
            <p>
              We started Sakhi Sukoon because periods are still treated as something to get through quietly.
              We think they deserve care — the kind a best friend would bring over without being asked.
            </p>
            <p>
              So we built boxes that hold everything she needs on those days: soft essentials, a warm cup of tea,
              something sweet, and a few little things that simply make her smile. All wrapped up beautifully,
              and delivered quickly across Pune.
            </p>
            <p className="font-display text-2xl italic text-rose-deep">A little box of care, comfort and love.</p>
          </Reveal>
        </div>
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
    </>
  );
}
