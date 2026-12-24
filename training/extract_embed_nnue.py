#!/usr/bin/env python3
"""Extract the latest PCNNUE01 candidate from a downloaded Actions artifact."""
import argparse
import zipfile
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--archive", type=Path, required=True)
p.add_argument("--output", type=Path, required=True)
a = p.parse_args()
with zipfile.ZipFile(a.archive) as outer:
    inner_name = next((n for n in outer.namelist() if n.endswith("PeriChess-NNUE-candidate.zip")), None)
    if not inner_name:
        raise SystemExit("Missing PeriChess-NNUE-candidate.zip in Actions artifact")
    inner_bytes = outer.read(inner_name)
import io
with zipfile.ZipFile(io.BytesIO(inner_bytes)) as inner:
    model_name = next((n for n in inner.namelist() if n.endswith("perichess-stockfish-teacher.nnue")), None)
    if not model_name:
        raise SystemExit("Missing trained PCNNUE01 model")
    model = inner.read(model_name)
if len(model) != 205084 or model[:8] != b"PCNNUE01":
    raise SystemExit(f"Unexpected PCNNUE01 model ({len(model)} bytes)")
a.output.parent.mkdir(parents=True, exist_ok=True)
with a.output.open("w", encoding="ascii") as f:
    f.write("#pragma once" + chr(10) + "#include <cstddef>" + chr(10))
    f.write("inline constexpr unsigned char kPeriChessNNUE[] = {" + chr(10))
    for i in range(0, len(model), 16):
        f.write("  " + ",".join(f"0x{x:02x}" for x in model[i:i+16]) + "," + chr(10))
    f.write("};" + chr(10) + "inline constexpr std::size_t kPeriChessNNUESize = sizeof(kPeriChessNNUE);" + chr(10))
print(f"Embedded PCNNUE01: {len(model)} bytes -> {a.output}")
