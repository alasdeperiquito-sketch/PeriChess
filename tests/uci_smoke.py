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
    send("setoption name Clear Hash")
    send("ucinewgame")
    send("isready")
    wait_for("readyok")
    send("position startpos")
    send("go depth 3")
    output = wait_for("bestmove", timeout=60)
    best = output[-1].split()
    if len(best) < 2 or best[1] == "0000":
        raise RuntimeError(f"Unexpected bestmove: {output[-1]}")
    print("UCI handshake, Clear Hash, new-game reset and depth-3 search: OK (" + best[1] + ")")
finally:
    try:
        send("quit")
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
