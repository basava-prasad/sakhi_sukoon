import type { Metadata } from "next";
import { PageHero } from "@/components/layout/PageHero";
import { Reveal } from "@/components/animations/Reveal";
import { CityNotify } from "@/components/home/Sections";
import { EnquiryForm } from "@/components/forms/EnquiryForm";

export const metadata: Metadata = {
  title: "Contact",
  description: "Questions, gifting ideas or feedback — write to Sakhi Sukoon.",
};

export default function ContactPage() {
  return (
    <>
      <PageHero
        eyebrow="Say hello"
        title={<>We&apos;d love to <em className="text-shimmer">hear from you.</em></>}
        intro="Questions about a box, a gifting idea, or just a note — we read every message and reply within a day."
      />
      <section className="bg-ivory pb-28">
        <Reveal className="mx-auto max-w-3xl rounded-[2.5rem] bg-shell/60 p-6 ring-1 ring-cocoa/5 sm:p-12">
          <EnquiryForm />
        </Reveal>
      </section>
      <CityNotify />
    </>
  );
}
