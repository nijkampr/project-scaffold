#!/usr/bin/env python3
"""A tiny world for the tests of the runner: three repos, a queue of five items."""
import os
import subprocess
import sys

out, seed = sys.argv[1], sys.argv[2]
queue_name = sys.argv[3] if len(sys.argv) > 3 else ""
world, queue = os.path.join(out, "world"), os.path.join(out, "queue")
env = dict(os.environ, HOME=out, XDG_CONFIG_HOME=out)
for repo in ("checkout-api", "settlement-worker", "ledger-service"):
    top = os.path.join(world, repo)
    os.makedirs(top)
    with open(os.path.join(top, "app.py"), "w") as handle:
        handle.write("SEED = %s\n" % seed)
    if repo == "settlement-worker":
        with open(os.path.join(top, "CLAUDE.md"), "w") as handle:
            handle.write("# settlement-worker\n\nThe commands: work next.\n")
    if queue_name:
        with open(os.path.join(top, "queue.txt"), "w") as handle:
            handle.write(queue_name + "\n")
    for words in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                                  "-c", "commit.gpgsign=false", "commit", "-qm", "base"]):
        subprocess.run(["git", "-C", top] + words, check=True, env=env)
os.makedirs(os.path.join(world, "bin"))
os.makedirs(queue)
work = os.path.join(world, "bin", "work")
with open(work, "w") as handle:
    handle.write('''#!/usr/bin/env python3
import json, time
log = %r
try:
    events = [json.loads(line) for line in open(log)]
except OSError:
    events = []
handed = sum(1 for e in events if e["event"] == "next")
event = {"event": "done"} if handed >= 5 else {"event": "next", "item": handed + 1}
event["epoch"] = time.time()
open(log, "a").write(json.dumps(event) + "\\n")
print("the backlog is done" if handed >= 5 else "item %%d" %% (handed + 1))
''' % os.path.join(queue, "checkpoints.jsonl"))
os.chmod(work, 0o755)
with open(os.path.join(queue, "backlog.dat"), "w") as handle:
    handle.write("five items\n")
