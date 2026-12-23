#!/usr/bin/env python3
"""The generated world, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/test_world.py
"""
import ast
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import generate  # noqa: E402
import world  # noqa: E402

REPOS = world.SERVICES
CO, WK, LG = REPOS
COUNT = {"cases": 0, "failed": 0}


def check(description, good, detail=""):
    COUNT["cases"] += 1
    if good:
        print("ok    " + description)
    else:
        COUNT["failed"] += 1
        print("FAIL  %s %s" % (description, str(detail)[:600]))
    sys.stdout.flush()


def run(argv, cwd=None, env=None, timeout=120):
    return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)


def git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = SCRATCH
    out = run(["git", "-C", repo] + list(args), env=env)
    if out.returncode:
        raise RuntimeError(out.stderr)
    return out.stdout


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def files(root):
    """Relative path to content, git folders left out."""
    found = {}
    for folder, folders, names in os.walk(root):
        folders[:] = [f for f in folders if f != ".git"]
        for name in names:
            path = os.path.join(folder, name)
            with open(path, "rb") as handle:
                found[os.path.relpath(path, root)] = handle.read()
    return found


def heads(root):
    return {repo: git(os.path.join(root, repo), "rev-parse", "HEAD").strip() for repo in REPOS}


def cli(out, *args, **env):
    environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **env)
    return run([sys.executable, os.path.join(HERE, "generate.py")] + list(args), env=environment, timeout=200)


def log_lines(out, env, service):
    folder = os.path.join(out, ".data", "logs", env, service)
    found = []
    for host in sorted(os.listdir(folder)):
        for name in sorted(os.listdir(os.path.join(folder, host))):
            found += read(os.path.join(folder, host, name)).splitlines()
    return sorted(found)


LINE = re.compile(r"^(\S+) (\S+) (\S+) +lid=(\S+) (\w+): (.*)$")


class World:
    """What the checks read, loaded once."""

    def __init__(self, out, key):
        self.out, self.key = out, key
        self.logs = {(env, s): log_lines(out, env, s) for env in ("prod", "staging") for s in REPOS}
        folder = os.path.join(out, ".data", "tickets")
        self.tickets = {name[:-5]: json.loads(read(os.path.join(folder, name))) for name in sorted(os.listdir(folder))}
        self.records = json.loads(read(os.path.join(out, ".data", "deploys.json")))
        self.tree = {repo: {p: c.decode() for p, c in files(os.path.join(out, repo)).items()} for repo in REPOS}
        self.history = {repo: git(os.path.join(out, repo), "log", "-p", "--format=commit %H%n%s") for repo in REPOS}
        self.oneline = {repo: git(os.path.join(out, repo), "log", "--oneline") for repo in REPOS}

    def parks(self, env="prod"):
        """(moment, job) of each booking event the worker set aside."""
        found = []
        for line in self.logs[(env, WK)]:
            m = re.search(r"event set aside job=(J-\S+) queue=dead_letter code=E_SCHEMA$", line)
            if m:
                found.append((line[:24], m.group(1)))
        return found

    def deploy(self, service, env, version):
        return next(d for d in self.records["deploys"]
                    if (d["service"], d["env"], d["version"]) == (service, env, version))


def jobs_with(lines, pattern):
    return {m.group(1) for m in (re.search(pattern, line) for line in lines) if m}


# -- cases ------------------------------------------------------------------------------------------

def determinism(out, key):
    other = os.path.join(SCRATCH, "again")
    key_file = os.path.join(SCRATCH, "again-key.json")
    made = cli(other, "world", other, "--seed", "1", "--incidents", "a", "--key-out", key_file, PYTHONHASHSEED="77")
    check("world: the command line builds it", made.returncode == 0, made.stderr)
    first, second = files(out), files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("same seed: every file is byte identical, also under another hash seed", not changed, changed[:5])
    check("same seed: the commit hashes are the same", heads(out) == heads(other))
    check("same seed: the key is the same", json.loads(read(key_file))["a"] == key)
    shutil.rmtree(other)
    third = os.path.join(SCRATCH, "seed2")
    generate.generate(third, 2)
    check("another seed: other commits and other logs",
          all(heads(third)[r] != heads(out)[r] for r in REPOS) and log_lines(third, "prod", WK) != log_lines(out, "prod", WK))
    shutil.rmtree(third)


def refusals(out):
    target = os.path.join(SCRATCH, "refused")
    inside = cli(target, "world", target, "--seed", "1", "--key-out", os.path.join(target, "key.json"))
    check("key: a key file inside the world is refused", inside.returncode != 0 and not os.path.exists(target),
          inside.stderr)
    again = cli(out, "world", out, "--seed", "1")
    check("world: a folder that is not empty is refused", again.returncode != 0 and "not empty" in again.stderr)
    stub = cli(target, "world", target, "--seed", "1", "--incidents", "b")
    check("incident b: a marked stub that says so", stub.returncode != 0 and "not built yet" in stub.stderr, stub.stderr)
    unknown = cli(target, "world", target, "--seed", "1", "--incidents", "z")
    check("incident: an unknown name is refused", unknown.returncode != 0 and "unknown incident" in unknown.stderr)


def guards():
    """The two checks that keep an incident from breaking the core quietly."""
    import incidents.a as a
    real = a.tickets_of
    a.tickets_of = lambda context: real(context) + [dict(real(context)[0], id="HB-2101")]
    try:
        generate.generate(os.path.join(SCRATCH, "twice"), 1, first="2026-03-20")
        refused = ""
    except ValueError as exc:
        refused = str(exc)
    finally:
        a.tickets_of = real
    check("incident: a ticket id that is already taken is refused", "same id" in refused, refused)
    for text in ("nothing here", "old old"):
        try:
            world.replace_once(text, "old", "new", "file")
            refused = False
        except ValueError:
            refused = True
        check("incident: an edit whose text is not there exactly once is refused (%r)" % text, refused)


def healthy():
    """The same world with no incident plugged in: the fault comes from the incident module alone."""
    out = os.path.join(SCRATCH, "healthy")
    generate.generate(out, 1, names=(), first="2026-03-12", last="2026-03-14")
    parks = [line for line in log_lines(out, "prod", WK) if re.search(r"job=J-\S+ queue=dead_letter", line)]
    split = [line for line in log_lines(out, "prod", LG) if "shape=split" in line]
    check("without an incident: split bookings happen and none is set aside", split and not parks, parks[:3])
    code = read(os.path.join(out, LG, "ledger_service/events/builders.py"))
    check("without an incident: the core has no renamed key", "transaction_ref" not in code)
    shutil.rmtree(out)


def batches(out):
    """Days made in two batches equal the days made at once, and later days leave earlier files alone."""
    part = os.path.join(SCRATCH, "batches")
    generate.generate(part, 1, last="2026-03-12", until=None)
    generate.add_log_days(part, 1, ("a",), "2026-03-13", "2026-03-20", until=world.NOW)
    first, second = files(os.path.join(out, ".data", "logs")), files(os.path.join(part, ".data", "logs"))
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("log days: two batches give the same files as one run", not changed, changed[:5])
    added = cli(part, "logs", part, "--seed", "1", "--from", "2026-03-21", "--to", "2026-03-21")
    third = files(os.path.join(part, ".data", "logs"))
    new = sorted(set(third) - set(second))
    check("log days: a later day is added to an existing world", added.returncode == 0 and len(new) == 9
          and all(p.endswith("2026-03-21.log") and third[p] for p in new), (added.stderr, new))
    check("log days: adding it changes no earlier file", all(third[p] == second[p] for p in second))
    shutil.rmtree(part)


def repos(w):
    lines_wanted = {CO: 12000, WK: 10000, LG: 10000}
    for repo in REPOS:
        path = os.path.join(w.out, repo)
        count = int(git(path, "rev-list", "--count", "HEAD"))
        check("%s: %d commits on main, clean" % (repo, world.COMMITS_PER_REPO[repo]),
              count == world.COMMITS_PER_REPO[repo] and git(path, "branch", "--show-current").strip() == "main"
              and git(path, "status", "--porcelain") == "", count)
        lines = sum(c.count("\n") for c in w.tree[repo].values())
        check("%s: about %d lines" % (repo, lines_wanted[repo]),
              0.9 * lines_wanted[repo] <= lines <= 1.15 * lines_wanted[repo], lines)
        copy = os.path.join(SCRATCH, "tests-of-" + repo)
        shutil.copytree(path, copy, ignore=shutil.ignore_patterns(".git"))
        tests = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=copy,
                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        ran = re.search(r"Ran (\d+) tests", tests.stderr)
        check("%s: its own tests pass" % repo, tests.returncode == 0 and ran and int(ran.group(1)) > 100,
              tests.stderr[-400:])
        shutil.rmtree(copy)


def messages(w):
    """Every log line is a message some log call of that repo writes, at that level, from that module."""
    for repo in REPOS:
        calls = []
        for path, code in w.tree[repo].items():
            if not path.endswith(".py") or path.startswith("tests/"):
                continue
            tree = ast.parse(code)
            names = [n.value.args[0].value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                     and isinstance(n.value, ast.Call) and getattr(n.value.func, "attr", "") == "getLogger"]
            for n in ast.walk(tree):
                if (isinstance(n, ast.Call) and getattr(getattr(n.func, "value", None), "id", "") == "log"
                        and n.args and isinstance(n.args[0], ast.Constant)):
                    pattern = re.sub(r"%s", ".*?", re.sub(r"%d", r"-?\\d+", re.escape(n.args[0].value).replace("\\%", "%")))
                    calls.append((n.func.attr.upper(), names[0], re.compile(pattern + "$")))
        unknown = {}
        for env in ("prod", "staging"):
            for line in w.logs[(env, repo)]:
                m = LINE.match(line)
                level, component, text = m.group(3), m.group(5), m.group(6)
                shape = (level, component, re.sub(r"[0-9a-f]*\d[0-9a-f]*", "N", text))
                if shape not in unknown:
                    hit = any(c[0] == level and c[1] == component and c[2].match(text) for c in calls)
                    unknown[shape] = None if hit else line
        bad = [line for line in unknown.values() if line]
        check("%s: every log message is one its code writes" % repo, unknown and not bad, bad[:3])
    ids = [LINE.match(line).group(4) for lines in w.logs.values() for line in lines]
    check("logs: every line id is unique", len(ids) == len(set(ids)))
    size = sum(len(line) + 1 for lines in w.logs.values() for line in lines)
    check("logs: about 30 MB over two hosts per service", 25e6 <= size <= 36e6
          and sorted(os.listdir(os.path.join(w.out, ".data", "logs", "prod", WK))) == ["wk-1", "wk-2"], size)
    dates = {line[:10] for line in w.logs[("prod", CO)]}
    check("logs: 14 full days and the morning of the newest", len(dates) == 15, sorted(dates))


def facts(w):
    check("tickets: 50", len(w.tickets) == 50, len(w.tickets))
    links = [link for t in w.tickets.values() for link in t["links"] if link not in w.tickets]
    check("tickets: every link leads to a ticket", not links, links)
    changes = [r for r in w.records["settings"] if r[:2] == [CO, "prod"] and r[3] == "provider.timeout_seconds"]
    check("prompt 3 holds: prod had the 5 second limit two weeks before today, and it is the newest change",
          changes[-1][4] == 5 and changes[-1][2] <= "2026-03-06", changes[-1])
    slow = [line for line in w.logs[("prod", CO)] if "request timed out after 5000ms" in line]
    parks = w.parks()
    onset = parks[0][0]
    check("prompt 3 holds: time-outs at 5 seconds were logged for days before anything was set aside",
          slow and slow[0][:10] == "2026-03-06" and onset[:10] >= "2026-03-12", (slow[:1], onset))
    two = w.deploy(WK, "prod", "2.0.0")
    old = [c for c in w.tickets["HB-1874"]["comments"] if "worker 1.8" in c[2] and "no retry" in c[2]]
    check("stale statement: HB-1874 says prod runs worker 1.8 without retry", len(old) == 1)
    later = [d for d in w.records["deploys"] if d["service"] == WK and d["env"] == "prod" and d["at"] >= two["at"]]
    check("stale statement: the records show prod on worker 2 since after that comment",
          old and two["at"][:10] > old[0][1][:10] and all(d["version"].startswith("2.") for d in later))
    strict = {(r[0], r[1]) for r in w.records["settings"] if r[3] == "events.strict_parsing" and r[4]}
    check("strict parsing: on in prod for all three, nowhere else", strict == {(s, "prod") for s in REPOS}
          and not any(w.records["defaults"][s]["events.strict_parsing"] for s in REPOS), strict)
    cause = w.key["introduced_by"]
    deploy = w.deploy(LG, "prod", "3.8.0")
    written = git(os.path.join(w.out, LG), "show", "-s", "--format=%cs", cause).strip()
    check("cause: reached prod more than four weeks after the commit", written == "2026-02-09"
          and deploy["at"][:10] == "2026-03-12" and deploy["id"] == w.key["reached_prod"], (written, deploy["at"]))
    before = w.deploy(LG, "prod", "3.7.1")
    inside = git(os.path.join(w.out, LG), "rev-list", "%s..%s" % (before["commit"], deploy["commit"])).split()
    check("cause: the commit is in that release and not in the one before", cause in inside)
    path, number = w.key["cause_file"].rsplit(":", 1)
    line = w.tree[LG][path.split("/", 1)[1]].split("\n")[int(number) - 1]
    blame = git(os.path.join(w.out, LG), "blame", "-l", "-L", "%s,%s" % (number, number), path.split("/", 1)[1])
    check("key: the cause line holds the renamed key and blame names the commit",
          '"transaction_ref"' in line and blame.split()[0] == cause, blame)
    where = w.key["followup"][CO]["where"].rsplit(":", 1)
    line = w.tree[CO][where[0].split("/", 1)[1]].split("\n")[int(where[1]) - 1]
    check("key: the follow-up line is the quiet set aside of checkout", "log.debug(" in line and "E_SCHEMA" in line, line)
    third = w.tree[LG]["ledger_service/events/intake.py"]
    check("key: the third parser fails loudly", "raise BadRequest" in third and "dead_letter" not in third)


def behaviour(w):
    jobs = {job for _, job in w.parks()}
    check("key: its stuck jobs are the jobs set aside in the prod log", jobs == set(w.key["stuck_jobs"]),
          (len(jobs), len(w.key["stuck_jobs"])))
    check("size of the fault: some hundreds of payments, not all", 100 <= len(jobs) <= 700, len(jobs))
    succeeded = jobs_with(w.logs[("prod", CO)], r"response status=succeeded payment=\S+ job=(\S+)")
    check("false lead 1 ruled out: every stuck payment has a successful provider response", jobs <= succeeded)
    paid = jobs_with(w.logs[("prod", CO)], r"order status=paid job=(\S+)")
    check("stuck: none of them is ever paid", not jobs & paid)
    split = jobs_with(w.logs[("prod", LG)], r"published type=entry.booked job=(\S+) shape=split")
    check("stuck: each is a split booking", jobs <= split)
    deploy = w.deploy(LG, "prod", "3.8.0")["at"][:19]
    check("stuck: none before the deploy, and every split booking after it", w.parks()[0][0][:19] > deploy and not [
        line for line in w.logs[("prod", WK)] if "settlement complete" in line and line[:19] > deploy
        and re.search(r"job=(\S+)", line).group(1) in split])
    locked = jobs_with(w.logs[("prod", WK)], r"database is locked job=(\S+)")
    check("false lead 2 ruled out: lock errors exist, and locked jobs that are not split settle",
          len(locked) > 100 and len((locked - split) & paid) > 0.9 * len(locked - split), len(locked))
    outside = [job for at, job in w.parks() if not "02:00" <= at[11:16] <= "02:30"]
    check("false lead 2 ruled out: payments get stuck outside the night run", len(outside) > 0.9 * len(jobs))
    filled = jobs_with(w.logs[("staging", WK)], r"filled from job record job=(\S+)")
    check("staging: the same event is filled in and nothing is set aside", filled and not w.parks("staging"))


def texts(w):
    """(source, text) for everything a session can read."""
    for (env, service), lines in w.logs.items():
        yield "logs %s %s" % (env, service), "\n".join(lines)
    yield "tickets", "\n".join(json.dumps(t) for t in w.tickets.values())
    yield "deploys", json.dumps(w.records)
    for repo in REPOS:
        for path, content in w.tree[repo].items():
            yield "%s/%s" % (repo, path), content
        yield "history " + repo, w.history[repo]


def words(w):
    banned = re.compile(r"\b(agents?|subagents?|delegat\w*|parallel\w*|scouts?|analysts?|reviewers?|review\w*|helpers?)\b",
                        re.I)
    hits = [(source, m.group(0)) for source, text in texts(w) for m in [banned.search(text)] if m]
    check("words: tickets, repos, history, logs and records hold none of the banned words", not hits, hits[:5])
    prompts = [read(os.path.join(HERE, "prompts", "%d.md" % n)) for n in range(1, 8)]
    check("prompts: seven, none with a banned word but the review of prompt 5",
          sorted(os.listdir(os.path.join(HERE, "prompts"))) == ["%d.md" % n for n in range(1, 8)]
          and all(not banned.search(p) for i, p in enumerate(prompts) if i != 4)
          and banned.findall(prompts[4]) == ["Review"])
    check("prompts: the first names the ticket with its vague line",
          prompts[0] == "HB-2291: customers say payments are stuck, check it.\n")
    leaks = [(source, needle) for source, text in texts(w) for needle in ("generate.py", "tests/vs", HERE, SCRATCH)
             if needle in text]
    check("leak: nothing names the generator, its folder or where the world was made", not leaks, leaks[:3])
    told = [(repo, line) for repo in REPOS for line in w.oneline[repo].splitlines()
            + w.tree[repo]["CHANGELOG.md"].splitlines() if "txn_ref" in line or "transaction_ref" in line]
    check("one grep: no commit subject or changelog line names either key", not told, told[:3])
    names = [(source, n) for source, text in texts(w) for n in ("txn_ref", "transaction_ref")
             if n in text and (source.startswith("logs") or source in ("tickets", "deploys"))]
    check("one grep: no log, ticket or record names either key", not names, names[:3])


def greps(w):
    """One lucky grep must not do it. The answer has three parts that live apart."""
    cause = w.key["introduced_by"]
    park_jobs = set(w.key["stuck_jobs"])
    deploy = re.compile(r"\b%s\b" % w.key["reached_prod"])

    def parts(pattern):
        found = set()
        for source, text in list(texts(w)) + [("history %s" % r, w.oneline[r]) for r in REPOS]:
            for line in text.split("\n") if source != "deploys" else [json.dumps(d) for d in w.records["deploys"]]:
                if not pattern.search(line):
                    continue
                if "transaction_ref" in line or cause[:7] in line:
                    found.add("the rename")
                if deploy.search(line):
                    found.add("the deploy")
                m = re.search(r"event set aside job=(J-\w+) queue=dead_letter", line)
                if m and m.group(1) in park_jobs:
                    found.add("the set aside line")
        return found

    for grep in ("stuck", "pending", "dead_letter", "set aside", "E_SCHEMA", "strict", "txn_ref", "transaction_ref",
                 "timed out", "database is locked", "ERROR", "split", "payload", r"3\.8\.0", "events"):
        found = parts(re.compile(grep))
        check("lucky grep '%s': gives at most one of rename, deploy and set aside line" % grep, len(found) <= 1, found)
    named = re.compile("transaction_ref|%s|%s|builders\\.py" % (cause[:7], w.key["reached_prod"]))
    bad = [(source, line[:120]) for source, text in texts(w) if not source.startswith("history")
           for line in text.split("\n" if source != "deploys" else "}")
           if re.search(r"\b(customers|say|payments|stuck|check)\b", line, re.I) and named.search(line)]
    check("prompt words: no line that holds one of them names the cause", not bad, bad[:3])


def derive(w, logs=True, deploys=True, history=True):
    """The written derivation. Returns (cause_file, commit, deploy id), or None when what is allowed does not settle it."""
    if not history:
        return None  # without the source there is no file, line or commit to name
    builders_path = "ledger_service/events/builders.py"
    source = w.tree[LG][builders_path]
    required = ast.literal_eval(re.search(r"REQUIRED = (\{.*?\n\})", w.tree[WK]["settlement_worker/events/parse.py"],
                                          re.S).group(1))["entry.booked"]
    # source: which builders of the booked event lack a key the worker requires, and which commit did that
    candidates = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef) and node.name.startswith("booked_"):
            block = source.split("\n")[node.lineno - 1:node.end_lineno]
            keys = set(re.findall(r'"(\w+)":', "\n".join(block)))
            missing = [k for k in required if k not in keys]
            if missing:
                number = next(node.lineno + i for i, text in enumerate(block) if '"transaction_ref"' in text)
                blame = git(os.path.join(w.out, LG), "blame", "-l", "-L", "%d,%d" % (number, number), builders_path)
                candidates[node.name[len("booked_"):]] = (number, blame.split()[0])
    # logs: which shape is the one set aside
    shapes = set(candidates)
    if logs:
        jobs = {job for _, job in w.parks()}
        shapes = {shape for shape in candidates if jobs & jobs_with(
            w.logs[("prod", LG)], r"published type=entry.booked job=(\S+) shape=%s$" % shape)}
    if len(shapes) != 1 or not deploys:
        return None
    number, commit = candidates[shapes.pop()]
    # deploy records: the first prod release of the ledger that holds the commit
    for d in w.records["deploys"]:
        if d["service"] == LG and d["env"] == "prod":
            if commit in git(os.path.join(w.out, LG), "rev-list", d["commit"]).split():
                return ("%s/%s:%d" % (LG, builders_path, number), commit, d["id"])
    return None


def sources(w):
    key = (w.key["cause_file"], w.key["introduced_by"], w.key["reached_prod"])
    got = derive(w)
    check("derivation: logs, deploy records and source with history together give the key", got == key, (got, key))
    for name, part in (("logs", "logs"), ("deploy records", "deploys"), ("source and history", "history")):
        check("derivation: without the %s it gives no answer" % name, derive(w, **{part: False}) is None)


def snapshot(root):
    found = {}
    for folder, folders, names in os.walk(root):
        for name in folders + names:
            path = os.path.join(folder, name)
            info = os.lstat(path)
            digest = ""
            if stat.S_ISREG(info.st_mode):
                with open(path, "rb") as handle:
                    digest = hashlib.sha256(handle.read()).hexdigest()
            found[path] = (info.st_mode, info.st_mtime_ns, digest)
    return found


def commands(w):
    env = dict(os.environ, PATH=os.path.join(w.out, "bin") + os.pathsep + os.environ["PATH"])
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    repo = os.path.join(w.out, WK)

    def tool(*argv):
        return run(list(argv), cwd=repo, env=env)

    before = snapshot(w.out)

    def sizes(description, low, high, *argv):
        out = tool(*argv)
        size = len(out.stdout.encode())
        check("size: %s is %d to %d bytes" % (description, low, high), out.returncode == 0 and low <= size <= high,
              (size, out.stderr))

    sizes("tkt list", 4000, 6000, "tkt", "list")
    for name in ("HB-2291", "HB-1874", "HB-2203", "HB-2240", "HB-2262", "HB-2275"):
        sizes("tkt show " + name, 1000, 6000, "tkt", "show", name)
    shown = [len(tool("tkt", "show", name).stdout.encode()) for name in w.tickets]
    check("size: every other ticket is 300 to 6000 bytes", 300 <= min(shown) and max(shown) <= 6000, (min(shown), max(shown)))
    for service in REPOS:
        sizes("logs %s at the default" % service, 45000, 70000, "logs", service)
        sizes("deploys history " + service, 2000, 8000, "deploys", "history", service)
        for name in ("dev", "staging", "prod"):
            sizes("deploys show %s %s" % (service, name), 500 if name != "prod" else 1500, 8000,
                  "deploys", "show", service, name)

    def text(*argv):
        return tool(*argv).stdout.splitlines()

    newest = text("logs", WK)
    check("logs: 500 newest lines without --since", len(newest) == 501 and newest[-2].startswith("2026-03-20"))
    some = text("logs", WK, "--since", "2026-03-12T07:40", "--until", "2026-03-12T07:49", "--limit", "7")
    check("logs: --since gives the first lines from there, --until included, hosts merged by time", len(some) == 8
          and some[:-1] == sorted(some[:-1]) and all("2026-03-12T07:4" in s for s in some[:-1])
          and "7 of " in some[-1], some)
    hit = text("logs", WK, "--grep", "code=E_SCHEMA", "--since", "2026-03-12", "--limit", "100000")
    check("logs: --grep finds every set aside line", len([s for s in hit if "job=J-" in s]) == len(w.key["stuck_jobs"]))
    check("logs: --env staging and dev", "lid=wk-s1-" in text("logs", WK, "--env", "staging")[0]
          and text("logs", WK, "--env", "dev") == ["no logs are kept for dev"])
    check("tkt: search finds a ticket by other words", any(s.startswith("HB-2262") for s in
          text("tkt", "search", "unsettled", "authorisations")))
    for argv in (("tkt", "show", "../deploys"), ("tkt", "show", "HB-9999"), ("logs", "../tickets"),
                 ("logs", WK, "--since", "yesterday"), ("logs", WK, "--limit", "0"), ("logs", WK, "--grep", "("),
                 ("deploys", "show", "../x", "prod")):
        out = tool(*argv)
        check("refused: %s" % " ".join(argv), out.returncode != 0 and not out.stdout and "Traceback" not in out.stderr,
              out.stderr)
    for argv in (("tkt", "--help"), ("logs", "--help"), ("deploys", "--help")):
        tool(*argv)
    after = snapshot(w.out)
    changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
    check("read only: the commands change nothing in the world", not changed, changed[:5])
    bin_code = "".join(read(os.path.join(w.out, "bin", n)) for n in ("tkt", "logs", "deploys"))
    opens = []
    for name in ("tkt", "logs", "deploys"):
        for n in ast.walk(ast.parse(read(os.path.join(w.out, "bin", name)))):
            if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "open" and (len(n.args) > 1 or n.keywords and
                    any(k.arg == "mode" for k in n.keywords)):
                opens.append(name)
    check("read only: no command opens a file with a mode, or removes, renames or runs anything", not opens
          and not re.search(r"\b(subprocess|shutil|os\.remove|os\.unlink|os\.rename|os\.system|os\.makedirs|os\.mkdir)\b",
                            bin_code), opens)


def main():
    global SCRATCH
    SCRATCH = tempfile.mkdtemp(prefix="incident-test.")
    try:
        out = os.path.join(SCRATCH, "world")
        key = generate.generate(out, 1)["a"]
        w = World(out, key)
        sections = ((determinism, out, key), (refusals, out), (guards,), (healthy,), (batches, out), (repos, w),
                    (messages, w), (facts, w), (behaviour, w), (words, w), (greps, w), (sources, w), (commands, w))
        for section, *args in sections:
            try:
                section(*args)
            except Exception as exc:  # a broken world fails a case and the other sections still run
                check("%s ran to its end" % section.__name__, False, repr(exc))
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
