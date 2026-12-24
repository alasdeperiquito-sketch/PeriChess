import subprocess
import sys
import time

engine = sys.argv[1]
proc = subprocess.Popen([engine], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True, bufsize=1)

def send(line):
    proc.stdin.write(line + "\n")
    proc.stdin.flush()

def wait_for(prefix, timeout=30):
    deadline = time.time() + timeout
    seen = []
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            break
        line = line.strip()
        seen.append(line)
        if line.startswith(prefix):
            return seen
    raise RuntimeError(f"Timed out waiting for {prefix!r}; output={seen!r}")

try:
    send("uci")
    hello = wait_for("uciok")
    if not any("option name Clear Hash type button" in line for line in hello):
        raise RuntimeError("Clear Hash UCI option was not advertised")
    if not any("option name UseNNUE type check default false" in line for line in hello):
        raise RuntimeError("Experimental NNUE must be opt-in by default")
    if not any("option name ThreatAnalysis type check default true" in line for line in hello):
        raise RuntimeError("ThreatAnalysis UCI option was not advertised")
    send("setoption name Clear Hash")
    send("ucinewgame")
    send("isready")
    wait_for("readyok")
    send("position startpos")
    send("go depth 5")
    output = wait_for("bestmove", timeout=60)
    best = output[-1].split()
    if len(best) < 2 or best[1] == "0000":
        raise RuntimeError(f"Unexpected bestmove: {output[-1]}")
    print("UCI handshake, Clear Hash, new-game reset and depth-5 search: OK (" + best[1] + ")")

    # Near the fifty-move threshold, search must still return a legal move.
    send("setoption name Specialists value true")
    send("setoption name ThreatAnalysis value false")
    send("position fen rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 99 1")
    send("go depth 4")
    endgame_output = wait_for("bestmove", timeout=60)
    near_draw_best = endgame_output[-1].split()
    if len(near_draw_best) < 2 or near_draw_best[1] == "0000":
        raise RuntimeError(f"Unexpected bestmove near the fifty-move threshold: {endgame_output[-1]}")
    print("Search near the fifty-move threshold: OK (" + near_draw_best[1] + ")")
finally:
    try:
        send("quit")
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
