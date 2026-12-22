import { BoxReveal } from "@/components/three/BoxReveal";
import { siteConfig } from "@/config/site";

/** Landing only: everything else lives on its own page in the menu. */
export default function HomePage() {
  return (
    <>
      <h1 className="sr-only">
        {siteConfig.name} — {siteConfig.tagline}
      </h1>
      <BoxReveal />
    </>
  );
}
