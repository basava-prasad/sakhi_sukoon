import type { InputHTMLAttributes, TextareaHTMLAttributes } from "react";

const base =
  "mt-1.5 w-full rounded-2xl border border-cocoa/15 bg-ivory/80 px-4 py-3 text-cocoa placeholder:text-cocoa/35 outline-none transition focus:border-rose focus:ring-4 focus:ring-blush/60";

export function Field({ label, ...props }: { label: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="block text-sm text-cocoa/80">
      {label}
      <input className={base} {...props} />
    </label>
  );
}

export function TextArea({ label, ...props }: { label: string } & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <label className="block text-sm text-cocoa/80">
      {label}
      <textarea className={`${base} min-h-32 resize-y`} {...props} />
    </label>
  );
}

export type FormStatus = { state: "idle" | "sending" | "done" | "error"; message?: string };

export function StatusLine({ status }: { status: FormStatus }) {
  if (status.state === "idle" || status.state === "sending") return null;
  return (
    <p role="status" className={`text-sm ${status.state === "done" ? "text-rose-deep" : "text-red-700"}`}>
      {status.message}
    </p>
  );
}

export async function postJson(url: string, body: unknown): Promise<FormStatus> {
  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const json = (await res.json().catch(() => ({}))) as { error?: string; message?: string };
    return res.ok
      ? { state: "done", message: json.message ?? "Thank you!" }
      : { state: "error", message: json.error ?? "Something went wrong. Please try again." };
  } catch {
    return { state: "error", message: "Couldn't reach us — check your connection and try again." };
  }
}

export const submitClass =
  "inline-flex items-center justify-center rounded-full bg-rose-deep px-8 py-3.5 text-sm uppercase tracking-[0.18em] text-ivory transition hover:bg-cocoa disabled:opacity-60";
