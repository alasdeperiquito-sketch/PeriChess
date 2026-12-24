#!/usr/bin/env python3
"""Regression: the engine must not win a minor piece by losing its queen."""
from __future__ import annotations

import subprocess
import sys
import time

engine = sys.argv[1]
fen = "4k3/8/8/1p6/2n5/1Q6/8/6K1 w - - 0 1"
blunder = "b3c4"  # Qxc4?? bxc4 wins the queen.


def bestmove_at_depth(depth: int = 6) -> str:
    proc = subprocess.Popen(
        [engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, bufsize=1
    )
    try:
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write("uci\n")
        proc.stdin.flush()
        deadline = time.time() + 10
        while time.time() < deadline:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Engine exited during UCI handshake")
            if line.strip() == "uciok":
                break
        else:
            raise TimeoutError("UCI handshake timed out")

        proc.stdin.write(f"position fen {fen}\ngo depth {depth}\n")
        proc.stdin.flush()
        deadline = time.time() + 45
        while time.time() < deadline:
            line = proc.stdout.readline()
            if not line:
                break
            if line.startswith("bestmove "):
                return line.split()[1]
        raise TimeoutError("Engine did not return bestmove")
    finally:
        try:
            if proc.stdin:
                proc.stdin.write("quit\n")
                proc.stdin.flush()
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


move = bestmove_at_depth()
if move == blunder:
    raise SystemExit("Queen safety regression: engine selected Qxc4?? and allows bxc4.")
print(f"Queen safety regression: selected {move}, avoided Qxc4??")
