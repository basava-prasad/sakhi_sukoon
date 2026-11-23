-- Unique/check constraints and indexes, mirroring the LIVE database exactly
-- (verified against pg_constraint / pg_indexes exports). Names match live names,
-- and every statement is guarded, so re-running on production is a no-op and
-- never creates duplicates.

-- helper: add a constraint only if a constraint with that name doesn't exist on that table
create or replace function pg_temp.add_constraint(tbl regclass, cname text, ddl text)
returns void language plpgsql as $$
begin
  if not exists (select 1 from pg_constraint where conrelid = tbl and conname = cname) then
    execute format('alter table %s add constraint %I %s', tbl, cname, ddl);
  end if;
end $$;

-- unique constraints
select pg_temp.add_constraint('public.products',             'products_slug_key',                          'unique (slug)');
select pg_temp.add_constraint('public.marketplace_listings', 'marketplace_listings_product_id_marketplace_key', 'unique (product_id, marketplace)');
select pg_temp.add_constraint('public.admin_users',          'admin_users_email_key',                      'unique (email)');

-- check constraints
select pg_temp.add_constraint('public.marketplace_listings', 'marketplace_listings_marketplace_check',
  $c$check (marketplace = any (array['zepto'::text, 'blinkit'::text, 'instamart'::text]))$c$);
select pg_temp.add_constraint('public.outbound_clicks',      'outbound_clicks_marketplace_check',
  $c$check (marketplace = any (array['zepto'::text, 'blinkit'::text, 'instamart'::text]))$c$);
select pg_temp.add_constraint('public.enquiries',            'enquiries_status_check',
  $c$check (status = any (array['new'::text, 'in_progress'::text, 'resolved'::text]))$c$);
select pg_temp.add_constraint('public.reviews',              'reviews_rating_check',
  'check (rating >= 1 and rating <= 5)');

-- indexes (live names). idx_products_slug is redundant with products_slug_key
-- but exists live, so it is mirrored here.
create index if not exists idx_city_interest_pincode  on public.city_interest (pincode);
create index if not exists idx_enquiries_status       on public.enquiries (status);
create index if not exists idx_marketplace_product    on public.marketplace_listings (product_id);
create index if not exists idx_outbound_clicks_date   on public.outbound_clicks (clicked_at desc);
create index if not exists idx_outbound_clicks_product on public.outbound_clicks (product_id);
create index if not exists idx_products_slug          on public.products (slug);
create index if not exists idx_waitlist_created       on public.waitlist (created_at desc);
