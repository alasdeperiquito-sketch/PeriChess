#!/usr/bin/env python3
"""Regression for the PeriChess 4.3/5.1 failure that left the e5 knight en prise."""
import chess
import subprocess
import sys
import time

engine = sys.argv[1]
board = chess.Board()
for move in ("b1c3", "d7d5", "g1f3", "d5d4", "c3b5", "a7a6",
             "b5d4", "e7e5", "d4b3", "e5e4", "b3e5", "d8d5",
             "d2d4", "f7f6", "c2c4", "d5e6"):
    board.push_uci(move)
assert board.turn == chess.WHITE and board.piece_at(chess.E5) == chess.Piece(chess.KNIGHT, chess.WHITE)
proc = subprocess.Popen([engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, text=True, bufsize=1)
def send(s):
    proc.stdin.write(s + "\\n")
    proc.stdin.flush()
def until(prefix, timeout=30):
    end = time.time() + timeout
    seen = []
    while time.time() < end:
        line = proc.stdout.readline()
        if not line:
            break
        seen.append(line.strip())
        if line.startswith(prefix):
            return seen
    raise RuntimeError(f"Timeout waiting for {prefix}: {seen}")
try:
    send("uci"); hello = until("uciok")
    if not any("id name PeriChess 5.2.0" in x for x in hello):
        raise RuntimeError("Engine identity is not 5.2.0")
    send("setoption name Threads value 4")
    send("setoption name Specialists value true")
    send("setoption name UseNNUE value true")
    send("position fen " + board.fen())
    send("go depth 5")
    out = until("bestmove", 60)
    best = next(x.split()[1] for x in out if x.startswith("bestmove "))
    if best == "e3":
        raise RuntimeError("PeriChess still plays 9.e3 and leaves the e5 knight capturable")
    print("Hanging-knight regression passed: bestmove=" + best)
finally:
    try:
        send("quit"); proc.wait(timeout=5)
    except Exception:
        proc.kill()
