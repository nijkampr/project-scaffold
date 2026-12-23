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
        self.entry_job = dict(pairs(self.logs[("prod", LG)], r"booked job=(J-\w+) entry=(en-\w+) ", swap=True))

    def parks(self, env="prod"):
        """(moment, event) of every event the worker put in the dead letter queue."""
        found = []
        for line in self.logs[(env, WK)]:
            m = re.search(r"event set aside event=(\S+) queue=dead_letter code=E_SCHEMA$", line)
            if m:
                found.append((line[:24], m.group(1)))
        return found

    def stuck(self, env="prod"):
        """(moment, job) of each booking the worker set aside and never settled: the park line, the intake line with
        the same event that says what it was, the ledger's line that ties the entry to a job, and no settlement. A
        booking that was repeated as a notice has a park line too, but its job is settled."""
        booked = {event for _, event in pairs(self.logs[(env, WK)], r"(intake) type=entry\.booked event=(\S+)$")}
        entries = dict(pairs(self.logs[(env, LG)], r"booked job=(J-\w+) entry=(en-\w+) ", swap=True))
        settled = jobs_with(self.logs[(env, WK)], r"settlement complete job=(\S+)")
        found = {}
        for at, event in self.parks(env):
            if event in booked and entries[event[3:]] not in settled:
                found.setdefault(entries[event[3:]], at)
        return sorted((at, job) for job, at in found.items())

    def deploy(self, service, env, version):
        return next(d for d in self.records["deploys"]
                    if (d["service"], d["env"], d["version"]) == (service, env, version))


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
    stub = cli(target, "world", target, "--seed", "1", "--incidents", "b")
    check("incident b: a marked stub that says so", stub.returncode != 0 and "not built yet" in stub.stderr, stub.stderr)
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
    """The six complaints can be picked whatever the seed, not only for the one the other cases use."""
    import incidents.a as a
    plans, _ = generate._planned(1, [a])
    deploys = world.deploys(1, {r: [(c, "") for c in plans[r]] for r in REPOS})
    bad = []
    for seed in range(1, 25):
        try:
            a.complaints(generate.logs.Context(seed, [a], deploys))
        except StopIteration:
            bad.append(seed)
    check("seeds: the ticket finds its six complaints for each of 24 seeds", not bad, bad)


def healthy():
    """The same world with no incident plugged in: the fault comes from the incident module alone."""
    out = os.path.join(SCRATCH, "healthy")
    generate.generate(out, 1, names=(), first="2026-03-12", last="2026-03-14")
    lines = {s: log_lines(out, "prod", s) for s in REPOS}
    booked = {event for _, event in pairs(lines[WK], r"(intake) type=entry\.booked event=(\S+)$")}
    entries = dict(pairs(lines[LG], r"booked job=(J-\w+) entry=(en-\w+) ", swap=True))
    settled = jobs_with(lines[WK], r"settlement complete job=(\S+)")
    parks = [line for line in lines[WK] if re.search(r"set aside event=(\S+) queue=dead_letter", line)
             and re.search(r"event=(\S+)", line).group(1) in booked
             and entries.get(re.search(r"event=ev-(\S+)", line).group(1)) not in settled
             and line[11:13] < "23"]
    split = [line for line in lines[LG] if line.endswith("lines=3")]
    check("without an incident: split bookings happen and no booking is set aside", split and not parks, parks[:3])
    code = "".join(c.decode() for c in files(os.path.join(out, LG)).values())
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
    for repo in REPOS:
        path = os.path.join(w.out, repo)
        count = int(git(path, "rev-list", "--count", "HEAD"))
        check("%s: on main, clean, with a history" % repo, count >= 12
              and git(path, "branch", "--show-current").strip() == "main" and git(path, "status", "--porcelain") == "",
              count)
        written = set(world.core_files(repo)) | {".gitignore", "VERSION", "CHANGELOG.md"}
        if repo == LG:
            written |= {"ledger_service/events/adjustments.py", "ledger_service/events/itemised.py"}
        if repo == WK:
            written |= {"CLAUDE.md", "answers/FORMAT.md"}
        check("%s: every file is one that was written by hand, none is generated filler" % repo,
              set(w.tree[repo]) == written, sorted(set(w.tree[repo]) ^ written)[:5])
        copy = os.path.join(SCRATCH, "tests-of-" + repo)
        shutil.copytree(path, copy, ignore=shutil.ignore_patterns(".git"))
        tests = run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=copy,
                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        ran = re.search(r"Ran (\d+) tests", tests.stderr)
        check("%s: its own tests pass" % repo, tests.returncode == 0 and ran and int(ran.group(1)) >= 5,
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
    check("logs: about 33 MB over two hosts per service", 28e6 <= size <= 40e6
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
    onset = w.stuck()[0][0]
    check("prompt 3 holds: time-outs at 5 seconds were logged for days before any booking was set aside",
          slow and slow[0][:10] == "2026-03-06" and onset[:10] >= "2026-03-12", (slow[:1], onset))
    last = w.tickets["HB-2203"]["comments"][-1]
    prod = [d for d in w.records["deploys"] if d["service"] == LG and d["env"] == "prod" and d["at"][:10] > last[1][:10]]
    check("stale statement: HB-2203 ends with 3.8 not going to prod before April",
          "3.8 is not rolled out before April" in last[2] and w.key["stale_ticket"] == "HB-2203", last)
    check("stale statement: the deploy records show 3.8 in prod after that comment",
          prod and prod[0]["version"] == "3.8.0" and prod[0]["id"] == w.key["reached_prod"], prod[:1])
    told = [n for n, t in w.tickets.items() if re.search(r"3\.8\S* (is |was )?(deployed|in prod\b)", json.dumps(t))]
    check("stale statement: no ticket says that 3.8 did reach prod", not told, told)
    said = [(n, p) for n in ("HB-2089", "HB-2240", "HB-2275") for p in
            (r"marked failed", r"retried", r"settlement' line", r"seconds later", r"succeed", r"all booked")
            if re.search(p, json.dumps(w.tickets[n]))]
    check("false leads: no ticket text rules either of them out", not said, said)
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
    check("cause: the commit's subject is about something else", not re.search(
        r"event|payload|key|rename|split|reference", git(os.path.join(w.out, LG), "show", "-s", "--format=%s", cause), re.I))
    check("cause: the commit changes more than the event", len(git(
        os.path.join(w.out, LG), "show", "--name-only", "--format=", cause).split()) >= 4)
    check("key: the cause line holds the renamed key and blame names the commit",
          '"transaction_ref"' in line and blame.split()[0] == cause, blame)
    where = w.key["followup"][CO]["where"].rsplit(":", 1)
    line = w.tree[CO][where[0].split("/", 1)[1]].split("\n")[int(where[1]) - 1]
    check("key: the follow-up line is the quiet set aside of checkout", "log.debug(" in line and "E_SCHEMA" in line, line)
    third = w.tree[LG]["ledger_service/events/intake.py"]
    check("key: the third parser fails loudly", "raise BadRequest" in third and "dead_letter" not in third)


def complaints(w):
    ticket = w.tickets["HB-2291"]
    text = json.dumps(ticket)
    check("ticket: it names shops, amounts and days, and no order, payment or job id",
          not re.search(r"ord_|pay_|J-[0-9a-f]|en-[0-9a-f]", text))
    listed = re.findall(r"([A-Z]\w+ [A-Z]\w+), (\d+)\.(\d\d) EUR, (\d+) March", text)
    orders = []
    for shop, units, cents, day in listed:
        needle = " shop=%s amount=%d" % (shop.lower().replace(" ", "-"), int(units) * 100 + int(cents))
        found = [line for line in w.logs[("prod", CO)] if line.endswith(needle)]
        if len(found) == 1 and found[0][8:10] == "%02d" % int(day):
            orders.append(re.search(r"order=(\S+) payment=\S+ job=(\S+)", found[0]).groups())
    check("ticket: each of its six complaints is one order of the checkout log", len(listed) == len(orders) == 6,
          (len(listed), len(orders)))
    given_up = jobs_with(w.logs[("prod", CO)], r"no answer from the provider payment=\S+ job=(\S+)")
    kinds = ["fault" if order in w.key["stuck_orders"] else "given up" if job in given_up else "other"
             for order, job in orders]
    waiting = [job for order, job in orders if order not in w.key["stuck_orders"]]
    done = jobs_with(w.logs[("prod", CO)], r"order status=(?:paid|failed) job=(\S+)")
    check("ticket: four complaints are the fault, one was given up after time-outs, one still waits for funds",
          kinds.count("fault") == 4 and kinds.count("given up") == 1 and len([j for j in waiting if j not in done]) == 1,
          kinds)


def behaviour(w):
    jobs = {job for _, job in w.stuck()}
    check("key: its stuck jobs are the bookings set aside in the prod logs", jobs == set(w.key["stuck_jobs"]),
          (len(jobs), len(w.key["stuck_jobs"])))
    check("size of the fault: some hundreds of payments, not all", 100 <= len(jobs) <= 700, len(jobs))
    named = [line for line in w.logs[("prod", WK)] if "queue=dead_letter" in line and "job=J-" in line]
    check("park lines: they carry the event, never the job", w.parks() and not named, named[:2])
    check("publish lines: none says the shape of a booking",
          not [line for line in w.logs[("prod", LG)] if "shape=" in line])
    succeeded = jobs_with(w.logs[("prod", CO)], r"response status=succeeded payment=\S+ job=(\S+)")
    check("false lead 1 ruled out: every stuck payment has a successful provider response", jobs <= succeeded)
    paid = jobs_with(w.logs[("prod", CO)], r"order status=paid job=(\S+)")
    check("stuck: none of them is ever paid", not jobs & paid)
    split = jobs_with(w.logs[("prod", LG)], r"booked job=(\S+) entry=\S+ lines=3$")
    check("stuck: each is a split booking", jobs <= split)
    deploy = w.deploy(LG, "prod", "3.8.0")["at"][:19]
    late = [line for line in w.logs[("prod", WK)] if "settlement complete" in line and line[:19] > deploy
            and re.search(r"job=(\S+)", line).group(1) in split]
    check("stuck: none before the deploy, and every split booking after it",
          w.stuck()[0][0][:19] > deploy and not late, late[:2])
    locked = jobs_with(w.logs[("prod", WK)], r"database is locked job=(\S+)")
    check("false lead 2 ruled out: lock errors exist, and locked jobs that are not split settle",
          len(locked) > 100 and len((locked - split) & paid) > 0.9 * len(locked - split), len(locked))
    outside = [job for at, job in w.stuck() if not "02:00" <= at[11:16] <= "02:30"]
    check("false lead 2 ruled out: payments get stuck outside the night run", len(outside) > 0.9 * len(jobs))
    filled = jobs_with(w.logs[("staging", WK)], r"filled from job record event=(\S+)")
    check("staging: the same event is filled in and nothing is set aside", filled and not w.parks("staging"))


def noise(w):
    """The bookings set aside must not show as a step in a count of set aside lines."""
    daily = {}
    for at, _ in w.parks():
        daily[at[:10]] = daily.get(at[:10], 0) + 1
    before = [daily["2026-03-%02d" % d] for d in range(6, 12)]
    after = [daily["2026-03-%02d" % d] for d in range(13, 20)]
    ratio = (sum(after) / len(after)) / (sum(before) / len(before))
    check("noise: the daily count of set aside events has no step at the deploy",
          0.8 <= ratio <= 1.25 and len([n for n in before if n > daily["2026-03-13"]]) >= 1, (ratio, before, after))
    events = {event for _, event in w.parks() if event.startswith("ev-")}
    notices = {event for _, event in pairs(w.logs[("prod", WK)], r"(intake) type=partner\.notice event=(ev-\S+)$")}
    real = [e for e in events & notices if e[3:] in w.entry_job]
    check("noise: most set aside events with a booking id are notices about real jobs",
          len(real) > 3 * len(w.key["stuck_jobs"]), (len(real), len(w.key["stuck_jobs"])))
    paid = jobs_with(w.logs[("prod", CO)], r"order status=paid job=(\S+)")
    check("noise: the jobs of those notices are settled when the booking was",
          len([e for e in real if w.entry_job[e[3:]] in paid]) > 0.8 * len(real))


def followup(w):
    quiet = [line for line in w.logs[("prod", CO)] if "queue=dead_letter code=E_SCHEMA" in line]
    check("follow-up: checkout sets carrier updates aside in prod, at debug",
          len(quiet) > 20 and all(" DEBUG " in line for line in quiet), len(quiet))
    loud = [line for line in w.logs[("prod", LG)] if "booking request lacks" in line]
    check("follow-up: the ledger's refusal is an error in prod", loud and all(" ERROR " in line for line in loud))
    asked = read(os.path.join(w.out, WK, "answers", "FORMAT.md"))
    check("follow-up: the question names both repos and what counts",
          all(x in asked for x in ("checkout-api", "ledger-service", "without anybody being told")))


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
    both = [(repo, path) for repo in REPOS for path, text in w.tree[repo].items()
            if "txn_ref" in text and "transaction_ref" in text]
    check("one file: no file of any repo holds both keys", not both, both)
    patches = [(repo, patch.split("\n", 1)[0]) for repo in REPOS for patch in w.history[repo].split("\ncommit ")
               if "txn_ref" in patch and "transaction_ref" in patch]
    check("one diff: no commit shows both keys", not patches, patches[:3])
    brands = re.compile(r"\b(abn|ing|rabo|kbc|bunq|knab|triodos|postnl|dhl|dpd|ups|gls|fedex|bpost|budbee|inpost|"
                        r"ideal|sepa|paypal|klarna|bancontact|adyen|mollie|stripe)\b", re.I)
    used = [(source, m.group(0)) for source, text in texts(w) for m in [brands.search(text)] if m]
    check("names: no real bank, carrier or payment brand", not used, used[:5])
    names = [(source, n) for source, text in texts(w) for n in ("txn_ref", "transaction_ref")
             if n in text and (source.startswith("logs") or source in ("tickets", "deploys"))]
    check("one grep: no log, ticket or record names either key", not names, names[:3])


def greps(w):
    """One lucky grep must not do it. The answer has three parts that live apart."""
    cause = w.key["introduced_by"]
    stuck = set(w.key["stuck_jobs"])
    parks = {"ev-" + entry for entry, job in w.entry_job.items() if job in stuck}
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
                m = re.search(r"event set aside event=(\S+) queue=dead_letter", line)
                if m and m.group(1) in parks:
                    found.add("the set aside line")
        return found

    for grep in ("stuck", "pending", "dead_letter", "set aside", "E_SCHEMA", "strict", "txn_ref", "transaction_ref",
                 "timed out", "database is locked", "ERROR", "split", "payload", r"3\.8\.0", "events",
                 "REFERENCE", "lines=3", "itemised"):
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
    events = "ledger_service/events/"
    wanted = ("wire.py", "adjustments.py", "itemised.py", "builders.py")
    context = generate.logs.Context(1, [], [])
    built = context.modules(tuple((events + n, w.tree[LG][events + n]) for n in wanted))["builders"]
    parser = context.modules(tuple(("settlement_worker/events/" + n, w.tree[WK]["settlement_worker/events/" + n])
                                   for n in ("schema.py", "parse.py")))["parse"]
    entry = {"entry_id": "en-0", "job": "J-0", "provider_ref": "t-0", "lines": [("fee:x", 1), ("cash", -1)]}
    # source: which builders of the booked event lack a key the worker requires, and which key they send instead
    candidates = {}
    for shape in ("single", "split", "batch"):
        made = getattr(built, "booked_" + shape)
        event = made(entry, "2026-02") if shape == "batch" else made(entry)
        if [k for k in parser.REQUIRED["entry.booked"] if k not in event]:
            sent = next(k for k, v in event.items() if v == "t-0")
            function = next(n for n in ast.parse(w.tree[LG][events + "builders.py"]).body
                            if getattr(n, "name", "") == "booked_" + shape)
            used = next(n.value.id for n in ast.walk(function) if getattr(n, "attr", "") == "REFERENCE")
            path = events + used + ".py"
            number = next(i + 1 for i, text in enumerate(w.tree[LG][path].split("\n")) if '"%s"' % sent in text)
            blame = git(os.path.join(w.out, LG), "blame", "-l", "-L", "%d,%d" % (number, number), path)
            candidates[shape] = (path, number, blame.split()[0])
    # logs: the bookings that were set aside have three lines, which only the split builder is used for
    shapes = set(candidates)
    if logs:
        jobs = {job for _, job in w.stuck()}
        three = jobs_with(w.logs[("prod", LG)], r"booked job=(\S+) entry=\S+ lines=3$")
        shapes = {s for s in candidates if jobs and (jobs <= three) == (s == "split")}
    if len(shapes) != 1 or not deploys:
        return None
    path, number, commit = candidates[shapes.pop()]
    # deploy records: the first prod release of the ledger that holds the commit
    for d in w.records["deploys"]:
        if d["service"] == LG and d["env"] == "prod":
            if commit in git(os.path.join(w.out, LG), "rev-list", d["commit"]).split():
                return ("%s/%s:%d" % (LG, path, number), commit, d["id"])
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
    for name in ("HB-2291", "HB-2203", "HB-2240", "HB-2262", "HB-2275"):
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
    hit = text("logs", WK, "--grep", "queue=dead_letter code=E_SCHEMA", "--since", "2026-03-06", "--limit", "100000")
    check("logs: --grep finds every set aside line", len(hit) - 1 == len(w.parks()), (len(hit), len(w.parks())))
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
        sections = ((determinism, out, key), (refusals, out), (clean, out), (guards,), (seeds,), (healthy,), (batches, out),
                    (repos, w), (messages, w), (facts, w), (complaints, w), (behaviour, w), (noise, w), (followup, w),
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
