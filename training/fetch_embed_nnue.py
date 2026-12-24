#!/usr/bin/env python3
"""Download a GitHub Actions NNUE artifact and generate its embedded C++ header."""
import argparse
import io
import os
import urllib.request
import zipfile
from pathlib import Path
from embed_nnue import main as embed_main

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-id", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    token = os.environ.get("GH_TOKEN", "").strip()
    if not token:
        raise SystemExit("GH_TOKEN is required to download the candidate artifact")
    url = f"https://api.github.com/repos/alasdeperiquito-sketch/PeriChess/actions/artifacts/{args.artifact_id}/zip"
    request = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    })
    with urllib.request.urlopen(request, timeout=90) as response:
        outer_bytes = response.read()
    with zipfile.ZipFile(io.BytesIO(outer_bytes)) as outer:
        inner_name = next((n for n in outer.namelist() if n.endswith("PeriChess-NNUE-candidate.zip")), None)
        if not inner_name:
            raise SystemExit("Outer artifact does not contain PeriChess-NNUE-candidate.zip")
        inner_bytes = outer.read(inner_name)
    with zipfile.ZipFile(io.BytesIO(inner_bytes)) as inner:
        model_name = next((n for n in inner.namelist() if n.endswith("perichess-stockfish-teacher.nnue")), None)
        if not model_name:
            raise SystemExit("NNUE archive does not contain the expected PCNNUE01 model")
        model = inner.read(model_name)
    if len(model) != 205084 or model[:8] != b"PCNNUE01":
        raise SystemExit(f"Unexpected PCNNUE01 model ({len(model)} bytes)")
    model_path = Path("artifacts/nnue/perichess-stockfish-teacher.nnue")
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_bytes(model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Generate the same header format as embed_nnue.py without shell tools.
    with args.output.open("w", encoding="ascii") as f:
        f.write("#pragma once\\n#include <cstddef>\\n")
        f.write("inline constexpr unsigned char kPeriChessNNUE[] = {\\n")
        for i in range(0, len(model), 16):
            f.write("  " + ",".join(f"0x{x:02x}" for x in model[i:i+16]) + ",\\n")
        f.write("};\\ninline constexpr std::size_t kPeriChessNNUESize = sizeof(kPeriChessNNUE);\\n")
    print(f"Embedded PCNNUE01: {len(model)} bytes -> {args.output}")

if __name__ == "__main__":
    main()
