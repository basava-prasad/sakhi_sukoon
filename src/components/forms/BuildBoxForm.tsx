"use client";

import { useState, type FormEvent } from "react";
import { items, type ItemKey } from "@/config/catalog";
import { Field, StatusLine, postJson, submitClass, type FormStatus } from "./fields";

const BUDGETS = [500, 800, 1200, 1500];

/** Build-your-own-box waitlist → `waitlist` table. */
export function BuildBoxForm() {
  const [picked, setPicked] = useState<ItemKey[]>(["pads", "tea", "chocolate"]);
  const [budget, setBudget] = useState(800);
  const [status, setStatus] = useState<FormStatus>({ state: "idle" });

  const toggle = (k: ItemKey) =>
    setPicked((p) => (p.includes(k) ? p.filter((x) => x !== k) : [...p, k]));

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    setStatus({ state: "sending" });
    const result = await postJson("/api/waitlist", {
      kind: "build-your-box",
      name: f.get("name"),
      email: f.get("email"),
      phone: f.get("phone"),
      city: f.get("city"),
      pincode: f.get("pincode"),
      preferred_products: picked.map((k) => items[k].name),
      preferred_budget: budget,
    });
    setStatus(result);
    if (result.state === "done") form.reset();
  }

  return (
    <form onSubmit={onSubmit} className="space-y-8">
      <fieldset>
        <legend className="font-display text-2xl text-cocoa">1. Pick what goes inside</legend>
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3">
          {Object.values(items).map((it) => {
            const on = picked.includes(it.key);
            return (
              <button
                type="button"
                key={it.key}
                aria-pressed={on}
                onClick={() => toggle(it.key)}
                className={`rounded-2xl border px-3 py-3 text-left text-sm transition ${
                  on ? "border-rose bg-blush/60 text-cocoa" : "border-cocoa/10 bg-ivory/70 text-cocoa/70 hover:border-petal"
                }`}
              >
                <span aria-hidden="true" className="mr-1.5">{on ? "♥" : "♡"}</span>
                {it.name}
              </button>
            );
          })}
        </div>
      </fieldset>

      <fieldset>
        <legend className="font-display text-2xl text-cocoa">2. Your budget</legend>
        <div className="mt-4 flex flex-wrap gap-2">
          {BUDGETS.map((b) => (
            <button
              type="button"
              key={b}
              aria-pressed={budget === b}
              onClick={() => setBudget(b)}
              className={`rounded-full px-5 py-2 text-sm transition ${
                budget === b ? "bg-rose-deep text-ivory" : "bg-ivory/70 text-cocoa/70 ring-1 ring-cocoa/10 hover:ring-petal"
              }`}
            >
              up to ₹{b.toLocaleString("en-IN")}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset className="grid gap-4 sm:grid-cols-2">
        <legend className="mb-4 font-display text-2xl text-cocoa">3. Where can we reach you?</legend>
        <Field label="Name" name="name" required autoComplete="name" />
        <Field label="Phone" name="phone" type="tel" inputMode="tel" autoComplete="tel" placeholder="10-digit mobile" />
        <Field label="Email" name="email" type="email" autoComplete="email" />
        <Field label="City" name="city" defaultValue="Pune" autoComplete="address-level2" />
        <Field label="Pincode" name="pincode" inputMode="numeric" pattern="\d{6}" maxLength={6} autoComplete="postal-code" />
      </fieldset>

      <div className="flex flex-wrap items-center gap-4">
        <button className={submitClass} disabled={status.state === "sending" || picked.length === 0}>
          {status.state === "sending" ? "Saving…" : "Join the waitlist"}
        </button>
        <StatusLine status={status} />
      </div>
    </form>
  );
}
