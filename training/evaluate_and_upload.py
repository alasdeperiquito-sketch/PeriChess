#!/usr/bin/env python3
"""Evaluate Lichess CC0 games with Stockfish and upload teacher labels to Supabase.

Each main-line move gets a position record containing the teacher's best move,
the move actually played, the Stockfish score before the move, the resulting
score from the mover's point of view, centipawn loss, and a coarse label.

The script streams the public CC0 dataset; it does not download the full archive.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import chess
import chess.engine
import chess.pgn
import requests
from datasets import load_dataset

DEFAULT_SUPABASE_URL = "https://jpojxlmbetbkygryvnsg.supabase.co"
SOURCE = "lichess-cc0-stockfish-teacher"


def score_cp(info: dict[str, Any], turn: chess.Color) -> int:
    score = info["score"].pov(turn).score(mate_score=30000)
    if score is None:
        return 0
    return max(-30000, min(30000, int(score)))


def classify(loss: int) -> str:
    if loss <= 20:
        return "best_or_good"
    if loss <= 50:
        return "inaccuracy"
    if loss <= 100:
        return "mistake"
    return "blunder"


def make_game(row: dict[str, Any]) -> tuple[chess.pgn.Game, str] | None:
    result = str(row.get("Result") or "")
    if result not in {"1-0", "0-1", "1/2-1/2"}:
        return None
    movetext = str(row.get("movetext") or "").strip()
    if not movetext:
        return None
    import io
    game = chess.pgn.read_game(io.StringIO(movetext))
    if game is None or game.errors:
        return None
    moves = list(game.mainline_moves())
    if not moves or len(moves) > 512:
        return None
    headers = {
        "Event": row.get("Event") or "Lichess CC0 standard game",
        "Site": row.get("Site") or "https://lichess.org",
        "White": row.get("White") or "Unknown",
        "Black": row.get("Black") or "Unknown",
        "Result": result,
        "Date": row.get("UTCDate") or "????.??.??",
        "TimeControl": row.get("TimeControl") or "-",
        "ECO": row.get("ECO") or "-",
        "Opening": row.get("Opening") or "Unknown",
    }
    for key, value in headers.items():
        game.headers[key] = str(value)
    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    return game, game.accept(exporter)


def analyze_game(
    game: chess.pgn.Game,
    teacher: chess.engine.SimpleEngine,
    depth: int,
    game_id: str,
) -> list[dict[str, Any]]:
    board = game.board()
    records: list[dict[str, Any]] = []
    pending: dict[str, Any] | None = None

    for ply, move in enumerate(game.mainline_moves()):
        info = teacher.analyse(board, chess.engine.Limit(depth=depth))
        best_score = score_cp(info, board.turn)
        pv = info.get("pv") or []
        best_move = pv[0].uci() if pv else None

        # The current evaluation is from the opponent's point of view, so
        # invert it to score the previous mover's decision.
        if pending is not None:
            played_score = -best_score
            loss = max(0, pending["teacher_score_cp"] - played_score)
            pending["played_score_cp"] = played_score
            pending["centipawn_loss"] = loss
            pending["classification"] = classify(loss)
            records.append(pending)

        pending = {
            "game_id": game_id,
            "fen": board.fen(),
            "ply": ply,
            "side_to_move": "white" if board.turn == chess.WHITE else "black",
            "teacher_score_cp": best_score,
            "teacher_best_move": best_move,
            "played_move": move.uci(),
            "depth": depth,
        }
        if move not in board.legal_moves:
            raise ValueError(f"Illegal move at ply {ply}: {move.uci()}")
        board.push(move)

    # Evaluate the final position to label the last played move.
    if pending is not None:
        final_info = teacher.analyse(board, chess.engine.Limit(depth=depth))
        played_score = -score_cp(final_info, board.turn)
        loss = max(0, pending["teacher_score_cp"] - played_score)
        pending["played_score_cp"] = played_score
        pending["centipawn_loss"] = loss
        pending["classification"] = classify(loss)
        records.append(pending)

    return records



def canonical_game_hash(game: chess.pgn.Game) -> str:
    """Hash the actual standard-chess game, independent of PGN headers/comments."""
    board = game.board()
    identity = [board.fen()]
    for move in game.mainline_moves():
        if move not in board.legal_moves:
            raise ValueError(f"Illegal move in PGN while hashing: {move.uci()}")
        identity.append(move.uci())
        board.push(move)
    return hashlib.sha256(" ".join(identity).encode("utf-8")).hexdigest()


def canonical_hash_from_pgn(pgn_text: str) -> str | None:
    """Read a stored PGN and return its canonical game hash."""
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if game is None or game.errors or not any(game.mainline_moves()):
        return None
    try:
        return canonical_game_hash(game)
    except ValueError:
        return None


def fetch_existing_hashes(
    session: requests.Session,
    url: str,
    secret: str,
    page_size: int = 500,
) -> tuple[set[str], int, int]:
    """Load canonical identities from stored PGNs using deterministic pagination."""
    endpoint = url.rstrip("/") + "/rest/v1/engine_games"
    base_headers = {
        "apikey": secret,
        "Accept": "application/json",
        "Range-Unit": "items",
    }
    hashes: set[str] = set()
    rows_seen = invalid_pgns = 0
    offset = 0
    while True:
        headers = {**base_headers, "Range": f"{offset}-{offset + page_size - 1}"}
        response = session.get(
            endpoint,
            params={"select": "id,pgn", "order": "id.asc"},
            headers=headers,
            timeout=60,
        )
        if response.status_code in (401, 403):
            raise RuntimeError(
                "Supabase rejected SUPABASE_SECRET_KEY while reading existing game hashes."
            )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            raise RuntimeError("Unexpected Supabase response while reading existing games.")
        rows_seen += len(payload)
        for item in payload:
            if not isinstance(item, dict):
                invalid_pgns += 1
                continue
            stored_pgn = item.get("pgn")
            canonical = (
                canonical_hash_from_pgn(stored_pgn)
                if isinstance(stored_pgn, str) and stored_pgn
                else None
            )
            if canonical:
                hashes.add(canonical)
            else:
                invalid_pgns += 1
        if len(payload) < page_size:
            break
        offset += page_size
    return hashes, rows_seen, invalid_pgns

def post_batch(
    session: requests.Session,
    url: str,
    secret: str,
    rows: list[dict[str, Any]],
) -> int:
    endpoint = url.rstrip("/") + "/rest/v1/engine_games?on_conflict=pgn_sha256"
    headers = {
        "apikey": secret,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Prefer": "resolution=ignore-duplicates,return=representation",
    }
    for attempt in range(4):
        try:
            response = session.post(endpoint, headers=headers, json=rows, timeout=120)
            if response.status_code in (401, 403):
                raise RuntimeError(
                    "Supabase rejected SUPABASE_SECRET_KEY. Add the project's server-side secret key "
                    "as a GitHub Actions repository secret; do not put it in source code."
                )
            if response.status_code >= 500 and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            response.raise_for_status()
            payload = response.json() if response.content else None
            if not isinstance(payload, list):
                raise RuntimeError("Supabase did not return inserted rows; cannot verify upload count.")
            return len(payload)
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-games", type=int, default=100)
    parser.add_argument("--depth", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=5)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--hash-mb", type=int, default=256)
    parser.add_argument("--report", type=Path, default=Path("teacher-report.json"))
    args = parser.parse_args()
    if not 1 <= args.max_games <= 10000:
        parser.error("--max-games must be between 1 and 10000")
    if not 6 <= args.depth <= 20 or not 1 <= args.batch_size <= 20:
        parser.error("depth must be 6-20 and batch-size 1-20")

    secret = os.getenv("SUPABASE_SECRET_KEY", "").strip()
    url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL).strip()
    if not secret:
        print("Missing SUPABASE_SECRET_KEY GitHub Actions secret.", file=sys.stderr)
        return 2

    engine_path = shutil.which("stockfish") or "/usr/games/stockfish"
    if not Path(engine_path).is_file():
        print("Stockfish binary not found on runner.", file=sys.stderr)
        return 2

    accepted = skipped = duplicates = inserted = positions_total = 0
    batches: list[dict[str, Any]] = []
    report: dict[str, Any] = {
        "source": SOURCE,
        "max_games": args.max_games,
        "depth": args.depth,
        "stockfish_binary": engine_path,
        "games_evaluated": 0,
        "games_skipped": 0,
        "duplicates_skipped": 0,
        "existing_games_before_run": 0,
        "rows_inserted": 0,
        "positions_evaluated": 0,
        "labels": {"best_or_good": 0, "inaccuracy": 0, "mistake": 0, "blunder": 0},
    }

    session = requests.Session()
    existing_hashes, existing_rows, invalid_stored_pgns = fetch_existing_hashes(session, url, secret)
    report["existing_games_before_run"] = existing_rows
    report["existing_game_identities_loaded"] = len(existing_hashes)
    report["invalid_stored_pgns"] = invalid_stored_pgns
    print(
        f"Loaded {len(existing_hashes)} canonical identities from {existing_rows} stored games; "
        f"{invalid_stored_pgns} stored PGNs could not be parsed."
    )
    print(f"Starting Stockfish teacher: depth={args.depth}, threads={args.threads}, target={args.max_games} new games")
    with chess.engine.SimpleEngine.popen_uci(engine_path, timeout=120) as teacher:
        options = teacher.options
        config: dict[str, Any] = {}
        if "Threads" in options:
            config["Threads"] = args.threads
        if "Hash" in options:
            config["Hash"] = args.hash_mb
        if config:
            teacher.configure(config)
        version = str(teacher.id.get("name", "Stockfish unknown"))
        report["stockfish_version"] = version

        hf_token = os.getenv("HF_TOKEN", "").strip() or None
        if hf_token:
            print("Hugging Face authentication enabled.")
        else:
            print("HF_TOKEN not set; using public unauthenticated dataset access.")
        dataset = load_dataset(
            "Lichess/standard-chess-games",
            split="train",
            streaming=True,
            token=hf_token,
        )
        for row in dataset:
            built = make_game(row)
            if built is None:
                skipped += 1
                continue
            game, pgn = built
            digest = canonical_game_hash(game)
            if digest in existing_hashes:
                duplicates += 1
                continue
            game_id = digest[:20]
            try:
                positions = analyze_game(game, teacher, args.depth, game_id)
            except (ValueError, chess.engine.EngineError) as exc:
                print(f"Skipping invalid/failed game: {exc}", file=sys.stderr)
                skipped += 1
                continue
            if not positions:
                skipped += 1
                continue

            for item in positions:
                report["labels"][item["classification"]] += 1
            positions_total += len(positions)
            batches.append({
                "engine_name": "Lichess CC0 dataset",
                "engine_version": f"{version} depth {args.depth}",
                "opponent": "Stockfish teacher",
                "result": game.headers.get("Result", "*"),
                "pgn": pgn,
                "source": SOURCE,
                "plies": len(positions),
                "positions": positions,
                "pgn_sha256": digest,
            })
            accepted += 1
            existing_hashes.add(digest)

            if len(batches) >= args.batch_size:
                inserted += post_batch(session, url, secret, batches)
                batches.clear()
            if accepted % 25 == 0:
                print(f"Progress: new_games={accepted}/{args.max_games}, duplicates={duplicates}, invalid_skipped={skipped}, positions={positions_total}, inserted={inserted}")
            if accepted >= args.max_games:
                break

        if batches:
            inserted += post_batch(session, url, secret, batches)

    report.update({
        "games_evaluated": accepted,
        "games_skipped": skipped,
        "duplicates_skipped": duplicates,
        "rows_inserted": inserted,
        "positions_evaluated": positions_total,
    })
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
