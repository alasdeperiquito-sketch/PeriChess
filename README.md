# PeriChess

Independent hybrid chess engine written in C++20.

## Interface compatibility

PeriChess uses the **Universal Chess Interface (UCI)** protocol as its primary
interface. UCI is supported by many chess GUIs and clients, including Cute Chess,
Arena, BanksiaGUI, and other UCI-compatible applications. The GUI launches the
engine and communicates with it through standard input/output, so PeriChess is
not tied to a particular graphical interface.

An XBoard/WinBoard compatibility adapter is planned after the core chess
implementation. UCI is the first priority because it provides broad
interoperability.

## Build

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
```

## Current status: v0.1.0 foundation

- C++20 and CMake project structure.
- Initial UCI handshake: `uci`, `isready`, `ucinewgame`, `go`, `stop`, `quit`.
- Windows and Linux CI build workflow.
- FEN parsing, legal move generation, evaluation, and search are not implemented
  yet. Until then, `go` safely returns `bestmove 0000`; this is a protocol
  scaffold, not yet a playable engine.

## Roadmap

1. Board representation, FEN parser, and legal move generation.
2. UCI position handling and perft tests.
3. Alpha-beta search and baseline evaluation.
4. XBoard/WinBoard adapter.
5. NNUE evaluation and Android ARM64 builds.
