create extension if not exists pgcrypto;
create table if not exists public.retailers(
 id uuid primary key default gen_random_uuid(),name text not null unique,country text not null default 'Australia',website_url text,created_at timestamptz not null default now());
create table if not exists public.ram_products(
 id uuid primary key default gen_random_uuid(),brand text not null,model text not null,generation text not null check(generation in('DDR3','DDR4','DDR5')),capacity_gb integer not null check(capacity_gb>0),sticks integer,speed_mhz integer,cas_latency integer,xmp boolean not null default false,expo boolean not null default false,created_at timestamptz not null default now());
create table if not exists public.price_snapshots(
 id bigint generated always as identity primary key,product_id uuid not null references public.ram_products(id) on delete cascade,retailer_id uuid not null references public.retailers(id) on delete cascade,condition text not null check(condition in('New','Used')),price_aud numeric(10,2) not null check(price_aud>=0),shipping_aud numeric(10,2) not null default 0,availability text,url text,checked_at timestamptz not null default now());
create index if not exists price_snapshots_product_checked on public.price_snapshots(product_id,checked_at desc);
create or replace view public.current_ram_prices with (security_invoker=true) as
select distinct on(ps.product_id,ps.retailer_id,ps.condition) ps.id snapshot_id,p.id product_id,p.brand,p.model,p.generation,p.capacity_gb,p.sticks,p.speed_mhz,p.cas_latency,p.xmp,p.expo,r.name retailer,ps.condition,ps.price_aud,ps.shipping_aud,ps.availability,ps.url,ps.checked_at
from public.price_snapshots ps join public.ram_products p on p.id=ps.product_id join public.retailers r on r.id=ps.retailer_id
order by ps.product_id,ps.retailer_id,ps.condition,ps.checked_at desc;
alter table public.retailers enable row level security;alter table public.ram_products enable row level security;alter table public.price_snapshots enable row level security;
drop policy if exists "public read retailers" on public.retailers;
create policy "public read retailers" on public.retailers for select using(true);
drop policy if exists "public read products" on public.ram_products;
create policy "public read products" on public.ram_products for select using(true);
drop policy if exists "public read prices" on public.price_snapshots;
create policy "public read prices" on public.price_snapshots for select using(true);
-- No public insert/update/delete policies: browser is read-only.


-- Explicit Data API grants.
-- RLS controls row access for public clients; grants control table-level access.
grant usage on schema public to anon, authenticated, service_role;
grant select on public.retailers, public.ram_products, public.price_snapshots, public.current_ram_prices to anon, authenticated;
grant select, insert, update, delete on public.retailers, public.ram_products, public.price_snapshots to service_role;
grant usage, select on all sequences in schema public to service_role;
