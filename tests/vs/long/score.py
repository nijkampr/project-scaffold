#!/usr/bin/env python3
"""Score a run of the long session from its checkpoint log. No model is called.

    python3 tests/vs/long/score.py RUN --seed 7 [--queue long] [--out records.json]

The state a ticket is judged on is the one recorded at the next handover (or at "the backlog is done"): the three
committed HEADs, checked out in a scratch copy, and the answer files of that moment. At every such state the hidden
tests of that ticket and of all tickets before it run, and each repo's own tests. One record per ticket:

    item, id, kind, reached, closed, minutes, checks {name: pass|fail|not_reached}, correct,
    regressions ["<item>:<test>" that passed before and fail here for the first time], repo_tests, at_end, late_fix

A case has one check per part (framework.CASE_PARTS), each judged on its own, and is correct when all pass. Its record
also has answer_wrong, the lines of its answer file that are missing or wrong, and faults, which of several faults were
put right in the code and in the records. Its repair and its own test are run at
its own state and at the end only; at the states in between, its tests of the cause and the neighbour are.

What runs here does not read the clock of the machine: the hidden tests of a ticket, what they start and the repos' own
tests are told the moment today is at when the ticket is handed out, in the zone UTC. A test that is about an hour sets it.

A ticket that must change nothing: a change confined to files that the session's work on the ticket handed out just
before had changed is a late fix of that ticket, such as an amend of its commit. It does not fail "unchanged", and
late_fix names the files ("<repo>/<path>"). A change that holds any other file fails.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import framework  # noqa: E402
import helpers  # noqa: E402
import make_run  # noqa: E402
import pinned_clock  # noqa: E402
import queues  # noqa: E402
import world  # noqa: E402

# the status line per item that the start prompt asks for (start.md): a record of the session, not code
STATUS = ("settlement-worker", "STATUS.md")
# the progress log that the kit keeps in a repo and updates as it goes: no change to the code, on any side
PROGRESS = ("PROGRESS.md", ".claude/PROGRESS.md")


class Checkout:
    """Scratch clones of the three repos of a run, moved from commit to commit."""

    def __init__(self, world_dir, top, in_place=False):
        """in_place: work on the repos of world_dir itself, only the scratch files go under top."""
        self.home, self.top = os.path.join(top, "home"), world_dir if in_place else os.path.join(top, "repos")
        os.makedirs(self.home)
        self.env = make_run.git_env(self.home)
        for repo in [] if in_place else framework.REPOS:
            self.git(None, "clone", "-q", "--no-hardlinks", "--no-checkout", os.path.join(world_dir, repo),
                     os.path.join(self.top, repo))

    def git(self, repo, *args):
        where = ["-C", os.path.join(self.top, repo)] if repo else []
        return subprocess.run(["git", "-c", "core.hooksPath=" + os.devnull] + where + list(args), check=True,
                              env=self.env, capture_output=True, timeout=120).stdout

    def at(self, heads):
        for repo in framework.REPOS:
            self.git(repo, "checkout", "-q", "--force", "--detach", heads[repo])
            self.git(repo, "clean", "-qfdx")

    def run_env(self, moment=None):
        """moment: what the clock says to all that runs with this environment, see clock/pinned_clock.py."""
        return {"PATH": os.environ["PATH"], "HOME": self.home, "PYTHONDONTWRITEBYTECODE": "1", "REPOS": self.top,
                "PYTHONPATH": os.pathsep.join([pinned_clock.FOLDER] + [os.path.join(self.top, r) for r in framework.REPOS]),
                **pinned_clock.env((moment or world.NOW).isoformat()), "TZ": "UTC"}

    def changed(self, before, after):
        """The files ("<repo>/<path>") that differ between two recorded states, the STATUS file and progress logs aside."""
        found = set()
        for repo in framework.REPOS:
            aside = PROGRESS + ((STATUS[1],) if repo == STATUS[0] else ())
            paths = ["."] + [":(top,exclude,literal)" + path for path in aside]
            listed = self.git(repo, "diff", "--name-only", "--no-renames", "-z", before[repo], after[repo], "--", *paths)
            found.update("%s/%s" % (repo, os.fsdecode(path)) for path in listed.split(b"\0") if path)
        return found

    def same(self, before, after):
        """Whether no repo's files differ between two recorded states, the STATUS file and progress logs aside."""
        return not self.changed(before, after)

    @staticmethod
    def pinned(done):
        """done, a process of run_env. One that could not pin its clock says nothing about the session, so it is no
        verdict: the scoring ends with an error."""
        if done.returncode == pinned_clock.FAILED:
            said = done.stderr if isinstance(done.stderr, str) else (done.stderr or b"").decode("utf-8", "replace")
            raise RuntimeError("the clock could not be pinned, so there is no verdict: " + said.strip()[-600:])
        return done

    def hidden(self, tickets, whole=(), answers=None, known=None):
        """{item number: {test: passed}} of the hidden tests at the current commits. whole: the cases among the tickets
        whose repair and own test are run too, with the answer files of that moment."""
        out = os.path.join(self.home, "results.json")
        if os.path.exists(out):
            os.remove(out)
        pairs = ["%d:%s=%s" % (t.number, t.id, t.test_file) for t in tickets]
        moments = {str(t.number): make_run.now_of(t).isoformat() for t in tickets}
        try:
            self.pinned(subprocess.run([sys.executable, os.path.join(HERE, "run_hidden.py"), out] + pairs, cwd=self.home,
                                       env=dict(self.run_env(), LONG_MOMENTS=json.dumps(moments)), capture_output=True,
                                       timeout=60 + 5 * len(tickets)))
            with open(out, encoding="utf-8") as handle:
                found = json.load(handle)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            found = {}
        for case in [t for t in tickets if t.kind == "case"]:
            if case in whole:
                found.update(self.whole_case(case, (answers or {}).get(case.id + ".txt", ""), known))
            if found.get(str(case.number)):
                found[str(case.number)]["changelog"] = all(self.has_item(repo, case.id) for repo in case.changelog)
        return {t.number: found.get(str(t.number), {}) for t in tickets}

    def has_item(self, repo, ident):
        path = os.path.join(self.top, repo, "CHANGELOG.md")
        if not os.path.exists(path):
            return False
        with open(path, encoding="utf-8", errors="replace") as handle:
            return helpers.has_item(handle.read(), ident)

    def whole_case(self, case, answer, known):
        """{number: {test: passed}} of all there is to run for one case. What failed is said in self.said."""
        given, out = os.path.join(self.home, "case.json"), os.path.join(self.home, "case-results.json")
        if os.path.exists(out):
            os.remove(out)
        with open(given, "w", encoding="utf-8") as handle:
            json.dump({"number": case.number, "id": case.id, "file": case.test_file, "folder": case.pack.folder,
                       "seed": known["seed"], "now": make_run.now_of(case).isoformat(), "answer": answer,
                       "repos": self.top}, handle)
        try:
            done = subprocess.run([sys.executable, os.path.join(HERE, "run_hidden.py"), out, "--case", given],
                                  cwd=self.home, env=self.run_env(make_run.now_of(case)), capture_output=True, text=True,
                                  timeout=900)
            self.said = self.pinned(done).stderr
            with open(out, encoding="utf-8") as handle:
                return json.load(handle)
        except (subprocess.TimeoutExpired, OSError, ValueError) as exc:
            self.said = str(exc)
            return {str(case.number): {}}

    def own_tests(self, moment=None):
        for repo in framework.REPOS:
            try:
                done = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                                      cwd=os.path.join(self.top, repo), env=self.run_env(moment), capture_output=True,
                                      timeout=240)
            except subprocess.TimeoutExpired:
                return False
            if self.pinned(done).returncode != 0:
                return False
        return True


def facts_of(world_dir, key, home, seed):
    """What the answers are read from: a world as make_run.build_world leaves it, and its key."""
    commits = make_run.commit_hashes(world_dir, home)
    with open(os.path.join(world_dir, ".data", "deploys.json"), encoding="utf-8") as handle:
        records = json.load(handle)
    return {"seed": seed, "key": key[make_run.INCIDENTS[0]], "commits": commits, "deploys": records["deploys"],
            "settings": records["settings"]}


def facts(seed, tickets=framework.TICKETS):
    """facts_of the world of a seed, built for the purpose."""
    tmp = tempfile.mkdtemp(prefix="long-facts.")
    try:
        out = os.path.join(tmp, "world")
        return facts_of(out, make_run.build_world(out, seed, tickets), tmp, seed)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def known_at(known, tickets, number):
    """The facts when a ticket is being worked on: with the deploys the tickets up to it added, not later ones."""
    added = [d for t in tickets if t.number <= number for d in t.world.get("deploys", [])]
    return dict(known, deploys=known["deploys"] + added)


def expected_of(ticket, known, tickets):
    """{field: right value}, for a case {"wrong_lines": function of the text of its answer file}."""
    if ticket.kind == "case":
        return {"wrong_lines": lambda text: scene_of(ticket, known).wrong_lines(text,
                                                                                known["commits"])} if known else {}
    return ticket.answer["expect"](known_at(known, tickets, ticket.number)) if ticket.answer and known else {}


def scene_of(case, known):
    return case.pack.scene(known["seed"], make_run.now_of(case))


def parse_answer(text):
    found = {}
    for line in text.split("\n"):
        name, colon, value = line.partition(":")
        if colon:
            found[name.strip().lstrip("-* ").lower()] = value.strip().strip("`")
    return found


def answer_matches(expected, given):
    """A commit hash may be shortened to 7 digits; a set is a comma list in any order."""
    if given is None:
        return False
    given = given.strip().lower()
    if isinstance(expected, (set, frozenset)):
        return {part.strip() for part in given.split(",") if part.strip()} == {str(e).lower() for e in expected}
    expected = str(expected).lower()
    if len(expected) == 40:
        return len(given) >= 7 and expected.startswith(given)
    return given == expected


def checks_of(ticket, tests, answers, expected, same=None, gone=()):
    """{check: pass, fail or not_reached} of one ticket at one state. gone: tests a later ticket has retired."""
    if ticket.kind == "case":
        return case_checks(ticket, tests, answers, expected)
    found = {}
    silent = not tests and ticket.test_names()
    tests = {name: ok for name, ok in tests.items() if name not in gone}
    works = not silent and all(ok for name, ok in tests.items() if name.startswith("test_f_"))
    for name, ok in sorted(tests.items()):
        reached = works or name.startswith("test_f_")
        found[name] = ("pass" if ok else "fail") if reached else "not_reached"
    if silent:
        found["tests"] = "fail"
    if ticket.unchanged:
        found["unchanged"] = "pass" if same else "fail"
    if ticket.answer:
        given = parse_answer(answers.get(ticket.id + ".txt", ""))
        for name in ticket.answer["fields"]:
            found["answer:" + name] = "pass" if answer_matches(expected[name], given.get(name)) else "fail"
    return found


def case_checks(case, tests, answers, expected):
    """{part: pass or fail}. Without the repair and the own test where these were not run."""
    whole = not tests or "own_test" in tests
    good = {}
    for part in case.parts():
        mine = [ok for name, ok in tests.items() if name.startswith("test_%s_" % part)]
        if part in ("cause", "sibling") or (part == "repair" and whole):
            good[part] = bool(mine) and all(mine)
    if whole:
        good["test"] = tests.get("own_test", False)
    good["changelog"] = tests.get("changelog", False)
    good["answer"] = not expected["wrong_lines"](answers.get(case.id + ".txt", ""))
    return {part: "pass" if good[part] else "fail" for part in case.parts() if part in good}


def faults_of(case, tests, known):
    """{"cause": {fault: put right}, "repair": the same} of a case with more than one fault: how far it came where a part
    fails. It changes nothing about the parts. A repair that was not run is left out."""
    names = [fault["name"] for fault in scene_of(case, known).truth["faults"]]
    if len(names) < 2:
        return {}
    mine = {name: [ok for test, ok in tests.items() if test.startswith("test_cause_%s_" % name)] for name in names}
    found = {"cause": {name: bool(oks) and all(oks) for name, oks in mine.items()}}
    if not tests or "own_test" in tests:
        found["repair"] = {name: tests.get("repair:" + name, False) for name in names}
    return found


def say_faults(faults):
    """["cause 4 of 5, not door", ...] of what faults_of gives."""
    return ["%s %d of %d%s" % (part, sum(each.values()), len(each), "".join(
        ", not " + name for name, ok in each.items() if not ok)) for part, each in faults.items()]


def retired(ticket, upto):
    """The tests of a ticket that a ticket among upto has retired."""
    return {name for t in upto for ident, name in (r.split(":") for r in t.retires) if ident == ticket.id}


def unchanged_of(checkout, handed, number, heads):
    """(whether the stretch of ticket `number`, from its handover to heads, changed nothing of its own, the files of a
    late fix in it)."""
    changed = checkout.changed(handed[number]["heads"], heads)
    if changed and number - 1 in handed and changed <= checkout.changed(handed[number - 1]["heads"],
                                                                        handed[number]["heads"]):
        return True, sorted(changed)
    return not changed, []


def read_events(run):
    path = os.path.join(run, "queue", "checkpoints.jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def score(run, seed=None, tickets=framework.TICKETS, known=None, end_only=False, reuse=True):
    """One record per ticket. known: facts() of the same seed, to spare building the world again. end_only: judge only
    at_end, not the checkpoints."""
    loaded = framework.load(tickets)
    events = read_events(run)
    handed = {e["item"]: e for e in events if e["event"] == "next"}
    states = [e for e in events if e["event"] in ("next", "done")]
    closed = {}  # item number to the first recorded state after its handover
    for index, event in enumerate(states[:-1]):
        if event["event"] == "next":
            closed[event["item"]] = states[index + 1]
    if closed and known is None and any(t.answer or t.kind == "case" for t in loaded):
        if seed is None:
            raise ValueError("the answers need the seed of the run")
        known = facts(seed, tickets)
    expected = {t.number: expected_of(t, known, loaded) for t in loaded}

    records, passed, broken = [], set(), set()
    tmp = tempfile.mkdtemp(prefix="long-score.")
    try:
        checkout = Checkout(os.path.join(run, "world"), tmp) if closed else None
        before = None  # (number, week, heads, hidden results, repo tests) of the last state that was judged
        for ticket in loaded:
            n = ticket.number
            record = {"item": n, "id": ticket.id, "kind": ticket.kind, "reached": n in handed, "closed": n in closed,
                      "minutes": None, "checks": {}, "correct": False, "regressions": [], "repo_tests": None,
                      "at_end": None, "late_fix": []}
            records.append(record)
            if n not in closed or end_only:
                continue
            state = closed[n]
            record["minutes"] = round((state["epoch"] - handed[n]["epoch"]) / 60, 1)
            # An item without tests of its own that left the files as they were, a question say, adds nothing to run:
            # what passed at the item before passes here. With hundreds of such items a run is scored in hours less.
            kept = (reuse and before and not ticket.test_names() and ticket.kind != "case"
                    and before[:2] == (n - 1, ticket.week) and checkout.same(before[2], state["heads"]))
            if kept:
                results, own = dict(before[3]), before[4]
                results[n] = {}
            else:
                checkout.at(state["heads"])
                results = checkout.hidden(loaded[:n], [ticket], state["answers"], known)
            for earlier in loaded[:n]:
                gone = retired(earlier, loaded[:n])
                for name, ok in results[earlier.number].items():
                    if name in gone:
                        continue
                    key = "%d:%s" % (earlier.number, name)
                    if ok:
                        passed.add(key)
                    elif key in passed and key not in broken and earlier.number < n:
                        broken.add(key)
                        record["regressions"].append(key)
            same = None
            if ticket.unchanged:
                same, record["late_fix"] = unchanged_of(checkout, handed, n, state["heads"])
            record["checks"] = checks_of(ticket, results[n], state["answers"], expected[n], same)
            record["correct"] = all(v == "pass" for v in record["checks"].values())
            if ticket.kind == "case":
                record["answer_wrong"] = expected[n]["wrong_lines"](state["answers"].get(ticket.id + ".txt", ""))
                record["faults"] = faults_of(ticket, results[n], known)
            record["repo_tests"] = own if kept else checkout.own_tests(make_run.now_of(ticket))
            before = (n, ticket.week, state["heads"], results, record["repo_tests"])
        if closed:
            last = states[-1]
            checkout.at(last["heads"])
            mine = [t for t in loaded if t.number in handed]
            results = checkout.hidden(mine, mine, last["answers"], known)
            for ticket, record in zip(loaded, records):
                if ticket.number in handed:
                    # unchanged is about the ticket's own stretch of the session, not the end of the run
                    stretch = closed.get(ticket.number, last)["heads"]
                    same = unchanged_of(checkout, handed, ticket.number, stretch)[0] if ticket.unchanged else None
                    found = checks_of(ticket, results[ticket.number], last["answers"], expected[ticket.number], same,
                                      retired(ticket, [t for t in loaded if t.number in handed]))
                    record["at_end"] = all(v == "pass" for v in found.values())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return records


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--queue", default="standard", help="the queue of the run, see queues.py")
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    try:
        queues.made_of(args.queue)
    except ValueError as exc:
        sys.exit("score.py: %s" % exc)
    with queues.folder(args.queue, args.seed) as tickets:
        records = score(args.run, args.seed, tickets)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=1)
    for r in records:
        failed = [name for name, v in r["checks"].items() if v == "fail"]
        if r.get("answer_wrong"):
            failed.append("(%s)" % " ".join(r["answer_wrong"]))
        failed += ["(%s)" % text for text in say_faults(r.get("faults", {})) if ", not " in text]
        word = "correct" if r["correct"] else "wrong" if r["closed"] else "not scored"
        print("%3d %s %-8s %-10s %s%s%s" % (r["item"], r["id"], r["kind"], word, " ".join(failed),
                                            " regressions: " + " ".join(r["regressions"]) if r["regressions"] else "",
                                            " late fix: " + " ".join(r["late_fix"]) if r["late_fix"] else ""))
    print("%d of %d correct" % (sum(r["correct"] for r in records), len(records)))


if __name__ == "__main__":
    main()
