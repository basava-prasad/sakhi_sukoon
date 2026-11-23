import type { SupabaseClient } from "@supabase/supabase-js";
import type { Database } from "@/types/database";
import type { Product } from "@/types/product";
import { fail, ok, type ServiceResult } from "./result";

type Client = SupabaseClient<Database>;

/** Active products (RLS also restricts anon users to is_active = true). */
export async function getActiveProducts(
  supabase: Client
): Promise<ServiceResult<Product[]>> {
  const { data, error } = await supabase
    .from("products")
    .select("*")
    .eq("is_active", true)
    .order("created_at", { ascending: true });
  return error ? fail(error) : ok(data ?? []);
}

export async function getProductBySlug(
  supabase: Client,
  slug: string
): Promise<ServiceResult<Product | null>> {
  const { data, error } = await supabase
    .from("products")
    .select("*")
    .eq("slug", slug)
    .eq("is_active", true)
    .maybeSingle();
  return error ? fail(error) : ok(data);
}
