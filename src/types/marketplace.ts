import type { Tables } from "./database";

/** Matches the CHECK in the outbound_clicks RLS policy. */
export const MARKETPLACES = ["zepto", "blinkit", "instamart"] as const;
export type Marketplace = (typeof MARKETPLACES)[number];

export type MarketplaceListing = Tables<"marketplace_listings">;

export function isMarketplace(value: string): value is Marketplace {
  return (MARKETPLACES as readonly string[]).includes(value);
}
