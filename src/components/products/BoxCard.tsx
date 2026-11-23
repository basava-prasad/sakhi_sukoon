import Image from "next/image";
import Link from "next/link";
import { formatINR, items, type Box } from "@/config/catalog";
import { BuyButtons } from "./BuyButtons";

const accents: Record<Box["tier"], string> = {
  basic: "from-shell to-ivory",
  premium: "from-blush to-lilac",
  luxury: "from-champagne/70 to-blush",
};

export function BoxCard({ box }: { box: Box }) {
  const shown = box.contents.slice(0, 5);
  const more = box.contents.length - shown.length;
  return (
    <article
      className={`group relative flex h-full flex-col overflow-hidden rounded-[2rem] bg-gradient-to-b ${accents[box.tier]} p-3 shadow-[0_30px_60px_-30px_rgba(90,54,52,0.35)] ring-1 ring-cocoa/5 transition duration-500 hover:-translate-y-1.5`}
    >
      {box.highlight && (
        <span className="absolute right-6 top-6 z-10 rounded-full bg-ivory/90 px-3 py-1 text-[0.65rem] uppercase tracking-[0.2em] text-rose-deep backdrop-blur">
          {box.highlight}
        </span>
      )}
      <Link href={`/products/${box.slug}`} className="relative block aspect-[4/3] overflow-hidden rounded-[1.6rem]">
        <Image
          src={box.image}
          alt={`${box.name} by Sakhi Sukoon`}
          fill
          sizes="(min-width: 1024px) 30vw, (min-width: 640px) 50vw, 100vw"
          className="object-cover transition duration-700 group-hover:scale-105"
        />
      </Link>
      <div className="flex flex-1 flex-col px-4 pb-4 pt-6">
        <div className="flex items-baseline justify-between gap-4">
          <h3 className="font-display text-3xl font-medium text-cocoa">
            <Link href={`/products/${box.slug}`} className="hover:text-rose-deep">{box.name}</Link>
          </h3>
          <p className="font-display text-3xl text-rose-deep">{formatINR(box.price)}</p>
        </div>
        <p className="mt-2 text-sm text-cocoa/70">{box.tagline}</p>
        <ul className="mt-5 space-y-1.5 text-sm text-cocoa/80">
          {shown.map((c) => (
            <li key={c.item} className="flex items-center gap-2">
              <span aria-hidden="true" className="h-1 w-1 rounded-full bg-gold" />
              {items[c.item].name} <span className="text-cocoa/50">· {c.qty}</span>
            </li>
          ))}
          {more > 0 && <li className="pl-3 text-cocoa/50">+ {more} more little joys</li>}
        </ul>
        <div className="mt-auto pt-6">
          <BuyButtons slug={box.slug} compact />
          <Link
            href={`/products/${box.slug}`}
            className="mt-4 block text-center text-xs uppercase tracking-[0.2em] text-rose-deep underline-offset-4 hover:underline"
          >
            See what&apos;s inside
          </Link>
        </div>
      </div>
    </article>
  );
}
