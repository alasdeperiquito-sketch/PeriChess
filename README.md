# PeriChess

Independent chess engine written in C++20, with a native Android companion app and compatibility with external chess GUIs.

## Android app

The Android package now includes a standalone PeriChess app shell with:
- A dark interface for selecting archived PeriChess engine generations.
- Seven difficulty profiles.
- Local persistence of the selected version and difficulty.
- The original OEX provider remains available for Chessis and other compatible GUIs.

The first UI milestone is the engine library and settings screen. In-app legal move handling, game sessions, and version-vs-version matches are still being integrated; the selector does not yet launch a playable game.

## Immutable engine archive

Published engine source snapshots are stored under `engines/` and must never be overwritten:
- **0.1.0:** original UCI prototype; it reports `bestmove 0000` because legal move generation did not yet exist.
- **0.2.0:** first playable engine with legal move generation, FEN and baseline alpha-beta search.
- **0.3.0:** quiescence search, iterative deepening and move ordering.

See [the engine archive](engines/README.md) and [catalogue](engines/catalog.json). Every new generation gets a new directory. Historical source files are preserved as they were published.

## Interfaces

- **UCI:** primary protocol for compatible desktop GUIs such as Cute Chess, Arena, and BanksiaGUI.
- **Android OEX:** remains available for Chessis and other OEX-compatible GUIs.
- **Standalone Android UI:** engine library and difficulty selection are now included.
- **XBoard/WinBoard:** planned adapter.

See [Android OEX integration](docs/ANDROID-OEX.md) and [interface compatibility](docs/INTERFACES.md).

## Desktop build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
```

To build a historical source snapshot:

```sh
cmake -S . -B build-v020 -DPERICHESS_SOURCE=engines/v0.2.0/main.cpp
cmake --build build-v020 --parallel
```

## Current engine status: v0.3.0

Implemented:
- 0x88 board representation and FEN position loading.
- Legal move generation, including check filtering, castling, en passant, and promotions.
- UCI `position` handling for `startpos` and FEN, including move lists.
- Material/positional evaluation and negamax alpha-beta search.
- Quiescence search, iterative deepening and capture/promotion move ordering.
- UCI `go depth N` and legal `bestmove` output.
- A `--perft N` diagnostic mode.

Start-position perft checks match known node totals through depth 4: 20, 400, 8,902, and 197,281.

**Limitations:** PeriChess is an early playable engine, not a Stockfish-strength engine. It still has no transposition table, robust UCI time-management/stop handling, NNUE, or comprehensive special-position test suite. The v0.1.0 archive is a historical protocol prototype, not a playable opponent. The app UI milestone is not yet a complete chess game.

## Roadmap

1. Connect the selected archived binary and difficulty profile to the app's game controller.
2. Implement the native chessboard, legal player moves, game history and saved matches.
3. Add version-vs-version matches and statistics.
4. Add automated perft tests for standard and special positions.
5. Add a transposition table and robust UCI time controls/stop handling.
6. Validate Android OEX discovery and game stability in Chessis.
