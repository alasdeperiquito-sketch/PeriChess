#!/usr/bin/env python3
"""Train PCNNUE01 from Stockfish teacher-labelled JSONL positions.

Generate the input with training/annotate_pgn_stockfish.py. Split is by game_id
so positions from one game cannot leak between training and validation.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

import torch
from torch.nn import functional as F

from train_nnue import PeriChessNNUE, position_features, collate, save_nnue


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("training/models/perichess-teacher.nnue"))
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=0.0005)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--min-games", type=int, default=10)
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1 or args.min_games < 2:
        parser.error("epochs and batch-size must be positive; min-games must be at least 2")

    samples = []
    with args.input.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            try:
                row = json.loads(line)
                game_id = str(row["game_id"])
                fen = str(row["fen"])
                cp = max(-2000, min(2000, int(row["teacher_score_cp"])))
                features = position_features(fen)
                target = math.tanh(cp / 600.0)
                samples.append((game_id, features, target))
            except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
                raise SystemExit(f"Invalid JSONL record at line {line_number}: {exc}") from exc

    game_ids = sorted({sample[0] for sample in samples})
    if len(game_ids) < args.min_games:
        raise SystemExit(f"Need at least {args.min_games} distinct games; found {len(game_ids)}")
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    random.shuffle(game_ids)
    validation_ids = set(game_ids[:max(1, math.ceil(len(game_ids) * 0.2))])
    train = [x for x in samples if x[0] not in validation_ids]
    validation = [x for x in samples if x[0] in validation_ids]
    if not train or not validation:
        raise SystemExit("Could not create non-empty train/validation sets")

    model = PeriChessNNUE()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=1e-5)
    best_loss = float("inf")
    best_state = None
    for epoch in range(1, args.epochs + 1):
        model.train()
        order = list(range(len(train)))
        random.shuffle(order)
        for start in range(0, len(order), args.batch_size):
            batch = [train[i] for i in order[start:start + args.batch_size]]
            indices, offsets, labels = collate(batch)
            optimizer.zero_grad(set_to_none=True)
            prediction = model(indices, offsets)
            loss = F.smooth_l1_loss(prediction, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

        model.eval()
        total = 0.0
        count = 0
        with torch.no_grad():
            for start in range(0, len(validation), args.batch_size):
                indices, offsets, labels = collate(validation[start:start + args.batch_size])
                prediction = model(indices, offsets)
                total += float(F.mse_loss(prediction, labels, reduction="sum"))
                count += labels.numel()
        val_mse = total / max(1, count)
        print(f"Epoch {epoch}/{args.epochs}: teacher_validation_mse={val_mse:.6f}")
        if val_mse < best_loss:
            best_loss = val_mse
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    if best_state is None:
        raise SystemExit("No valid teacher checkpoint produced")
    model.load_state_dict(best_state)
    metadata = {
        "name": "PeriChess Stockfish-teacher NNUE candidate",
        "format": "PCNNUE01",
        "target": "tanh(Stockfish side-to-move centipawn evaluation / 600)",
        "train_games": len({x[0] for x in train}),
        "validation_games": len(validation_ids),
        "train_positions": len(train),
        "validation_positions": len(validation),
        "best_validation_mse": best_loss,
        "warning": "Experimental candidate. Run engine-level tactical tests and equal-condition matches before publishing or enabling by default.",
    }
    save_nnue(model, args.output, metadata)
    print(f"Saved candidate {args.output}; validation MSE={best_loss:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
