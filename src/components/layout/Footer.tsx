import Link from "next/link";
import { siteConfig } from "@/config/site";
import { boxes } from "@/config/catalog";
import { NotOnHome } from "./NotOnHome";
import { Wordmark } from "./Wordmark";

export function Footer() {
  return (
    <footer className="relative overflow-hidden bg-cocoa text-ivory/80">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-40 left-1/2 h-80 w-[60rem] -translate-x-1/2 rounded-full bg-rose/30 blur-3xl"
      />
      <div className="relative mx-auto grid max-w-7xl gap-12 px-4 py-16 sm:px-8 md:auto-cols-fr md:grid-flow-col">
        <div>
          <div className="[&_span:first-child]:text-blush [&_span:last-child]:text-petal">
            <Wordmark />
          </div>
          <NotOnHome>
            <p className="mt-5 max-w-xs font-display text-2xl italic leading-snug text-blush">{siteConfig.tagline}</p>
            <p className="mt-4 text-sm text-ivory/60">Curated with care in {siteConfig.city}.</p>
          </NotOnHome>
        </div>

        <FooterCol title="Boxes">
          {boxes.map((b) => (
            <FooterLink key={b.slug} href={`/products/${b.slug}`}>{b.name}</FooterLink>
          ))}
          <FooterLink href="/gifting#build-your-box">Build your own</FooterLink>
        </FooterCol>

        <NotOnHome>
          <FooterCol title="Sakhi Sukoon">
            <FooterLink href="/inside">What&apos;s inside</FooterLink>
            <FooterLink href="/ritual">The ritual</FooterLink>
            <FooterLink href="/about">Our story</FooterLink>
            <FooterLink href="/gifting">Gifting</FooterLink>
            <FooterLink href="/faq">FAQ</FooterLink>
            <FooterLink href="/contact">Contact</FooterLink>
          </FooterCol>
        </NotOnHome>

        <FooterCol title="Shop on">
          <li className="text-sm">Zepto</li>
          <li className="text-sm">Blinkit</li>
          <li className="text-sm">Swiggy Instamart</li>
        </FooterCol>
      </div>
      <div className="relative border-t border-ivory/10">
        <p className="mx-auto max-w-7xl px-4 py-6 text-xs tracking-wide text-ivory/50 sm:px-8">
          © {new Date().getFullYear()} {siteConfig.name}. Made with love, for every sakhi.
        </p>
      </div>
    </footer>
  );
}

function FooterCol({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h3 className="text-[0.7rem] uppercase tracking-[0.3em] text-champagne">{title}</h3>
      <ul className="mt-5 space-y-3">{children}</ul>
    </div>
  );
}

function FooterLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <li>
      <Link href={href} className="text-sm transition-colors hover:text-blush">
        {children}
      </Link>
    </li>
  );
}
