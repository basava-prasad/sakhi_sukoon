import type { SupabaseClient } from "@supabase/supabase-js";
import type { Database, Tables } from "@/types/database";
import { fail, ok, type ServiceResult } from "./result";

export type Review = Pick<Tables<"reviews">, "id" | "customer_name" | "rating" | "review_text">;

/** Approved reviews only (RLS also enforces this for anon users). */
export async function getApprovedReviews(
  supabase: SupabaseClient<Database>,
  limit = 6
): Promise<ServiceResult<Review[]>> {
  const { data, error } = await supabase
    .from("reviews")
    .select("id, customer_name, rating, review_text")
    .eq("is_approved", true)
    .order("created_at", { ascending: false })
    .limit(limit);
  return error ? fail(error) : ok(data ?? []);
}
