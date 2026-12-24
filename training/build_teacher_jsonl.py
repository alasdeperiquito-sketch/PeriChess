#!/usr/bin/env python3
"""Build a compact Stockfish-labelled JSONL corpus from the public Lichess CC0 stream."""
from __future__ import annotations
import argparse, hashlib, json, os, sys
from pathlib import Path
import chess
import chess.engine
from datasets import load_dataset
from evaluate_and_upload import make_game, score_cp

def main() -> int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--max-games",type=int,default=100)
    ap.add_argument("--depth",type=int,default=8)
    ap.add_argument("--every-plies",type=int,default=2)
    ap.add_argument("--max-positions",type=int,default=12000)
    ap.add_argument("--output",type=Path,default=Path("artifacts/teacher.jsonl"))
    ap.add_argument("--threads",type=int,default=2)
    ap.add_argument("--hash-mb",type=int,default=256)
    args=ap.parse_args()
    if args.max_games<10 or args.depth<6 or args.every_plies<1 or args.max_positions<100:
        ap.error("Use at least 10 games, depth >=6, every-plies >=1 and max-positions >=100")
    stockfish=os.getenv("STOCKFISH_EXECUTABLE","") or __import__("shutil").which("stockfish") or "/usr/games/stockfish"
    if not Path(stockfish).is_file():
        raise SystemExit("Stockfish executable not found")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    token=os.getenv("HF_TOKEN","").strip() or None
    ds=load_dataset("Lichess/standard-chess-games",split="train",streaming=True,token=token)
    games=skipped=positions=0
    with chess.engine.SimpleEngine.popen_uci(stockfish,timeout=120) as sf, args.output.open("w",encoding="utf-8") as out:
        config={}
        if "Threads" in sf.options: config["Threads"]=args.threads
        if "Hash" in sf.options: config["Hash"]=args.hash_mb
        if config: sf.configure(config)
        version=str(sf.id.get("name","Stockfish"))
        for row in ds:
            built=make_game(row)
            if built is None:
                skipped+=1
                continue
            game,pgn=built
            gid=hashlib.sha256(pgn.encode("utf-8")).hexdigest()[:20]
            board=game.board()
            for ply,move in enumerate(game.mainline_moves()):
                if ply % args.every_plies == 0 and positions < args.max_positions:
                    info=sf.analyse(board,chess.engine.Limit(depth=args.depth))
                    pv=info.get("pv") or []
                    rec={
                        "game_id":gid,"fen":board.fen(),
                        "side_to_move":"white" if board.turn else "black",
                        "teacher_score_cp":score_cp(info,board.turn),
                        "teacher_best_move":pv[0].uci() if pv else None,
                        "played_move":move.uci(),"depth":args.depth,"ply":ply,
                        "teacher":version
                    }
                    out.write(json.dumps(rec,separators=(",",":"))+"\n")
                    positions+=1
                if move not in board.legal_moves:
                    break
                board.push(move)
                if positions>=args.max_positions: break
            games+=1
            if games%10==0:
                out.flush()
                print(f"games={games}/{args.max_games} skipped={skipped} positions={positions}",flush=True)
            if games>=args.max_games or positions>=args.max_positions: break
    if games<10 or positions<100:
        raise SystemExit(f"Insufficient corpus: {games} games, {positions} positions")
    report={"games":games,"skipped":skipped,"positions":positions,"depth":args.depth,
            "every_plies":args.every_plies,"stockfish":version,"dataset":"Lichess/standard-chess-games",
            "license":"CC0"}
    args.output.with_suffix(".json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    return 0
if __name__=="__main__":
    raise SystemExit(main())
