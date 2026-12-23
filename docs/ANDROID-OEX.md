# PeriChess Android OEX

PeriChess is packaged as a native UCI engine using the Android Open Exchange
(OEX) discovery contract. The APK contains no chessboard or game interface.

## Integration contract

- Discovery action: `intent.chess.provider.ENGINE`
- Metadata key: `chess.provider.engine.authority`
- Provider authority: `com.perichess.engine.EngineProvider`
- Engine filename: `libperichess.so`
- Engine protocol: UCI over stdin/stdout
- Supported ABIs in this build: `arm64-v8a` and `x86_64`

The native executable is built from the same C++ UCI source used by desktop
builds. It is packaged with the `.so` filename expected by Android OEX engine
packages; the file itself is an executable process, not a JNI library loaded
inside the chess GUI.

## Build

GitHub Actions installs Android NDK 27.2.12479018, cross-compiles the engine
for both ABIs, places the binaries under
`app/src/main/jniLibs/<abi>/libperichess.so`, and builds a debug-signed APK.
The CI also runs the desktop perft and UCI smoke tests and verifies the ELF
machine type and APK contents.

## Install and discover

1. Install `PeriChess-Android-OEX.apk`.
2. Open a chess GUI that supports Android Open Exchange engines.
3. Refresh or discover external engines in that GUI.
4. Select **PeriChess 0.4.0**.

The target GUI must support the standard OEX discovery action and provider
metadata contract. The APK has no launcher screen by design.

## Verification status

A successful CI build verifies compilation, native ABI packaging, and the
existing desktop move-generation/UCI smoke tests. Discovery and gameplay must
still be confirmed on a physical Android device with the specific chess GUI.
