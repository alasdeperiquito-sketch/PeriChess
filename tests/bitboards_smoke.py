#!/usr/bin/env python3
"""Verify magic tables exhaustively and guard legal move generation with perft."""
import subprocess
import sys

engine = sys.argv[1]
def run(*args):
    return subprocess.check_output([engine, *args], text=True).strip()

if run("--bitboard-selftest") != "ok":
    raise SystemExit("Magic bitboard exhaustive occupancy test failed")

for depth, expected in ((1, 20), (2, 400), (3, 8902)):
    actual = int(run("--perft", str(depth)))
    if actual != expected:
        raise SystemExit(f"startpos perft({depth}) expected {expected}, got {actual}")
    print(f"Magic attacks + perft({depth}): {actual} OK")
print("Bitboards and magic lookup tables: OK")
