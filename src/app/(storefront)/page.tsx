import { InsideTheBox } from "@/components/home/InsideTheBox";
import { BoxReveal } from "@/components/three/BoxReveal";
import { siteConfig } from "@/config/site";
import { CityNotify, Collections, GiftingCta, HowItWorks, Testimonials, WeGetIt } from "@/components/home/Sections";

export default function HomePage() {
  return (
    <>
      <h1 className="sr-only">
        {siteConfig.name} — {siteConfig.tagline}
      </h1>
      <BoxReveal />
      <WeGetIt />
      <InsideTheBox />
      <Collections />
      <HowItWorks />
      <Testimonials />
      <GiftingCta />
      <CityNotify />
    </>
  );
}

export const revalidate = 300;
