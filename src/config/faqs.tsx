import Link from "next/link";
import type { ReactNode } from "react";

export const faqs: { q: string; a: ReactNode }[] = [
  {
    q: "How do I order a box?",
    a: "Choose your box on our site and tap Zepto, Blinkit or Swiggy Instamart. You'll complete the order on that app, just like any other purchase.",
  },
  {
    q: "Where do you deliver?",
    a: <>We&apos;re currently delivering across Pune. Elsewhere? <Link className="underline" href="/contact#city">Tell us your city</Link> and we&apos;ll let you know when we arrive.</>,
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
