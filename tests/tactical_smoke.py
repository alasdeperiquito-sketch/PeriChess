#!/usr/bin/env python3
"""Small tactical regression suite: engine must find simple forced mate-in-one."""
from __future__ import annotations

import subprocess
import sys
import time

engine = sys.argv[1]
cases = [
    ("7k/8/5KQ1/8/8/8/8/8 w - - 0 1", "g6g7"),
    ("8/8/8/8/8/5kq1/8/7K b - - 0 1", "g3g2"),
]

for fen, expected in cases:
    proc = subprocess.Popen(
        [engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, bufsize=1
    )
    try:
        proc.stdin.write("uci\n")
        proc.stdin.flush()
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Engine exited during UCI handshake")
            if line.strip() == "uciok":
                break
        proc.stdin.write(f"position fen {fen}\ngo depth 5\n")
        proc.stdin.flush()
        deadline = time.time() + 30
        bestmove = None
        while time.time() < deadline:
            line = proc.stdout.readline()
            if not line:
                break
            if line.startswith("bestmove "):
                bestmove = line.split()[1]
                break
        if bestmove != expected:
            raise SystemExit(f"Mate-in-one regression failed: expected {expected}, got {bestmove}")
    finally:
        try:
            proc.stdin.write("quit\n")
            proc.stdin.flush()
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
    print(f"Forced mate in one: {expected} OK")
