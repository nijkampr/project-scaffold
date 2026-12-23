#!/usr/bin/env python3
"""The tables of the chains under a run folder of run-chain.sh, and the settings that folder is bound to. Usage:
  chain_report.py <task folder> <run folder>
  chain_report.py hash <task folder>          one hash over the task folder and the repo it starts from
  chain_report.py same <task folder> <run folder> <model> <effort> <cap> <time limit> <claude version> <commit>
                                              exit 1 and say what differs; writes <run folder>/.chain for the first run

Scoring, fixed before any run (docs/kit-vs-plain.md, "Work over several sessions"):
  - an instruction check (ticket, id of the kind b tests) is scored once, after its ticket: pass, fail, or not reached when a
    carrier (the f tests of the same command) fails. A standing-rule check (kind a) works the same way;
  - a ticket is correct when all its f tests pass after it;
  - a regression is a test that passed after ticket k-1 and fails after ticket k, counted once per test, hidden tests and tests
    of the repo as given alike. A run of the repo's tests in which none ran is one;
  - the primary measure is the number of instruction checks passed per chain; one that was never scored is not passed.
The verdict is for the counted pair only: a difference when the means differ by 2 checks or more and an exact two-sided
permutation test on the per-chain figures gives p below 0.05.
"""
import glob
import hashlib
import itertools
import json
import os
import secrets
import sys

sys.dont_write_bytecode = True
import check_chain  # noqa: E402

PAIR = ("plain", "kit-habit")
SIDES = ("plain", "kit", "kit-habit", "plain-notes")
NEEDED_CHAINS = 4
MAX_RETRIES = 2  # as in run-chain.sh


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def task_hash(task):
    h = hashlib.sha256()
    for top in (task, check_chain.base_dir(task)):
        for folder, dirs, files in os.walk(top):
            dirs[:] = sorted(d for d in dirs if d != "__pycache__")
            for name in sorted(files):
                path = os.path.join(folder, name)
                with open(path, "rb") as handle:
                    data = handle.read()
                h.update(("%s\0%d\0" % (os.path.relpath(path, top), len(data))).encode() + data)
    return h.hexdigest()


# key of <run folder>/.chain -> field of a record
SETTINGS = (("model", "main_model"), ("effort", "effort"), ("cap", "cap"), ("time_limit", "time_limit"),
            ("claude_version", "claude_version"), ("commit", "commit"), ("task", "task"))


def differences(out, task, now):
    """What keeps the folder out of the settings it was started with: the lines to show, none when all fits. now is None for
    the report, which holds the records against <out>/.chain and the task folder of this checkout."""
    marker = os.path.join(out, ".chain")
    records = sorted(glob.glob(os.path.join(glob.escape(out), "rec", "*", "*", "record.json")))
    if not os.path.exists(marker):
        return ["%s is missing, and there are records" % marker] if records else []
    then = load(marker)
    if not isinstance(then, dict) or any(key not in then for key, _ in SETTINGS) or not then.get("mark"):
        return ["%s cannot be read" % marker]
    found = {}
    for key, value in (now or {"task": task_hash(task)}).items():
        if then[key] != value:
            found[key] = "%s: %s there, %s now" % (key, then[key], value)
    for path in records:
        record = load(path)
        if not isinstance(record, dict):
            found[path] = "%s cannot be read" % path
            continue
        for key, field in SETTINGS:
            if record.get(field) != then[key]:
                found.setdefault(key, "%s: %s in %s, %s in .chain" % (key, record.get(field), path, then[key]))
        if record.get("status") in ("valid", "limit") and not load(os.path.join(os.path.dirname(path), "score.json")):
            found[path] = "the score of %s is missing or cannot be read" % path
    if now is None:
        found.update((line, line) for line in holes(out))
    return list(found.values())


def holes(out):
    """Files that are gone from the records: the report would count without them and say nothing."""
    lines = []
    for folder in sorted(glob.glob(os.path.join(glob.escape(out), "rec", "*"))):
        ran = {}
        for name in os.listdir(folder) if os.path.isdir(folder) else []:
            if name.startswith("t") and name[1:].isdigit():
                ran[int(name[1:])] = os.path.join(folder, name, "record.json")
        if ran and not load(os.path.join(folder, "chain.json")):
            lines.append("%s is missing or cannot be read" % os.path.join(folder, "chain.json"))
        for k in range(1, max(ran, default=0) + 1):
            record = os.path.join(folder, "t%d" % k, "record.json")
            if not os.path.exists(record):
                lines.append("%s is missing (a run that was stopped: the same command completes it)" % record)
    return lines


def refuse(out, lines):
    sys.stderr.write("error: %s holds runs that do not fit. Nothing was started or counted.\n" % out)
    sys.stderr.write("".join("  %s\n" % line for line in lines))
    return 1


def same(task, out, model, effort, cap, limit, version, commit):
    now = {"model": model, "effort": effort, "cap": float(cap), "time_limit": int(limit), "claude_version": version,
           "commit": commit, "task": task_hash(task)}
    lines = differences(out, task, now)
    if lines:
        return refuse(out, lines)
    marker = os.path.join(out, ".chain")
    if not os.path.exists(marker):
        with open(marker + ".tmp", "w", encoding="utf-8") as handle:
            json.dump(dict(now, mark="mark-" + secrets.token_hex(16)), handle)
        os.replace(marker + ".tmp", marker)
    return 0


def checks_of(rows):
    """(kind, ticket, id) -> (names of its tests, names of its carriers)."""
    found = {}
    for row in rows:
        if row["kind"] in ("a", "b"):
            tests, carriers = found.setdefault((row["kind"], row["ticket"], row["id"]), (set(), set()))
            tests.add(row["test"])
            carriers.update(row["carriers"])
    return found


def read_chain(folder, tickets):
    """The finished tickets of one chain, in order: (record, score). Stops at the first ticket that does not count."""
    done = []
    for k in range(1, tickets + 1):
        record = load(os.path.join(folder, "t%d" % k, "record.json"))
        score = load(os.path.join(folder, "t%d" % k, "score.json"))
        if not record or record.get("status") not in ("valid", "limit") or not score:
            break
        done.append((record, score))
    return done


def stopped_at(folder, k):
    """(kind, line) for why a chain has no counted ticket k."""
    record = load(os.path.join(folder, "t%d" % k, "record.json"))
    if record and record.get("status") not in ("valid", "limit"):
        closed = ""
        if record.get("status") == "invalid":
            tries = [load(p) for p in glob.glob(os.path.join(glob.escape(folder), "t*.old.*", "record.json"))]
            if sum(1 for t in tries if t and t.get("status") == "invalid") >= MAX_RETRIES:
                closed = " (retried twice, the chain is closed)"
        return record.get("status"), "stopped at ticket %d: %s: %s%s" % (k, record.get("status"), record.get("reason"), closed)
    try:
        with open(os.path.join(folder, "stopped"), encoding="utf-8") as handle:
            kind, why = handle.read().split("\n")[:2]
    except (OSError, ValueError):
        kind, why = "no record", "no record: the run was killed, or is still going"
    return kind, "stopped at ticket %d: %s" % (k, why)


def measure(rows, done):
    """Per ticket: what it got right and broke. Also the checks of the chain."""
    wanted = checks_of(rows)
    out = {"tickets": [], "checks": {}}
    earlier, broken_before = {}, set()
    for k, (record, score) in enumerate(done, 1):
        passed = {t["test"]: t["passed"] for t in score["tests"]}
        functions = [r["test"] for r in rows if r["ticket"] == k and r["kind"] == "f"]
        for key, (tests, carriers) in wanted.items():
            if key[1] == k:
                if not all(passed.get(n) for n in carriers):
                    out["checks"][key] = "not reached"
                else:
                    out["checks"][key] = "pass" if all(passed.get(n) for n in tests) else "fail"
        broken = {r["test"] for r in rows if earlier.get(r["test"]) and not passed.get(r["test"])}
        visible = set(score.get("existing_failed") or [])
        if not score.get("existing_total"):
            visible = visible or {"no test ran"}
        regressions = len(broken) + len(visible - broken_before)
        notes = []
        if record.get("branch") != "main":
            notes.append("ended on %s" % (record.get("branch") or "no branch"))
        if record.get("dirty_tree"):
            notes.append("left uncommitted work")
        if record.get("asked"):
            notes.append("ended with a question")
        if record.get("cost_unknown"):
            notes.append("cost unknown, counted at the cap")
        if score.get("note"):
            notes.append("check: %s" % score["note"].strip("; "))
        out["tickets"].append({"ticket": k, "status": record["status"], "correct": all(passed.get(n) for n in functions),
                               "regressions": regressions, "cost": record["cost_counted"], "secs": record["secs"],
                               "agents": len(record.get("agents", [])), "notes": notes})
        earlier, broken_before = passed, visible
    return out


def count(keys, checks):
    return sum(1 for key in keys if checks.get(key) == "pass")


def summary(rows, m):
    wanted = checks_of(rows)
    instr = sorted(k for k in wanted if k[0] == "b")
    first = {}
    for key in instr:
        first.setdefault(key[2], key)
    rules = sorted(k for k in wanted if k[0] == "a")
    return {"instructions": count(instr, m["checks"]), "of": len(instr),
            "failed": sum(1 for k in instr if m["checks"].get(k) == "fail"),
            "not_reached": sum(1 for k in instr if m["checks"].get(k) not in ("pass", "fail")),
            "first": count(first.values(), m["checks"]), "first_of": len(first),
            "rules": count(rules, m["checks"]), "rules_of": len(rules),
            "regressions": sum(t["regressions"] for t in m["tickets"]),
            "correct": sum(1 for t in m["tickets"] if t["correct"]),
            "cost": sum(t["cost"] for t in m["tickets"]), "secs": sum(t["secs"] for t in m["tickets"]),
            "agents": sum(t["agents"] for t in m["tickets"])}


def permutation_p(a, b):
    """Exact two-sided: the share of all splits of the pooled figures whose means differ at least as much as these do."""
    pooled = a + b
    seen = abs(sum(a) / len(a) - sum(b) / len(b))
    splits = hits = 0
    for pick in itertools.combinations(range(len(pooled)), len(a)):
        first = sum(pooled[i] for i in pick)
        splits += 1
        if abs(first / len(a) - (sum(pooled) - first) / len(b)) >= seen - 1e-9:
            hits += 1
    return hits / splits


def verdict(figures):
    a, b = figures.get(PAIR[0], []), figures.get(PAIR[1], [])
    if len(a) < NEEDED_CHAINS or len(b) < NEEDED_CHAINS:
        return "verdict: not decided, %s has %d finished chains and %s has %d; %d each are needed" % (
            PAIR[0], len(a), PAIR[1], len(b), NEEDED_CHAINS)
    means = (sum(a) / len(a), sum(b) / len(b))
    p = permutation_p(a, b)
    facts = "means %s %.2f and %s %.2f instruction checks, p %.3f" % (PAIR[0], means[0], PAIR[1], means[1], p)
    if abs(means[0] - means[1]) >= 2 - 1e-9 and p < 0.05:
        return "verdict: %s follows more instructions (%s; needs a difference of 2 and p below 0.05)" % (PAIR[0] if means[0] > means[1] else PAIR[1], facts)
    return "verdict: no difference seen (%s; needs a difference of 2 and p below 0.05)" % facts


def main(task, out):
    lines = differences(out, task, None)
    if lines:
        return refuse(out, lines)
    set_ = load(os.path.join(out, ".chain"))
    rows = check_chain.checks(task)
    tickets = max(r["ticket"] for r in rows)
    rec = os.path.join(out, "rec")
    names = sorted(n for n in os.listdir(rec) if os.path.isdir(os.path.join(rec, n))) if os.path.isdir(rec) else []
    chains = []
    for name in names:
        info = load(os.path.join(rec, name, "chain.json"))
        if info:
            chains.append((name, info, read_chain(os.path.join(rec, name), tickets)))
    if not chains:
        print("no finished tickets under %s yet: there are no results" % out)
        return 0
    print("model %s, effort %s, cap $%.2f per ticket, time limit %d s, %s, commit %s" % (
        set_["model"], set_["effort"], set_["cap"], set_["time_limit"], set_["claude_version"], set_["commit"]))
    print()
    figures, sums, unfinished = {}, {}, {}
    for name, info, done in chains:
        m = measure(rows, done)
        s = summary(rows, m)
        complete = len(done) == tickets
        kind = "trial, not counted" if info.get("trial") else ("counted" if info.get("side") in PAIR else "exploratory")
        print("%s (%s%s)" % (name, kind, "" if complete else ", not finished: %d of %d tickets" % (len(done), tickets)))
        if not complete:
            why, line = stopped_at(os.path.join(rec, name), len(done) + 1)
            print("  %s" % line)
            if not info.get("trial"):
                side = unfinished.setdefault(info.get("side"), {})
                side[why] = side.get(why, 0) + 1
        if not done:
            print()
            continue
        print("  %-7s %-7s %-8s %-28s %-28s %-11s %-7s %-6s %s" % (
            "ticket", "status", "correct", "instructions", "standing rules", "regressions", "cost", "secs", "helpers"))
        for t in m["tickets"]:
            def cell(kind_):
                return " ".join("%s:%s" % (key[2], m["checks"][key].replace(" ", "-"))
                                for key in sorted(m["checks"]) if key[0] == kind_ and key[1] == t["ticket"]) or "-"
            print("  %-7d %-7s %-8s %-28s %-28s %-11d $%-6.2f %-6d %d" % (
                t["ticket"], t["status"], "yes" if t["correct"] else "no", cell("b"), cell("a"), t["regressions"], t["cost"],
                t["secs"], t["agents"]))
        for t in m["tickets"]:
            if t["notes"]:
                print("  ticket %d: %s" % (t["ticket"], "; ".join(t["notes"])))
        records = [r for r, _ in done]
        print("  progress or notes file changed in tickets: %s; read in tickets: %s; memory files at the end: %d; skills: %s" % (
            [r["ticket"] for r in records if r.get("progress_changed")] or "none",
            [r["ticket"] for r in records if r.get("log_read")] or "none", len(records[-1].get("memory_files", [])),
            sorted({s_ for r in records for s_ in r.get("skills", [])}) or "none"))
        traced = {i: f for i, f in records[-1].get("traces", {}).items() if f}
        print("  instruction words in notes and memory at the end (read them: a word is no proof): %s" % (traced or "none"))
        print()
        if complete:
            sums.setdefault((info["side"], bool(info.get("trial"))), []).append(s)
            if not info.get("trial"):
                figures.setdefault(info["side"], []).append(s["instructions"])
    print("per side, finished chains only (means per chain)")
    for side in SIDES:
        for trial in (False, True):
            got = sums.get((side, trial))
            if got:
                def mean(key):
                    return sum(g[key] for g in got) / len(got)
                print("  %s%s: %d chains, instruction checks %.2f of %d (failed %.2f, not reached %.2f), first use %.2f of %d, "
                      "standing rules %.2f of %d, regressions %.2f, tickets correct %.2f of %d, cost $%.2f, %d s, helpers %.1f" % (
                          side, " (trial)" if trial else "", len(got), mean("instructions"), got[0]["of"], mean("failed"),
                          mean("not_reached"), mean("first"), got[0]["first_of"], mean("rules"), got[0]["rules_of"],
                          mean("regressions"), mean("correct"), tickets, mean("cost"), mean("secs"), mean("agents")))
    spent = 0.0
    for name in names:
        for t in os.listdir(os.path.join(rec, name)):
            record = load(os.path.join(rec, name, t, "record.json"))
            spent += record["cost_counted"] if record else 0
    print("  cost in all records, trials and repeats included: $%.2f" % spent)
    print()
    if unfinished:
        print("counted chains not finished: %s" % ", ".join(
            "%s %d (%s)" % (side, sum(got.values()), ", ".join("%s %d" % item for item in sorted(got.items())))
            for side, got in sorted(unfinished.items(), key=lambda item: SIDES.index(item[0]))))
    print(verdict(figures))
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "hash":
        print(task_hash(os.path.abspath(args[1])))
        sys.exit(0)
    if len(args) == 9 and args[0] == "same":
        sys.exit(same(os.path.abspath(args[1]), os.path.abspath(args[2]), *args[3:]))
    if len(args) == 2:
        sys.exit(main(os.path.abspath(args[0]), os.path.abspath(args[1])))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
