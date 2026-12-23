import subprocess
import sys

import chess

engine = sys.argv[1]
start_position = {1: 20, 2: 400, 3: 8902, 4: 197281}
for depth, expected in start_position.items():
    actual = int(subprocess.check_output([engine, "--perft", str(depth)], text=True).strip())
    if actual != expected:
        raise SystemExit(f"Start position perft {depth}: expected {expected}, got {actual}")
    print(f"Start position perft {depth}: {actual} OK")

# Canonical Kiwipete castling/tactics position.
kiwipete = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
kiwipete_expected = {1: 48, 2: 2039, 3: 97862}
engine_moves = set(subprocess.check_output([engine, "--moves-fen", kiwipete], text=True).split())
reference_moves = {move.uci() for move in chess.Board(kiwipete).legal_moves}
if engine_moves != reference_moves:
    missing = sorted(reference_moves - engine_moves)
    extra = sorted(engine_moves - reference_moves)
    raise SystemExit(f"Kiwipete legal moves differ: missing={missing}, extra={extra}")
print(f"Kiwipete legal move list: {len(engine_moves)} OK")
for depth, expected in kiwipete_expected.items():
    actual = int(subprocess.check_output([engine, "--perft-fen", str(depth), kiwipete], text=True).strip())
    if actual != expected:
        raise SystemExit(f"Kiwipete perft {depth}: expected {expected}, got {actual}")
    print(f"Kiwipete perft {depth}: {actual} OK")
