-- Phase 4: preserve user corrections, preferences, and recoverable lost-object sessions.
-- Additive only: existing photographs, objects, and sightings remain intact.

alter table public.objects add column if not exists owner_label text;
alter table public.objects add column if not exists personal_notes text;
alter table public.object_sightings add column if not exists confirmed_by_user boolean not null default false;
create index if not exists sightings_owner_location_idx on public.object_sightings(owner_id, location_id, observed_at desc);

create table if not exists public.user_preferences (
  owner_id uuid primary key references auth.users(id) on delete cascade,
  language text not null default 'en' check (language in ('en', 'zh-TW')),
  voice_language text not null default 'en-US' check (voice_language in ('en-US', 'zh-TW')),
  simplified_interface boolean not null default false,
  updated_at timestamptz not null default now()
);

create table if not exists public.lost_search_sessions (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  object_id uuid not null references public.objects(id) on delete cascade,
  status text not null default 'active' check (status in ('active', 'found', 'cancelled')),
  checked_location_ids jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
alter table public.user_preferences enable row level security;
alter table public.lost_search_sessions enable row level security;
create policy "preferences owner access" on public.user_preferences for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);
create policy "lost sessions owner access" on public.lost_search_sessions for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);
