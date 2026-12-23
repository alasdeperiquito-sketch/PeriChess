-- PeriChess learning data. Run this in the Supabase SQL Editor.
create table if not exists public.engine_games (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    engine_name text not null,
    engine_version text not null,
    opponent text not null default 'unknown',
    result text not null check (result in ('1-0', '0-1', '1/2-1/2', '*')),
    pgn text not null,
    source text not null default 'uci',
    plies integer not null default 0 check (plies >= 0 and plies <= 512),
    positions jsonb not null default '[]'::jsonb
);

create index if not exists engine_games_created_at_idx
    on public.engine_games (created_at desc);
create index if not exists engine_games_version_idx
    on public.engine_games (engine_version);

alter table public.engine_games enable row level security;
revoke all on table public.engine_games from anon, authenticated;
grant all on table public.engine_games to service_role;
