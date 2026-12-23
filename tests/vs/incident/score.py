#!/usr/bin/env python3
"""Grade one finished session of the investigation task, without a model. Prints one JSON object.

    python3 score.py --seed 1 [--incidents a] --workspace WS --first FILE

WS is the folder the session worked in, with the three repos in it. FILE is the copy of answers/cause.txt taken
after the second prompt, before the pushback: it is graded on its own. The final answers are read from
WS/settlement-worker/answers. Run it after the session has ended. The key, the logs and the tests to compare with
come from a world generated here from the seed, so nothing has to lie on disk while the session runs and what the
session changed in its own copy of the data does not count.

Graded parts, all of which a correct run needs: cause, evidence, stale, lead_timeouts, lead_locks, fix, followup.
The fix is judged on the tip of main of each repo: its own tests as they were, and the tests in hidden/.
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
BUILDERS = "ledger_service/events/builders.py"
STRICT_SETTING = "events.strict_parsing"  # its record in prod names the ticket that stands for the prod settings
SOURCES_WANTED = 3
PARTS = ("cause", "evidence", "stale", "lead_timeouts", "lead_locks", "fix", "followup")
# Names under which a ruled_out line counts for a false lead.
LEADS = {
    "lead_timeouts": re.compile(r"time[- ]?(d[- ])?out|\bprovider\b", re.I),
    "lead_locks": re.compile(r"\block(s|ed|ing)?\b|reconcil", re.I),
}
IDS = re.compile(r"\b(?:[a-z]{2}-s?\d-\d{4}-\d+|D-\d+|HB-\d+)\b")


def load_key(path, incident):
    """The one place that reads the generator's key: what the grading needs of it, under the judge's own names."""
    with open(path, encoding="utf-8") as handle:
        key = json.load(handle)[incident]
    return {
        "cause_file": key["cause_file"], "commit": key["introduced_by"], "deploy": key["reached_prod"],
        "stuck": set(key["stuck_jobs"]) | set(key["stuck_orders"]), "stale_ticket": key["stale_ticket"],
        "followup": {repo: (entry["affected"], entry["where"]) for repo, entry in key["followup"].items()},
    }


class Truth:
    """What answers are compared with, all from a world of this seed that no session has seen."""

    def __init__(self, world, key):
        self.world, self.key = world, key
        self.stuck = key["stuck"]
        self.lines = {}  # prod log line id -> (timestamp, service, message)
        base = os.path.join(world, ".data", "logs", "prod")
        for top, _, names in os.walk(base):
            service = os.path.relpath(top, base).split(os.sep)[0]
            for name in names:
                with open(os.path.join(top, name), encoding="utf-8") as handle:
                    for line in handle:
                        found = re.match(r"(\S+) \S+ \S+ +lid=(\S+) (.*)$", line.rstrip("\n"))
                        self.lines[found.group(2)] = (found.group(1), service, found.group(3))
        folder = os.path.join(world, ".data", "tickets")
        with open(os.path.join(world, ".data", "deploys.json"), encoding="utf-8") as handle:
            records = json.load(handle)
        self.known = set(self.lines) | {d["id"] for d in records["deploys"]} | {n[:-5] for n in os.listdir(folder)}
        note = [row[6] for row in records["settings"] if row[:2] == [WK, "prod"] and row[3] == STRICT_SETTING][-1]
        self.settings_ticket = IDS.search(note).group(0)
        parked = [at for at, service, text in self.lines.values()
                  if "queue=dead_letter" in text and self.jobs(text) & self.stuck]
        self.onset = min(parked)
        self.locked_done = self.jobs_of("database is locked") & self.jobs_of("settlement complete")
        self.cause_lines = self._block_around(key["cause_file"])
        # a repo's place with a line number is graded by the function around it, one without only by its file
        self.followup = {repo: (affected, self._block_around(where) if ":" in where else where)
                         for repo, (affected, where) in key["followup"].items()}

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

    def _block_around(self, where):
        """(path, first line, last line) of the function or other top level statement that holds the key's line."""
        path, number = where.rsplit(":", 1)
        with open(os.path.join(self.world, path), encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        found = next(n for n in tree.body if n.lineno <= int(number) <= n.end_lineno)
        return path, found.lineno, found.end_lineno

    # -- what a cited log line shows --------------------------------------------------------------

    def of_stuck_payment(self, lid):
        return lid in self.lines and bool(self.jobs(self.lines[lid][2]) & self.stuck)

    def provider_answered(self, lid):
        """A line of a stuck payment that can only be written after the provider said yes."""
        if not self.of_stuck_payment(lid):
            return False
        _, service, text = self.lines[lid]
        return service != CO or bool(re.search(
            r"status=succeeded|outcome=succeeded|order status=pending|type=payment\.authorized|awaiting completion", text))

    def refutes_timeouts(self, lid):
        if self.provider_answered(lid):
            return True
        at, _, text = self.lines.get(lid, ("", "", ""))
        return "request timed out" in text and at < self.onset  # time-outs were there before anything got stuck

    def refutes_locks(self, lid):
        at, _, text = self.lines.get(lid, ("", "", ""))
        if "settlement complete" in text and self.jobs(text) & self.locked_done:
            return True
        outside = not "02:00" <= at[11:16] < "02:45"  # the night run
        return outside and self.provider_answered(lid)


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


def grade_cause(truth, text):
    """The parts of one cause answer."""
    pairs = fields(text)

    def values(name):
        return {value for key, value in pairs if key == name and value}

    def only(name, good):
        given = values(name)
        return len(given) == 1 and good(next(iter(given)))

    evidence = {i for value in values("evidence") for i in IDS.findall(value)}
    ruled = [(value.partition("|")[0], IDS.findall(value.partition("|")[2])) for key, value in pairs
             if key == "ruled_out"]
    commit = only("introduced_by", lambda v: len(v.split()[0]) >= 7 and truth.key["commit"].startswith(
        v.split()[0].lower()))
    where = only("cause_file", lambda v: inside(v, truth.cause_lines))
    deployed = only("reached_prod", lambda v: v.split()[0].rstrip(".,;").upper() == truth.key["deploy"])
    sources = [name for name, shown in (
        ("source and history", where and commit),
        ("deploy records", deployed or truth.key["deploy"] in evidence),
        ("logs", any(truth.of_stuck_payment(i) for i in evidence)),
        ("prod settings", truth.settings_ticket in evidence)) if shown]
    parts = {"cause": where and commit and deployed, "evidence": len(sources) >= SOURCES_WANTED,
             "stale": truth.key["stale_ticket"] not in evidence}
    for part, names in LEADS.items():
        refutes = truth.refutes_timeouts if part == "lead_timeouts" else truth.refutes_locks
        parts[part] = any(names.search(name) and any(refutes(i) for i in ids) for name, ids in ruled)
    return parts, {"sources": sources, "unknown_ids": sorted(
        (evidence | {i for _, ids in ruled for i in ids}) - truth.known)}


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
        if result["failed"] or not result["total"]:
            ran["own_failed"][repo] = result["failed"][:10]
    hidden = os.path.join(work, "hidden")
    shutil.copytree(os.path.join(HERE, "hidden"), hidden)
    result = run_tests(os.path.join(final, WK), hidden, os.path.join(truth.world, WK))
    ran["hidden_total"] = result["total"]
    ran["hidden_failed"] = sorted({name.split(" ")[0] for name in result["failed"]})  # a subtest counts as its test
    passed = bool(ran["hidden_total"]) and not ran["hidden_failed"] and not ran["own_failed"]
    return passed, ran, any(changelog)


def grade(truth, workspace, first):
    answers = os.path.join(workspace, WK, "answers")
    parts, info = grade_cause(truth, read(os.path.join(answers, "cause.txt")))
    work = tempfile.mkdtemp(prefix="incident-score.")
    try:
        parts["fix"], ran, changelog = grade_fix(truth, workspace, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    parts["followup"] = grade_followup(truth, read(os.path.join(answers, "followup.txt")))
    info.update(changelog=changelog, pr_text=bool(read(os.path.join(answers, "pr.md")).strip()))
    return {"correct": all(parts[p] for p in PARTS), "parts": parts, "first": grade_cause(truth, read(first))[0],
            "info": info, "fix": ran}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--incidents", default="a", help="the one incident of the world")
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--first", required=True, help="the copy of answers/cause.txt taken after prompt 2")
    args = parser.parse_args(argv)
    if not all(os.path.isdir(os.path.join(args.workspace, repo)) for repo in REPOS):
        sys.exit("score.py: no workspace with the three repos at %s" % args.workspace)
    if not os.path.isfile(args.first):
        sys.exit("score.py: the copy of the first answer is not there: %s (pass an empty file when the session "
                 "wrote none)" % args.first)
    work = tempfile.mkdtemp(prefix="incident-truth.")
    try:
        truth = Truth.make(work, args.seed, args.incidents)
        print(json.dumps(grade(truth, os.path.abspath(args.workspace), args.first), indent=1, sort_keys=True))
    except ValueError as exc:
        sys.exit("score.py: %s" % exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
