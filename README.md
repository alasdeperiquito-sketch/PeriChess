# PeriChess Engine

## Engine 1.0.0 (experimental)

The 1.0.0 development generation adds Principal Variation Search (PVS): after the first move at a node, later moves are searched with a null window and re-searched at full width only when they improve alpha. This can reduce search work in well-ordered positions. The engine retains iterative deepening, alpha-beta, quiescence, transposition-table bounds, move ordering, repetition tracking and UCI support. PVS is a search-efficiency improvement, not proof of a particular playing strength.

**Strength status:** this build has not yet been validated in a statistically meaningful match against Stockfish 13. It must pass perft/UCI regression tests and a match suite before being described as stronger. The current NNUE trainer is experimental and its weights are not automatically integrated into the engine.

**Opening data:** no large opening database is bundled in this release yet. The next data milestone is a compact opening book generated from appropriately licensed public opening data, with provenance and license retained. Training positions and opening-book moves are separate datasets and must not be conflated.


PeriChess is an independently developed chess engine written in C++20. This repository branch is focused on engine development: move generation, search, evaluation, UCI compatibility, testing and training tools. It does not require a graphical interface.

## Historical engine 0.4.0 (experimental)

The current engine includes:
- 0x88 board representation and legal move generation.
- UCI protocol with asynchronous search, `stop`, `isready`, depth and clock-based search limits.
- Zobrist position hashing and a transposition table.
- Iterative deepening, alpha-beta negamax and quiescence search.
- Capture/promotion ordering, killer moves and history heuristic.
- Fifty-move draw handling.
- Classical material/positional evaluation.
- Optional PeriChess-owned `PCNNUE01` network inference, with classical fallback.

This is an experimental milestone, not yet a tournament-proven release. It does not yet include a complete repetition history, bitboard move generation, parallel search, an opening book, tablebases or an incremental NNUE accumulator. Do not infer playing strength from search depth or a GUI's estimated Elo.

## Build

Requirements: CMake 3.20+ and a C++20 compiler.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```

The executable is `build/perichess` (Linux/macOS) or `build/Release/perichess.exe` (Windows).

## UCI options

- `Hash`: transposition table allocation in MiB (1–2048).
- `UseNNUE`: enable the loaded PeriChess NNUE network.
- `EvalFile`: path to a compatible `.nnue` file in the documented `PCNNUE01` format.

Without a valid NNUE file, the engine uses its classical evaluator.

## Tests

```bash
python tests/perft_smoke.py build/perichess
python tests/uci_smoke.py build/perichess
```

CI builds on Windows and Ubuntu, checks trainer syntax, verifies start-position perft through depth 4, and runs a UCI search smoke test.

## PeriChess learning pipeline

Render hosts the Learning API and keeps the Supabase service-role key server-side. Export one completed game from Chessis as PGN and upload it with `py training/upload_game.py partida.pgn --opponent Chessis`. The uploader asks for Render's `INGEST_API_TOKEN`; the API stores the PGN and extracted FEN/move positions in `public.engine_games`. The NNUE trainer defaults to data from PeriChess 1.0.0; use `--engine-version all` for all versions. Training is offline and does not change the live engine automatically.

## Original NNUE training

See [training/NNUE.md](training/NNUE.md). Training is offline and experimental. The trainer needs completed games and exports weights; it does not update a running engine automatically.

## Lichess preparation

PeriChess speaks UCI, so it is designed to be used with a UCI-to-Lichess bot bridge. See [docs/LICHESS.md](docs/LICHESS.md). Actual online bot deployment, account setup and live-game validation are separate steps and are not enabled by this repository build.

## Historical engines

The `engines/` directory preserves earlier engine source snapshots. New engine work is kept separate from those historical versions.
