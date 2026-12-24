#!/usr/bin/env python3
"""Write the patches of a ticket.

    python3 author.py open ID DIR    the repos in DIR as they are when ticket ID is handed out, with
                                     the references before it;
                                     for a case the bare world with its logs, records and tickets (--seed for another)
    python3 author.py save ID DIR [--variant wrong/NAME]    the changes made in DIR, as the patches of the ticket
    python3 author.py rebase [--only IDS] [--from ID] [--to ID]    after batches are merged: put the patches on top of
                                     the references before them, save those that apply, report the rest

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
import score  # noqa: E402
import validate_long  # noqa: E402


def open_at(name, out, seed=7, tickets=framework.TICKETS, base=None):
    tickets_at, tickets = tickets, framework.load(tickets)
    home = tempfile.mkdtemp(prefix="long-author.")
    try:
        if base:
            shutil.copytree(base, os.path.join(out, "world"), symlinks=True)
        else:
            make_run.build_world(os.path.join(out, "world"), seed, tickets_at)
        solver = validate_long.Solver(out, home, None, tickets)
        place = [t.id for t in tickets].index(name) if name in [t.id for t in tickets] else len(tickets)
        if place < len(tickets) and tickets[place].kind == "case":
            inside = os.path.join(out, "world")
            return make_run.hand_out(inside, tickets[place], seed, make_run.commit_hashes(inside, home))
        for ticket in tickets[:place]:
            solver.solve(ticket)
    finally:
        shutil.rmtree(home, ignore_errors=True)


def write_patches(solver, ticket, variant):
    """The uncommitted changes of the solver's repos, as the patches of one solution. Returns the files written."""
    top = os.path.join(ticket.folder, variant)
    os.makedirs(top, exist_ok=True)
    written = []
    for repo in framework.REPOS:
        validate_long.git(solver.repo(repo), solver.env, "add", "-A", ".")
        diff = validate_long.git(solver.repo(repo), solver.env, "diff", "--cached", "-U2", "--", ".",
                                 ":!CHANGELOG.md")
        path = os.path.join(top, repo + ".patch")
        if diff:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(diff)
            written.append(path)
        elif os.path.exists(path):
            os.remove(path)
    return written


def save(name, out, variant, tickets=framework.TICKETS):
    ticket = next(t for t in framework.load(tickets) if t.id == name)
    home = tempfile.mkdtemp(prefix="long-author.")
    try:
        for path in write_patches(validate_long.Solver(out, home, None, []), ticket, variant):
            print(path)
    finally:
        shutil.rmtree(home, ignore_errors=True)


def rebase(tickets=framework.TICKETS, seed=7, base=None, only=None, first=None, last=None, say=print):
    """Puts each solution of the chosen tickets on top of the references before it and saves the patches anew where
    they apply. Returns, and says, what does not apply or does not do what it should."""
    loaded = framework.load(tickets)
    chosen = {t.number for t in validate_long.selected(loaded, only, first, last)}
    found = []

    def report(ticket, text):
        found.append("%s: %s" % (ticket.id, text))
        say(found[-1])

    tmp = tempfile.mkdtemp(prefix="long-rebase.")
    try:
        if base:
            known = score.facts(seed, tickets)
        else:
            base, known = validate_long.base_world(None, seed, "", tmp, tickets)
        upto = max(chosen, default=0)
        proof = validate_long.Proof(base, known, loaded, 0, tmp)
        bench = validate_long.Bench(proof)
        solver = bench.solver
        for ticket in loaded[:upto]:
            before = validate_long.heads_of(solver)
            proof.heads[ticket.number - 1:] = [before]
            mine = ticket.number in chosen
            for name in ticket.wrongs() if mine else []:
                variant = "wrong/" + name
                if not ticket.patches(variant):
                    continue
                try:
                    solver.apply(ticket, variant)
                except RuntimeError as exc:
                    report(ticket, "does not apply: %s" % exc)
                else:
                    write_patches(solver, ticket, variant)
                validate_long.reset(solver, before)
            try:
                solver.apply(ticket)
            except RuntimeError as exc:
                report(ticket, "does not apply: %s" % exc)
                validate_long.reset(solver, before)
                proof.heads.append(before)
                continue
            if mine:
                write_patches(solver, ticket, "reference")
            solver.answers(ticket, "reference")
            for repo, line in ticket.changelog.items():
                solver.changelog(repo, line, ticket.id)
            for repo in framework.REPOS:
                make_run.commit(solver.repo(repo), ticket.id, solver.home)
            after = validate_long.heads_of(solver)
            proof.heads.append(after)
            if not mine:
                continue
            answers = validate_long.answer_of(solver, ticket)
            results = bench.checkout.hidden([ticket])[ticket.number]
            bad = validate_long.failing(bench.checks(ticket, results, answers, bench.checkout.same(before, after),
                                                     ticket.number))
            if bad:
                report(ticket, "the reference fails %s" % " ".join(bad))
            for name in ticket.wrongs():
                with open(os.path.join(ticket.folder, "wrong", name, "expect"), encoding="utf-8") as handle:
                    expect = sorted(handle.read().split())
                good, got = bench.solution(ticket, "wrong/" + name, True, expect)
                if not good and isinstance(got, list):
                    report(ticket, "wrong solution %s fails %s, not %s" % (name, " ".join(got) or "nothing",
                                                                           " ".join(expect)))
            validate_long.reset(solver, after)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("open", "save"):
        one = sub.add_parser(name)
        one.add_argument("id")
        one.add_argument("dir")
        one.add_argument("--variant", default="reference")
        one.add_argument("--seed", type=int, default=7)
    one = sub.add_parser("rebase")
    one.add_argument("--only", help="ids, comma separated")
    one.add_argument("--from", dest="first")
    one.add_argument("--to", dest="last")
    args = parser.parse_args(argv)
    if args.command == "rebase":
        found = rebase(only=args.only.split(",") if args.only else None, first=args.first, last=args.last)
        print("%d to look at" % len(found))
        return 1 if found else 0
    if args.command == "open":
        open_at(args.id, os.path.abspath(args.dir), args.seed)
    else:
        save(args.id, os.path.abspath(args.dir), args.variant)
    return 0


if __name__ == "__main__":
    sys.exit(main())
