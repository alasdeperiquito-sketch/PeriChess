import subprocess
import sys

engine = sys.argv[1]
expected = {1: 20, 2: 400, 3: 8902, 4: 197281}
for depth, nodes in expected.items():
    result = subprocess.run([engine, '--perft', str(depth)], check=True, capture_output=True, text=True)
    actual = int(result.stdout.strip())
    if actual != nodes:
        raise SystemExit(f'Perft depth {depth}: expected {nodes}, got {actual}')
    print(f'Perft depth {depth}: {actual} OK')
