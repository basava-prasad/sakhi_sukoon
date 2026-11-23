import { createClient } from "@/lib/supabase/server";
import { isSupabaseConfigured } from "@/lib/supabase/env";
import { parseWaitlist } from "@/lib/validations/waitlist";
import { joinWaitlist, registerCityInterest } from "@/services/waitlist.service";

export async function POST(request: Request) {
  const body = (await request.json().catch(() => null)) as Record<string, unknown> | null;
  if (!body || typeof body !== "object") {
    return Response.json({ error: "Invalid request." }, { status: 400 });
  }

  const parsed = parseWaitlist(body);
  if (!parsed.ok) return Response.json({ error: parsed.error }, { status: 422 });

  if (!isSupabaseConfigured()) {
    return Response.json({ error: "Sign-ups are not open yet. Please try again soon." }, { status: 503 });
  }

  const supabase = await createClient();
  const result =
    parsed.value.kind === "city"
      ? await registerCityInterest(supabase, parsed.value.input)
      : await joinWaitlist(supabase, parsed.value.input);

  if (result.error) {
    console.error("waitlist insert failed:", result.error);
    return Response.json({ error: "We couldn't save that just now. Please try again." }, { status: 500 });
  }

  return Response.json({
    message:
      parsed.value.kind === "city"
        ? "Lovely! We'll let you know the moment we reach your city."
        : "You're on the list! We'll reach out as soon as Build Your Own Box opens.",
  });
}
