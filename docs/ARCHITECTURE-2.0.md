# PeriChess Architecture 2.0

## Purpose
Build an independently implemented, modular UCI chess engine while preserving published v0.1.0-v0.3.0 source snapshots. This branch is experimental; do not replace the default branch until correctness and strength tests pass.

## Audit of the current engine
The current v0.3.0 implementation is concentrated in src/main.cpp and uses:
- 0x88 mailbox board representation.
- Legal move generation with check filtering.
- FEN parsing and UCI move application.
- Negamax with alpha-beta pruning.
- Quiescence search, iterative deepening and basic capture ordering.
- A simple handcrafted material/positional evaluator.

Confirmed gaps:
- No transposition table; the UCI Hash option is currently only advertised.
- No Zobrist position keys.
- No bitboard representation.
- No killer/history heuristics or principal-variation table.
- No real UCI time management or asynchronous stop handling.
- No multithreaded search.
- No opening book.
- No NNUE evaluator, network format, trainer or bundled weights.
- Existing tests are insufficient for special positions and search correctness.

## Target module layout
src/
  core/ (types, position, moves, move generation, attacks, Zobrist hashing)
  search/ (search, transposition table, move ordering, time management)
  eval/ (evaluator, classical evaluation, nnue network and accumulator)
  book/ (opening book)
  uci/ (UCI protocol)
  main.cpp
tests/ (perft, positions, search)
training/ (original NNUE training tools and documentation)

## Implementation sequence
1. Safety baseline: preserve v0.3.0, establish perft and UCI regression tests, and make this experimental branch build independently.
2. Modular core: extract position, move, move generation and attack logic into translation units without changing behavior.
3. Search foundations: implement Zobrist hashing, a correctly sized transposition table, PV/killer/history ordering, iterative deepening improvements and robust UCI time/stop handling.
4. Representation and speed: add bitboards behind tested interfaces; benchmark before replacing 0x88.
5. Evaluation: retain a classical evaluator as fallback and add native NNUE inference with a documented, versioned weights format.
6. Training pipeline: create original training tooling and data-generation/evaluation workflows. Training is separate from the playing engine.
7. Opening book and parallel search: implement independently and test correctness.
8. Validation and release: perft suites, tactical/strategic position suites, UCI GUI compatibility, self-play matches and statistical strength testing.
9. Lichess: only after a stable UCI release, connect it through the official Lichess bot workflow.

## Correctness gates
- Preserve immutable historical engine snapshots.
- Initial-position perft: depth 1 = 20, depth 2 = 400, depth 3 = 8902, depth 4 = 197281.
- Add known special-position perft cases before changing move generation.
- Validate castling, en passant, promotions, check evasions, repetition and fifty-move handling.
- Never claim NNUE strength or Elo without measured match results.
- Keep a working classical-evaluation fallback when NNUE weights are absent or invalid.

## NNUE design principles
The network architecture, feature mapping, inference code, trainer and weights format will be PeriChess-owned implementations. The first milestone is a small, auditable CPU inference network; optimize only after numerical tests and profiling. Do not silently load third-party network weights.