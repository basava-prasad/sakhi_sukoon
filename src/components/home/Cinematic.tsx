import Link from "next/link";
import { ScrollFrames } from "@/components/animations/ScrollFrames";
import { sequences } from "@/config/sequences";
import { siteConfig } from "@/config/site";

const eyebrow = "text-[0.7rem] uppercase tracking-[0.35em] text-gold";
const heading = "font-display text-5xl leading-[1.02] text-cocoa sm:text-6xl lg:text-7xl";

/** Bottom-on-mobile, left-centred-on-desktop text block. */
const side = (pos: "left" | "right") =>
  `inset-x-0 bottom-[8%] px-6 sm:px-10 md:inset-x-auto md:bottom-auto md:top-1/2 md:-translate-y-1/2 md:max-w-md ${
    pos === "left" ? "md:left-[6%]" : "md:right-[6%] md:text-right"
  }`;

const scrim = (dir: "b" | "l" | "r") => (
  <div
    aria-hidden="true"
    className={`pointer-events-none absolute inset-0 ${
      dir === "b"
        ? "bg-gradient-to-t from-ivory/90 via-ivory/20 to-transparent"
        : `bg-gradient-to-t from-ivory/90 via-ivory/30 to-transparent md:via-transparent ${
            dir === "l" ? "md:bg-gradient-to-r" : "md:bg-gradient-to-l"
          } md:from-ivory/85`
    }`}
  />
);

/** Chapter 1–3: logo reveal → floating box → unboxing. */
export function CinematicIntro() {
  return (
    <>
      <h1 className="sr-only">
        {siteConfig.name} — {siteConfig.tagline}
      </h1>

      <ScrollFrames
        id="top"
        ariaLabel="Sakhi Sukoon logo reveal"
        sequence={sequences.logoOpening}
        length={230}
        portraitFit="contain"
        background="#f7e4d9"
        overlay={scrim("b")}
        beats={[
          {
            from: 0,
            to: 0.3,
            className: "inset-x-0 bottom-8 flex flex-col items-center gap-3 text-center",
            children: (
              <>
                <span className={eyebrow}>Scroll to unwrap</span>
                <span aria-hidden="true" className="block h-10 w-px overflow-hidden bg-cocoa/15">
                  <span className="animate-cue block h-4 w-px bg-rose-deep" />
                </span>
              </>
            ),
          },
          {
            from: 0.5,
            to: 1,
            className: "inset-x-0 bottom-[9%] px-6 text-center",
            children: (
              <>
                <p className="mx-auto max-w-3xl font-display text-4xl italic leading-tight text-cocoa sm:text-6xl">
                  {siteConfig.tagline}
                </p>
                <p className="mt-4 text-xs uppercase tracking-[0.3em] text-rose-deep">
                  Period care · Self care · Gifting — {siteConfig.city}
                </p>
              </>
            ),
          },
        ]}
      />

      <ScrollFrames
        ariaLabel="The Sakhi Sukoon box"
        sequence={sequences.boxLevitation}
        length={240}
        portraitFit="contain"
        background="#f3dccf"
        overlay={scrim("l")}
        beats={[
          {
            from: 0,
            to: 0.5,
            className: side("left"),
            children: (
              <>
                <p className={eyebrow}>For those days</p>
                <h2 className={`${heading} mt-4`}>
                  Care that <em className="text-shimmer">arrives</em> when you need it.
                </h2>
              </>
            ),
          },
          {
            from: 0.5,
            to: 1,
            className: side("left"),
            children: (
              <>
                <p className={eyebrow}>Thoughtfully curated</p>
                <p className="mt-4 font-display text-3xl leading-snug text-cocoa sm:text-4xl">
                  Period essentials and little joys, wrapped in blush and sealed with love.
                </p>
              </>
            ),
          },
        ]}
      />

      <ScrollFrames
        ariaLabel="Unboxing a Sakhi Sukoon care box"
        sequence={sequences.boxUnboxing}
        length={380}
        portraitFit="contain"
        background="#f0d9cc"
        overlay={scrim("l")}
        beats={[
          {
            from: 0,
            to: 0.3,
            className: side("left"),
            children: (
              <>
                <p className={eyebrow}>The unboxing</p>
                <h2 className={`${heading} mt-4`}>Lift the lid, slowly.</h2>
              </>
            ),
          },
          {
            from: 0.32,
            to: 0.64,
            className: side("left"),
            children: (
              <>
                <p className="font-display text-4xl italic leading-tight text-rose-deep sm:text-5xl">
                  “You&apos;re doing amazing.”
                </p>
                <p className="mt-4 max-w-sm text-base leading-relaxed text-cocoa/80">
                  Every box opens with a little note — because she deserves to hear it, especially today.
                </p>
              </>
            ),
          },
          {
            from: 0.7,
            to: 1,
            className: side("left"),
            children: (
              <>
                <p className={eyebrow}>Inside</p>
                <h2 className={`${heading} mt-4`}>Everything she needs, nestled in blush.</h2>
                <Link
                  href="#collections"
                  className="mt-8 inline-block rounded-full bg-rose-deep px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa"
                >
                  Choose your box
                </Link>
              </>
            ),
          },
        ]}
      />
    </>
  );
}
