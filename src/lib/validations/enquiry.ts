import type { EnquiryInput } from "@/types/enquiry";
import { contact, str, type Validated } from "./common";

export function parseEnquiry(body: Record<string, unknown>): Validated<EnquiryInput> {
  const name = str(body.name, 100);
  if (!name) return { ok: false, error: "Please tell us your name." };
  const message = str(body.message, 4000);
  if (!message) return { ok: false, error: "Please write a short message." };
  const c = contact(body.email, body.phone);
  if (!c.ok) return c;
  return { ok: true, value: { name, message, subject: str(body.subject, 150), ...c.value } };
}
