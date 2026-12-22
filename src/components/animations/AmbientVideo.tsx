"use client";

import { useEffect, useRef, useState } from "react";

/**
 * A silent, looping background film: public/videos/<name>.mp4 with
 * <name>.webp as its poster. Fetches and plays only while on screen, stays on
 * the poster for reduced-motion users, and can always be paused.
 */
export function AmbientVideo({
  name,
  label,
  position,
  className = "",
}: {
  name: string;
  label: string;
  /** CSS object-position, for films whose subject is off-centre. */
  position?: string;
  className?: string;
}) {
  const ref = useRef<HTMLVideoElement>(null);
  /** null until the visitor presses the button; then their choice wins. */
  const choice = useRef<"play" | "pause" | null>(null);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    const video = ref.current;
    if (!video) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const io = new IntersectionObserver(
      ([e]) => {
        const wanted = choice.current ? choice.current === "play" : !reduce;
        if (e.isIntersecting && wanted) video.play().catch(() => {}); // autoplay may be blocked: poster stays
        else video.pause();
      },
      { threshold: 0.2 }
    );
    io.observe(video);
    return () => io.disconnect();
  }, []);

  const toggle = () => {
    const video = ref.current;
    if (!video) return;
    choice.current = video.paused ? "play" : "pause";
    if (video.paused) video.play().catch(() => {});
    else video.pause();
  };

  return (
    <div className={`overflow-hidden ${className}`}>
      <video
        ref={ref}
        src={`/videos/${name}.mp4`}
        poster={`/videos/${name}.webp`}
        aria-label={label}
        muted
        loop
        playsInline
        preload="none"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        className="absolute inset-0 h-full w-full object-cover"
        style={{ objectPosition: position }}
      />
      <button
        type="button"
        onClick={toggle}
        aria-label={`${playing ? "Pause" : "Play"} video: ${label}`}
        className="absolute right-4 top-4 z-10 grid h-10 w-10 place-items-center rounded-full bg-ivory/80 text-cocoa backdrop-blur transition hover:bg-ivory"
      >
        <svg aria-hidden="true" viewBox="0 0 16 16" className="h-3.5 w-3.5" fill="currentColor">
          {playing ? <path d="M3 2h3.5v12H3zM9.5 2H13v12H9.5z" /> : <path d="M4 2l10 6-10 6z" />}
        </svg>
      </button>
    </div>
  );
}
