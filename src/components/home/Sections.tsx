import Image from "next/image";
import Link from "next/link";
import { Reveal } from "@/components/animations/Reveal";
import { CityNotifyForm } from "@/components/forms/CityNotifyForm";
import { faqs } from "@/config/faqs";
import { siteConfig } from "@/config/site";
import { createPublicClient } from "@/lib/supabase/public";
import { isSupabaseConfigured } from "@/lib/supabase/env";
import { getApprovedReviews } from "@/services/review.service";

const eyebrow = "text-[0.7rem] uppercase tracking-[0.35em] text-gold";

export function HowItWorks() {
  const steps = [
    { n: "01", t: "Pick a box", d: "Basic, Premium or Luxury — each one packed with comfort." },
    { n: "02", t: "Tap your app", d: "Order on Zepto, Blinkit or Swiggy Instamart in a few taps." },
    { n: "03", t: "Feel cared for", d: `Delivered to your door across ${siteConfig.city}, often in minutes.` },
  ];
  return (
    <section aria-labelledby="how" className="bg-shell/60 py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-8">
        <Reveal>
          <h2 id="how" className="text-center font-display text-4xl text-cocoa sm:text-5xl">How it works</h2>
        </Reveal>
        <ol className="mt-14 grid gap-10 md:grid-cols-3">
          {steps.map((s, i) => (
            <Reveal as="li" key={s.n} delay={i * 120} className="text-center">
              <span className="font-display text-6xl italic text-petal">{s.n}</span>
              <h3 className="mt-3 font-display text-3xl text-cocoa">{s.t}</h3>
              <p className="mx-auto mt-2 max-w-xs text-sm leading-relaxed text-cocoa/70">{s.d}</p>
            </Reveal>
          ))}
        </ol>
      </div>
    </section>
  );
}

/** Real, approved reviews from Supabase. Renders nothing until there are some. */
export async function Testimonials() {
  if (!isSupabaseConfigured()) return null;
  const { data } = await getApprovedReviews(createPublicClient());
  if (!data?.length) return null;
  return (
    <section aria-labelledby="love" className="bg-ivory py-28">
      <div className="mx-auto max-w-7xl px-4 sm:px-8">
        <Reveal className="text-center">
          <p className={eyebrow}>Sakhi love</p>
          <h2 id="love" className="mt-5 font-display text-5xl text-cocoa sm:text-6xl">Notes from our sakhis</h2>
        </Reveal>
        <div className="mt-14 grid gap-6 md:grid-cols-3">
          {data.map((r, i) => (
            <Reveal key={r.id} delay={(i % 3) * 120}>
              <figure className="h-full rounded-[2rem] bg-gradient-to-b from-blush/60 to-lilac/50 p-8">
                {r.rating ? (
                  <p className="text-gold" aria-label={`${r.rating} out of 5 stars`}>
                    {"★".repeat(Math.min(5, r.rating))}
                  </p>
                ) : null}
                <blockquote className="mt-4 font-display text-2xl italic leading-snug text-cocoa">
                  “{r.review_text}”
                </blockquote>
                <figcaption className="mt-6 text-xs uppercase tracking-[0.25em] text-rose-deep">— {r.customer_name}</figcaption>
              </figure>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

export function GiftingCta() {
  return (
    <section aria-labelledby="gift" className="relative overflow-hidden bg-gradient-to-br from-blush via-shell to-lilac py-28 sm:py-36">
      <div className="mx-auto grid max-w-7xl items-center gap-14 px-4 sm:px-8 lg:grid-cols-[1fr_1.1fr]">
        <Reveal>
          <p className={eyebrow}>Gifting</p>
          <h2 id="gift" className="mt-5 font-display text-5xl leading-[1.05] text-cocoa sm:text-6xl">
            Say <em className="text-rose-deep">“I&apos;m here for you”</em> without saying a word.
          </h2>
          <p className="mt-6 max-w-md text-base leading-relaxed text-cocoa/75">
            For a sister, a best friend, a partner — or a whole team. Add a personal note, or build a box
            that&apos;s entirely hers.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link href="/gifting" className="rounded-full bg-rose-deep px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa">
              Explore gifting
            </Link>
            <Link href="/gifting#build-your-box" className="rounded-full px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-rose-deep ring-1 ring-rose/40 transition hover:bg-ivory/60">
              Build your own box
            </Link>
          </div>
        </Reveal>
        <div className="grid grid-cols-3 gap-3 sm:gap-4">
          {[
            { src: "/images/lifestyle/pink-envelopes.webp", alt: "Pink envelopes and a small rose" },
            { src: "/images/lifestyle/festive-gifting.webp", alt: "Two women in festive dress holding gifts" },
            { src: "/images/lifestyle/gold-gift.webp", alt: "A gold gift box tied with pink ribbon" },
          ].map((img, i) => (
            <Reveal key={img.src} delay={i * 140} className={i === 1 ? "-mt-10" : "mt-10"}>
              <div className="relative aspect-[3/5] overflow-hidden rounded-full">
                <Image src={img.src} alt={img.alt} fill sizes="(min-width: 1024px) 18vw, 33vw" className="object-cover" />
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

export function FaqPreview() {
  return (
    <section aria-labelledby="faq" className="bg-ivory py-28">
      <div className="mx-auto grid max-w-7xl gap-12 px-4 sm:px-8 lg:grid-cols-[0.8fr_1.2fr]">
        <Reveal>
          <p className={eyebrow}>Good to know</p>
          <h2 id="faq" className="mt-5 font-display text-5xl leading-tight text-cocoa sm:text-6xl">Before you order</h2>
          <Link href="/faq" className="mt-6 inline-block text-xs uppercase tracking-[0.2em] text-rose-deep underline-offset-4 hover:underline">
            All questions
          </Link>
        </Reveal>
        <Reveal delay={120} className="divide-y divide-cocoa/10 border-y border-cocoa/10">
          {faqs.slice(0, 4).map((f) => (
            <details key={f.q} className="group py-5">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-display text-2xl text-cocoa [&::-webkit-details-marker]:hidden">
                {f.q}
                <span aria-hidden="true" className="text-xl text-rose transition group-open:rotate-45">+</span>
              </summary>
              <div className="mt-3 max-w-xl text-sm leading-relaxed text-cocoa/75">{f.a}</div>
            </details>
          ))}
        </Reveal>
      </div>
    </section>
  );
}

export function CityNotify() {
  return (
    <section id="city" aria-labelledby="city-heading" className="scroll-mt-20 bg-ivory pb-28">
      <div className="mx-auto max-w-3xl px-4 sm:px-8">
        <Reveal className="rounded-[2.5rem] bg-lilac/70 p-8 sm:p-12">
          <p className={eyebrow}>Delivering in {siteConfig.city}</p>
          <h2 id="city-heading" className="mt-4 font-display text-4xl text-cocoa sm:text-5xl">Not in {siteConfig.city} yet?</h2>
          <p className="mt-3 text-sm text-cocoa/70">Tell us where you are — we&apos;ll let you know when Sakhi Sukoon reaches your city.</p>
          <div className="mt-8">
            <CityNotifyForm />
          </div>
        </Reveal>
      </div>
    </section>
  );
}
