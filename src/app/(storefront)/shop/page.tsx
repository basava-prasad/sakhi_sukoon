import type { Metadata } from "next";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";
import { FindYourBox } from "@/components/home/FindYourBox";
import { FaqPreview } from "@/components/home/Sections";
import { BoxCard } from "@/components/products/BoxCard";
import { boxes, formatINR, items, type ItemKey } from "@/config/catalog";

export const metadata: Metadata = {
  title: "Shop care boxes",
  description: "Basic, Premium and Luxury period-care and self-care boxes. Order on Zepto, Blinkit or Swiggy Instamart.",
};

export default function ShopPage() {
  const allItems = Object.keys(items) as ItemKey[];
  return (
    <>
      <PageHero
        eyebrow="The collections"
        title={<>Find the box that <em className="text-shimmer">feels like her.</em></>}
        intro="Every box is packed with period essentials and little comforts. Pick one, tap your favourite app, and it's on its way."
      />

      <section className="bg-ivory pb-24">
        <div className="mx-auto grid max-w-7xl gap-6 px-4 sm:px-8 md:grid-cols-3">
          {boxes.map((b, i) => (
            <Reveal key={b.slug} delay={i * 120} className="h-full">
              <BoxCard box={b} />
            </Reveal>
          ))}
        </div>
      </section>

      <FindYourBox />

      <section aria-labelledby="compare" className="bg-shell/50 py-24">
        <div className="mx-auto max-w-5xl px-4 sm:px-8">
          <Reveal>
            <h2 id="compare" className="text-center font-display text-4xl text-cocoa sm:text-5xl">Compare the boxes</h2>
          </Reveal>
          <div className="mt-12 overflow-x-auto rounded-[2rem] bg-ivory p-2 ring-1 ring-cocoa/5" data-lenis-prevent>
            <table className="w-full min-w-[36rem] text-left text-sm">
              <thead>
                <tr className="text-cocoa">
                  <th scope="col" className="p-4 font-normal text-cocoa/60">What&apos;s inside</th>
                  {boxes.map((b) => (
                    <th key={b.slug} scope="col" className="p-4 text-center">
                      <span className="block font-display text-2xl">{b.name}</span>
                      <span className="text-rose-deep">{formatINR(b.price)}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {allItems.map((k) => (
                  <tr key={k} className="border-t border-cocoa/5">
                    <th scope="row" className="p-4 font-normal text-cocoa/80">{items[k].name}</th>
                    {boxes.map((b) => {
                      const c = b.contents.find((x) => x.item === k);
                      return (
                        <td key={b.slug} className="p-4 text-center text-cocoa/70">
                          {c ? c.qty : <span className="text-cocoa/25" aria-label="Not included">—</span>}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
      <FaqPreview />
    </>
  );
}
