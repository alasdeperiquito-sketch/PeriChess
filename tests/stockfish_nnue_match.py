#!/usr/bin/env python3
"""Run a reproducible, color-balanced PeriChess vs Stockfish 13 match."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import chess
import chess.engine
import chess.pgn


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--perichess", required=True, type=Path)
    parser.add_argument("--stockfish", required=True, type=Path)
    parser.add_argument("--games", type=int, default=20)
    parser.add_argument("--move-time", type=float, default=2.0)
    parser.add_argument("--hash-mb", type=int, default=32)
    parser.add_argument("--threads", type=int, choices=(1, 2, 3, 4), default=4)
    parser.add_argument("--nnue-file", required=True, type=Path)
    parser.add_argument("--max-plies", type=int, default=300)
    parser.add_argument("--pgn", type=Path, default=Path("artifacts/perichess-5.1-nnue-vs-stockfish13.pgn"))
    parser.add_argument("--summary", type=Path, default=Path("artifacts/match-summary-5.1-nnue.json"))
    args = parser.parse_args()
    if args.games < 2 or args.games % 2:
        parser.error("--games must be an even number of at least 2 so colors are balanced")
    if args.move_time <= 0 or args.hash_mb < 1 or args.max_plies < 2:
        parser.error("move-time, hash-mb and max-plies must be positive")

    if not args.nnue_file.is_file():
        parser.error(f"NNUE file does not exist: {args.nnue_file}")
    args.pgn.parent.mkdir(parents=True, exist_ok=True)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    perichess = chess.engine.SimpleEngine.popen_uci(str(args.perichess), timeout=15)
    stockfish = chess.engine.SimpleEngine.popen_uci(str(args.stockfish), timeout=15)
    results = {"1-0": 0, "0-1": 0, "1/2-1/2": 0}
    perichess_results = {"wins": 0, "draws": 0, "losses": 0}
    perichess_score = 0.0
    pgn_games = []
    opening_lines = [
        ["e2e4", "e7e5", "g1f3", "b8c6"],
        ["d2d4", "d7d5", "c2c4", "e7e6"],
        ["c2c4", "e7e5", "b1c3", "g8f6"],
        ["g1f3", "d7d5", "g2g3", "c7c5"],
        ["e2e4", "c7c5", "g1f3", "d7d6"],
        ["d2d4", "g8f6", "c2c4", "e7e6"],
        ["e2e4", "e7e6", "d2d4", "d7d5"],
        ["c2c4", "c7c5", "g2g3", "g7g6"],
        ["e2e4", "c7c6", "d2d4", "d7d5"],
        ["d2d4", "f7f5", "c2c4", "g8f6"],
    ]
    try:
        perichess.configure({"Hash": args.hash_mb, "Threads": args.threads})
        if "UseNNUE" not in perichess.options or "EvalFile" not in perichess.options:
            raise RuntimeError("PeriChess build does not expose NNUE UCI options")
        perichess.configure({"UseNNUE": True, "EvalFile": str(args.nnue_file.resolve())})
        stockfish.configure({"Hash": args.hash_mb, "Threads": args.threads})
        for index in range(args.games):
            board = chess.Board()
            perichess_white = index % 2 == 0
            opening = opening_lines[index % len(opening_lines)]
            for uci in opening:
                move = chess.Move.from_uci(uci)
                if move not in board.legal_moves:
                    raise RuntimeError(f"Invalid test opening move {uci}")
                board.push(move)
            game = chess.pgn.Game()
            game.headers["Event"] = "PeriChess 5.1.0 NNUE vs Stockfish 13"
            game.headers["Site"] = "GitHub Actions"
            game.headers["Round"] = str(index + 1)
            game.headers["OpeningSeed"] = " ".join(opening)
            game.headers["White"] = "PeriChess 5.1.0 NNUE" if perichess_white else "Stockfish 13"
            game.headers["Black"] = "Stockfish 13" if perichess_white else "PeriChess 5.1.0 NNUE"
            game.headers["TimeControl"] = f"{args.move_time:g}s/move"
            game.headers["Termination"] = "normal"
            node = game
            for move in board.move_stack:
                node = node.add_variation(move)
            for _ in range(args.max_plies):
                if board.is_game_over(claim_draw=True):
                    break
                perichess_to_move = (board.turn == chess.WHITE and perichess_white) or (board.turn == chess.BLACK and not perichess_white)
                engine = perichess if perichess_to_move else stockfish
                result = engine.play(board, chess.engine.Limit(time=args.move_time))
                if result.move is None or result.move not in board.legal_moves:
                    raise RuntimeError(f"Illegal or missing move from {engine.id}: {result.move}")
                board.push(result.move)
                node = node.add_variation(result.move)
            outcome = board.outcome(claim_draw=True)
            if outcome is None:
                result_text = "1/2-1/2"
                game.headers["Termination"] = "ply limit"
            else:
                result_text = outcome.result()
                game.headers["Termination"] = outcome.termination.name
            game.headers["Result"] = result_text
            results[result_text] += 1
            perichess_result = "draws" if result_text == "1/2-1/2" else ("wins" if result_text == ("1-0" if perichess_white else "0-1") else "losses")
            perichess_results[perichess_result] += 1
            perichess_score += 0.5 if perichess_result == "draws" else (1.0 if perichess_result == "wins" else 0.0)
            pgn_games.append(str(game))
            print(f"Game {index + 1}/{args.games}: {game.headers['White']} - {game.headers['Black']} {result_text}")
    finally:
        perichess.quit()
        stockfish.quit()

    args.pgn.write_text("\n\n".join(pgn_games) + "\n", encoding="utf-8")
    summary = {
        "perichess_version": "5.1.0",
        "opponent": "Stockfish 13",
        "nnue_model": str(args.nnue_file),
        "games": args.games,
        "move_time_seconds": args.move_time,
        "hash_mb_each": args.hash_mb,
        "perichess_threads": args.threads,
        "colors_balanced": True,
        "results_by_white_black": results,
        "perichess_wins_draws_losses": perichess_results,
        "perichess_score_points": perichess_score,
        "perichess_score_percent": 100.0 * perichess_score / args.games,
        "pgn": str(args.pgn),
        "note": "Exploratory match only; this sample is not a statistically conclusive Elo estimate.",
    }
    args.summary.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
