#!/usr/bin/env python3
"""Watch a folder for completed PGN exports and upload each game once."""
from __future__ import annotations

import argparse
import getpass
import hashlib
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import chess.pgn

API_DEFAULT = "https://perichess-learning-api.onrender.com"
RESULTS = {"1-0", "0-1", "1/2-1/2"}


def load_state(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        raise RuntimeError(f"Upload history file is unreadable: {path}")


def upload(path: Path, token: str, api: str, version: str, opponent: str) -> str:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8-sig")
    stream = io.StringIO(text)
    game = chess.pgn.read_game(stream)
    if game is None or game.errors or chess.pgn.read_game(stream) is not None:
        raise ValueError("not a valid single-game PGN")
    result = game.headers.get("Result", "*")
    if result not in RESULTS:
        raise ValueError("PGN does not have a completed result")
    payload = {
        "engine_name": "PeriChess",
        "engine_version": version,
        "opponent": opponent,
        "result": result,
        "pgn": text,
        "source": "chessis-folder-watch",
    }
    request = urllib.request.Request(
        api.rstrip("/") + "/v1/games",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        saved = json.loads(response.read().decode("utf-8"))
    print(f"UPLOADED {path.name}: {result}; positions={saved.get('positions_saved', '?')}; id={saved.get('game_id', '?')}")
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(description="Automatically upload new PGN exports from a folder.")
    parser.add_argument("folder", type=Path, help="Folder where completed PGN exports are saved")
    parser.add_argument("--api", default=os.getenv("PERICHESS_LEARNING_API", API_DEFAULT))
    parser.add_argument("--version", default="0.4.0")
    parser.add_argument("--opponent", default="Chessis")
    parser.add_argument("--interval", type=int, default=10, help="Folder scan interval in seconds")
    parser.add_argument("--once", action="store_true", help="Scan once and exit")
    args = parser.parse_args()
    if args.interval < 2:
        parser.error("--interval must be at least 2 seconds")
    if not args.folder.exists() or not args.folder.is_dir():
        parser.error("The watch folder must already exist")

    token = os.getenv("PERICHESS_INGEST_TOKEN") or getpass.getpass("Render INGEST_API_TOKEN: ")
    if not token.strip():
        parser.error("An ingest token is required")

    state_path = args.folder / ".perichess_uploaded.json"
    uploaded = load_state(state_path)
    seen_sizes: dict[str, tuple[int, int]] = {}
    print(f"Watching {args.folder.resolve()} for completed PGN files. Press Ctrl+C to stop.")
    while True:
        for path in sorted(args.folder.glob("*.pgn")):
            try:
                stat = path.stat()
                signature = (stat.st_size, stat.st_mtime_ns)
                key = str(path.resolve())
                if seen_sizes.get(key) != signature:
                    seen_sizes[key] = signature
                    continue
                raw = path.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                if digest in uploaded:
                    continue
                try:
                    uploaded[digest] = upload(path, token, args.api, args.version, args.opponent)
                    state_path.write_text(json.dumps(uploaded, indent=2), encoding="utf-8")
                except ValueError as exc:
                    print(f"SKIPPED {path.name}: {exc}")
                except urllib.error.HTTPError as exc:
                    detail = exc.read().decode("utf-8", errors="replace")
                    print(f"UPLOAD ERROR {path.name}: HTTP {exc.code}: {detail}")
                except urllib.error.URLError as exc:
                    print(f"UPLOAD ERROR {path.name}: {exc.reason}")
            except OSError as exc:
                print(f"FILE ERROR {path.name}: {exc}")
        if args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nWatcher stopped.")
