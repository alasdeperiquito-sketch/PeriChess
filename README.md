# PeriChess

Independent chess engine written in C++20, with a Windows desktop application, native Android companion app and UCI/OEX compatibility.

## Windows application

The Windows release includes a graphical chessboard with distinct piece styling, legal-move hints, last-move highlights, human-vs-engine play, difficulty levels 1–8, move list, undo and contextual move explanations for development, central control, captures, castling, check and hanging pieces. The header includes the PeriChess knight emblem. Coaching comments are heuristic descriptions, not deep engine evaluations. The **Versiones** window is an engine archive with descriptions and source/commit links for every preserved engine generation (v0.1.0, v0.2.0 and v0.3.0). App release numbers (0.4.x) are separate from engine version numbers.

Download **PeriChess-Installer** from the [GitHub Actions build](https://github.com/alasdeperiquito-sketch/PeriChess/actions/workflows/build.yml). Run `PeriChess-Setup.exe` to install PeriChess in Program Files, create Start Menu and optional desktop shortcuts, and register a Windows uninstaller. The portable `PeriChess.exe` is also published separately.

## Android app

The Android package includes a standalone PeriChess app shell and the original OEX provider for Chessis and other compatible GUIs. The current Android screen is an initial launcher/catalogue milestone; a complete in-app chessboard and game controller are still being integrated.

## Engine archive

Published source snapshots under `engines/` are immutable: v0.1.0 is the original UCI prototype, v0.2.0 the first playable engine, and v0.3.0 adds quiescence search, iterative deepening and move ordering. Historical source files are preserved as published.

## Current limitations

PeriChess is an early playable engine, not Stockfish strength. It has no transposition table, robust UCI time management, NNUE or comprehensive special-position test suite. GUI coaching comments are heuristic descriptions rather than engine-evaluated annotations.
