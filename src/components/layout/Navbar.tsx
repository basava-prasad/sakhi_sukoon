"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { siteConfig } from "@/config/site";
import { Wordmark } from "./Wordmark";

export function Navbar() {
  const pathname = usePathname();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => setOpen(false), [pathname]);

  const solid = scrolled || open;

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 transition-[background-color,box-shadow,backdrop-filter] duration-500 ${
        solid ? "bg-ivory/80 shadow-[0_1px_0_rgba(22,21,43,0.08)] backdrop-blur-xl" : "bg-transparent"
      }`}
    >
      <nav className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:h-20 sm:px-8" aria-label="Main">
        <Wordmark />

        <ul className="hidden items-center gap-5 lg:flex xl:gap-8">
          {siteConfig.nav.map((item) => {
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className={`relative whitespace-nowrap text-[0.75rem] uppercase tracking-[0.14em] transition-colors xl:text-[0.8rem] xl:tracking-[0.18em] hover:text-rose-deep ${
                    active ? "text-rose-deep" : "text-cocoa/80"
                  } after:absolute after:-bottom-1 after:left-0 after:h-px after:bg-gold after:transition-all ${
                    active ? "after:w-full" : "after:w-0 hover:after:w-full"
                  }`}
                >
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>

        <div className="flex items-center gap-3">
          <Link
            href="/shop"
            className="hidden rounded-full bg-rose-deep px-5 py-2.5 text-[0.75rem] uppercase tracking-[0.18em] text-ivory transition hover:bg-cocoa sm:inline-block"
          >
            Shop boxes
          </Link>
          <button
            type="button"
            className="grid h-10 w-10 place-items-center rounded-full text-cocoa lg:hidden"
            aria-expanded={open}
            aria-controls="mobile-menu"
            aria-label={open ? "Close menu" : "Open menu"}
            onClick={() => setOpen((o) => !o)}
          >
            <span className="relative block h-3 w-5">
              <span className={`absolute left-0 h-px w-5 bg-current transition ${open ? "top-1.5 rotate-45" : "top-0"}`} />
              <span className={`absolute left-0 top-1.5 h-px w-5 bg-current transition ${open ? "opacity-0" : ""}`} />
              <span className={`absolute left-0 h-px w-5 bg-current transition ${open ? "top-1.5 -rotate-45" : "top-3"}`} />
            </span>
          </button>
        </div>
      </nav>

      <div
        id="mobile-menu"
        className={`transition-[max-height,visibility] duration-500 lg:hidden ${
          open ? "max-h-[calc(100svh-4rem)] overflow-y-auto" : "invisible max-h-0 overflow-hidden"
        }`}
      >
        <ul className="flex flex-col gap-1 px-4 pb-6">
          {siteConfig.nav.map((item) => (
            <li key={item.href}>
              <Link href={item.href} className="block py-2.5 font-display text-2xl text-cocoa">
                {item.label}
              </Link>
            </li>
          ))}
          <li className="pt-2">
            <Link href="/shop" className="block rounded-full bg-rose-deep py-3 text-center text-sm uppercase tracking-[0.18em] text-ivory">
              Shop boxes
            </Link>
          </li>
        </ul>
      </div>
    </header>
  );
}
