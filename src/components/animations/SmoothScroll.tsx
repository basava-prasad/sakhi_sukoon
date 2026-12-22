"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";
import Lenis from "lenis";

/** Lenis smooth scrolling (skipped for reduced-motion users). */
export function SmoothScroll() {
  const pathname = usePathname();
  const lenisRef = useRef<Lenis | null>(null);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const lenis = new Lenis({ autoRaf: true, lerp: 0.09 });
    lenisRef.current = lenis;
    return () => {
      lenis.destroy();
      lenisRef.current = null;
    };
  }, []);

  // New page: start at the top, or stay where the router put us for a #hash.
  // Going through Lenis also drops momentum left over from the previous page.
  useEffect(() => {
    const top = window.location.hash ? window.scrollY : 0;
    window.scrollTo(0, top);
    lenisRef.current?.scrollTo(top, { immediate: true, force: true });
  }, [pathname]);

  return null;
}
