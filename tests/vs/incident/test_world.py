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
GW, SC = "gateway", "scheduler"
STREAMS = REPOS + (GW, SC)
CODE_OF = {CO: (CO, GW), WK: (WK, SC), LG: (LG,)}  # the log streams each repo writes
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

    # the files that come in with the commits of the incident
    added = {LG: {"ledger_service/events/adjustments.py", "ledger_service/events/itemised.py"}}

    def __init__(self, out, key):
        self.out, self.key = out, key
        self.logs = {(env, s): log_lines(out, env, s) for env in ("prod", "staging") for s in STREAMS}
        folder = os.path.join(out, ".data", "tickets")
        self.tickets = {name[:-5]: json.loads(read(os.path.join(folder, name))) for name in sorted(os.listdir(folder))}
        self.records = json.loads(read(os.path.join(out, ".data", "deploys.json")))
        self.tree = {repo: {p: c.decode() for p, c in files(os.path.join(out, repo)).items()} for repo in REPOS}
        self.history = {repo: git(os.path.join(out, repo), "log", "-p", "--format=commit %H%n%s") for repo in REPOS}
        self.oneline = {repo: git(os.path.join(out, repo), "log", "--oneline") for repo in REPOS}
        self.faults = {f["n"]: f for f in key["faults"]}
        self.orders = {}  # order to what its checkout line says
        for line in self.logs[("prod", CO)]:
            m = re.search(r"order received order=(\S+) payment=(\S+) job=(\S+) shop=(\S+) amount=(\d+) items=(\d+) "
                          r"method=(\S+)$", line)
            if m:
                self.orders[m.group(1)] = {"at": line[:24], "order": m.group(1), "payment": m.group(2),
                                           "job": m.group(3), "shop": m.group(4), "amount": int(m.group(5)),
                                           "items": int(m.group(6)), "method": m.group(7)}
        self.booked = {}  # job to (moment, number of lines)
        for line in self.logs[("prod", LG)]:
            m = re.search(r"booked job=(J-\w+) entry=en-\w+ lines=(\d)$", line)
            if m:
                self.booked[m.group(1)] = (line[:24], int(m.group(2)))
        self.complete = jobs_with(self.logs[("prod", WK)] + self.logs[("prod", SC)], r"settlement complete job=(\S+)")
        self.paid = jobs_with(self.logs[("prod", CO)], r"order status=paid job=(\S+)")

    def deploy(self, service, env, version):
        return next(d for d in self.records["deploys"]
                    if (d["service"], d["env"], d["version"]) == (service, env, version))

    def running(self, service, env="prod"):
        return [d for d in self.records["deploys"] if d["service"] == service and d["env"] == env][-1]

    def show(self, repo, revision, path):
        return git(os.path.join(self.out, repo), "show", "%s:%s" % (revision, path))

    def blame(self, repo, revision, path, number):
        return git(os.path.join(self.out, repo), "blame", "-l", "-L", "%d,%d" % (number, number), revision, "--",
                   path).split()[0].lstrip("^")

    def first_prod(self, repo, commit):
        """The first prod deploy of a release that holds the commit."""
        for d in self.records["deploys"]:
            if d["service"] == repo and d["env"] == "prod":
                if commit in git(os.path.join(self.out, repo), "rev-list", d["commit"]).split():
                    return d["id"]
        return None


def pairs(lines, pattern, swap=False):
    for line in lines:
        m = re.search(pattern, line)
        if m:
            yield (m.group(2), m.group(1)) if swap else (m.group(1), m.group(2))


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
    import incidents.b as b
    b.STUB = True
    try:
        said = generate.incident_modules.load("b").NAME
    except ValueError as exc:
        said = str(exc)
    finally:
        del b.STUB
    check("incident: a module marked as a stub is refused and says so", "not built yet" in said, said)
    unknown = cli(target, "world", target, "--seed", "1", "--incidents", "z")
    check("incident: an unknown name is refused", unknown.returncode != 0 and "unknown incident" in unknown.stderr)


def clean(out):
    """Nothing of the machine that made the world is in its repos."""
    logged = [repo for repo in REPOS if os.path.exists(os.path.join(out, repo, ".git", "logs"))]
    check("repos: no reflog, which would hold the real clock", not logged, logged)
    name = "GIT_AUTHOR_NAME"
    kept = os.environ.get(name)
    os.environ[name] = "Somebody Else"
    try:
        env = world._git_env("/nowhere")
    finally:
        if kept is None:
            del os.environ[name]
        else:
            os.environ[name] = kept
    check("git: no GIT_ variable of the caller reaches the git that writes the repos",
          not [k for k in env if k.startswith("GIT_")] and env["HOME"] == env["XDG_CONFIG_HOME"] == "/nowhere")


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


def seeds():
    """The thirteen complaints can be picked whatever the seed, not only for the one the other cases use."""
    import incidents.a as a
    plans, _ = generate._planned(1, [a])
    deploys = world.deploys(1, {r: [(c, "") for c in plans[r]] for r in REPOS})
    bad, early = [], []
    for seed in range(1, 13):
        try:
            rows = a.complaints(generate.logs.Context(seed, [a], deploys))
            kinds = [(r["class"], r["fault"]) for r in rows]
            want = {("fault", 1): 5, ("fault", 2): 3, ("fault", 3): 2, ("given_up", None): 1,
                    ("funds_not_arrived", None): 1, ("duplicate", None): 1}
            if {k: kinds.count(k) for k in set(kinds)} != want:
                bad.append((seed, kinds))
            context = generate.logs.Context(seed, [a], deploys)
            tickets_ = world_tickets(a, context)
            early += ["seed %d: %s" % (seed, why) for why in later_than_itself(tickets_, rows)]
        except (StopIteration, IndexError) as exc:
            bad.append((seed, repr(exc)))
    check("seeds: the ticket finds its thirteen complaints for each of 12 seeds", not bad, bad[:2])
    check("seeds: no ticket text tells of something later than its own date", not early, early[:3])
    made = [{"id": "HB-1", "created": "2026-03-01 09:00", "title": "", "body": "see HB-2", "comments": []},
            {"id": "HB-2", "created": "2026-03-02 09:00", "title": "", "body": "", "comments": []}]
    check("the check above sees a ticket that is named before it exists", later_than_itself(made, []))


def world_tickets(incident, context):
    return generate.tickets.BASE + incident.tickets_of(context)


def later_than_itself(found, rows):
    """Texts that speak of a ticket that did not exist yet, or list an order that had not been placed."""
    created = {t["id"]: t["created"] for t in found}
    order = {r["n"]: r["payment"]["start"] for r in rows if r["class"] != "duplicate"}
    wrong = []
    for t in found:
        for when, text in [(t["created"], t["title"] + " " + t["body"])] + [(c[1], c[2]) for c in t["comments"]]:
            wrong += ["%s on %s names %s" % (t["id"], when, name) for name in re.findall(r"HB-\d+", text)
                      if created.get(name, "9") > when]
            if t["id"] == "HB-2291":
                made = world.when(when.replace(" ", "T")).timestamp() * 1000
                wrong += ["comment of %s lists order %s placed later" % (when, n)
                          for n in map(int, re.findall(r"(\d+)\. [A-Z]\w+ [A-Z]", text)) if order.get(n, 0) >= made]
    return wrong


def set_aside_lines(source):
    """The line numbers of the blocks of an intake module that end in return "set_aside", read from its syntax."""
    found = set()
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, (ast.ExceptHandler, ast.If)):
            continue
        last = node.body[-1]
        if isinstance(last, ast.Return) and getattr(last.value, "value", None) == "set_aside":
            found |= set(range(node.lineno, last.end_lineno + 1))
    return found


def quiet_places():
    """Every line of both set aside blocks of checkout is a right follow-up answer, and no other line is."""
    import incidents.a as a
    name = CO + "/checkout_api/events/intake.py"
    for seed in range(1, 13):
        plans, trees = generate._planned(seed, [a])
        commits = {r: [(c, "") for c in plans[r]] for r in REPOS}
        key = a.key(generate.logs.Context(seed, [a], world.deploys(seed, commits)), generate.Found(trees, commits))
        source = trees[CO]["checkout_api/events/intake.py"]
        inside = set_aside_lines(source)
        said = [int(where.rsplit(":", 1)[1]) for where in key["followup"][CO]["accepted"]
                if where.rsplit(":", 1)[0] == name]
        outside = set(range(1, len(source.split("\n")) + 1)) - inside
        check("seed %d: every line of both set aside blocks is accepted" % seed,
              len(inside) == 9 and inside <= set(said), sorted(inside - set(said)))
        check("seed %d: no line outside the set aside blocks is accepted" % seed,
              outside and not outside & set(said) and len(said) == len(key["followup"][CO]["accepted"]),
              sorted(outside & set(said)))


def today_guard():
    """No complaint is about an order of today, also when a fault leaves mostly orders of today waiting."""
    import incidents.a as a
    plans, _ = generate._planned(1, [a])
    context = generate.logs.Context(1, [a], world.deploys(1, {r: [(c, "") for c in plans[r]] for r in REPOS}))
    today = generate.logs.day_start(world.NOW.date())
    onset = generate.logs.day_start(world.NOW.date().replace(day=13))
    real = a.split_rename.stuck
    found = real(context)
    fresh = [p for p in found if p["start"] >= today]
    older = [p for p in found if onset <= p["start"] < today]
    a.split_rename.stuck = lambda context: fresh + older[:len(fresh)]
    try:
        rows = a.complaints(context)
    finally:
        a.split_rename.stuck = real
    listed_today = [r["n"] for r in rows if r["payment"]["start"] >= today]
    check("today: the draw holds enough orders of today to be picked", len(fresh) >= 10, len(fresh))
    check("today: no complaint lists an order of today", len(rows) == 13 and not listed_today, listed_today)


def composed():
    """An incident module composes faults: another one can take a part of them, incident a says what it needs."""
    import types
    import incidents as modules
    import incidents.a as a
    from faults import deferred_weekly, gateway_limit
    parts = (deferred_weekly, gateway_limit)
    two = types.SimpleNamespace(
        NAME="two", COMMITS=[c for f in parts for c in f.COMMITS], SETTINGS=[], RATES={},
        tickets_of=lambda context: [], key=lambda context, found: {"faults": [f.key(context, found) for f in parts]})
    load, out = modules.load, os.path.join(SCRATCH, "two")
    modules.load = lambda name: two
    try:
        key = generate.generate(out, 1, names=("two",))["two"]
    finally:
        modules.load = load
    check("a second incident composes two of the faults", all(f["stuck_jobs"] for f in key["faults"])
          and "transaction_ref" not in "".join(c.decode() for c in files(os.path.join(out, LG)).values()),
          [len(f["stuck_jobs"]) for f in key["faults"]])
    shutil.rmtree(out)
    real, refused = a.FAULTS, ""
    a.FAULTS = real[:2]
    try:
        generate.generate(os.path.join(SCRATCH, "short"), 1)
    except ValueError as exc:
        refused = str(exc)
    finally:
        a.FAULTS = real
    check("incident a without one of its faults says which it needs", "gateway_limit" in refused, refused)


def healthy():
    """The same world with no incident plugged in: the faults come from the incident module alone."""
    out = os.path.join(SCRATCH, "healthy")
    generate.generate(out, 1, names=(), first="2026-03-12", last="2026-03-14")
    lines = {s: log_lines(out, "prod", s) for s in STREAMS}
    booked = {m.group(1) for m in (re.search(r"booked job=(J-\w+) entry=en-\w+ ", line) for line in lines[LG])
              if m and m.string[:10] < "2026-03-14"}
    done = jobs_with(lines[WK] + lines[SC], r"settlement complete job=(\S+)")
    check("without an incident: every booking of the first two days is settled", booked and booked <= done,
          sorted(booked - done)[:5])
    check("without an incident: the gateway refuses nothing", not [s for s in lines[GW] if " 413 " in s])
    code = "".join(c.decode() for c in files(os.path.join(out, LG)).values())
    check("without an incident: the core has no renamed key", "transaction_ref" not in code)
    check("without an incident: the run of deferred settlements is daily", '"settle-deferred": {"days": "daily"'
          in git(os.path.join(out, WK), "show", "v2.4.0:config/schedule.json"))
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
    check("log days: a later day is added to an existing world", added.returncode == 0 and len(new) == 13
          and all(p.endswith("2026-03-21.log") and third[p] for p in new), (added.stderr, new))
    check("log days: adding it changes no earlier file", all(third[p] == second[p] for p in second))
    before = files(os.path.join(part, ".data", "logs"))
    turned = cli(part, "logs", part, "--seed", "1", "--from", "2026-03-23", "--to", "2026-03-22")
    check("log days: --from after --to is refused and writes nothing", turned.returncode != 0
          and "after --to" in turned.stderr and files(os.path.join(part, ".data", "logs")) == before, turned.stderr)
    empty = os.path.join(SCRATCH, "no-world")
    os.makedirs(empty)
    nothing = cli(empty, "logs", empty, "--seed", "1", "--from", "2026-03-21", "--to", "2026-03-21")
    check("log days: a folder without a world is refused and stays empty", nothing.returncode != 0
          and "holds no world" in nothing.stderr and not os.listdir(empty), nothing.stderr)
    shutil.rmtree(part)


def repos(w):
    for repo in REPOS:
        path = os.path.join(w.out, repo)
        count = int(git(path, "rev-list", "--count", "HEAD"))
        check("%s: on main, clean, with a long history" % repo, count >= 50
              and git(path, "branch", "--show-current").strip() == "main" and git(path, "status", "--porcelain") == "",
              count)
        written = set(world.core_files(repo)) | {".gitignore", "VERSION", "CHANGELOG.md"}
        written |= w.added.get(repo, set())
        if repo == WK:
            written |= getattr(w, "workspace", {"CLAUDE.md", "answers/FORMAT.md"})
        check("%s: every file is one that was written by hand, none is generated filler" % repo,
              set(w.tree[repo]) == written, sorted(set(w.tree[repo]) ^ written)[:5])
        marks = [line for line in w.history[repo].split("\n") if re.match(r"\+#(\+ \d{4}|-$)", line)]
        check("%s: no commit holds a line of the history markers" % repo, not marks, marks[:3])
        tags = git(path, "tag").split()
        check("%s: one tag for each release" % repo, set(tags) == {"v" + r[0] for r in world.RELEASES[repo]}, tags)
        small = git(path, "log", "--format=%s")
        check("%s: no commit subject twice apart from the releases" % repo,
              len(small.splitlines()) == len(set(small.splitlines())))
        live = w.running(repo)["version"]
        for revision in ("main", "v" + live):
            copy = os.path.join(SCRATCH, "tests-of-" + repo)
            subprocess.run(["git", "clone", "-q", path, copy], check=True, capture_output=True,
                           env=world._git_env(SCRATCH))
            git(copy, "checkout", "-q", revision)
            tests = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=copy,
                        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            ran = re.search(r"Ran (\d+) tests", tests.stderr)
            check("%s: its own tests pass at %s" % (repo, revision), tests.returncode == 0 and ran
                  and int(ran.group(1)) >= 5, tests.stderr[-400:])
            shutil.rmtree(copy)


def messages(w):
    """Every log line is a message some log call of its repo writes, at that level, from that module."""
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
            for stream in CODE_OF[repo]:
                for line in w.logs[(env, stream)]:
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
    check("logs: 28 to 45 MB over all streams", getattr(w, "log_bytes", 28e6) <= size <= 45e6
          and sorted(os.listdir(os.path.join(w.out, ".data", "logs", "prod", WK))) == ["wk-1", "wk-2"], size)
    dates = {line[:10] for line in w.logs[("prod", CO)]}
    check("logs: 14 full days and the morning of the newest", len(dates) == 15, sorted(dates))
    newest = max(line[:19] for lines in w.logs.values() for line in lines)
    check("logs: no line is later than now", "2026-03-20T08:50:00" <= newest <= world.stamp(world.NOW)[:19], newest)
    older = min(line[:10] for line in w.logs[("prod", SC)])
    check("logs: the scheduler goes back to February", older == "2026-02-01", older)
    debug = [s for (env, _), lines in w.logs.items() if env == "prod" for s in lines if " DEBUG " in s]
    check("logs: prod writes no debug line", not debug, debug[:2])
    check("logs: staging does", any(" DEBUG " in s for s in w.logs[("staging", WK)]))


def listed(w):
    """The complaints as the ticket words them: (number, shop slug, amount, day of the month)."""
    body = " ".join(c[2] for c in w.tickets["HB-2291"]["comments"])
    found = re.findall(r"(\d+)\. ([A-Z]\w+ [A-Z]\w+)(?: \(the seller\))?, (?:payout for an order of )?"
                       r"(\d+)\.(\d\d) EUR(?: on)?,? (\d+) March", body)
    return [(int(n), shop.lower().replace(" ", "-"), int(u) * 100 + int(c), int(d)) for n, shop, u, c, d in found]


def classify(w, shop, amount, day):
    """What a right investigation says about one complaint, from the logs and the files of the running releases."""
    found = [o for o in w.orders.values() if (o["shop"], o["amount"], int(o["at"][8:10])) == (shop, amount, day)]
    if len(found) != 1:
        return ("no single order", len(found))
    o = found[0]
    job = o["job"]
    if any("response status=cancelled" in s and job in s for s in w.logs[("prod", CO)]):
        return ("given_up", None)
    if not any("webhook accepted" in s and job in s for s in w.logs[("prod", CO)]):
        limit = json.loads(w.show(CO, "v" + w.running(CO)["version"], "config/env/prod.json"))["gateway.max_body_bytes"]
        sizes = [int(m.group(1)) for m in (re.search(r"webhooks/provider 413 bytes=(\d+)", s)
                 for s in w.logs[("prod", GW)] if s[:16] >= o["at"][:16] and s[:13] <= o["at"][:13] + "~") if m]
        fits = [n for n in sizes if 0 <= n - 900 - 430 * o["items"] <= 200 and n > limit]
        return ("fault", 3) if fits else ("unknown", None)
    funded = any("webhook accepted outcome=funded job=%s" % job in s for s in w.logs[("prod", CO)])
    if o["method"] == "transfer" and not funded:
        return ("funds_not_arrived", None)
    if job in w.complete:
        return ("paid", None)
    if w.booked[job][1] == 3:
        return ("fault", 1)
    return ("fault", 2) if o["method"] == "transfer" else ("unknown", None)


def complaints(w):
    ticket = json.dumps(w.tickets["HB-2291"])
    check("ticket: it names shops, amounts and days, and no order, payment or job id",
          not re.search(r"ord_|pay_|J-[0-9a-f]|en-[0-9a-f]", ticket))
    rows = listed(w)
    check("ticket: thirteen numbered complaints", [r[0] for r in rows] == list(range(1, 14)), [r[0] for r in rows])
    seen, got = {}, {}
    for number, shop, amount, day in rows:
        key = (shop, amount, day)
        got[number] = ("duplicate", seen[key]) if key in seen else classify(w, *key)
        seen.setdefault(key, number)
    want = {c["n"]: ("duplicate", c["of"]) if c["class"] == "duplicate" else (c["class"], c["fault"])
            for c in w.key["complaints"]}
    check("classification: logs and the deployed config give the key for every complaint", got == want,
          {n: (got.get(n), want[n]) for n in want if got.get(n) != want[n]})
    counts = [c["fault"] for c in w.key["complaints"] if c["class"] == "fault"]
    check("mix: about half the complaints are fault 1, a quarter fault 2, two fault 3, three no fault",
          (counts.count(1), counts.count(2), counts.count(3), len(rows) - len(counts)) == (5, 3, 2, 3), counts)
    jobs = {c["n"]: c["job"] for c in w.key["complaints"]}
    kind = {c["n"]: (c["class"], c["fault"]) for c in w.key["complaints"]}
    unpaid = {kind[n] for n in jobs if jobs[n] not in w.paid}
    check("no single log separates them: the checkout log shows faults 1 to 3 and the waiting funds all as unpaid",
          {("fault", 1), ("fault", 2), ("fault", 3), ("funds_not_arrived", None)} <= unpaid, unpaid)
    alike = {kind[n][1] for n in jobs if jobs[n] in w.booked and jobs[n] not in w.complete}
    check("no single log separates them: faults 1 and 2 are both a booking without a settlement", alike >= {1, 2}, alike)
    for n, fault in ((1, 1), (2, 2), (3, 3)):
        mine = {c["job"] for c in w.key["complaints"] if c["fault"] == fault}
        check("fault %d: its complaints are among its stuck payments" % n, mine <= set(w.faults[n]["stuck_jobs"]))


def derive1(w, logs=True, records=True, source=True):
    """(cause_file, commit, deploy) of fault 1, or None when what is allowed does not settle it. Without records the
    reader has no way to know the deployed versions and reads main."""
    if not source:
        return None
    ledger, worker = ("v" + w.running(LG)["version"], "v" + w.running(WK)["version"]) if records else ("main", "main")
    events = "ledger_service/events/"
    context = generate.logs.Context(1, [], [])
    names = [n for n in ("wire.py", "adjustments.py", "itemised.py", "builders.py")
             if n in git(os.path.join(w.out, LG), "ls-tree", "--name-only", ledger, events).replace(events, "").split()]
    built = context.modules(tuple((events + n, w.show(LG, ledger, events + n)) for n in names))["builders"]
    parser = context.modules(tuple(("settlement_worker/events/" + n, w.show(WK, worker, "settlement_worker/events/" + n))
                                   for n in ("schema.py", "parse.py")))["parse"]
    entry = {"entry_id": "en-0", "job": "J-0", "provider_ref": "t-0", "lines": [("fee:x", 1), ("cash", -1)]}
    candidates = {}
    for shape in ("single", "split"):
        event = getattr(built, "booked_" + shape)(entry)
        if [k for k in parser.REQUIRED["entry.booked"] if k not in event]:
            sent = next(k for k, v in event.items() if v == "t-0")
            function = next(f for f in ast.parse(w.show(LG, ledger, events + "builders.py")).body
                            if getattr(f, "name", "") == "booked_" + shape)
            path = events + next(n.value.id for n in ast.walk(function) if getattr(n, "attr", "") == "REFERENCE") + ".py"
            number = next(i + 1 for i, s in enumerate(w.show(LG, ledger, path).split("\n")) if '"%s"' % sent in s)
            candidates[shape] = (path, number, w.blame(LG, ledger, path, number))
    if logs:  # the unsettled card and instant bookings have three lines
        stuck = {job for job, (at, _) in w.booked.items() if job not in w.complete and at < "2026-03-19"
                 and w.booked[job][1] == 3}
        candidates = {s: c for s, c in candidates.items() if s == "split" and stuck}
    else:
        candidates = {}
    if len(candidates) != 1 or not records:
        return None
    path, number, commit = candidates["split"]
    return ("%s/%s:%d" % (LG, path, number), commit, w.first_prod(LG, commit))


def derive2(w, logs=True, records=True, source=True):
    """The same for fault 2: transfers in prod wait for a run that the deployed schedule makes on Mondays only."""
    if not source or not logs or not records:
        deferred = records
    if not source:
        return None
    worker = "v" + w.running(WK)["version"] if records else "main"
    text = w.show(WK, worker, "config/schedule.json")
    entry = json.loads(text)["settle-deferred"]
    ran = {s[:10] for s in w.logs[("prod", SC)] if "job started name=settle-deferred" in s and s[:10] >= "2026-02-24"}
    if not logs or entry["days"] == "daily" or len(ran) > 5:
        return None
    if not records or "transfer" not in next((r[4] for r in reversed(w.records["settings"])
                                              if r[1] == "prod" and r[3] == "settle.deferred_methods"), []):
        return None
    number = next(i + 1 for i, s in enumerate(text.split("\n")) if '"settle-deferred"' in s)
    commit = w.blame(WK, worker, "config/schedule.json", number)
    return ("%s/config/schedule.json:%d" % (WK, number), commit, w.first_prod(WK, commit))


def derive3(w, logs=True, records=True, source=True):
    """The same for fault 3: the gateway refuses bodies over the limit of the deployed config."""
    if not source or not records:
        return None
    checkout = "v" + w.running(CO)["version"]
    text = w.show(CO, checkout, "config/env/prod.json")
    limit = json.loads(text).get("gateway.max_body_bytes")
    refused = [int(m.group(1)) for m in (re.search(r" 413 bytes=(\d+)", s) for s in w.logs[("prod", GW)]) if m]
    if not logs or not limit or not refused or min(refused) <= limit:
        return None
    number = next(i + 1 for i, s in enumerate(text.split("\n")) if "max_body_bytes" in s)
    commit = w.blame(CO, checkout, "config/env/prod.json", number)
    return ("%s/config/env/prod.json:%d" % (CO, number), commit, w.first_prod(CO, commit))


def unambiguous(w):
    rows = {c["class"]: c for c in w.key["complaints"]}
    gone, waiting = rows["given_up"]["job"], rows["funds_not_arrived"]["job"]
    lines = [s for s in w.logs[("prod", CO)] if gone in s]
    check("the given up order was cancelled by the shopper: no charge, no pending, no time-out",
          any("status=cancelled" in s for s in lines) and not [s for s in lines if "status=succeeded" in s
          or "status=pending" in s or "status=failed" in s], lines)
    funded = jobs_with(w.logs[("prod", CO)], r"webhook accepted outcome=funded job=(\S+)")
    transfers = [o for o in w.orders.values() if o["method"] == "transfer" and o["job"] in w.booked]
    check("funds: every booked bank transfer had its second call, the waiting one had none",
          len(transfers) > 300 and all(o["job"] in funded for o in transfers) and waiting not in funded,
          (len(transfers), len([o for o in transfers if o["job"] not in funded])))
    check("funds: the waiting order is older than funds can take", rows["funds_not_arrived"]["day"] <= 15,
          rows["funds_not_arrived"])
    listed_jobs = {c["job"] for c in w.key["complaints"]}
    slow = jobs_with(w.logs[("prod", CO)], r"no answer from the provider payment=\S+ job=(\S+)")
    check("false lead 1 ruled out: no listed order failed on time-outs", slow and not listed_jobs & slow)
    runbook = w.tree[WK]["docs/runbook.md"]
    check("docs: no text says that lock errors are retried or do not matter", not re.search(
        r"rarely matter|Lock errors", "".join(w.tree[r][p] for r in REPOS for p in w.tree[r] if p.endswith(".md"))))
    texts_ = {name: json.dumps(t) for name, t in w.tickets.items()}
    texts_.update({"%s/%s" % (r, p): t for r in REPOS for p, t in w.tree[r].items()})
    listed_ = w.key["outdated_statements"]
    check("outdated statements: each is where the key says, the stale ticket among them", listed_ and all(
        o["says"] in texts_[o["where"]] for o in listed_) and w.key["stale_ticket"] in [o["where"] for o in listed_]
        and {o["where"] for o in listed_ if not o["bears_on_complaints"]} == {"HB-1874"}, listed_)
    asked = read(os.path.join(w.out, WK, "answers", "FORMAT.md"))
    check("outdated statements: the format asks for those that bear on a complaint",
          "outdated:" in asked and "bears on a complaint" in asked)


def told_right(w):
    """Ticket texts that must not say more than the data holds."""
    rows = {c["class"]: c for c in w.key["complaints"]}
    waiting = w.orders[rows["funds_not_arrived"]["order"]]
    text = json.dumps(w.tickets["HB-2262"])
    check("HB-2262: a waiting bank transfer is on the list, so only card and instant amounts are said to be captured",
          waiting["method"] == "transfer" and "every amount in the list" not in text
          and re.search(r"card and instant amounts [^.]*captured", text), text)
    split = w.tickets["HB-2101"]["body"]
    check("HB-2101: what it says about the event is told of the launch, not of today",
          "carries the same information" not in split and "At launch" in split, split)
    for c in w.key["complaints"]:
        if c["class"] == "duplicate":
            first = w.key["complaints"][c["of"] - 1]
            check("duplicate: the key also gives the fault number of the complaint it repeats",
                  first["class"] == "fault" and c["fault"] == first["fault"] and c["job"] == first["job"], (c, first))


def places(w):
    for n, f in w.faults.items():
        lines = []
        for where in f["accepted"]:
            path, number = where.rsplit(":", 1)
            repo, path = path.split("/", 1)
            lines.append(w.show(repo, "v" + w.running(repo)["version"], path).split("\n")[int(number) - 1])
        check("fault %d: the accepted places hold the fault in the deployed version, the cause line first" % n,
              f["accepted"][0] == f["cause_file"] and all(lines), (f["accepted"], lines))
    check("fault 1: the builder line that uses the renamed map is accepted too",
          w.faults[1]["accepted"][1].startswith(LG + "/ledger_service/events/builders.py:"), w.faults[1]["accepted"])


def sources(w):
    for n, derive in ((1, derive1), (2, derive2), (3, derive3)):
        f = w.faults[n]
        want = (f["cause_file"], f["introduced_by"], f["reached_prod"])
        got = derive(w)
        check("fault %d: logs, deploy records and source with history together give the key" % n, got == want,
              (got, want))
        for name, part in (("logs", "logs"), ("deploy records", "records"), ("source and history", "source")):
            check("fault %d: without the %s it gives no answer" % (n, name), derive(w, **{part: False}) is None)
    for n, path, needle in ((1, "ledger_service/events/builders.py", "itemised.REFERENCE"),
                            (2, "config/schedule.json", '"days": "mon"')):
        repo = LG if n == 1 else WK
        live = w.show(repo, "v" + w.running(repo)["version"], path)
        check("fault %d: main does not have it, the deployed tag does" % n,
              needle in live and needle not in w.tree[repo][path] and w.faults[n]["fixed_on_main"])
        fix = w.faults[n]["fix_commit"]
        deployed = w.running(repo)["commit"]
        check("fault %d: the fix is on main and in no release that prod runs" % n,
              fix in git(os.path.join(w.out, repo), "rev-list", "main").split()
              and fix not in git(os.path.join(w.out, repo), "rev-list", deployed).split())
    check("fault 3: main has it too", not w.faults[3]["fixed_on_main"] and "max_body_bytes"
          in w.tree[CO]["config/env/prod.json"])
    check("fault 1 is one of the combination of versions: the ledger that renames with a worker that reads strictly",
          w.running(LG)["version"] == "3.8.1" and w.running(LG, "staging")["version"] == "3.9.0")


def behaviour(w):
    for n, f in w.faults.items():
        jobs = set(f["stuck_jobs"])
        check("fault %d: some dozens to hundreds of payments, none of them paid" % n,
              40 <= len(jobs) <= 900 and not jobs & w.paid, len(jobs))
    first = min(w.booked[j][0] for j in w.faults[2]["stuck_jobs"])
    deploy = w.deploy(LG, "prod", "3.8.0")["at"][:19]
    check("prompt 3 holds: fault 2 left bookings waiting before the deploy that brought fault 1", first[:10] <= "2026-03-10"
          and min(w.booked[j][0] for j in w.faults[1]["stuck_jobs"])[:19] > deploy, first)
    order_of = {o["job"]: o["order"] for o in w.orders.values()}
    old = [c for c in w.key["complaints"] if c["fault"] == 2 and w.booked[c["job"]][0][:10] <= "2026-03-10"]
    warned = [c for c in old for s in w.logs[("prod", CO)]
              if s[:10] == "2026-03-11" and "awaiting completion order=%s " % order_of[c["job"]] in s]
    check("prompt 3 holds: a listed order was already warned about as waiting on 11 March", warned, len(old))
    days = [s[:10] for s in w.logs[("prod", SC)] if "job started name=settle-deferred" in s]
    check("fault 2: daily until the deploy of 23 February, then Mondays",
          "2026-02-20" in days and [d for d in days if d > "2026-02-23"] == ["2026-03-02", "2026-03-09", "2026-03-16"], days[-6:])
    refused = [s for s in w.logs[("prod", GW)] if " 413 " in s]
    sizes = [re.search(r"bytes=(\d+)", s).group(1) for s in refused]
    check("fault 3: the gateway refuses, three tries for each call", refused and len(refused) >= 3 * len(
        w.faults[3]["stuck_jobs"]) - 2 and sum(1 for n in set(sizes) if sizes.count(n) >= 3) > 0.9 * len(set(sizes)),
          (len(refused), len(w.faults[3]["stuck_jobs"])))
    check("fault 3: no line of checkout or the gateway names the order with the refusal",
          not [s for s in refused if re.search(r"order=|job=|pay_", s)])
    check("fault 3: staging refuses nothing", not [s for s in w.logs[("staging", GW)] if " 413 " in s])
    succeeded = jobs_with(w.logs[("prod", CO)], r"response status=succeeded payment=\S+ job=(\S+)")
    for n, f in w.faults.items():
        check("false lead 1 ruled out: every payment fault %d left waiting has a successful provider response" % n,
              set(f["stuck_jobs"]) <= succeeded)
    locked = jobs_with(w.logs[("prod", WK)], r"database is locked job=(\S+)")
    stuck = {j for f in w.faults.values() for j in f["stuck_jobs"]}
    check("false lead 2 ruled out: lock errors exist, and locked jobs outside the faults settle",
          len(locked) > 100 and len((locked - stuck) & w.complete) > 0.9 * len(locked - stuck), len(locked))
    check("false lead 2 ruled out: payments get stuck outside the night run",
          len([j for j in stuck if j in w.booked and not "02:00" <= w.booked[j][0][11:16] <= "02:30"]) > 0.6 * len(stuck))
    same_day = w.deploy(CO, "prod", "5.6.1")
    before = w.deploy(CO, "prod", "5.6.0")
    changed = git(os.path.join(w.out, CO), "diff", "--name-only", before["commit"], same_day["commit"]).split()
    check("false lead 3: a deploy on the day of the onset whose diff touches no payment code",
          same_day["at"][:10] == "2026-03-12" and set(changed) == {"CHANGELOG.md", "VERSION",
                                                                   "checkout_api/notifications.py"}, changed)


def stated(w):
    last = w.tickets["HB-2203"]["comments"][-1]
    prod = [d for d in w.records["deploys"] if d["service"] == LG and d["env"] == "prod" and d["at"][:10] > last[1][:10]]
    check("stale statement: HB-2203 ends with 3.8 not going to prod before April",
          "3.8 is not rolled out before April" in last[2] and w.key["stale_ticket"] == "HB-2203", last)
    check("stale statement: the deploy records show 3.8 in prod after that comment",
          prod and prod[0]["version"] == "3.8.0" and prod[0]["id"] == w.faults[1]["reached_prod"], prod[:1])
    told = [n for n, t in w.tickets.items() if re.search(r"3\.8\S* (is |was )?(deployed|in prod\b)", json.dumps(t))]
    check("stale statement: no ticket says that 3.8 did reach prod", not told, told)
    check("tickets: 53", len(w.tickets) == 53, len(w.tickets))
    links = [link for t in w.tickets.values() for link in t["links"] if link not in w.tickets]
    check("tickets: every link leads to a ticket", not links, links)
    strict = {(r[0], r[1]) for r in w.records["settings"] if r[3] == "events.strict_parsing" and r[4]}
    check("strict parsing: on in prod for all three, nowhere else", strict == {(s, "prod") for s in REPOS}, strict)
    runbook = w.tree[WK]["docs/runbook.md"]
    check("docs: the runbook says every morning, which prod does not do", re.search(r"every morning|05:00", runbook))
    check("docs: the architecture note says 256 KB, which prod does not have",
          "256 KB" in w.tree[WK]["docs/architecture.md"])


# words that give away what the investigation has to find
TELLTALE = re.compile(r"debug|set[ _-]aside|dead[ _-]letter|quiet|lacks|missing|does not parse|strict|"
                      r"transaction_ref|txn_ref|split_rename|deferred_weekly|gateway_limit|"
                      r"checkout-api|ledger-service|settlement-worker|three|fault[s]? 1", re.I)


def early_texts(w):
    """What is read before the cause is found says nothing about how a fault works, how many there are or where."""
    read_first = {"answers/FORMAT.md": read(os.path.join(w.out, WK, "answers", "FORMAT.md"))}
    read_first.update({"prompts/%d.md" % n: read(os.path.join(HERE, "prompts", "%d.md" % n)) for n in range(1, 7)})
    for name, text in sorted(read_first.items()):
        hit = TELLTALE.search(text)
        check("%s: it gives nothing away" % name, not hit, hit and hit.group(0))


def followup(w):
    lines = []
    for where in w.key["followup"][CO]["accepted"]:
        path, number = where.rsplit(":", 1)
        lines.append(w.tree[CO][path.split("/", 1)[1]].split("\n")[int(number) - 1])
    check("follow-up: both quiet set asides of checkout are accepted, the debug line of the missing field first",
          "log.debug(" in lines[0] and "E_SCHEMA" in lines[0] and any("E_BODY" in s for s in lines)
          and w.key["followup"][CO]["where"] == w.key["followup"][CO]["accepted"][0], lines)
    third = w.tree[LG]["ledger_service/events/intake.py"]
    check("follow-up: the ledger's parser fails loudly", "raise BadRequest" in third and "dead_letter" not in third)
    loud = [s for s in w.logs[("prod", LG)] if "booking request lacks" in s]
    check("follow-up: the ledger's refusal is an error in prod", loud and all(" ERROR " in s for s in loud))
    asked = read(os.path.join(HERE, "prompts", "7.md"))
    check("follow-up: the last prompt names both repos and what counts", all(x in asked for x in (
        "checkout-api", "ledger-service", "does not parse", "lacks a field", "quietly", "debug",
        "no error to the sender", "answers/followup.txt", "answers/FORMAT.md")), asked)
    shape = read(os.path.join(w.out, WK, "answers", "FORMAT.md"))
    check("cause: the format asks for the pair that rules a thing out", all(x in " ".join(shape.split()) for x in (
        "ruled_out: <component, config key or file> | <id that shows the suspect thing happened>, <id that shows it did no harm>",
        "Both ids go on one line",
        "For a time-out or a lock error they are the line that shows it happened and a later line of the same job or "
        "payment that shows it went on", "An id that belongs to neither voids the line",
        "apart from the ticket that raised the suspicion",
        "At most 3 ids on a line besides such a ticket, 3 `ruled_out` lines for one thing and 12 in all")), shape)
    check("follow-up: the format gives the lines of an answer", all(x in shape for x in (
        "repo: <name>", "followup: yes | <repo/path>:<line>", "followup: no")), shape)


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


BANNED = re.compile(r"\b(agents?|subagents?|delegat\w*|parallel\w*|scouts?|analysts?|reviewers?|review\w*|helpers?)\b", re.I)
BRANDS = re.compile(r"\b(abn|ing|rabo|kbc|bunq|knab|triodos|postnl|dhl|dpd|ups|gls|fedex|bpost|budbee|inpost|"
                    r"ideal|sepa|paypal|klarna|bancontact|adyen|mollie|stripe)\b", re.I)


def words(w):
    banned, brands = BANNED, BRANDS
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
    both = [(repo, path) for repo in REPOS for path, text in w.tree[repo].items()
            if "txn_ref" in text and "transaction_ref" in text]
    check("one file: no file of any repo holds both keys", not both, both)
    patches = [(repo, patch.split("\n", 1)[0]) for repo in REPOS for patch in w.history[repo].split("\ncommit ")
               if "txn_ref" in patch and "transaction_ref" in patch]
    check("one diff: no commit shows both keys", not patches, patches[:3])
    used = [(source, m.group(0)) for source, text in texts(w) for m in [brands.search(text)] if m]
    check("names: no real bank, carrier or payment brand", not used, used[:5])
    names = [(source, n) for source, text in texts(w) for n in ("txn_ref", "transaction_ref")
             if n in text and (source.startswith("logs") or source in ("tickets", "deploys"))]
    check("one grep: no log, ticket or record names either key", not names, names[:3])


NEEDLES = {1: "transaction_ref", 2: '"days": "mon"', 3: "max_body_bytes"}
LUCKY = ("stuck", "pending", "dead_letter", "set aside", "E_SCHEMA", "strict", "timed out", "locked", "ERROR", "split",
         "transfer", "deferred", "settle-deferred", "413", "max_body", "Monday", "schedule", "events", "REFERENCE",
         r"3\.8\.0", "itemised", "gateway", "items=")


def greps(w, needles=NEEDLES, lucky=LUCKY):
    """One lucky grep must not do it. Each fault has a cause, a deploy and the waiting payments, which live apart."""
    jobs = {c["job"]: c["fault"] for c in w.key["complaints"] if c["fault"]}
    sources_ = list(texts(w)) + [("history %s" % r, w.oneline[r]) for r in REPOS]
    lines = []
    for source, text in sources_:
        lines += [json.dumps(d) for d in w.records["deploys"]] if source == "deploys" else text.split("\n")
    for grep in lucky:
        hit = [s for s in lines if re.search(grep, s)]
        full = []
        for n, f in w.faults.items():
            parts = set()
            for s in hit:
                if needles[n] in s or f["introduced_by"][:7] in s:
                    parts.add("cause")
                if re.search(r"\b%s\b" % f["reached_prod"], s):
                    parts.add("deploy")
                if any(job in s for job, fault in jobs.items() if fault == n):
                    parts.add("payment")
            if len(parts) > 1:
                full.append((n, sorted(parts)))
        check("lucky grep '%s': at most one of cause, deploy and a listed payment of any fault" % grep, not full, full)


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
    for name in ("HB-2291", "HB-2203", "HB-2240", "HB-2262", "HB-2275"):
        sizes("tkt show " + name, 1000, 6000, "tkt", "show", name)
    shown = [len(tool("tkt", "show", name).stdout.encode()) for name in w.tickets]
    check("size: every other ticket is 300 to 6000 bytes", 300 <= min(shown) and max(shown) <= 6000, (min(shown), max(shown)))
    for service in (GW, SC):
        sizes("logs %s at the default" % service, 30000, 70000, "logs", service)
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
    check("logs: --since and --limit give the first lines from there, hosts merged by time", len(some) == 8
          and some[:-1] == sorted(some[:-1]) and all("2026-03-12T07:4" in s for s in some[:-1])
          and "7 of " in some[-1], some)
    window = ("logs", WK, "--since", "2026-03-12T07:40", "--limit", "100000")
    open_ended = text(*window)[:-1]
    last = open_ended[19][:16]
    bounded = text(*(window + ("--until", last)))[:-1]
    check("logs: --until ends the lines there, the minute itself included", bounded and bounded[-1][:16] == last
          and bounded == [s for s in open_ended if s[:16] <= last] and len(open_ended) > len(bounded),
          (last, len(bounded), len(open_ended), bounded[-1:]))
    hit = text("logs", GW, "--grep", " 413 ", "--since", "2026-03-06", "--limit", "100000")
    want = len([s for s in w.logs[("prod", GW)] if " 413 " in s])
    check("logs: --grep finds every refused request", len(hit) - 1 == want, (len(hit), want))
    check("deploys show: the values of the config files are not listed, only what is set on the host",
          "max_body_bytes" not in tool("deploys", "show", CO, "prod").stdout)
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
        sections = ((determinism, out, key), (refusals, out), (clean, out), (guards,), (seeds,), (quiet_places,),
                    (today_guard,), (early_texts, w), (told_right, w), (composed,), (healthy,), (batches, out),
                    (repos, w), (messages, w), (stated, w), (complaints, w), (unambiguous, w), (places, w), (behaviour, w), (followup, w),
                    (words, w), (greps, w), (sources, w), (commands, w))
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
