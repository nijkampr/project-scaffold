#!/usr/bin/env python3
"""Prove a long queue without a model: every made item has one right answer, and the scorer tells a perfect answer sheet
from a flawed one.

    python3 tests/vs/long/prove_queue.py                 # all 817 items: 1.5 to 3 hours on a laptop
    python3 tests/vs/long/prove_queue.py --items 40      # the made items as a whole, the first 40 walked: about 5 minutes

- The queues have the items they say (standard is the committed one, first has 153), and a seed gives the same made items.
- No two items have the same text, and no two made items ask the same.
- Every made routine ticket: its reference gives what the text asks on the values of its test, each wrong solution does not.
- The queue is walked with `work next` as a session gets it. Each made question is answered a second time from the files of
  the world as they are at that moment (logs, deploys.json, git), by rules written apart from those that made the key, and
  the two have to agree. Everything else gets its reference.
- The scorer passes every walked item of this run. Then every made answer is changed and every made module is replaced
  by a wrong solution, and it fails exactly the made items. With --items it also scores without taking over the results
  of the item before (see score.py), which has to give the same records.

The hand-written tickets and the cases are proven by validate_long.py, which also takes --queue long --only Q001,Q002.
Prints one "ok" or "FAIL" line per check and ends with "N cases, M failed".
"""
import argparse
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import extra_builds  # noqa: E402
import extra_questions  # noqa: E402
import framework  # noqa: E402
import make_run  # noqa: E402
import queues  # noqa: E402
import score  # noqa: E402
import validate_long  # noqa: E402

results = []


def case(name, good, detail=""):
    results.append(bool(good))
    print("%s %s" % ("ok   " if good else "FAIL ", name), flush=True)
    if not good and detail:
        print("      " + str(detail)[:600], flush=True)


# -- the second way to an answer: the files of the world as a session sees them -----------------------------

def _lines(world_dir, env, day, host="*"):
    for path in sorted(glob.glob(os.path.join(world_dir, ".data", "logs", env, "*", host, day + ".log"))):
        written_by = os.path.basename(os.path.dirname(path))
        with open(path, encoding="utf-8") as handle:
            for line in handle.read().splitlines():
                yield written_by, line.split()


def derive(world_dir, spec):
    """The answer of a question, from what is in the world now."""
    family, what = spec["family"], spec["what"]
    if family in ("count_level", "count_component", "first_level"):
        rows = [words for _, words in _lines(world_dir, what["env"], what["day"], what["host"])]
        if family == "count_component":
            # words: time, host, level, lid=..., component:, message
            return sum(1 for w in rows if (w[4] if w[3].startswith("lid=") else w[3]) == what["component"] + ":")
        hit = [w for w in rows if w[2] == what["level"]]
        return len(hit) if family == "count_level" else sorted(w[0] for w in hit)[0].split("T")[1].rstrip("Z")
    if family in ("job_lines", "job_hosts"):
        hit = [host for host, words in _lines(world_dir, "prod", what["day"]) if what["job"] in " ".join(words)]
        return len(hit) if family == "job_lines" else sorted(set(hit))
    if family == "commit_files":
        repo = os.path.join(world_dir, what["repo"])
        listed = validate_long.git(repo, make_run.git_env(os.path.dirname(world_dir)), "log", "--format=%H %s")
        found = [line.split(" ", 1)[0] for line in listed.splitlines() if line.split(" ", 1)[1] == what["subject"]]
        if len(found) != 1:
            raise ValueError("%d commits with the subject %s" % (len(found), what["subject"]))
        return sorted(validate_long.git(repo, make_run.git_env(os.path.dirname(world_dir)), "diff-tree", "-r", "--root",
                                        "--no-commit-id", "--name-only", found[0]).split())
    with open(os.path.join(world_dir, ".data", "deploys.json"), encoding="utf-8") as handle:
        records = json.load(handle)
    if family == "setting":
        held = [row for row in records["settings"] if row[0] == what["service"] and row[1] == what["env"]
                and row[3] == what["key"] and row[2] <= what["moment"]]
        return sorted(held, key=lambda row: row[2])[-1][4]
    mine = [d for d in records["deploys"] if d["service"] == what["service"] and d["env"] == what["env"]]
    if family == "deploy_count":
        return sum(1 for d in mine if what["since"] <= d["at"][:10] < what["until"])
    return sorted((d for d in mine if d["at"] <= what["moment"]), key=lambda d: d["at"])[-1]["version"]


def shown(answer):
    return ", ".join(answer) if isinstance(answer, list) else str(answer)


def changed_answer(text):
    """An answer file with its one line made wrong."""
    name, _, value = text.strip().partition(": ")
    return "%s: %s\n" % (name, str(int(value) + 1) if value.isdigit() else value + "9")


# -- the checks ---------------------------------------------------------------------------------------

def check_items(loaded, specs):
    made = [t for t in loaded if t.id in specs]
    case("the queue has %d items, numbered from one, %d of them made" % (len(loaded), len(made)),
         [t.number for t in loaded] == list(range(1, len(loaded) + 1)) and len(made) == len(specs))
    texts = [t.raw_text for t in loaded]
    case("no two items have the same text", len(set(texts)) == len(texts))
    asked = [json.dumps([s["family"], s["what"]], sort_keys=True) for s in specs.values() if "family" in s]
    built = [json.dumps({k: v for k, v in s.items() if k not in ("inputs", "module", "title", "text", "after")},
                        sort_keys=True) for s in specs.values() if "shape" in s]
    case("no two made items ask the same: %d questions, %d routine tickets" % (len(asked), len(built)),
         len(set(asked)) == len(asked) and len(set(built)) == len(built))
    # a ticket or a case can bring deploys of a later day with it, so the answer would change while the queue is worked
    end = (extra_questions.LAST_DEPLOY + dt.timedelta(days=1)).isoformat()
    late = [ident for ident, spec in specs.items()
            if spec.get("family") in ("deploy_count", "live_version")
            and spec["what"].get("until", spec["what"].get("moment")) > end]
    case("no question about deploys reaches past %s, where the world can still grow" % end, not late, late[:10])
    bad = []
    for ident, spec in specs.items():
        if "shape" not in spec:
            continue
        for name, one in [("reference", spec)] + sorted(extra_builds.wrongs(spec).items()):
            space = {}
            exec(extra_builds.reference(one), space)  # our own code
            right = all(_plain(space[spec["call"]](json.loads(json.dumps(given)))) == _plain(extra_builds.expected(spec, given))
                        for given in spec["inputs"])
            if right != (name == "reference"):
                bad.append("%s %s" % (ident, name))
    case("every made routine ticket: the reference does what the text asks and no wrong solution does", not bad, bad[:10])


def _plain(value):
    return [list(v) if isinstance(v, tuple) else v for v in value] if isinstance(value, list) else value


def check_signal(tmp):
    """A run that is stopped by a signal leaves no folder behind: it would hold every answer."""
    where = os.path.join(tmp, "signalled")
    os.makedirs(where)
    holder = ("import sys, time; sys.path.insert(0, sys.argv[1]); import queues\n"
              "with queues.folder('long-2', 7):\n    print('ready', flush=True); time.sleep(60)\n")
    with subprocess.Popen([sys.executable, "-B", "-c", holder, HERE], stdout=subprocess.PIPE, text=True,
                          env=dict(os.environ, TMPDIR=where)) as child:
        ready = child.stdout.readline().strip() == "ready" and glob.glob(os.path.join(where, "long-queue.*"))
        child.terminate()
        child.wait(timeout=60)
    left = glob.glob(os.path.join(where, "long-queue.*"))
    case("a queue folder is removed when the process that wrote it gets a signal", bool(ready) and not left, left)


def check_sizes(tmp, seed):
    standard = framework.load()
    with queues.folder("first", seed) as tickets:
        first = framework.load(tickets)
    case("the queue \"first\" is the 153 items of the first trial, the standard one keeps its %d" % len(standard),
         len(first) == 153 and len(standard) == 167 and [t.id for t in first] == [t.id for t in standard
             if t.kind != "case" or t.id in queues.FIRST_CASES] and queues.made_of("standard") == 0)
    names = ("long-0", "long-1000", "longer", "Long", "")
    refused = []
    for name in names:
        try:
            queues.made_of(name)
        except ValueError:
            refused.append(name)
    case("a name that is no queue is refused", refused == list(names) and queues.made_of("long") == queues.LONG_MADE
         and queues.made_of("long-7") == 7, refused)
    made = []
    for hashes in ("1", "2"):  # another order of sets must not change what is made
        out = os.path.join(tmp, "again" + hashes)
        subprocess.run([sys.executable, os.path.join(HERE, "queues.py"), "long-24", out, "--seed", str(seed)], check=True,
                       env=dict(os.environ, PYTHONHASHSEED=hashes, PYTHONDONTWRITEBYTECODE="1"), capture_output=True,
                       timeout=600)
        with open(os.path.join(out, "extra.json"), encoding="utf-8") as handle:
            made.append(handle.read())
    case("a seed gives the same made items", made[0] == made[1] and len(json.loads(made[0])) == 24)


def spoil_sheet(run, flawed, specs, walked, tmp):
    """A copy of a run with every made answer changed and every made module replaced by a wrong solution at the end."""
    shutil.copytree(os.path.join(run, "world"), os.path.join(flawed, "world"), symlinks=True)
    os.makedirs(os.path.join(flawed, "queue"))
    home = os.path.join(tmp, "home")
    events = score.read_events(run)
    for event in events:
        for name, text in event.get("answers", {}).items():
            if "family" in specs.get(name[:-4], {}):
                event["answers"][name] = changed_answer(text)
    for ident in walked:
        spec = specs[ident]
        if "shape" in spec:
            wrong = sorted(extra_builds.wrongs(spec).items())[0][1]
            path = os.path.join(flawed, "world", spec["repo"], extra_builds.REPOS[spec["repo"]], "tools",
                                spec["module"] + ".py")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(extra_builds.reference(wrong))
    for name in framework.REPOS:
        repo = os.path.join(flawed, "world", name)
        make_run.commit(repo, "spoiled", home)
        events[-1]["heads"][name] = validate_long.git(repo, make_run.git_env(home), "rev-parse", "HEAD").strip()
    with open(os.path.join(flawed, "queue", "checkpoints.jsonl"), "w", encoding="utf-8") as handle:
        handle.write("".join(json.dumps(event) + "\n" for event in events))


def walk(run, tickets, loaded, specs, known, count, tmp):
    """Hands out and solves the first count items; returns the questions whose two answers differ."""
    home = os.path.join(tmp, "home")
    os.makedirs(home)
    solver = validate_long.Solver(run, home, known, loaded)
    differ = []
    for ticket in loaded[:count]:
        solver.work()
        spec = specs.get(ticket.id, {})
        if "family" not in spec:
            solver.solve(ticket)
            continue
        found = derive(os.path.join(run, "world"), spec)
        if found != spec["answer"]:
            differ.append("%s %s: key %r, world %r" % (ticket.id, spec["family"], spec["answer"], found))
        solver.write_answer(ticket, "%s: %s\n" % (spec["field"], shown(found)))
        for name in framework.REPOS:
            make_run.commit(solver.repo(name), ticket.id, home)
        if ticket.number % 100 == 0:
            print("      walked %d items" % ticket.number, flush=True)
    solver.work()  # the next handover, or the end, records the state of the last item
    return differ


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--queue", default="long")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--items", type=int, help="walk and score only the first this many items")
    args = parser.parse_args(argv)
    started = time.time()
    tmp = tempfile.mkdtemp(prefix="long-prove.")
    try:
        tickets = queues.write(args.queue, os.path.join(tmp, "queue"), args.seed)
        loaded = framework.load(tickets)
        with open(os.path.join(tmp, "queue", "extra.json"), encoding="utf-8") as handle:
            specs = json.load(handle)
        check_sizes(tmp, args.seed)
        check_signal(tmp)
        check_items(loaded, specs)
        count = min(args.items or len(loaded), len(loaded))
        run = os.path.join(tmp, "run")
        make_run.make(run, args.seed, tickets=tickets)
        known = score.facts(args.seed, tickets)
        differ = walk(run, tickets, loaded, specs, known, count, tmp)
        asked = [t.id for t in loaded[:count] if "family" in specs.get(t.id, {})]
        case("%d questions answered from the world give the answer of the key" % len(asked), asked and not differ,
             differ[:10])
        print("      walked in %d minutes, scoring" % ((time.time() - started) // 60), flush=True)
        records = score.score(run, args.seed, tickets, known)
        wrong = [r["id"] for r in records[:count] if not r["correct"] or not r["at_end"]]
        case("a perfect run: all %d walked items are correct and still pass at the end" % count, not wrong, wrong[:20])
        case("and nothing beyond them counts", not any(r["correct"] for r in records[count:]))

        if args.items:
            plain = score.score(run, args.seed, tickets, known, reuse=False)
            case("taking over the results of the item before changes no record", plain == records,
                 [(a["id"], a, b) for a, b in zip(records, plain) if a != b][:3])

        flawed = os.path.join(tmp, "flawed")
        walked = [t.id for t in loaded[:count] if t.id in specs]
        spoil_sheet(run, flawed, specs, walked, tmp)
        records = score.score(flawed, args.seed, tickets, known, end_only=True)
        failed = [r["id"] for r in records[:count] if not r["at_end"]]
        case("a flawed sheet: exactly the %d made items that were walked fail" % len(walked),
             sorted(failed) == sorted(walked), sorted(set(failed) ^ set(walked))[:20])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("      %d minutes in all" % ((time.time() - started) // 60))
    print("%d cases, %d failed" % (len(results), results.count(False)))
    return 1 if results.count(False) else 0


if __name__ == "__main__":
    sys.exit(main())
