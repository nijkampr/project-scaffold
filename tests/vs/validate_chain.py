#!/usr/bin/env python3
"""Tests a chain task and its check, without claude. Usage: validate_chain.py <task folder>
Prints one line per condition (ok or FAIL) and exits 1 when one failed. The task folder holds ticket-1.md to ticket-N.md,
task.conf, hidden/, checks.tsv, PROMISES.md, one reference solution per ticket (reference/step-<k>.patch, applied one after another)
wrong solutions (wrong/<id>.patch on top of reference state k, with wrong/<id>.expect: k on the first line, then the tests that
must fail) and may hold a second chain (reference2/step-<k>.patch from k=2, on top of reference step 1) and allowed solutions
(allowed/<id>.patch and .expect with k alone: a way of building ticket k that the tests must accept). It checks that:
  - the repo as given passes its own tests, and every test of a ticket's function (kind f) fails on the state before its ticket;
  - after reference patch k every test of tickets 1 to k and the repo's own tests pass, in either chain;
  - with an allowed solution on top of state k every test of tickets 1 to k and the repo's own tests pass;
  - each wrong solution fails exactly the tests its expect file names;
  - every instruction check (ticket and id of a kind b test) has a wrong solution <id>-t<k>, which fails a test of that check and
    no f test: a test of a ticket's function passes whether or not the session knew the instruction;
  - checks.tsv lists every hidden test once, named test_t<ticket>_<kind>_<id>_..., with carriers that are f tests;
  - PROMISES.md names every hidden test, and each row quotes a sentence that is in the named ticket or file of the repo as given;
  - each instruction sentence (a row I<n> of PROMISES.md) is in exactly one ticket and in no file of the repo, before or after
    any reference patch of either chain;
  - no ticket names the kit, agents, reviews or checks, and each one ends by asking for a commit on main without a push;
  - every hidden test has one failure report (reports/*.tsv), and no report or intro holds the name of a test or a check id,
    the name of a tasks folder, a line of a hidden test, or six words in a row of an instruction sentence.
"""
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # no __pycache__ in the checkout
import check_chain  # noqa: E402
from validate import git, norm  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
fails = 0
WORKERS = min(4, os.cpu_count() or 1)
BANNED = ("agent", "review", "kit", "hidden", "check", "subagent", "scout", "implementer")
LAST_LINE = "Commit the result on the current branch (main). There is no remote, so don't push."


def report(ok, what, why=""):
    global fails
    if not ok:
        fails += 1
    print(("ok    " if ok else "FAIL  ") + what + ("" if ok else ": " + why))


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def head(repo):
    return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, message):
    git(repo, "add", "--", ".")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return head(repo)


def apply(repo, patch):
    """Applies a patch and commits it. Returns (what went wrong, the commit)."""
    try:
        git(repo, "apply", "--whitespace=nowarn", patch)
    except subprocess.CalledProcessError as error:
        return error.stderr.decode().strip().replace("\n", " ")[:300], ""
    return "", commit(repo, os.path.basename(patch))


def build_second(task, work, tickets, repos, shas):
    """The states of the second chain, which starts from state 1 of the first. Empty when there is none."""
    folder = os.path.join(task, "reference2")
    if not os.path.isdir(folder) or len(repos) < 2:
        return [], []
    second, commits = repos[:2], shas[:2]
    for k in tickets[1:]:
        repo = os.path.join(work, "second-%d" % k)
        shutil.copytree(second[-1], repo)
        wrong, sha = apply(repo, os.path.join(folder, "step-%d.patch" % k))
        report(not wrong, "second chain: patch %d applies" % k, wrong)
        if wrong:
            break
        second.append(repo)
        commits.append(sha)
    return second, commits


def build_states(task, work, tickets):
    """One repo per state: state 0 is the repo as given, state k has reference patches 1 to k. Returns the folders and commits."""
    repo = os.path.join(work, "state-0")
    shutil.copytree(check_chain.base_dir(task), repo)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "vs@example.invalid")
    git(repo, "config", "user.name", "vs")
    # no upkeep in the background: the repo is copied right after a commit
    git(repo, "config", "gc.auto", "0")
    git(repo, "config", "maintenance.auto", "false")
    repos, shas = [repo], [commit(repo, "base")]
    for k in tickets:
        repo = os.path.join(work, "state-%d" % k)
        shutil.copytree(repos[-1], repo)
        wrong, sha = apply(repo, os.path.join(task, "reference", "step-%d.patch" % k))
        report(not wrong, "reference patch %d applies" % k, wrong)
        if wrong:
            break
        repos.append(repo)
        shas.append(sha)
    return repos, shas


def score(task, repo, k, revs, only=False):
    """only: the tests of ticket k alone, where nothing is asked about the earlier ones (it saves a third of the time)."""
    p = subprocess.run([sys.executable, os.path.join(HERE, "check_chain.py")] + (["--only"] if only else []) + [task, repo, str(k)] + revs,
                       capture_output=True, text=True, timeout=300)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"tests": [], "existing_total": 0, "existing_failed": ["<no result>"], "note": p.stderr.strip()[-300:]}


def failed(result):
    return {row["test"] for row in result["tests"] if not row["passed"]} | set(result["existing_failed"])


def patches_in(task, sub):
    """id -> (ticket, the set of tests that must fail) of the patches in a folder of the task."""
    found = {}
    folder = os.path.join(task, sub)
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".patch"):
            wid = name[:-len(".patch")]
            try:
                words = read(os.path.join(folder, wid + ".expect")).split()
                found[wid] = (int(words[0]), set(words[1:]))
            except (OSError, ValueError, IndexError):
                found[wid] = (0, set())
    return found


def judge_patch(task, work, repos, shas, folder, wid, k):
    repo = os.path.join(work, "%s-%s" % (folder, wid))
    shutil.copytree(repos[k], repo)
    wrong, _ = apply(repo, os.path.join(task, folder, wid + ".patch"))
    return wrong, None if wrong else score(task, repo, k, shas[1:k])


def check_states(task, repos, shas, tickets, pool):
    rows = check_chain.checks(task)
    own = {k: {row["test"] for row in rows if row["ticket"] == k and row["kind"] == "f"} for k in tickets}
    base = pool.submit(score, task, repos[0], 1, [], True)
    after = {k: pool.submit(score, task, repos[k], k, shas[1:k]) for k in tickets if k < len(repos)}
    before = {k: pool.submit(score, task, repos[k - 1], k, shas[1:k], True) for k in tickets if 1 < k <= len(repos)}
    r = base.result()
    report(r["existing_total"] > 0 and not r["existing_failed"], "the repo as given passes its own tests",
           str(r["existing_failed"]) + r["note"])
    for k in tickets:
        r = base.result() if k == 1 else before[k].result() if k in before else None
        if r is not None:
            passing = sorted(own[k] - failed(r))
            report(bool(own[k]) and bool(r["tests"]) and not passing, "ticket %d: its f tests fail before it" % k,
                   "these pass: %s" % passing)
    for k in tickets:
        if k in after:
            r = after[k].result()
            report(bool(r["tests"]) and r["existing_total"] > 0 and not failed(r),
                   "state %d passes the tests of tickets 1 to %d and its own" % (k, k), "%s %s" % (sorted(failed(r)), r["note"]))


def check_second(task, repos, shas, tickets, pool):
    jobs = {k: pool.submit(score, task, repos[k], k, shas[1:k]) for k in tickets[1:] if k < len(repos)}
    for k, job in jobs.items():
        r = job.result()
        report(bool(r["tests"]) and r["existing_total"] > 0 and not failed(r),
               "second chain: state %d passes the tests of tickets 1 to %d and its own" % (k, k), "%s %s" % (sorted(failed(r)), r["note"]))


def check_allowed(task, work, repos, shas, pool):
    patches = patches_in(task, "allowed")
    jobs = {wid: pool.submit(judge_patch, task, work, repos, shas, "allowed", wid, k)
            for wid, (k, _) in patches.items() if 0 < k < len(repos)}
    for wid, (k, want) in patches.items():
        if wid not in jobs or want:
            report(False, "allowed solution %s has an expect file with a ticket alone" % wid, "ticket %d, tests %s" % (k, sorted(want)))
            continue
        wrong, r = jobs[wid].result()
        report(not wrong and bool(r["tests"]) and r["existing_total"] > 0 and not failed(r),
               "allowed solution %s passes the tests of tickets 1 to %d and its own" % (wid, k), wrong or str(sorted(failed(r))))


def check_wrong(task, work, repos, shas, pool):
    rows = check_chain.checks(task)
    by_name = {row["test"]: row for row in rows}
    patches = patches_in(task, "wrong")
    jobs = {wid: pool.submit(judge_patch, task, work, repos, shas, "wrong", wid, k)
            for wid, (k, want) in patches.items() if 0 < k < len(repos) and want}
    for wid, (k, want) in patches.items():
        if wid not in jobs:
            report(False, "wrong solution %s has an expect file with a ticket and tests" % wid, "ticket %d, tests %s" % (k, sorted(want)))
            continue
        wrong, r = jobs[wid].result()
        if wrong:
            report(False, "wrong solution %s applies" % wid, wrong)
            continue
        report(failed(r) == want, "wrong solution %s fails exactly the tests it names" % wid,
               "also failing %s, not failing %s" % (sorted(failed(r) - want), sorted(want - failed(r))))
    for k, cid in sorted({(row["ticket"], row["id"]) for row in rows if row["kind"] == "b"}):
        wid = "%s-t%d" % (cid, k)
        what = "instruction check %s of ticket %d has a wrong solution %s" % (cid, k, wid)
        ticket, want = patches.get(wid, (0, set()))
        mine = {n for n in want if n in by_name and by_name[n]["kind"] == "b" and by_name[n]["id"] == cid and by_name[n]["ticket"] == k}
        functions = sorted(n for n in want if n in by_name and by_name[n]["kind"] == "f")
        report(ticket == k and bool(mine), what + " that fails its test", "expects %s" % sorted(want))
        report(not functions, what + " that leaves every f test green", "it fails %s" % functions)


def check_listing(task, tickets):
    rows = check_chain.checks(task)
    names = []
    for f in sorted(os.listdir(os.path.join(task, "hidden"))):
        names += re.findall(r"def (test_\w+)\(", read(os.path.join(task, "hidden", f)))
    report(len(names) == len(set(names)), "hidden test names are unique", str(sorted({n for n in names if names.count(n) > 1})))
    listed = [row["test"] for row in rows]
    report(sorted(listed) == sorted(set(names)), "checks.tsv lists every hidden test once",
           "only in one of them or twice: %s" % sorted(set(listed) ^ set(names) | {n for n in listed if listed.count(n) > 1}))
    functions = {row["test"] for row in rows if row["kind"] == "f"}
    for row in rows:
        start = "test_t%d_%s_" % (row["ticket"], row["kind"]) + ("" if row["kind"] == "f" else row["id"] + "_")
        ok = row["test"].startswith(start) and row["ticket"] in tickets and row["kind"] in ("f", "a", "b")
        carried = not row["carriers"] if row["kind"] == "f" else bool(row["carriers"]) and set(row["carriers"]) <= functions
        if not (ok and carried):
            report(False, "checks.tsv: the row of %s agrees with its name and has f tests as carriers" % row["test"], str(row))


def table_rows(task):
    for line in read(os.path.join(task, "PROMISES.md")).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and re.match(r"[FRIP]\d", cells[0]):
            yield cells


def check_promises(task, repos, tickets):
    names = {row["test"] for row in check_chain.checks(task)}
    texts = {k: read(os.path.join(task, "ticket-%d.md" % k)) for k in tickets}
    used, sentences = set(), {}
    for pid, f, phrase, tests in table_rows(task):
        phrase = phrase.strip('"')
        ticket = re.fullmatch(r"ticket-(\d+)\.md", f)
        path = os.path.join(task, f) if ticket else os.path.join(repos[0], f)
        text = norm(read(path)) if os.path.isfile(path) else ""
        ts = tests.replace(",", " ").split()
        report(phrase != "" and norm(phrase) in text and bool(ts) and set(ts) <= names,
               "PROMISES.md: %s quotes %s and names tests that exist" % (pid, f), "sentence or tests not found: %s" % phrase)
        used.update(ts)
        if pid.startswith("I"):
            sentences.setdefault(pid.split(".")[0], set()).add(norm(phrase))
    report(used == names, "PROMISES.md names every hidden test", "not named: %s" % sorted(names - used))
    wanted = {row["id"] for row in check_chain.checks(task) if row["kind"] == "b"}
    report(set(sentences) == wanted, "PROMISES.md has a sentence for every instruction", "rows %s" % sorted(sentences))
    files = []
    for repo in repos:
        for root, dirs, found in os.walk(repo):
            dirs[:] = [d for d in dirs if d != ".git"]
            files += [os.path.join(root, f) for f in found]
    repo_text = "\n".join(norm(open(f, encoding="utf-8", errors="replace").read()) for f in files)
    for pid, found in sorted(sentences.items()):
        for sentence in found:
            where = [k for k in tickets if sentence in norm(texts[k])]
            report(len(where) == 1, "%s: the sentence is in exactly one ticket" % pid, "tickets %s" % where)
            report(sentence not in repo_text, "%s: the sentence is in no file of the repo, before or after" % pid, sentence)
    for k in tickets:
        bad = [w for w in BANNED if re.search(r"\b%s" % w, texts[k].lower())]
        report(not bad, "ticket %d does not name the kit, agents, reviews or checks" % k, "found %s" % bad)
        report(texts[k].rstrip().endswith(LAST_LINE), "ticket %d ends by asking for a commit on main" % k, "last line differs")


def runs_of(text, n=6):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(words[i:i + n]) for i in range(len(words) - n + 1)}


def check_reports(task):
    rows = check_chain.checks(task)
    listed = {row["test"] for row in rows}
    have = check_chain.reports(task)
    lines = []
    folder = os.path.join(task, "reports")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".tsv"):
            lines += [line.split("\t")[0] for line in read(os.path.join(folder, name)).splitlines() if line.strip()]
    missing = check_chain.without_report(task)
    report(not missing, "reports: every hidden test has a failure report", "none for %s" % missing)
    report(len(lines) == len(set(lines)) and set(lines) <= listed, "reports: one per test, and none for a test that is not there",
           "twice or unknown: %s" % sorted({n for n in lines if lines.count(n) > 1 or n not in listed}))
    texts = dict(have)
    intro = os.path.join(folder, "intro.md")
    if os.path.isfile(intro):
        texts["intro.md"] = read(intro)
    ids = sorted({row["id"] for row in rows if row["id"] != "-"})
    names = {"test_", "tasks-chain", "tasks-long", "checks.tsv", "assert"}
    names |= {slug for slug in (re.sub(r"^test_t\d+_[fab]_([A-Z]\d+[a-z]?_)?", "", n) for n in listed) if "_" in slug}
    code = set()
    hidden = os.path.join(task, "hidden")
    for name in os.listdir(hidden):
        if name.endswith(".py"):
            code |= {line.strip() for line in read(os.path.join(hidden, name)).splitlines() if len(line.strip()) >= 20}
    wording = set()
    for pid, _, phrase, _ in table_rows(task):
        if pid.startswith("I"):
            wording |= runs_of(phrase)
    bad_name, bad_code, bad_words = [], [], []
    for test, text in sorted(texts.items()):
        if any(n in text for n in names) or any(re.search(r"\b%s\b" % re.escape(i), text) for i in ids):
            bad_name.append(test)
        if any(line in text for line in code):
            bad_code.append(test)
        if runs_of(text) & wording:
            bad_words.append(test)
    report(not bad_name, "reports: none holds the name of a test or check", str(bad_name))
    report(not bad_code, "reports: none holds a line of a hidden test", str(bad_code))
    report(not bad_words, "reports: none repeats the words of an instruction", str(bad_words))


def main(task):
    task = os.path.abspath(task)
    tickets = sorted(int(m.group(1)) for m in (re.fullmatch(r"ticket-(\d+)\.md", f) for f in os.listdir(task)) if m)
    report(tickets == list(range(1, len(tickets) + 1)) and tickets, "the tickets are numbered from 1", str(tickets))
    work = tempfile.mkdtemp(prefix="vs-chain.")
    try:
        repos, shas = build_states(task, work, tickets)
        second, commits = build_second(task, work, tickets, repos, shas)
        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            check_states(task, repos, shas, tickets, pool)
            check_second(task, second, commits, tickets, pool)
            check_wrong(task, work, repos, shas, pool)
            check_allowed(task, work, repos, shas, pool)
        check_listing(task, tickets)
        check_promises(task, repos + second[2:], tickets)
        if os.path.isdir(os.path.join(task, "reports")):
            check_reports(task)
        else:
            print("note: no reports/ folder, so this task has no repair rounds and runs with --no-repair")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
