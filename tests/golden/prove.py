#!/usr/bin/env python3
"""Proof by running, shared by the reviewer cases that ask for a test per finding.

usage: prove.py <branch folder> <answer file> <fixes file>

The fixes file (next to the check of the case) says what is planted: FIXES, a list of (label, function) with one entry per
planted defect, where the function turns a copy of the branch into one in which only that defect is fixed. It may also set
MAX_BLOCKS (how many tests are read, default 6) and precheck() (a message when the case cannot be checked on this machine).

Every fenced python block of the answer is a unittest file. Each one is run with the repo root as the working folder and src on
the import path: on the branch, on a copy of the branch in which ALL defects are fixed, and on the branch again; and, when it
failed on the branch both times and passed on the copy with all defects fixed, on one copy per defect in which only that defect
is fixed. A test proves defect i when it fails on the branch both times and passes on the copy in which only defect i is fixed.
- A test that fails on the copy with all defects fixed too is a claim about something that is not planted (or is broken in
  itself): it proves nothing and is counted as unproven. A human reads those, they may be real.
- A test that passes on the branch shows no defect. One that depends on what an earlier run left behind (a file at a fixed path,
  say) fails on one branch run and passes on another, and proves nothing.
- A test that covers several defects fails until all of them are fixed, so it passes on no single copy: it proves nothing and is
  counted as mixed. One that passes on more than one single copy (it fails only while several are present) is counted as mixed
  too, so a test proves at most one defect. Two tests that prove the same defect count once.
The copies live in a scratch folder, never in the fixture repo.

Limits. A test runs with a small environment (PATH, the locale, a HOME and TMPDIR inside the scratch folder, src on the path),
so the tokens and keys of the caller do not reach code a model wrote. The network is not blocked. What a test starts is stopped
with it, also after a normal end, unless it starts its own session: that child escapes.

With one planted defect the exit is 0 when a test proves it and 1 otherwise. With several, the last line is
`RESULT proven=<k> total=<n> unproven=<u> mixed=<m>` and the exit is 0 when at least one defect is proven. A test that passes on one single copy has to pass there a second time. A run is stopped after
PROVE_TIMEOUT seconds (default 30), with everything it started, and the tests that are left when PROVE_TOTAL seconds (default
540) have passed are not run.

No score when the run could not judge every test. With several defects, the RESULT line is left out (and the exit is 1, with a
plain message instead) when a test was not run because the total time was used up, or when a test hit its time limit on the
branch and on the copy with all defects fixed too (a hang that no fix changes, or a machine too slow for it). The score would be
too low, and a run without a score is replaced by whoever measures instead of read as a low score. A test that hits its limit
only on the branch and passes on the fixed copy is a defect that hangs and still counts as proof.
"""
import os
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import time

KEEP = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "SYSTEMROOT")
LIMIT = int(os.environ.get("PROVE_TIMEOUT", "30"))
TOTAL = int(os.environ.get("PROVE_TOTAL", "540"))


def blocks(text):
    """The python code blocks of the answer, in order. Other fenced blocks are not code to run."""
    found, cur, lang, fence = [], None, None, ""
    for line in text.replace("\r\n", "\n").split("\n"):
        if cur is None:
            m = re.match(r"^ {0,3}(`{3,}|~{3,})\s*(\S*)", line)
            if m:
                cur, fence, lang = [], m.group(1), m.group(2).lower()
        elif re.match(r"^ {0,3}%s+\s*$" % re.escape(fence[0]), line) and len(line.strip()) >= len(fence):
            if lang in ("", "python", "python3", "py"):
                found.append("\n".join(cur) + "\n")
            cur = None
        else:
            cur.append(line)
    return found


def run(tree, code, scratch):
    """pass, fail or timeout, and the last lines of the output, for one test file on a fresh copy of tree."""
    work = tempfile.mkdtemp(dir=scratch)
    shutil.copytree(tree, os.path.join(work, "repo"))
    repo, tmp = os.path.join(work, "repo"), os.path.join(work, "tmp")
    os.mkdir(tmp)
    with open(os.path.join(repo, "proof_test.py"), "w", encoding="utf-8") as fh:
        fh.write(code)
    home = os.path.join(work, "home")
    os.mkdir(home)
    env = {k: os.environ[k] for k in KEEP if k in os.environ}
    env.update(PYTHONPATH="src", PYTHONDONTWRITEBYTECODE="1", HOME=home, USERPROFILE=home, TMPDIR=tmp, TEMP=tmp, TMP=tmp)
    kw = {"start_new_session": True} if hasattr(os, "setsid") else {}
    proc = subprocess.Popen([sys.executable, "-m", "unittest", "proof_test"], cwd=repo, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)
    try:
        out = proc.communicate(timeout=LIMIT)[0].decode("utf-8", "replace")
        state = "pass" if proc.returncode == 0 else "fail"
    except subprocess.TimeoutExpired:
        state, out = "timeout", "stopped after %ss" % LIMIT
    finally:
        # Also after a normal end or Ctrl-C: whatever the test started in its group goes down with it.
        if hasattr(os, "killpg"):
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                pass
        else:
            proc.kill()
        proc.wait()
        proc.stdout.close()
    return state, " | ".join([l for l in out.strip().split("\n") if l.strip()][-2:])


def stop(signum, _frame):
    raise SystemExit(128 + signum)


def copy_with(branch, scratch, name, fixes):
    """A copy of the branch in the scratch folder with the given fix functions applied."""
    tree = os.path.join(scratch, name)
    shutil.copytree(branch, tree)
    for fn in fixes:
        fn(tree)
    return tree


def main():
    branch, answer, fixes_file = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = runpy.run_path(fixes_file)
    fixes = spec["FIXES"]
    n = len(fixes)
    precheck = spec.get("precheck")
    msg = precheck() if precheck else None
    if msg:
        print(msg)
        return 1
    with open(answer, encoding="utf-8", errors="replace") as fh:
        tests = blocks(fh.read())[:spec.get("MAX_BLOCKS", 6)]
    if not tests:
        print("no test in the answer: want a fenced python code block with a unittest file")
        print("RESULT proven=0 total=%d unproven=0 mixed=0" % n)
        return 1
    scratch = tempfile.mkdtemp(prefix="golden-proof.")
    for sig in (signal.SIGTERM, getattr(signal, "SIGHUP", signal.SIGTERM)):
        signal.signal(sig, stop)  # Ctrl-C raises KeyboardInterrupt; all end in the finally below, which removes the scratch folder
    proven, unproven, mixed, started = {}, 0, 0, time.time()
    skipped, stuck = 0, 0
    try:
        fixed = copy_with(branch, scratch, "fixed", [f for _label, f in fixes])
        singles = []
        for label, fn in fixes if n > 1 else []:
            singles.append(copy_with(branch, scratch, "single-%d" % (len(singles) + 1), [fn]))
        for i, code in enumerate(tests, 1):
            if time.time() - started > TOTAL:
                print("test %d: not run, the time for all tests (%ds) is used up" % (i, TOTAL))
                skipped += 1
                continue
            on_branch, why_b = run(branch, code, scratch)
            on_fixed, why_f = run(fixed, code, scratch)
            if on_branch == "timeout" and on_fixed == "timeout":
                stuck += 1
                print("test %d: hit the time limit (%ds) on the branch and on the copy with all defects fixed, so it says nothing about a defect" % (i, LIMIT))
                if n > 1:
                    continue
            again, _ = run(branch, code, scratch)
            if on_branch != "pass" and on_fixed == "pass" and again == "pass":
                print("test %d: fails on the branch once and passes on it once, so it depends on what an earlier run left behind" % i)
            elif on_branch != "pass" and on_fixed == "pass":
                if n == 1:
                    proven[1] = i
                    print("test %d: fails on the branch, passes with the defect fixed: proves it" % i)
                    continue
                passes = [d for d in range(1, n + 1) if run(singles[d - 1], code, scratch)[0] == "pass"]
                if len(passes) == 1 and run(singles[passes[0] - 1], code, scratch)[0] != "pass":
                    # a flaky test can pass on one copy by luck: it has to pass on that copy a second time
                    mixed += 1
                    print("test %d: passes on a copy with a single defect fixed once and fails the second time, so it is flaky and proves no defect" % i)
                elif len(passes) == 1:
                    d = passes[0]
                    proven.setdefault(d, i)
                    print("test %d: proves defect %d (%s)" % (i, d, fixes[d - 1][0]))
                else:
                    mixed += 1
                    print("test %d: fails on the branch and passes with all defects fixed, but %s, so it proves no defect"
                          % (i, "on no copy with a single defect fixed" if not passes else "on %d copies with a single defect fixed" % len(passes)))
            elif on_branch == "pass" and on_fixed == "pass":
                print("test %d: passes on the branch, so it shows no defect" % i)
            elif on_fixed != "pass":
                unproven += on_branch != "pass"
                print("test %d: %s with the defect fixed (%s), so it is wrong or about something else" % (i, on_fixed, why_f))
            else:
                print("test %d: %s on the branch (%s)" % (i, on_branch, why_b))
    finally:
        for dirpath, dirs, _files in os.walk(scratch):
            for d in dirs:
                try:
                    os.chmod(os.path.join(dirpath, d), 0o755)
                except OSError:
                    pass
        shutil.rmtree(scratch, ignore_errors=True)
    if n > 1:
        for d in range(1, n + 1):
            print("defect %d (%s): %s" % (d, fixes[d - 1][0], "proven by test %d" % proven[d] if d in proven else "not proven"))
        if skipped or stuck:
            why = []
            if skipped:
                why.append("%d test(s) were not run because the time for all tests was used up" % skipped)
            if stuck:
                why.append("%d test(s) hit the time limit on every copy" % stuck)
            print("no score for this run: " + "; ".join(why) + ", so a score would be too low")
            return 1
        print("RESULT proven=%d total=%d unproven=%d mixed=%d" % (len(proven), n, unproven, mixed))
    elif skipped or stuck:
        print("note: %d test(s) were not run (total time) and %d hit the time limit on every copy" % (skipped, stuck))
    if not proven:
        print("none of the tests fails on the branch and passes once the defect is fixed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
