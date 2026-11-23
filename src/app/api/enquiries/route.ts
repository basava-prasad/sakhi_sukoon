import { createClient } from "@/lib/supabase/server";
import { isSupabaseConfigured } from "@/lib/supabase/env";
import { parseEnquiry } from "@/lib/validations/enquiry";
import { createEnquiry } from "@/services/enquiry.service";

export async function POST(request: Request) {
  const body = (await request.json().catch(() => null)) as Record<string, unknown> | null;
  if (!body || typeof body !== "object") {
    return Response.json({ error: "Invalid request." }, { status: 400 });
  }

  const parsed = parseEnquiry(body);
  if (!parsed.ok) return Response.json({ error: parsed.error }, { status: 422 });

  if (!isSupabaseConfigured()) {
    return Response.json({ error: "Messages can't be sent just yet. Please try again soon." }, { status: 503 });
  }

  const supabase = await createClient();
  const result = await createEnquiry(supabase, parsed.value);
  if (result.error) {
    console.error("enquiry insert failed:", result.error);
    return Response.json({ error: "We couldn't send that just now. Please try again." }, { status: 500 });
  }

  return Response.json({ message: "Thank you! We'll get back to you within a day." });
}
