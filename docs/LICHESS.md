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
5. Check Lichess account eligibility before registering or changing any account. Lichess's current Terms require users to be at least 15 and legally able to enter a digital contract, or to have authorisation from a parent/legal guardian if younger. Multiple accounts are generally restricted, so do not create an extra account until a parent/guardian and Lichess guidance confirm that a dedicated bot account is permitted for your situation.
6. The bridge's token guide says an account that has already played games cannot be used as a bot account. Do not convert an existing personal account without checking this and understanding the consequences. Follow the current Lichess Bot account instructions only for an eligible account.
7. Once the Bot account is legitimately set up, create a personal OAuth token with only the `bot:play` scope. Store it privately in the local `config.yml` token field or in the `LICHESS_BOT_TOKEN` environment variable. Never commit it or paste it into chat.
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

- Bot play requires a Bot account; normal accounts must not use engine assistance in games.
- Lichess's Terms currently require age 15 and legal capacity to enter a digital contract, or parent/legal guardian authorisation for younger users. Check the current Terms with a parent/guardian before registering or using an account.
- Lichess generally restricts multiple accounts. Confirm that a dedicated Bot account is allowed before creating an additional account.
- Bot accounts can play challenge games, but not pools or tournaments.
- Keep the token secret and use only the `bot:play` scope.
- Start with casual challenges and low concurrency.

Official references:
- Lichess Bot API: https://lichess-org.github.io/api/#tag/bot
- Official community bridge: https://github.com/lichess-bot-devs/lichess-bot
- Bridge configuration: https://github.com/lichess-bot-devs/lichess-bot/wiki/Configure-lichess-bot
- Token instructions: https://github.com/lichess-bot-devs/lichess-bot/wiki/How-to-create-a-Lichess-OAuth-token
- Lichess Terms of Service: https://lichess.org/terms-of-service

## Not done automatically

This repository does not create or upgrade a Lichess account, create an OAuth token, host a persistent bridge, or start online games. Those steps require the account owner's explicit actions. No token is stored in this repository.
