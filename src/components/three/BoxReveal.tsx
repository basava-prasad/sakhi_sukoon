"use client";

import { Component, useCallback, useEffect, useRef, useState, type ComponentType, type ReactNode } from "react";
import Image from "next/image";
import Link from "next/link";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { siteConfig } from "@/config/site";
import type { RevealBridge } from "./BoxRevealCanvas";

const MODEL_URL = "/models/sakhi-box.glb";
const POSTER = "/images/box-reveal/poster.webp";
const HERO = "/images/box-reveal/hero.webp";
/** Scroll distance of the pinned animation, in viewport heights. */
const LENGTH_VH = 650;

/**
 * Caption windows in animation progress (frame f of the Blender timeline is
 * (f - 1) / 299). Kept outside the 3D composition: left on wide screens,
 * bottom on phones.
 */
const BEATS: { from: number; to: number; eyebrow: string; text: ReactNode }[] = [
  { from: 0.0, to: 0.13, eyebrow: `Period care · Self care · Gifting — ${siteConfig.city}`, text: siteConfig.tagline },
  { from: 0.16, to: 0.35, eyebrow: "Blush & rose gold", text: "Soft-touch blush, finished in foil." },
  { from: 0.37, to: 0.53, eyebrow: "The unboxing", text: "Lift the lid, slowly." },
  { from: 0.55, to: 0.67, eyebrow: "Inside", text: "Every little thing, chosen with care." },
  // Final frame: stays on screen beside the open box (to: 1 = no fade-out).
  { from: 0.84, to: 1, eyebrow: siteConfig.name, text: <>A little Sukoon, <em className="block">just for you.</em></> },
];

type Status = "idle" | "loading" | "ready" | "fallback";
type CanvasModule = ComponentType<{
  gltf: GLTF;
  bridge: React.MutableRefObject<RevealBridge>;
  lowPower: boolean;
  onFirstFrame: () => void;
}>;

function hasWebGL() {
  try {
    const c = document.createElement("canvas");
    return !!(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}

class CanvasBoundary extends Component<{ onError: () => void; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidCatch(error: unknown) {
    console.warn("[BoxReveal] 3D scene failed, showing still image.", error);
    this.props.onError();
  }
  render() {
    return this.state.failed ? null : this.props.children;
  }
}

/**
 * Scroll-driven 3D unboxing of the Sakhi Sukoon box. The Blender animation
 * (public/models/sakhi-box.glb) is scrubbed by scroll: progress 0 → 1 maps to
 * the whole timeline, and scrolling back plays it in reverse.
 */
export function BoxReveal() {
  const sectionRef = useRef<HTMLElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const beatRefs = useRef<(HTMLDivElement | null)[]>([]);
  const ctaRef = useRef<HTMLDivElement>(null);
  const cueRef = useRef<HTMLDivElement>(null);
  const bridge = useRef<RevealBridge>({ progress: 0 });

  const [status, setStatus] = useState<Status>("idle");
  const [loaded, setLoaded] = useState(0);
  const [shown, setShown] = useState(false);
  const [scene, setScene] = useState<{ Canvas: CanvasModule; gltf: GLTF } | null>(null);
  const [lowPower, setLowPower] = useState(false);
  const [staticMode, setStaticMode] = useState(false);

  const fallback = useCallback(() => setStatus("fallback"), []);
  const onFirstFrame = useCallback(() => setShown(true), []);

  // Reduced motion / no WebGL: a still hero image, no pinning.
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || !hasWebGL()) {
      setStaticMode(true);
      setStatus("fallback");
    }
    setLowPower(window.matchMedia("(max-width: 767px)").matches || (navigator.hardwareConcurrency ?? 8) <= 4);
  }, []);

  // Lazy-load: fetch three.js, the canvas and the model when the section nears the viewport.
  useEffect(() => {
    const section = sectionRef.current;
    if (!section || staticMode) return;
    let cancelled = false;
    const io = new IntersectionObserver(
      async (entries) => {
        if (!entries.some((e) => e.isIntersecting)) return;
        io.disconnect();
        setStatus("loading");
        try {
          const [{ GLTFLoader }, canvasMod] = await Promise.all([
            import("three/examples/jsm/loaders/GLTFLoader.js"),
            import("./BoxRevealCanvas"),
          ]);
          const gltf = await new GLTFLoader().loadAsync(MODEL_URL, (e) => {
            if (e.total) setLoaded(e.loaded / e.total);
          });
          if (cancelled) return;
          setScene({ Canvas: canvasMod.default, gltf });
          setStatus("ready");
        } catch (error) {
          console.warn("[BoxReveal] Could not load the 3D model.", error);
          if (!cancelled) setStatus("fallback");
        }
      },
      { rootMargin: "120% 0px" }
    );
    io.observe(section);
    return () => {
      cancelled = true;
      io.disconnect();
    };
  }, [staticMode]);

  // Pin + scrub with GSAP ScrollTrigger (Lenis drives native scroll, so no extra wiring).
  useEffect(() => {
    const section = sectionRef.current;
    const stage = stageRef.current;
    if (!section || !stage || staticMode) return;
    let ctx: { revert: () => void } | undefined;
    let disposed = false;

    (async () => {
      const [{ gsap }, { ScrollTrigger }] = await Promise.all([import("gsap"), import("gsap/ScrollTrigger")]);
      if (disposed) return;
      gsap.registerPlugin(ScrollTrigger);
      ScrollTrigger.config({ ignoreMobileResize: true });

      ctx = gsap.context(() => {
        const state = { p: 0 };
        const tl = gsap.timeline({
          defaults: { ease: "none" },
          scrollTrigger: {
            trigger: section,
            start: "top top",
            end: () => `+=${(window.innerHeight * LENGTH_VH) / 100}`,
            pin: stage,
            scrub: 0.8,
            invalidateOnRefresh: true,
            anticipatePin: 1,
          },
        });
        tl.to(state, {
          p: 1,
          duration: 1,
          onUpdate: () => {
            bridge.current.progress = state.p;
            bridge.current.invalidate?.();
          },
        }, 0);

        BEATS.forEach((b, i) => {
          const el = beatRefs.current[i];
          if (!el) return;
          const fade = Math.min(0.04, (b.to - b.from) / 4);
          if (b.from > 0) {
            tl.fromTo(el, { autoAlpha: 0, y: 24 }, { autoAlpha: 1, y: 0, duration: fade, ease: "power2.out" }, b.from);
          } else {
            gsap.set(el, { autoAlpha: 1 });
          }
          if (b.to < 1) {
            tl.to(el, { autoAlpha: 0, y: -24, duration: fade, ease: "power2.in" }, b.to - fade);
          }
        });
        if (cueRef.current) {
          tl.to(cueRef.current, { autoAlpha: 0, duration: 0.03 }, 0.01);
        }
        if (ctaRef.current) {
          tl.fromTo(ctaRef.current, { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: 0.05, ease: "power2.out" }, 0.93);
        }
      }, section);
    })();

    return () => {
      disposed = true;
      ctx?.revert();
    };
  }, [staticMode]);

  // Layout above may change once fonts/images settle; keep trigger positions right.
  useEffect(() => {
    if (status !== "ready") return;
    import("gsap/ScrollTrigger").then(({ ScrollTrigger }) => ScrollTrigger.refresh());
  }, [status]);

  if (staticMode) return <StaticReveal />;

  const Scene = scene?.Canvas;
  return (
    <section ref={sectionRef} id="top" aria-label="Unboxing the Sakhi Sukoon gift box" className="relative">
      <div
        ref={stageRef}
        className="relative h-svh w-full overflow-hidden"
        style={{
          background:
            "radial-gradient(120% 80% at 50% 62%, #fbeee8 0%, #f5dfd7 45%, #ecccc2 100%)",
        }}
      >
        {/* Poster (same camera as frame 1) until the first 3D frame is on screen. */}
        <Image
          src={POSTER}
          alt=""
          fill
          priority
          sizes="100vw"
          className={`object-cover transition-opacity duration-700 ${shown ? "opacity-0" : "opacity-100"}`}
        />

        {status === "ready" && Scene && scene && (
          <div className={`absolute inset-0 transition-opacity duration-700 ${shown ? "opacity-100" : "opacity-0"}`}>
            <CanvasBoundary onError={fallback}>
              <Scene gltf={scene.gltf} bridge={bridge} lowPower={lowPower} onFirstFrame={onFirstFrame} />
            </CanvasBoundary>
          </div>
        )}

        {status === "fallback" && (
          <Image src={HERO} alt="The open Sakhi Sukoon box with its contents" fill sizes="100vw" className="object-cover" />
        )}

        {/* Loading state */}
        <div
          aria-hidden={shown || status === "fallback"}
          className={`pointer-events-none absolute inset-x-0 top-[14%] flex flex-col items-center gap-3 transition-opacity duration-500 ${
            !shown && status !== "fallback" ? "opacity-100" : "opacity-0"
          }`}
        >
          <span className="text-[0.65rem] uppercase tracking-[0.35em] text-rose-deep/80">Preparing your box</span>
          <span className="block h-px w-40 overflow-hidden bg-cocoa/10">
            <span
              className="block h-px bg-gold transition-[width] duration-300"
              style={{ width: `${Math.round((status === "ready" ? 1 : loaded) * 100)}%` }}
            />
          </span>
        </div>

        {/* Captions */}
        {BEATS.map((b, i) => (
          <div
            key={i}
            ref={(el) => {
              beatRefs.current[i] = el;
            }}
            className={`${b.to < 1 ? "bottom-[13%]" : "bottom-[17%]"} pointer-events-none invisible absolute inset-x-0 px-6 text-center opacity-0 md:inset-x-auto md:bottom-auto md:left-[calc(5%-1.75rem)] md:top-1/2 md:max-w-[27.5rem] md:-translate-y-1/2 md:rounded-3xl md:bg-[#fbeee8]/75 md:px-7 md:py-6 md:text-left md:backdrop-blur-[6px] lg:left-[calc(6%-1.75rem)]`}
          >
            <p className="text-[0.68rem] uppercase tracking-[0.35em] text-gold">{b.eyebrow}</p>
            <p className="mt-3 font-display text-3xl leading-tight text-cocoa sm:text-4xl lg:text-5xl">{b.text}</p>
          </div>
        ))}

        <div
          ref={cueRef}
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 bottom-5 flex flex-col items-center gap-2"
        >
          <span className="text-[0.65rem] uppercase tracking-[0.35em] text-gold">Scroll to unwrap</span>
          <span className="block h-8 w-px overflow-hidden bg-cocoa/15">
            <span className="animate-cue block h-3 w-px bg-rose-deep" />
          </span>
        </div>

        <div ref={ctaRef} className="invisible absolute inset-x-0 bottom-[5%] flex justify-center opacity-0">
          <Link
            href="#collections"
            className="rounded-full bg-rose-deep/95 px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory shadow-[0_18px_40px_-18px_rgba(90,54,52,0.6)] transition hover:bg-cocoa"
          >
            Choose your box
          </Link>
        </div>
      </div>
    </section>
  );
}

function StaticReveal() {
  return (
    <section aria-label="The Sakhi Sukoon gift box" className="bg-[#f5dfd7] px-4 py-24 sm:px-8">
      <div className="mx-auto max-w-6xl text-center">
        <p className="text-[0.7rem] uppercase tracking-[0.35em] text-gold">Inside</p>
        <h2 className="mt-4 font-display text-4xl leading-tight text-cocoa sm:text-6xl">
          Every little thing, chosen with care.
        </h2>
        <div className="relative mt-12 aspect-video overflow-hidden rounded-[2rem]">
          <Image src={HERO} alt="The open Sakhi Sukoon box with its contents" fill sizes="(min-width: 1152px) 1152px, 100vw" className="object-cover" />
        </div>
        <Link
          href="#collections"
          className="mt-10 inline-block rounded-full bg-rose-deep px-7 py-3.5 text-xs uppercase tracking-[0.2em] text-ivory transition hover:bg-cocoa"
        >
          Choose your box
        </Link>
      </div>
    </section>
  );
}
