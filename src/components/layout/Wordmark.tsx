import Link from "next/link";

export function Wordmark({ className = "" }: { className?: string }) {
  return (
    <Link href="/" className={`group inline-flex flex-col leading-none ${className}`} aria-label="Sakhi Sukoon home">
      <span className="font-display text-2xl font-semibold italic tracking-wide text-rose-deep sm:text-[1.7rem]">
        Sakhi
      </span>
      <span className="pl-0.5 text-[0.58rem] font-medium uppercase tracking-[0.42em] text-gold">Sukoon</span>
    </Link>
  );
}
