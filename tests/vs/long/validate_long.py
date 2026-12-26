#!/usr/bin/env python3
"""Prove the tickets of the long session without a model, with the scorer's checks.

    python3 tests/vs/long/validate_long.py [--only T011,T012] [--from T011] [--to T030] [--jobs N]
    python3 tests/vs/long/validate_long.py --only C001 --alone
    python3 tests/vs/long/validate_long.py --queue long --only Q001,Q002

The reference is applied ticket by ticket, once; the commit after each ticket is its snapshot. For each ticket:

- At its snapshot, its checks and those of all tickets before it pass, and the repos' own tests are green.
- Each wrong solution, on the snapshot before it, fails exactly the checks its expect file names, and leaving out the
  changelog line fails exactly the changelog rule. Every ticket has a wrong solution.
- Each other right solution (right/) passes all checks.
- Skipped, it fails, and nothing else does but tickets that depend on it. That is tried by taking its patch back out of
  the last snapshot; where later tickets changed the same lines, the later patches are applied again without it.

A case is proved part by part, and more is asked of it: see case_units. The cases that were picked are proved on a
second seed as well, in a chain without the tickets. --alone does that on both seeds, the quick way for one case.

A proof that passed is kept under --cache by the content of what it rests on, and not run again. The range options
pick the tickets to prove; the chain is built up to the last of them, and a skip is judged against that stretch.
"""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casebench  # noqa: E402
import framework  # noqa: E402
import make_run  # noqa: E402
import packs  # noqa: E402
import queues  # noqa: E402
import score  # noqa: E402
import spoil  # noqa: E402

UNRELEASED = "# Changelog\n\n## Unreleased\n\n"
CACHE = os.path.join(tempfile.gettempdir(), "long-proofs-%d" % os.getuid())
JOBS = min(8, os.cpu_count() or 1)


class Solver:
    """Plays the session in a run folder: applies patches, writes answers and commits."""

    def __init__(self, run, home, known, tickets):
        self.run, self.home, self.known, self.tickets = run, home, known, tickets
        self.seed = known["seed"] if known else 7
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

    def answers(self, ticket, variant):
        """The answer file that goes with a solution. Without the facts of the world there is none."""
        given = os.path.join(ticket.folder, variant, "answer.txt")
        if ticket.kind == "case" and self.known:
            text = score.scene_of(ticket, self.known).answer(ticket.solution_answer(variant), self.known["commits"])
            self.write_answer(ticket, text)
        elif ticket.answer and self.known:
            text = None
            if variant != "reference" and os.path.exists(given):
                with open(given, encoding="utf-8") as handle:
                    text = handle.read()
            self.answer(ticket, text)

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
        self.write_answer(ticket, text)

    def write_answer(self, ticket, text):
        folder = os.path.join(self.repo("settlement-worker"), "answers")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, ticket.id + ".txt"), "w", encoding="utf-8") as handle:
            handle.write(text)

    def patch(self, ticket, path, *how):
        """Applies one patch to the repo it is named after. Raises CalledProcessError where it does not apply."""
        repo = self.repo(os.path.basename(path)[:-len(".patch")])
        if ticket.kind == "case":
            text = ticket.pack.scene(self.seed, make_run.now_of(ticket)).patch(path)
        else:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        subprocess.run(["git", "-C", repo, "apply", *how, "--recount", "-C1"], env=self.env, input=text, check=True,
                       capture_output=True, text=True, timeout=60)

    def apply(self, ticket, variant="reference"):
        """The patches of one solution, not committed. RuntimeError where one does not apply."""
        given = os.path.join(ticket.folder, variant, "answer.txt")
        patches = ticket.patches(variant)
        if not patches and os.path.exists(given):  # only the answer is wrong: the code is the reference's
            patches = ticket.patches("reference")
        for name, patch in patches.items():
            try:
                self.patch(ticket, patch)
            except subprocess.CalledProcessError as exc:
                raise RuntimeError("%s: %s patch of %s does not apply: %s" % (ticket.name, variant, name,
                                                                              exc.stderr.strip()))

    def solve(self, ticket, variant="reference", changelog=True):
        self.apply(ticket, variant)
        self.answers(ticket, variant)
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


def by_fault(parts, faults):
    """The parts that fail, with the fault behind each: "cause:door". A part that fails by something else keeps its name."""
    found = []
    for part in parts:
        wrong = [name for name, ok in faults.get(part, {}).items() if not ok]
        found += ["%s:%s" % (part, name) for name in wrong] or [part]
    return sorted(found)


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
        given = {ticket.id + ".txt": self.proof.answers.get(n, "")}
        results = self.checkout.hidden(self.proof.tickets[:n], [ticket], given, self.proof.known)
        wrong = {}
        for one in self.proof.tickets[:n]:
            m = one.number
            answers = {one.id + ".txt": self.proof.answers.get(m, "")}
            bad = failing(self.checks(one, results[m], answers, self.untouched(one), n))
            if bad:
                wrong[one.id] = bad
        green = self.checkout.own_tests(make_run.now_of(ticket))
        return not wrong and green, {"failing": wrong, "repo_tests": green}

    def solution(self, ticket, variant, changelog, expect):
        """Whether it fails exactly what is expected, which is nothing for one in right/."""
        before = self.proof.heads[ticket.number - 1]
        reset(self.solver, before)
        try:
            self.solver.solve(ticket, variant, changelog)
        except RuntimeError as exc:
            return False, str(exc)
        return self.compare(ticket, before, expect, variant.startswith("right/"))

    def compare(self, ticket, before, expect, right=False):
        given = answer_of(self.solver, ticket)
        results = self.checkout.hidden([ticket], [ticket], given, self.proof.known)[ticket.number]
        same = self.checkout.same(before, heads_of(self.solver))
        found = failing(self.checks(ticket, results, given, same, ticket.number))
        if ticket.kind == "case":
            found = by_fault(found, score.faults_of(ticket, results, self.proof.known))
        if ticket.kind == "case" and found != sorted(expect):
            return False, "fails %s: %s" % (" ".join(found) or "nothing", self.checkout.said[-900:])
        return (right or bool(expect)) and found == sorted(expect), found

    def without(self, ticket):
        """The repos as they are without this ticket. Returns the tickets whose patch no longer applies."""
        n, last = ticket.number, len(self.proof.heads) - 1
        reset(self.solver, self.proof.heads[last])
        try:
            for patch in ticket.patches("reference").values():
                self.solver.patch(ticket, patch, "-R")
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


def case_units(case, resting):
    """(name, what it rests on, function of a bench) of what is asked of a case beside its solutions."""
    n = case.number
    open_parts = [p for p in case.parts() if p != "sibling" or case.sibling == "same fault"]
    return [("item %d (%s): %s" % (n, case.id, name), resting, function) for name, function in (
        ("left alone it fails %s" % " ".join(open_parts), lambda b: untouched_case(b, case, open_parts)),
        ("every part has a wrong solution that fails that part only", lambda b: single_parts(case)),
        ("every fault has a wrong solution that misses that one only", lambda b: each_fault(case)),
        ("it has other right solutions, each of another design", lambda b: designs(case)),
        ("its patches stay within its own files", lambda b: own_files(case)),
        ("nothing in it speaks of who does the work", lambda b: organises(case)),
        ("what the answer needs is in the world it is handed out in, and so is the false lead",
         lambda b: evidence(b, case)),
        ("every part is asked for by something a session can read, not by the page about faults alone",
         lambda b: asked_for(b, case)),
        ("it weighs what its size says", lambda b: weight(case)),
        ("made twice with the same seed, its world and its key are the same",
         lambda b: same_again(case, b.proof.known["seed"])),
        ("its world can be made with seeds %d to %d" % (SEEDS[0], SEEDS[-1]), lambda b: other_seeds(case)),
        ("no search for a word of the request, or for what is obvious, shows the cause", lambda b: searches(b, case)),
        ("every night job its pages speak of runs in the check, and what a repair may change is there",
         lambda b: nights(case)),
        ("no assertion of its hidden tests can go without a proof that fails",
         lambda b: spoiled(case, b.proof.known["seed"])),
        ("the way to the answer is as long as its size says, and can be walked", lambda b: trail(b, case)))]


def untouched_case(bench, case, expect):
    before, names = bench.proof.heads[case.number - 1], fault_names(case)
    reset(bench.solver, before)
    return bench.compare(case, before, by_fault(expect, {part: dict.fromkeys(names, False) for part in ("cause", "repair")}
                                                if len(names) > 1 else {}))


def fault_names(case):
    return [fault["name"] for fault in case.pack.scene(7, make_run.now_of(case)).truth["faults"]]


def expected_failures(ticket, name):
    with open(os.path.join(ticket.folder, "wrong", name, "expect"), encoding="utf-8") as handle:
        return sorted(handle.read().split())


def single_parts(case):
    fails = [{token.split(":")[0] for token in expected_failures(case, w)} for w in case.wrongs()]
    alone = {part for parts in fails if len(parts) == 1 for part in parts}
    missing = [p for p in case.parts() if p not in alone and p != "changelog"]  # that one has a proof of its own
    return not missing, {"no wrong solution for": missing}


def each_fault(case):
    """A case with more than one fault has a hidden test, a check of the repair and a wrong solution for each."""
    names = fault_names(case)
    if len(names) < 2:
        return bool(case.wrongs()), "no wrong solution"
    expected = [expected_failures(case, w) for w in case.wrongs()]
    only = [{token.split(":")[1] for token in tokens if ":" in token} for tokens in expected]
    bad = ["%s: no wrong solution misses it alone" % name for name in names if {name} not in only]
    bad += ["%s: no hidden test test_cause_%s_*" % (name, name) for name in names
            if not any(test.startswith("test_cause_%s_" % name) for test in case.test_names())]
    bad += ["%s: no fault of this case" % name for name in sorted(set().union(*only) - set(names))]
    return not bad, bad


# A right solution that does it another way is what finds a hidden test that asks for more than anybody asked for.
RIGHTS = {"light": 2, "heavy": 4}


def code_of(case, variant):
    """The lines a solution changes in code: not in the tests, the pages or a file with data."""
    found = []
    for repo, patch in sorted(case.patches(variant).items()):
        with open(patch, encoding="utf-8") as handle:
            for part in re.split(r"(?m)^(?=diff --git )", handle.read()):
                path = re.match(r"diff --git a/(\S+)", part)
                if path and path.group(1).endswith((".py", ".sh", ".sql")) and not path.group(1).startswith("tests/"):
                    found += [repo + path.group(1)] + [re.sub(r"\s+", " ", line) for line in part.split("\n")
                                                       if re.match(r"[+-](?![+-])\s*[^\s#]", line)]
    return found


def designs(case):
    """An answer file with other evidence is a right solution too, but no other design."""
    seen, same = [code_of(case, "reference")], []
    for name in case.rights():
        code = code_of(case, "right/" + name)
        if code and code not in seen:
            seen.append(code)
        else:
            same.append(name)
    least = RIGHTS[case.size]
    return len(seen) > least, "right/ has %d other designs and a %s case needs %d. The same code as another: %s" % (
        len(seen) - 1, case.size, least, " ".join(same) or "none")


def own_files(case):
    bad = []
    for variant in ["reference"] + ["right/" + name for name in case.rights()] + ["wrong/" + n for n in case.wrongs()]:
        for repo, patch in case.patches(variant).items():
            with open(patch, encoding="utf-8") as handle:
                paths = re.findall(r"^diff --git a/(\S+) b/(\S+)$", handle.read(), re.M)
            bad += ["%s: %s/%s" % (variant, repo, p) for pair in paths for p in set(pair) if not case.pack.owns(repo,
                                                                                                                p)]
    return not bad, bad


def texts_of(case, scene):
    """Every text a session gets to see of a case: (where, text)."""
    yield "ticket", case.title + "\n" + case.text
    yield "runbook", packs.runbook()
    for repo, _, _, subject, _ in case.pack.commits:
        yield "commit", subject
    for repo, files in case.pack.sources.items():
        for path, text in files.items():
            yield repo + "/" + path, text
    yield "tracker", json.dumps(scene.tickets, ensure_ascii=False, indent=0)
    yield "settings", json.dumps(scene.settings, ensure_ascii=False, indent=0)
    for name, text in list(scene.files.items()) + list(scene.stores.items()):
        yield name, text


def organises(case):
    scene = case.pack.scene(7, make_run.now_of(case))
    bad = ["%s: %s" % (where, hit.group(0)) for where, text in texts_of(case, scene)
           for hit in [packs.ORGANISE.search(text)] if hit]
    return not bad, bad


# A case that is to keep a session busy for a while has to have at least this. The first case that was timed had 3 faults,
# 14 reports, 5 modules and causes in 2 repos, and took a model 18 turns.
HEAVY = {"faults": 4, "false leads": 2, "reports": 14, "repos with a cause": 3, "repos with log lines": 3,
         "days with log lines": 10, "log lines": 30000, "modules": 7, "commits": 14, "files the reference touches": 15,
         "stores the repair changes": 4, "tables the repair changes": 6, "characters of code, pages and tickets": 50000}
MOST_REPORTS = 20
# What TRAIL of a heavy case has to have: commands, places they look in, and how many need the one before them in a row.
TRAIL = {"commands": 25, "places": 20, "in a row": 5}
FEW = 40  # a word that hits no more lines than this is a search somebody reads to the end
FILLER = {"came", "every", "gets", "last", "once"}  # words nobody searches for
PAGE = "docs/production-faults.md"
SEEDS = range(1, 31)


def figures(case, seed=7):
    """The size of a case: {what: number}."""
    scene = case.pack.scene(seed, make_run.now_of(case))
    changed = casebench.Bench(case.pack.folder, seed, make_run.now_of(case), "", "").changed()
    homes = {job: repo for repo, _, job, _ in case.pack.modules}
    touched = 0
    for patch in case.patches("reference").values():
        with open(patch, encoding="utf-8") as handle:
            touched += len(re.findall(r"^diff --git ", handle.read(), re.M))
    return {"faults": len(scene.truth["faults"]), "false leads": len(scene.truth["leads"]),
            "reports": len(scene.truth["reports"]), "modules": len(case.pack.modules),
            "repos with log lines": len({homes[name.split("/")[1]] for name in scene.files}),
            "days with log lines": len({name.rsplit("/", 1)[1] for name in scene.files}),
            "log lines": sum(text.count("\n") for text in scene.files.values()),
            "records": sum(text.count("INSERT INTO") for text in scene.stores.values()),
            "tracker tickets": len(scene.tickets), "deploys": len(scene.deploys), "settings": len(scene.settings),
            "commits": len(case.pack.commits), "files the reference touches": touched,
            "repos with a cause": len({fault["cause"][0] for fault in scene.truth["faults"]}),
            "stores the repair changes": len(changed), "tables the repair changes": sum(map(len, changed.values())),
            "characters of code, pages and tickets": sum(len(text) for files in case.pack.sources.values()
                                                          for text in files.values()) + len(json.dumps(scene.tickets))}


def weight(case):
    if case.size != "heavy":
        return True, ""
    has = figures(case)
    short = {what: has[what] for what, least in HEAVY.items() if has[what] < least}
    return not short and has["reports"] <= MOST_REPORTS, short or has


def other_seeds(case):
    """A pack that looks for a record of some kind may find none with another seed. The size stays the same as well."""
    bad, sizes = [], {}
    for seed in SEEDS:
        try:
            scene = packs.Scene(case.pack, seed, make_run.now_of(case))
        except Exception as exc:  # whatever the code of a pack runs into
            bad.append("seed %d: %s %s" % (seed, type(exc).__name__, exc))
        else:
            sizes.setdefault(tuple(len(scene.truth[what]) for what in ("faults", "leads", "reports")), []).append(seed)
    if len(sizes) > 1:
        bad.append("faults, false leads and reports differ with the seed: %s" % sizes)
    return not bad, bad


_AGAIN = """import datetime, hashlib, json, sys
sys.path.insert(0, sys.argv[1])
import packs
print(json.dumps({part: hashlib.sha256(text.encode()).hexdigest() for part, text in packs.load(sys.argv[2]).scene(
    int(sys.argv[3]), datetime.datetime.fromisoformat(sys.argv[4])).written().items()}))
"""


def same_again(case, seed):
    """The world and the key, made in processes that order the members of a set differently. Two orders are not enough: a set
    of two names has the same order in half of them."""
    made = []
    for order in map(str, range(1, 9)):
        done = subprocess.run([sys.executable, "-c", _AGAIN, HERE, case.pack.folder, str(seed),
                               make_run.now_of(case).isoformat()], capture_output=True, text=True, timeout=300,
                              env=dict(os.environ, PYTHONHASHSEED=order, PYTHONDONTWRITEBYTECODE="1"))
        if done.returncode:
            return False, done.stderr[-600:]
        made.append(json.loads(done.stdout))
    bad = ["not the same the second time: " + part for part in made[0]
           if len({one[part] for one in made}) > 1]
    return not bad, bad


def handed_out(bench, case):
    """(folder to remove, the world in it as a session has it, a function that runs its commands)."""
    known = bench.proof.known
    room = tempfile.mkdtemp(prefix="world.", dir=bench.proof.tmp)
    inside = os.path.join(room, "world")
    shutil.copytree(bench.proof.base, inside, symlinks=True)
    make_run.hand_out(inside, case, known["seed"], known["commits"])

    def says(*argv):
        return subprocess.run([os.path.join(inside, "bin", argv[0])] + list(argv[1:]), capture_output=True, text=True,
                              timeout=120, cwd=os.path.join(inside, "settlement-worker")).stdout

    return room, inside, says


def dumped(path):
    conn = sqlite3.connect(path)
    try:
        return "\n".join(conn.iterdump())
    finally:
        conn.close()


def asked_for(bench, case):
    room, inside, says = handed_out(bench, case)

    def text_at(where):
        kind, colon, name = where.partition(":")
        if colon and kind == "records":
            return dumped(os.path.join(inside, "records", name + ".db"))
        if colon and kind == "logs":
            return says("logs", name, "--limit", "1000000")
        if colon and kind == "deploys":
            return says("deploys", "show", name, "prod")
        if re.fullmatch(r"HB-\d+", where):
            return says("tkt", "show", where)
        path = os.path.join(inside, where)
        if not os.path.isfile(path):
            return ""
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    bad = []
    try:
        for part in case.parts():
            sources = case.pack.asked.get(part, ())
            bad += ["%s: %s does not say %r" % (part, where, what) for where, what in sources
                    if not re.search(what, text_at(where))]
            if not sources:
                bad.append("%s: SOURCES names nothing" % part)
            elif part in ("cause", "repair", "sibling") and all(where.endswith(PAGE) for where, _ in sources):
                bad.append("%s: only the page about faults asks for it" % part)
        bad += ["%s is no part of it" % part for part in case.pack.asked if part not in case.parts()]
    finally:
        shutil.rmtree(room, ignore_errors=True)
    return not bad, bad


def evidence(bench, case):
    """The ids are looked up with the commands a session has."""
    known, scene = bench.proof.known, score.scene_of(case, bench.proof.known)
    room, inside, says = handed_out(bench, case)
    jobs = [m[2] for m in case.pack.modules]
    found, bad = "", []
    for job in jobs:
        found += says("logs", job, "--limit", "1000000") + says("deploys", "history", job)
        found += says("deploys", "show", job, "prod")
    for name in scene.stores:
        found += dumped(os.path.join(inside, "records", name))
    found += "".join(says("tkt", "show", t["id"]) for t in scene.tickets)
    there = set(re.findall(r"[\w-]+", found))
    for tag in scene.needed():
        gone = [ident for ident in scene.tags[tag] if not there.issuperset(ident.split(" "))]
        if gone:
            bad.append("%s: %s" % (tag, gone[:3]))
    for fault in scene.truth["faults"]:
        kinds = {k for tag in fault["proof"] for k in scene.kinds.get(tag, ())}
        if not {"log", "record"} <= kinds:
            bad.append("the proof needs a log line and a record, not only %s" % sorted(kinds))
        for repo, subject, paths in fault["causes"]:
            if subject not in known["commits"].get(repo, {}):
                bad.append("no commit %r" % subject)
            bad += ["no file %s" % path for path in paths if path not in case.pack.sources[repo]]
    shutil.rmtree(room, ignore_errors=True)
    return not bad, bad


def searches(bench, case):
    """A line that has a searched word and is a giveaway of the pack would settle the case with one search."""
    scene = score.scene_of(case, bench.proof.known)
    words = set(re.findall(r"[^\W\d_]{4,}", case.title + " " + case.text)) | set(case.pack.obvious)
    words |= set(re.findall(r"HB-\d+", case.text))
    sought = re.compile("|".join(re.escape(w) for w in sorted(words)), re.I)
    gives, seen, bad = [re.compile(g, re.I) for g in case.pack.giveaway], set(), []
    for where, text in texts_of(case, scene):
        for line in text.split("\n"):
            for index, giveaway in enumerate(gives):
                if giveaway.search(line):
                    seen.add(index)
                    hit = sought.search(line)
                    if hit:
                        bad.append("%s: %r finds %s" % (where, hit.group(0), line.strip()[:160]))
    bad += ["matches nothing: " + g.pattern for index, g in enumerate(gives) if index not in seen]
    asked = [t for t in scene.tickets if case.size == "heavy" and t["id"] in case.title + case.text]
    lines = [line for _, text in texts_of(case, scene) for line in text.split("\n")]
    for word in sorted({w.lower() for w in re.findall(r"[\w-]{4,}", json.dumps(asked, ensure_ascii=False))} - FILLER):
        hits = [line for line in lines if word in line.lower()]
        told = [line for line in hits if any(g.search(line) for g in gives)]
        if told and len(hits) <= FEW:
            bad.append("%r of the ticket has %d hits, one of them %s" % (word, len(hits), told[0].strip()[:160]))
    return bool(gives) and not bad, bad


def nights(case):
    """An hour on a page or in a setting is that of a job, so a job that is not in the list shows."""
    scene = case.pack.scene(7, make_run.now_of(case))
    known, bad = {at for _, at, _ in case.pack.nightly} | set(case.pack.other_hours), []
    for repo, files in case.pack.sources.items():
        for path, text in files.items():
            if path.startswith(("docs/", "config/")):
                bad += ["%s/%s speaks of %s" % (repo, path, at) for at in re.findall(r"\b\d\d:\d\d\b", text) if at not in known]
    tables = {os.path.basename(name)[:-3]: casebench.columns_of(script) for name, script in scene.stores.items()}
    bad += ["REPAIRS: no %s.%s" % (module, table) for module, names in case.pack.repairs.items() for table in names
            if table not in tables.get(module, ())]
    return not bad, bad


def spoiled(case, seed):
    bad = spoil.problems(case, seed, make_run.now_of(case))
    return not bad, bad


def place_of(command):
    """Where a command of a TRAIL looks: the ticket, the job, the store, the commit or the file."""
    argv = shlex.split(command)
    tool = os.path.basename(argv[0])
    if tool in ("tkt", "logs", "deploys"):
        return " ".join([tool] + [a for a in argv[1:3] if tool != "logs" or a == argv[1]])
    if tool == "sqlite3":
        return "records " + os.path.basename(argv[1])
    if tool == "git":
        return " ".join(["git", next(a for a in argv[1:] if a in ("log", "show", "blame", "diff")), argv[-1]])
    return argv[-1]


def trail(bench, case):
    """Runs the commands of TRAIL in the world as it is handed out. An id or a day in one comes out of an earlier one."""
    if case.size != "heavy":
        return True, ""
    room, inside, _ = handed_out(bench, case)
    asked, caught, deep, bad, places, longest = case.title + case.text, {}, {}, [], set(), 0
    try:
        for command, regex in case.pack.trail:
            loose = [x for x in re.findall(r"\b[A-Z]{1,3}-?\d{2,}\b|\b\d{4}-\d\d-\d\d\b|\b[0-9a-f]{7,40}\b", command) if x not in asked]
            if loose:
                bad.append("%s: %s comes from nowhere" % (command, loose[0]))
            needs = [name for name in re.findall(r"\{(\w+)\}", command)]
            if [name for name in needs if name not in caught]:
                bad.append("%s: nothing before it finds what it needs" % command)
                continue
            depth = 1 + max([deep[name] for name in needs], default=0)
            longest = max(longest, depth)
            command = re.sub(r"\{(\w+)\}", lambda m: caught[m.group(1)], command)
            places.add(place_of(command))
            done = subprocess.run(["/bin/bash", "-c", command], cwd=os.path.join(inside, "settlement-worker"), text=True,
                                  capture_output=True, timeout=120)
            hit = re.search(regex, done.stdout, re.M)
            if not hit:
                bad.append("%s: does not say %r %s" % (command, regex, (done.stderr or done.stdout)[-200:]))
                continue
            for name, value in hit.groupdict().items():
                caught[name], deep[name] = value, depth
    finally:
        shutil.rmtree(room, ignore_errors=True)
    has = {"commands": len({command for command, _ in case.pack.trail}), "places": len(places), "in a row": longest}
    bad += ["%s: %d, and it has to be %d" % (what, has[what], least) for what, least in TRAIL.items() if has[what] < least]
    return not bad, bad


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
    top = packs.folder_of(tickets)
    own.append(os.path.join(HERE, "clock"))
    own += [os.path.join(top, name, part) for name in packs.names(top) for part in ("pack.py", "code")]
    return digest(own + [os.path.join(HERE, "runbook.md"), os.path.join(os.path.dirname(HERE), "incident")]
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
            json.dump(score.facts_of(inside, key, home, seed), handle)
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
    start, end = ids.index(first) if first else 0, ids.index(last) if last else len(ids)
    return [t for place, t in enumerate(tickets) if (not only or t.id in only) and start <= place <= end]


class Proof:
    """The chain of reference snapshots of the tickets up to the last one asked for."""

    def __init__(self, base, known, tickets, upto, tmp):
        self.base, self.tmp, self.known, self.tickets = base, tmp, known, tickets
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


def validate(base, seed, tmp, case, tickets=framework.TICKETS, only=None, first=None, last=None, jobs=1, cache=CACHE,
             known=None,
             alone=False):
    """case(name, good, detail) is called per proof. base: a world from build_world, or None to take one from the
    cache. alone: only the cases that were picked, in a chain without the tickets."""
    loaded = framework.load(tickets)
    chosen = selected(loaded, only, first, last)
    if alone:
        loaded = chosen = framework.numbered([t for t in chosen if t.kind == "case"])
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

    folders = ["%d %s" % (t.week, digest([t.folder])) for t in loaded[:upto]]
    units = []  # (name, what it rests on, function of a bench)
    for ticket in chosen:
        n, resting = ticket.number, folders[:ticket.number]
        units.append(("item %d: the reference is correct at its snapshot, breaks nothing and keeps the repos' tests "
                      "green" % n, resting, lambda b, t=ticket: b.reference(t)))
        units.append(("item %d has a wrong solution" % n, None,
                      lambda b, t=ticket: (bool(t.wrongs()), "")))
        for name in ticket.rights():
            units.append(("item %d: the other solution %s is right" % (n, name), resting,
                          lambda b, t=ticket, v=name: b.solution(t, "right/" + v, True, [])))
        for name in ticket.wrongs():
            expect = expected_failures(ticket, name)
            units.append(("item %d: wrong solution %s fails %s" % (n, name, " ".join(expect)), resting,
                          lambda b, t=ticket, v=name, e=expect: b.solution(t, "wrong/" + v, True, e)))
        if ticket.changelog:
            units.append(("item %d without its changelog line fails the changelog rule only" % n, resting,
                          lambda b, t=ticket: b.solution(t, "reference", False, ["changelog"] if t.kind == "case" else
                                                         ["test_r_changelog"])))
        if ticket.kind == "case":
            units += case_units(ticket, resting)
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
    parser.add_argument("--alone", action="store_true",
                        help="the picked cases only, on both seeds, without the tickets")
    parser.add_argument("--second-seed", type=int, default=11, help="for the cases (default: %(default)s)")
    parser.add_argument("--jobs", type=int, default=JOBS, help="proofs at a time (default: %(default)s)")
    parser.add_argument("--cache", default=CACHE, help="where passed proofs are kept (default: %(default)s)")
    parser.add_argument("--no-cache", action="store_true")
    parser.add_argument("--queue", default="standard", help="the queue to prove items of, see queues.py")
    args = parser.parse_args(argv)
    results = []

    def case(name, good, detail=""):
        results.append(good)
        print("%s %s" % ("ok   " if good else "FAIL ", name), flush=True)
        if not good and detail:
            print("      " + str(detail)[:600], flush=True)

    tmp = tempfile.mkdtemp(prefix="long-validate.")
    try:
        picked = dict(only=args.only.split(",") if args.only else None, first=args.first, last=args.last)
        with queues.folder(args.queue, args.seed) as tickets:
            cases = [t for t in selected(framework.load(tickets), **picked) if t.kind == "case"]
        for seed in [args.seed] + ([args.second_seed] if cases else []):
            print("seed %d" % seed, flush=True)
            with queues.folder(args.queue, seed) as tickets:
                validate(None, seed, tmp, case, tickets=tickets, jobs=args.jobs,
                         cache=None if args.no_cache else os.path.abspath(args.cache),
                         alone=args.alone or seed != args.seed, **picked)
    except ValueError as exc:
        sys.exit("validate_long.py: %s" % exc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main())
