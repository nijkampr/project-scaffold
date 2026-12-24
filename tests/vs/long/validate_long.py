#!/usr/bin/env python3
"""Prove the tickets of the long session without a model, with the scorer's checks.

    python3 tests/vs/long/validate_long.py [--only T011,T012] [--from T011] [--to T030] [--jobs N]

The reference is applied ticket by ticket, once; the commit after each ticket is its snapshot. For each ticket:

- At its snapshot, its checks and those of all tickets before it pass, and the repos' own tests are green.
- Each wrong solution, on the snapshot before it, fails exactly the checks its expect file names, and leaving out the
  changelog line fails exactly the changelog rule. Every ticket has a wrong solution.
- Skipped, it fails, and nothing else does but tickets that depend on it. That is tried by taking its patch back out of
  the last snapshot; where later tickets changed the same lines, the later patches are applied again without it.

A proof that passed is kept under --cache by the content of what it rests on, and not run again. The range options
pick the tickets to prove; the chain is built up to the last of them, and a skip is judged against that stretch.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import framework  # noqa: E402
import make_run  # noqa: E402
import score  # noqa: E402

UNRELEASED = "# Changelog\n\n## Unreleased\n\n"
CACHE = os.path.join(tempfile.gettempdir(), "long-proofs-%d" % os.getuid())
JOBS = min(8, os.cpu_count() or 1)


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
        """The answer file of a ticket: the right one, or text. In text, "field: {right}" stands for the right value,
        which for a commit or a deploy differs with the seed."""
        if text is None:
            text = "".join("%s: {right}\n" % field for field in ticket.answer["fields"])
        if "{right}" in text:
            expected = score.expected_of(ticket, self.known, self.tickets)
            for field in ticket.answer["fields"]:
                value = expected[field]
                line = "%s: %s" % (field, ", ".join(sorted(value)) if isinstance(value, set) else value)
                text = re.sub(r"^%s: \{right\}$" % field, lambda _: line, text, flags=re.M)
            if "{right}" in text:
                raise RuntimeError("%s: {right} for a field it does not ask: %s" % (ticket.name, text.strip()))
        folder = os.path.join(self.repo("settlement-worker"), "answers")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, ticket.id + ".txt"), "w", encoding="utf-8") as handle:
            handle.write(text)

    def apply(self, ticket, variant="reference"):
        """The patches of one solution, not committed. RuntimeError where one does not apply."""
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
    def solve(self, ticket, variant="reference", changelog=True):
        given = os.path.join(ticket.folder, variant, "answer.txt")
        self.apply(ticket, variant)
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


def git(repo, env, *args):
    return subprocess.run(["git", "-c", "core.hooksPath=" + os.devnull, "-C", repo] + list(args), check=True, env=env,
                          capture_output=True, text=True, timeout=120).stdout


def reset(solver, heads):
    for name in framework.REPOS:
        git(solver.repo(name), solver.env, "reset", "-q", "--hard", heads[name])
        git(solver.repo(name), solver.env, "clean", "-qfdx")


def heads_of(solver):
    return {name: git(solver.repo(name), solver.env, "rev-parse", "HEAD").strip() for name in framework.REPOS}


def clone(source, top, home, known, tickets):
    """A Solver on clones of the three repos found in source."""
    solver = Solver(top, home, known, tickets)
    for name in framework.REPOS:
        os.makedirs(os.path.dirname(solver.repo(name)), exist_ok=True)
        git(source, solver.env, "clone", "-q", "--no-hardlinks", os.path.join(source, name), solver.repo(name))
    return solver


def answer_of(solver, ticket):
    path = os.path.join(solver.repo("settlement-worker"), "answers", ticket.id + ".txt")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return {ticket.id + ".txt": handle.read()}


def failing(checks):
    return sorted(name for name, v in checks.items() if v == "fail")


class Bench:
    """One worker's repos: moved to a snapshot, changed, and checked in place."""

    def __init__(self, proof):
        self.proof = proof
        top = tempfile.mkdtemp(prefix="bench.", dir=proof.tmp)
        self.solver = clone(proof.chain, os.path.join(top, "run"), proof.home, proof.known, proof.tickets)
        self.checkout = score.Checkout(os.path.join(top, "run", "world"), top, in_place=True)

    def checks(self, ticket, results, answers, same, upto):
        expected = score.expected_of(ticket, self.proof.known, self.proof.tickets)
        return score.checks_of(ticket, results, answers, expected, same,
                               score.retired(ticket, self.proof.tickets[:upto]))

    def untouched(self, ticket):
        """Whether the reference left the repos alone, asked only of a ticket that must."""
        heads = self.proof.heads
        return ticket.unchanged and self.checkout.same(heads[ticket.number - 1], heads[ticket.number])

    def reference(self, ticket):
        n, heads = ticket.number, self.proof.heads
        reset(self.solver, heads[n])
        results = self.checkout.hidden(self.proof.tickets[:n])
        wrong = {}
        for one in self.proof.tickets[:n]:
            m = one.number
            answers = {one.id + ".txt": self.proof.answers.get(m, "")}
            bad = failing(self.checks(one, results[m], answers, self.untouched(one), n))
            if bad:
                wrong[one.id] = bad
        green = self.checkout.own_tests()
        return not wrong and green, {"failing": wrong, "repo_tests": green}

    def solution(self, ticket, variant, changelog, expect):
        before = self.proof.heads[ticket.number - 1]
        reset(self.solver, before)
        try:
            self.solver.solve(ticket, variant, changelog)
        except RuntimeError as exc:
            return False, str(exc)
        results = self.checkout.hidden([ticket])[ticket.number]
        same = self.checkout.same(before, heads_of(self.solver))
        found = failing(self.checks(ticket, results, answer_of(self.solver, ticket), same, ticket.number))
        return bool(expect) and found == expect, found

    def without(self, ticket):
        """The repos as they are without this ticket. Returns the tickets whose patch no longer applies."""
        n, last = ticket.number, len(self.proof.heads) - 1
        reset(self.solver, self.proof.heads[last])
        try:
            for name, patch in ticket.patches("reference").items():
                git(self.solver.repo(name), self.solver.env, "apply", "-R", "--recount", "-C1", patch)
            for name in ticket.changelog:
                path = os.path.join(self.solver.repo(name), "CHANGELOG.md")
                with open(path, encoding="utf-8") as handle:
                    lines = handle.read().split("\n")
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write("\n".join(x for x in lines if not x.endswith("(%s)" % ticket.id)))
            return []
        except subprocess.CalledProcessError:  # later tickets changed the same lines: apply them again without it
            reset(self.solver, self.proof.heads[n - 1])
            lost = []
            for later in self.proof.tickets[n:last]:
                try:
                    self.solver.solve(later)
                except RuntimeError:
                    lost.append(later.number)
                    reset(self.solver, heads_of(self.solver))
            return lost

    def skip(self, ticket, allowed):
        n, last = ticket.number, len(self.proof.heads) - 1
        lost = self.without(ticket)
        results = self.checkout.hidden(self.proof.tickets[:last])
        wrong = []
        for one in self.proof.tickets[:last]:
            m = one.number
            answers = {} if m == n else {one.id + ".txt": self.proof.answers.get(m, "")}
            same = m == n or self.untouched(one)
            if failing(self.checks(one, results[m], answers, same, last)):
                wrong.append(m)
        good = n in wrong and set(wrong) <= {n, *allowed} and set(lost) <= set(allowed)
        return good, {"failing": wrong, "do not apply without it": lost}


def dependents(tickets, number):
    """The items that depend on one, directly or not."""
    ids = {tickets[number - 1].id}
    found = []
    for ticket in tickets[number:]:
        if ids & set(ticket.depends):
            ids.add(ticket.id)
            found.append(ticket.number)
    return found


def digest(paths):
    """A hash of the contents of files and folders."""
    found = hashlib.sha256()
    for top in paths:
        walked = [(top, [], [""])] if os.path.isfile(top) else os.walk(top)
        for folder, inner, names in walked:
            inner[:] = sorted(d for d in inner if d != "__pycache__")
            for name in sorted(names):
                path = os.path.join(folder, name) if name else folder
                with open(path, "rb") as handle:
                    data = handle.read()
                found.update(("%s %d " % (os.path.relpath(path, top), len(data))).encode() + data)
    return found.hexdigest()


def tool_digest(tickets=framework.TICKETS):
    """Of all that is not a ticket: the generator, this task's code and the evidence that is part of the world."""
    own = sorted(os.path.join(HERE, n) for n in os.listdir(HERE) if n.endswith(".py") and n != "test_long.py")
    evidence = make_run.long_world.evidence_of(tickets)
    return digest(own + [os.path.join(os.path.dirname(HERE), "incident")]
                  + ([evidence] if os.path.isdir(evidence) else []))


def base_world(cache, seed, tool, tmp, tickets=framework.TICKETS):
    """(world folder, facts) of a seed, built once per content of the generator."""
    home = os.path.join(tmp, "home")
    os.makedirs(home, exist_ok=True)
    kept = os.path.join(cache, "world-%d-%s" % (seed, tool[:16])) if cache else os.path.join(tmp, "base")
    if not os.path.exists(os.path.join(kept, "facts.json")):
        os.makedirs(cache or tmp, exist_ok=True)
        fresh = tempfile.mkdtemp(prefix="new-world.", dir=cache or tmp)
        inside = os.path.join(fresh, "world")
        key = make_run.build_world(inside, seed, tickets)
        with open(os.path.join(fresh, "facts.json"), "w", encoding="utf-8") as handle:
            json.dump(score.facts_of(inside, key, home), handle)
        try:
            os.rename(fresh, kept)
        except OSError:  # another run got there first
            shutil.rmtree(fresh, ignore_errors=True)
    with open(os.path.join(kept, "facts.json"), encoding="utf-8") as handle:
        return os.path.join(kept, "world"), json.load(handle)


def selected(tickets, only=None, first=None, last=None):
    ids = [t.id for t in tickets]
    for ident in list(only or []) + [i for i in (first, last) if i]:
        if ident not in ids:
            raise ValueError("no ticket %s" % ident)
    return [t for t in tickets if (not only or t.id in only) and (not first or t.id >= first)
            and (not last or t.id <= last)]


class Proof:
    """The chain of reference snapshots of the tickets up to the last one asked for."""

    def __init__(self, base, known, tickets, upto, tmp):
        self.tmp, self.known, self.tickets = tmp, known, tickets
        self.home = os.path.join(tmp, "home")
        os.makedirs(self.home, exist_ok=True)
        top = os.path.join(tmp, "chain")
        solver = clone(base, top, self.home, known, tickets)
        self.chain = os.path.join(top, "world")
        self.heads, self.answers = [heads_of(solver)], {}
        for ticket in tickets[:upto]:
            solver.solve(ticket)
            self.heads.append(heads_of(solver))
            self.answers[ticket.number] = answer_of(solver, ticket).get(ticket.id + ".txt", "")


def validate(base, seed, tmp, case, tickets=framework.TICKETS, only=None, first=None, last=None, jobs=1, cache=CACHE, known=None):
    """case(name, good, detail) is called per proof. base: a world from build_world, or None to take one from the
    cache."""
    loaded = framework.load(tickets)
    chosen = selected(loaded, only, first, last)
    if not chosen:
        raise ValueError("no ticket in that range")
    upto = chosen[-1].number
    tmp = tempfile.mkdtemp(prefix="proof.", dir=tmp)
    tool = tool_digest(tickets)
    if base:
        known = known or score.facts(seed, tickets)
    else:
        base, known = base_world(cache, seed, tool, tmp, tickets)
    try:
        proof = Proof(base, known, loaded, upto, tmp)
    except RuntimeError as exc:
        return case("the reference applies ticket by ticket", False, exc)

    folders = [digest([t.folder]) for t in loaded[:upto]]
    units = []  # (name, what it rests on, function of a bench)
    for ticket in chosen:
        n, resting = ticket.number, folders[:ticket.number]
        units.append(("item %d: the reference is correct at its snapshot, breaks nothing and keeps the repos' tests "
                      "green" % n, resting, lambda b, t=ticket: b.reference(t)))
        units.append(("item %d has a wrong solution" % n, None,
                      lambda b, t=ticket: (bool(t.wrongs()), "")))
        for name in ticket.wrongs():
            with open(os.path.join(ticket.folder, "wrong", name, "expect"), encoding="utf-8") as handle:
                expect = sorted(handle.read().split())
            units.append(("item %d: wrong solution %s fails %s" % (n, name, " ".join(expect)), resting,
                          lambda b, t=ticket, v=name, e=expect: b.solution(t, "wrong/" + v, True, e)))
        if ticket.changelog:
            units.append(("item %d without its changelog line fails the changelog rule only" % n, resting,
                          lambda b, t=ticket: b.solution(t, "reference", False, ["test_r_changelog"])))
        allowed = dependents(loaded[:upto], n)
        note = " (items %s depend on it)" % ", ".join(map(str, allowed)) if allowed else ""
        units.append(("item %d skipped: it fails and nothing else does%s" % (n, note), folders,
                      lambda b, t=ticket, a=allowed: b.skip(t, a)))

    benches = threading.local()

    def run(unit):
        name, resting, function = unit
        mark = None
        if resting is not None and cache:
            key = hashlib.sha256(json.dumps([tool, seed, name, resting]).encode()).hexdigest()
            mark = os.path.join(cache, "ok", key)
            if os.path.exists(mark):
                return name + " (cached)", True, ""
        if resting is not None and not hasattr(benches, "bench"):
            benches.bench = Bench(proof)
        try:
            good, detail = function(getattr(benches, "bench", None))
        except (subprocess.SubprocessError, RuntimeError, OSError) as exc:
            good, detail = False, exc
        if good and mark:
            os.makedirs(os.path.dirname(mark), exist_ok=True)
            open(mark, "w").close()
        return name, good, "" if good else json.dumps(detail, default=str)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        for name, good, detail in pool.map(run, units):
            case(name, good, detail)
    shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--only", help="ids, comma separated")
    parser.add_argument("--from", dest="first", help="this id and all after it")
    parser.add_argument("--to", dest="last", help="all up to this id")
    parser.add_argument("--jobs", type=int, default=JOBS, help="proofs at a time (default: %(default)s)")
    parser.add_argument("--cache", default=CACHE, help="where passed proofs are kept (default: %(default)s)")
    parser.add_argument("--no-cache", action="store_true")
    args = parser.parse_args(argv)
    results = []

    def case(name, good, detail=""):
        results.append(good)
        print("%s %s" % ("ok   " if good else "FAIL ", name), flush=True)
        if not good and detail:
            print("      " + str(detail)[:600], flush=True)

    tmp = tempfile.mkdtemp(prefix="long-validate.")
    try:
        validate(None, args.seed, tmp, case, only=args.only.split(",") if args.only else None, first=args.first,
                 last=args.last, jobs=args.jobs, cache=None if args.no_cache else os.path.abspath(args.cache))
    except ValueError as exc:
        sys.exit("validate_long.py: %s" % exc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main())
