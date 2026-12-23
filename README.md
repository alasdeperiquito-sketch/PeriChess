# PeriChess Engine

## Engine 2.2.0 (development preview)

PeriChess is an independently developed C++20 chess engine. This branch focuses on the engine only: legal move generation, UCI, search, evaluation, regression tests and offline training tools. It does not include a graphical interface.

The 2.2.0 development preview builds on 2.1. It improves tactical move ordering with MVV-LVA (most-valuable-victim, least-valuable-attacker), prioritizes promotions including promotion captures, and retains transposition-table ordering, killers, history heuristics, PVS, aspiration windows, LMR, null-move pruning and quiescence. The engine already uses minimax with alpha-beta pruning; this release improves which branches are examined first, rather than claiming to enumerate every legal continuation in under one second. These are independent search techniques; they do not make PeriChess equivalent to Stockfish or prove a particular playing strength.

**Release status:** development preview. PeriChess has not yet passed a statistically meaningful strength test against Stockfish 13. Null-move pruning and all new search changes remain experimental pending tactical/endgame regression tests and equal-time matches. The Android package is a UCI/OEX engine provider, not a game interface. Passing build and smoke tests is necessary, but not sufficient, for a stable release.

## Build

Requirements: CMake 3.20+ and a C++20 compiler.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
```

The executable is `build/perichess` (Linux/macOS) or `build/Release/perichess.exe` (Windows).

## UCI options

- `Hash`: transposition table allocation in MiB (1–2048).
- `UseNNUE`: enable the loaded PeriChess PCNNUE01 network.
- `EvalFile`: path to a compatible `.nnue` file.\n- `Clear Hash`: clear the persistent transposition table.

Without a valid NNUE file, the engine uses its classical evaluator. NNUE inference is optional; the network weights must be trained separately and validated before use.

## Tests

```bash
python tests/perft_smoke.py build/perichess
python tests/uci_smoke.py build/perichess
python tests/nnue_smoke.py build/perichess
```

CI builds on Windows and Ubuntu, checks Python trainer syntax, verifies start-position perft through depth 4, runs a UCI search smoke test, and checks PCNNUE01 loading and feature mapping for both sides to move.

## Learning pipeline and data

Render hosts the Learning API and keeps the Supabase service-role key server-side. Completed PGNs can be uploaded with `training/upload_game.py`; the API stores each game and its extracted FEN/move positions in `public.engine_games`.

The repository includes a bounded Lichess standard-games CC0 import. The initial import contains 1,000 completed games and 61,169 positions. These are stored training examples, not an opening book and not evidence that the engine has learned from them.

## Experimental NNUE training

See [training/NNUE.md](training/NNUE.md). The trainer defaults to all completed games, including the Lichess CC0 corpus. A GitHub Actions workflow can train a candidate network and publish it as an artifact. Training is offline: it does not silently replace the live engine, Windows executable or Android OEX package. A candidate model must pass inference checks and playing-strength evaluation before promotion.

The currently published network remains experimental and outcome-trained; it is not enabled by default. It is not Stockfish's HalfKP architecture, and its validation loss previously worsened during training. No strength claim is made.

## Lichess

PeriChess speaks UCI and is designed to work with a UCI-to-Lichess bot bridge. See [docs/LICHESS.md](docs/LICHESS.md). Online bot deployment and live-game validation are separate steps.

## Historical engines

The `engines/` directory preserves earlier engine source snapshots. New engine work is kept separate from those historical versions.
