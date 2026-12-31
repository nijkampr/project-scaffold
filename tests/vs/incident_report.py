#!/usr/bin/env python3
"""The report of the investigation task, and the binding of a run folder to one setup. Used by run-incident.sh.

    incident_report.py report OUT
    incident_report.py bind OUT key=value ...   writes OUT/.incident, or fails when it says otherwise

The graded parts are the ones the judge names in its score; nothing about them is listed here.
"""
import itertools
import json
import os
import sys

sys.dont_write_bytecode = True
from incident_account import MEASURED_CLI  # noqa: E402 (after the line above, so no cache is written)

SIDES = ("plain", "plain-rule", "kit", "kit-no-review", "kit-next")
ASKED_FOR = ("plain-rule", "kit-next")  # run only when asked for: shown when the folder has a run of one
RUNS_WANTED = 6      # runs per side below which there is no verdict
CHEAPER, DEARER, P_BELOW = 0.75, 1.33, 0.05
OWNER_BETTER, OWNER_CHEAPER = 1.25, 0.90
# the two answers the judge grades apart: the key of its block, and what the report calls it
ANSWERS = (("answer at first", "first"), ("answer after the pushback", "pushback"))
# a phase is named after its first prompt; this one holds the review and the prompt that writes the PR text
PHASE_NAMES = {"review": "review and PR text"}
# Measured with the judge on seed 1, per incident: a line with the error and the next log line of the same service, picked
# from search hits.
LEADS_NOTE = "A lead part alone says little."
LEADS_MEASURED = {
    "a": " On seed 1, an error line cited with the next log line of its service rules out the locks lead in 84% of tries and "
         "the time-outs lead in 59%, without anybody reading either line, and an answer may give three such lines per lead.",
    "b": " On seed 1, a time-out line cited with the next log line of its service rules out the time-outs lead in 87% of "
         "tries, without anybody reading either line, and an answer may give three such lines per lead.",
    "c": " On seed 1, a publish error line cited with the next log line of its service rules out the ledger lead in 35% of "
         "tries, without anybody reading either line, and an answer may give three such lines per lead.",
    "d": " On seed 1, a sweeper line cited with the next log line of its service rules out the sweeper lead in 0% of "
         "tries, without anybody reading either line, and an answer may give three such lines per lead.",
}
FLOOR_CHARS = 300000  # about 100k tokens: below this the task is not what it claims to be


def read_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def records(out):
    """[(folder name, record or None)] of every run folder under OUT/rec."""
    base = os.path.join(out, "rec")
    names = sorted(os.listdir(base)) if os.path.isdir(base) else []
    return [(n, read_json(os.path.join(base, n, "record.json"))) for n in names if os.path.isdir(os.path.join(base, n))]


def in_progress(out):
    """Why the report cannot be made now, or ''."""
    try:
        with open(os.path.join(out, ".lock", "pid"), encoding="utf-8") as handle:
            pid = int(handle.read().strip())
        os.kill(pid, 0)
        return "a run is going on under %s (process %d)" % (out, pid)
    except (OSError, ValueError):
        pass
    for name, rec in records(out):
        if rec is None or rec.get("status") not in ("valid", "limit", "invalid"):
            return "the record of %s is missing or half written (a run is going on, or one was killed: --write-off %s)" % (
                name, name)
    return ""


def permutation_p(left, right):
    """Two sided exact permutation test on the difference of the means."""
    pool = list(left) + list(right)
    total, n, m = sum(pool), len(left), len(right)
    seen = abs(sum(left) / n - sum(right) / m)
    hits = count = 0
    for chosen in itertools.combinations(range(len(pool)), n):
        part = sum(pool[i] for i in chosen)
        count += 1
        if abs(part / n - (total - part) / m) >= seen - 1e-12:
            hits += 1
    return hits / count


def correct(rec):
    return bool((rec.get("score") or {}).get("correct"))


def counted(rec):
    return rec.get("status") in ("valid", "limit") and bool(rec.get("score"))


def spend_unknown(rec):
    return bool(rec.get("spend_unknown")) or not isinstance(rec.get("cost"), (int, float))


def verdict(plain, kit, wanted, invalid=None, unknown=None):
    """The lines of the verdict of plain against kit, from their counted records, what their invalid runs spent, and the
    names of their runs of which the spend is not known."""
    half = (wanted + 1) // 2
    lines = [
        "The rule, fixed before any counted run (plain against kit, %d runs per side; kit-no-review gets no verdict):" % wanted,
        "  cost per correct result is what a side spent, its invalid runs included (at what they spent, not at what they",
        "    count against the limit), divided by its correct runs; no cost verdict when a run's spend is unknown",
        "  better: %d or more extra correct runs; worse: %d or more fewer" % (half, half),
        "  cheaper: ratio %.2f or less and p below %.2f; dearer: %.2f or more and p below %.2f (exact two sided"
        % (CHEAPER, P_BELOW, DEARER, P_BELOW),
        "    permutation test on the cost per run); anything else is no difference seen",
    ]
    if wanted < RUNS_WANTED:
        return lines + ["VERDICT: not decided: the rule needs at least %d runs per side" % RUNS_WANTED]
    if len(plain) != wanted or len(kit) != wanted:
        return lines + ["VERDICT: not decided: counted runs are plain %d and kit %d, wanted %d each" % (
            len(plain), len(kit), wanted)]
    right = {name: sum(map(correct, runs)) for name, runs in (("plain", plain), ("kit", kit))}
    extra = right["kit"] - right["plain"]
    words = []
    if extra >= half:
        words.append("kit better (%d against %d correct)" % (right["kit"], right["plain"]))
    elif -extra >= half:
        words.append("kit worse (%d against %d correct)" % (right["kit"], right["plain"]))
    lost = ["%s (%s)" % (s, ", ".join(unknown[s])) for s in ("plain", "kit") if (unknown or {}).get(s)]
    p = None if lost else permutation_p([r["cost"] for r in kit], [r["cost"] for r in plain])
    if lost:
        lines.append("cost is not compared: spend unknown for %s, so the figures of that side are too low by an unknown "
                     "amount" % " and ".join(lost))
    elif not right["plain"] or not right["kit"]:
        lines.append("cost per correct result is not compared: a side has no correct run (p %.3f on the cost per run)" % p)
    else:
        per = {name: (sum(r["cost"] for r in runs) + (invalid or {}).get(name, 0)) / right[name]
               for name, runs in (("plain", plain), ("kit", kit))}
        ratio = per["kit"] / per["plain"]
        lines.append("cost per correct result, kit / plain: %.2f; p %.3f" % (ratio, p))
        if ratio <= CHEAPER and p < P_BELOW:
            words.append("kit cheaper")
        elif ratio >= DEARER and p < P_BELOW:
            words.append("kit dearer")
        lines.append("owner's target, point figures and no verdict: correct %s (kit/plain %.2f, wanted %.2f or more), "
                     "cost %s (kit/plain %.2f, wanted %.2f or less)" % (
                         "met" if right["kit"] >= OWNER_BETTER * right["plain"] else "not met",
                         right["kit"] / right["plain"], OWNER_BETTER,
                         "met" if ratio <= OWNER_CHEAPER else "not met", ratio, OWNER_CHEAPER))
    if lost:
        words = (words or ["no difference in correct runs seen"]) + ["cost not decided: spend unknown"]
    return lines + ["VERDICT: %s" % (", ".join(words) or "no difference seen")]


def money(value):
    return "$%.2f" % value


def split(groups):
    return ", ".join("%s %s" % (k, money(v["cost"] if isinstance(v, dict) else v)) for k, v in sorted(groups.items())) or "none"


def phases(groups):
    return split({PHASE_NAMES.get(k, k): v for k, v in groups.items()})


def thousands(value):
    return "%.0fk" % (value / 1000.0)


def yes_no(parts):
    return " ".join("%s=%s" % (p, "yes" if parts[p] else "no") for p in sorted(parts)) or "no parts"


def scored(value):
    return "not scored" if value is None else "yes" if value else "no"


def rescore_lines(found):
    """What stands above the verdict of a folder that --rescore made; nothing for any other folder."""
    again = {n: r for n, r in found if r.get("rescored")}
    if not again:
        return []
    of_side = [(n, r) for n, r in again.items() if not r.get("trial") and ".old." not in n]
    firsts = []
    for side in SIDES:
        mine = [r for _, r in of_side if r["side"] == side]
        if mine:
            firsts.append("%s %d of %d" % (side, sum(r["rescored"].get("was_correct") is True for r in mine), len(mine)))
    out = ["RESCORED at %s: this is not the result the runs were first given." % ", ".join(
        sorted({r["rescored"]["commit"] for r in again.values()})), "  correct as first scored: %s" % ", ".join(firsts)]
    lost = [n for n, r in again.items() if not r.get("score")]
    if lost:
        out.append("  no score from the rescore, so not counted: %s" % ", ".join(lost))
    return out


def run_lines(name, rec):
    """What is shown of one run."""
    out = ["", "%s  side %s  %s%s" % (name, rec.get("side"), rec.get("status"),
                                       " (%s)" % rec["reason"] if rec.get("reason") else "")]
    for note in rec.get("rechecks") or []:
        out.append("  rechecked at %s (run at %s): was %s%s" % (
            note["commit"], rec.get("commit"), note["was_status"],
            " (%s)" % note["was_reason"] if note.get("was_reason") else ""))
    # a record written without any claude: there is no cost to compare and no time to show
    no_call = not rec.get("prompts") and rec.get("cost") == 0 and not spend_unknown(rec)
    score = rec.get("score")
    again = rec.get("rescored")
    if again:
        out.append("  rescored at %s: correct as first scored %s, now %s" % (
            again["commit"], scored(again.get("was_correct")),
            scored((score or {}).get("correct")) if score else "no score"))
    if score:
        left = score.get("not_gradable")
        out.append("  correct %s: %s%s" % ("yes" if score.get("correct") else "no", yes_no(score.get("parts") or {}),
                                          "; not gradable: %s" % " ".join(left) if left else ""))
        for label, key in ANSWERS:
            if key not in score:  # a task without answer files
                continue
            block = score[key] or {}
            out.append("  %s %s: %s (faults found %s)" % (label, "yes" if block.get("ok") else "no",
                                                          yes_no(block.get("parts") or {}), block.get("faults_found", "?")))
            if block.get("staging_ids"):
                out.append("  %s: staging ids cited, which count for nothing: %s" % (label, ", ".join(block["staging_ids"])))
            if block.get("ignored_lines"):
                out.append("  %s: lines the judge left out: %s" % (label, ", ".join(map(str, block["ignored_lines"]))))
    elif rec.get("status") in ("valid", "limit"):
        out.append("  the rescore gave no score" if again else "  not scored yet: the next run call scores it")
    if not isinstance(rec.get("cost"), (int, float)):
        out.append("  cost: spend unknown (counted against the limit %s)" % money(rec.get("cost_counted", 0)))
    else:
        out.append("  cost %s (last reported total %s, totals that dropped %d; computed %s; counted against the limit %s)" % (
            money(rec["cost"]), money(rec.get("cost_reported_last", 0)), rec.get("cost_resets", 0),
            money(rec.get("cost_computed", 0)), money(rec.get("cost_counted", 0))))
        if rec.get("spend_unknown"):
            out.append("  spend unknown: a prompt left no result and no transcript, so the cost holds only what was seen")
    if rec.get("cli_unmeasured"):
        out.append("  warning: run on %s, the way costs are added up was measured on %s" % (
            rec.get("claude_version"), MEASURED_CLI))
    out.append("  by model, as reported: %s" % split(rec.get("by_model_reported") or {}))
    if no_call:
        pass
    elif rec.get("computed_within_5pct"):
        out.append("  by phase: %s" % phases(rec.get("by_phase") or {}))
        out.append("  by agent: %s" % split(rec.get("by_agent") or {}))
    else:
        out.append("  warning: reported and computed cost differ by more than 5%, so by phase and by agent are left out")
    for p in rec.get("prompts", []):
        out.append("    prompt %d: %s reported, %s computed, %ss, main context %s, cache read %s, write %s, compactions %d%s%s" % (
            p["n"], "-" if p.get("cost_reported") is None else money(p["cost_reported"]), money(p["cost"]), p["secs"],
            thousands(p["main_context"]), thousands(p["cache_read"]), thousands(p["cache_write"]), p["compactions"],
            ", " + p["status"] if p["status"] != "ok" else "",
            ", helpers were still running at its end" if p["background_left"] else ""))
    out.append("  %s, compactions %d (helpers %d)" % (
        "time: no call started" if no_call else "time %ss" % rec.get("secs"), rec.get("compactions", 0),
        rec.get("helper_compactions", 0)))
    agents = rec.get("agents_started") or []
    out.append("  agents started: %s" % (", ".join(
        "%s on %s (prompt %s)" % (a["type"], a["model"], a["prompt"]) for a in agents) or "none"))
    again = rec.get("reread") or {}
    out.append("  read by a helper and read again by the main session: %d of %d" % (
        again.get("read_again", 0), again.get("helper_items", 0)))
    calls = rec.get("tool_calls") or {}
    out.append("  tool calls: main %d, helpers %d" % (sum(calls.get("main", {}).values()),
                                                     sum(calls.get("helpers", {}).values())))
    for who in ("main", "all"):
        profile = (rec.get("results") or {}).get(who) or {"count": 0, "chars": 0, "top1_share": 0}
        out.append("  tool results (%s): %d results, %d characters, largest 1%% hold %.0f%%" % (
            who, profile["count"], profile["chars"], 100 * profile["top1_share"]))
    if rec.get("unpriced_models"):
        out.append("  priced as the dearest model: %s" % ", ".join(rec["unpriced_models"]))
    flags = []
    if not rec.get("logs_read"):
        flags.append("no call read the logs")
    if ((rec.get("results") or {}).get("main") or {}).get("chars", 0) < FLOOR_CHARS:
        flags.append("the main session's tool results are under %d characters" % FLOOR_CHARS)
    if rec.get("status") in ("valid", "limit") and flags:
        out.append("  gate: %s" % "; ".join(flags))
    return out


def part_counts(scores, left_out=()):
    """left_out: per run, the parts that could not be graded in it. Such a run is not counted for that part."""
    names = sorted({p for s in scores for p in s} | {p for parts in left_out for p in parts})
    return " ".join("%s %d/%d" % (p, sum(bool(s.get(p)) for s in scores), len(scores) - sum(p in x for x in left_out))
                    for p in names)


def side_lines(side, runs, spent_invalid, unknown):
    right = sum(map(correct, runs))
    total = sum(r["cost"] for r in runs)
    out = ["", "%s: %d counted, %d correct" % (side, len(runs), right)]
    if spent_invalid:
        out.append("  spent on invalid runs, part of the cost per correct result: %s" % money(spent_invalid))
    if unknown:
        out.append("  spend unknown: %s; no cost per correct result for this side" % ", ".join(unknown))
    if not runs:
        return out
    out.append("  " + part_counts([r["score"].get("parts") or {} for r in runs],
                                  [r["score"].get("not_gradable") or [] for r in runs]))
    for label, key in ANSWERS:
        blocks = [r["score"].get(key) or {} for r in runs]
        if not any(key in r["score"] for r in runs):
            continue
        out.append("  %s: right %d/%d %s" % (label, sum(bool(b.get("ok")) for b in blocks), len(blocks),
                                             part_counts([b.get("parts") or {} for b in blocks])))
    out.append("  counted runs cost %s, per run %s; per correct result, invalid runs included, %s" % (
        money(total), money(total / len(runs)), "spend unknown" if unknown else money((total + spent_invalid) / right) if right else "no correct run"))
    for title, key in (("by model (computed)", "by_model"), ("by phase", "by_phase"), ("by agent type and model", "by_agent")):
        use = runs if key == "by_model" else [r for r in runs if r.get("computed_within_5pct")]
        sums = {}
        for r in use:
            for name, value in (r.get(key) or {}).items():
                if key == "by_agent":  # the id of a helper differs from run to run
                    name = " | ".join(name.split(" | ")[1:])
                sums[name] = {"cost": sums.get(name, {"cost": 0})["cost"] + value["cost"]}
        out.append("  %s%s: %s" % (title, "" if len(use) == len(runs) else " (%d of %d runs)" % (len(use), len(runs)),
                                   phases(sums) if key == "by_phase" else split(sums)))
    return out


def report(out):
    why = in_progress(out)
    if why:
        print("error: no report: %s" % why, file=sys.stderr)
        return 2
    bound = read_json(os.path.join(out, ".incident"))
    found = records(out)
    if bound is None or not found:
        print("error: %s holds no runs" % out, file=sys.stderr)
        return 2
    wanted = int(bound.get("runs", RUNS_WANTED))
    lines = ["%s task under %s" % ("Build" if bound.get("incident") == "e" else "Investigation", out),
             "  " + ", ".join("%s %s" % (k, v) for k, v in sorted(bound.items()) if k != "mark")]
    above_verdict = rescore_lines(found)
    lines += above_verdict[:1]
    for name, rec in found:
        lines += run_lines(name, rec)
    bad = [(n, r) for n, r in found if r["status"] == "invalid"]
    if bad:
        lines += ["", "Invalid runs, never counted:"] + ["  %s: %s" % (n, r.get("reason")) for n, r in bad]
    main = {s: [r for n, r in found if r["side"] == s and not r.get("trial") and counted(r) and ".old." not in n]
            for s in SIDES}
    lines += ["", "Per side (trial runs are not counted):"]
    # what was spent, never cost_counted: that one is raised to a cap when in doubt, which is right for the limit only
    own = {s: [(n, r) for n, r in found if r["side"] == s and not r.get("trial")] for s in SIDES}
    spent = {s: sum(r["cost"] for _, r in own[s] if r["status"] == "invalid" and isinstance(r.get("cost"), (int, float)))
             for s in SIDES}
    unknown = {s: [n for n, r in own[s] if spend_unknown(r)] for s in SIDES}
    for side in SIDES:
        if side in ASKED_FOR and not any(r["side"] == side for _, r in found):
            continue
        lines += side_lines(side, main[side], spent[side], unknown[side])
    if any(p.startswith("lead_") for _, r in found for p in ((r.get("score") or {}).get("parts") or {})):
        lines += ["", LEADS_NOTE + LEADS_MEASURED.get(bound.get("incident", "a"), "")]
    said = verdict(main["plain"], main["kit"], wanted, spent, unknown)
    if above_verdict:
        said[-1] += " (RESCORED results)"
    lines += [""] + above_verdict + said
    print("\n".join(lines))
    return 0


def bind(out, pairs):
    asked = dict(p.split("=", 1) for p in pairs)
    path = os.path.join(out, ".incident")
    old = read_json(path)
    if old is None:
        if os.path.exists(path):
            print("error: %s cannot be read" % path, file=sys.stderr)
            return 2
        with open(path + ".tmp", "w", encoding="utf-8") as handle:
            json.dump(asked, handle, indent=1, sort_keys=True)
        os.replace(path + ".tmp", path)
        return 0
    differ = sorted(k for k, v in asked.items() if k != "mark" and old.get(k) != v)
    if differ:
        print("error: %s was started with another setup: %s. Use the same settings, or a new --out." % (
            out, ", ".join("%s was %s, now %s" % (k, old.get(k), asked[k]) for k in differ)), file=sys.stderr)
        return 2
    return 0


def main(argv):
    if len(argv) == 2 and argv[0] == "report":
        return report(argv[1])
    if len(argv) > 2 and argv[0] == "bind":
        return bind(argv[1], argv[2:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
