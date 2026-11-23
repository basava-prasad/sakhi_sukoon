export type Validated<T> = { ok: true; value: T } | { ok: false; error: string };

/** Trimmed string or null; rejects non-strings and over-long input. */
export function str(v: unknown, max = 200): string | null {
  if (typeof v !== "string") return null;
  const t = v.trim();
  return t ? t.slice(0, max) : null;
}

export const isEmail = (v: string) => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v);
/** Indian mobile, optionally prefixed with +91 / 0. Returns the 10 digits. */
export function normalisePhone(v: string): string | null {
  const digits = v.replace(/[\s()-]/g, "").replace(/^(\+91|0091|0)/, "");
  return /^[6-9]\d{9}$/.test(digits) ? digits : null;
}
export const isPincode = (v: string) => /^[1-9]\d{5}$/.test(v);

export function contact(email: unknown, phone: unknown): Validated<{ email: string | null; phone: string | null }> {
  const e = str(email, 254);
  const p = str(phone, 20);
  if (e && !isEmail(e)) return { ok: false, error: "Please enter a valid email address." };
  const phoneDigits = p ? normalisePhone(p) : null;
  if (p && !phoneDigits) return { ok: false, error: "Please enter a valid 10-digit mobile number." };
  if (!e && !phoneDigits) return { ok: false, error: "Please share an email or phone number so we can reach you." };
  return { ok: true, value: { email: e, phone: phoneDigits } };
}
