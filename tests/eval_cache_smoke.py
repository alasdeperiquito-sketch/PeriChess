#!/usr/bin/env python3
"""Check incremental classical evaluation accumulators over special and random positions."""
import subprocess, sys
engine=sys.argv[1]
result=subprocess.check_output([engine,"--eval-cache-selftest"],text=True).strip()
if result!="ok":
    raise SystemExit("Incremental evaluation cache mismatch")
print("Incremental material/PST/phase accumulators: OK")
