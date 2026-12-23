#!/usr/bin/env python3
"""Regression checks for king exposure and immediate opponent threat forecasting."""
from __future__ import annotations
import subprocess
import sys

engine = sys.argv[1]

def score(option: str, fen: str) -> int:
    return int(subprocess.check_output([engine, option, fen], text=True).strip())

# Black to move can take an undefended white queen on e4 with its rook.
hanging_queen = "4r2k/8/8/8/4Q3/8/8/K7 b - - 0 1"
threat = score("--threat-score-fen", hanging_queen)
if threat < 800:
    raise SystemExit(f"Opponent capture forecast too weak: expected >=800, got {threat}")
print(f"Opponent profitable-capture forecast: {threat} OK")

# White's king is exposed on the e-file to a black rook.
exposed_king = "4r2k/8/8/8/8/8/8/4K2R w - - 0 1"
safety = score("--king-safety-fen", exposed_king)
if safety < 150:
    raise SystemExit(f"King-safety penalty too weak: expected >=150, got {safety}")
print(f"King-safety danger score: {safety} OK")
