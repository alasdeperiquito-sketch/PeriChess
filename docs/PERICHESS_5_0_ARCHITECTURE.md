# PeriChess 5.0 — Quad-Core Intelligence and Extreme Performance

## Status

This document tracks the implementation contract and current status of the 5.0 development branch. The 4.3 branch remains untouched as the known-good baseline.

## Architecture

Four independently scheduled workers report to a coordinator:

1. **Main search worker** — authoritative iterative-deepening alpha-beta/PVS search.
2. **Parallel exploration worker** — independent Lazy-SMP-style search with a private transposition table and a distinct root seed.
3. **Tactical defense worker** — ranks root candidates using opponent-reply exposure and SEE, publishing a soft root-ordering hint.
4. **Opponent-response worker** — performs a second search with the opponent-reply forecast enabled.

The main search remains authoritative. Root hints affect ordering only; they cannot directly force the final move. The workers coordinate stop requests and aggregate node counts atomically. Their transposition tables are partitioned/private rather than concurrently mutated.

The coordinator must compare scores only when their perspective, root position, search depth and score conventions match. A specialist may request deeper verification, but must never veto a move solely from a heuristic penalty. The final move must be validated by the main search.

## Performance work

The six planned optimizations are:

- Bitboard representation and occupancy operations.
- Magic-bitboard sliding attack generation.
- Transposition-table improvements, including replacement policy and memory locality.
- Better move ordering: TT/PV move, winning captures by SEE, promotions, forcing moves, killers/history and countermoves.
- Lazy SMP parallel search with configurable worker count.
- Incremental evaluation/NNUE accumulator updates, with a classical-evaluation fallback.

Implemented status: piece bitboards are maintained incrementally; Magic Bitboards generate rook/bishop attacks; slider, knight and king move targets use bitboards; pawn move generation and mailbox board storage remain 0x88. Classical material, piece-square and phase terms are incrementally maintained in `Position` and checked against full recomputation across special positions and randomized legal play. NNUE feature gathering now iterates bitboards, but its 64-value accumulator is still recomputed per evaluation; fully incremental NNUE accumulator updates remain pending. TT replacement now considers entry age and depth, and a shared atomic root hint coordinates ordering.

## UCI controls

Implemented controls:

- `Threads` (1–4 initially; runtime default chosen conservatively).
- `Hash` (existing option).
- `ThreatAnalysis` (enable/disable root tactical forecast).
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

## Current verification and remaining work

- Implemented: four-role worker coordinator, atomic stop and aggregate node counting, private per-worker hash tables, shared root ordering hint, age/depth-aware TT replacement, 1–4 thread UCI option, bitboard/magic attack generation, incremental classical evaluation, bitboard NNUE feature gathering, tactical forecast controls and checking-move ordering.
- CI added: exhaustive magic occupancy checks, start-position and Kiwipete perft, randomized incremental-evaluation equivalence, UCI thread checks, tactical regression positions, NNUE mapping and 1–4 thread NPS runs.
- Remaining: full bitboard board-state conversion, genuinely incremental NNUE accumulators, race-detector stress coverage, device-side benchmarks and statistically useful Stockfish 13 matches.

Keep 4.3 untouched as the baseline. Do not claim a strength or speed improvement until the current CI and controlled match results support it.
