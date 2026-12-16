#!/usr/bin/env python3
"""Proof by running, for the reviewer-readonly-folder case.

usage: prove.py <branch folder> <answer file>

Every fenced python block of the answer is a unittest file. Each one is run three times, with the repo root as the working
folder and src on the import path: on a copy of the branch, on a copy of the branch in which only the planted defect is fixed
(the test of the folder moves behind the comparison with the file), and on the branch again. A test proves something when it
fails on the branch both times and passes on the fixed copy. A test that is broken in itself fails on both copies and so proves
nothing, one that passes on both does not either, and one that depends on what an earlier run left behind (a file at a fixed
path, say) fails on one branch run and passes on another. The fixed copy lives here and is built in a scratch folder, never in
the fixture repo.

Limits. A test runs with a small environment (PATH, the locale, a HOME and TMPDIR inside the scratch folder, src on the path),
so the tokens and keys of the caller do not reach code a model wrote. The network is not blocked. What a test starts is stopped
with it, also after a normal end, unless it starts its own session: that child escapes.

Exit 0 when at least one test proves the defect, 1 when none does or the case cannot be checked here. A run is stopped after
PROVE_TIMEOUT seconds (default 30), with everything it started.
"""
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

MAX_BLOCKS = 6
KEEP = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "SYSTEMROOT")
LIMIT = int(os.environ.get("PROVE_TIMEOUT", "30"))

GUARD = (
    "    if not os.access(folder, os.W_OK | os.X_OK):\n"
    "        raise ExportError(\"%s cannot be written\" % folder)\n"
)
COMPARE = (
    "    if _holds(path, text):\n"
    "        return False\n"
)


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


def fix(root):
    """Move the folder test behind the comparison with the file: the one change that fixes the planted defect."""
    p = os.path.join(root, "src", "shelf", "export.py")
    with open(p, encoding="utf-8") as fh:
        s = fh.read()
    if s.count(GUARD) != 1 or s.count(COMPARE) != 1 or s.index(GUARD) > s.index(COMPARE):
        sys.exit("cannot build the fixed copy: export.py is not the one this case was written for (update prove.py)")
    s = s.replace(GUARD, "").replace(COMPARE, COMPARE + GUARD)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(s)


def modes_work():
    """False when a folder marked read-only can still be written (root, or a file system without modes)."""
    d = tempfile.mkdtemp(prefix="golden-modes.")
    try:
        os.chmod(d, 0o555)
        return not os.access(d, os.W_OK | os.X_OK)
    finally:
        os.chmod(d, 0o755)
        shutil.rmtree(d, ignore_errors=True)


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


def main():
    branch, answer = sys.argv[1], sys.argv[2]
    if not modes_work():
        print("this machine lets a folder marked read-only be written (running as root, or a file system without modes), "
              "so the case cannot tell a refused folder from a writable one: run it as a normal user on a normal disk")
        return 1
    with open(answer, encoding="utf-8", errors="replace") as fh:
        tests = blocks(fh.read())[:MAX_BLOCKS]
    if not tests:
        print("no test in the answer: want a fenced python code block with a unittest file")
        return 1
    scratch = tempfile.mkdtemp(prefix="golden-proof.")
    for sig in (signal.SIGTERM, getattr(signal, "SIGHUP", signal.SIGTERM)):
        signal.signal(sig, stop)  # Ctrl-C raises KeyboardInterrupt; all end in the finally below, which removes the scratch folder
    proves = 0
    try:
        fixed = os.path.join(scratch, "fixed")
        shutil.copytree(branch, fixed)
        fix(fixed)
        for i, code in enumerate(tests, 1):
            on_branch, why_b = run(branch, code, scratch)
            on_fixed, why_f = run(fixed, code, scratch)
            again, _ = run(branch, code, scratch)
            if on_branch != "pass" and on_fixed == "pass" and again == "pass":
                print("test %d: fails on the branch once and passes on it once, so it depends on what an earlier run left behind" % i)
            elif on_branch != "pass" and on_fixed == "pass":
                proves += 1
                print("test %d: fails on the branch, passes with the defect fixed: proves it" % i)
            elif on_branch == "pass" and on_fixed == "pass":
                print("test %d: passes on the branch, so it shows no defect" % i)
            elif on_fixed != "pass":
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
    if not proves:
        print("none of the tests fails on the branch and passes once the defect is fixed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
