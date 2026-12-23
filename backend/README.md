# PeriChess Learning API

A small, UI-free API for collecting completed PeriChess games and their position/move records.

## Endpoints

- `GET /healthz` — health and configuration status (never returns secrets).
- `POST /v1/games` — stores a validated PGN and the FEN/move sequence in Supabase.

The ingest endpoint requires `Authorization: Bearer <INGEST_API_TOKEN>`. The Supabase service-role key is server-only and must never be embedded in the chess engine or committed to Git.

## Render

Deploy this directory as a Python web service:

- Root directory: `backend`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Health check: `/healthz`

Set these environment variables in Render after creating the Supabase project:

- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY` (server-side secret; never share or commit it)
- `INGEST_API_TOKEN` (a separate long random token for engine-to-API authentication)

## Supabase

Run `schema.sql` in the Supabase SQL Editor. The table has RLS enabled and grants no access to anon/authenticated clients. Only the server uses the service-role key.

The API stores completed games; it does not change NNUE weights during a live game. Training and model promotion remain separate offline jobs with validation.
