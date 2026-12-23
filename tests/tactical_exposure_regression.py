#!/usr/bin/env python3
"""Regression tests for tactical exposure forecasts and safe root decisions."""
from __future__ import annotations
import subprocess
import sys

engine = sys.argv[1]

def score(option: str, fen: str) -> int:
    return int(subprocess.check_output([engine, option, fen], text=True).strip())

# Black bishop on c8 can take the undefended white rook on h3.
hanging_rook = "k1b5/8/8/8/8/7R/8/7K b - - 0 1"
rook_loss = score("--threat-score-fen", hanging_rook)
if rook_loss < 450:
    raise SystemExit(f"Expected a clear rook-loss forecast (>=450), got {rook_loss}")

# Black rook on e8 can take the undefended white queen on e4.
hanging_queen = "4r2k/8/8/8/4Q3/8/8/K7 b - - 0 1"
queen_loss = score("--threat-score-fen", hanging_queen)
if queen_loss < 850:
    raise SystemExit(f"Expected a clear queen-loss forecast (>=850), got {queen_loss}")

print(f"Loose rook forecast: {rook_loss} OK")
print(f"Loose queen forecast: {queen_loss} OK")
