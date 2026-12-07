-- Phase 2 schema for Supabase PostgreSQL.
-- Run in Supabase SQL Editor or with the Supabase CLI.

create extension if not exists pgcrypto;
create extension if not exists vector;

create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.locations (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  parent_id uuid references public.locations(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 120),
  location_type text not null default 'room',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.scans (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  location_id uuid not null references public.locations(id) on delete restrict,
  image_path text not null,
  captured_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create table if not exists public.objects (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  name text not null check (char_length(name) between 1 and 160),
  description text,
  color text,
  visual_characteristics text,
  -- Reserved for Phase 3 semantic search; no embeddings are written in Phase 2.
  embedding vector(1536),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.object_sightings (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  object_id uuid not null references public.objects(id) on delete cascade,
  scan_id uuid not null references public.scans(id) on delete cascade,
  location_id uuid not null references public.locations(id) on delete restrict,
  observed_description text,
  confidence numeric check (confidence is null or confidence between 0 and 1),
  bounding_box jsonb,
  observed_at timestamptz not null default now(),
  created_at timestamptz not null default now()
);

create index if not exists locations_owner_parent_idx on public.locations(owner_id, parent_id);
create index if not exists scans_owner_created_idx on public.scans(owner_id, created_at desc);
create index if not exists objects_owner_updated_idx on public.objects(owner_id, updated_at desc);
create index if not exists sightings_owner_object_idx on public.object_sightings(owner_id, object_id, observed_at desc);
create index if not exists sightings_scan_idx on public.object_sightings(scan_id);

alter table public.profiles enable row level security;
alter table public.locations enable row level security;
alter table public.scans enable row level security;
alter table public.objects enable row level security;
alter table public.object_sightings enable row level security;

create policy "profiles owner access" on public.profiles for all using (auth.uid() = id) with check (auth.uid() = id);
create policy "locations owner access" on public.locations for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);
create policy "scans owner access" on public.scans for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);
create policy "objects owner access" on public.objects for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);
create policy "sightings owner access" on public.object_sightings for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);

insert into storage.buckets (id, name, public) values ('space-scans', 'space-scans', false) on conflict (id) do nothing;
create policy "scan images owner read" on storage.objects for select using (bucket_id = 'space-scans' and (storage.foldername(name))[1] = auth.uid()::text);
create policy "scan images owner insert" on storage.objects for insert with check (bucket_id = 'space-scans' and (storage.foldername(name))[1] = auth.uid()::text);
create policy "scan images owner delete" on storage.objects for delete using (bucket_id = 'space-scans' and (storage.foldername(name))[1] = auth.uid()::text);

