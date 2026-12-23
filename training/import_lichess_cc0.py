#!/usr/bin/env python3
"""Import a bounded sample of Lichess CC0 standard games into PeriChess Labs."""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import urllib.error
import urllib.request

import chess
import chess.pgn
from datasets import load_dataset

API = os.getenv("PERICHESS_LEARNING_API", "https://perichess-learning-api.onrender.com").rstrip("/")
SOURCE = "lichess-cc0"


def build_pgn(row: dict) -> tuple[str, str] | None:
    result = str(row.get("Result") or "")
    if result not in {"1-0", "0-1", "1/2-1/2"}:
        return None
    movetext = str(row.get("movetext") or "").strip()
    if not movetext:
        return None
    try:
        game = chess.pgn.read_game(io.StringIO(movetext))
    except Exception:
        return None
    if game is None or game.errors:
        return None
    moves = list(game.mainline_moves())
    if not moves or len(moves) > 512:
        return None

    fields = {
        "Event": row.get("Event") or "Lichess rated standard game",
        "Site": row.get("Site") or "https://lichess.org",
        "White": row.get("White") or "Unknown",
        "Black": row.get("Black") or "Unknown",
        "Result": result,
        "Date": row.get("UTCDate") or "????.??.??",
        "TimeControl": row.get("TimeControl") or "-",
        "ECO": row.get("ECO") or "-",
        "Opening": row.get("Opening") or "Unknown",
        "Termination": row.get("Termination") or "Unknown",
    }
    for key in ("WhiteElo", "BlackElo"):
        value = row.get(key)
        if value is not None:
            fields[key] = str(value)
    for key, value in fields.items():
        game.headers[key] = str(value)
    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=True)
    return game.accept(exporter), result


def post_batch(batch: list[dict], token: str) -> dict:
    body = json.dumps({"games": batch}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        API + "/v1/games/batch",
        data=body,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code in (401, 403):
                raise RuntimeError("The GitHub secret does not match Render INGEST_API_TOKEN.") from exc
            if exc.code < 500 or attempt == 2:
                raise RuntimeError(f"Learning API HTTP {exc.code}: {detail[:500]}") from exc
        except urllib.error.URLError as exc:
            if attempt == 2:
                raise RuntimeError(f"Could not reach Learning API: {exc.reason}") from exc
        time.sleep(2 ** attempt)
    raise RuntimeError("Batch upload failed after retries.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-games", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=25)
    args = parser.parse_args()
    if not 1 <= args.max_games <= 10000:
        parser.error("--max-games must be between 1 and 10000")
    if not 1 <= args.batch_size <= 100:
        parser.error("--batch-size must be between 1 and 100")
    token = os.getenv("PERICHESS_INGEST_TOKEN", "").strip()
    if not token:
        print("Missing PERICHESS_INGEST_TOKEN GitHub Actions secret.", file=sys.stderr)
        return 2

    print(f"Streaming Lichess CC0 games; target={args.max_games}, batch={args.batch_size}")
    dataset = load_dataset("Lichess/standard-chess-games", split="train", streaming=True)
    batch: list[dict] = []
    accepted = inserted = duplicates = skipped = 0

    for row in dataset:
        built = build_pgn(row)
        if built is None:
            skipped += 1
            continue
        pgn, result = built
        batch.append({
            "engine_name": "Lichess CC0 dataset",
            "engine_version": "CC0",
            "opponent": "Lichess rated players",
            "result": result,
            "pgn": pgn,
            "source": SOURCE,
        })
        accepted += 1
        if len(batch) >= args.batch_size:
            stats = post_batch(batch, token)
            inserted += int(stats.get("inserted", 0))
            duplicates += int(stats.get("duplicates", 0))
            print(f"Progress accepted={accepted} inserted={inserted} duplicates={duplicates} skipped={skipped}")
            batch.clear()
        if accepted >= args.max_games:
            break

    if batch:
        stats = post_batch(batch, token)
        inserted += int(stats.get("inserted", 0))
        duplicates += int(stats.get("duplicates", 0))
    print(json.dumps({
        "source": SOURCE,
        "accepted": accepted,
        "inserted": inserted,
        "duplicates": duplicates,
        "skipped": skipped,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
