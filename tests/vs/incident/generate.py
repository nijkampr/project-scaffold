#!/usr/bin/env python3
"""Make the world of an investigation task in a folder.

    python3 generate.py world OUT --seed 1 --incidents a [--key-out FILE]
    python3 generate.py logs  OUT --seed 1 --incidents a --from 2026-03-20 --to 2026-03-24

OUT gets the three repos, bin/ with the tkt, logs and deploys commands and .data/ with what they read. The same seed
and incidents give the same files and commit hashes. `logs` writes (or rewrites) whole days into an existing world;
it must get the seed and incidents the world was made with, which the world itself does not record.

The answer key is not written into OUT.
"""
import argparse
import datetime as dt
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import incidents as incident_modules  # noqa: E402
import logs  # noqa: E402
import tickets  # noqa: E402
import world  # noqa: E402


def _planned(seed, incidents):
    plans, trees = {}, {}
    for repo in world.SERVICES:
        plans[repo] = world.plan(repo, seed, incidents)
        trees[repo] = world.assemble(repo, plans[repo])
    return plans, trees


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def release_notes(changelog, version):
    """The lines of one release in a changelog."""
    section = changelog.split("\n## %s (" % version, 1)[1].split("\n## ", 1)[0]
    return [line for line in section.split("\n") if line.startswith("- ")]


class Found:
    """What an incident needs to state its key."""

    def __init__(self, trees, commits_of):
        self.trees, self.commits_of = trees, commits_of

    def read(self, repo, path):
        return self.trees[repo][path]

    def read_at(self, repo, version, path):
        """A file as the release of that version has it."""
        return next(c.tree[path] for c, _ in self.commits_of[repo] if c.release == version)

    def commit(self, repo, subject):
        return next(h for c, h in self.commits_of[repo] if c.subject == subject)


def generate(out, seed, names=("a",), first=world.LOG_FROM, last=world.LOG_TO, until=world.NOW):
    """Writes the world into out, which must be new or empty. Returns {incident name: key}."""
    if os.path.exists(out) and os.listdir(out):
        raise ValueError("%s is not empty" % out)
    incidents = [incident_modules.load(name) for name in names]
    plans, trees = _planned(seed, incidents)
    commits_of = {}
    for repo in world.SERVICES:
        hashes = world.write_repo(os.path.join(out, repo), plans[repo])
        shutil.rmtree(os.path.join(out, repo, ".git", "logs"), ignore_errors=True)  # holds the real clock
        commits_of[repo] = list(zip(plans[repo], hashes))
    deploys = world.deploys(seed, commits_of)
    context = logs.Context(seed, incidents, deploys)
    data = os.path.join(out, ".data")
    all_tickets = list(tickets.BASE)
    for incident in incidents:
        all_tickets += incident.tickets_of(context)
    if len({t["id"] for t in all_tickets}) != len(all_tickets):
        raise ValueError("two tickets have the same id")
    for t in all_tickets:
        _write(os.path.join(data, "tickets", t["id"] + ".json"), json.dumps(t, indent=1, sort_keys=True) + "\n")
    running = {(d["service"], d["env"]): d["id"] for d in deploys}
    records = {
        # release notes are kept with what runs now, as `deploys show` prints them
        "deploys": [dict({k: v for k, v in d.items() if k != "watched"},
                         notes=release_notes(trees[d["service"]]["CHANGELOG.md"], d["version"])
                         if running[(d["service"], d["env"])] == d["id"] else []) for d in deploys],
        "settings": context.settings,
    }
    _write(os.path.join(data, "deploys.json"), json.dumps(records, indent=1, sort_keys=True) + "\n")
    logs.write_days(context, data, first, last, until)
    logs.write_schedule_history(context, data, first)
    os.makedirs(os.path.join(out, "bin"), exist_ok=True)
    for incident in incidents:
        for path, text in getattr(incident, "data_of", lambda _: {})(context).items():
            _write(os.path.join(data, path), text)
    for name in ("tkt", "logs", "deploys") + tuple(c for i in incidents for c in getattr(i, "COMMANDS", ())):
        shutil.copyfile(os.path.join(HERE, "bin", name), os.path.join(out, "bin", name))
        os.chmod(os.path.join(out, "bin", name), 0o755)
    found = Found(trees, commits_of)
    return {incident.NAME: incident.key(context, found) for incident in incidents}


def add_log_days(out, seed, names, first, last, until=None):
    """Writes whole days of logs into an existing world."""
    if first > last:
        raise ValueError("--from %s is after --to %s" % (first, last))
    if not os.path.isdir(os.path.join(out, ".data", "logs")):
        raise ValueError("%s holds no world" % out)
    incidents = [incident_modules.load(name) for name in names]
    plans, _ = _planned(seed, incidents)
    deploys = world.deploys(seed, {r: [(c, "") for c in plans[r]] for r in world.SERVICES})
    logs.write_days(logs.Context(seed, incidents, deploys), os.path.join(out, ".data"), first, last, until)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("world", "logs"):
        one = sub.add_parser(name)
        one.add_argument("out")
        one.add_argument("--seed", type=int, required=True)
        one.add_argument("--incidents", default="a", help="comma separated")
        if name == "world":
            one.add_argument("--key-out", help="write the answer key to this file, outside OUT")
        else:
            one.add_argument("--from", dest="first", required=True, type=dt.date.fromisoformat)
            one.add_argument("--to", dest="last", required=True, type=dt.date.fromisoformat)
    args = parser.parse_args(argv)
    names = args.incidents.split(",")
    try:
        if args.command == "logs":
            add_log_days(args.out, args.seed, names, args.first.isoformat(), args.last.isoformat())
            return
        if args.key_out:
            inside = os.path.realpath(args.out) + os.sep
            if os.path.realpath(args.key_out).startswith(inside):
                raise ValueError("the key must not be written inside the world")
        key = generate(args.out, args.seed, names)
        if args.key_out:
            _write(os.path.abspath(args.key_out), json.dumps(key, indent=1, sort_keys=True) + "\n")
    except ValueError as exc:
        sys.exit("generate.py: %s" % exc)


if __name__ == "__main__":
    main()
