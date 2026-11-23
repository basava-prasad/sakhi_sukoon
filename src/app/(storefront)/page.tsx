import { CinematicIntro } from "@/components/home/Cinematic";
import { InsideTheBox } from "@/components/home/InsideTheBox";
import { CityNotify, Collections, GiftingCta, HowItWorks, Testimonials, WeGetIt } from "@/components/home/Sections";

export default function HomePage() {
  return (
    <>
      <CinematicIntro />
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
