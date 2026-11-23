"use client";

import { useState, type FormEvent } from "react";
import { Field, StatusLine, postJson, submitClass, type FormStatus } from "./fields";

/** "Not in Pune yet?" → `city_interest` table. */
export function CityNotifyForm() {
  const [status, setStatus] = useState<FormStatus>({ state: "idle" });

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    setStatus({ state: "sending" });
    const result = await postJson("/api/waitlist", {
      kind: "city",
      name: f.get("name"),
      email: f.get("email"),
      city: f.get("city"),
      pincode: f.get("pincode"),
    });
    setStatus(result);
    if (result.state === "done") form.reset();
  }

  return (
    <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2">
      <Field label="Your city" name="city" required autoComplete="address-level2" />
      <Field label="Pincode" name="pincode" required inputMode="numeric" pattern="\d{6}" maxLength={6} autoComplete="postal-code" />
      <Field label="Name (optional)" name="name" autoComplete="name" />
      <Field label="Email" name="email" type="email" required autoComplete="email" />
      <div className="flex flex-wrap items-center gap-4 sm:col-span-2">
        <button className={submitClass} disabled={status.state === "sending"}>
          {status.state === "sending" ? "Saving…" : "Notify me"}
        </button>
        <StatusLine status={status} />
      </div>
    </form>
  );
}
