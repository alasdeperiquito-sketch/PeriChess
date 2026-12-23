# PeriChess 4.0 development plan

This branch integrates the requested strength upgrades. It is not a claim that all eight subsystems are finished or that PeriChess is already at Stockfish strength.

## Implemented in this branch

- Material/sacrifice awareness: retains SEE/MVV-LVA ordering from 3.1. SEE is a search-ordering estimate, not a hard prohibition; sacrifices remain possible when full search justifies them.
- Tactical safety ordering: quiet moves landing on attacked, undefended squares receive a negative ordering adjustment. This is an ordering hint, not a move filter.
- Endgame evaluation: adds king-distance terms for passed-pawn races when material phase is low.
- Opening-book interface: optional weighted book loaded through UCI options OwnBook and BookFile. Entries are matched against legal moves and the engine's deterministic Zobrist position key; a smoke test verifies loading and selection.
- Quiescence: searches bounded quiet checking moves near the horizon and all legal evasions when in check, in addition to captures/promotions.
- Tactical regression: includes forced mate-in-one tests for both sides.
- Teacher NNUE pipeline: local PGN annotator generates Stockfish centipawn labels (`training/annotate_pgn_stockfish.py`), and a game-split trainer creates experimental PCNNUE01 candidates (`training/train_nnue_teacher.py`).
- Automated validation: Linux/Windows compilation, move-generation and UCI/NNUE smoke tests, Android OEX build, and a color-balanced Stockfish 13 match workflow are configured for this branch.

## Still required before calling the whole list complete

1. Threat detection: add discovered-attack, fork, pin, mate-threat and hanging-piece regression suites. The current safety hint does not claim full threat understanding.
2. Sacrifice evaluation: add tactical motifs and multi-ply compensation tests; SEE alone cannot decide whether an exchange sacrifice is sound.
3. Search: audit pruning interactions and add aspiration/PVS/LMR regression positions. The engine already has alpha-beta, PVS, iterative deepening, TT, quiescence, LMR and conservative null-move pruning.
4. Endgames: add verified tablebase probing, pawn-race tests, rook endgame knowledge and fortress/draw recognition.
5. Opening book: generate and curate legal book entries from licensed PGNs, validate every move, and measure book quality. See OPENING_BOOK.md.
6. NNUE: annotate positions with Stockfish teacher scores, split by complete game, train with proper validation, compare against the classical baseline and publish only a model that wins controlled matches.
7. Bitboards and parallel search: this is a substantial architecture project. Current board representation remains 0x88 and search remains single-threaded. Do not label these complete until independent move-generation/perft and race-safety tests pass.
8. Learning and regression: keep a fixed tactical/endgame suite, save match PGNs, classify blunders, and compare builds with equal hardware, hash, time, openings and alternating colors.

## Acceptance criteria

- No legal-move or perft regressions.
- No UCI protocol regressions.
- Optional features safely fall back when no file is configured.
- NNUE is never promoted from a lower validation result.
- Benchmark reports W/D/L, score percentage, color split, crashes, illegal moves, and PGN artifacts.
- A strength claim requires repeated statistically meaningful matches; one win or one game is not enough.
