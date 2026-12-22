import Link from "next/link";
import { Reveal } from "@/components/animations/Reveal";
import { MediaSplit, SplitStack, splitRhythm } from "@/components/layout/MediaSplit";
import { formatINR, getBox, items, type ItemKey } from "@/config/catalog";

const needs: { need: string; d: string; slug: string; img: ItemKey }[] = [
  { need: "Just the essentials", d: "Pads, tea and something sweet to get through the first days.", slug: "basic-box", img: "tea" },
  { need: "A little pampering", d: "The essentials, plus a sheet mask, cosy socks and cookies.", slug: "premium-box", img: "socks" },
  { need: "A gift she'll remember", d: "Candlelight, a plushie to hug and every comfort we could fit.", slug: "luxury-box", img: "plushie" },
];

/** Routes visitors to a tier by what they need, not by its name. */
export function FindYourBox() {
  return (
    <section aria-labelledby="find" className="bg-ivory py-24">
      <Reveal className="mx-auto max-w-7xl px-4 pb-12 sm:px-8">
        <h2 id="find" className="font-display text-4xl text-cocoa sm:text-5xl">Not sure? What does she need today?</h2>
      </Reveal>
      <SplitStack>
        {needs.map((n, i) => {
          const box = getBox(n.slug)!;
          return (
            <MediaSplit key={n.slug} media={{ type: "image", src: items[n.img].image, alt: items[n.img].name }} {...splitRhythm(i)}>
              <h3 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">{n.need}</h3>
              <p className="mt-4 max-w-md text-base leading-relaxed text-cocoa/75">{n.d}</p>
              <Link
                href={`/products/${n.slug}`}
                className="mt-8 inline-block rounded-full bg-rose-deep px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa"
              >
                {box.name} · {formatINR(box.price)}
              </Link>
            </MediaSplit>
          );
        })}
      </SplitStack>
    </section>
  );
}
