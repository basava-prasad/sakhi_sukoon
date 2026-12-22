"use client";

import { useEffect, useRef } from "react";
import { frameSrc, type Sequence } from "@/config/sequences";

const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));

/**
 * A canvas that fills its (positioned) parent and plays a frame sequence as
 * the parent scrolls through the viewport. Frames load progressively
 * (coarse → fine) once it is near the screen, and the nearest loaded frame is
 * shown until the exact one arrives.
 */
export function ScrollFrames({
  sequence: { name, frames },
  label,
  focus = 0.5,
}: {
  sequence: Sequence;
  label: string;
  /** Horizontal point (0–1) kept in view when the frame is cropped. */
  focus?: number;
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;

    const images: (HTMLImageElement | undefined)[] = new Array(frames);
    let started = false;
    let drawn = -1;
    let target = 0;
    let raf = 0;
    let disposed = false;

    const loadOrder = () => {
      // 0, then every 16th, 8th, 4th, 2nd, then the rest: scrubbing works early.
      const order = new Set<number>();
      for (const step of [16, 8, 4, 2, 1]) {
        for (let i = 0; i < frames; i += step) order.add(i);
      }
      return [...order];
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
            if (img.naturalWidth) images[i] = img;
            schedule();
            pump();
          };
          img.src = frameSrc(name, i);
        }
      };
      pump();
    };

    const nearestReady = (i: number) => {
      for (let d = 0; d < frames; d++) {
        if (images[i - d]) return i - d;
        if (images[i + d]) return i + d;
      }
      return -1;
    };

    const update = () => {
      raf = 0;
      if (disposed) return;
      const rect = canvas.getBoundingClientRect();
      const vh = window.innerHeight;
      // Travel is 0 as the top edge enters and 1 as the bottom edge leaves;
      // play over the middle of it, while the picture is properly in view.
      const travel = (vh - rect.top) / (vh + rect.height);
      target = Math.round(clamp((travel - 0.2) / 0.6) * (frames - 1));

      const i = nearestReady(target);
      if (i < 0 || i === drawn) return;
      const img = images[i]!;
      const cw = canvas.width, ch = canvas.height;
      const s = Math.max(cw / img.naturalWidth, ch / img.naturalHeight);
      const dw = img.naturalWidth * s, dh = img.naturalHeight * s;
      ctx.drawImage(img, clamp(cw / 2 - dw * focus, cw - dw, 0), (ch - dh) / 2, dw, dh);
      drawn = i;
    };

    function schedule() {
      if (!raf) raf = requestAnimationFrame(update);
    }

    const resize = new ResizeObserver(() => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(canvas.clientWidth * dpr);
      canvas.height = Math.round(canvas.clientHeight * dpr);
      drawn = -1; // resizing clears the canvas
      schedule();
    });
    resize.observe(canvas);

    const io = new IntersectionObserver((entries) => entries.some((e) => e.isIntersecting) && start(), {
      rootMargin: "75% 0px",
    });
    io.observe(canvas);
    window.addEventListener("scroll", schedule, { passive: true });

    return () => {
      disposed = true;
      io.disconnect();
      resize.disconnect();
      cancelAnimationFrame(raf);
      window.removeEventListener("scroll", schedule);
    };
  }, [name, frames, focus]);

  return <canvas ref={canvasRef} role="img" aria-label={label} className="absolute inset-0 h-full w-full" />;
}
