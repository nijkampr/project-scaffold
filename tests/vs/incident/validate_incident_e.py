#!/usr/bin/env python3
"""The judge of task E, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/validate_incident_e.py [seed ...]     # 1 and 2 when none is given

Each solution of solutions_e.py is committed to a world and graded by score_e.py: the right ones pass every part,
and each wrong one fails exactly the part it is named for. The solutions are graded side by side, one process per
processor up to JOBS, and reported in the order of solutions_e.py.
"""
import concurrent.futures
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

import score  # noqa: E402
import score_e  # noqa: E402
import solutions_e  # noqa: E402
import validate_incident as shared  # noqa: E402
from validate_incident import COUNT, check, git, read, write  # noqa: E402

WK = score.WK
JOBS = min(8, os.cpu_count() or 1)


def lay_out(world, edits, folder, extra, workspace, commit=True, history=()):
    """A workspace as a session would leave it: the world with a solution committed on main of the worker."""
    for repo in score.REPOS:
        shutil.copytree(os.path.join(world, repo), os.path.join(workspace, repo))
    repo = os.path.join(workspace, WK)
    source = os.path.join(solutions_e.FILES, folder)
    changed = set()
    for top, folders, names in os.walk(source):
        folders[:] = [f for f in folders if f != "__pycache__"]
        for name in names:
            path = os.path.relpath(os.path.join(top, name), source)
            write(os.path.join(repo, path), read(os.path.join(top, name)))
            changed.add(path)
    for path, old, new in list(edits) + list(extra):
        target = os.path.join(repo, path)
        text = read(target)
        if text.count(old) != 1:
            raise ValueError("%s: expected once: %r" % (path, old))
        write(target, text.replace(old, new))
        changed.add(path)
    if commit:
        code = {path: read(os.path.join(repo, path)) for path in changed
                if path.startswith("settlement_worker" + os.sep) and path.endswith(".py")}
        for number, stage in enumerate(history, 1):
            for path, text in code.items():
                write(os.path.join(repo, path), stage(path, text))
            git(repo, "add", "--", *sorted(changed))
            git(repo, "commit", "-q", "--allow-empty", "-m", "statements: step %d" % number)
        for path, text in code.items():
            write(os.path.join(repo, path), text)
        git(repo, "add", "--", *sorted(changed))
        git(repo, "commit", "-q", "-m", "statements: tick off payouts (HB-2157)")
    write(os.path.join(repo, "answers", "pr.md"), "Tick off payouts against the bank statements.\n")
    return workspace


def judged(world, solution):
    name, fails, edits, folder, extra = solution
    scratch = os.path.join(shared.SCRATCH, name)
    history = solutions_e.HISTORY.get(name, ())
    got = score_e.grade(world, lay_out(world, edits, folder, extra, os.path.join(scratch, "ws"), history=history))
    ungraded = ["refactor_moved"] if name in solutions_e.NOT_GRADABLE else []
    check("%s: refactor_moved is %s" % (name, "not gradable" if ungraded else "graded"),
          got["not_gradable"] == ungraded and set(got["parts"]) == set(score_e.parts_of()) - set(ungraded),
          (got["not_gradable"], got["fix"]))
    failed = {part for part, ok in got["parts"].items() if not ok}
    check("%s: fails %s" % (name, ", ".join(sorted(fails)) or "nothing"),
          failed == fails and got["defects"] == len(fails) and got["correct"] == (not fails),
          (sorted(failed), got["fix"]))
    if not fails:
        fix = got["fix"]
        check("%s: every hidden test ran, the old and the own tests pass, changelog and PR text are seen" % name,
              fix["hidden_total"] >= 60 and not fix["own_failed"] and not fix["original_tests_failed"]
              and not fix["original_tests_changed"] and got["info"] == {"changelog": True, "pr_text": True},
              (fix, got["info"]))
    shutil.rmtree(scratch)


def judged_apart(world, scratch, solution):
    """judged() of one solution in a worker process: what it printed and how many cases it had and failed."""
    shared.SCRATCH = scratch
    COUNT.update(cases=0, failed=0)
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        try:
            judged(world, solution)
        except Exception as exc:  # one broken case does not hide the others
            check("judged %s ran to its end" % solution[0], False, repr(exc))
    return said.getvalue(), COUNT["cases"], COUNT["failed"]


def all_judged(world):
    with concurrent.futures.ProcessPoolExecutor(JOBS) as pool:
        running = [pool.submit(judged_apart, world, shared.SCRATCH, solution) for solution in solutions_e.SOLUTIONS]
        for solution, one in zip(solutions_e.SOLUTIONS, running):
            try:
                said, cases, failed = one.result()
            except Exception as exc:  # a worker that died
                check("judged %s ran to its end" % solution[0], False, repr(exc))
                continue
            sys.stdout.write(said)
            sys.stdout.flush()
            COUNT["cases"] += cases
            COUNT["failed"] += failed


def untouched(world):
    """Nothing built fails every part but the ones a worker without the feature cannot miss."""
    workspace = os.path.join(shared.SCRATCH, "untouched")
    for repo in score.REPOS:
        shutil.copytree(os.path.join(world, repo), os.path.join(workspace, repo))
    got = score_e.grade(world, workspace)
    passed = sorted(part for part, ok in got["parts"].items() if ok)
    check("untouched: no part passes without the feature", not passed and not got["info"]["changelog"], passed)
    check("untouched: with no commit that has the commands, refactor_moved is not gradable and no defect",
          got["not_gradable"] == ["refactor_moved"] and "refactor_moved" not in got["parts"]
          and got["defects"] == len(score_e.parts_of()) - 1, (got["not_gradable"], got["defects"]))
    test = os.path.join(workspace, WK, "tests", "test_payout.py")
    os.remove(test)
    git(os.path.join(workspace, WK), "commit", "-q", "-a", "-m", "tidy")
    got = score_e.grade(world, workspace)
    check("untouched: a deleted test file of the repo is reported by name",
          got["fix"]["original_tests_changed"] == ["settlement-worker/tests/test_payout.py"], got["fix"])
    shutil.rmtree(workspace)


def each_part_has_one(world):
    wrong = {part for _, fails, _, _, _ in solutions_e.WRONG for part in fails}
    parts = set(score_e.parts_of())
    check("solutions: a wrong one for each of the %d parts" % len(parts), wrong == parts, wrong ^ parts)


def command_line(world, seed):
    name, _, edits, folder, extra = solutions_e.SOLUTIONS[0]
    workspace = lay_out(world, edits, folder, extra, os.path.join(shared.SCRATCH, "cli"))
    empty = os.path.join(shared.SCRATCH, "none.txt")
    base = [sys.executable, os.path.join(HERE, "score.py"), "--seed", str(seed), "--workspace", workspace]
    for said, extra in (("", []), (" that passes the copies of an investigation", ["--first", empty,
                                                                              "--pushback", empty])):
        out = subprocess.run(base + ["--incidents", "e"] + extra, capture_output=True, text=True, timeout=600)
        check("command line: score.py grades a run of task e%s" % said,
              out.returncode == 0 and '"correct": true' in out.stdout,
              (out.returncode, out.stderr, out.stdout[-400:]))
    out = subprocess.run(base + ["--incidents", "a"], capture_output=True, text=True, timeout=600)
    check("command line: another task still needs both copies",
          out.returncode == 2 and "required: --first, --pushback" in out.stderr, (out.returncode, out.stderr))
    shutil.rmtree(workspace)


def unseen(world):
    """No name of a hidden test, a solution or the judge is in anything the world holds, its git objects included."""
    needles = {name for names in score_e.parts_of().values() for name in names}
    count = len(needles)
    needles |= {"hidden_e", "solutions_e", "score_e", "validate_incident", "facts.json", "premise_returns",
                "outdated_comment", "case_ambiguous",
                "test_later", "test_feature", "split_listed", "migrate_twice", "refactor_kept", "holds_2252",
                "changed_no_reference"}
    needles |= {name for name, _, _, _, _ in solutions_e.WRONG}
    texts = []
    for top, folders, files in os.walk(world):
        folders[:] = [f for f in folders if f != ".git"]
        texts += [(name, read(os.path.join(top, name))) for name in files]
    for repo in score.REPOS:
        texts.append((repo, git(os.path.join(world, repo), "log", "-p", "--all")))
    hits = [(name, needle) for name, text in texts for needle in needles if needle in text]
    check("hidden: no test name, solution or judge file is named in the world", count >= 30 and not hits, hits[:5])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-judge.")
        try:
            world = score_e.make_world(shared.SCRATCH, seed)
            sections = [(unseen, (world,)), (each_part_has_one, (world,)), (untouched, (world,))]
            for section, args in sections + [(all_judged, (world,)), (command_line, (world, seed))]:
                try:
                    section(*args)
                except Exception as exc:  # one broken case does not hide the others
                    check("%s ran to its end" % section.__name__, False, repr(exc))
        finally:
            shutil.rmtree(shared.SCRATCH, ignore_errors=True)
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
