import type { CityInterestInput, WaitlistInput } from "@/types/waitlist";
import { contact, isPincode, str, type Validated } from "./common";

export type WaitlistRequest =
  | { kind: "build-your-box"; input: WaitlistInput }
  | { kind: "city"; input: CityInterestInput };

export function parseWaitlist(body: Record<string, unknown>): Validated<WaitlistRequest> {
  const c = contact(body.email, body.phone);
  if (!c.ok) return c;
  const pincode = str(body.pincode, 6);
  if (pincode && !isPincode(pincode)) return { ok: false, error: "Please enter a valid 6-digit pincode." };
  const city = str(body.city, 80);

  if (body.kind === "city") {
    if (!city || !pincode) return { ok: false, error: "Please tell us your city and pincode." };
    return {
      ok: true,
      value: { kind: "city", input: { name: str(body.name, 100), city, pincode, ...c.value } },
    };
  }

  const name = str(body.name, 100);
  if (!name) return { ok: false, error: "Please tell us your name." };
  const products = Array.isArray(body.preferred_products)
    ? body.preferred_products.map((p) => str(p, 60)).filter((p): p is string => !!p).slice(0, 20)
    : [];
  const budget = Number(body.preferred_budget);
  return {
    ok: true,
    value: {
      kind: "build-your-box",
      input: {
        name,
        city,
        pincode,
        ...c.value,
        preferred_products: products.length ? products : null,
        preferred_budget: Number.isFinite(budget) && budget > 0 && budget <= 100000 ? Math.round(budget) : null,
      },
    },
  };
}
