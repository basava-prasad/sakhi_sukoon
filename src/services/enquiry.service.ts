import type { SupabaseClient } from "@supabase/supabase-js";
import type { Database } from "@/types/database";
import type { EnquiryInput } from "@/types/enquiry";
import { fail, ok, type ServiceResult } from "./result";

type Client = SupabaseClient<Database>;

// Insert-only for anon users: never chain .select() here.
export async function createEnquiry(
  supabase: Client,
  input: EnquiryInput
): Promise<ServiceResult<null>> {
  const { error } = await supabase.from("enquiries").insert(input);
  return error ? fail(error) : ok(null);
}
