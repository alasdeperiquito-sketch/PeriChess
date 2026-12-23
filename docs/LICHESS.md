# Preparing PeriChess for Lichess

PeriChess communicates through UCI. Lichess does not run an arbitrary local executable directly: the usual arrangement is a separate bridge process that receives games from the Lichess Bot API and controls a local UCI engine.

The community-maintained `lichess-bot` bridge supports UCI engines and documents the required setup:
https://github.com/lichess-bot-devs/lichess-bot

## Integration shape

```text
Lichess Bot API
      |
lichess-bot bridge
      |
UCI stdin/stdout
      |
PeriChess.exe (Windows) or perichess (Linux)
```

Configure the bridge's engine section to launch the PeriChess executable and select the UCI protocol. Keep the executable available at a stable path on the machine running the bridge.

## Engine-side readiness

Before attempting online games, verify:
1. `uci` returns the engine identity and options, ending with `uciok`.
2. `isready` returns `readyok`.
3. `position startpos` followed by `go depth 4` returns one legal `bestmove`.
4. Clock-based `go wtime ... btime ... winc ... binc ...` returns a move before the allocated time expires.
5. `stop` terminates an active search and still returns `bestmove`.
6. Special positions (castling, en passant, promotions, check evasions and draws) pass regression tests.

The CI smoke tests cover the handshake, a short search and start-position perft. They are not a substitute for the complete validation list above.

## Lichess account and safety notes

- Bot play requires a dedicated Lichess Bot account; normal accounts must not use engine assistance in games.
- The Lichess API documentation says bot accounts can play challenge games, while pools and tournaments are not available to bots.
- Start with casual challenges and low concurrency while validating the bridge and engine.
- Use only the minimum required API token scope, keep the token outside the repository, and never paste it into source code, issues or chat.
- Upgrading an account to a Bot account is an account-level change. Read the current Lichess and bridge documentation carefully before doing it.

Official references:
- Lichess Bot API: https://lichess-org.github.io/api/#tag/bot
- Officially listed Python bridge: https://github.com/lichess-bot-devs/lichess-bot

## Not yet done by this repository

This branch does not create a Lichess account, store a Lichess token, host a persistent bridge, or start online games. Those are deployment steps after engine correctness and clock handling are validated.
