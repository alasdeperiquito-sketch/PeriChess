# PeriChess

Independent chess engine written in C++20, designed to work with external chess GUIs rather than ship its own chessboard interface.

## Interfaces

- **UCI:** primary desktop protocol for compatible GUIs such as Cute Chess, Arena, and BanksiaGUI.
- **Android OEX:** a headless Android package is being prepared for Chessis and other OEX-compatible GUIs. The GUI owns the board, game controls, and analysis display.
- **XBoard/WinBoard:** planned adapter after UCI and the chess core are stable.

See [Android OEX integration](docs/ANDROID-OEX.md) and [interface compatibility](docs/INTERFACES.md).

## Desktop build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
```

## Current status: v0.1.0 foundation

- C++20 and CMake project structure.
- Initial UCI handshake.
- Windows and Linux CI build workflow.
- Android OEX packaging project and NDK workflow for arm64-v8a, armeabi-v7a, x86_64, and x86.

**Important:** this is still an early protocol scaffold, not a playable chess engine. FEN parsing, legal move generation, evaluation, and search are not implemented yet; `go` currently returns `bestmove 0000`. The Android package is a compatibility foundation and must not be treated as a finished playable release.

## Roadmap

1. Board representation, FEN parser, and legal move generation.
2. UCI position handling and perft tests.
3. Alpha-beta search and baseline evaluation.
4. Verify Android OEX discovery and process launch in Chessis.
5. XBoard/WinBoard adapter.
6. NNUE evaluation and tuning.
