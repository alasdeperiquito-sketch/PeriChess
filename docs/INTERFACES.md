# PeriChess interface compatibility

PeriChess is designed around a protocol-independent chess core with small
front-end adapters.

## Desktop and general-purpose GUIs

**UCI (Universal Chess Interface)** is the primary protocol. It is the common
integration route for desktop chess GUIs such as Cute Chess, Arena, and
BanksiaGUI, plus many other UCI clients.

## Android: Chessis and OEX

Chessis supports adding external engines through the Android Open Exchange
(OEX) mechanism. A plain desktop UCI executable is not, by itself, an
installable OEX engine package.

Planned Android integration:
- Keep the chess core independent of Android.
- Build an Android ARM64 native engine binary.
- Add an Android OEX service/package adapter so compatible chess apps can
  discover and launch PeriChess.
- Verify engine discovery and UCI communication in Chessis and other OEX
  clients before claiming compatibility.

## Additional protocol

XBoard/WinBoard support is planned as a separate adapter after UCI and the
legal move generator are stable.

## Compatibility rule

A protocol being implemented does not automatically mean every application
has been tested. The project will distinguish between protocol support,
packaging support, and verified app compatibility in release notes.
