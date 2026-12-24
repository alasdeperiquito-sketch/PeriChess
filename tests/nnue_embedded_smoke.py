#!/usr/bin/env python3
"""Verify the model compiled into the PeriChess binary is loadable."""
import subprocess
import sys
result = subprocess.check_output([sys.argv[1], "--nnue-embedded-selftest"], text=True).strip()
if result != "embedded-nnue-ok":
    raise SystemExit(f"Unexpected embedded NNUE status: {result}")
print("Embedded NNUE candidate: loaded OK")
