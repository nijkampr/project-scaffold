#!/usr/bin/env python3
"""The parts of run-review.sh that are easier in Python. Usage:
  review.py list <task folder>              the trees of the review measurement in run order, by the rule below (the currency task)
  review.py defect <task folder> <solution> what is wrong with that solution: its rule, its failing tests and its change
  review.py snapshot <repo>                 one line that changes when HEAD, a branch or a file that git does not ignore changes
  review.py open <out>                      make the settings file <out>/.review, or refuse when it is gone, empty or damaged
  review.py get <out> <key>                 one value of the settings file, as JSON
  review.py put <out> <key> <json>          change one value of it
  review.py same <out> <model> <effort> <cap> <commit> <version> <task> <id>...
                                            exit 1 and say what differs when the counted runs under <out> are of another set
  review.py blind <task folder> <dir> <seed or ""> <record.json>...
                                            the counted answers next to their defect, shuffled, for a reader who does not see the side

The rule of `list` uses only the files of the task, never what a model run did:
  1. Each wrong solution belongs to one rule, by the hidden tests its expect file names: the standing rule of PROMISES.md that those
     tests are in (GROUPS below, in this order), or "feature" when they are in none.
  2. Pick in rounds. Each round takes one solution from every rule that has one left, in the order of GROUPS, the first by id.
  3. Stop at 20. The 2 reference solutions go in at positions 4 and 13 of the 22.
"""
import difflib
import glob
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile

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


def records(paths):
    for path in paths:
        try:
            rec = json.loads(read(path))
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and rec.get("review") is True:
            yield path, rec


def load(out):
    """The settings file, or None when it is empty or damaged."""
    try:
        state = json.loads(read(os.path.join(out, ".review")))
        ok = state["review"] == 1 and isinstance(state["set"], (dict, type(None))) and isinstance(state["streak"], bool)
        return state if ok and all(isinstance(state[k], int) for k in ("retries", "trial_retries")) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def save(out, state):
    path = os.path.join(out, ".review")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(path + ".tmp", path)


def open_state(out):
    if os.path.lexists(os.path.join(out, ".review")):
        if load(out) is not None:
            return 0
        sys.stderr.write("error: the settings file %s/.review is empty or damaged, so the runs under this folder cannot be held to one set. "
                         "Nothing was started.\n" % out)
        return 1
    paths = []
    for d, _, fs in os.walk(out):
        paths += [os.path.join(d, f) for f in fs if f == "record.json"]
    if paths:
        if any(True for _ in records(paths)):
            sys.stderr.write("error: the settings file %s/.review is gone while the folder holds review runs. Put it back, or use a new --out "
                             "folder. Nothing was started.\n" % out)
        else:
            sys.stderr.write("error: %s holds runs that are not review runs. Use --out with a folder of its own. Nothing was started.\n" % out)
        return 1
    save(out, {"review": 1, "set": None, "retries": 0, "trial_retries": 0, "streak": False})
    return 0


def same(out, model, effort, cap, commit, version, task, ids):
    """The settings of the first counted run are kept in .review; they and every counted record must fit this call."""
    now = {"model": model, "effort": effort, "cap": float(cap), "commit": commit, "claude": version, "task": task, "list": ids}
    state = load(out)
    differ = {}
    then = state["set"]
    if then is not None:
        for key, value in now.items():
            if then.get(key) != value:
                differ[key] = "%s there, %s now" % (then.get(key), value)
    for _, rec in records(sorted(glob.glob(os.path.join(glob.escape(out), "*", "*", "record.json")))):
        if rec.get("trial"):
            continue
        for key, field in (("model", "main_model"), ("effort", "effort"), ("cap", "cap"), ("commit", "commit"), ("claude", "claude_version"), ("task", "task")):
            if rec.get(field) != now[key]:
                differ.setdefault(key, "%s in a record, %s now" % (rec.get(field), now[key]))
        sol = rec.get("solution")
        at = ids.index(sol) + 1 if sol in ids else None
        if rec.get("order") != at:
            differ.setdefault("position of " + str(sol), "%s in a record, %s now" % (rec.get("order"), at or "not in the list"))
    if differ:
        sys.stderr.write("error: %s holds runs of another set. Nothing was started. It differs in:\n" % out)
        sys.stderr.write("".join("  %s: %s\n" % kv for kv in differ.items()))
        return 1
    if then is None:
        state["set"] = now
        save(out, state)
    return 0


def blind(task, dest, seed, paths):
    picked = [(p, r) for p, r in records(paths) if not r.get("trial") and not r.get("old") and r.get("status") in ("valid", "limit")]
    if any(r.get("task") != os.path.basename(task) for _, r in picked):
        sys.stderr.write("error: these records are of another task than %s\n" % task)
        return 2
    seed = int(seed) if seed else random.SystemRandom().randrange(10**9)
    # the records come sorted by side: without the shuffle the folders would be made side by side
    random.Random(seed).shuffle(picked)
    os.makedirs(dest, exist_ok=True)
    made = []
    with open(dest + ".key.tsv", "w", encoding="utf-8") as key:
        key.write("# seed %d\nfolder\tside\tsolution\n" % seed)
        for path, rec in picked:
            d = tempfile.mkdtemp(prefix="", dir=dest)
            # without the marker lines of the run, which the reader has no use for
            with open(os.path.join(os.path.dirname(path), "answer.txt"), "rb") as f:
                answer = re.sub(rb"(?m)^\[record marker vsm-[0-9a-f]+\]\n", b"", f.read())
            with open(os.path.join(d, "answer.txt"), "wb") as f:
                f.write(answer)
            with open(os.path.join(d, "defect.txt"), "w", encoding="utf-8") as f:
                f.write(defect(task, rec["solution"]))
            key.write("%s\t%s\t%s\n" % (os.path.basename(d), rec["side"], rec["solution"]))
            made += [os.path.join(d, "answer.txt"), os.path.join(d, "defect.txt"), d]
    for p in made + [dest]:
        os.utime(p, (946684800, 946684800))
    print("%d answers under %s, the key is %s.key.tsv: keep it from the reader" % (len(picked), dest, dest))
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "list":
        for s, rule in order(argv[1]):
            print("%s  # %s" % (s, rule))
    elif len(argv) == 3 and argv[0] == "defect":
        sys.stdout.write(defect(argv[1], argv[2]))
    elif len(argv) == 2 and argv[0] == "snapshot":
        print(snapshot(argv[1]))
    elif len(argv) == 2 and argv[0] == "open":
        return open_state(argv[1])
    elif len(argv) == 3 and argv[0] == "get":
        print(json.dumps(load(argv[1])[argv[2]]))
    elif len(argv) == 4 and argv[0] == "put":
        state = load(argv[1])
        state[argv[2]] = json.loads(argv[3])
        save(argv[1], state)
    elif len(argv) >= 9 and argv[0] == "same":
        return same(argv[1], argv[2], argv[3], argv[4], argv[5], argv[6], argv[7], argv[8:])
    elif len(argv) >= 4 and argv[0] == "blind":
        return blind(argv[1], argv[2], argv[3], argv[4:])
    else:
        sys.stderr.write(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
