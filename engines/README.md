# PeriChess engine archive

This directory stores immutable source snapshots for each published engine generation.

- `v0.1.0/main.cpp`: original UCI prototype (origin commit `412614bd7d063e9bb08ea47054eed8d16fa6e7ae`).
- `v0.2.0/main.cpp`: first playable engine (origin commit `8dc68684e724f2ee7598c63868972f768fc969c5`).
- `v0.3.0/main.cpp`: iterative deepening and quiescence generation (origin commit `dc7bf7d23b9604eb56175b94766ae5d7e2f4b1c9`).

Do not edit an archived snapshot. A new engine release gets a new directory. The registry is `catalog.json`.

Important: v0.1.0 is a historical prototype and cannot play a legal chess game. The catalogue preserves it for historical testing, not as a recommended opponent.
