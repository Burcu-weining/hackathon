-- Phase 3: richer object metadata, embedding lifecycle, and hybrid search.
-- The existing 001 migration used vector(1536) as a placeholder. This migration
-- changes it to the configured Gemini Embedding 001 default of 3072 dimensions.

alter table public.objects add column if not exists category text;
alter table public.objects add column if not exists materials jsonb not null default '[]'::jsonb;
alter table public.objects add column if not exists possible_uses jsonb not null default '[]'::jsonb;
alter table public.objects add column if not exists aliases jsonb not null default '[]'::jsonb;
alter table public.objects add column if not exists embedding_status text not null default 'pending';
alter table public.objects add column if not exists embedding_error text;

alter table public.object_sightings add column if not exists nearby_objects jsonb not null default '[]'::jsonb;
alter table public.object_sightings add column if not exists relative_position text;

alter table public.objects drop column if exists embedding;
alter table public.objects add column embedding vector(3072);
create index if not exists objects_embedding_hnsw_idx on public.objects using hnsw (embedding vector_cosine_ops);

create or replace function public.match_objects(
  query_embedding vector(3072),
  match_threshold float,
  match_count int,
  requesting_user uuid
)
returns table (object_id uuid, similarity float)
language sql stable security invoker set search_path = public
as $$
  select o.id, 1 - (o.embedding <=> query_embedding) as similarity
  from public.objects o
  where o.owner_id = requesting_user
    and o.embedding is not null
    and 1 - (o.embedding <=> query_embedding) >= match_threshold
  order by o.embedding <=> query_embedding
  limit match_count;
$$;

