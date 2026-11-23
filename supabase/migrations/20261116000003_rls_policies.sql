-- Enables RLS on all 8 tables and creates the 8 policies that already exist in the
-- live project (from the pg_policies export). Each policy is created only if it
-- is not already present, so re-running never duplicates anything.
-- admin_users intentionally has NO policies: with RLS on, anon/authenticated
-- clients cannot read or write it. Access it only via a server-side secret key.

alter table public.admin_users enable row level security;
alter table public.products enable row level security;
alter table public.marketplace_listings enable row level security;
alter table public.outbound_clicks enable row level security;
alter table public.waitlist enable row level security;
alter table public.city_interest enable row level security;
alter table public.enquiries enable row level security;
alter table public.reviews enable row level security;

do $$
begin
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='city_interest' and policyname='Public can register city interest') then
    create policy "Public can register city interest" on public.city_interest
      for insert to anon, authenticated
      with check (true);
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='enquiries' and policyname='Public can submit enquiries') then
    create policy "Public can submit enquiries" on public.enquiries
      for insert to anon, authenticated
      with check (true);
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='marketplace_listings' and policyname='Public can view available listings') then
    create policy "Public can view available listings" on public.marketplace_listings
      for select to anon, authenticated
      using (is_available = true and exists (select 1 from public.products where products.id = marketplace_listings.product_id and products.is_active = true));
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='outbound_clicks' and policyname='Public can record marketplace clicks') then
    create policy "Public can record marketplace clicks" on public.outbound_clicks
      for insert to anon, authenticated
      with check (marketplace = any (array['zepto'::text, 'blinkit'::text, 'instamart'::text]));
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='products' and policyname='Public can view active products') then
    create policy "Public can view active products" on public.products
      for select to anon, authenticated
      using (is_active = true);
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='reviews' and policyname='Public can submit reviews') then
    create policy "Public can submit reviews" on public.reviews
      for insert to anon, authenticated
      with check (rating >= 1 and rating <= 5);
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='reviews' and policyname='Public can view approved reviews') then
    create policy "Public can view approved reviews" on public.reviews
      for select to anon, authenticated
      using (is_approved = true);
  end if;
  if not exists (select 1 from pg_policies where schemaname='public' and tablename='waitlist' and policyname='Public can register for waitlist') then
    create policy "Public can register for waitlist" on public.waitlist
      for insert to anon, authenticated
      with check (true);
  end if;
end $$;
