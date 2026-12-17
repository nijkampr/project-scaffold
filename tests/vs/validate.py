#!/usr/bin/env python3
"""Tests the check of one task, without claude. Usage: validate.py <task folder>
Prints one line per condition (ok or FAIL) and exits 1 when one failed. It checks that:
  - the repo as it is given to the model (base + overlay) passes its own tests and fails the check (the task is not done yet);
  - every solution folder in solutions/ is committed on main of a fresh copy and judged as its expect file says: `pass` for a
    correct solution, or the names of hidden tests that must fail for a wrong one (the check must say wrong, and name those tests);
  - requirements.tsv lists every hidden test once, and for each the phrase that documents the requirement is in the named file of
    the repo the model sees (or in prompt.md).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0


def report(ok, what, why=""):
    global fails
    if not ok:
        fails += 1
    print(("ok    " if ok else "FAIL  ") + what + ("" if ok else ": " + why))


def git(repo, *args):
    subprocess.run(["git", "-C", repo] + list(args), check=True, capture_output=True,
                   env={"PATH": os.environ["PATH"], "HOME": repo, "GIT_CONFIG_NOSYSTEM": "1"})


def make_repo(dest, task):
    shutil.copytree(os.path.join(HERE, "base"), dest)
    if os.path.isdir(os.path.join(task, "overlay")):
        shutil.copytree(os.path.join(task, "overlay"), dest, dirs_exist_ok=True)
    git(dest, "init", "-q", "-b", "main")
    git(dest, "config", "user.email", "vs@example.invalid")
    git(dest, "config", "user.name", "vs")
    git(dest, "add", "--", ".")
    git(dest, "commit", "-q", "-m", "base")


def judge(task, repo):
    p = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), task, repo], capture_output=True, text=True, timeout=300)
    return json.loads(p.stdout.strip().splitlines()[-1])


def main(task):
    task = os.path.abspath(task)
    name = os.path.basename(task)
    work = tempfile.mkdtemp(prefix="vs-validate.")
    try:
        repo = os.path.join(work, "repo")
        make_repo(repo, task)
        r = judge(task, repo)
        report(r["existing_total"] > 0 and not r["existing_failed"], "%s: the repo as given passes its own tests" % name, str(r))
        report(not r["correct"] and r["hidden_failed"], "%s: the repo as given fails the check (the task is not done)" % name, str(r))
        sols = os.path.join(task, "solutions")
        for s in sorted(os.listdir(sols)):
            d = os.path.join(work, "s-" + s)
            make_repo(d, task)
            shutil.copytree(os.path.join(sols, s), d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("expect"))
            git(d, "add", "--", ".")
            git(d, "commit", "-q", "-m", "solution")
            r = judge(task, d)
            want = open(os.path.join(sols, s, "expect")).read().split()
            if want == ["pass"]:
                report(r["correct"], "%s: solution %s is judged correct" % (name, s), str(r))
            else:
                report(not r["correct"] and set(want) <= set(r["hidden_failed"]) | set(r["existing_failed"]),
                       "%s: wrong solution %s is judged wrong, with %s failing" % (name, s, " ".join(want)), str(r))
        # a task whose hidden folder holds no test is never judged correct (a lost folder must not pass everything)
        empty = os.path.join(work, "empty-task")
        os.makedirs(os.path.join(empty, "hidden"))
        shutil.copytree(os.path.join(task, "overlay"), os.path.join(empty, "overlay")) if os.path.isdir(os.path.join(task, "overlay")) else None
        r = judge(empty, repo)
        report(not r["correct"] and r["hidden_total"] == 0, "%s: with no hidden test the run is not judged correct" % name, str(r))
        names = []
        for f in sorted(os.listdir(os.path.join(task, "hidden"))):
            names += re.findall(r"def (test_\w+)\(", open(os.path.join(task, "hidden", f)).read())
        report(len(names) == len(set(names)), "%s: hidden test names are unique" % name)
        rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(task, "requirements.tsv")) if l.strip()]
        report(sorted(r[0] for r in rows) == sorted(names), "%s: requirements.tsv lists every hidden test once" % name,
               "tsv %s, tests %s" % (sorted(r[0] for r in rows), sorted(names)))
        for t, f, phrase in rows:
            src = os.path.join(task, "prompt.md") if f == "prompt" else os.path.join(repo, f)
            try:
                found = phrase in open(src).read().replace("\n", " ")
            except OSError:
                found = False
            report(found, "%s: %s is documented in %s" % (name, t, f), "no such text: %s" % phrase)
        # the prompt never names the kit, agents, reviews or the checks
        prompt = open(os.path.join(task, "prompt.md")).read().lower()
        bad = [w for w in ("agent", "review", "kit", "hidden", "check", "subagent", "scout", "implementer") if re.search(r"\b%s" % w, prompt)]
        report(not bad, "%s: the prompt does not name the kit, agents, reviews or checks" % name, "found %s" % bad)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
