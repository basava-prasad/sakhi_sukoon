import { MARKETPLACES } from "@/types/marketplace";
import { marketplaceLabels } from "@/config/marketplaces";

const styles: Record<(typeof MARKETPLACES)[number], string> = {
  zepto: "bg-[#5b1f7a] hover:bg-[#46175e]",
  blinkit: "bg-[#f8cb46] text-[#1c1c1c] hover:bg-[#efbd2a]",
  instamart: "bg-[#fc8019] hover:bg-[#e76f0b]",
};

/** Buy links go through our redirect route so outbound clicks are recorded. */
export function BuyButtons({ slug, compact = false }: { slug: string; compact?: boolean }) {
  return (
    <div className={`flex flex-wrap gap-2 ${compact ? "" : "sm:gap-3"}`}>
      {MARKETPLACES.map((m) => (
        <a
          key={m}
          href={`/api/marketplace/redirect?product=${encodeURIComponent(slug)}&to=${m}`}
          target="_blank"
          rel="noopener"
          className={`inline-flex flex-1 items-center justify-center gap-1.5 rounded-full text-white transition ${styles[m]} ${
            compact ? "min-w-24 px-3 py-2 text-xs" : "min-w-32 px-5 py-3 text-sm"
          }`}
        >
          <span className="font-medium">{marketplaceLabels[m]}</span>
          <svg aria-hidden="true" viewBox="0 0 16 16" className="h-3 w-3 opacity-80"><path d="M5 3h8v8M13 3 4 12" fill="none" stroke="currentColor" strokeWidth="1.6" /></svg>
          <span className="sr-only">(opens in a new tab)</span>
        </a>
      ))}
    </div>
  );
}
