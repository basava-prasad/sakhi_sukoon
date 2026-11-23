import type { Tables, TablesInsert } from "./database";

export type Enquiry = Tables<"enquiries">;
export type EnquiryInput = Pick<
  TablesInsert<"enquiries">,
  "name" | "email" | "phone" | "subject" | "message"
>;
