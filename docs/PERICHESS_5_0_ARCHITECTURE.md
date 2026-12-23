# PeriChess 5.0 — Quad-Core Intelligence and Extreme Performance

## Status

This document is the implementation contract for the 5.0 development branch. It is not a claim that the features below are already implemented. The 4.3 engine remains the known-good baseline.

## Architecture

Four independently scheduled workers report to a coordinator:

1. **Main search worker** — authoritative iterative-deepening alpha-beta/PVS search.
2. **Parallel exploration worker** — Lazy-SMP-style search of the same root with independent search heuristics and a safely shared or partitioned transposition table.
3. **Tactical defense worker** — checks, checkmates, hanging pieces, SEE, forks, pins, discovered attacks, open lines and king exposure.
4. **Opponent-response worker** — examines candidate moves and the opponent's legal replies, then identifies forcing continuations and defensive resources.

The coordinator must compare scores only when their perspective, root position, search depth and score conventions match. A specialist may request deeper verification, but must never veto a move solely from a heuristic penalty. The final move must be validated by the main search.

## Performance work

The six planned optimizations are:

- Bitboard representation and occupancy operations.
- Magic-bitboard sliding attack generation.
- Transposition-table improvements, including replacement policy and memory locality.
- Better move ordering: TT/PV move, winning captures by SEE, promotions, forcing moves, killers/history and countermoves.
- Lazy SMP parallel search with configurable worker count.
- Incremental evaluation/NNUE accumulator updates, with a classical-evaluation fallback.

These are substantial changes. The 0x88 move generator cannot be described as converted until bitboard move generation is implemented and validated against perft. Incremental evaluation cannot be claimed until make/unmake updates and full-recalculation equivalence tests pass.

## UCI controls

Planned controls:

- `Threads` (1–4 initially; runtime default chosen conservatively).
- `Hash` (existing option).
- `ThreatAnalysis` (enable/disable tactical specialist).
- `Clear Hash` (existing option).

OEX package/application ID must remain `org.perichess.oex`. Android builds must retain arm64-v8a, armeabi-v7a, x86 and x86_64. No chess GUI is part of this project.

## Tactical regression positions

The following user-provided games are mandatory regression sources:

- PeriChess 4.3.0 vs Stockfish 13, 2026-12-23, opening A06: the sequence ending in `17. dxe3 Qxd1` exposes the queen along the d-file, followed by a king-safety collapse.
- PeriChess 4.3.0 vs Stockfish 13, 2026-12-23, opening A06: `15...Nc2+` creates a forcing check and attacks the rook on a3; the engine must evaluate both check evasions and the attacked rook.

Tests should replay complete legal positions and assert that the engine does not choose a move allowing an immediate forced material loss or mate when a materially safer alternative exists. Avoid brittle tests that demand one exact move when several moves are equally sound.

## Acceptance gates

1. Perft agrees with established reference counts before and after the move-generator migration.
2. UCI protocol, stop handling, time controls and OEX loading remain correct.
3. ThreadSanitizer or equivalent stress tests show no data races in shared search state.
4. Benchmarks report NPS for 1, 2, 3 and 4 workers on identical positions and hardware; include median and spread, not just peak NPS.
5. Tactical suite includes the 4.2/4.3 failure positions and standard tactical motifs.
6. Match testing uses equal hardware, time, hash and color balance against the same Stockfish 13 binary.
7. No strength or speed improvement is claimed until measured results support it.

## Rollout

Implement in small verified stages. Keep 4.3 untouched as the baseline. Do not enable experimental parallel/tactical features by default until correctness and performance tests pass.
