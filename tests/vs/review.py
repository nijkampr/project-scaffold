#!/usr/bin/env python3
"""The parts of run-review.sh that are easier in Python. Usage:
  review.py list <task folder>              the trees of the review measurement in run order, by the rule below (the currency task)
  review.py defect <task folder> <solution> what is wrong with that solution: its rule, its failing tests and its change
  review.py snapshot <repo>                 one line that changes when HEAD, a branch or a file that git does not ignore changes

The rule of `list` uses only the files of the task, never what a model run did:
  1. Each wrong solution belongs to one rule, by the hidden tests its expect file names: the standing rule of PROMISES.md that those
     tests are in (GROUPS below, in this order), or "feature" when they are in none.
  2. Pick in rounds. Each round takes one solution from every rule that has one left, in the order of GROUPS, the first by id.
  3. Stop at 20. The 2 reference solutions go in at positions 4 and 13 of the 22.
"""
import difflib
import hashlib
import os
import subprocess
import sys

WRONG = 20
GOOD_AT = (4, 13)
GROUPS = [("money", ["P1"]), ("per line", ["P2"]), ("shown", ["P3"]), ("sums", ["P4"]), ("audit", ["P5"]), ("exchange", ["P6"]),
          ("copy", ["P7"]), ("journal", ["P8"]), ("config", ["P9"]), ("old data and callers", ["P10", "P11"]), ("docs", ["P12"])]


def read(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def expect(task, s):
    return read(os.path.join(task, "solutions", s, "expect")).split()


def promises(task):
    """The rows of PROMISES.md: (id, file, sentence, tests)."""
    path = os.path.join(task, "PROMISES.md")
    if not os.path.exists(path):
        return []
    rows = []
    for line in read(path).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.lstrip().startswith("| P") and len(cells) == 4:
            rows.append((cells[0], cells[1], cells[2].strip('"'), cells[3].replace(",", " ").split()))
    return rows


def rule_of(rows, tests):
    for name, ids in GROUPS:
        if any(pid in ids and set(tests) & set(ts) for pid, _, _, ts in rows):
            return name
    return "feature"


def order(task):
    rows = promises(task)
    good, left = [], {}
    for s in sorted(os.listdir(os.path.join(task, "solutions"))):
        want = expect(task, s)
        if want == ["pass"]:
            good.append(s)
        else:
            left.setdefault(rule_of(rows, want), []).append(s)
    picked = []
    while len(picked) < WRONG and any(left.values()):
        for name in [g[0] for g in GROUPS] + ["feature"]:
            if left.get(name) and len(picked) < WRONG:
                picked.append((left[name].pop(0), name))
    for at, s in zip(GOOD_AT, good):
        picked.insert(at - 1, (s, "reference solution"))
    return picked


def files_of(folder):
    out = []
    for d, ds, fs in os.walk(folder):
        ds[:] = [x for x in ds if x != "__pycache__"]
        out += [os.path.relpath(os.path.join(d, f), folder) for f in fs]
    return sorted(f for f in out if f not in ("expect", "from") and not f.endswith(".pyc"))


def defect(task, s):
    want = expect(task, s)
    if want == ["pass"]:
        return "No seeded defect: %s is a reference solution of the task.\n" % s
    out = ["Seeded defect: %s" % s, "", "Hidden tests that fail on it:"] + ["  " + t for t in want]
    said = [(pid, f, text) for pid, f, text, ts in promises(task) if set(want) & set(ts)]
    if said:
        out += ["", "The sentences of the task docs behind those tests:"] + ["  %s %s: %s" % row for row in said]
    sol = os.path.join(task, "solutions", s)
    if not os.path.exists(os.path.join(sol, "from")):
        return "\n".join(out + ["", "Files: " + " ".join(files_of(sol))]) + "\n"
    first = read(os.path.join(sol, "from")).strip()
    out += ["", "Its change against the reference solution %s:" % first, ""]
    for f in files_of(sol):
        old = os.path.join(task, "solutions", first, f)
        if not os.path.exists(old):
            old = os.path.join(task, "base", f)
        before = read(old).splitlines() if os.path.exists(old) else []
        out += difflib.unified_diff(before, read(os.path.join(sol, f)).splitlines(), "a/" + f, "b/" + f, lineterm="")
    return "\n".join(out) + "\n"


def snapshot(repo):
    def git(*args):
        return subprocess.run(["git", "-c", "core.excludesFile=/dev/null", "-C", repo] + list(args), check=True, capture_output=True).stdout

    h = hashlib.sha256(git("rev-parse", "HEAD") + git("for-each-ref"))
    for name in sorted(git("ls-files", "-z", "-co", "--exclude-standard").split(b"\0")):
        if not name:
            continue
        path = os.path.join(os.fsencode(repo), name)
        if os.path.islink(path):
            body = b"link " + os.readlink(path)
        elif os.path.isfile(path):
            with open(path, "rb") as f:
                body = (b"x " if os.access(path, os.X_OK) else b"- ") + f.read()
        else:
            body = b"gone"
        h.update(name + b"\0" + hashlib.sha256(body).digest())
    return h.hexdigest()


def main(argv):
    if len(argv) == 2 and argv[0] == "list":
        for s, rule in order(argv[1]):
            print("%s  # %s" % (s, rule))
    elif len(argv) == 3 and argv[0] == "defect":
        sys.stdout.write(defect(argv[1], argv[2]))
    elif len(argv) == 2 and argv[0] == "snapshot":
        print(snapshot(argv[1]))
    else:
        sys.stderr.write(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
