/**
 * Storefront catalogue: box tiers and what goes inside them.
 * Box contents and quantities are a starting draft — edit freely.
 * Marketplace links come from Supabase `marketplace_listings` (matched by slug).
 */

const ITEMS = "/images/items";

export type ItemKey =
  | "pads" | "tea" | "chocolate" | "mask" | "candle" | "socks"
  | "scrunchies" | "plushie" | "stickers" | "cookies" | "wax" | "giftCard";

export type BoxItem = {
  key: ItemKey;
  name: string;
  blurb: string;
  benefit: string;
  image: string;
};

export const items: Record<ItemKey, BoxItem> = {
  pads: {
    key: "pads", name: "Ultra-soft sanitary pads",
    blurb: "Cottony-soft, breathable pads with wings, for day and night.",
    benefit: "Leak-safe comfort that lets you forget you're on your period.",
    image: `${ITEMS}/pads.webp`,
  },
  tea: {
    key: "tea", name: "Calming herbal tea",
    blurb: "A warm, caffeine-free blend to sip slowly.",
    benefit: "Soothes cramps and settles a restless mind.",
    image: `${ITEMS}/tea.webp`,
  },
  chocolate: {
    key: "chocolate", name: "Dark chocolate",
    blurb: "Rich, smooth dark chocolate squares.",
    benefit: "Magnesium-rich comfort for cravings and mood dips.",
    image: `${ITEMS}/chocolate.webp`,
  },
  mask: {
    key: "mask", name: "Collagen sheet mask",
    blurb: "A hydrating sheet mask for a 15-minute pause.",
    benefit: "Plumps and calms hormonal, tired skin.",
    image: `${ITEMS}/mask.webp`,
  },
  candle: {
    key: "candle", name: "Scented soy candle",
    blurb: "Hand-poured candle in a soft, calming fragrance.",
    benefit: "Turns any room into a quiet little sanctuary.",
    image: `${ITEMS}/candle.webp`,
  },
  socks: {
    key: "socks", name: "Cosy socks",
    blurb: "Soft, cute socks for curled-up evenings.",
    benefit: "Warm feet, happier body — especially on crampy days.",
    image: `${ITEMS}/socks.webp`,
  },
  scrunchies: {
    key: "scrunchies", name: "Satin scrunchies",
    blurb: "Gentle satin scrunchies in soft shades.",
    benefit: "Hair up, no pulling, no creases.",
    image: `${ITEMS}/scrunchies.webp`,
  },
  plushie: {
    key: "plushie", name: "Mini plushie",
    blurb: "A tiny, huggable companion.",
    benefit: "Something soft to hold on the hard days.",
    image: `${ITEMS}/plushie.webp`,
  },
  stickers: {
    key: "stickers", name: "Cute sticker sheet",
    blurb: "A sheet of playful stickers for journals and phones.",
    benefit: "A small, silly spark of joy.",
    image: `${ITEMS}/stickers.webp`,
  },
  cookies: {
    key: "cookies", name: "Choco-chip cookies",
    blurb: "Freshly baked, gooey-centred cookies.",
    benefit: "Because some days just need a cookie.",
    image: `${ITEMS}/cookies.webp`,
  },
  wax: {
    key: "wax", name: "Roll-on wax",
    blurb: "Easy, mess-free roll-on wax for at-home grooming.",
    benefit: "Salon-smooth self-care on your own schedule.",
    image: `${ITEMS}/wax.webp`,
  },
  giftCard: {
    key: "giftCard", name: "Handwritten note card",
    blurb: "A little card that says what she needs to hear.",
    benefit: "“You're doing amazing.” Every single box.",
    image: `${ITEMS}/gift-card.webp`,
  },
};

export type Tier = "basic" | "premium" | "luxury";

export type Box = {
  slug: string;
  tier: Tier;
  name: string;
  price: number;
  tagline: string;
  description: string;
  image: string;
  gallery: string[];
  contents: { item: ItemKey; qty: string }[];
  highlight?: string;
};

export const boxes: Box[] = [
  {
    slug: "basic-box",
    tier: "basic",
    name: "Basic Box",
    price: 258,
    tagline: "The everyday essentials, wrapped in love.",
    description:
      "Everything you need to get through the first days, comfortably — soft pads, a warm cup of herbal tea and a little something sweet.",
    image: "/images/products/basic-box-open.webp",
    gallery: ["/images/products/basic-box-open.webp", `${ITEMS}/tea.webp`, `${ITEMS}/chocolate.webp`, `${ITEMS}/pads.webp`],
    contents: [
      { item: "pads", qty: "6 pads" },
      { item: "tea", qty: "2 sachets" },
      { item: "chocolate", qty: "1 bar" },
      { item: "stickers", qty: "1 sheet" },
      { item: "giftCard", qty: "1 card" },
    ],
  },
  {
    slug: "premium-box",
    tier: "premium",
    name: "Premium Box",
    price: 699,
    tagline: "Comfort, care and a little pampering.",
    description:
      "Our most-loved box. Period essentials plus a sheet mask, cosy socks and treats — for the days you deserve a softer kind of care.",
    image: "/images/products/premium-box-open.webp",
    gallery: ["/images/products/premium-box-open.webp", `${ITEMS}/mask.webp`, `${ITEMS}/socks.webp`, `${ITEMS}/cookies.webp`],
    highlight: "Most loved",
    contents: [
      { item: "pads", qty: "10 pads" },
      { item: "tea", qty: "4 sachets" },
      { item: "chocolate", qty: "2 bars" },
      { item: "mask", qty: "1 mask" },
      { item: "socks", qty: "1 pair" },
      { item: "scrunchies", qty: "2 pieces" },
      { item: "cookies", qty: "2 cookies" },
      { item: "stickers", qty: "1 sheet" },
      { item: "giftCard", qty: "1 card" },
    ],
  },
  {
    slug: "luxury-box",
    tier: "luxury",
    name: "Luxury Box",
    price: 999,
    tagline: "The full ritual. Nothing left out.",
    description:
      "The complete self-care ritual — candlelight, a sheet mask, a plushie to hug and every comfort we could fit. The gift that says ‘I see you’.",
    image: "/images/products/luxury-box-open.webp",
    gallery: ["/images/products/luxury-box-open.webp", `${ITEMS}/candle.webp`, `${ITEMS}/plushie.webp`, `${ITEMS}/mask.webp`],
    highlight: "The perfect gift",
    contents: [
      { item: "pads", qty: "15 pads" },
      { item: "tea", qty: "6 sachets" },
      { item: "chocolate", qty: "3 bars" },
      { item: "mask", qty: "2 masks" },
      { item: "candle", qty: "1 candle" },
      { item: "plushie", qty: "1 plushie" },
      { item: "wax", qty: "1 roll-on" },
      { item: "socks", qty: "1 pair" },
      { item: "scrunchies", qty: "3 pieces" },
      { item: "cookies", qty: "4 cookies" },
      { item: "stickers", qty: "1 sheet" },
      { item: "giftCard", qty: "1 card" },
    ],
  },
];

export const getBox = (slug: string) => boxes.find((b) => b.slug === slug);

export const formatINR = (n: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(n);
