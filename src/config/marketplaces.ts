import type { Marketplace } from "@/types/marketplace";

export const marketplaceLabels: Record<Marketplace, string> = {
  zepto: "Zepto",
  blinkit: "Blinkit",
  instamart: "Instamart",
};

/** Used when a product has no listing URL in Supabase yet. */
export const marketplaceFallbackUrls: Record<Marketplace, string> = {
  zepto: "https://www.zeptonow.com/",
  blinkit: "https://blinkit.com/",
  instamart: "https://www.swiggy.com/instamart",
};
