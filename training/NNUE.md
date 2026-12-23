# PeriChess NNUE training (experimental v1)

This folder contains PeriChess-owned training code. It does not use Stockfish code,
Stockfish network weights, or third-party evaluation weights.

## Data flow

1. Completed PGN games are stored in Supabase by the Learning API.
2. The authenticated endpoint `GET /v1/training/dataset` returns game outcomes and FEN positions.
3. `train_nnue.py` downloads the dataset and creates labels from the final result.
4. Games, not individual positions, are split between training and validation to reduce leakage.
5. The trainer exports the best validation checkpoint to a versioned `.nnue` file.

Unfinished games (result `*`) are excluded. The default minimum is 10 completed games
and 500 labelled positions. These are only a minimum for an experiment, not evidence
that the network is strong or ready for play.

## Install and run (Windows PowerShell)

From the repository root:

```powershell
py -m pip install -r training/requirements.txt
py training/train_nnue.py --engine-version 0.3.0
```

The script asks for the same `INGEST_API_TOKEN` used by the Learning API. It is sent
only to the PeriChess Learning API over HTTPS. Do not commit the token or put it in source.

Optional settings:

```powershell
py training/train_nnue.py --epochs 30 --min-games 20 --min-positions 2000
```

## Model format: PCNNUE01

All numeric values are little-endian float32. The 24-byte header is:

- 8 bytes: ASCII magic `PCNNUE01`
- uint32 version (1)
- uint32 feature count (768)
- uint32 accumulator width (64)
- uint32 hidden width (32)

The payload follows in this exact order, row-major:

1. Embedding weights: [768, 64]
2. Hidden layer weights: [32, 64]
3. Hidden layer bias: [32]
4. Output weights: [1, 32]
5. Output bias: [1]

The feature accumulator sums one embedding row per piece. Features are relative to the
side to move: own P/N/B/R/Q/K are indices 0..5, opposing P/N/B/R/Q/K are 6..11;
each group has 64 squares. For Black to move, ranks are mirrored.

The output is tanh-scaled to [-1, +1], from the side-to-move perspective.

## Important limitations

- This first network is a compact sparse-feature NNUE-style evaluator, not a claim of
  Stockfish-equivalent HalfKP architecture or playing strength.
- Training targets are final game outcomes copied to positions. They are noisy and do
  not replace high-quality search evaluations or deeper analysis labels.
- The C++ inference loader, incremental accumulator updates, and UCI option are not
  implemented yet. The generated file is an experimental artifact only.
- Never replace the current evaluator based only on training loss. Compare the candidate
  against the baseline using fixed tactical tests and statistically meaningful self-play.
