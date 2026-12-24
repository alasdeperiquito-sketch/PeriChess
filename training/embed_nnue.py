#!/usr/bin/env python3
"""Convert a PCNNUE01 model into a C++ byte-array header for static embedding."""
import argparse
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--input", required=True, type=Path)
p.add_argument("--output", required=True, type=Path)
a = p.parse_args()
data = a.input.read_bytes()
if len(data) != 205084 or data[:8] != b"PCNNUE01":
    raise SystemExit(f"Unexpected PCNNUE01 model ({len(data)} bytes)")
a.output.parent.mkdir(parents=True, exist_ok=True)
with a.output.open("w", encoding="ascii") as f:
    f.write("#pragma once\n#include <cstddef>\n")
    f.write("inline constexpr unsigned char kPeriChessNNUE[] = {\n")
    for i in range(0, len(data), 16):
        f.write("  " + ",".join(f"0x{x:02x}" for x in data[i:i+16]) + ",\n")
    f.write("};\ninline constexpr std::size_t kPeriChessNNUESize = sizeof(kPeriChessNNUE);\n")
print(f"Embedded PCNNUE01: {len(data)} bytes -> {a.output}")
