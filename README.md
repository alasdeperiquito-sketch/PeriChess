# PeriChess Engine

## PeriChess 4.1.0 — experimental strength branch

PeriChess is an independently developed C++20 UCI/OEX chess engine. This repository focuses on the engine, search, evaluation, regression tests and offline training tools; it does not include a chess GUI.

### Search tree

The engine already uses a minimax/negamax search tree with alpha-beta pruning. PeriChess 4.1 retains iterative deepening, principal-variation search (PVS), aspiration windows, transposition-table caching, quiescence search, late-move reductions, conservative null-move pruning, killer/history ordering and MVV-LVA capture ordering. This is the tree-search approach sometimes described as a family tree: each candidate move creates a child position, the opponent's replies create grandchildren, and alpha-beta bounds prune branches that cannot change the decision.

### Evaluation upgrade

The classical evaluator now blends middlegame and endgame scores using material phase. It includes material, piece centrality/activity, pawn advancement, passed-pawn bonuses, doubled and isolated pawn penalties, bishop-pair bonuses, rook open/semi-open file bonuses, seventh-rank rook activity and a basic king-shelter/king-centralization blend. An optional PCNNUE01 evaluator can still be loaded, but the currently trained outcome-labelled network remains experimental and is not enabled by default.

These are meaningful improvements, not a claim of Stockfish-equivalent strength. The engine is still based on a 0x88 board representation and single-threaded search; a modern bitboard move generator, incremental NNUE accumulator, SIMD inference, parallel search and much stronger teacher-labelled training remain major future milestones.

### Opponent intelligence and king safety

PeriChess 4.1 adds a tactical opponent-forecast pass for root candidates. It checks the opponent's legal immediate replies for profitable captures, checking moves that become mate, and newly exposed undefended pieces (including discovered attacks and fork-like threats). The forecast prioritizes safer candidates and adds a first-iteration safety correction; deeper alpha-beta search remains responsible for validating the move.

The evaluator (including when experimental NNUE is enabled) also applies a king-safety term for attacked escape squares, missing pawn shelter, open files facing enemy rooks/queens and nearby enemy heavy pieces. This is a tactical forecast of concrete board threats, not a claim that the engine can know an opponent's hidden long-term intentions.

Regression checks: `python tests/opponent_threat_smoke.py build/perichess`.

## Build

Requirements: CMake 3.20+ and a C++20 compiler.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```

The executable is `build/perichess` (Linux/macOS) or `build/Release/perichess.exe` (Windows).

## UCI options

- `Hash`: transposition table allocation in MiB (1–2048).
- `UseNNUE`: enable a successfully loaded PeriChess PCNNUE01 network.
- `EvalFile`: path to a compatible `.nnue` file.
- `Clear Hash`: clear the persistent transposition table.
- `OwnBook`: enable the optional weighted opening book.
- `BookFile`: load a weighted opening book text file.

Without a valid NNUE file, the engine uses the new classical evaluator.

## Tests

```bash
python tests/perft_smoke.py build/perichess
python tests/uci_smoke.py build/perichess
python tests/nnue_smoke.py build/perichess
python tests/book_smoke.py build/perichess
python tests/opponent_threat_smoke.py build/perichess
python -m py_compile training/annotate_pgn_stockfish.py training/train_nnue_teacher.py training/analyze_match_blunders.py
```

CI builds Linux and Windows engines, validates trainer syntax, checks legal move generation/perft, UCI search and NNUE loading. Android CI packages the UCI/OEX engine for four ABIs.

## Learning database

The connected Supabase project was checked on 2026-12-23: `public.engine_games` contains **5,000 completed games and 325,900 stored positions**. The corpus includes Lichess standard games imported under CC0 and is available through the Learning API. This is a useful game corpus, not an opening book and not proof that the engine has learned from those positions.

Do not blindly add duplicates or treat every position as an equally good target. The new teacher pipeline can annotate licensed PGNs with local Stockfish evaluations and train a PCNNUE01 candidate with game-level train/validation separation. Example: `python training/annotate_pgn_stockfish.py --pgn games.pgn --engine ./stockfish --output training/data/teacher.jsonl --depth 12`; then `python training/train_nnue_teacher.py --input training/data/teacher.jsonl`. After a match, inspect mistakes with `python training/analyze_match_blunders.py --pgn artifacts/perichess-vs-stockfish13.pgn --engine ./stockfish --output artifacts/blunders.json --depth 12`. The generated candidate remains experimental until tactical regression tests and equal-condition matches support promotion. The current network was trained from game outcomes, which are noisy position labels, and must remain experimental.

## Android

The Android package is a UCI/OEX engine provider for Chessis, not a standalone chess GUI. Its package/application ID remains `org.perichess.oex` to preserve compatibility with existing installs. Version 4.1.0 uses versionCode 41.

## Benchmark status

A 40-game, color-balanced Stockfish 13 benchmark is configured at equal 2-second-per-move limits and equal 32 MiB hash. Until that run completes and the PGNs are reviewed, no Elo or Stockfish-equivalence claim is made.


## PeriChess 4.0 development branch

The branch perichess-4.0-complete-roadmap integrates SEE-aware move ordering, attacked-destination safety ordering, passed-pawn king-distance terms in endgames, and an optional weighted opening-book interface. The opening book is optional and disabled by default; see docs/OPENING_BOOK.md for its format. See docs/PERI_CHESS_4_ROADMAP.md for a clear implemented-versus-pending checklist and docs/OPENING_BOOK.md for the book format.

Important: the branch is still based on the 0x88 board and single-threaded search. Bitboards, parallel search, a full tactical-motif detector, tablebase integration, and Stockfish teacher-labelled NNUE training are not yet complete. The engine must pass CI and controlled matches before any strength claim or release.
