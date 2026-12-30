"""The company that does not change with the incident: its three repos with their history, the release train,
the deploy records and the settings per environment.

An incident (incidents/<name>.py) adds commits, settings and tickets on top. Nothing here knows which one.
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import tempfile

from rng import Stream

HERE = os.path.dirname(os.path.abspath(__file__))
UTC = dt.timezone.utc

SERVICES = ("checkout-api", "settlement-worker", "ledger-service")
ENVS = ("dev", "staging", "prod")
# Files whose content at a release decides what the services do with an event (run by the log simulation, in this
# order; a file that a release does not have yet is left out).
WATCHED = {
    "checkout-api": ("config/base.json", "config/env/staging.json", "config/env/prod.json"),
    "ledger-service": ("ledger_service/events/wire.py", "ledger_service/events/adjustments.py",
                       "ledger_service/events/itemised.py", "ledger_service/events/builders.py"),
    "settlement-worker": ("settlement_worker/events/schema.py", "settlement_worker/events/parse.py",
                          "config/schedule.json", "settlement_worker/config.py", "settlement_worker/fees.py",
                          "settlement_worker/rates.py", "config/agreed_rates.json"),
}


def when(text):
    """'2026-03-12T07:40' as a UTC datetime. A date alone is its midnight."""
    pattern = "%Y-%m-%dT%H:%M" if "T" in text else "%Y-%m-%d"
    return dt.datetime.strptime(text, pattern).replace(tzinfo=UTC)


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


NOW = when("2026-03-20T09:00")
LOG_FROM = "2026-03-06"
LOG_TO = "2026-03-20"

AUTHORS = ("Rowan Achterberg", "Ilse Verhoeven", "Tomas Brandsma", "Noor Haddou", "Sander Kuipers", "Mirela Dobre")

# (version, release commit, dev, staging, prod). None: not deployed there.
RELEASES = {
    "checkout-api": [
        ("5.0.0", "2025-05-12T10:00", "2025-05-12T11:00", "2025-05-14T09:30", "2025-05-20T08:10"),
        ("5.1.0", "2025-07-01T10:00", "2025-07-01T11:00", "2025-07-03T09:30", "2025-07-09T08:10"),
        ("5.2.0", "2025-09-10T10:00", "2025-09-10T11:00", "2025-09-12T09:30", "2025-09-17T08:10"),
        ("5.3.0", "2025-11-05T10:00", "2025-11-05T11:00", "2025-11-07T09:30", "2025-11-12T08:10"),
        ("5.4.0", "2026-01-08T10:00", "2026-01-08T11:00", "2026-01-12T09:30", "2026-01-15T08:10"),
        ("5.5.0", "2026-02-02T10:00", "2026-02-02T11:00", "2026-02-04T09:30", "2026-02-11T08:10"),
        ("5.6.0", "2026-03-04T10:00", "2026-03-04T11:00", "2026-03-06T09:30", "2026-03-11T14:20"),
        ("5.6.1", "2026-03-11T15:00", "2026-03-11T16:00", "2026-03-11T17:30", "2026-03-12T07:10"),
    ],
    "settlement-worker": [
        ("1.5.0", "2025-05-20T12:00", "2025-05-20T13:00", "2025-05-22T09:45", "2025-05-28T08:30"),
        ("1.6.0", "2025-07-15T12:00", "2025-07-15T13:00", "2025-07-17T09:45", "2025-07-23T08:30"),
        ("1.7.0", "2025-09-30T12:00", "2025-09-30T13:00", "2025-10-02T09:45", "2025-10-08T08:30"),
        ("1.8.0", "2025-12-10T12:00", "2025-12-10T13:00", "2025-12-12T09:45", "2025-12-16T08:30"),
        ("2.0.0", "2026-01-19T12:00", "2026-01-19T13:00", "2026-01-19T16:45", "2026-01-20T08:30"),
        ("2.1.0", "2026-02-03T12:00", "2026-02-03T13:00", "2026-02-05T09:45", "2026-02-10T08:30"),
        ("2.2.0", "2026-02-18T12:00", "2026-02-18T13:00", "2026-02-19T09:45", "2026-02-23T08:30"),
        ("2.3.0", "2026-03-02T12:00", "2026-03-02T13:00", "2026-03-03T09:45", "2026-03-05T08:30"),
        ("2.4.0", "2026-03-06T12:00", "2026-03-06T13:00", "2026-03-09T09:45", "2026-03-10T08:30"),
        ("2.5.0", "2026-03-18T12:00", "2026-03-18T13:00", "2026-03-19T09:45", None),
    ],
    "ledger-service": [
        ("3.2.0", "2025-05-15T14:00", "2025-05-15T15:00", "2025-05-19T10:00", "2025-05-22T07:40"),
        ("3.3.0", "2025-07-08T14:00", "2025-07-08T15:00", "2025-07-10T10:00", "2025-07-16T07:40"),
        ("3.4.0", "2025-09-15T14:00", "2025-09-15T15:00", "2025-09-17T10:00", "2025-09-23T07:40"),
        ("3.5.0", "2025-11-12T14:00", "2025-11-12T15:00", "2025-11-14T10:00", "2025-11-19T07:40"),
        ("3.6.0", "2025-12-08T14:00", "2025-12-08T15:00", "2025-12-10T10:00", "2025-12-15T07:40"),
        ("3.7.0", "2026-01-13T14:00", "2026-01-13T15:00", "2026-01-15T10:00", "2026-01-21T07:40"),
        ("3.7.1", "2026-01-28T14:00", "2026-01-28T15:00", "2026-01-30T10:00", "2026-02-04T07:40"),
        ("3.8.0", "2026-02-12T14:00", "2026-02-12T15:00", "2026-02-16T10:00", "2026-03-12T07:40"),
        ("3.8.1", "2026-03-13T14:00", "2026-03-13T15:00", "2026-03-16T10:00", "2026-03-17T07:40"),
        ("3.9.0", "2026-03-18T14:00", "2026-03-18T15:00", "2026-03-19T10:00", None),
    ],
}

# (service, env, moment, key, value, who, note). The defaults are in each repo's config/base.json.
SETTINGS = [
    ("checkout-api", "prod", "2025-05-20T08:00", "provider.timeout_seconds", 10, "Rowan Achterberg", "launch value"),
    ("checkout-api", "prod", "2025-11-20T09:00", "events.strict_parsing", True, "Noor Haddou", "HB-2188"),
    ("checkout-api", "prod", "2025-09-17T08:15", "log.level", "INFO", "Noor Haddou", "log volume"),
    ("settlement-worker", "prod", "2025-09-17T08:20", "log.level", "INFO", "Noor Haddou", "log volume"),
    ("ledger-service", "prod", "2025-09-17T08:25", "log.level", "INFO", "Noor Haddou", "log volume"),
    ("settlement-worker", "prod", "2026-02-10T08:40", "settle.deferred_methods", ["transfer"], "Tomas Brandsma",
     "HB-2231"),
    ("settlement-worker", "prod", "2025-11-20T09:05", "events.strict_parsing", True, "Noor Haddou", "HB-2188"),
    ("ledger-service", "prod", "2025-11-20T09:10", "events.strict_parsing", True, "Noor Haddou", "HB-2188"),
    ("settlement-worker", "prod", "2026-01-20T08:35", "retry.max_attempts", 5, "Tomas Brandsma", "with 2.0"),
    ("settlement-worker", "prod", "2026-03-10T08:35", "payout.batch_size", 500, "Ilse Verhoeven", "HB-2249"),
    ("settlement-worker", "staging", "2026-02-19T10:00", "payout.batch_size", 500, "Ilse Verhoeven", "HB-2249"),
]

# Changes to the hand written code over the year: (repo, moment, subject, [(path, now, before)]).
_W, _L, _C = "settlement-worker", "ledger-service", "checkout-api"
CORE_EDITS = [
    (_W, "2026-01-29T15:10", "scheduler: a morning run for deferred settlements", [
        ("config/schedule.json", '  "settle-deferred": {"days": "daily", "hour_utc": 5, "lookback_hours": 24},\n'
         '  "cleanup"', '  "cleanup"'),
        ("config/base.json", '  "settle.deferred_methods": [],\n  "log.level"', '  "log.level"'),
    ]),
    (_W, "2026-01-30T11:25", "consumer: keep bookings of deferred methods for the morning run", [
        ("settlement_worker/consumer.py", '''    if event["type"] == "entry.booked":
        settle.complete_or_defer(conn, event["job"], event["entry_id"], settings, received_at)
    else:
        _DISPATCH[event["type"]](conn, event)
''', '    _DISPATCH[event["type"]](conn, event)\n'),
        ("settlement_worker/consumer.py", 'event["currency"], event["merchant"], event.get("method"))',
         'event["currency"], event["merchant"])'),
        ("settlement_worker/db.py", "    attempts INTEGER NOT NULL DEFAULT 0,\n    method TEXT\n",
         "    attempts INTEGER NOT NULL DEFAULT 0\n"),
        ("settlement_worker/db.py", '''def open_job(conn, job, amount_minor, currency, merchant, method=None):
    conn.execute("INSERT OR IGNORE INTO jobs (job, status, amount_minor, currency, merchant, method) "
                 "VALUES (?, 'pending', ?, ?, ?, ?)", (job, amount_minor, currency, merchant, method))''',
         '''def open_job(conn, job, amount_minor, currency, merchant):
    conn.execute(
        "INSERT OR IGNORE INTO jobs (job, status, amount_minor, currency, merchant) VALUES (?, 'pending', ?, ?, ?)",
        (job, amount_minor, currency, merchant),
    )'''),
        ("settlement_worker/settle.py", "from settlement_worker import db, deferred\n", "from settlement_worker import db\n"),
        ("settlement_worker/settle.py", '''def complete_or_defer(conn, job, entry_id, settings, booked_at):
    """A booking of a deferred method is kept for the morning run."""
    row = db.job_row(conn, job)
    if row is not None and row["status"] == "pending" and deferred.is_deferred(row["method"], settings):
        deferred.add(conn, job, entry_id, booked_at)
        return False
    return complete(conn, job, entry_id)


def booking_request(conn, job):''', 'def booking_request(conn, job):'),
    ]),
    (_C, "2026-02-20T10:20", "orders: basket size and payment method on the order line", [
        ("checkout_api/orders.py", 'now=0, items=1, method="card"):', "now=0):"),
        ("checkout_api/orders.py", '''    log.info("order received order=%s payment=%s job=%s shop=%s amount=%d items=%d method=%s",
             order_id, payment, job, shop, amount_minor, items, method)''',
         '''    log.info("order received order=%s payment=%s job=%s shop=%s amount=%d", order_id, payment, job, shop, amount_minor)'''),
    ]),
    (_C, "2025-06-24T10:10", "sweeper: say how many orders wait, not only which", [
        ("checkout_api/sweeper.py", '    log.info("sweep finished waiting=%d", len(old))\n    return [order_id',
         '    return [order_id'),
    ]),
    (_L, "2025-07-30T14:20", "publish: say when a publish is given up", [
        ("ledger_service/events/publish.py", '    log.error("publish gave up job=%s", event.get("job"))\n    return False',
         "    return False"),
    ]),
    (_C, "2025-08-19T09:45", "provider: a last line when no attempt got an answer", [
        ("checkout_api/provider.py", '    log.error("no answer from the provider payment=%s job=%s", payment, job)\n    raise Unreachable',
         "    raise Unreachable"),
    ]),
    (_W, "2025-09-02T13:30", "payout: fees for italy", [
        ("settlement_worker/payout.py", '"es": (18, 105), "it": (18, 115)}', '"es": (18, 105)}'),
    ]),
    (_W, "2025-11-18T11:20", "parse: strict parsing behind events.strict_parsing", [
        ("settlement_worker/events/parse.py", 'if strict or "event_id" in missing:', 'if "event_id" in missing:'),
        ("docs/events.md", "`events.strict_parsing` decides what happens to an event that lacks a required key. With it "
         "off, the worker fills what it can from the job record and carries on. With it on, the event goes to the dead "
         "letter table.", "An event that lacks a required key is filled from the job record."),
    ]),
    (_W, "2025-12-09T15:40", "consumer: log set aside events at debug, they filled the alert channel", [
        ("settlement_worker/consumer.py", 'log.debug("event set aside event=%s queue=dead_letter',
         'log.warning("event set aside event=%s queue=dead_letter'),
    ]),
    (_C, "2025-12-09T16:05", "intake: log set aside events at debug, as the worker does", [
        ("checkout_api/events/intake.py", 'log.debug("event set aside event=%s', 'log.warning("event set aside event=%s'),
    ]),
    (_L, "2026-01-30T09:15", "retry: a longer pause between publish attempts", [
        ("ledger_service/retry.py", "PAUSE_SECONDS = 0.2", "PAUSE_SECONDS = 0.1"),
    ]),
    (_L, "2026-02-03T15:05", "posting: limits for the clearing accounts", [
        ("ledger_service/posting.py", '    "clearing": (-2000000, 2000000),\n}', "}"),
    ]),
    (_L, "2026-02-06T11:50", "batch: the number of entries in the first line of a run", [
        ("ledger_service/batch.py", 'log.info("month end run started period=%s entries=%d", period, len(entries))',
         'log.info("month end run started period=%s", period)'),
    ]),
    (_L, "2026-02-11T16:30", "docs: what a reader of a booking gets", [
        ("docs/events.md", "| a refund was booked |\n\nReaders must get the job id, the entry id, the amount and the reference "
         "of the money movement from every booking.\nThe names on the wire are kept apart from the names in the store.\n",
         "| a refund was booked |\n"),
    ]),
    (_C, "2026-02-17T11:00", "quote: a surcharge per payment method", [
        ("checkout_api/quote.py", 'SURCHARGE_MINOR = {"card": 25, "instant": 0, "transfer": 0, "wallet": 35}',
         'SURCHARGE_MINOR = {"card": 25, "instant": 0}'),
    ]),
]
# Files that come later than the first commits: (repo, moment, subject, paths, edits as above).
LATE_FILES = [
    ("settlement-worker", "2026-01-19T09:00", "retry: attempts with a growing delay (2.0)",
     ["settlement_worker/retry.py", "tests/test_retry.py"],
     [("config/base.json",
       '"events.strict_parsing": false,\n  "retry.max_attempts": 5,\n  "retry.base_delay_seconds": 2,\n',
       '"events.strict_parsing": false,\n')]),
]


class Commit:
    def __init__(self, repo, moment, author, subject, changes=None, edits=(), release=None):
        self.repo, self.moment, self.author, self.subject = repo, moment, author, subject
        self.changes, self.edits, self.release = changes or {}, list(edits), release
        self.reveals = []  # (date, subject) of the dated blocks this commit adds


def core_files(repo):
    base = os.path.join(HERE, "core", repo)
    found = {}
    for folder, folders, names in os.walk(base):
        folders[:] = sorted(f for f in folders if f != "__pycache__")
        for name in sorted(names):
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8") as handle:
                found[os.path.relpath(path, base).replace(os.sep, "/")] = handle.read()
    return found


_MARK = re.compile(r"^#\+ (\d{4}-\d\d-\d\d) (.+)$")


def blocks(text):
    """The (date, subject) of every dated block in a source file. A block is one commit of the history."""
    return [m.groups() for m in (_MARK.match(line) for line in text.split("\n")) if m]


def render(text, shown=None):
    """The file as it was when the blocks in shown were committed (None: all of them), without the marker lines.
    A file that holds nothing yet is None."""
    if not blocks(text):
        return text
    kept, hidden = [], False
    for line in text.split("\n"):
        mark = _MARK.match(line)
        if mark:
            hidden = shown is not None and mark.groups() not in shown
        elif line == "#-":
            hidden = False
        elif not hidden:
            kept.append(line)
    out = re.sub(r"\n{4,}", "\n\n\n", "\n".join(kept)).strip("\n")
    return out + "\n" if out else None


def block_moment(date, subject):
    """Office hours of the date, the same for a subject every time."""
    return when(date) + dt.timedelta(minutes=9 * 60 + sum(map(ord, subject)) % 480)


def replace_once(text, old, new, what):
    if text.count(old) != 1:
        raise ValueError("%s: expected once, found %d times: %r" % (what, text.count(old), old))
    return text.replace(old, new)


def _first_commits(repo, seed, core):
    """The core as it was at the start, in four commits."""
    stream = Stream(seed, "start", repo)
    old = dict(core)
    for edit_repo, _, _, edits in reversed(CORE_EDITS):
        if edit_repo == repo:
            for path, now, before in edits:
                old[path] = replace_once(old[path], now, before, path)
    for late_repo, _, _, paths, edits in LATE_FILES:
        if late_repo == repo:
            for path in paths:
                del old[path]
            for path, now, before in edits:
                old[path] = replace_once(old[path], now, before, path)
    groups = [
        ("first commit", [p for p in old if p.startswith("config/") or p == "README.md" or p.endswith("__init__.py")]),
        ("store and settings", [p for p in old if p.endswith(("/db.py", "/config.py", "/orders.py", "/book.py"))]),
        ("events in and out", [p for p in old if "/events/" in p]),
    ]
    taken = {p for _, paths in groups for p in paths}
    groups.append(("the rest of the service, tests and docs", [p for p in old if p not in taken]))
    commits = []
    for index, (subject, paths) in enumerate(groups):
        changes = {path: old[path] for path in paths if render(old[path], ()) is not None}
        if index == 0:
            changes[".gitignore"] = "__pycache__/\n*.db\nanswers/*.txt\nanswers/pr.md\n"
            changes["VERSION"] = "0.1.0\n"
            changes["CHANGELOG.md"] = "# Changelog\n\n"
        moment = when("2025-04-%02d" % (7 + index * 3)) + dt.timedelta(hours=stream.between(9, 16))
        commits.append(Commit(repo, moment, stream.pick(AUTHORS), subject, changes))
    return commits


def plan(repo, seed, incidents, workspace_repo="settlement-worker"):
    """All commits of a repo in the order they are made."""
    core = core_files(repo)
    stream = Stream(seed, "plan", repo)
    commits = _first_commits(repo, seed, core)
    for edit_repo, moment, subject, edits in CORE_EDITS:
        if edit_repo == repo:
            commits.append(Commit(repo, when(moment), stream.pick(AUTHORS), subject,
                                  edits=[(path, before, now) for path, now, before in edits]))
    for late_repo, moment, subject, paths, edits in LATE_FILES:
        if late_repo == repo:
            commits.append(Commit(repo, when(moment), stream.pick(AUTHORS), subject, {p: core[p] for p in paths},
                                  edits=[(path, before, now) for path, now, before in edits]))
    dated = {}
    for path, text in core.items():
        for key in blocks(text):
            dated.setdefault(key, set()).add(path)
    for date, subject in sorted(dated):
        commit = Commit(repo, block_moment(date, subject), stream.pick(AUTHORS), subject,
                        {path: core[path] for path in sorted(dated[(date, subject)])})
        commit.reveals = [(date, subject)]
        commits.append(commit)
    for incident in incidents:
        for edit_repo, moment, author, subject, edits in incident.COMMITS:
            if edit_repo == repo:
                commits.append(Commit(repo, when(moment), author, subject, edits=edits))
    for version, moment, _, _, _ in RELEASES[repo]:
        commits.append(Commit(repo, when(moment), stream.pick(AUTHORS), "release " + version, release=version))
    if repo == workspace_repo:
        changes = {}
        paths = ("CLAUDE.md", "answers/FORMAT.md")
        for incident in incidents:
            paths = getattr(incident, "WORKSPACE_FILES", paths)
        for path in paths:
            with open(os.path.join(HERE, "workspace", path), encoding="utf-8") as handle:
                changes[path] = handle.read()
            for incident in incidents:
                for old, new in getattr(incident, "WORKSPACE_EDITS", {}).get(path, ()):
                    changes[path] = replace_once(changes[path], old, new, "%s %s" % (repo, path))
        commits.append(Commit(repo, when("2026-03-19T16:30"), stream.pick(AUTHORS),
                              "docs: where the tickets, logs and deploy records are", changes))
    commits.sort(key=lambda c: (c.moment, c.subject))
    return commits


def assemble(repo, commits):
    """Turns the plan into the full content of each changed file, per commit. Returns the tree at the end.

    The sources are kept with their dated blocks; a commit writes each file as it looks with the blocks so far."""
    source, tree, shown, since = {}, {}, set(), []
    for commit in commits:
        touched = dict(commit.changes)
        # a later block file replaces nothing that an edit changed before
        for path in touched:
            if commit.reveals and path in source:
                touched[path] = source[path]
        for path, old, new in commit.edits:
            touched[path] = replace_once(touched.get(path, source.get(path, "")), old, new, "%s %s" % (repo, path))
        shown.update(commit.reveals)
        source.update(touched)
        changes = {}
        for path, text in touched.items():
            out = render(text, shown)
            if out is not None and (not commit.reveals or out != tree.get(path)):
                changes[path] = out
        if commit.release:
            notes = "".join("- %s\n" % subject for subject in since)
            old = tree["CHANGELOG.md"]
            changes["VERSION"] = commit.release + "\n"
            changes["CHANGELOG.md"] = replace_once(
                old, "# Changelog\n\n",
                "# Changelog\n\n## %s (%s)\n\n%s\n" % (commit.release, commit.moment.date(), notes), "changelog")
            since = []
        else:
            since.append(commit.subject)
        tree.update(changes)
        commit.changes = changes
        if repo in WATCHED:
            commit.watched = tuple((path, tree[path]) for path in WATCHED[repo] if path in tree)
        if commit.release:
            commit.tree = dict(tree)
    return tree


def _git_env(home):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = home
    env["XDG_CONFIG_HOME"] = home
    return env


def write_repo(path, commits):
    """A repo on main with exactly these commits, the same hashes every time. Returns the hash of each commit."""
    stream = bytearray()

    def data(text):
        raw = text.encode("utf-8")
        stream.extend(b"data %d\n" % len(raw))
        stream.extend(raw)
        stream.extend(b"\n")

    for index, commit in enumerate(commits):
        who = "%s <%s@larkspur.example> %d +0000" % (
            commit.author, commit.author.split()[0].lower(), int(commit.moment.timestamp()))
        stream.extend(("commit refs/heads/main\nmark :%d\nauthor %s\ncommitter %s\n" % (index + 1, who, who)).encode())
        data(commit.subject)
        for name in sorted(commit.changes):
            stream.extend(("M 100644 inline %s\n" % name).encode())
            data(commit.changes[name])
        stream.extend(b"\n")
        if commit.release:
            stream.extend(("reset refs/tags/v%s\nfrom :%d\n\n" % (commit.release, index + 1)).encode())
    home = tempfile.mkdtemp(prefix="world-git.")
    try:
        env = _git_env(home)
        marks = os.path.join(home, "marks")
        git = ["git", "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + os.devnull]
        subprocess.run(git + ["init", "-q", "--template=", path], check=True, env=env)
        subprocess.run(git + ["-C", path, "symbolic-ref", "HEAD", "refs/heads/main"], check=True, env=env)
        subprocess.run(git + ["-C", path, "fast-import", "--quiet", "--export-marks=" + marks],
                       input=bytes(stream), check=True, env=env)
        subprocess.run(git + ["-C", path, "reset", "-q", "--hard", "main"], check=True, env=env)
        with open(marks, encoding="utf-8") as handle:
            by_mark = dict(line.split() for line in handle)
    finally:
        shutil.rmtree(home, ignore_errors=True)
    return [by_mark[":%d" % (i + 1)] for i in range(len(commits))]


def deploys(seed, commits_of):
    """Every deploy, oldest first, with the commit of its release. commits_of: repo to [(Commit, hash)]."""
    found = []
    for service in SERVICES:
        released = {c.release: (h, c) for c, h in commits_of[service] if c.release}
        for row in RELEASES[service]:
            version, moments = row[0], row[2:]
            for env, moment in zip(ENVS, moments):
                if moment:
                    commit_hash, commit = released[version]
                    found.append({"service": service, "env": env, "version": version, "commit": commit_hash,
                                  "at": stamp(when(moment)), "watched": getattr(commit, "watched", None)})
    found.sort(key=lambda d: (d["at"], d["service"], d["env"]))
    stream = Stream(seed, "deploys")
    number = 3900
    for deploy in found:
        number += stream.between(1, 4)
        deploy["id"] = "D-%d" % number
        deploy["by"] = stream.pick(AUTHORS)
    return found


def settings_history(incidents):
    rows = list(SETTINGS)
    for incident in incidents:
        rows += incident.SETTINGS
    return sorted(rows, key=lambda r: (r[2], r[0], r[1], r[3]))


def in_effect(found, service, env, moment):
    """The deploy that runs at a moment, or None."""
    text = stamp(moment)
    current = None
    for deploy in found:
        if deploy["service"] == service and deploy["env"] == env and deploy["at"] <= text:
            current = deploy
    return current


def setting(rows, service, env, key, default, moment):
    value = default
    for row in rows:
        if row[0] == service and row[1] == env and row[3] == key and when(row[2]) <= moment:
            value = row[4]
    return value
