# Preparing PeriChess for Lichess

PeriChess communicates through UCI. Lichess does not run an arbitrary local executable directly: a separate bridge process receives games from the Lichess Bot API and controls the local UCI engine.

The community bridge supports UCI engines on Windows, Linux and macOS:
https://github.com/lichess-bot-devs/lichess-bot

## Files prepared in this repository

- `lichess-bot/config.yml.example`: conservative example configuration for one casual standard-chess game at a time.
- The example disables matchmaking and NNUE by default. It sets `Hash=128` and uses only casual rapid challenges while the engine is being validated.

## Local setup (Windows)

1. Build or download a verified PeriChess UCI executable. The engine executable must be named `PeriChess.exe`.
2. Download/install the lichess-bot bridge from its official repository.
3. Inside the lichess-bot folder, create an `engines` folder and copy `PeriChess.exe` into it.
4. Copy this repository's `lichess-bot/config.yml.example` into the lichess-bot folder and rename the copy to `config.yml`.
5. Create a dedicated Lichess Bot account and generate a personal OAuth token with only the `bot:play` scope. Keep it private. Do not commit it or paste it into chat.
6. Set the token in the environment variable `LICHESS_BOT_TOKEN` in the terminal session used to launch the bridge.
7. Follow the bridge's current instructions to upgrade the dedicated account to a Bot account. This is an account-level change; read Lichess's current guidance before confirming it.
8. Start the bridge from its own folder using its documented launch command.

The example configuration is intentionally limited to casual rapid challenges, one game at a time, and human challengers. Do not enable rated play or matchmaking until engine correctness, legal moves and clock handling have been independently validated.

## Engine-side readiness

Before attempting online games, verify:
1. `uci` returns the engine identity and options, ending with `uciok`.
2. `isready` returns `readyok`.
3. `position startpos` followed by `go depth 4` returns one legal `bestmove`.
4. Clock-based `go wtime ... btime ... winc ... binc ...` returns a move before the allocated time expires.
5. `stop` terminates an active search and still returns `bestmove`.
6. Special positions (castling, en passant, promotions, check evasions and draws) pass regression tests.

The current CI smoke tests cover the handshake, a short search and start-position perft. They are not a substitute for this full validation list. The 0.4.0 implementation must not be considered tournament-ready until these tests pass.

## Lichess rules and limitations

- Bot play requires a dedicated Bot account; normal accounts must not use engine assistance in games.
- Bot accounts can play challenge games, but not pools or tournaments.
- Keep the token secret and use only the `bot:play` scope.
- Start with casual challenges and low concurrency.

Official references:
- Lichess Bot API: https://lichess-org.github.io/api/#tag/bot
- Official community bridge: https://github.com/lichess-bot-devs/lichess-bot
- Bridge configuration: https://github.com/lichess-bot-devs/lichess-bot/wiki/Configure-lichess-bot
- Token instructions: https://github.com/lichess-bot-devs/lichess-bot/wiki/How-to-create-a-Lichess-OAuth-token

## Not done automatically

This repository does not create or upgrade a Lichess account, create an OAuth token, host a persistent bridge, or start online games. Those steps require the account owner's explicit actions. No token is stored in this repository.
