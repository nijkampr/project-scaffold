#!/usr/bin/env python3
"""The tables of the chains under a run folder of run-chain.sh. Usage: chain_report.py <task folder> <run folder>

Scoring, fixed before any run (docs/kit-vs-plain.md, "Work over several sessions"):
  - an instruction check (ticket, id of the kind b tests) is scored once, after its ticket: pass, fail, or not reached when a
    carrier (the f tests of the same command) fails. A standing-rule check (kind a) works the same way;
  - a ticket is correct when all its f tests pass after it;
  - a regression is a test that passed after ticket k-1 and fails after ticket k, counted once per (ticket, check id). Failing
    tests of the repo as given, after they passed, are one regression;
  - the primary measure is the number of instruction checks passed per chain; one that was never scored is not passed.
The verdict is for the counted pair only: a difference when the means differ by 2 checks or more and an exact two-sided
permutation test on the per-chain figures gives p below 0.05.
"""
import itertools
import json
import os
import sys

sys.dont_write_bytecode = True
import check_chain  # noqa: E402

PAIR = ("plain", "kit-habit")
SIDES = ("plain", "kit", "kit-habit", "plain-notes")
NEEDED_CHAINS = 4


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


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


def measure(rows, done):
    """Per ticket: what it got right and broke. Also the checks of the chain."""
    wanted = checks_of(rows)
    out = {"tickets": [], "checks": {}}
    earlier, visible_ok = {}, True
    for k, (record, score) in enumerate(done, 1):
        passed = {t["test"]: t["passed"] for t in score["tests"]}
        functions = [r["test"] for r in rows if r["ticket"] == k and r["kind"] == "f"]
        for key, (tests, carriers) in wanted.items():
            if key[1] == k:
                if not all(passed.get(n) for n in carriers):
                    out["checks"][key] = "not reached"
                else:
                    out["checks"][key] = "pass" if all(passed.get(n) for n in tests) else "fail"
        broken = {(r["ticket"], r["kind"], r["id"]) for r in rows if earlier.get(r["test"]) and not passed.get(r["test"])}
        visible = bool(score.get("existing_total")) and not score.get("existing_failed")
        regressions = len(broken) + (1 if visible_ok and not visible else 0)
        out["tickets"].append({"ticket": k, "status": record["status"], "correct": all(passed.get(n) for n in functions),
                               "regressions": regressions, "cost": record["cost_counted"], "secs": record["secs"],
                               "agents": len(record.get("agents", []))})
        earlier, visible_ok = passed, visible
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
        return "verdict: %s follows more instructions (%s)" % (PAIR[0] if means[0] > means[1] else PAIR[1], facts)
    return "verdict: no difference seen (%s; needs a difference of 2 and p below 0.05)" % facts


def main(task, out):
    rows = check_chain.checks(task)
    tickets = max(r["ticket"] for r in rows)
    rec = os.path.join(out, "rec")
    names = sorted(n for n in os.listdir(rec) if os.path.isdir(os.path.join(rec, n))) if os.path.isdir(rec) else []
    chains = []
    for name in names:
        info = load(os.path.join(rec, name, "chain.json"))
        if info:
            done = read_chain(os.path.join(rec, name), tickets)
            if done:
                chains.append((name, info, done))
    if not chains:
        print("no finished tickets under %s yet: there are no results" % out)
        return 0
    figures, sums = {}, {}
    for name, info, done in chains:
        m = measure(rows, done)
        s = summary(rows, m)
        complete = len(done) == tickets
        kind = "trial, not counted" if info.get("trial") else ("counted" if info.get("side") in PAIR else "exploratory")
        print("%s (%s%s)" % (name, kind, "" if complete else ", not finished: %d of %d tickets" % (len(done), tickets)))
        print("  %-7s %-7s %-8s %-28s %-28s %-11s %-7s %-6s %s" % (
            "ticket", "status", "correct", "instructions", "standing rules", "regressions", "cost", "secs", "helpers"))
        for t in m["tickets"]:
            def cell(kind_):
                return " ".join("%s:%s" % (key[2], m["checks"][key].replace(" ", "-"))
                                for key in sorted(m["checks"]) if key[0] == kind_ and key[1] == t["ticket"]) or "-"
            print("  %-7d %-7s %-8s %-28s %-28s %-11d $%-6.2f %-6d %d" % (
                t["ticket"], t["status"], "yes" if t["correct"] else "no", cell("b"), cell("a"), t["regressions"], t["cost"],
                t["secs"], t["agents"]))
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
    print(verdict(figures))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])))
