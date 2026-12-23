#!/usr/bin/env python3
"""Exercise PeriChess Lazy SMP through its public UCI interface."""
import subprocess
import sys
import time

engine = sys.argv[1]
proc = subprocess.Popen([engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, text=True, bufsize=1)

def send(line):
    proc.stdin.write(line + "\n")
    proc.stdin.flush()

def read_until(prefix, timeout=45):
    deadline = time.time() + timeout
    lines = []
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            break
        line = line.strip()
        lines.append(line)
        if line.startswith(prefix):
            return lines
    raise RuntimeError(f"Timed out waiting for {prefix}; output={lines!r}")

try:
    send("uci")
    hello = read_until("uciok")
    if not any("option name Threads type spin default 1 min 1 max 4" in x for x in hello):
        raise RuntimeError("Threads UCI option missing")
    if not any("option name ThreatAnalysis type check default true" in x for x in hello):
        raise RuntimeError("ThreatAnalysis UCI option missing")
    for count in (1, 2, 4):
        send(f"setoption name Threads value {count}")
        send("setoption name ThreatAnalysis value true")
        send("ucinewgame")
        send("position startpos")
        send("go depth 4")
        output = read_until("bestmove")
        bestmoves = [x for x in output if x.startswith("bestmove ")]
        if len(bestmoves) != 1:
            raise RuntimeError(f"Threads={count}: expected exactly one bestmove, got {bestmoves!r}")
        parts = bestmoves[0].split()
        if len(parts) < 2 or parts[1] == "0000":
            raise RuntimeError(f"Threads={count}: invalid bestmove {bestmoves[0]!r}")
        print(f"Threads={count}: UCI search OK ({parts[1]})")
finally:
    try:
        send("quit")
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
