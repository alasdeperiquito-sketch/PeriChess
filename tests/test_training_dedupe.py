#!/usr/bin/env python3
"""Unit tests for canonical PeriChess training-game deduplication."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest
import sys
import types

# These modules are only needed by the trainer CLI, not by hash functions.
datasets_stub = types.ModuleType("datasets")
datasets_stub.load_dataset = lambda *args, **kwargs: None
sys.modules.setdefault("datasets", datasets_stub)
sys.modules.setdefault("requests", types.ModuleType("requests"))

MODULE_PATH = Path(__file__).resolve().parents[1] / "training" / "evaluate_and_upload.py"
SPEC = importlib.util.spec_from_file_location("perichess_teacher", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


def parse_pgn(text: str):
    import io
    import chess.pgn
    return chess.pgn.read_game(io.StringIO(text))


class CanonicalGameHashTests(unittest.TestCase):
    def test_headers_do_not_change_identity(self):
        a = parse_pgn('[Event "Game A"]\n[White "Alice"]\n[Black "Bob"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 1-0')
        b = parse_pgn('[Event "Imported copy"]\n[White "Player 1"]\n[Black "Player 2"]\n[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 1-0')
        self.assertEqual(MODULE.canonical_game_hash(a), MODULE.canonical_game_hash(b))

    def test_different_move_sequence_changes_identity(self):
        a = parse_pgn('[Result "1-0"]\n\n1. e4 e5 2. Nf3 Nc6 1-0')
        b = parse_pgn('[Result "1-0"]\n\n1. d4 d5 2. c4 e6 1-0')
        self.assertNotEqual(MODULE.canonical_game_hash(a), MODULE.canonical_game_hash(b))

    def test_empty_or_invalid_pgn_is_not_hashed(self):
        self.assertIsNone(MODULE.canonical_hash_from_pgn("not a PGN"))

    def test_repeated_same_pgn_is_stable(self):
        game = parse_pgn('[Result "1/2-1/2"]\n\n1. d4 d5 2. c4 e6 1/2-1/2')
        self.assertEqual(MODULE.canonical_game_hash(game), MODULE.canonical_game_hash(game))


if __name__ == "__main__":
    unittest.main()
