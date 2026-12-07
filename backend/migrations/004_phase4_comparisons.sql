-- Optional audit trail for explicit rescans. This is additive and does not remove history.
create table if not exists public.scan_comparisons (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  scan_id uuid not null references public.scans(id) on delete cascade,
  previous_scan_id uuid references public.scans(id) on delete set null,
  previously_recorded_detected jsonb not null default '[]'::jsonb,
  newly_detected jsonb not null default '[]'::jsonb,
  not_detected_in_latest_scan jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now()
);
alter table public.scan_comparisons enable row level security;
create policy "comparisons owner access" on public.scan_comparisons for all using (auth.uid() = owner_id) with check (auth.uid() = owner_id);
