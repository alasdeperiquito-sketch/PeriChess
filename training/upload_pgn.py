#!/usr/bin/env python3
"""Upload completed PeriChess PGN games to the PeriChess Learning API.

Install: python -m pip install python-chess
Usage:   python training/upload_pgn.py game.pgn --engine-version 0.3.0
Token:   set PERICHESS_INGEST_TOKEN, or enter it when prompted.
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from io import StringIO

import chess
import chess.pgn

DEFAULT_API = "https://perichess-learning-api.onrender.com"


def infer_opponent(headers: chess.pgn.Headers, engine_name: str) -> str:
    white = headers.get("White", "White")
    black = headers.get("Black", "Black")
    if engine_name.lower() in white.lower() or "perichess" in white.lower():
        return black
    if engine_name.lower() in black.lower() or "perichess" in black.lower():
        return white
    return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload completed PGN games to PeriChess Learning API.")
    parser.add_argument("pgn_file", type=Path, help="PGN file exported by your chess GUI")
    parser.add_argument("--engine-name", default="PeriChess")
    parser.add_argument("--engine-version", required=True, help="Version of the PeriChess engine used")
    parser.add_argument("--opponent", help="Override the opponent name (otherwise inferred from PGN headers)")
    parser.add_argument("--api", default=os.getenv("PERICHESS_LEARNING_API", DEFAULT_API))
    args = parser.parse_args()

    if not args.pgn_file.is_file():
        print(f"PGN file not found: {args.pgn_file}", file=sys.stderr)
        return 2

    token = os.getenv("PERICHESS_INGEST_TOKEN") or getpass.getpass("INGEST_API_TOKEN: ")
    if not token.strip():
        print("An ingest token is required.", file=sys.stderr)
        return 2

    raw = args.pgn_file.read_text(encoding="utf-8-sig")
    stream = StringIO(raw)
    uploaded = 0
    failed = False

    while True:
        game = chess.pgn.read_game(stream)
        if game is None:
            break
        if game.errors:
            print(f"Skipping invalid PGN game: {game.errors}", file=sys.stderr)
            failed = True
            continue

        result = game.headers.get("Result", "*")
        if result not in ("1-0", "0-1", "1/2-1/2", "*"):
            print(f"Skipping game with unsupported result: {result}", file=sys.stderr)
            failed = True
            continue

        exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
        pgn_text = game.accept(exporter)
        opponent = args.opponent or infer_opponent(game.headers, args.engine_name)
        payload = {
            "engine_name": args.engine_name,
            "engine_version": args.engine_version,
            "opponent": opponent,
            "result": result,
            "source": "pgn-import",
            "pgn": pgn_text,
        }
        request = urllib.request.Request(
            args.api.rstrip("/") + "/v1/games",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                saved = json.loads(response.read().decode("utf-8"))
            print(f"Saved game {saved.get('game_id')} ({saved.get('positions_saved', 0)} positions)")
            uploaded += 1
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            print(f"Upload failed (HTTP {exc.code}): {detail}", file=sys.stderr)
            failed = True
        except urllib.error.URLError as exc:
            print(f"Could not reach learning API: {exc.reason}", file=sys.stderr)
            failed = True

    if uploaded == 0:
        print("No games were uploaded.", file=sys.stderr)
        return 1
    print(f"Upload complete: {uploaded} game(s).")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
