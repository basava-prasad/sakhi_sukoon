import { NextResponse, type NextRequest } from "next/server";
import { createClient } from "@/lib/supabase/server";
import { isSupabaseConfigured } from "@/lib/supabase/env";
import { marketplaceFallbackUrls } from "@/config/marketplaces";
import { isMarketplace } from "@/types/marketplace";
import { getProductBySlug } from "@/services/product.service";
import { getListingsForProduct, recordOutboundClick } from "@/services/marketplace.service";

/**
 * GET /api/marketplace/redirect?product=<slug>&to=<zepto|blinkit|instamart>
 * Records the outbound click, then sends the shopper to the product's listing
 * (or the marketplace home page when no listing exists yet).
 */
export async function GET(request: NextRequest) {
  const params = request.nextUrl.searchParams;
  const to = params.get("to") ?? "";
  const slug = params.get("product");
  if (!isMarketplace(to)) {
    return NextResponse.json({ error: "Unknown marketplace." }, { status: 400 });
  }

  let destination = marketplaceFallbackUrls[to];

  if (isSupabaseConfigured()) {
    try {
      const supabase = await createClient();
      const product = slug ? (await getProductBySlug(supabase, slug)).data : null;
      if (product) {
        const listing = (await getListingsForProduct(supabase, product.id)).data?.find(
          (l) => l.marketplace === to
        );
        if (listing && /^https:\/\//.test(listing.listing_url)) destination = listing.listing_url;
      }
      const click = await recordOutboundClick(supabase, product?.id ?? null, to);
      if (click.error) console.error("outbound click not recorded:", click.error);
    } catch (err) {
      console.error("marketplace redirect lookup failed:", err);
    }
  }

  return NextResponse.redirect(destination, 302);
}
