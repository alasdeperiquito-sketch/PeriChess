# PeriChess

Independent chess engine written in C++20, designed to work with external chess GUIs rather than ship its own chessboard interface.

## Interfaces

- **UCI:** primary protocol for compatible desktop GUIs such as Cute Chess, Arena, and BanksiaGUI.
- **Android OEX:** headless Android package for Chessis and other OEX-compatible GUIs. The GUI owns the board, game controls, and analysis display.
- **XBoard/WinBoard:** planned adapter.

See [Android OEX integration](docs/ANDROID-OEX.md) and [interface compatibility](docs/INTERFACES.md).

## Desktop build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
```

## Current status: v0.3.0 search improvements

Implemented in the current development build:

- 0x88 board representation and FEN position loading.
- Legal move generation, including check filtering, castling, en passant, and promotions.
- UCI `position` handling for `startpos` and FEN, including move lists.
- Material/positional evaluation and negamax alpha-beta search.
- Quiescence search to extend tactical capture sequences and avoid many horizon-effect blunders.
- Iterative deepening and capture/promotion move ordering.
- UCI `go depth N` and legal `bestmove` output.
- A `--perft N` diagnostic mode.

Local start-position perft checks match the known node totals through depth 4: 20, 400, 8,902, and 197,281. Desktop CI and the Android APK build are being checked for this commit.

**Limitations:** this is an early playable engine, not a Stockfish-strength engine. It still has no transposition table, reliable time-management/stop handling, NNUE, or comprehensive special-position test suite. Quiescence has a safety ply cap. The new search changes must pass CI and be tested in Chessis before the APK is considered ready. Android OEX launch and game stability still need to be verified in Chessis.

## Roadmap

1. Add automated perft tests for standard and special positions.
2. Add a transposition table and robust UCI time controls/stop handling.
3. Validate Android OEX discovery and process launch in Chessis.
4. Add XBoard/WinBoard adapter.
5. Train and integrate NNUE evaluation.
