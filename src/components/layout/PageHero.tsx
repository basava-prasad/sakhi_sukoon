import { Reveal } from "@/components/animations/Reveal";

export function PageHero({ eyebrow, title, intro }: { eyebrow: string; title: React.ReactNode; intro?: string }) {
  return (
    <section className="relative overflow-hidden bg-gradient-to-b from-blush/70 via-shell/60 to-ivory pb-16 pt-36 sm:pt-44">
      <div aria-hidden="true" className="pointer-events-none absolute -right-32 top-10 h-96 w-96 rounded-full bg-lavender/30 blur-3xl" />
      <div aria-hidden="true" className="pointer-events-none absolute -left-24 top-40 h-72 w-72 rounded-full bg-champagne/50 blur-3xl" />
      <Reveal className="relative mx-auto max-w-4xl px-4 text-center sm:px-8">
        <p className="text-[0.7rem] uppercase tracking-[0.35em] text-gold">{eyebrow}</p>
        <h1 className="mt-5 font-display text-5xl leading-[1.05] text-cocoa sm:text-7xl">{title}</h1>
        {intro && <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-cocoa/70">{intro}</p>}
      </Reveal>
    </section>
  );
}
