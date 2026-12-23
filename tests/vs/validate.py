#!/usr/bin/env python3
"""Tests the check of one task, without claude. Usage: validate.py <task folder>
Prints one line per condition (ok, FAIL or skip) and exits 1 when one failed. It checks that:
  - the repo as it is given to the model (base + overlay) passes its own tests and fails the check (the task is not done yet);
  - every solution folder in solutions/ is committed on main of a fresh copy and judged as its expect file says: `pass` for a
    correct solution, or the names of hidden tests that must fail for a wrong one (the check must say wrong, and name those tests).
    A solution folder may hold a file `from` naming another solution folder: that one is copied first (without its expect and from),
    then this one over it, so a wrong solution holds only the files it takes back. One step only: the solution named has no from
    file, and a solution does not name itself;
    As root, a named test that skipped cannot fail (root ignores file permissions): a `skip` line says what was not checked;
  - a task with a PROMISES.md (the harder tasks): every row of its table (| P1 | file | sentence | tests |) quotes a sentence that is in that
    file of the repo the model sees, names hidden tests that exist, and every hidden test is named by some row; every numbered item of
    a file that the table names is covered by a row; a wrong solution passes the repo's own tests, there are at least 2 of them, and
    each fails a hidden test that no other wrong solution fails
  - there is at least one reference solution (expect says pass), and every solution has a non-empty expect file
  - a task with its own kit-sections.md (what the kit side appends to CLAUDE.md): it differs from the shared one only in the "For this repo"
    list, and every file that list names is in the repo the model sees
  - requirements.tsv lists every hidden test once, and for each the phrase that documents the requirement is in the named file of
    the repo the model sees (or in prompt.md).
The lines of a solution are printed as soon as it and all before it in name order are judged. One that cannot be judged (the
worker raises) is a FAIL line with its name. Ended with TERM or INT (Ctrl-C), also one sent to the whole process group, it prints
nothing more, ends the checks that run (KILL after 2 seconds), removes its temp folders and exits 128 plus the signal (143 or
130), also when nobody reads its output. A signal that arrives before Python has run the first lines of this file ends it the
default way (TERM by the signal, INT with Python's KeyboardInterrupt); there is no temp folder yet.
"""
import signal

stopped_by = []  # the TERM or INT signals that came in; after the first one no child is started and no line is printed


def stop(signum, frame):
    """The TERM and INT handler. It only takes note; the main thread, which does nothing but wait, sees it and ends the run. It takes
    no lock and prints nothing: a signal can arrive at any line of it and run it again."""
    stopped_by.append(signum)


if __name__ == "__main__":  # before the other imports, so that a signal during those is taken note of too
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0
WORKERS = min(4, os.cpu_count() or 1)  # solutions judged at the same time
children = set()  # the running children
temps = []  # the temp folders of main()
lock = threading.RLock()  # held to start a child, so none can appear after end_children() looked


class Stopped(Exception):
    pass


def run_child(cmd, timeout=None, check=False, **kw):
    """subprocess.run with captured output, for a child that stop() has to reach. Raises Stopped instead of starting one after it,
    and instead of returning what a child ended by it left."""
    with lock:
        if stopped_by:
            raise Stopped()
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)
        children.add(p)
    try:
        out, err = p.communicate(timeout=timeout)
    except BaseException:
        p.kill()
        p.wait()
        raise
    finally:
        with lock:
            children.discard(p)
    # one signal to the process group (Ctrl-C) ends the child too, maybe before it has reached this process: a failed child is
    # given a moment for that, so it is not reported as a failure
    end = time.time() + 0.5
    while p.returncode and not stopped_by and time.time() < end:
        time.sleep(0.01)
    if stopped_by:
        raise Stopped()
    if check and p.returncode:
        raise subprocess.CalledProcessError(p.returncode, cmd, out, err)
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def end_children(end):
    """Sends the running children TERM and, to those still there at the time `end`, KILL. No child is started after stopped_by is set."""
    with lock:
        live = list(children)
    for p in live:
        p.terminate()
    for p in live:
        try:
            p.wait(timeout=max(0, end - time.time()))
        except subprocess.TimeoutExpired:
            p.kill()


def say(line):
    if stopped_by:
        raise Stopped()
    print(line, flush=True)


def report(ok, what, why=""):
    global fails
    if not ok:
        fails += 1
    say(("ok    " if ok else "FAIL  ") + what + ("" if ok else ": " + why))


def git(repo, *args):
    run_child(["git", "-C", repo] + list(args), check=True,
              env={"PATH": os.environ["PATH"], "HOME": repo, "GIT_CONFIG_NOSYSTEM": "1"})


def make_repo(dest, task):
    own = os.path.join(task, "base")
    shutil.copytree(own if os.path.isdir(own) else os.path.join(HERE, "base"), dest)
    if os.path.isdir(os.path.join(task, "overlay")):
        shutil.copytree(os.path.join(task, "overlay"), dest, dirs_exist_ok=True)
    git(dest, "init", "-q", "-b", "main")
    git(dest, "config", "user.email", "vs@example.invalid")
    git(dest, "config", "user.name", "vs")
    git(dest, "add", "--", ".")
    git(dest, "commit", "-q", "-m", "base")


def judge(task, repo):
    p = run_child([sys.executable, os.path.join(HERE, "check.py"), task, repo], universal_newlines=True, timeout=300)
    return json.loads(p.stdout.strip().splitlines()[-1])


def norm(text):
    return " ".join(text.split())


def read_expect(sols, s):
    try:
        return open(os.path.join(sols, s, "expect")).read().split()
    except OSError:
        return []


def copy_solution(sols, s, dest):
    """Copies the solution over the repo. With a file `from` in it, the solution named there goes first.
    Returns what is wrong with the from file, or "" after copying."""
    skip = shutil.ignore_patterns("expect", "from")
    try:
        first = open(os.path.join(sols, s, "from")).read().strip()
    except OSError:
        first = ""
    else:
        if first == s:
            return "from names the solution itself"
        if first not in os.listdir(sols) or not os.path.isdir(os.path.join(sols, first)):
            return "from names no solution folder"
        if os.path.exists(os.path.join(sols, first, "from")):
            return "from names %s, which has a from file of its own" % first
        shutil.copytree(os.path.join(sols, first), dest, dirs_exist_ok=True, ignore=skip)
    shutil.copytree(os.path.join(sols, s), dest, dirs_exist_ok=True, ignore=skip)
    return ""


def judge_solution(task, sols, s, dest):
    """Builds the repo of one solution and judges it. Returns (what is wrong with its from file, result). Runs in a worker thread."""
    make_repo(dest, task)
    wrong = copy_solution(sols, s, dest)
    if wrong:
        return wrong, None
    git(dest, "add", "--", ".")
    git(dest, "commit", "-q", "-m", "solution")
    return "", judge(task, dest)


def try_solution(task, sols, s, dest):
    """judge_solution, with an exception turned into a result, so that the solution is named. Returns (what is wrong, hint, result)."""
    try:
        wrong, r = judge_solution(task, sols, s, dest)
    except Stopped:
        raise
    except Exception as e:
        return "could not be judged", norm("%s: %s" % (type(e).__name__, e)), None
    return wrong, "see %s/from" % s, r


def promises_check(task, name, repo, names, actual):
    path = os.path.join(task, "PROMISES.md")
    if not os.path.exists(path):
        report(os.path.exists(os.path.join(task, "requirements.tsv")), "%s: has requirements.tsv or PROMISES.md" % name)
        return
    rows = []
    for l in open(path):
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        if l.lstrip().startswith("| P") and len(cells) == 4:
            rows.append(cells)
    report(len(rows) > 0, "%s: PROMISES.md has promise rows" % name)
    used = set()
    covered = {}
    for pid, f, phrase, tests in rows:
        phrase = phrase.strip('"')
        try:
            text = norm(open(os.path.join(repo, f)).read())
        except OSError:
            text = ""
        report(phrase != "" and norm(phrase) in text, "%s: %s quotes %s" % (name, pid, f), "no such text: %s" % phrase)
        covered.setdefault(f, []).append(norm(phrase))
        ts = tests.replace(",", " ").split()
        report(len(ts) > 0 and all(t in names for t in ts), "%s: %s names hidden tests that exist" % (name, pid), "tests %s" % ts)
        used.update(ts)
    report(used == set(names), "%s: every hidden test belongs to a promise" % name, "not named: %s" % sorted(set(names) - used))
    # every numbered item of a promised file is covered by a row (a promise nobody tests is a defect of the task)
    for f, phrases in sorted(covered.items()):
        for line in open(os.path.join(repo, f)):
            if re.match(r"\d+\. ", line):
                report(any(p in norm(line) for p in phrases), "%s: item of %s has a promise row" % (name, f), line.strip()[:70])
    # the wrong solutions
    sols = os.path.join(task, "solutions")
    bad = {}
    for s_ in sorted(os.listdir(sols)):
        want = read_expect(sols, s_)
        if want and want != ["pass"]:
            bad[s_] = set(want)
    report(len(bad) >= 2, "%s: at least 2 wrong solutions" % name, "found %d" % len(bad))
    for s_, w in bad.items():
        others = set().union(*[v for k, v in bad.items() if k != s_]) if len(bad) > 1 else set()
        same = [k for k in bad if k != s_ and actual.get(k) == actual.get(s_)]
        report(not same, "%s: wrong solution %s fails a set of hidden tests that no other wrong solution fails" % (name, s_), "same as %s" % same)
        report(bool(w - others), "%s: wrong solution %s fails a hidden test that no other wrong solution fails" % (name, s_), "expect %s" % sorted(w))


def split_sections(path):
    """The lines of a kit-sections.md outside its "For this repo" list, and the lines of that list."""
    rest, items, inside = [], [], False
    for line in open(path):
        inside = inside and line.startswith("- ")
        (items if inside else rest).append(line)
        inside = inside or line.rstrip().endswith("For this repo:")
    return rest, items


def sections_check(task, name, repo):
    path = os.path.join(task, "kit-sections.md")
    if not os.path.exists(path):
        return
    rest, items = split_sections(path)
    shared = split_sections(os.path.join(HERE, "kit-sections.md"))[0]
    report(bool(items) and rest == shared, "%s: kit-sections.md differs from the shared one only in the list" % name, "%d list lines" % len(items))
    missing = [f for f in re.findall(r"`([^`]+\.md)`", "".join(items)) if not os.path.isfile(os.path.join(repo, f))]
    report(not missing, "%s: the list of kit-sections.md names only files of its repo" % name, "not there: %s" % " ".join(missing))


def main(task):
    task = os.path.abspath(task)
    name = os.path.basename(task)
    work = tempfile.mkdtemp(prefix="vs-validate.")
    temps.append(work)
    os.environ["TMPDIR"] = work  # the temp folders of check.py go inside, so they are removed with it

    try:
        repo = os.path.join(work, "repo")
        make_repo(repo, task)
        r = judge(task, repo)
        report(r["existing_total"] > 0 and not r["existing_failed"], "%s: the repo as given passes its own tests" % name, str(r))
        report(not r["correct"] and r["hidden_failed"], "%s: the repo as given fails the check (the task is not done)" % name, str(r))
        sols = os.path.join(task, "solutions")
        actual = {}
        report(any(read_expect(sols, s) == ["pass"] for s in os.listdir(sols)), "%s: has a reference solution (expect: pass)" % name, "no solution folder says pass")
        solutions = sorted(os.listdir(sols))
        # side by side, but reported in the order of the names, so the output is the same every time. map gives each result as soon
        # as it and those before it are there, so a later solution that hangs does not hold back their lines
        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            judged = pool.map(lambda s: try_solution(task, sols, s, os.path.join(work, "s-" + s)), solutions)
            for s, (wrong, hint, r) in zip(solutions, judged):
                if wrong:
                    report(False, "%s: solution %s: %s" % (name, s, wrong), hint)
                    continue
                actual[s] = frozenset(r["hidden_failed"]) | frozenset(r["existing_failed"])
                want = read_expect(sols, s)
                if not want:
                    report(False, "%s: solution %s has an expect file" % (name, s), "missing or empty: say pass, or the hidden tests that must fail")
                    continue
                if want == ["pass"]:
                    report(r["correct"], "%s: solution %s is judged correct" % (name, s), str(r))
                    continue
                # as root the permission tests skip, so what only they catch cannot be checked there; everywhere else a skip excuses nothing
                excused = set(want) & set(r.get("hidden_skipped", [])) if hasattr(os, "geteuid") and os.geteuid() == 0 else set()
                if excused:
                    say("skip  %s: wrong solution %s: not checked as root, these tests skipped: %s" % (name, s, " ".join(sorted(excused))))
                left = set(want) - excused
                if left:
                    own_ok = not r["existing_failed"] or not os.path.exists(os.path.join(task, "PROMISES.md"))
                    report(own_ok and not r["correct"] and left <= set(r["hidden_failed"]) | set(r["existing_failed"]),
                           "%s: wrong solution %s is judged wrong, with %s failing" % (name, s, " ".join(w for w in want if w in left)), str(r))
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
        tsv = os.path.join(task, "requirements.tsv")
        if os.path.exists(tsv):
            rows = [l.rstrip("\n").split("\t") for l in open(tsv) if l.strip()]
            report(sorted(r[0] for r in rows) == sorted(names), "%s: requirements.tsv lists every hidden test once" % name,
                   "tsv %s, tests %s" % (sorted(r[0] for r in rows), sorted(names)))
            for t, f, phrase in rows:
                src = os.path.join(task, "prompt.md") if f == "prompt" else os.path.join(repo, f)
                try:
                    found = phrase in open(src).read().replace("\n", " ")
                except OSError:
                    found = False
                report(found, "%s: %s is documented in %s" % (name, t, f), "no such text: %s" % phrase)
        promises_check(task, name, repo, names, actual)
        sections_check(task, name, repo)
        # the prompt never names the kit, agents, reviews or the checks
        prompt = open(os.path.join(task, "prompt.md")).read().lower()
        bad = [w for w in ("agent", "review", "kit", "hidden", "check", "subagent", "scout", "implementer") if re.search(r"\b%s" % w, prompt)]
        report(not bad, "%s: the prompt does not name the kit, agents, reviews or checks" % name, "found %s" % bad)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 1 if fails else 0


def run(task):
    """main() with the TERM and INT handler. Ends the process with the exit code, without Python's shutdown: that one puts the
    default handlers back, and waits for threads that may be stuck in a print."""
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    # main() runs in a thread: a print that blocks there does not keep the main thread from ending the run
    job = concurrent.futures.ThreadPoolExecutor(1).submit(main, task)
    # never wait without a limit: a signal that a worker thread takes (Linux, after a STOP and CONT) does not wake this thread,
    # and the handler runs only here
    while not stopped_by and not job.done():
        concurrent.futures.wait([job], timeout=0.05)
    if not stopped_by and job.exception():
        # Python reports it on the way out, which blocks on a stderr nobody reads: the signals end the process by themselves again
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.signal(signal.SIGINT, signal.SIG_DFL)
    if not stopped_by:
        os._exit(job.result())  # an exception of main() is raised here, and ends the process with its traceback
    end = time.time() + 2
    end_children(end)
    # what is still writing into a temp folder gets 2 seconds; a thread stuck in a print does not finish, and writes nothing. Counted
    # in steps, not by the clock: a process that stood still meanwhile (swapping, STOP) has not given its threads that time
    for _ in range(40):
        if concurrent.futures.wait([job], timeout=0.05).done:
            break
    for d in temps:
        shutil.rmtree(d, ignore_errors=True)
    os._exit(128 + stopped_by[0])


if __name__ == "__main__":
    run(sys.argv[1])
