# PeriChess

Independent chess engine written in C++20, with a Windows desktop application, native Android companion app and compatibility with external chess GUIs.

## Windows desktop app

The Windows build produces a standalone `PeriChess.exe` with:
- A graphical chessboard and legal move validation.
- Human-vs-PeriChess games (the engine plays Black).
- Difficulty selection (search depth 1–8).
- New game, move list and undo controls.
- The C++ engine bundled inside the executable; no separate engine file or Python installation is required.

Download the latest `PeriChess-Windows` artifact from the [GitHub Actions build](https://github.com/alasdeperiquito-sketch/PeriChess/actions/workflows/build.yml). The executable is packaged automatically on Windows runners.

## Android app

The Android package includes a standalone PeriChess app shell and the original OEX provider for Chessis and other compatible GUIs. The current Android screen is an initial launcher/catalogue milestone; a complete in-app chessboard and game controller are still being integrated.

## Immutable engine archive

Published engine source snapshots are stored under `engines/` and must never be overwritten:
- **0.1.0:** original UCI prototype; it reports `bestmove 0000` because legal move generation did not yet exist.
- **0.2.0:** first playable engine with legal move generation, FEN and baseline alpha-beta search.
- **0.3.0:** quiescence search, iterative deepening and move ordering.

See [the engine archive](engines/README.md) and [catalogue](engines/catalog.json). Every new generation gets a new directory. Historical source files are preserved as they were published.

## Interfaces

- **UCI:** compatible with external desktop GUIs such as Cute Chess, Arena, and BanksiaGUI.
- **Windows GUI:** standalone `PeriChess.exe`.
- **Android OEX:** remains available for Chessis and other OEX-compatible GUIs.

See [Android OEX integration](docs/ANDROID-OEX.md) and [interface compatibility](docs/INTERFACES.md).

## Desktop development build

The Windows release workflow compiles the C++ engine, installs the Python GUI dependencies and packages the application with PyInstaller. For a direct engine build:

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

**Limitations:** PeriChess is an early playable engine, not a Stockfish-strength engine. It still has no transposition table, robust UCI time-management/stop handling, NNUE, or comprehensive special-position test suite. The v0.1.0 archive is a historical protocol prototype, not a playable opponent.

## Roadmap

1. Connect the selected archived binary and difficulty profile to the Android game controller.
2. Add version-vs-version matches and statistics.
3. Add automated perft tests for standard and special positions.
4. Add a transposition table and robust UCI time controls/stop handling.
5. Validate Android OEX discovery and game stability in Chessis.
