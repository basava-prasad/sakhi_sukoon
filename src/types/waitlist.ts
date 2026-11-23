import type { Tables, TablesInsert } from "./database";

export type WaitlistEntry = Tables<"waitlist">;
export type WaitlistInput = Pick<
  TablesInsert<"waitlist">,
  "name" | "email" | "phone" | "city" | "pincode" | "preferred_products" | "preferred_budget"
>;

export type CityInterest = Tables<"city_interest">;
export type CityInterestInput = Pick<
  TablesInsert<"city_interest">,
  "name" | "email" | "phone" | "city" | "pincode"
>;
