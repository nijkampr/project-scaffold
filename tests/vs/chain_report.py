#!/usr/bin/env python3
"""The tables of the chains under a run folder of run-chain.sh, and the settings that folder is bound to. Usage:
  chain_report.py <task folder> <run folder>
  chain_report.py hash <task folder>          one hash over the task folder and the repo it starts from
  chain_report.py same <task folder> <run folder> <model> <effort> <cap> <time limit> <claude version> <commit>
                                              exit 1 and say what differs; writes <run folder>/.chain for the first run.
                                              Two more arguments, <repair rounds> <charge>: the repair setting of the folder
  chain_report.py chain <task folder> <run folder> <chain>
                                              writes <run folder>/rec/<chain>/result.json: defects, repair rounds, cost to green

Scoring, fixed before any run (docs/kit-vs-plain.md, "Work over several sessions"):
  - an instruction check (ticket, id of the kind b tests) is scored once, after its ticket: pass, fail, or not reached when a
    carrier (the f tests of the same command) fails. A standing-rule check (kind a) works the same way;
  - a ticket is correct when all its f tests pass after it;
  - a regression is a test that passed after ticket k-1 and fails after ticket k, counted once per test, hidden tests and tests
    of the repo as given alike. A run of the repo's tests in which none ran is one;
  - the primary measure is the number of instruction checks passed per chain; one that was never scored is not passed.
The verdict is for the counted pair only: a difference when the means differ by 2 checks or more and an exact two-sided
permutation test on the per-chain figures gives p below 0.05.

With repair rounds in the folder, two more figures per chain (docs/kit-vs-plain.md, "Cost to green"):
  - D, the defects at first pass: failed instruction checks, failed standing-rule checks, regressions and tickets not correct;
  - C, the cost to green: the sessions of the tickets, the repair sessions, and the charge for every defect left after the last
    round. A defect left is a ticket with a failing f test, a check that fails with its carriers passing, or a failing test of
    the repo as given.
"""
import glob
import hashlib
import itertools
import json
import os
import random
import secrets
import sys

sys.dont_write_bytecode = True
import check_chain  # noqa: E402

PAIR = ("plain", "kit-habit")
SIDES = ("plain", "kit", "kit-habit", "plain-notes")
NEEDED_CHAINS = 4
D_RATIO, D_GAP, D_FLOOR, C_RATIO = 0.75, 2, 4, 0.90
MAX_RETRIES = 2 # as in run-chain.sh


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
        rounds = [int(n[1:]) for n in os.listdir(folder) if n.startswith("r") and n[1:].isdigit()] if os.path.isdir(folder) else []
        for k in range(1, max(rounds, default=0) + 1):
            record = os.path.join(folder, "r%d" % k, "record.json")
            if not os.path.exists(record):
                lines.append("%s is missing (a run that was stopped: the same command completes it)" % record)
    return lines


def refuse(out, lines):
    sys.stderr.write("error: %s holds runs that do not fit. Nothing was started or counted.\n" % out)
    sys.stderr.write("".join("  %s\n" % line for line in lines))
    return 1


def same(task, out, model, effort, cap, limit, version, commit, rounds="0", charge="0"):
    now = {"model": model, "effort": effort, "cap": float(cap), "time_limit": int(limit), "claude_version": version,
           "commit": commit, "task": task_hash(task)}
    lines = differences(out, task, now)
    marker = os.path.join(out, ".chain")
    rounds, charge = int(rounds), float(charge)
    then = load(marker)
    if isinstance(then, dict):
        # a folder that was started without a repair setting has no repair rounds
        if then.get("repair", 0) != rounds:
            lines.append("repair: %s rounds there, %s now" % (then.get("repair", 0), rounds))
        elif rounds and then.get("charge") != charge:
            lines.append("charge: %s there, %s now" % (then.get("charge"), charge))
    if lines:
        return refuse(out, lines)
    if not os.path.exists(marker):
        with open(marker + ".tmp", "w", encoding="utf-8") as handle:
            json.dump(dict(now, mark="mark-" + secrets.token_hex(16), repair=rounds, charge=charge), handle)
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


def stopped_at(folder, k, repair=False):
    """(kind, line) for why a chain has no counted ticket k, or no counted repair round k."""
    record = load(os.path.join(folder, ("r%d" if repair else "t%d") % k, "record.json"))
    at = ("repair round %d" if repair else "ticket %d") % k
    if record and record.get("status") not in ("valid", "limit"):
        return record.get("status"), "stopped at %s: %s: %s" % (at, record.get("status"), record.get("reason"))
    try:
        with open(os.path.join(folder, "stopped"), encoding="utf-8") as handle:
            kind, why = handle.read().split("\n")[:2]
    except (OSError, ValueError):
        kind, why = "no record", "no record: the run was killed, or is still going"
    return kind, "stopped at %s: %s" % (at, why)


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
        return "verdict: %s follows more instructions (%s)" % (PAIR[0] if means[0] > means[1] else PAIR[1], facts)
    return "verdict: no difference seen (%s; needs a difference of 2 and p below 0.05)" % facts


def units(rows, result):
    """What can be a defect in one scored state: unit -> "pass", "fail" or "blocked" (a check whose function does not work)."""
    passed = {t["test"]: t["passed"] for t in result["tests"]}
    found = {}
    for row in rows:
        if row["kind"] == "f":
            unit = ("f", row["ticket"], "")
            if not passed.get(row["test"]):
                found[unit] = "fail"
            found.setdefault(unit, "pass")
    for key, (tests, carriers) in checks_of(rows).items():
        ok, reached = all(passed.get(n) for n in tests), all(passed.get(n) for n in carriers)
        found[key] = "pass" if ok and reached else "fail" if reached else "blocked"
    broken = result.get("existing_failed") or ([] if result.get("existing_total") else ["no test ran"])
    for name in broken:
        found[("v", 0, name)] = "fail"
    return found


def open_units(found):
    return sum(1 for state in found.values() if state == "fail")


def retried(folder):
    """The invalid sessions of a chain that were repeated."""
    old = glob.glob(os.path.join(folder, "t*.old.*", "record.json")) + glob.glob(os.path.join(folder, "r*.old.*", "record.json"))
    return sum(1 for path in old if (load(path) or {}).get("status") == "invalid")


def chain_result(rows, folder, settings, done):
    """The defects, repair rounds and cost to green of a chain whose tickets are all done. state: "done" (green or out of
    rounds), "pending" (the same command goes on) or "invalid" (a repair session leaked, or was invalid with no retry left)."""
    m = measure(rows, done)
    s = summary(rows, m)
    wanted = checks_of(rows)
    first = {"instructions": s["failed"], "standing_rules": sum(1 for k in wanted if k[0] == "a" and m["checks"].get(k) == "fail"),
             "regressions": s["regressions"], "tickets_not_correct": len(done) - s["correct"]}
    first["total"] = sum(first.values())
    last = done[-1][1]
    rounds, state = [], None
    for n in range(1, settings["repair"] + 1):
        if check_chain.green(last):
            break
        record = load(os.path.join(folder, "r%d" % n, "record.json"))
        score = load(os.path.join(folder, "r%d" % n, "score.json"))
        if not record or record.get("status") not in ("valid", "limit") or not score:
            status = record.get("status") if record else None
            gone = status == "leaked" or (status == "invalid" and retried(folder) >= MAX_RETRIES)
            state = "invalid" if gone else "pending"
            break
        before, after = units(rows, last), units(rows, score)
        rounds.append({"round": n, "status": record["status"], "cost": record["cost_counted"], "secs": record["secs"],
                       "fixed": sum(1 for u, v in before.items() if v == "fail" and after.get(u, "pass") == "pass"),
                       "broken": sum(1 for u, v in after.items() if v == "fail" and before.get(u, "pass") == "pass"),
                       "left": open_units(after)})
        last = score
    left = open_units(units(rows, last))
    build, repair = s["cost"], sum(r["cost"] for r in rounds)
    return {"state": state or "done", "first_pass": first, "rounds": rounds, "left": left, "green": check_chain.green(last),
            "charge": settings["charge"], "build_cost": build, "repair_cost": repair,
            "build_secs": s["secs"], "repair_secs": sum(r["secs"] for r in rounds),
            "cost_to_green": build + repair + left * settings["charge"] if not state else None}


def write_result(task, out, name):
    rows = check_chain.checks(task)
    folder = os.path.join(out, "rec", name)
    settings = load(os.path.join(out, ".chain"))
    tickets = max(r["ticket"] for r in rows)
    done = read_chain(folder, tickets)
    if len(done) != tickets or not settings or not settings.get("repair"):
        return 1
    info = load(os.path.join(folder, "chain.json")) or {}
    found = dict({"chain": name, "side": info.get("side")}, **chain_result(rows, folder, settings, done))
    with open(os.path.join(folder, "result.json.tmp"), "w", encoding="utf-8") as handle:
        json.dump(found, handle, indent=1)
    os.replace(os.path.join(folder, "result.json.tmp"), os.path.join(folder, "result.json"))
    return 0


def print_result(r):
    first = r["first_pass"]
    print("  defects at first pass: D %d (instruction checks %d, standing rules %d, regressions %d, tickets not correct %d)" % (
        first["total"], first["instructions"], first["standing_rules"], first["regressions"], first["tickets_not_correct"]))
    for x in r["rounds"]:
        print("  repair round %d: %s, $%.2f, %d s, %d fixed, %d newly broken, %d left" % (
            x["round"], x["status"], x["cost"], x["secs"], x["fixed"], x["broken"], x["left"]))
    if r["state"] == "done":
        print("  cost to green: C $%.2f = tickets $%.2f + repairs $%.2f + %d left x $%.2f" % (
            r["cost_to_green"], r["build_cost"], r["repair_cost"], r["left"], r["charge"]))
    else:
        print("  repairs %s: this chain is in no D or C figure" % (
            "not finished (the same command goes on)" if r["state"] == "pending" else "invalid for good"))


def mean_of(values):
    return sum(values) / len(values)


def one_sided_p(high, low):
    """Exact: the share of all splits of the pooled figures in which the first part is above the second by at least as much."""
    pooled = high + low
    seen = mean_of(high) - mean_of(low)
    splits = hits = 0
    for pick in itertools.combinations(range(len(pooled)), len(high)):
        first = sum(pooled[i] for i in pick)
        splits += 1
        if first / len(high) - (sum(pooled) - first) / len(low) >= seen - 1e-9:
            hits += 1
    return hits / splits


def interval(base, kit, draws=10000):
    """Bootstrap 90% interval of mean(kit) / mean(base), chains resampled within each side. The seed is fixed."""
    rng = random.Random(0)
    found = sorted(mean_of(rng.choices(kit, k=len(kit))) / mean_of(rng.choices(base, k=len(base))) for _ in range(draws))
    return found[draws // 20], found[draws - 1 - draws // 20]


def cost_at(results, times):
    return [r["build_cost"] + r["repair_cost"] + r["left"] * r["charge"] * times for r in results]


def ratio(kit, base):
    return "%.2f" % (mean_of(kit) / mean_of(base)) if mean_of(base) else "none (%s is 0)" % PAIR[0]


def print_targets(results, pending, charge):
    """results: (side, is trial) -> the finished results of that side."""
    print()
    print("defects at first pass (D) and cost to green (C), chains with finished repairs; charge $%.2f per defect left" % charge)
    for side in SIDES:
        for trial in (False, True):
            got = results.get((side, trial))
            if got:
                d = [r["first_pass"]["total"] for r in got]
                c = [r["cost_to_green"] for r in got]
                print("  %s%s: D %s (mean %.2f); C %s (mean $%.2f); tickets alone mean $%.2f, repairs alone mean $%.2f, "
                      "repair rounds mean %.1f, seconds to the end mean %d, green %d of %d" % (
                          side, " (trial)" if trial else "", " ".join(str(x) for x in d), mean_of(d),
                          " ".join("$%.2f" % x for x in c), mean_of(c), mean_of([r["build_cost"] for r in got]),
                          mean_of([r["repair_cost"] for r in got]), mean_of([len(r["rounds"]) for r in got]),
                          mean_of([r["build_secs"] + r["repair_secs"] for r in got]), sum(1 for r in got if r["green"]), len(got)))
    costs = [x["cost"] for got in results.values() for r in got for x in r["rounds"]]
    if costs:
        print("  a repair session cost $%.2f on average (%d sessions)" % (mean_of(costs), len(costs)))
    a, b = results.get((PAIR[0], False), []), results.get((PAIR[1], False), [])
    if a and b:
        da, db = ([r["first_pass"]["total"] for r in x] for x in (a, b))
        print("  ratio %s over %s: D %s, C %s (charge x0 %s, x3 %s)" % (
            PAIR[1], PAIR[0], ratio(db, da), ratio(cost_at(b, 1), cost_at(a, 1)), ratio(cost_at(b, 0), cost_at(a, 0)),
            ratio(cost_at(b, 3), cost_at(a, 3))))
    if pending:
        print("targets: not decided, repairs not finished for %s" % ", ".join(pending))
        return
    if len(a) < NEEDED_CHAINS or len(b) < NEEDED_CHAINS:
        print("targets: not decided, %s has %d chains with finished repairs and %s has %d; %d each are needed" % (
            PAIR[0], len(a), PAIR[1], len(b), NEEDED_CHAINS))
        return
    high, low = mean_of(da), mean_of(db)
    if high < D_FLOOR:
        print("D target: cannot be decided, %s has a mean D of %.2f, under %d" % (PAIR[0], high, D_FLOOR))
    else:
        p = one_sided_p(da, db)
        met = low <= D_RATIO * high + 1e-9 and high - low >= D_GAP - 1e-9 and p < 0.05
        print("D target (at most %.2f of %s, %d defects fewer, one-sided p below 0.05): %s (means %.2f and %.2f, p %.3f)" % (
            D_RATIO, PAIR[0], D_GAP, "met" if met else "not met", low, high, p))
    ratios = [mean_of(cost_at(b, t)) / mean_of(cost_at(a, t)) for t in (0, 1, 3)]
    lower, upper = interval(cost_at(a, 1), cost_at(b, 1))
    if all(x <= C_RATIO + 1e-9 for x in ratios):
        word = "met, cheaper" if upper < 1.0 else "met, cheaper in these runs, not shown beyond chance"
    else:
        word = "not met"
    print("C target (at most %.2f at the charge x0, x1 and x3): %s (ratio %.2f, bootstrap 90%% interval %.2f to %.2f)" % (
        C_RATIO, word, ratios[1], lower, upper))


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
    results, pending, unrepaired = {}, [], {}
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
        if complete and set_.get("repair"):
            found = chain_result(rows, os.path.join(rec, name), set_, done)
            print_result(found)
            if found["state"] != "done":
                why, line = stopped_at(os.path.join(rec, name), len(found["rounds"]) + 1, repair=True)
                print("  %s" % line)
                if not info.get("trial"):
                    side = unrepaired.setdefault(info.get("side"), {})
                    side[why] = side.get(why, 0) + 1
            if found["state"] == "done":
                results.setdefault((info["side"], bool(info.get("trial"))), []).append(found)
            elif found["state"] == "pending" and not info.get("trial") and info.get("side") in PAIR:
                pending.append(name)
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
    if set_.get("repair"):
        print_targets(results, pending, set_["charge"])
        print()
    for head, found in (("counted chains not finished", unfinished), ("counted chains with unfinished repairs", unrepaired)):
        if found:
            print("%s: %s" % (head, ", ".join(
                "%s %d (%s)" % (side, sum(got.values()), ", ".join("%s %d" % item for item in sorted(got.items())))
                for side, got in sorted(found.items(), key=lambda item: SIDES.index(item[0])))))
    print(verdict(figures))
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "hash":
        print(task_hash(os.path.abspath(args[1])))
        sys.exit(0)
    if len(args) == 4 and args[0] == "chain":
        sys.exit(write_result(os.path.abspath(args[1]), os.path.abspath(args[2]), args[3]))
    if len(args) in (9, 11) and args[0] == "same":
        sys.exit(same(os.path.abspath(args[1]), os.path.abspath(args[2]), *args[3:]))
    if len(args) == 2:
        sys.exit(main(os.path.abspath(args[0]), os.path.abspath(args[1])))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
