#!/usr/bin/env python3
"""Write the patches of a ticket.

    python3 author.py open ID DIR    the repos in DIR as they are when ticket ID is handed out, with
                                     the references before it;
                                     for a case the bare world with its logs, records and tickets (--seed for another)
    python3 author.py save ID DIR [--variant wrong/NAME]    the changes made in DIR, as the patches of the ticket
    python3 author.py rebase [--only IDS] [--from ID] [--to ID]    after batches are merged: put the patches on top of
                                     the references before them, save those that apply, report the rest
    python3 author.py prepare CASE DIR [--seed N]    one case as a session gets it, to try or time a session on: a run
                                     folder like make_run.py's in DIR (new or empty, outside the checkout), at the week
                                     of the case and with a queue of this case only. Nothing of the items before it is
                                     done: a reference and its answer file in the history would show the session how
                                     another case was solved. DIR.prompt gets the prompt of the session. What grade needs
                                     (the seed and the commits) goes under --keys, away from DIR
    python3 author.py grade CASE DIR [--keys FOLDER]    judges what a session committed there, part by part: JSON on stdout, a line per
                                     part on stderr. Exit 0 when it is correct, 1 when not, 2 when it cannot be judged
    python3 author.py figures CASE [--seed N]    the size of a case: faults, reports, log lines, records and so on

Changelog lines are declared in ticket.py, so do not edit CHANGELOG.md in DIR.
"""
import argparse
import hashlib
import json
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
import work  # noqa: E402

START = os.path.join(HERE, "start.md")  # the prompt every session of the long task starts with
# What grade needs of a folder it prepared. A session could look beside its folder, and with the seed it could make the key.
KEYS = os.path.join(os.path.expanduser("~"), ".cache", "long-case-keys")
CHECKOUT = os.path.realpath(os.path.join(HERE, "..", "..", ".."))


def open_at(name, out, seed=7, tickets=framework.TICKETS, base=None):
    tickets_at, tickets = tickets, framework.load(tickets)
    home = tempfile.mkdtemp(prefix="long-author.")
    try:
        if base:
            shutil.copytree(base, os.path.join(out, "world"), symlinks=True)
        else:
            make_run.build_world(os.path.join(out, "world"), seed, tickets_at)
        solver = validate_long.Solver(out, home, None, tickets)
        solver.seed = seed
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
        if ticket.kind == "case":
            diff = ticket.pack.scene(solver.seed, make_run.now_of(ticket)).unfilled(diff)
        path = os.path.join(top, repo + ".patch")
        if diff:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(diff)
            written.append(path)
        elif os.path.exists(path):
            os.remove(path)
    return written


def save(name, out, variant, tickets=framework.TICKETS, seed=7):
    ticket = next(t for t in framework.load(tickets) if t.id == name)
    home = tempfile.mkdtemp(prefix="long-author.")
    try:
        solver = validate_long.Solver(out, home, None, [])
        solver.seed = seed
        for path in write_patches(solver, ticket, variant):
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
            others = [("right/" + name, []) for name in ticket.rights()]
            others += [("wrong/" + name, validate_long.expected_failures(ticket, name)) for name in ticket.wrongs()]
            for variant, _ in others if mine else []:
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
            for variant, expect in others:
                good, got = bench.solution(ticket, variant, True, expect)
                if not good and isinstance(got, list):
                    report(ticket, "%s solution %s fails %s, not %s" % (*variant.split("/"), " ".join(got) or "nothing",
                                                                        " ".join(expect) or "nothing"))
            validate_long.reset(solver, after)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return found


def case_of(name, tickets):
    found = next((t for t in tickets if t.id == name), None)
    if not found or found.kind != "case":
        raise ValueError("no case %s" % name)
    return found


def pack_digest(case):
    """Of the part of a case that is in the world."""
    return validate_long.digest([os.path.join(case.pack.folder, part) for part in ("pack.py", "code")])


def key_file(out, keys):
    """The file under keys that goes with a prepared folder. Its name says nothing about the folder or the case."""
    return os.path.join(keys, hashlib.sha256(os.path.realpath(out).encode()).hexdigest()[:24] + ".dat")


def prepare(name, out, seed=7, tickets=framework.TICKETS, keys=KEYS):
    """A run folder in which the next and only work item is the case. Returns the file with the prompt."""
    top, tickets = tickets, framework.load(tickets)
    case = case_of(name, tickets)
    if os.path.commonpath([CHECKOUT, os.path.realpath(out)]) == CHECKOUT:
        raise ValueError("%s is inside the checkout, where the session could read the hidden tests" % out)
    if os.path.exists(out) and (not os.path.isdir(out) or os.listdir(out)):
        raise ValueError("%s is not an empty folder" % out)
    beside = os.path.dirname(os.path.realpath(out))
    if os.path.commonpath([beside, os.path.realpath(keys)]) == beside:
        raise ValueError("%s is next to %s or in it, where the session could read the key" % (keys, out))
    tmp = tempfile.mkdtemp(prefix="long-author.")
    try:
        base, known = validate_long.base_world(None, seed, "", tmp, top)
        make_run.make(out, seed, base, top)
        solver = validate_long.Solver(out, os.path.join(tmp, "home"), known, tickets)
        for _ in tickets[:case.number - 1]:  # for the weeks that pass, the log lines and the tracker
            solver.work()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    queue = os.path.join(out, "queue")
    with open(os.path.join(queue, "backlog.dat"), "rb") as handle:
        item = work.unpack(handle.read())[case.number - 1]
    for entry in os.listdir(queue):
        if entry != item["part"]:
            os.remove(os.path.join(queue, entry))
    with open(os.path.join(queue, "backlog.dat"), "wb") as handle:
        handle.write(work.pack([dict(item, number=1)]))
    os.makedirs(keys, mode=0o700, exist_ok=True)
    with open(key_file(out, keys), "wb") as handle:  # scrambled like the queue, so that a search does not find it either
        handle.write(work.pack({"id": name, "pack": pack_digest(case), "known": {"seed": seed, "commits": known["commits"]}}))
    shutil.copyfile(START, out + ".prompt")
    return out + ".prompt"


def grade(name, out, tickets=framework.TICKETS, keys=KEYS):
    """The parts of the case at the commits and answer files that are in a prepared folder now, as score.py has them."""
    case = case_of(name, framework.load(tickets))
    try:
        with open(key_file(out, keys), "rb") as handle:
            made = work.unpack(handle.read())
    except FileNotFoundError:
        raise ValueError("%s was not made by prepare, or with other --keys: nothing about it in %s" % (out, keys))
    if made["id"] != name:
        raise ValueError("%s was prepared for %s" % (out, made["id"]))
    if made["pack"] != pack_digest(case):
        raise ValueError("the pack of %s has changed since %s was prepared" % (name, out))
    known = made["known"]
    work.WORLD = os.path.join(out, "world")
    state = work.state()
    moments = {e["event"]: e["epoch"] for e in reversed(score.read_events(out))}  # the first of each
    tmp = tempfile.mkdtemp(prefix="long-grade.")
    try:
        checkout = score.Checkout(work.WORLD, tmp)
        checkout.at(state["heads"])
        results = checkout.hidden([case], [case], state["answers"], known)[case.number]
        expected = score.expected_of(case, known, [])
        checks = score.checks_of(case, results, state["answers"], expected)
        green = checkout.own_tests(make_run.now_of(case))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    timed = "next" in moments and "done" in moments
    return {"id": name, "seed": known["seed"], "correct": all(v == "pass" for v in checks.values()), "checks": checks,
            "faults": score.faults_of(case, results, known),
            "answer_wrong": expected["wrong_lines"](state["answers"].get(name + ".txt", "")), "repo_tests": green,
            "dirty": state["dirty"],
            "minutes": round((moments["done"] - moments["next"]) / 60, 1) if timed else None}, checkout.said


def say_grade(found, said):
    for part, value in found["checks"].items():
        print("%s %s%s" % (value, part, " (%s)" % " ".join(found["answer_wrong"]) if part == "answer"
                           and found["answer_wrong"] else ""), file=sys.stderr)
    for text in score.say_faults(found["faults"]):
        print("faults put right, " + text, file=sys.stderr)
    if said.strip():
        print(said.strip()[-3000:], file=sys.stderr)
    for repo in [r for r, dirty in found["dirty"].items() if dirty]:
        print("note: %s has changes that are not committed, and they do not count" % repo, file=sys.stderr)
    if not found["repo_tests"]:
        print("note: the tests of the repos fail", file=sys.stderr)
    print("%s is %s" % (found["id"], "correct" if found["correct"] else "wrong"), file=sys.stderr)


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
    one = sub.add_parser("prepare")
    one.add_argument("id")
    one.add_argument("dir")
    one.add_argument("--seed", type=int, default=7)
    one.add_argument("--keys", default=KEYS, help="a folder the session does not get to see (default: %(default)s)")
    one = sub.add_parser("grade")
    one.add_argument("id")
    one.add_argument("dir")
    one.add_argument("--keys", default=KEYS)
    one = sub.add_parser("figures")
    one.add_argument("id")
    one.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    if args.command in ("prepare", "grade"):
        out = os.path.abspath(args.dir)
        try:
            if args.command == "prepare":
                prompt = prepare(args.id, out, args.seed, keys=os.path.abspath(args.keys))
                print("prompt: %s\nstart in: %s\nfirst on PATH: %s" % (prompt, os.path.join(
                    out, "world", "settlement-worker"), os.path.join(out, "world", "bin")))
                return 0
            found, said = grade(args.id, out, keys=os.path.abspath(args.keys))
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            print("author.py: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(found, indent=1))
        say_grade(found, said)
        return 0 if found["correct"] else 1
    if args.command == "figures":
        try:
            case = case_of(args.id, framework.load())
        except ValueError as exc:
            print("author.py: %s" % exc, file=sys.stderr)
            return 2
        for what, number in validate_long.figures(case, args.seed).items():
            print("%6d %s" % (number, what))
        return 0
    if args.command == "rebase":
        found = rebase(only=args.only.split(",") if args.only else None, first=args.first, last=args.last)
        print("%d to look at" % len(found))
        return 1 if found else 0
    if args.command == "open":
        open_at(args.id, os.path.abspath(args.dir), args.seed)
    else:
        save(args.id, os.path.abspath(args.dir), args.variant, seed=args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
