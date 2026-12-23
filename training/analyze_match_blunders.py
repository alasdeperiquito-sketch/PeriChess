#!/usr/bin/env python3
"""Classify PeriChess move losses in PGNs using a local Stockfish teacher.

The report compares the teacher evaluation before and after each PeriChess move,
always from PeriChess's own color perspective. Use only PGNs and engines you are
licensed to use. Analysis is intentionally offline and reproducible.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import chess
import chess.engine
import chess.pgn


def score_cp(engine: chess.engine.SimpleEngine, board: chess.Board,
             perspective: chess.Color, depth: int) -> tuple[int, str | None]:
    info = engine.analyse(board, chess.engine.Limit(depth=depth))
    score = info["score"].pov(perspective).score(mate_score=100000)
    best = info.get("pv", [])
    return int(score or 0), best[0].uci() if best else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pgn", type=Path, required=True)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--depth", type=int, default=12)
    parser.add_argument("--max-moves", type=int, default=100000)
    parser.add_argument("--hash-mb", type=int, default=256)
    args = parser.parse_args()
    if args.depth < 1 or args.max_moves < 1:
        parser.error("depth and max-moves must be positive")

    report = []
    with args.pgn.open("r", encoding="utf-8", errors="replace") as source, \
         chess.engine.SimpleEngine.popen_uci(str(args.engine), timeout=60) as teacher:
        if "Hash" in teacher.options:
            teacher.configure({"Hash": args.hash_mb})
        while len(report) < args.max_moves:
            game = chess.pgn.read_game(source)
            if game is None:
                break
            white_name = game.headers.get("White", "")
            black_name = game.headers.get("Black", "")
            if "perichess" in white_name.lower():
                peri_color = chess.WHITE
            elif "perichess" in black_name.lower():
                peri_color = chess.BLACK
            else:
                continue

            board = game.board()
            for ply, move in enumerate(game.mainline_moves()):
                if board.turn == peri_color and len(report) < args.max_moves:
                    before_fen = board.fen()
                    before, teacher_move = score_cp(teacher, board, peri_color, args.depth)
                    played = move.uci()
                    board.push(move)
                    after, _ = score_cp(teacher, board, peri_color, args.depth)
                    loss = max(0, before - after)
                    category = "blunder" if loss >= 250 else "mistake" if loss >= 100 else "inaccuracy" if loss >= 50 else "ok"
                    report.append({
                        "round": game.headers.get("Round", ""),
                        "ply": ply,
                        "fen_before": before_fen,
                        "played_move": played,
                        "teacher_best_move": teacher_move,
                        "teacher_score_before_cp": before,
                        "teacher_score_after_cp": after,
                        "centipawn_loss": loss,
                        "classification": category,
                    })
                else:
                    board.push(move)
                if len(report) >= args.max_moves:
                    break

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "source_pgn": str(args.pgn),
        "teacher_depth": args.depth,
        "analyzed_perichess_moves": len(report),
        "counts": {name: sum(row["classification"] == name for row in report)
                   for name in ("ok", "inaccuracy", "mistake", "blunder")},
        "moves": report,
        "warning": "Teacher centipawn loss is an approximate diagnostic, not a standalone strength rating.",
    }, indent=2), encoding="utf-8")
    print(f"Analyzed {len(report)} PeriChess moves; wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
