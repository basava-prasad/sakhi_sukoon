import type { Tables } from "./database";

export type Product = Tables<"products">;

/** Fields the storefront list views need. */
export type ProductSummary = Pick<
  Product,
  "id" | "name" | "slug" | "description" | "price" | "image_url" | "features"
>;
