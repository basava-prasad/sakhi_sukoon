-- Baseline schema for the 8 tables that already exist in the Supabase project.
-- Columns/defaults/nullability come from the information_schema export.
-- Everything is IF NOT EXISTS, so this is a no-op on the live database and
-- only creates tables on a fresh environment (local dev, staging).
-- Primary keys and foreign keys (with delete rules) were verified against the live
-- pg_constraint export. Unique/check constraints and indexes live in migration 2.

create table if not exists public.admin_users (
  id          uuid primary key references auth.users(id) on delete cascade,
  email       text not null,
  created_at  timestamptz default now()
);

create table if not exists public.products (
  id           uuid primary key default gen_random_uuid(),
  name         text not null,
  slug         text not null,
  description  text,
  price        numeric,
  image_url    text,
  features     jsonb default '[]'::jsonb,
  is_active    boolean default true,
  created_at   timestamptz default now(),
  updated_at   timestamptz default now()
);

create table if not exists public.marketplace_listings (
  id               uuid primary key default gen_random_uuid(),
  product_id       uuid not null references public.products(id) on delete cascade,
  marketplace      text not null,
  listing_url      text not null,
  displayed_price  numeric,
  is_available     boolean default true,
  created_at       timestamptz default now(),
  updated_at       timestamptz default now()
);

create table if not exists public.outbound_clicks (
  id           uuid primary key default gen_random_uuid(),
  product_id   uuid references public.products(id) on delete set null,
  marketplace  text not null,
  clicked_at   timestamptz default now()
);

create table if not exists public.waitlist (
  id                  uuid primary key default gen_random_uuid(),
  name                text not null,
  email               text,
  phone               text,
  city                text,
  pincode             text,
  preferred_products  text[],
  preferred_budget    numeric,
  created_at          timestamptz default now()
);

create table if not exists public.city_interest (
  id          uuid primary key default gen_random_uuid(),
  name        text,
  email       text,
  phone       text,
  city        text not null,
  pincode     text not null,
  created_at  timestamptz default now()
);

create table if not exists public.enquiries (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  email       text,
  phone       text,
  subject     text,
  message     text not null,
  status      text default 'new',
  created_at  timestamptz default now()
);

create table if not exists public.reviews (
  id             uuid primary key default gen_random_uuid(),
  customer_name  text not null,
  rating         integer,
  review_text    text not null,
  is_approved    boolean default false,
  created_at     timestamptz default now()
);
