# PeriChess Engine

## PeriChess 4.3.0 — experimental tactical-defense branch

PeriChess is an independently developed C++20 UCI/OEX chess engine. This repository focuses on the engine, search, evaluation, regression tests and offline training tools; it does not include a chess GUI.

### Search tree

The engine already uses a minimax/negamax search tree with alpha-beta pruning. PeriChess 4.1 retains iterative deepening, principal-variation search (PVS), aspiration windows, transposition-table caching, quiescence search, late-move reductions, conservative null-move pruning, killer/history ordering and MVV-LVA capture ordering. This is the tree-search approach sometimes described as a family tree: each candidate move creates a child position, the opponent's replies create grandchildren, and alpha-beta bounds prune branches that cannot change the decision.

### Evaluation upgrade

The classical evaluator now blends middlegame and endgame scores using material phase. It includes material, piece centrality/activity, pawn advancement, passed-pawn bonuses, doubled and isolated pawn penalties, bishop-pair bonuses, rook open/semi-open file bonuses, seventh-rank rook activity and a basic king-shelter/king-centralization blend. An optional PCNNUE01 evaluator can still be loaded, but the currently trained outcome-labelled network remains experimental and is not enabled by default.

These are meaningful improvements, not a claim of Stockfish-equivalent strength. The engine is still based on a 0x88 board representation and single-threaded search; a modern bitboard move generator, incremental NNUE accumulator, SIMD inference, parallel search and much stronger teacher-labelled training remain major future milestones.

### Opponent intelligence and king safety

PeriChess 4.1 added a tactical opponent-forecast pass for root candidates. It checks the opponent's legal immediate replies for profitable captures, checking moves that become mate, and newly exposed undefended pieces (including discovered attacks and fork-like threats). The forecast prioritizes safer candidates; in 4.3 its soft correction is applied at every root search depth while deeper alpha-beta search validates the line. PeriChess 4.2 also uses static-exchange evaluation (SEE) to demote materially losing captures in move ordering without pruning them, and reports NPS in standard UCI `info` lines. PeriChess 4.3 applies the opponent-reply threat penalty at every root search depth (rather than only depth one), and checks for all loose pieces after a reply, not only newly attacked pieces. This specifically targets the recurring rook-loss pattern seen in the 4.2 test games. It is a soft tactical correction, not a guarantee of avoiding every blunder.

The evaluator (including when experimental NNUE is enabled) also applies a king-safety term for attacked escape squares, missing pawn shelter, open files facing enemy rooks/queens and nearby enemy heavy pieces. This is a tactical forecast of concrete board threats, not a claim that the engine can know an opponent's hidden long-term intentions.

Regression checks: `python tests/opponent_threat_smoke.py build/perichess
python tests/tactical_exposure_regression.py build/perichess`.


## PeriChess 5.0 development

The new `perichess-5.0-quadcore` branch starts the next-generation engine work. Its architecture and acceptance gates are documented in [docs/PERICHESS_5_0_ARCHITECTURE.md](docs/PERICHESS_5_0_ARCHITECTURE.md). The design targets four cooperating workers, a central coordinator, bitboards, magic-bitboard move generation, improved transposition-table behavior, stronger move ordering, Lazy SMP, incremental evaluation and deeper tactical defense. **These are planned milestones, not implemented features yet.** The 4.3 code remains the baseline until each stage passes correctness, race-safety, UCI/OEX and controlled-match tests.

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
python tests/uci_nps_smoke.py build/perichess
python -m py_compile training/annotate_pgn_stockfish.py training/train_nnue_teacher.py training/analyze_match_blunders.py
```

CI builds Linux and Windows engines, validates trainer syntax, checks legal move generation/perft, UCI search and NNUE loading. Android CI packages the UCI/OEX engine for four ABIs.

## Learning database

The connected Supabase project was checked on 2026-12-23: `public.engine_games` contains **5,000 completed games and 325,900 stored positions**. The corpus includes Lichess standard games imported under CC0 and is available through the Learning API. This is a useful game corpus, not an opening book and not proof that the engine has learned from those positions.

Do not blindly add duplicates or treat every position as an equally good target. The new teacher pipeline can annotate licensed PGNs with local Stockfish evaluations and train a PCNNUE01 candidate with game-level train/validation separation. Example: `python training/annotate_pgn_stockfish.py --pgn games.pgn --engine ./stockfish --output training/data/teacher.jsonl --depth 12`; then `python training/train_nnue_teacher.py --input training/data/teacher.jsonl`. After a match, inspect mistakes with `python training/analyze_match_blunders.py --pgn artifacts/perichess-vs-stockfish13.pgn --engine ./stockfish --output artifacts/blunders.json --depth 12`. The generated candidate remains experimental until tactical regression tests and equal-condition matches support promotion. The current network was trained from game outcomes, which are noisy position labels, and must remain experimental.

## Android

The Android package is a UCI/OEX engine provider for Chessis, not a standalone chess GUI. Its package/application ID remains `org.perichess.oex` to preserve compatibility with existing installs. Version 4.3.0 uses versionCode 43.

## Benchmark status

A 100-game, color-balanced Stockfish 13 validation is configured at equal 2-second-per-move limits and equal 32 MiB hash. The workflow also analyzes up to 1,200 PeriChess moves with Stockfish 13 as a teacher and stores a blunder/mistake report. Results are still pending; no Elo or Stockfish-equivalence claim is made.


## Earlier PeriChess 4.0 development branch

The branch perichess-4.0-complete-roadmap integrates SEE-aware move ordering, attacked-destination safety ordering, passed-pawn king-distance terms in endgames, and an optional weighted opening-book interface. The opening book is optional and disabled by default; see docs/OPENING_BOOK.md for its format. See docs/PERI_CHESS_4_ROADMAP.md for a clear implemented-versus-pending checklist and docs/OPENING_BOOK.md for the book format.

Important: the branch is still based on the 0x88 board and single-threaded search. Bitboards, parallel search, a full tactical-motif detector, tablebase integration, and Stockfish teacher-labelled NNUE training are not yet complete. The engine must pass CI and controlled matches before any strength claim or release.
