import type { SupabaseClient } from "@supabase/supabase-js";
import type { Database } from "@/types/database";
import type { Marketplace, MarketplaceListing } from "@/types/marketplace";
import { fail, ok, type ServiceResult } from "./result";

type Client = SupabaseClient<Database>;

/** Available listings for a product (RLS hides unavailable / inactive ones). */
export async function getListingsForProduct(
  supabase: Client,
  productId: string
): Promise<ServiceResult<MarketplaceListing[]>> {
  const { data, error } = await supabase
    .from("marketplace_listings")
    .select("*")
    .eq("product_id", productId)
    .eq("is_available", true);
  return error ? fail(error) : ok(data ?? []);
}

/**
 * Records an outbound click. The table is insert-only for anon users, so we
 * must not chain .select() (it would need a SELECT policy that doesn't exist).
 */
export async function recordOutboundClick(
  supabase: Client,
  productId: string | null,
  marketplace: Marketplace
): Promise<ServiceResult<null>> {
  const { error } = await supabase
    .from("outbound_clicks")
    .insert({ product_id: productId, marketplace });
  return error ? fail(error) : ok(null);
}
