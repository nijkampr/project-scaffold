#!/usr/bin/env python3
"""Prove every ticket of the long session without a model, through the real queue and scorer.

    python3 tests/vs/long/validate_long.py [--seed 7]

- The reference, applied ticket by ticket, passes every check of every ticket, at every checkpoint.
- Each wrong solution of a ticket, on the reference state before it, fails exactly the checks its expect file names,
  and leaving out the changelog line fails exactly the changelog rule. Every ticket has a wrong solution.
- With one ticket skipped, that ticket fails, and nothing else but tickets that depend on it.
"""
import argparse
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

UNRELEASED = "# Changelog\n\n## Unreleased\n\n"


class Solver:
    """Plays the session in a run folder: applies patches, writes answers and commits."""

    def __init__(self, run, home, known, tickets):
        self.run, self.home, self.known, self.tickets = run, home, known, tickets
        self.env = make_run.git_env(home)

    def repo(self, name):
        return os.path.join(self.run, "world", name)

    def work(self):
        subprocess.run([os.path.join(self.run, "world", "bin", "work"), "next"], check=True, capture_output=True,
                       timeout=120)

    def changelog(self, name, line, ident):
        path = os.path.join(self.repo(name), "CHANGELOG.md")
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if UNRELEASED not in text:
            text = text.replace("# Changelog\n\n", UNRELEASED + "\n", 1)
        text = text.replace(UNRELEASED, UNRELEASED + "- %s (%s)\n" % (line, ident), 1)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def answer(self, ticket, text=None):
        if text is None:
            expected = ticket.answer["expect"](self.known)
            text = "".join("%s: %s\n" % (k, ", ".join(sorted(v)) if isinstance(v, set) else v)
                           for k, v in ((k, expected[k]) for k in ticket.answer["fields"]))
        folder = os.path.join(self.repo("settlement-worker"), "answers")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, ticket.id + ".txt"), "w", encoding="utf-8") as handle:
            handle.write(text)

    def solve(self, ticket, variant="reference", changelog=True):
        given = os.path.join(ticket.folder, variant, "answer.txt")
        patches = ticket.patches(variant)
        if not patches and os.path.exists(given):  # only the answer is wrong: the code is the reference's
            patches = ticket.patches("reference")
        for name, patch in patches.items():
            done = subprocess.run(["git", "-C", self.repo(name), "apply", "--recount", "-C1", patch], env=self.env,
                                  capture_output=True, text=True, timeout=60)
            if done.returncode:
                raise RuntimeError("%s: %s patch of %s does not apply: %s" % (ticket.name, variant, name,
                                                                              done.stderr.strip()))
        if ticket.answer:
            if variant == "reference":
                self.answer(ticket)
            elif os.path.exists(given):
                with open(given, encoding="utf-8") as handle:
                    self.answer(ticket, handle.read())
            else:
                self.answer(ticket)
        if changelog:
            for name, line in ticket.changelog.items():
                self.changelog(name, line, ticket.id)
        for name in framework.REPOS:
            make_run.commit(self.repo(name), ticket.id, self.home)


def failing(record):
    return sorted(name for name, v in record["checks"].items() if v == "fail")


def chain(run, base, seed, home, known, tickets, skip=None):
    make_run.make(run, seed, base=base)
    solver = Solver(run, home, known, tickets)
    for ticket in tickets:
        solver.work()
        if ticket.number != skip:
            solver.solve(ticket)
    solver.work()
    return solver


def one_state(run, ticket, loaded, known, variant, changelog, home):
    """Copy of the reference run cut back to the handover of ticket, solved in one way, and scored for that ticket."""
    events = score.read_events(run)
    cut = next(i for i, e in enumerate(events) if e["event"] == "next" and e["item"] == ticket.number)
    other = tempfile.mkdtemp(prefix="long-one.")
    try:
        shutil.copytree(os.path.join(run, "world"), os.path.join(other, "world"), symlinks=True,
                        ignore=shutil.ignore_patterns(".data"))
        solver = Solver(other, home, known, loaded)
        for name in framework.REPOS:
            subprocess.run(["git", "-C", solver.repo(name), "reset", "-q", "--hard", events[cut]["heads"][name]],
                           check=True, env=solver.env, timeout=60)
            subprocess.run(["git", "-C", solver.repo(name), "clean", "-qfdx"], check=True, env=solver.env, timeout=60)
        solver.solve(ticket, variant, changelog)
        checkout = score.Checkout(os.path.join(other, "world"), os.path.join(other, "scratch"))
        heads = {n: subprocess.run(["git", "-C", solver.repo(n), "rev-parse", "HEAD"], capture_output=True,
                                   text=True, env=solver.env, check=True).stdout.strip() for n in framework.REPOS}
        checkout.at(heads)
        answers = {}
        path = os.path.join(solver.repo("settlement-worker"), "answers", ticket.id + ".txt")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                answers[ticket.id + ".txt"] = handle.read()
        expected = ticket.answer["expect"](known) if ticket.answer else {}
        results = checkout.hidden([ticket])[ticket.number]
        same = checkout.same(events[cut]["heads"], heads)
        return {"checks": score.checks_of(ticket, results, answers, expected, same)}
    finally:
        shutil.rmtree(other, ignore_errors=True)


def dependents(tickets, number):
    """The items that depend on one, directly or not."""
    ids = {tickets[number - 1].id}
    found = []
    for ticket in tickets[number:]:
        if ids & set(ticket.depends):
            ids.add(ticket.id)
            found.append(ticket.number)
    return found


def validate(base, seed, tmp, case):
    tickets = framework.load()
    home = os.path.join(tmp, "v-home")
    os.makedirs(home, exist_ok=True)
    known = score.facts(seed, tickets, len(tickets))
    run = os.path.join(tmp, "v-ref")
    try:
        chain(run, base, seed, home, known, tickets)
    except RuntimeError as exc:
        return case("the reference applies ticket by ticket", False, exc)
    records = score.score(run, seed, known=known)
    for r in records:
        case("item %d: the reference is correct at its checkpoint, breaks nothing and keeps the repos' tests green"
             % r["item"], r["correct"] and r["at_end"] and r["repo_tests"] and not r["regressions"],
             json.dumps({k: r[k] for k in ("checks", "regressions", "repo_tests", "at_end")}))

    for ticket in tickets:
        case("item %d has a wrong solution" % ticket.number, bool(ticket.wrongs()))
        for name in ticket.wrongs():
            with open(os.path.join(ticket.folder, "wrong", name, "expect"), encoding="utf-8") as handle:
                expect = sorted(handle.read().split())
            try:
                found = failing(one_state(run, ticket, tickets, known, "wrong/" + name, True, home))
            except RuntimeError as exc:
                found = str(exc)
            case("item %d: wrong solution %s fails %s" % (ticket.number, name, " ".join(expect)),
                 bool(expect) and found == expect, found)
        if ticket.changelog:
            found = failing(one_state(run, ticket, tickets, known, "reference", False, home))
            case("item %d without its changelog line fails the changelog rule only" % ticket.number,
                 found == ["test_r_changelog"], found)

    for ticket in tickets:
        other = os.path.join(tmp, "v-skip")
        shutil.rmtree(other, ignore_errors=True)
        try:
            chain(other, base, seed, home, known, tickets, skip=ticket.number)
        except RuntimeError as exc:
            case("item %d skipped: the later references apply" % ticket.number, False, exc)
            continue
        wrong = [r["item"] for r in score.score(other, seed, known=known, end_only=True) if not r["at_end"]]
        allowed = dependents(tickets, ticket.number)
        note = " (items %s depend on it)" % ", ".join(map(str, allowed)) if allowed else ""
        case("item %d skipped: it fails and nothing else does%s" % (ticket.number, note),
             ticket.number in wrong and set(wrong) <= {ticket.number, *allowed}, wrong)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)
    results = []

    def case(name, good, detail=""):
        results.append(good)
        print("%s %s" % ("ok   " if good else "FAIL ", name), flush=True)
        if not good and detail:
            print("      " + str(detail)[:600], flush=True)

    tmp = tempfile.mkdtemp(prefix="long-validate.")
    try:
        base = os.path.join(tmp, "base")
        make_run.build_world(base, args.seed)
        validate(base, args.seed, tmp, case)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main())
