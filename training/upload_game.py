#!/usr/bin/env python3
"""Upload one completed PGN game to the PeriChess Learning API."""
from __future__ import annotations
import argparse
import getpass
import io
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
import chess.pgn

DEFAULT_API = "https://perichess-learning-api.onrender.com"
VALID_RESULTS = {"1-0", "0-1", "1/2-1/2"}

def main() -> int:
    parser = argparse.ArgumentParser(description="Upload one completed PeriChess game as PGN.")
    parser.add_argument("pgn", type=Path, help="Single PGN file exported by Chessis or another chess GUI")
    parser.add_argument("--api", default=os.getenv("PERICHESS_LEARNING_API", DEFAULT_API))
    parser.add_argument("--engine-name", default="PeriChess")
    parser.add_argument("--engine-version", default="0.4.0")
    parser.add_argument("--opponent", default="unknown")
    parser.add_argument("--source", default="chessis-pgn")
    args = parser.parse_args()
    if not args.pgn.is_file():
        parser.error(f"PGN file not found: {args.pgn}")
    pgn_text = args.pgn.read_text(encoding="utf-8-sig")
    if not pgn_text.strip():
        parser.error("The PGN file is empty.")
    stream = io.StringIO(pgn_text)
    game = chess.pgn.read_game(stream)
    if game is None or game.errors:
        parser.error("The PGN is invalid or could not be parsed.")
    if chess.pgn.read_game(stream) is not None:
        parser.error("Provide one game per PGN file.")
    result = game.headers.get("Result", "*")
    if result not in VALID_RESULTS:
        parser.error("The PGN must contain a completed result: 1-0, 0-1, or 1/2-1/2.")
    token = os.getenv("PERICHESS_INGEST_TOKEN") or getpass.getpass("PeriChess INGEST_API_TOKEN: ")
    if not token.strip():
        print("An ingest token is required.", file=sys.stderr)
        return 2
    payload = {
        "engine_name": args.engine_name,
        "engine_version": args.engine_version,
        "opponent": args.opponent,
        "result": result,
        "pgn": pgn_text,
        "source": args.source,
    }
    request = urllib.request.Request(
        args.api.rstrip("/") + "/v1/games",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            saved = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        if exc.code == 401:
            print("HTTP 401: this token does not match Render's INGEST_API_TOKEN.", file=sys.stderr)
        else:
            print(f"Learning API returned HTTP {exc.code}: {detail}", file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"Could not reach the Learning API: {exc.reason}", file=sys.stderr)
        return 1
    print("Game uploaded successfully.")
    print(f"Engine: {args.engine_name} {args.engine_version}")
    print(f"Result: {result}")
    print(f"Positions stored: {saved.get('positions_saved', 'unknown')}")
    print(f"Supabase game ID: {saved.get('game_id', 'unknown')}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
