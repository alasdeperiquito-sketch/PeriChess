#!/usr/bin/env python3
"""Verify PeriChess reports non-zero nodes-per-second in standard UCI info lines."""
from __future__ import annotations
import re
import subprocess
import sys
import time

engine = sys.argv[1]
proc = subprocess.Popen([engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, text=True, bufsize=1)
try:
    proc.stdin.write("uci\n")
    proc.stdin.flush()
    while True:
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("Engine exited during UCI handshake")
        if line.strip() == "uciok":
            break
    proc.stdin.write("position startpos\ngo depth 4\n")
    proc.stdin.flush()
    deadline = time.time() + 30
    found = False
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            break
        match = re.search(r"\bnodes (\d+)\b.*\btime (\d+)\b.*\bnps (\d+)\b", line)
        if match:
            nodes, elapsed, nps = map(int, match.groups())
            if nodes > 0 and nps > 0:
                found = True
        if line.startswith("bestmove "):
            break
    if not found:
        raise SystemExit("UCI NPS regression: no valid non-zero nps field")
    print("UCI NPS reporting: OK")
finally:
    try:
        proc.stdin.write("quit\n")
        proc.stdin.flush()
        proc.wait(timeout=5)
    except Exception:
        proc.kill()
