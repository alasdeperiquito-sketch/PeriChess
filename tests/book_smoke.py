#!/usr/bin/env python3
"""Smoke-test the optional weighted UCI opening book."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

engine = Path(sys.argv[1])
fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
key = subprocess.check_output([str(engine), "--book-key-fen", fen], text=True).strip()
if not key or any(c not in "0123456789abcdefABCDEF" for c in key):
    raise SystemExit(f"Invalid Zobrist key output: {key!r}")

with tempfile.TemporaryDirectory() as temp:
    book = Path(temp) / "book.txt"
    book.write_text(f"{key} e2e4 100\n", encoding="utf-8")
    commands = "\n".join([
        "uci",
        f"setoption name BookFile value {book}",
        "setoption name OwnBook value true",
        "isready",
        "position startpos",
        "go depth 2",
        "quit",
        "",
    ])
    result = subprocess.run(
        [str(engine)], input=commands, text=True, capture_output=True, timeout=20
    )
    if result.returncode:
        raise SystemExit(f"Engine failed: {result.stderr}\n{result.stdout}")
    bestmoves = [line.split()[1] for line in result.stdout.splitlines()
                 if line.startswith("bestmove ") and len(line.split()) >= 2]
    if not bestmoves or bestmoves[0] != "e2e4":
        raise SystemExit(
            f"Opening book was not used; bestmoves={bestmoves}, output={result.stdout}"
        )
print("Opening-book key generation, file loading and legal weighted move selection: OK")
