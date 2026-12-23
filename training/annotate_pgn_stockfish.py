#!/usr/bin/env python3
"""Annotate licensed PGN positions with local Stockfish teacher evaluations.

Example:
  python training/annotate_pgn_stockfish.py --pgn games.pgn --engine ./stockfish \
      --output training/data/teacher.jsonl --depth 12 --every-plies 2

Only process PGNs you are licensed to use. The tool does not download games or engines.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import chess
import chess.engine
import chess.pgn


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pgn", required=True, type=Path)
    parser.add_argument("--engine", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--depth", type=int, default=12)
    parser.add_argument("--every-plies", type=int, default=2)
    parser.add_argument("--max-positions", type=int, default=100000)
    parser.add_argument("--hash-mb", type=int, default=256)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    if args.depth < 1 or args.every_plies < 1 or args.max_positions < 1:
        parser.error("depth, every-plies and max-positions must be positive")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with args.pgn.open("r", encoding="utf-8", errors="replace") as source, \
         args.output.open("w", encoding="utf-8") as target, \
         chess.engine.SimpleEngine.popen_uci(str(args.engine), timeout=60) as teacher:
        options = teacher.options
        config = {}
        if "Hash" in options:
            config["Hash"] = args.hash_mb
        if "Threads" in options:
            config["Threads"] = args.threads
        if config:
            teacher.configure(config)

        game_index = 0
        while count < args.max_positions:
            game = chess.pgn.read_game(source)
            if game is None:
                break
            game_index += 1
            if game.errors:
                continue
            board = game.board()
            game_id = hashlib.sha256(
                (str(game.headers.get("Site", "")) + "|" +
                 str(game.headers.get("Date", "")) + "|" +
                 str(game.headers.get("Round", "")) + "|" +
                 str(game.headers.get("White", "")) + "|" +
                 str(game.headers.get("Black", "")) + "|" +
                 str(game_index)).encode("utf-8")
            ).hexdigest()[:20]
            for ply, move in enumerate(game.mainline_moves()):
                if ply % args.every_plies == 0 and count < args.max_positions:
                    info = teacher.analyse(board, chess.engine.Limit(depth=args.depth))
                    score = info["score"].pov(board.turn).score(mate_score=100000)
                    if score is not None:
                        record = {
                            "game_id": game_id,
                            "fen": board.fen(),
                            "side_to_move": "white" if board.turn else "black",
                            "teacher_score_cp": int(score),
                            "teacher_best_move": info.get("pv", [None])[0].uci()
                                if info.get("pv") else None,
                            "depth": args.depth,
                            "ply": ply,
                            "result": game.headers.get("Result", "*"),
                        }
                        target.write(json.dumps(record, separators=(",", ":")) + "\n")
                        count += 1
                if move not in board.legal_moves:
                    break
                board.push(move)
                if count >= args.max_positions:
                    break
    print(f"Wrote {count} teacher-labelled positions to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
