"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { frameSrc, type Sequence } from "@/config/sequences";

export type Beat = {
  /** Scroll progress window (0–1) in which this beat is visible. */
  from: number;
  to: number;
  className?: string;
  children: ReactNode;
};

type Props = {
  sequence: Sequence;
  /** Scroll distance in viewport heights. */
  length?: number;
  beats?: Beat[];
  /** Portrait screens: letterbox the video instead of cropping it. */
  portraitFit?: "cover" | "contain";
  /** Fill behind letterboxed frames. */
  background?: string;
  /** Extra layer between the canvas and the beats (e.g. a gradient scrim). */
  overlay?: ReactNode;
  id?: string;
  ariaLabel?: string;
};

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));

/**
 * A pinned, full-screen canvas that maps scroll progress through the section
 * to a frame of the sequence. Frames load progressively (coarse → fine) once
 * the section is near the viewport, and the nearest loaded frame is shown
 * until the exact one arrives.
 */
export function ScrollFrames({
  sequence,
  length = 300,
  beats = [],
  portraitFit = "cover",
  background = "transparent",
  overlay,
  id,
  ariaLabel,
}: Props) {
  const sectionRef = useRef<HTMLElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const beatRefs = useRef<(HTMLDivElement | null)[]>([]);
  // Only the beat windows matter to the scroll loop; keep the effect stable
  // across re-renders that pass a fresh `beats` array.
  const windows = beats.map((b) => `${b.from}-${b.to}`).join(",");

  useEffect(() => {
    const beatWindows = windows ? windows.split(",").map((w) => w.split("-").map(Number)) : [];
    const section = sectionRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!section || !canvas || !ctx) return;

    const { name, frames } = sequence;
    const images: (HTMLImageElement | undefined)[] = new Array(frames);
    const ready = new Uint8Array(frames);
    let started = false;
    let drawn = -1;
    let target = 0;
    let raf = 0;
    let disposed = false;

    const loadOrder = () => {
      // 0, then every 16th, 8th, 4th, 2nd, then the rest: scrubbing works early.
      const order: number[] = [];
      const seen = new Uint8Array(frames);
      for (const step of [16, 8, 4, 2, 1]) {
        for (let i = 0; i < frames; i += step) if (!seen[i]) { seen[i] = 1; order.push(i); }
      }
      if (!seen[frames - 1]) order.push(frames - 1);
      return order;
    };

    const start = () => {
      if (started) return;
      started = true;
      const queue = loadOrder();
      let inFlight = 0;
      const pump = () => {
        while (!disposed && inFlight < 6 && queue.length) {
          const i = queue.shift()!;
          const img = new Image();
          img.decoding = "async";
          inFlight++;
          img.onload = img.onerror = () => {
            inFlight--;
            if (img.naturalWidth) { images[i] = img; ready[i] = 1; }
            if (Math.abs(i - target) < Math.abs(drawn - target) || drawn === -1) schedule(true);
            pump();
          };
          img.src = frameSrc(name, i);
        }
      };
      pump();
    };

    const nearestReady = (i: number) => {
      for (let d = 0; d < frames; d++) {
        if (i - d >= 0 && ready[i - d]) return i - d;
        if (i + d < frames && ready[i + d]) return i + d;
      }
      return -1;
    };

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = canvas.clientWidth, h = canvas.clientHeight;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      drawn = -1;
      schedule(true);
    };

    const draw = (force: boolean) => {
      const i = nearestReady(target);
      if (i < 0 || (!force && i === drawn)) return;
      const img = images[i]!;
      const cw = canvas.width, ch = canvas.height;
      const iw = img.naturalWidth, ih = img.naturalHeight;
      const portrait = cw / ch < 1;
      const fit = portrait ? portraitFit : "cover";
      const s = fit === "cover" ? Math.max(cw / iw, ch / ih) : Math.min(cw / iw, ch / ih);
      const dw = iw * s, dh = ih * s;
      ctx.clearRect(0, 0, cw, ch);
      ctx.drawImage(img, (cw - dw) / 2, (ch - dh) / 2, dw, dh);
      drawn = i;
    };

    const update = (force = false) => {
      raf = 0;
      const rect = section.getBoundingClientRect();
      const vh = window.innerHeight;
      const scrollable = rect.height - vh;
      const p = scrollable > 0 ? clamp(-rect.top / scrollable) : 0;
      target = Math.round(p * (frames - 1));
      draw(force);

      beatRefs.current.forEach((el, k) => {
        const w = beatWindows[k];
        if (!el || !w) return;
        const [from, to] = w;
        const span = to - from;
        const edge = Math.min(0.12, span / 3);
        let o: number;
        if (p < from || p > to) o = 0;
        else if (from > 0 && p < from + edge) o = (p - from) / edge;
        else if (to < 1 && p > to - edge) o = (to - p) / edge;
        else o = 1;
        const local = span > 0 ? (p - from) / span : 0;
        el.style.opacity = o.toFixed(3);
        el.style.transform = `translate3d(0, ${((0.5 - local) * 40).toFixed(1)}px, 0)`;
        el.style.pointerEvents = o > 0.6 ? "auto" : "none";
        el.setAttribute("aria-hidden", o < 0.05 ? "true" : "false");
      });
    };

    function schedule(force = false) {
      if (force) { cancelAnimationFrame(raf); raf = requestAnimationFrame(() => update(true)); return; }
      if (!raf) raf = requestAnimationFrame(() => update());
    }

    const io = new IntersectionObserver(
      (entries) => entries.some((e) => e.isIntersecting) && start(),
      { rootMargin: "150% 0px" }
    );
    io.observe(section);

    const onScroll = () => schedule();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", resize);
    resize();

    return () => {
      disposed = true;
      io.disconnect();
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", resize);
    };
  }, [sequence.name, sequence.frames, windows, portraitFit]);

  return (
    <section
      ref={sectionRef}
      id={id}
      aria-label={ariaLabel}
      className="relative"
      style={{ height: `${length}vh` }}
    >
      <div className="sticky top-0 h-svh w-full overflow-hidden" style={{ background }}>
        <canvas ref={canvasRef} className="absolute inset-0 h-full w-full" aria-hidden="true" />
        {overlay}
        {beats.map((b, k) => (
          <div
            key={k}
            ref={(el) => { beatRefs.current[k] = el; }}
            className={`beat absolute ${b.className ?? "inset-x-0 bottom-[12%] px-6 text-center"}`}
            aria-hidden="true"
          >
            {b.children}
          </div>
        ))}
      </div>
    </section>
  );
}
