import type { Metadata } from "next";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";
import { HowItWorks } from "@/components/home/Sections";
import { faqs } from "@/config/faqs";

export const metadata: Metadata = {
  title: "FAQ",
  description: "Answers about Sakhi Sukoon boxes, ordering, delivery and gifting.",
};

export default function FaqPage() {
  return (
    <>
      <PageHero eyebrow="Questions" title={<>Everything you <em className="text-shimmer">wanted to ask.</em></>} />
      <section className="bg-ivory pb-28">
        <div className="mx-auto max-w-3xl space-y-3 px-4 sm:px-8">
          {faqs.map((f, i) => (
            <Reveal key={f.q} delay={i * 60}>
              <details className="group rounded-[1.5rem] bg-shell/60 px-6 py-5 ring-1 ring-cocoa/5 open:bg-blush/40">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 font-display text-2xl text-cocoa [&::-webkit-details-marker]:hidden">
                  {f.q}
                  <span aria-hidden="true" className="text-xl text-rose transition group-open:rotate-45">+</span>
                </summary>
                <div className="mt-3 text-sm leading-relaxed text-cocoa/75">{f.a}</div>
              </details>
            </Reveal>
          ))}
        </div>
      </section>
      <HowItWorks />
    </>
  );
}
