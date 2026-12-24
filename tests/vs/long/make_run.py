#!/usr/bin/env python3
"""Make a run folder of the long session: OUT/world (the three repos, the commands and their data; the session works
here) and OUT/queue (the backlog and the checkpoint log).

    python3 tests/vs/long/make_run.py OUT --seed 7

The same seed gives the same world and backlog. bin/ of the world goes on PATH and the session starts in
world/settlement-worker.
"""
import argparse
import base64
import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
import zlib

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "incident"))
sys.path.insert(0, HERE)

import generate  # noqa: E402  (tests/vs/incident)
# the generator puts its folder first on the path, and that folder has a score.py of its own
sys.path.insert(0, HERE)
import work  # noqa: E402
import world  # noqa: E402

import framework  # noqa: E402
import long_world  # noqa: E402  registers the incident "long"
from generate import incident_modules  # noqa: E402,F401

INCIDENTS = ("long",)
MOMENT = "1774000000 +0000"  # of the one commit made on top of the generated history


def git_env(home):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=home, XDG_CONFIG_HOME=home)
    return env


def commit(repo, message, home, date=None):
    env = git_env(home)
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    git = ["git", "-c", "user.name=%s" % world.AUTHORS[0], "-c", "user.email=rowan@larkspur.example",
           "-c", "core.hooksPath=" + os.devnull, "-c", "commit.gpgsign=false", "-C", repo]
    subprocess.run(git + ["add", "-A", "."], check=True, env=env, timeout=60)
    subprocess.run(git + ["commit", "-q", "--allow-empty", "-m", message], check=True, env=env, timeout=60)


def build_world(out, seed, tickets=framework.TICKETS):
    """The generated world with the session's commands list in place of the investigation task's, and the evidence that
    goes with the tickets folder. Returns the key."""
    long_world.use(long_world.evidence_of(tickets))
    key = generate.generate(out, seed, INCIDENTS)
    repo = os.path.join(out, "settlement-worker")
    path = os.path.join(repo, "CLAUDE.md")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    row = "| `tkt list`"
    assert row in text
    text = text.replace(row, "| `work next`, `work show N` | your next work item; read an item again |\n" + row)
    today = "Today, as far as these records go, is 2026-03-20."
    assert today in text
    text = text.replace(today, "Time passes while you work: the newest records say how late it is.")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.remove(os.path.join(repo, "answers", "FORMAT.md"))
    home = tempfile.mkdtemp(prefix="long-git.")
    try:
        commit(repo, "docs: where the work items come from", home, MOMENT)
    finally:
        shutil.rmtree(home, ignore_errors=True)
    shutil.rmtree(os.path.join(repo, ".git", "logs"), ignore_errors=True)  # holds the real clock
    return key


def log_days(seed, first, last, until=None):
    """The log files of those days, packed: {path under .data/logs: text}."""
    tmp = tempfile.mkdtemp(prefix="long-days.")
    try:
        top = os.path.join(tmp, ".data", "logs")
        os.makedirs(top)
        generate.add_log_days(tmp, seed, INCIDENTS, first, last, until)
        found = {}
        for folder, _, names in os.walk(top):
            for name in sorted(names):
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    found[os.path.relpath(path, top)] = base64.b64encode(zlib.compress(handle.read(), 6)).decode()
        return found
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def now_of(ident):
    """The moment today is at when a ticket is handed out: every ten ids are one week."""
    return world.NOW + dt.timedelta(weeks=(int(ident[1:]) - 1) // 10)


def items(tickets, seed):
    found, clock = [], world.NOW
    for ticket in tickets:
        adds = {k: ticket.world[k] for k in ("comments", "tickets", "deploys") if k in ticket.world}
        today, item = now_of(ticket.id), {}
        if today > clock:  # a week has passed: its days, and the oldest ones are no longer kept
            adds["logs"] = log_days(seed, clock.date().isoformat(), today.date().isoformat(), today)
            adds["drop_before"] = (today - dt.timedelta(days=13)).date().isoformat()
            item["today"] = today.date().isoformat()
            clock = today
        if "edits" in ticket.world:
            adds["edits"] = ticket.world["edits"]
        if "log_days" in ticket.world:
            first, last = ticket.world["log_days"]
            dt.date.fromisoformat(first), dt.date.fromisoformat(last)
            adds.setdefault("logs", {}).update(log_days(seed, first, last))
        found.append(dict(item, number=ticket.number, id=ticket.id, title=ticket.title, text=ticket.text,
                          world=adds))
    return found


def make(out, seed, base=None, tickets=framework.TICKETS):
    """out must be new or empty. base: a world of the same seed from build_world, copied instead of built again."""
    if os.path.exists(out) and os.listdir(out):
        raise ValueError("%s is not empty" % out)
    out = os.path.abspath(out)
    inside, queue = os.path.join(out, "world"), os.path.join(out, "queue")
    loaded = framework.load(tickets)
    if base:
        long_world.use(long_world.evidence_of(tickets))  # for the days written below
        shutil.copytree(base, inside, symlinks=True)
    else:
        build_world(inside, seed, tickets)
    os.makedirs(queue)
    with open(os.path.join(queue, "backlog.dat"), "wb") as handle:
        handle.write(work.pack(items(loaded, seed)))
    with open(os.path.join(HERE, "work.py"), encoding="utf-8") as handle:
        script = handle.read()
    script = script.replace('"@QUEUE@"', repr(queue)).replace('"@WORLD@"', repr(inside))
    path = os.path.join(inside, "bin", "work")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(script)
    os.chmod(path, 0o755)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("out")
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        make(args.out, args.seed)
    except ValueError as exc:
        sys.exit("make_run.py: %s" % exc)


if __name__ == "__main__":
    main()
