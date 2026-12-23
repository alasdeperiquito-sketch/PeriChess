# Android OEX package

PeriChess does not implement a chess GUI. This Android application is only a
headless Open Exchange (OEX) provider so compatible chess GUIs can discover
and launch the engine.

## Integration contract

- Discovery action: `intent.chess.provider.ENGINE`
- Metadata key: `chess.provider.engine.authority`
- Provider authority: `org.perichess.oex.EngineProvider`
- Engine filename: `libperichess.so`
- Engine protocol: UCI over stdin/stdout
- Supported ABIs in CI: arm64-v8a, armeabi-v7a, x86_64, x86

The OEX provider exposes the ABI-specific executable from Android's native
library directory. The GUI owns the board, game controls, analysis display,
and all chess interaction.

## Build

The GitHub Actions workflow cross-compiles the C++ engine for Android with
the Android NDK, places each executable in the matching `jniLibs/<abi>`
directory, and packages the OEX APK.

## Current limitation

The current C++ program is only a UCI protocol scaffold. It correctly answers
the UCI and readiness handshakes, but it does not yet generate legal moves or
search positions; `go` currently returns `bestmove 0000`. The OEX package
must not be considered a playable release until board logic and search are
implemented and tested on-device.
