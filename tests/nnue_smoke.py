#!/usr/bin/env python3
"""Check PCNNUE01 loading and both side-to-move square mappings."""
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import chess

engine = sys.argv[1]
features = 12 * 64
accumulator = 64
hidden = 32
with tempfile.TemporaryDirectory() as tmp:
    model = Path(tmp) / "mapping-test.nnue"
    embedding = [0.0] * (features * accumulator)
    for feature in range(features):
        embedding[feature * accumulator] = (feature + 1) / 100000.0
    hidden_weights = [0.0] * (hidden * accumulator)
    hidden_weights[0] = 1.0
    hidden_bias = [0.0] * hidden
    output_weights = [0.0] * hidden
    output_weights[0] = 1.0
    with model.open("wb") as stream:
        stream.write(struct.pack("<8sIIII", b"PCNNUE01", 1, features, accumulator, hidden))
        for values in (embedding, hidden_weights, hidden_bias, output_weights, [0.0]):
            stream.write(struct.pack("<" + "f" * len(values), *values))

    for fen in (
        chess.STARTING_FEN,
        "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
        "rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 1 2",
    ):
        board = chess.Board(fen)
        perspective = board.turn
        feature_ids = []
        for square, piece in board.piece_map().items():
            relative_piece = piece.piece_type - 1 + (0 if piece.color == perspective else 6)
            relative_square = square if perspective == chess.WHITE else chess.square_mirror(square)
            feature_ids.append(relative_piece * 64 + relative_square)
        expected = round(math.tanh(sum((index + 1) / 100000.0 for index in feature_ids)) * 1000)
        actual = int(subprocess.check_output([engine, "--nnue-eval", str(model), fen], text=True).strip())
        if actual != expected:
            raise SystemExit(f"NNUE feature mismatch for {'white' if perspective else 'black'}: expected {expected}, got {actual}")
        print(f"NNUE mapping ({'white' if perspective else 'black'} to move): {actual} OK")
print("PCNNUE01 loader and feature mapping: OK")
