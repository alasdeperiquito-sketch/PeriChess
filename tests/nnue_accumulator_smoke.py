#!/usr/bin/env python3
"""Check that incremental NNUE accumulators stay equivalent to full recomputation."""
import subprocess
import sys
exe = sys.argv[1]
result = subprocess.run([exe, "--nnue-accumulator-selftest"], text=True, capture_output=True, timeout=60)
if result.returncode != 0 or "nnue-accumulator-ok" not in result.stdout:
    raise SystemExit("Incremental NNUE self-test failed: " + result.stdout + result.stderr)
print("Incremental NNUE accumulator: 1,200-ply equivalence test passed")
