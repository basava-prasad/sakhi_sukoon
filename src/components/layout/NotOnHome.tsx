"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

/** Hides shared layout content on the landing page. */
export function NotOnHome({ children }: { children: ReactNode }) {
  return usePathname() === "/" ? null : children;
}
