import type { Metadata } from "next";
import Image from "next/image";
import { MediaSplit, SplitStack, splitRhythm } from "@/components/layout/MediaSplit";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";
import { BuildBoxForm } from "@/components/forms/BuildBoxForm";
import { EnquiryForm } from "@/components/forms/EnquiryForm";

export const metadata: Metadata = {
  title: "Gifting",
  description: "Gift a Sakhi Sukoon care box with a personal note, order in bulk, or join the Build Your Own Box waitlist.",
};

const occasions: { t: string; d: string; img: string; alt: string; position?: string }[] = [
  { t: "For her, on those days", d: "A sister, a best friend, a partner — let her know she's not alone.", img: "/images/lifestyle/friends.webp", alt: "Two friends laughing with their arms around each other", position: "50% 6%" },
  { t: "Birthdays & milestones", d: "A softer kind of gift: comfort, treats and a heartfelt note.", img: "/images/lifestyle/gold-gift.webp", alt: "A gold gift box tied with pink ribbon" },
  { t: "Teams & celebrations", d: "Women's Day, festive hampers, onboarding — we'll customise boxes in bulk.", img: "/images/lifestyle/festive-gifting.webp", alt: "Two women in festive dress holding gifts" },
];

export default function GiftingPage() {
  return (
    <>
      <PageHero
        eyebrow="Gifting"
        title={<>A box that says <em className="text-shimmer">“I see you.”</em></>}
        intro="Every Sakhi Sukoon box arrives gift-ready, with a little note inside. Want something more personal? We'd love to help."
      />

      <section aria-label="Gifting occasions" className="bg-ivory pb-24">
        <SplitStack>
          {occasions.map((o, i) => (
            <MediaSplit key={o.t} media={{ type: "image", src: o.img, alt: o.alt, position: o.position }} {...splitRhythm(i)}>
              <h2 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">{o.t}</h2>
              <p className="mt-4 max-w-md text-base leading-relaxed text-cocoa/75">{o.d}</p>
            </MediaSplit>
          ))}
          <MediaSplit
            media={{ type: "video", name: "rose", label: "A pink rose with drops of water on its petals" }}
            {...splitRhythm(occasions.length)}
          >
            <h2 className="font-display text-4xl leading-tight text-cocoa sm:text-5xl">
              Flowers fade. <em className="text-rose-deep">Feeling cared for doesn&apos;t.</em>
            </h2>
            <p className="mt-5 max-w-md text-base leading-relaxed text-cocoa/75">
              Every box is gift-ready, with a note card inside. Pick a box, enter her address on the delivery app, and let it do the talking.
            </p>
          </MediaSplit>
        </SplitStack>
      </section>

      <section id="build-your-box" aria-labelledby="byob" className="scroll-mt-20 bg-gradient-to-b from-lilac/70 to-blush/40 py-24 sm:py-32">
        <div className="mx-auto grid max-w-7xl gap-14 px-4 sm:px-8 lg:grid-cols-[0.9fr_1.1fr]">
          <Reveal className="lg:sticky lg:top-28 lg:self-start">
            <p className="text-[0.7rem] uppercase tracking-[0.35em] text-gold">Coming soon</p>
            <h2 id="byob" className="mt-5 font-display text-5xl leading-[1.05] text-cocoa sm:text-6xl">
              Build your <em className="text-rose-deep">own</em> box.
            </h2>
            <p className="mt-6 max-w-md text-base leading-relaxed text-cocoa/75">
              Choose exactly what goes inside — her favourite treats, her comfort things. Join the waitlist and
              you&apos;ll be first to know when it opens.
            </p>
            <div className="relative mt-10 hidden aspect-[4/3] max-w-md overflow-hidden rounded-[2rem] lg:block">
              <Image src="/images/lifestyle/treat-basket.webp" alt="A pink basket filled with little self-care treats" fill sizes="30vw" className="object-cover" />
            </div>
          </Reveal>
          <Reveal delay={120} className="rounded-[2.5rem] bg-ivory/85 p-6 shadow-[0_40px_80px_-50px_rgba(22,21,43,0.5)] backdrop-blur sm:p-10">
            <BuildBoxForm />
          </Reveal>
        </div>
      </section>

      <section aria-labelledby="bulk" className="bg-ivory py-24">
        <div className="mx-auto max-w-3xl px-4 sm:px-8">
          <Reveal>
            <h2 id="bulk" className="font-display text-4xl text-cocoa sm:text-5xl">Custom & bulk gifting</h2>
            <p className="mt-3 text-sm text-cocoa/70">Tell us about the occasion, how many boxes, and any personal touches. We&apos;ll come back with ideas.</p>
            <div className="mt-10">
              <EnquiryForm defaultSubject="Gifting enquiry" />
            </div>
          </Reveal>
        </div>
      </section>
    </>
  );
}
