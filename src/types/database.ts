// Mirrors the live Supabase `public` schema (from the information_schema export).
// Regenerate with `supabase gen types typescript` once the CLI is set up.

export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[];

export type Database = {
  public: {
    Tables: {
      admin_users: {
        Row: {
          id: string;
          email: string;
          created_at: string | null;
        };
        Insert: {
          id: string;
          email: string;
          created_at?: string | null;
        };
        Update: {
          id?: string;
          email?: string;
          created_at?: string | null;
        };
        Relationships: [];
      };
      city_interest: {
        Row: {
          id: string;
          name: string | null;
          email: string | null;
          phone: string | null;
          city: string;
          pincode: string;
          created_at: string | null;
        };
        Insert: {
          id?: string;
          name?: string | null;
          email?: string | null;
          phone?: string | null;
          city: string;
          pincode: string;
          created_at?: string | null;
        };
        Update: {
          id?: string;
          name?: string | null;
          email?: string | null;
          phone?: string | null;
          city?: string;
          pincode?: string;
          created_at?: string | null;
        };
        Relationships: [];
      };
      enquiries: {
        Row: {
          id: string;
          name: string;
          email: string | null;
          phone: string | null;
          subject: string | null;
          message: string;
          status: string | null;
          created_at: string | null;
        };
        Insert: {
          id?: string;
          name: string;
          email?: string | null;
          phone?: string | null;
          subject?: string | null;
          message: string;
          status?: string | null;
          created_at?: string | null;
        };
        Update: {
          id?: string;
          name?: string;
          email?: string | null;
          phone?: string | null;
          subject?: string | null;
          message?: string;
          status?: string | null;
          created_at?: string | null;
        };
        Relationships: [];
      };
      marketplace_listings: {
        Row: {
          id: string;
          product_id: string;
          marketplace: string;
          listing_url: string;
          displayed_price: number | null;
          is_available: boolean | null;
          created_at: string | null;
          updated_at: string | null;
        };
        Insert: {
          id?: string;
          product_id: string;
          marketplace: string;
          listing_url: string;
          displayed_price?: number | null;
          is_available?: boolean | null;
          created_at?: string | null;
          updated_at?: string | null;
        };
        Update: {
          id?: string;
          product_id?: string;
          marketplace?: string;
          listing_url?: string;
          displayed_price?: number | null;
          is_available?: boolean | null;
          created_at?: string | null;
          updated_at?: string | null;
        };
        Relationships: [
          {
            foreignKeyName: "marketplace_listings_product_id_fkey";
            columns: ["product_id"];
            isOneToOne: false;
            referencedRelation: "products";
            referencedColumns: ["id"];
          },
        ];
      };
      outbound_clicks: {
        Row: {
          id: string;
          product_id: string | null;
          marketplace: string;
          clicked_at: string | null;
        };
        Insert: {
          id?: string;
          product_id?: string | null;
          marketplace: string;
          clicked_at?: string | null;
        };
        Update: {
          id?: string;
          product_id?: string | null;
          marketplace?: string;
          clicked_at?: string | null;
        };
        Relationships: [
          {
            foreignKeyName: "outbound_clicks_product_id_fkey";
            columns: ["product_id"];
            isOneToOne: false;
            referencedRelation: "products";
            referencedColumns: ["id"];
          },
        ];
      };
      products: {
        Row: {
          id: string;
          name: string;
          slug: string;
          description: string | null;
          price: number | null;
          image_url: string | null;
          features: Json | null;
          is_active: boolean | null;
          created_at: string | null;
          updated_at: string | null;
        };
        Insert: {
          id?: string;
          name: string;
          slug: string;
          description?: string | null;
          price?: number | null;
          image_url?: string | null;
          features?: Json | null;
          is_active?: boolean | null;
          created_at?: string | null;
          updated_at?: string | null;
        };
        Update: {
          id?: string;
          name?: string;
          slug?: string;
          description?: string | null;
          price?: number | null;
          image_url?: string | null;
          features?: Json | null;
          is_active?: boolean | null;
          created_at?: string | null;
          updated_at?: string | null;
        };
        Relationships: [];
      };
      reviews: {
        Row: {
          id: string;
          customer_name: string;
          rating: number | null;
          review_text: string;
          is_approved: boolean | null;
          created_at: string | null;
        };
        Insert: {
          id?: string;
          customer_name: string;
          rating?: number | null;
          review_text: string;
          is_approved?: boolean | null;
          created_at?: string | null;
        };
        Update: {
          id?: string;
          customer_name?: string;
          rating?: number | null;
          review_text?: string;
          is_approved?: boolean | null;
          created_at?: string | null;
        };
        Relationships: [];
      };
      waitlist: {
        Row: {
          id: string;
          name: string;
          email: string | null;
          phone: string | null;
          city: string | null;
          pincode: string | null;
          preferred_products: string[] | null;
          preferred_budget: number | null;
          created_at: string | null;
        };
        Insert: {
          id?: string;
          name: string;
          email?: string | null;
          phone?: string | null;
          city?: string | null;
          pincode?: string | null;
          preferred_products?: string[] | null;
          preferred_budget?: number | null;
          created_at?: string | null;
        };
        Update: {
          id?: string;
          name?: string;
          email?: string | null;
          phone?: string | null;
          city?: string | null;
          pincode?: string | null;
          preferred_products?: string[] | null;
          preferred_budget?: number | null;
          created_at?: string | null;
        };
        Relationships: [];
      };
    };
    Views: { [_ in never]: never };
    Functions: { [_ in never]: never };
    Enums: { [_ in never]: never };
    CompositeTypes: { [_ in never]: never };
  };
};

type PublicSchema = Database["public"];

export type Tables<T extends keyof PublicSchema["Tables"]> =
  PublicSchema["Tables"][T]["Row"];
export type TablesInsert<T extends keyof PublicSchema["Tables"]> =
  PublicSchema["Tables"][T]["Insert"];
export type TablesUpdate<T extends keyof PublicSchema["Tables"]> =
  PublicSchema["Tables"][T]["Update"];
