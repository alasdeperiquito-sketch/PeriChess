#!/usr/bin/env python3
"""Measure PeriChess UCI search throughput on representative game positions."""
import argparse
import csv
import json
import re
import statistics
import subprocess
from pathlib import Path

POSITIONS = [
    ("opening_start", None),
    ("open_center", "r1bq1rk1/ppp2ppp/2np1n2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 7"),
    ("tactical_middlegame", "r2q1rk1/ppp2ppp/2npbn2/2b1p3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 8"),
    ("queen_attack", "r1bq1rk1/ppp2ppp/2n2n2/2bpp3/2B1P3/2NP1N2/PPP2PPP/R1BQ1RK1 w - - 0 7"),
    ("rook_endgame", "8/5pk1/6p1/3p4/3P4/5P2/5KPP/8 w - - 0 35"),
    ("pawn_endgame", "8/8/4k3/3p4/3P4/4K3/8/8 w - - 0 1"),
    ("complex_center", "r2q1rk1/pp1n1ppp/2pbpn2/3p4/2PP4/2N1PN2/PP1B1PPP/R2Q1RK1 w - - 0 9"),
    ("queenless_middlegame", "r2r2k1/pp2qppp/2n1bn2/2pp4/3P4/2P1PN2/PP1N1PPP/R2QR1K1 w - - 0 14"),
]

def run_position(engine, name, fen, movetime_ms, hash_mb, threads, specialists):
    proc = subprocess.Popen(
        [engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, bufsize=1
    )
    def send(command):
        proc.stdin.write(command + "\n")
        proc.stdin.flush()

    try:
        send("uci")
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Engine exited during UCI handshake")
            if "uciok" in line:
                break
        send(f"setoption name Hash value {hash_mb}")
        send(f"setoption name Threads value {threads}")
        send(f"setoption name Specialists value {'true' if specialists == 'hybrid' else 'false'}")
        send("isready")
        while True:
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError("Engine exited during readiness check")
            if "readyok" in line:
                break
        send("position startpos" if fen is None else f"position fen {fen}")
        send(f"go movetime {movetime_ms}")

        last = None
        bestmove = None
        while True:
            line = proc.stdout.readline()
            if not line:
                break
            if line.startswith("info ") and " nodes " in line and " time " in line:
                match = re.search(r"depth (\d+).*?nodes (\d+).*?time (\d+)", line)
                if match:
                    last = tuple(map(int, match.groups()))
            if line.startswith("bestmove "):
                bestmove = line.split()[1]
                break
        if not last or last[1] <= 0:
            raise RuntimeError(f"No valid search statistics for {name}; bestmove={bestmove}")
        depth, nodes, elapsed_ms = last
        return {
            "position": name, "depth": depth, "nodes": nodes,
            "time_ms": elapsed_ms,
            "nps": round(nodes * 1000 / max(elapsed_ms, 1)),
            "bestmove": bestmove,
        }
    finally:
        try:
            send("quit")
        except Exception:
            pass
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", required=True)
    parser.add_argument("--movetime-ms", type=int, default=5000)
    parser.add_argument("--hash-mb", type=int, default=128)
    parser.add_argument("--threads", type=int, choices=(1, 2, 3, 4), default=1)
    parser.add_argument("--specialists", choices=("hybrid", "lazysmp"), default="hybrid")
    parser.add_argument("--output-dir", default="artifacts/nps")
    args = parser.parse_args()
    if args.movetime_ms < 500 or args.hash_mb < 1:
        parser.error("movetime must be >=500ms and hash must be >=1MB")

    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for name, fen in POSITIONS:
        result = run_position(args.engine, name, fen, args.movetime_ms, args.hash_mb, args.threads, args.specialists)
        results.append(result)
        print(
            f"{name}: depth={result['depth']} nodes={result['nodes']} "
            f"time={result['time_ms']}ms NPS={result['nps']} "
            f"bestmove={result['bestmove']}",
            flush=True,
        )

    values = [row["nps"] for row in results]
    summary = {
        "engine": "PeriChess 5.2.2",
        "runner": "GitHub-hosted runner; hardware varies",
        "hash_mb": args.hash_mb,
        "threads": args.threads,
        "parallel_mode": args.specialists,
        "movetime_ms_per_position": args.movetime_ms,
        "positions": results,
        "mean_nps": round(statistics.mean(values)),
        "median_nps": round(statistics.median(values)),
        "min_nps": min(values),
        "max_nps": max(values),
        "note": "NPS is search nodes per second on this runner, not the user's Android device.",
    }
    (output / "nps-summary.json").write_text(json.dumps(summary, indent=2))
    with (output / "nps-results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(
        f"SUMMARY mean={summary['mean_nps']} median={summary['median_nps']} "
        f"min={summary['min_nps']} max={summary['max_nps']}",
        flush=True,
    )

if __name__ == "__main__":
    main()
