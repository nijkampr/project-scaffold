#!/usr/bin/env python3
"""Decides whether a finished run is correct. Usage: check.py <task folder> <repo folder> [<branch>]

Prints one JSON object. The checked state is the tip of <branch> (default main) of the repo, exported with git archive: what is only
in the working folder, on another branch or in a worktree does not count, for either side. Two things are run on a copy of it:
  1. the tests that existed before the run (base + the task's overlay, tests/ folder; the base is <task>/base when that folder exists, else tests/vs/base), put back in place of the tests of the run;
  2. the hidden tests of the task (<task>/hidden/test_*.py), which are never in the repo the model sees. They get VS_REPO (the checked tree)
and VS_BASE (the repo as it was given, base + overlay), so a test can ask whether the docs or the changelog changed.
Correct = every test of both runs passes. A skipped test is not a failure; hidden_skipped names the ones that skipped. How the work was done is not looked at. Exit 0 whenever it could decide.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LIMIT = 120

# Runs the test files of a folder in this process and prints {"total": n, "failed": [method names], "skipped": [...]} as the last line.
RUN = r"""
import json, sys, unittest
res = unittest.TestResult()
suite = unittest.TestLoader().discover(sys.argv[1], pattern="test_*.py", top_level_dir=sys.argv[1])
suite.run(res)
bad = [t.id().split(".")[-1] for t, _ in res.failures + res.errors]
skipped = sorted({t.id().split(".")[-1] for t, _ in res.skipped})
print(json.dumps({"total": res.testsRun, "failed": sorted(set(bad)), "skipped": skipped}))
"""


pending = []  # the TERM and INT signals that came in
starting = False  # inside Popen: the child may exist and not be held yet, so the handler does not raise there


def stop(signum, frame):
    pending.append(signum)
    if not starting:
        sys.exit(128 + signum)


def base_dir(task):
    """The repo a task starts from: its own base/ folder when it has one, the shared base/ of tests/vs otherwise."""
    own = os.path.join(task, "base")
    return own if os.path.isdir(own) else os.path.join(HERE, "base")


def run_tests(tree, tests_dir, base):
    global starting
    env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.path.join(tree, "src"), "PYTHONDONTWRITEBYTECODE": "1",
           "VS_REPO": tree, "VS_BASE": base, "HOME": tree}
    p = None
    try:
        starting = True
        p = subprocess.Popen([sys.executable, "-c", RUN, tests_dir], cwd=tree, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        starting = False
        if pending:  # it came while the process was being started
            sys.exit(128 + pending[0])
        out, err = p.communicate(timeout=LIMIT)
    except subprocess.TimeoutExpired:
        return {"total": 0, "failed": ["<timeout after %ds>" % LIMIT]}
    finally:
        starting = False
        if p and p.returncode is None:
            p.kill()
            p.wait()
    lines = [x for x in out.splitlines() if x.startswith("{")]
    if not lines:
        return {"total": 0, "failed": ["<no result: %s>" % err.strip()[-200:].replace("\n", " ")]}
    return json.loads(lines[-1])


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    task, repo = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    branch = argv[2] if len(argv) > 2 else "main"
    work = tempfile.mkdtemp(prefix="vs-check.")
    try:
        pristine = os.path.join(work, "pristine")
        shutil.copytree(base_dir(task), pristine)
        overlay = os.path.join(task, "overlay")
        if os.path.isdir(overlay):
            shutil.copytree(overlay, pristine, dirs_exist_ok=True)
        out = {"correct": False, "hidden_total": 0, "hidden_failed": [], "hidden_skipped": [], "existing_total": 0, "existing_failed": [], "note": ""}
        tree = os.path.join(work, "final")
        os.mkdir(tree)
        arch = subprocess.run(["git", "-C", repo, "archive", branch], capture_output=True)
        if arch.returncode != 0:
            out["note"] = "no branch %s in the repo" % branch
            print(json.dumps(out))
            return 0
        subprocess.run(["tar", "-x", "-C", tree], input=arch.stdout, check=True)
        # 1. the old tests, on a copy of the final tree with its tests/ folder replaced by the original one
        old = os.path.join(work, "old")
        shutil.copytree(tree, old)
        shutil.rmtree(os.path.join(old, "tests"), ignore_errors=True)
        shutil.copytree(os.path.join(pristine, "tests"), os.path.join(old, "tests"))
        r = run_tests(old, os.path.join(old, "tests"), pristine)
        out["existing_total"], out["existing_failed"] = r["total"], r["failed"]
        # 2. the hidden tests, against the final tree
        hid = os.path.join(work, "hidden")
        shutil.copytree(os.path.join(task, "hidden"), hid)
        r = run_tests(tree, hid, pristine)
        out["hidden_total"], out["hidden_failed"] = r["total"], r["failed"]
        out["hidden_skipped"] = r.get("skipped", [])
        out["correct"] = out["hidden_total"] > 0 and not out["hidden_failed"] and out["existing_total"] > 0 and not out["existing_failed"]
        print(json.dumps(out))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    # on TERM (from validate.py, when that is stopped) and INT (Ctrl-C), end as on an error: the tests it started are killed
    # and the temp folder is removed
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, stop)
    sys.exit(main(sys.argv[1:]))
