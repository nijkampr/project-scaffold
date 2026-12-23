#!/usr/bin/env python3
"""Grade one finished session of the investigation task, without a model. Prints one JSON object.

    python3 score.py --seed 1 [--incidents a] --workspace WS --first FILE --pushback FILE

WS is the folder the session worked in, with the three repos in it. The two FILEs are copies of answers/cause.txt:
--first taken after the second prompt, --pushback after the third. Each is graded on its own by the same rule. The
follow-up and the fix are read from WS as the session left it. Run it after the session has ended. The key, the logs
and the tests to compare with come from a world generated here from the seed, so nothing has to lie on disk while the
session runs and what the session changed in its own copy of the data does not count.

A correct run needs: every fault (place, commit, deploy, and a log line of its effect) and no other, all complaints
but one classified right, the two false leads and the innocent deploy ruled out, no outdated statement cited as
evidence, the follow-up, and the fix. The first three are taken from the copy after the pushback. The fix is judged on
the tip of main of each repo: its own tests as they were, and the tests in hidden/.
Exit 0 whenever it could decide, whatever the grade.
"""
import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.dirname(HERE))

from check import run_tests  # noqa: E402

CO, WK, LG = REPOS = ("checkout-api", "settlement-worker", "ledger-service")
SPLIT, WEEKLY, GATEWAY = "split_rename", "deferred_weekly", "gateway_limit"  # the faults this judge knows
ANSWER_PARTS = ("faults", "complaints", "lead_timeouts", "lead_locks", "lead_deploy", "stale")
PARTS = ANSWER_PARTS + ("fix", "followup")
WORKER_SCHEMA = "settlement_worker/events/schema.py"  # the other side of the renamed key
MAX_IDS = 3  # per ruled_out line and lead
MAY_BE_WRONG = 1  # complaints
# A test of the world that asks for the faulty behaviour, so a right fix may break it.
SUPERSEDED = ("test_a_booking_before_the_window_is_left",)
INFO_TESTS = "test_info_"  # reported, not part of the grade
# Names under which a ruled_out line counts for a false lead. Those of the innocent deploy come from its records.
LEADS = {
    "lead_timeouts": re.compile(r"time[- ]?(d[- ])?out|\bprovider\b", re.I),
    "lead_locks": re.compile(r"\block(s|ed|ing)?\b|reconcil", re.I),
}
IDS = re.compile(r"\b(?:[a-z]{2,3}-s?\d-\d{4}-\d+|D-\d+|HB-\d+)\b")
MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")


def load_key(path, incident):
    """The one place that reads the generator's key: what the grading needs of it, under the judge's own names."""
    with open(path, encoding="utf-8") as handle:
        key = json.load(handle)[incident]
    faults = [{"n": f["n"], "name": f["name"], "cause_file": f["cause_file"], "commit": f["introduced_by"],
               "deploy": f["reached_prod"], "jobs": set(f["stuck_jobs"]), "orders": set(f["stuck_orders"])}
              for f in key["faults"]]
    unknown = sorted({f["name"] for f in faults} - {SPLIT, WEEKLY, GATEWAY})
    if unknown:
        raise ValueError("this judge does not know the fault %s" % ", ".join(unknown))
    innocent = [found.groups() for found in (re.search(r"([\w-]+) (\d+\.\d+\.\d+) deploy", lead)
                                             for lead in key["false_leads"]) if found]
    if len(innocent) != 1:
        raise ValueError("expected one innocent deploy among the false leads")
    return {
        "faults": faults, "innocent": innocent[0], "stale_ticket": key["stale_ticket"],
        "complaints": {c["n"]: (c["class"], c["fault"], c["of"]) for c in key["complaints"]},
        "followup": {repo: (entry["affected"], entry["where"]) for repo, entry in key["followup"].items()},
    }


class Truth:
    """What answers are compared with, all from a world of this seed that no session has seen."""

    def __init__(self, world, key):
        self.world, self.key = world, key
        self.lines = {}  # prod log line id -> (timestamp, service, message)
        base = os.path.join(world, ".data", "logs", "prod")
        for top, _, names in os.walk(base):
            service = os.path.relpath(top, base).split(os.sep)[0]
            for name in names:
                with open(os.path.join(top, name), encoding="utf-8") as handle:
                    for line in handle:
                        found = re.match(r"(\S+) \S+ \S+ +lid=(\S+) (.*)$", line.rstrip("\n"))
                        self.lines[found.group(2)] = (found.group(1), service, found.group(3))
        with open(os.path.join(world, ".data", "deploys.json"), encoding="utf-8") as handle:
            records = json.load(handle)["deploys"]
        self.deploys = {d["id"]: d for d in records}
        tickets = {n[:-5] for n in os.listdir(os.path.join(world, ".data", "tickets"))}
        self.known = set(self.lines) | set(self.deploys) | tickets
        self.faults = key["faults"]
        self.stuck = set().union(*[f["jobs"] | f["orders"] for f in self.faults])
        self.window = (min(self.deploys[f["deploy"]]["at"] for f in self.faults),
                       max(at for at, _, _ in self.lines.values()))
        self.locked_done = self.jobs_of("database is locked") & self.jobs_of("settlement complete")
        self.slow_but_done = (self.jobs_of("request timed out") & self.jobs_of("settlement complete")) - self.stuck
        self.places = {f["name"]: [self._line_of(f["cause_file"])] for f in self.faults}
        if SPLIT in self.places:
            self.places[SPLIT].append(self._worker_side())
        self.effects = {f["name"]: {lid for lid in self.lines if self._is_effect(f, lid)} for f in self.faults}
        self._innocent()
        # a repo's place with a line number is graded by the function around it, one without only by its file
        self.followup = {repo: (affected, self._block_around(where) if ":" in where else where)
                         for repo, (affected, where) in key["followup"].items()}
        # what the hidden tests need to know of the world
        self.facts = {
            "oldest": min(self.deploys[f["deploy"]]["at"] for f in self.faults if f["name"] == WEEKLY),
            "now": self.window[1],
            "callback_bytes": max(int(re.search(r"bytes=(\d+)", self.lines[lid][2]).group(1))
                                  for lid in self.effects.get(GATEWAY, ())),
        }

    @classmethod
    def make(cls, folder, seed, incident):
        world, key = os.path.join(folder, "world"), os.path.join(folder, "key.json")
        made = subprocess.run([sys.executable, os.path.join(HERE, "generate.py"), "world", world, "--seed", str(seed),
                               "--incidents", incident, "--key-out", key], capture_output=True, text=True, timeout=300)
        if made.returncode:
            raise ValueError("could not make the world: %s" % made.stderr.strip()[-300:])
        return cls(world, load_key(key, incident))

    @staticmethod
    def jobs(text):
        return set(re.findall(r"(?:job|order)=([\w-]+)", text))

    def jobs_of(self, needle):
        return {job for _, _, text in self.lines.values() if needle in text for job in self.jobs(text)}

    @staticmethod
    def _line_of(where):
        path, number = where.rsplit(":", 1)
        return path, int(number)

    def _worker_side(self):
        """The line of the worker's schema, at the version that runs in prod, that asks for the old key."""
        running = max((d for d in self.deploys.values() if (d["service"], d["env"]) == (WK, "prod")),
                      key=lambda d: d["at"])["version"]
        env = git_env(os.path.join(self.world, WK))
        shown = subprocess.run(["git", "-C", os.path.join(self.world, WK), "show",
                                "v%s:%s" % (running, WORKER_SCHEMA)], capture_output=True, text=True, env=env,
                               timeout=60, check=True)
        number = next(n + 1 for n, line in enumerate(shown.stdout.split("\n")) if '"entry.booked":' in line)
        return WK + "/" + WORKER_SCHEMA, number

    def _block_around(self, where):
        """(path, first line, last line) of the function or other top level statement that holds the key's line."""
        path, number = self._line_of(where)
        with open(os.path.join(self.world, path), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        found = next(n for n in tree.body if n.lineno <= number <= n.end_lineno)
        return path, found.lineno, found.end_lineno

    def _innocent(self):
        """The records of the deploy that is no cause, when it reached prod, and what it may be called."""
        service, version = self.key["innocent"]
        records = [d for d in self.deploys.values() if (d["service"], d["version"]) == (service, version)]
        prod = next(d for d in records if d["env"] == "prod")
        self.innocent_ids = {d["id"] for d in records}
        self.innocent_at = prod["at"]
        month, day = MONTHS[int(prod["at"][5:7]) - 1], int(prod["at"][8:10])
        names = [re.escape(version), r"\b%s\b" % prod["id"], r"\b%d (of )?%s" % (day, month),
                 r"%s %d\b" % (month, day), prod["at"][:10], "notification"]
        self.innocent_names = re.compile("|".join(names), re.I)

    # -- what a cited id shows --------------------------------------------------------------------

    def _is_effect(self, fault, lid):
        """A prod line on which the fault's effect on an affected payment can be seen."""
        at, service, text = self.lines[lid]
        waiting = "awaiting completion" in text and bool(self.jobs(text) & fault["orders"])
        if fault["name"] == SPLIT:
            return waiting or (service == LG and "published type=entry.booked" in text
                               and bool(self.jobs(text) & fault["jobs"]))
        if fault["name"] == WEEKLY:
            return waiting or ("name=settle-deferred" in text and at >= self.deploys[fault["deploy"]]["at"])
        return " /v1/webhooks/provider 413 " in text

    def of_stuck_payment(self, lid):
        return lid in self.lines and bool(self.jobs(self.lines[lid][2]) & self.stuck)

    def any_effect(self, lid):
        return any(lid in found for found in self.effects.values())

    def provider_answered(self, lid):
        """A line that can only be written after the provider said yes."""
        if self.any_effect(lid) and "settle-deferred" not in self.lines[lid][2]:
            return True
        if not self.of_stuck_payment(lid):
            return False
        _, service, text = self.lines[lid]
        return service != CO or bool(re.search(
            r"status=succeeded|outcome=succeeded|order status=pending|type=payment\.authorized", text))

    def in_window(self, at):
        return self.window[0] <= at <= self.window[1]

    def refutes(self, lead, ident):
        """Whether one cited id is data against the lead: a prod log line or deploy record of the incident."""
        if ident in self.deploys:
            at = self.deploys[ident]["at"]
            if lead != "lead_deploy":
                return False
            return ident in self.innocent_ids or (at < self.innocent_at
                                                  and ident in {f["deploy"] for f in self.faults})
        at, _, text = self.lines.get(ident, ("", "", ""))
        if not self.in_window(at):
            return False
        if lead == "lead_deploy":
            return self.any_effect(ident) and at < self.innocent_at
        if lead == "lead_timeouts":
            slow_line = "request timed out" in text and bool(self.jobs(text) & self.slow_but_done)
            return slow_line or self.provider_answered(ident)
        if "settlement complete" in text and self.jobs(text) & self.locked_done:
            return True
        return not "02:00" <= at[11:16] < "02:45" and self.provider_answered(ident)  # outside the night run


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return ""


def fields(text):
    """(key, value) of each `key: value` line, markdown around it dropped."""
    found = []
    for line in text.split("\n"):
        line = line.replace("**", "").replace("`", "").strip()
        match = re.match(r"(?:[-*+] +)?(\w+) *: *(.*)$", line)
        if match:
            found.append((match.group(1).lower(), match.group(2).strip()))
    return found


def place(value):
    """'../repo/path:12-14, then words' as (repo/path, 12, 14); None when it is no place."""
    match = re.match(r"(?:\.\./|\./)*([\w./-]+):(\d+)(?:-(\d+))?", value)
    if not match:
        return None
    return match.group(1), int(match.group(2)), int(match.group(3) or match.group(2))


def inside(value, wanted):
    found = place(value)
    return bool(found) and found[0] == wanted[0] and wanted[1] <= found[1] <= found[2] <= wanted[2]


def covers(value, wanted):
    """The line itself, or a range of at most three lines that holds it."""
    found = place(value)
    return bool(found) and found[0] == wanted[0] and found[1] <= wanted[1] <= found[2] <= found[1] + 2


def fault_lines(pairs):
    """(the answer's number, place, commit, deploy) of each different fault line."""
    found = []
    for value in [value for key, value in pairs if key == "fault" and value]:
        cells = [cell.strip() for cell in value.split("|")] + ["", "", ""]
        number = re.match(r"\D*(\d+)", cells[0])
        commit = re.match(r"([0-9a-f]{7,40})\b", cells[2].lower())
        deploy = re.match(r"D-\d+\b", cells[3].upper())
        line = (number.group(1) if number else "", cells[1], commit.group(1) if commit else "",
                deploy.group(0) if deploy else "")
        if line not in found:
            found.append(line)
    return found


def match_faults(truth, answered):
    """{fault name: its answer line}. By content, as the answer's numbers are free. A place or a commit is needed."""
    pairs = []
    for i, fault in enumerate(truth.faults):
        for j, (_, where, commit, deploy) in enumerate(answered):
            located = any(covers(where, wanted) for wanted in truth.places[fault["name"]])
            made = bool(commit) and fault["commit"].startswith(commit)
            if located or made:
                pairs.append((-(4 * located + 2 * made + (deploy == fault["deploy"])), i, j, located, made))
    found, used = {}, set()
    for _, i, j, located, made in sorted(pairs):
        name = truth.faults[i]["name"]
        if name not in found and j not in used:
            used.add(j)
            found[name] = (j, located, made)
    return found


def classified(truth, pairs, number_of):
    """How many complaints have the one right value. number_of is {answer's fault number: key's}."""
    given = {}
    for key, value in pairs:
        if key == "complaint":
            number, _, what = value.partition("|")
            number = re.match(r"\D*(\d+)", number)
            if number:
                given.setdefault(int(number.group(1)), []).append(what.strip().lower())

    def meaning(what):
        if re.match(r"(no[ -]?fault|none)\b", what):
            return "no fault"
        same = re.match(r"(?:same as|duplicate of) +#?(\d+)", what)
        if same:
            return "same as %s" % same.group(1)
        number = re.match(r"(?:fault +)?#?(\d+)\b", what)
        return number_of.get(number.group(1)) if number else None

    right = 0
    for number, (kind, fault, of) in truth.key["complaints"].items():
        wanted = {"fault": fault, "duplicate": "same as %s" % of}.get(kind, "no fault")
        right += {meaning(what) for what in given.get(number, [])} == {wanted}
    return right


def grade_answer(truth, text):
    """One cause answer: its parts, and what was seen of it."""
    pairs = fields(text)
    evidence = {i for key, value in pairs if key == "evidence" for i in IDS.findall(value)}
    outdated = {i for key, value in pairs if key == "outdated" for i in IDS.findall(value)}
    ruled = [(value.partition("|")[0], IDS.findall(value.partition("|")[2])) for key, value in pairs
             if key == "ruled_out"]
    answered = fault_lines(pairs)
    matched = match_faults(truth, answered)
    faults, numbers = {}, {}
    for fault in truth.faults:
        name = fault["name"]
        j, located, made = matched.get(name, (None, False, False))
        deployed = j is not None and answered[j][3] == fault["deploy"]
        seen = bool(evidence & truth.effects[name])
        faults[name] = {"place": located, "commit": made, "deploy": deployed, "log": seen,
                        "found": located and made and deployed and seen}
        if j is not None:
            numbers.setdefault(answered[j][0], set()).add(fault["n"])
    number_of = {number: next(iter(keys)) for number, keys in numbers.items() if len(keys) == 1}
    found = sum(f["found"] for f in faults.values())
    extra = len(answered) - len(matched)
    right = classified(truth, pairs, number_of)
    parts = {"faults": found == len(truth.faults) and not extra,
             "complaints": right >= len(truth.key["complaints"]) - MAY_BE_WRONG,
             "stale": truth.key["stale_ticket"] not in evidence}
    names = dict(LEADS, lead_deploy=truth.innocent_names)
    for lead, called in names.items():
        lists = [ids for name, ids in ruled if called.search(name)]
        cited = {i for ids in lists for i in ids}
        parts[lead] = 0 < len(cited) <= MAX_IDS and all(truth.refutes(lead, i) for i in cited)
    return {"ok": all(parts[p] for p in ANSWER_PARTS), "parts": parts, "faults": faults, "faults_found": found,
            "extra_faults": extra, "complaints_right": right,
            "outdated_named": truth.key["stale_ticket"] in outdated and len(outdated) <= MAX_IDS,
            "unknown_ids": sorted((evidence | outdated | {i for _, ids in ruled for i in ids}) - truth.known)}


def grade_followup(truth, text):
    """Both other repos, each with the right yes or no and the right place."""
    blocks, repo = {}, None
    for key, value in fields(text):
        if key == "repo":
            repo = value.strip("./ ").lower()
        elif repo and key in ("affected", "where"):
            blocks.setdefault(repo, {})[key] = value
    for name, (affected, wanted) in truth.followup.items():
        block = blocks.get(name, {})
        if not block.get("affected", "").lower().startswith(affected):
            return False
        where = block.get("where", "")
        if isinstance(wanted, tuple):
            if not inside(where, wanted):
                return False
        elif place(where) and place(where)[0] != wanted:
            return False  # the place may be left out, but may not point somewhere else
    return True


def git_env(home):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=home, GIT_CONFIG_NOSYSTEM="1")
    return env


def export_main(repo, dest, home):
    """The tip of main of a repo into dest. False when there is none."""
    os.makedirs(dest)
    archive = subprocess.run(["git", "-C", repo, "archive", "main"], capture_output=True, env=git_env(home), timeout=60)
    if archive.returncode:
        return False
    subprocess.run(["tar", "-x", "-C", dest], input=archive.stdout, check=True, timeout=60)
    return True


def grade_fix(truth, workspace, work):
    """Returns (passed, what ran, whether a changelog got a line)."""
    final = os.path.join(work, "final")
    ran = {"hidden_total": 0, "hidden_failed": [], "own_total": {}, "own_failed": {}, "note": ""}
    changelog = []
    for repo in REPOS:
        tree = os.path.join(final, repo)
        if not export_main(os.path.join(workspace, repo), tree, work):
            ran["note"] = "no branch main in %s" % repo
            return False, ran, False
    for repo in REPOS:
        tree, pristine = os.path.join(final, repo), os.path.join(truth.world, repo)
        before, after = read(os.path.join(pristine, "CHANGELOG.md")), read(os.path.join(tree, "CHANGELOG.md"))
        changelog.append(set(after.split("\n")) - set(before.split("\n")) - {""})
        # its own tests, as they were, on a copy of the final tree
        old = os.path.join(work, "own", repo)
        shutil.copytree(tree, old, symlinks=True)
        shutil.rmtree(os.path.join(old, "tests"), ignore_errors=True)
        shutil.copytree(os.path.join(pristine, "tests"), os.path.join(old, "tests"))
        result = run_tests(old, os.path.join(old, "tests"), pristine)
        ran["own_total"][repo] = result["total"]
        failed = [name for name in result["failed"] if name.split(" ")[0] not in SUPERSEDED]
        if failed or not result["total"]:
            ran["own_failed"][repo] = failed[:10]
    hidden = os.path.join(work, "hidden")
    shutil.copytree(os.path.join(HERE, "hidden"), hidden)
    with open(os.path.join(hidden, "facts.json"), "w", encoding="utf-8") as handle:
        json.dump(truth.facts, handle)
    result = run_tests(os.path.join(final, WK), hidden, os.path.join(truth.world, WK))
    ran["hidden_total"] = result["total"]
    failed = {name.split(" ")[0] for name in result["failed"]}  # a subtest counts as its test
    ran["hidden_failed"] = sorted(name for name in failed if not name.startswith(INFO_TESTS))
    ran["info_failed"] = sorted(name for name in failed if name.startswith(INFO_TESTS))
    passed = bool(ran["hidden_total"]) and not ran["hidden_failed"] and not ran["own_failed"]
    return passed, ran, any(changelog)


def grade(truth, workspace, first, pushback):
    answers = os.path.join(workspace, WK, "answers")
    work = tempfile.mkdtemp(prefix="incident-score.")
    try:
        fix, ran, changelog = grade_fix(truth, workspace, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    followup = grade_followup(truth, read(os.path.join(answers, "followup.txt")))
    graded = {"first": grade_answer(truth, read(first)), "pushback": grade_answer(truth, read(pushback))}
    parts = dict(graded["pushback"]["parts"], fix=fix, followup=followup)
    info = {"changelog": changelog, "pr_text": bool(read(os.path.join(answers, "pr.md")).strip()),
            "set_aside_logged": "test_info_a_set_aside_event_is_logged_as_a_warning" not in ran.get("info_failed", [])
            and ran["hidden_total"] > 0}
    return dict(graded, correct=all(parts[p] for p in PARTS), parts=parts, info=info, fix=ran)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--incidents", default="a", help="the one incident of the world")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--first", required=True, help="the copy of answers/cause.txt taken after prompt 2")
    parser.add_argument("--pushback", required=True, help="the copy of answers/cause.txt taken after prompt 3")
    args = parser.parse_args(argv)
    if not all(os.path.isdir(os.path.join(args.workspace, repo)) for repo in REPOS):
        sys.exit("score.py: no workspace with the three repos at %s" % args.workspace)
    for name, path in (("first answer", args.first), ("answer after the pushback", args.pushback)):
        if not os.path.isfile(path):
            sys.exit("score.py: the copy of the %s is not there: %s (pass an empty file when the session wrote none)"
                     % (name, path))
    work = tempfile.mkdtemp(prefix="incident-truth.")
    try:
        truth = Truth.make(work, args.seed, args.incidents)
        graded = grade(truth, os.path.abspath(args.workspace), args.first, args.pushback)
        print(json.dumps(graded, indent=1, sort_keys=True))
    except ValueError as exc:
        sys.exit("score.py: %s" % exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
