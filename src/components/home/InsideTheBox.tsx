import Image from "next/image";
import { ScrollFrames } from "@/components/animations/ScrollFrames";
import { Reveal } from "@/components/animations/Reveal";
import { sequences, type Sequence } from "@/config/sequences";
import { items, type ItemKey } from "@/config/catalog";

const scenes: { item: ItemKey; sequence: Sequence; fit: "cover" | "contain"; bg: string; align: "left" | "right" }[] = [
  { item: "pads", sequence: sequences.padsTracking, fit: "contain", bg: "#f6f6f6", align: "left" },
  { item: "tea", sequence: sequences.herbalTea, fit: "cover", bg: "#e9e2d8", align: "right" },
  { item: "chocolate", sequence: sequences.chocolate, fit: "cover", bg: "#ece8e4", align: "left" },
  { item: "mask", sequence: sequences.faceMask, fit: "cover", bg: "#dfe2e4", align: "right" },
  { item: "candle", sequence: sequences.candle, fit: "cover", bg: "#7c8a5a", align: "left" },
];

const joys: ItemKey[] = ["socks", "scrunchies", "plushie", "cookies", "stickers", "wax", "giftCard"];

export function InsideTheBox() {
  return (
    <section aria-labelledby="inside-heading" className="relative bg-ivory">
      <div className="mx-auto max-w-4xl px-6 pb-20 pt-32 text-center sm:pt-40">
        <Reveal>
          <p className="text-[0.7rem] uppercase tracking-[0.35em] text-gold">What&apos;s inside</p>
          <h2 id="inside-heading" className="mt-5 font-display text-5xl leading-tight text-cocoa sm:text-7xl">
            Every little thing, <em className="text-shimmer">chosen with care.</em>
          </h2>
          <p className="mx-auto mt-6 max-w-xl text-base leading-relaxed text-cocoa/70">
            Keep scrolling — each piece in the box has a reason to be there.
          </p>
        </Reveal>
      </div>

      {scenes.map((s, i) => {
        const it = items[s.item];
        return (
          <ScrollFrames
            key={s.item}
            ariaLabel={it.name}
            sequence={s.sequence}
            length={200}
            portraitFit={s.fit}
            background={s.bg}
            beats={[
              {
                from: 0.12,
                to: 0.92,
                className: `inset-x-4 bottom-6 sm:inset-x-auto sm:bottom-auto sm:top-1/2 sm:-translate-y-1/2 sm:w-[26rem] ${
                  s.align === "left" ? "sm:left-[6%]" : "sm:right-[6%]"
                }`,
                children: (
                  <div className="rounded-[2rem] bg-ivory/80 p-7 shadow-[0_30px_60px_-30px_rgba(90,54,52,0.45)] ring-1 ring-white/60 backdrop-blur-xl sm:p-9">
                    <p className="font-display text-lg italic text-gold">0{i + 1}</p>
                    <h3 className="mt-2 font-display text-4xl leading-tight text-cocoa">{it.name}</h3>
                    <p className="mt-3 text-sm leading-relaxed text-cocoa/75">{it.blurb}</p>
                    <p className="mt-4 border-t border-cocoa/10 pt-4 text-sm text-rose-deep">{it.benefit}</p>
                  </div>
                ),
              },
            ]}
          />
        );
      })}

      <div className="mx-auto max-w-7xl px-4 py-28 sm:px-8">
        <Reveal className="mx-auto max-w-2xl text-center">
          <p className="text-[0.7rem] uppercase tracking-[0.35em] text-gold">And a few little joys</p>
          <h2 className="mt-5 font-display text-5xl leading-tight text-cocoa sm:text-6xl">
            The things that make her smile.
          </h2>
        </Reveal>
        <ul className="mt-16 grid grid-cols-2 gap-4 sm:gap-6 lg:grid-cols-4">
          {joys.map((k, i) => {
            const it = items[k];
            return (
              <Reveal as="li" key={k} delay={(i % 4) * 90} className={i === 0 ? "lg:row-span-2" : ""}>
                <figure className="group relative h-full overflow-hidden rounded-[1.75rem] bg-shell">
                  <div className={`relative ${i === 0 ? "aspect-[3/4] lg:aspect-auto lg:h-full lg:min-h-[32rem]" : "aspect-[3/4]"}`}>
                    <Image
                      src={it.image}
                      alt={it.name}
                      fill
                      sizes="(min-width: 1024px) 25vw, 50vw"
                      className="object-cover transition duration-700 group-hover:scale-105"
                    />
                  </div>
                  <figcaption className="absolute inset-x-3 bottom-3 rounded-2xl bg-ivory/85 px-4 py-3 backdrop-blur-md">
                    <p className="font-display text-xl text-cocoa">{it.name}</p>
                    <p className="text-xs text-cocoa/65">{it.benefit}</p>
                  </figcaption>
                </figure>
              </Reveal>
            );
          })}
        </ul>
      </div>
    </section>
  );
}
