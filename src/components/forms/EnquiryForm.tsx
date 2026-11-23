"use client";

import { useState, type FormEvent } from "react";
import { Field, StatusLine, TextArea, postJson, submitClass, type FormStatus } from "./fields";

/** Contact / gifting enquiries → `enquiries` table. */
export function EnquiryForm({ defaultSubject = "" }: { defaultSubject?: string }) {
  const [status, setStatus] = useState<FormStatus>({ state: "idle" });

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    setStatus({ state: "sending" });
    const result = await postJson("/api/enquiries", {
      name: f.get("name"),
      email: f.get("email"),
      phone: f.get("phone"),
      subject: f.get("subject"),
      message: f.get("message"),
    });
    setStatus(result);
    if (result.state === "done") form.reset();
  }

  return (
    <form onSubmit={onSubmit} className="grid gap-4 sm:grid-cols-2">
      <Field label="Name" name="name" required autoComplete="name" />
      <Field label="Phone" name="phone" type="tel" inputMode="tel" autoComplete="tel" />
      <Field label="Email" name="email" type="email" autoComplete="email" />
      <Field label="Subject" name="subject" defaultValue={defaultSubject} />
      <div className="sm:col-span-2">
        <TextArea label="Message" name="message" required placeholder="Tell us who it's for, how many boxes, any special note…" />
      </div>
      <div className="flex flex-wrap items-center gap-4 sm:col-span-2">
        <button className={submitClass} disabled={status.state === "sending"}>
          {status.state === "sending" ? "Sending…" : "Send message"}
        </button>
        <StatusLine status={status} />
      </div>
    </form>
  );
}
