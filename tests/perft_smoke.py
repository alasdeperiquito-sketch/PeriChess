import subprocess
import sys

engine = sys.argv[1]
start_position = {1: 20, 2: 400, 3: 8902, 4: 197281}
for depth, expected in start_position.items():
    actual = int(subprocess.check_output([engine, "--perft", str(depth)], text=True).strip())
    if actual != expected:
        raise SystemExit(f"Start position perft {depth}: expected {expected}, got {actual}")
    print(f"Start position perft {depth}: {actual} OK")

# Canonical Kiwipete castling/tactics position.
kiwipete = "r3k2r/p1ppqpb1/bn2pnp1/2pP4/1p2P3/2N2N2/PPQBBPPP/R3K2R w KQkq - 0 1"
kiwipete_expected = {1: 48, 2: 2039, 3: 97862}
for depth, expected in kiwipete_expected.items():
    actual = int(subprocess.check_output([engine, "--perft-fen", str(depth), kiwipete], text=True).strip())
    if actual != expected:
        raise SystemExit(f"Kiwipete perft {depth}: expected {expected}, got {actual}")
    print(f"Kiwipete perft {depth}: {actual} OK")
