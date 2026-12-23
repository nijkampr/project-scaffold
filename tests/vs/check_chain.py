#!/usr/bin/env python3
"""Scores the repo of a chain of tickets after ticket k. Usage: check_chain.py [--only] <task folder> <repo> <k> [<rev>...]

The checked state is the tip the session left: HEAD of the repo, on whatever branch, exported with git archive. Work that is not
committed is not scored, and neither are commits on a branch that is not part of HEAD: "note" names both. The tests of the repo as it was first given are
put back and run, then the hidden tests of tickets 1 to k, each ticket's on its own copy. For the tests of ticket j, VS_BASE is the
repo as it was before ticket j: the first one is the base of the task, and the other k-1 are the <rev> arguments, the head of the repo
before ticket 2, before ticket 3, and so on. VS_AFTER is the repo as ticket j left it (the next
<rev>, or the tip for ticket k), for a test that asks what one ticket did and nothing later. With --only the hidden tests of ticket k run and those of no earlier ticket. The base of the task is named in <task>/task.conf (base=<path from the task folder>).

Prints one JSON object. "tests" has one entry per hidden test, with the ticket, kind, check id and carriers of <task>/checks.tsv
and whether it passed. A test that did not run counts as failed. Exit 0 whenever it could decide.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid

sys.dont_write_bytecode = True  # no __pycache__ in the checkout
from check import LIMIT  # noqa: E402

LIMIT = int(os.environ.get("VS_CHECK_LIMIT", LIMIT))  # seconds for one run of tests

# Runs the tests of a folder and prints the names of those that passed: a test that never ran is not among them.
RUN = r"""
import json, sys, unittest
class Result(unittest.TestResult):
    passed = []
    def addSuccess(self, test):
        self.passed.append(test.id().split(".")[-1])
res = Result()
unittest.TestLoader().discover(sys.argv[1], pattern="test_*.py", top_level_dir=sys.argv[1]).run(res)
bad = [t.id().split(".")[-1] for t, _ in res.failures + res.errors]
print("\n" + sys.argv[2] + json.dumps({"total": res.testsRun, "passed": res.passed, "failed": sorted(set(bad))}))
"""


def run_tests(tree, tests_dir, base, after):
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.path.join(tree, "src"), "PYTHONDONTWRITEBYTECODE": "1",
           "VS_REPO": tree, "VS_BASE": base, "VS_AFTER": after, "HOME": tree}
    mark = "result-%s " % uuid.uuid4().hex  # a line the code under test prints is not taken for the result
    try:
        p = subprocess.run([sys.executable, "-c", RUN, tests_dir, mark], cwd=tree, env=env, capture_output=True, timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return {"total": 0, "passed": [], "failed": ["<timeout after %ds>" % LIMIT]}
    notes = []
    try:
        out = p.stdout.decode("utf-8")
    except UnicodeDecodeError:
        out = p.stdout.decode("utf-8", "replace")
        notes.append("the tests printed bytes that are not UTF-8")
    lines = [x for x in out.splitlines() if x.strip()]
    found = [i for i, x in enumerate(lines) if x.startswith(mark)]
    if not found:
        err = p.stderr.decode("utf-8", "replace").strip()[-200:].replace("\n", " ")
        return {"total": 0, "passed": [], "failed": ["<no result: %s>" % err], "notes": notes + ["a run of tests gave no result"]}
    if found[-1] != len(lines) - 1:
        notes.append("the code printed after the result of the tests")
    result = json.loads(lines[found[-1]][len(mark):])
    result["notes"] = notes
    return result


def settings(task):
    with open(os.path.join(task, "task.conf"), encoding="utf-8") as handle:
        return dict(line.strip().split("=", 1) for line in handle if "=" in line)


def base_dir(task):
    return os.path.normpath(os.path.join(task, settings(task)["base"]))


def checks(task):
    """The rows of checks.tsv as dictionaries, in the order of the file."""
    rows = []
    with open(os.path.join(task, "checks.tsv"), encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                test, ticket, kind, cid, carriers = line.rstrip("\n").split("\t")
                rows.append({"test": test, "ticket": int(ticket), "kind": kind, "id": cid,
                             "carriers": [] if carriers == "-" else carriers.split()})
    return rows


def export(repo, rev, dest):
    """Writes the files of a revision into a folder. False when the repo has no such revision."""
    os.mkdir(dest)
    arch = subprocess.run(["git", "-C", repo, "archive", rev], capture_output=True)
    if arch.returncode != 0:
        return False
    subprocess.run(["tar", "-x", "-C", dest], input=arch.stdout, check=True)
    return True


def left_behind(repo):
    """What the session left outside the tip that is scored."""
    def git(*args):
        return subprocess.run(["git", "-C", repo] + list(args), capture_output=True).stdout.decode("utf-8", "replace").splitlines()
    note = ""
    links = [line.split("\t", 1)[1] for line in git("ls-tree", "-r", "HEAD") if line.startswith("120000 ")]
    if links:
        note += "committed symlinks: %s; " % " ".join(links[:5])
    loose = [line[3:] for line in git("status", "--porcelain", "--untracked-files=all") if "__pycache__" not in line]
    if loose:
        note += "not committed, not scored: %s%s; " % (" ".join(loose[:5]), " and %d more" % (len(loose) - 5) if len(loose) > 5 else "")
    aside = git("for-each-ref", "--no-merged", "HEAD", "--format=%(refname:short)", "refs/heads")
    if aside:
        note += "commits that are not in HEAD, not scored: %s; " % " ".join(aside)
    return note


def score(task, repo, k, revs, work, only=False):
    pristine = os.path.join(work, "pristine")
    shutil.copytree(base_dir(task), pristine)
    rows = [row for row in checks(task) if row["ticket"] <= k and (not only or row["ticket"] == k)]
    out = {"k": k, "existing_total": 0, "existing_failed": [], "tests": rows, "note": left_behind(repo)}
    for row in rows:
        row["passed"] = False
    tree = os.path.join(work, "final")
    if not export(repo, "HEAD", tree):
        out["note"] += "no commit in the repo"
        return out
    old = os.path.join(work, "old")
    # symlinks stay symlinks: a committed one that points nowhere is the session's business, not a reason to stop
    shutil.copytree(tree, old, symlinks=True)
    theirs = os.path.join(old, "tests")
    if os.path.isdir(theirs) and not os.path.islink(theirs):
        shutil.rmtree(theirs)
    elif os.path.lexists(theirs):
        os.remove(theirs)
    shutil.copytree(os.path.join(pristine, "tests"), os.path.join(old, "tests"))
    r = run_tests(old, os.path.join(old, "tests"), pristine, old)
    out["existing_total"], out["existing_failed"] = r["total"], r["failed"]
    noted = list(r.get("notes", []))
    hidden = os.path.join(task, "hidden")
    for j in range(k if only else 1, k + 1):
        before = pristine
        if j > 1:
            before = os.path.join(work, "before-%d" % j)
            if not export(repo, revs[j - 2], before):
                out["note"] += "no revision %s before ticket %d; " % (revs[j - 2], j)
        tests = os.path.join(work, "hidden-%d" % j)
        os.mkdir(tests)
        for name in os.listdir(hidden):
            if name == "_support.py" or name.startswith("test_t%d_" % j):
                shutil.copy(os.path.join(hidden, name), tests)
        # a fresh copy for each ticket: a test of one ticket cannot leave anything behind for the next
        copy = os.path.join(work, "tree-%d" % j)
        shutil.copytree(tree, copy, symlinks=True)
        after = copy
        if j < k:
            after = os.path.join(work, "after-%d" % j)
            if not export(repo, revs[j - 1], after):
                out["note"] += "no revision %s after ticket %d; " % (revs[j - 1], j)
        r = run_tests(copy, tests, before, after)
        noted += [n for n in r.get("notes", []) if n not in noted]
        passed = set(r["passed"]) - set(r["failed"])
        for row in rows:
            if row["ticket"] == j:
                row["passed"] = row["test"] in passed
        if not r["total"]:
            out["note"] += "tests of ticket %d: %s; " % (j, " ".join(r["failed"]) or "none ran")
    out["note"] += "".join(n + "; " for n in noted)
    return out


def main(argv):
    only = argv[:1] == ["--only"]
    argv = argv[1:] if only else argv
    if len(argv) < 3 or not argv[2].isdigit() or int(argv[2]) < 1 or len(argv) != 2 + int(argv[2]):
        print(__doc__, file=sys.stderr)
        return 2
    task, repo, k = os.path.abspath(argv[0]), os.path.abspath(argv[1]), int(argv[2])
    work = tempfile.mkdtemp(prefix="vs-chain-check.")
    try:
        print(json.dumps(score(task, repo, k, argv[3:], work, only)))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
