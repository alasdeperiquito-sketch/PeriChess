# PeriChess weighted opening book

The optional book uses a UTF-8 text file. Each non-comment line contains three whitespace-separated fields:

    <zobrist-key-hex> <uci-move> <positive-weight>

Example shape (the key is illustrative; obtain real keys from the engine):

    # key       move weight
    0123456789abcdef e2e4 10
    0123456789abcdef d2d4 7

## Generate a position key

Build the engine, then run:

    ./build/perichess --book-key-fen "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

The output is the hexadecimal Zobrist key for that exact position. The key includes piece placement, side to move, castling rights and en-passant square.

## Enable it in a UCI GUI

Send these UCI commands:

    setoption name BookFile value /path/to/perichess-book.txt
    setoption name OwnBook value true

The engine verifies that the stored move is legal in the current position. It chooses among matching moves using their positive weights. If the file is absent, empty, or has no matching legal move, normal search continues.

## Data quality and licensing

Only use opening data that is public domain, CC0, or otherwise explicitly licensed for redistribution. Validate imported PGNs and generated moves; do not assume that a popular opening database is free to redistribute.
