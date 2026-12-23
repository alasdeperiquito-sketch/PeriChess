# PeriChess NNUE training (experimental v1)

This folder contains PeriChess-owned training code and a matching C++ inference loader. It does not use Stockfish code or third-party evaluation weights.

## Data flow

1. Completed PGN games are stored in Supabase by the Learning API.
2. The authenticated endpoint `GET /v1/training/dataset` returns game outcomes and FEN positions.
3. `train_nnue.py` downloads the dataset and creates labels from the final result.
4. Games, not individual positions, are split between training and validation to reduce leakage.
5. The trainer exports the best validation checkpoint to a `.nnue` file.
6. In PeriChess, set `EvalFile` to that file and then set `UseNNUE=true`.

Unfinished games (result `*`) are excluded. The default minimum is 10 completed games
and 500 labelled positions. These are only minimums for an experiment, not evidence that
the network is strong or ready for competitive play.

## Automatic folder collection

If Chessis exports PGNs into a folder on your computer, the watcher can upload each completed PGN once. Create a folder first, then run:

```powershell
py -m pip install -r training/upload_requirements.txt
py training/watch_games.py .\\PeriChessGames
```

Keep that terminal open. Every 10 seconds it checks for stable `.pgn` files, uploads completed games, and records their SHA-256 hashes in `.perichess_uploaded.json` so the same file is not uploaded again. Stop it with Ctrl+C. The watcher labels uploaded games with the selected engine version (default 1.0.0); only use that label for games actually played by that version. Chessis must still export or save the PGN into this folder—the UCI protocol itself does not provide the final result to the engine.

To upload one file manually instead, use `training/upload_game.py` as described below.

## Upload completed games from Chessis

The UCI engine does not receive the final game result from the GUI. Export a completed game as one PGN file, then run this from the repository root:

```powershell
py -m pip install -r training/upload_requirements.txt
py training/upload_game.py .\\partida.pgn --opponent Chessis
```

The uploader prompts for Render's `INGEST_API_TOKEN` and posts the game to `/v1/games`. The API validates the PGN, extracts each position and stores the game and positions in Supabase. It never exposes the Supabase service-role key. A 401 means the entered token does not exactly match the Render environment variable.

The trainer reads the authenticated dataset endpoint. Its default is `all`, so it includes imported Lichess CC0 games and PeriChess games. Use `--engine-version 1.0.0` only when you specifically want games played by PeriChess 1.0.0.

## Install and run (Windows PowerShell)

From the repository root:

```powershell
py -m pip install -r training/requirements.txt
py training/train_nnue.py --engine-version all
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

Payload order, row-major:
1. Embedding weights: [768, 64]
2. Hidden layer weights: [32, 64]
3. Hidden layer bias: [32]
4. Output weights: [1, 32]
5. Output bias: [1]

Features are relative to the side to move: own P/N/B/R/Q/K are indices 0..5,
opposing P/N/B/R/Q/K are 6..11, each with 64 squares. For Black to move, ranks are mirrored.
The output is tanh-scaled to [-1, +1] and converted to centipawns by the engine.

## Limitations

- This compact sparse-feature network is not Stockfish's HalfKP architecture and makes no claim of comparable strength.
- Final game outcomes copied to every position are noisy training targets.
- C++ inference currently recomputes the feature accumulator from the board; incremental accumulator updates are not implemented.
- Validate candidate weights in fixed tactical tests and statistically meaningful self-play. Never promote a model solely because training loss decreased.
