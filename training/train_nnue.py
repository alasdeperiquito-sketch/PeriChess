#!/usr/bin/env python3
"""Train PeriChess's first original sparse-feature NNUE-style evaluator.

This is an offline trainer. It never changes a running engine or publishes weights
automatically. The C++ inference reader is a separate integration milestone.

Install: py -m pip install -r training/requirements.txt
Run:     py training/train_nnue.py --engine-version 0.4.0
"""
from __future__ import annotations

import argparse
import getpass
import json
import math
import os
import random
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import chess
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

DEFAULT_API = "https://perichess-learning-api.onrender.com"
FEATURES = 12 * 64
ACCUMULATOR = 64
HIDDEN = 32
MAGIC = b"PCNNUE01"


class PeriChessNNUE(nn.Module):
    """Sparse piece-square accumulator followed by a small neural network."""

    def __init__(self) -> None:
        super().__init__()
        self.embedding = nn.EmbeddingBag(FEATURES, ACCUMULATOR, mode="sum")
        self.hidden = nn.Linear(ACCUMULATOR, HIDDEN)
        self.output = nn.Linear(HIDDEN, 1)
        nn.init.normal_(self.embedding.weight, mean=0.0, std=0.025)
        nn.init.xavier_uniform_(self.hidden.weight)
        nn.init.zeros_(self.hidden.bias)
        nn.init.xavier_uniform_(self.output.weight)
        nn.init.zeros_(self.output.bias)

    def forward(self, indices: torch.Tensor, offsets: torch.Tensor) -> torch.Tensor:
        accumulator = self.embedding(indices, offsets)
        hidden = F.relu(self.hidden(accumulator))
        return torch.tanh(self.output(hidden)).squeeze(-1)


def position_features(fen: str) -> list[int]:
    """Encode pieces from side-to-move perspective; black positions are rank-mirrored."""
    board = chess.Board(fen)
    perspective = board.turn
    features: list[int] = []
    for square, piece in board.piece_map().items():
        relative_piece = piece.piece_type - 1
        if piece.color != perspective:
            relative_piece += 6
        relative_square = square if perspective == chess.WHITE else chess.square_mirror(square)
        features.append(relative_piece * 64 + relative_square)
    if not features:
        raise ValueError("Position has no pieces")
    return sorted(features)


def target_for_result(result: str, side_to_move: str) -> float | None:
    """Final game result mapped to the side-to-move perspective."""
    white_score = {"1-0": 1.0, "0-1": -1.0, "1/2-1/2": 0.0}.get(result)
    if white_score is None:
        return None
    return white_score if side_to_move == "white" else -white_score


def fetch_games(api: str, token: str, page_size: int = 100) -> list[dict[str, Any]]:
    games: list[dict[str, Any]] = []
    offset = 0
    while True:
        query = urllib.parse.urlencode({"limit": page_size, "offset": offset})
        request = urllib.request.Request(
            api.rstrip("/") + "/v1/training/dataset?" + query,
            headers={"Authorization": "Bearer " + token},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                page = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Dataset API returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach learning API: {exc.reason}") from exc
        batch = page.get("games", [])
        games.extend(batch)
        if len(batch) < page_size:
            break
        offset += len(batch)
    return games


def build_samples(games: list[dict[str, Any]]) -> tuple[list[tuple[str, list[int], float]], int]:
    samples: list[tuple[str, list[int], float]] = []
    completed_games = 0
    for game in games:
        result = game.get("result", "*")
        if result not in ("1-0", "0-1", "1/2-1/2"):
            continue
        game_id = str(game.get("id", "unknown"))
        positions = game.get("positions") or []
        game_added = False
        for position in positions:
            fen = position.get("fen")
            side = position.get("side_to_move")
            if not fen or side not in ("white", "black"):
                continue
            target = target_for_result(result, side)
            if target is None:
                continue
            try:
                features = position_features(fen)
            except (ValueError, chess.InvalidFenError):
                continue
            samples.append((game_id, features, target))
            game_added = True
        if game_added:
            completed_games += 1
    return samples, completed_games


def collate(batch: list[tuple[str, list[int], float]]) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    flat: list[int] = []
    offsets: list[int] = []
    labels: list[float] = []
    for _, features, target in batch:
        offsets.append(len(flat))
        flat.extend(features)
        labels.append(target)
    return (
        torch.tensor(flat, dtype=torch.long),
        torch.tensor(offsets, dtype=torch.long),
        torch.tensor(labels, dtype=torch.float32),
    )


def evaluate(model: PeriChessNNUE, samples: list[tuple[str, list[int], float]], batch_size: int) -> float:
    model.eval()
    total_loss = 0.0
    total_count = 0
    with torch.no_grad():
        for start in range(0, len(samples), batch_size):
            indices, offsets, labels = collate(samples[start:start + batch_size])
            predictions = model(indices, offsets)
            loss = F.mse_loss(predictions, labels, reduction="sum")
            total_loss += float(loss.item())
            total_count += labels.numel()
    return total_loss / max(1, total_count)


def save_nnue(model: PeriChessNNUE, output: Path, metadata: dict[str, Any]) -> None:
    """Write a documented little-endian binary format for the future C++ loader."""
    output.parent.mkdir(parents=True, exist_ok=True)
    arrays = [
        model.embedding.weight.detach().cpu().numpy(),
        model.hidden.weight.detach().cpu().numpy(),
        model.hidden.bias.detach().cpu().numpy(),
        model.output.weight.detach().cpu().numpy(),
        model.output.bias.detach().cpu().numpy(),
    ]
    with output.open("wb") as stream:
        stream.write(struct.pack("<8sIIII", MAGIC, 1, FEATURES, ACCUMULATOR, HIDDEN))
        for array in arrays:
            stream.write(np.asarray(array, dtype="<f4", order="C").tobytes(order="C"))
    metadata_path = output.with_suffix(output.suffix + ".json")
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Train an original PeriChess NNUE-style evaluation network.")
    parser.add_argument("--api", default=os.getenv("PERICHESS_LEARNING_API", DEFAULT_API))
    parser.add_argument("--engine-version", default="all", help="Train on all completed games (including the Lichess CC0 corpus), or filter by a recorded engine version")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--learning-rate", type=float, default=0.001)
    parser.add_argument("--min-games", type=int, default=10)
    parser.add_argument("--min-positions", type=int, default=500)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", type=Path, default=Path("training/models/perichess-v1.nnue"))
    parser.add_argument("--publish", action="store_true", help="Publish the trained NNUE to the PeriChess API after validation")
    parser.add_argument("--model-version", default=None, help="Optional published model version label")
    args = parser.parse_args()

    if args.epochs < 1 or args.batch_size < 1 or args.min_games < 2 or args.min_positions < 1:
        parser.error("epochs, batch-size and min-positions must be positive; min-games must be at least 2")

    token = os.getenv("PERICHESS_INGEST_TOKEN") or getpass.getpass("INGEST_API_TOKEN: ")
    if not token.strip():
        print("An ingest token is required.", file=sys.stderr)
        return 2

    try:
        games = fetch_games(args.api, token)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if args.engine_version != "all":
        games = [game for game in games if game.get("engine_version") == args.engine_version]

    samples, completed_games = build_samples(games)
    unique_games = sorted({sample[0] for sample in samples})
    print(f"Downloaded {len(games)} records; {completed_games} completed games; {len(samples)} labelled positions.")

    if completed_games < args.min_games or len(samples) < args.min_positions:
        print(
            f"Not enough training data yet. Need at least {args.min_games} completed games "
            f"and {args.min_positions} labelled positions. No model was created.",
            file=sys.stderr,
        )
        return 3
    if len(unique_games) < 2:
        print("At least two distinct completed games are required for a separate validation set.", file=sys.stderr)
        return 3

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    random.shuffle(unique_games)
    validation_count = max(1, int(math.ceil(len(unique_games) * 0.2)))
    validation_ids = set(unique_games[:validation_count])
    train_samples = [sample for sample in samples if sample[0] not in validation_ids]
    validation_samples = [sample for sample in samples if sample[0] in validation_ids]
    if not train_samples or not validation_samples:
        print("Could not create non-empty train and validation sets.", file=sys.stderr)
        return 3

    model = PeriChessNNUE()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=1e-5)
    best_validation_loss = float("inf")
    best_state: dict[str, torch.Tensor] | None = None

    for epoch in range(1, args.epochs + 1):
        model.train()
        order = list(range(len(train_samples)))
        random.shuffle(order)
        total_loss = 0.0
        total_count = 0
        for start in range(0, len(order), args.batch_size):
            batch = [train_samples[index] for index in order[start:start + args.batch_size]]
            indices, offsets, labels = collate(batch)
            optimizer.zero_grad(set_to_none=True)
            predictions = model(indices, offsets)
            loss = F.mse_loss(predictions, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            total_loss += float(loss.item()) * labels.numel()
            total_count += labels.numel()

        train_loss = total_loss / max(1, total_count)
        validation_loss = evaluate(model, validation_samples, args.batch_size)
        print(f"Epoch {epoch:02d}/{args.epochs}: train_mse={train_loss:.5f} validation_mse={validation_loss:.5f}")
        if validation_loss < best_validation_loss:
            best_validation_loss = validation_loss
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

    if best_state is None:
        print("Training did not produce a valid checkpoint.", file=sys.stderr)
        return 1

    model.load_state_dict(best_state)
    metadata = {
        "name": "PeriChess NNUE v1",
        "format": "PCNNUE01",
        "format_version": 1,
        "architecture": {"features": FEATURES, "accumulator": ACCUMULATOR, "hidden": HIDDEN, "output": 1},
        "feature_mapping": "12 piece types relative to side-to-move x 64 squares; black perspective rank-mirrored",
        "target": "final game outcome from side-to-move perspective (-1 loss, 0 draw, +1 win)",
        "engine_version_filter": args.engine_version,
        "games_available": len(games),
        "completed_games_used": completed_games,
        "positions_used": len(samples),
        "train_positions": len(train_samples),
        "validation_positions": len(validation_samples),
        "epochs": args.epochs,
        "best_validation_mse": best_validation_loss,
        "seed": args.seed,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "warning": "Experimental outcome-trained evaluator. Validate in self-play before selecting it in Chessis.",
    }
    save_nnue(model, args.output, metadata)
    print(f"Saved experimental weights: {args.output}")
    print(f"Saved metadata: {args.output}.json")
    if args.publish:
        version = args.model_version or datetime.now(timezone.utc).strftime("nnue-%Y%m%d-%H%M%S")
        publish_request = urllib.request.Request(
            args.api.rstrip("/") + "/v1/nnue/publish",
            data=args.output.read_bytes(),
            headers={
                "Authorization": "Bearer " + token,
                "Content-Type": "application/octet-stream",
                "X-Model-Version": version,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(publish_request, timeout=120) as response:
                publication = json.loads(response.read().decode("utf-8"))
            print(f"Published NNUE {publication.get('version')} sha256={publication.get('sha256')}")
        except (urllib.error.HTTPError, urllib.error.URLError) as exc:
            detail = exc.read().decode("utf-8", errors="replace") if isinstance(exc, urllib.error.HTTPError) else str(exc)
            print(f"NNUE publication failed: {detail}", file=sys.stderr)
            return 4
    else:
        print("Model was not published. Use --publish only after reviewing validation and match results.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
