#!/usr/bin/env python3
import argparse
import json
import os
import sys

p = argparse.ArgumentParser()
p.add_argument("run")
p.add_argument("--seed")
p.add_argument("--out")
p.add_argument("--queue", default="")
a = p.parse_args()
if os.path.exists(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "score-fails")):
    sys.exit(1)
assert os.path.isdir(os.path.join(a.run, "world", "settlement-worker", ".git"))
log = os.path.join(a.run, "queue", "checkpoints.jsonl")
events = [json.loads(line) for line in open(log)] if os.path.exists(log) else []
handed = sum(1 for e in events if e["event"] == "next")
with open(a.out, "w") as handle:
    json.dump([{"item": i, "correct": i <= handed, "queue": a.queue, "secrets": sorted(k for k in os.environ if "TOKEN" in k or "KEY" in k)}
               for i in range(1, 6)], handle)
