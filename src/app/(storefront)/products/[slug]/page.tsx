import type { Metadata } from "next";
import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Reveal } from "@/components/animations/Reveal";
import { BuyButtons } from "@/components/products/BuyButtons";
import { BoxCard } from "@/components/products/BoxCard";
import { Gallery } from "@/components/products/Gallery";
import { boxes, formatINR, getBox, items } from "@/config/catalog";
import { siteConfig } from "@/config/site";

type Props = { params: Promise<{ slug: string }> };

export function generateStaticParams() {
  return boxes.map((b) => ({ slug: b.slug }));
}
export const dynamicParams = false;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const box = getBox((await params).slug);
  return box ? { title: `${box.name} · ${formatINR(box.price)}`, description: box.description } : {};
}

export default async function ProductPage({ params }: Props) {
  const box = getBox((await params).slug);
  if (!box) notFound();
  const others = boxes.filter((b) => b.slug !== box.slug);

  return (
    <>
      <section className="bg-gradient-to-b from-blush/60 via-shell/40 to-ivory pb-20 pt-28 sm:pt-36">
        <div className="mx-auto grid max-w-7xl gap-12 px-4 sm:px-8 lg:grid-cols-2 lg:gap-16">
          <Reveal>
            <Gallery images={box.gallery} alt={`${box.name} by Sakhi Sukoon`} />
          </Reveal>
          <Reveal delay={120} className="lg:pt-8">
            <nav aria-label="Breadcrumb" className="text-xs uppercase tracking-[0.25em] text-cocoa/50">
              <Link href="/shop" className="hover:text-rose-deep">Shop</Link> <span aria-hidden="true">/</span> {box.name}
            </nav>
            {box.highlight && (
              <p className="mt-6 inline-block rounded-full bg-ivory px-3 py-1 text-[0.65rem] uppercase tracking-[0.2em] text-rose-deep">
                {box.highlight}
              </p>
            )}
            <h1 className="mt-4 font-display text-6xl leading-none text-cocoa sm:text-7xl">{box.name}</h1>
            <p className="mt-4 font-display text-4xl text-rose-deep">{formatINR(box.price)}</p>
            <p className="mt-2 text-xs text-cocoa/50">Inclusive of all taxes. Final price shown on the app.</p>
            <p className="mt-6 max-w-lg text-base leading-relaxed text-cocoa/75">{box.description}</p>

            <div className="mt-8 rounded-[1.75rem] bg-ivory/80 p-5 ring-1 ring-cocoa/5">
              <p className="mb-3 text-xs uppercase tracking-[0.25em] text-cocoa/60">Order now on</p>
              <BuyButtons slug={box.slug} />
              <p className="mt-3 text-xs text-cocoa/50">Delivering across {siteConfig.city}.</p>
            </div>

            <ul className="mt-8 grid grid-cols-3 gap-3 text-center text-xs text-cocoa/70">
              <li className="rounded-2xl bg-lilac/60 px-2 py-4">{box.contents.length} curated items</li>
              <li className="rounded-2xl bg-blush/50 px-2 py-4">Note card inside</li>
              <li className="rounded-2xl bg-champagne/40 px-2 py-4">Gift-ready packaging</li>
            </ul>
          </Reveal>
        </div>
      </section>

      <section aria-labelledby="contents" className="bg-ivory py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-8">
          <Reveal className="max-w-2xl">
            <p className="text-[0.7rem] uppercase tracking-[0.35em] text-gold">What&apos;s inside</p>
            <h2 id="contents" className="mt-4 font-display text-5xl text-cocoa">Every piece, and why it&apos;s there.</h2>
          </Reveal>
          <ul className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {box.contents.map((c, i) => {
              const it = items[c.item];
              return (
                <Reveal as="li" key={c.item} delay={(i % 3) * 100}>
                  <article className="flex h-full gap-4 rounded-[1.75rem] bg-shell/50 p-4 ring-1 ring-cocoa/5">
                    <div className="relative h-24 w-24 shrink-0 overflow-hidden rounded-2xl">
                      <Image src={it.image} alt="" fill sizes="96px" className="object-cover" />
                    </div>
                    <div>
                      <h3 className="font-display text-2xl leading-tight text-cocoa">{it.name}</h3>
                      <p className="mt-0.5 text-xs uppercase tracking-[0.2em] text-rose-deep">{c.qty}</p>
                      <p className="mt-2 text-sm leading-relaxed text-cocoa/70">{it.benefit}</p>
                    </div>
                  </article>
                </Reveal>
              );
            })}
          </ul>
        </div>
      </section>

      <section aria-labelledby="more" className="bg-shell/50 py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-8">
          <h2 id="more" className="font-display text-4xl text-cocoa">You might also love</h2>
          <div className="mt-10 grid gap-6 md:grid-cols-2">
            {others.map((b) => <BoxCard key={b.slug} box={b} />)}
          </div>
        </div>
      </section>
    </>
  );
}
