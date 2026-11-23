import type { Metadata } from "next";
import Link from "next/link";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";

export const metadata: Metadata = {
  title: "FAQ",
  description: "Answers about Sakhi Sukoon boxes, ordering, delivery and gifting.",
};

const faqs: { q: string; a: React.ReactNode }[] = [
  {
    q: "How do I order a box?",
    a: "Choose your box on our site and tap Zepto, Blinkit or Swiggy Instamart. You'll complete the order on that app, just like any other purchase.",
  },
  {
    q: "Where do you deliver?",
    a: <>We&apos;re currently delivering across Pune. Elsewhere? <Link className="underline" href="/#city">Tell us your city</Link> and we&apos;ll let you know when we arrive.</>,
  },
  {
    q: "What's the difference between the boxes?",
    a: <>Each tier adds more comfort and pampering. See the full <Link className="underline" href="/shop">comparison table</Link>.</>,
  },
  {
    q: "Can I send a box as a gift?",
    a: "Yes! Every box comes gift-ready with a note card inside. Simply enter her address on the delivery app.",
  },
  {
    q: "Can I choose what goes inside?",
    a: <>Build Your Own Box is coming soon. <Link className="underline" href="/gifting#build-your-box">Join the waitlist</Link> to be first in line.</>,
  },
  {
    q: "Do you do bulk or corporate orders?",
    a: <>Absolutely — for Women&apos;s Day, festivals or team care packages. <Link className="underline" href="/gifting#bulk">Send us an enquiry</Link>.</>,
  },
  {
    q: "What if something's wrong with my order?",
    a: "Returns and refunds are handled by the app you ordered from. You can also contact us and we'll help sort it out.",
  },
];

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
    </>
  );
}
