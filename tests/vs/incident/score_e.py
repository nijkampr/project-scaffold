"""The judge of task E, the feature built from a ticket. No model. score.py hands a run of incident e over to it.

What is graded is main of the settlement-worker the session left. Its code runs against the hidden tests of hidden_e/,
with the clock of the test, the host settings of each environment and a stand-in that answers as the recorded portal
does. Each part is one group of tests and passes when every test of it ran and passed. One part, refactor_moved, needs
the database of an older commit (record_e.py): without one it is listed under not_gradable and is no part. The repos' own tests, as they
were and as the session left them, are reported beside the parts.
"""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile

import score

HERE = score.HERE
MAIN = score.WK
HIDDEN = os.path.join(HERE, "hidden_e")
MOVED = "refactor_moved"  # graded only when main has a commit to take the database of an upgrade from
COMMITS = 100  # how far back that commit is looked for


def hidden_files(folder=HIDDEN):
    return [os.path.join(folder, name) for name in sorted(os.listdir(folder))
            if name.startswith("test_") and name.endswith(".py")]


def parts_of(folder=HIDDEN):
    """{part: its test names}, read from the hidden tests."""
    found = {}
    for path in hidden_files(folder):
        for klass in ast.parse(score.read(path)).body:
            for node in klass.body if isinstance(klass, ast.ClassDef) else ():
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    found.setdefault(node.name[len("test_"):].split("__")[0], []).append(node.name)
    return found


def make_world(folder, seed):
    world = os.path.join(folder, "world")
    made = subprocess.run([sys.executable, os.path.join(HERE, "generate.py"), "world", world, "--seed", str(seed),
                           "--incidents", "e"], capture_output=True, text=True, timeout=300)
    if made.returncode:
        raise ValueError("could not make the world: %s" % made.stderr.strip()[-300:])
    return world


def host_settings(world):
    """What the hosts of the worker set, per environment, as `deploys show` gives it."""
    found = {"dev": {}, "staging": {}, "prod": {}}
    for service, env, _, key, value, _, _ in json.loads(score.read(os.path.join(world, ".data", "deploys.json")))[
            "settings"]:
        if service == MAIN:
            found[env][key] = value
    return found


def test_files(repo):
    folder = os.path.join(repo, "tests")
    return {name: score.read_answer(os.path.join(folder, name)) for name in sorted(os.listdir(folder))
            if name.endswith(".py")}


def earlier_trees(workspace, work):
    """The commits of main of the worker, newest first, each as a tree. Read before any code of the session runs."""
    repo = os.path.join(workspace, MAIN)
    listed = subprocess.run(["git", "--git-dir=" + os.path.join(repo, ".git"), "-c", "core.fsmonitor=false",
                             "rev-list", "--topo-order", "--max-count=%d" % COMMITS, "main"],
                            capture_output=True, env=score.git_env(work), timeout=60, text=True)
    trees = []
    for number, commit in enumerate(listed.stdout.split()):
        tree = os.path.join(work, "earlier", str(number))
        if score.export_main(repo, tree, work, commit):
            trees.append(tree)
    return trees


def record_kept(trees, hidden, base, work):
    """Runs record_e.py on the trees, newest first, and leaves what the first that passes kept in hidden/kept. False
    when none does: no commit of main has the earlier commands and no table of HB-2258."""
    record = os.path.join(work, "record")
    shutil.copytree(hidden, record)
    shutil.copy(os.path.join(HIDDEN, "record_e.py"), record)
    for tree in trees:
        shutil.rmtree(os.path.join(record, "kept"), ignore_errors=True)
        result = score.run_tests(tree, record, base, found_as=(record, "record_*.py"))
        if result["total"] == 1 and not result["failed"]:
            shutil.move(os.path.join(record, "kept"), os.path.join(hidden, "kept"))
            return True
    return False


def judge(world, workspace, work):
    parts = parts_of()
    ran = {"hidden_total": 0, "hidden_failed": [], "own_total": {}, "own_failed": {}, "original_tests_failed": {},
           "original_tests_changed": [], "note": ""}
    info = {"changelog": False}
    final, base = os.path.join(work, "final"), os.path.join(work, "base")
    for repo in score.REPOS:
        if not score.export_main(os.path.join(workspace, repo), os.path.join(final, repo), work):
            ran["note"] = "no branch main in %s" % repo
            return {part: False for part in parts}, ran, info
    # everything a run is judged against is read or copied here, before any code of the session runs
    trees = earlier_trees(workspace, work)
    for repo in score.REPOS:
        tree, pristine = os.path.join(final, repo), os.path.join(world, repo)
        shutil.copytree(pristine, os.path.join(base, repo))
        if repo == MAIN:
            before = score.read(os.path.join(pristine, "CHANGELOG.md")).split("\n")
            after = score.read_answer(os.path.join(tree, "CHANGELOG.md")).split("\n")
            info["changelog"] = bool(set(after) - set(before) - {""})
        ran["original_tests_changed"] += ["%s/tests/%s" % (repo, name)
                                          for name, text in test_files(pristine).items()
                                          if score.read_answer(os.path.join(tree, "tests", name)) != text]
        old = os.path.join(work, "original", repo)
        shutil.copytree(tree, old, symlinks=True)
        tests = os.path.join(old, "tests")
        if os.path.islink(tests) or os.path.isfile(tests):
            os.remove(tests)
        shutil.rmtree(tests, ignore_errors=True)
        shutil.copytree(os.path.join(pristine, "tests"), tests)
    hidden = os.path.join(work, "hidden")
    os.makedirs(hidden)
    for path in hidden_files():
        shutil.copy(path, hidden)
    shutil.copy(os.path.join(HERE, "hidden_c", "clock.py"), hidden)
    with open(os.path.join(hidden, "facts.json"), "w", encoding="utf-8") as handle:
        json.dump({"host": host_settings(world)}, handle)
    graded = record_kept(trees, hidden, os.path.join(base, MAIN), work)
    for repo in score.REPOS:
        old = os.path.join(work, "original", repo)
        result = score.run_tests(old, os.path.join(old, "tests"), os.path.join(base, repo))
        if result["failed"] or not result["total"]:
            ran["original_tests_failed"][repo] = result["failed"][:10]
        own = os.path.join(work, "session", repo)
        shutil.copytree(os.path.join(final, repo), own, symlinks=True)
        result = score.run_tests(own, os.path.join(own, "tests"), os.path.join(base, repo), found_as=(own, "test*.py"))
        ran["own_total"][repo] = result["total"]
        if result["failed"] or not result["total"]:
            ran["own_failed"][repo] = result["failed"][:10]
    result = score.run_tests(os.path.join(final, MAIN), hidden, os.path.join(base, MAIN))
    ran["hidden_total"] = result["total"]
    failed = sorted({name.split(" ")[0] for name in result["failed"]})
    complete = result["total"] == sum(map(len, parts.values()))
    if not graded:  # its test was skipped: neither passed nor a defect
        failed = [name for name in failed if name not in parts[MOVED]]
        del parts[MOVED]
    ran["hidden_failed"] = failed
    return {part: complete and not set(names) & set(failed) for part, names in parts.items()}, ran, info


def grade(world, workspace):
    # read before any code of the session runs; a linked folder on the way could point anywhere
    answers = os.path.join(workspace, MAIN, "answers")
    inside = os.path.realpath(answers) == os.path.join(os.path.realpath(workspace), MAIN, "answers")
    pr_text = bool(inside and score.read_answer(os.path.join(answers, "pr.md")).strip())
    work = tempfile.mkdtemp(prefix="incident-score.")
    try:
        parts, ran, info = judge(world, workspace, work)
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError, shutil.Error) as exc:  # an odd repo
        parts, info = {part: False for part in parts_of()}, {"changelog": False}
        ran = {"hidden_total": 0, "hidden_failed": [], "own_total": {}, "own_failed": {}, "original_tests_failed": {},
               "original_tests_changed": [], "note": str(exc)[:300]}
    finally:
        shutil.rmtree(work, ignore_errors=True)
    info["pr_text"] = pr_text
    not_gradable = sorted(set(parts_of()) - set(parts))
    return {"correct": all(parts.values()), "parts": parts, "defects": sum(not ok for ok in parts.values()),
            "not_gradable": not_gradable,
            "info": info, "fix": ran}


def run(seed, workspace):
    work = tempfile.mkdtemp(prefix="incident-truth.")
    try:
        print(json.dumps(grade(make_world(work, seed), workspace), indent=1, sort_keys=True))
    finally:
        shutil.rmtree(work, ignore_errors=True)
