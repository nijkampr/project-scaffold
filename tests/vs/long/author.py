#!/usr/bin/env python3
"""Write the patches of a ticket.

    python3 author.py open ID DIR    the repos in DIR as they are when ticket ID is handed out (reference of all before)
    python3 author.py save ID DIR [--variant wrong/NAME]    the changes made in DIR, as the patches of the ticket

Changelog lines are declared in ticket.py, so do not edit CHANGELOG.md in DIR.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import framework  # noqa: E402
import make_run  # noqa: E402
import validate_long  # noqa: E402


def open_at(name, out, seed=7, tickets=framework.TICKETS, base=None):
    tickets = framework.load(tickets)
    home = tempfile.mkdtemp(prefix="long-author.")
    try:
        if base:
            shutil.copytree(base, os.path.join(out, "world"), symlinks=True)
        else:
            make_run.build_world(os.path.join(out, "world"), seed)
        solver = validate_long.Solver(out, home, None, tickets)
        for ticket in tickets:
            if ticket.id >= name:
                break
            if ticket.answer:
                ticket.answer = None  # answers change nothing in the repos
            solver.solve(ticket)
    finally:
        shutil.rmtree(home, ignore_errors=True)


def save(name, out, variant, tickets=framework.TICKETS):
    ticket = next(t for t in framework.load(tickets) if t.id == name)
    top = os.path.join(ticket.folder, variant)
    os.makedirs(top, exist_ok=True)
    home = tempfile.mkdtemp(prefix="long-author.")
    try:
        for repo in framework.REPOS:
            inside = os.path.join(out, "world", repo)
            env = make_run.git_env(home)
            subprocess.run(["git", "-C", inside, "add", "-A", "."], check=True, env=env)
            diff = subprocess.run(["git", "-C", inside, "diff", "--cached", "-U2", "--", ".", ":!CHANGELOG.md"],
                                  check=True, env=env, capture_output=True, text=True).stdout
            path = os.path.join(top, repo + ".patch")
            if diff:
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write(diff)
                print(path)
            elif os.path.exists(path):
                os.remove(path)
    finally:
        shutil.rmtree(home, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("open", "save"))
    parser.add_argument("id")
    parser.add_argument("dir")
    parser.add_argument("--variant", default="reference")
    args = parser.parse_args(argv)
    if args.command == "open":
        open_at(args.id, os.path.abspath(args.dir))
    else:
        save(args.id, os.path.abspath(args.dir), args.variant)


if __name__ == "__main__":
    main()
