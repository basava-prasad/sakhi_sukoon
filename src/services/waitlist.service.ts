import type { SupabaseClient } from "@supabase/supabase-js";
import type { Database } from "@/types/database";
import type { CityInterestInput, WaitlistInput } from "@/types/waitlist";
import { fail, ok, type ServiceResult } from "./result";

type Client = SupabaseClient<Database>;

// Both tables are insert-only for anon users: never chain .select() here.

export async function joinWaitlist(
  supabase: Client,
  input: WaitlistInput
): Promise<ServiceResult<null>> {
  const { error } = await supabase.from("waitlist").insert(input);
  return error ? fail(error) : ok(null);
}

export async function registerCityInterest(
  supabase: Client,
  input: CityInterestInput
): Promise<ServiceResult<null>> {
  const { error } = await supabase.from("city_interest").insert(input);
  return error ? fail(error) : ok(null);
}
