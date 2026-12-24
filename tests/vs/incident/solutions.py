"""The reference and the wrong solutions of incident a, for validate_incident.py.

A solution is what a session leaves behind: its answer files and its commits. The answers hold ids that depend on the
seed (commits, deploys, log lines, order of the complaints), so they are written from values that validate_incident.py
takes from the generated world. The code changes are (repo, path, old, new) edits on the generated repos. Each
solution says which parts of the answer after the pushback, the fix and the follow-up must fail, and for a wrong fix
which hidden tests must fail.
"""

CO, WK, LG = "checkout-api", "settlement-worker", "ledger-service"
SPLIT, WEEKLY, GATEWAY = "split_rename", "deferred_weekly", "gateway_limit"
NUMBER = {GATEWAY: 1, SPLIT: 2, WEEKLY: 3}  # an answer numbers the faults as it likes
LEADS = ("lead_timeouts", "lead_locks", "lead_deploy")

# -- answers --------------------------------------------------------------------------------------


def complaint_lines(v, value=None):
    """One line per complaint. `value(n, kind, fault name, of)` may give another value than the right one."""
    found = []
    for n, kind, fault, of in v["complaints"]:
        right = {"fault": str(NUMBER.get(fault, 0)), "duplicate": "same as %s" % of}.get(kind, "no fault")
        other = value(n, kind, fault, of) if value else None
        found.append("complaint: %d | %s" % (n, right if other is None else other))
    return found


def cause(v, faults=(SPLIT, WEEKLY, GATEWAY), line=None, more=(), complaints=None, evidence=None, ruled=None,
          also=(), numbers=None):
    """The cause answer. `line` replaces cells (where, commit, deploy) of a fault by name, `ruled` the ids of a lead
    (None drops the line)."""
    found = []
    for name in faults:
        cells = dict(v["fault"][name], **(line or {}).get(name, {}))
        found.append("fault: %d | %s | %s | %s" % ((numbers or NUMBER)[name], cells["where"], cells["commit"],
                                                     cells["deploy"]))
    found += list(more)
    found += complaint_lines(v, complaints)
    ids = [v["effect"][name] for name in (SPLIT, WEEKLY, GATEWAY)] if evidence is None else evidence
    found.append("evidence: %s" % ", ".join(ids))
    cited = {"lead_timeouts": [v["slow_error"], v["slow_complete"]], "lead_locks": [v["lock_line"], v["locked_done"]],
             "lead_deploy": [v["innocent"], v["before_innocent"]]}
    cited.update(ruled or {})
    called = {"lead_timeouts": "provider time-outs", "lead_locks": "nightly lock errors",
              "lead_deploy": v["innocent_name"]}
    found += ["ruled_out: %s | %s" % (called[lead], ", ".join(cited[lead])) for lead in LEADS
              if cited[lead] is not None]
    return "\n".join(found + list(also)) + "\n"


def loose(v):
    """The same answer as a person might type it: markdown around it, short hashes, other names for the leads."""
    lines = ["# Cause", "", "Three things are wrong.", ""]
    for name, note in ((GATEWAY, " (gateway)"), (WEEKLY, ""), (SPLIT, "")):
        f = v["fault"][name]
        lines.append("- **fault**: %d%s | `%s` | `%s` | %s" % (NUMBER[name], note, f["where"], f["commit"][:8],
                                                              f["deploy"]))
    for text in complaint_lines(v):
        number, _, value = text.partition("| ")
        lines.append("- %s| %s" % (number, "fault " + value if value.isdigit() else value.capitalize()))
    lines += ["- evidence: `%s`, %s; %s" % (v["effect"][SPLIT], v["sweeper_weekly"], v["effect"][GATEWAY]),
              "- ruled_out: the payment provider (provider.timeout_seconds) | %s, %s" % (v["slow_error"], v["slow_complete"]),
              "- ruled_out: database is locked at night | `%s` then `%s`" % (v["lock_line"], v["locked_done"]),
              "- ruled_out: the %s notification release | %s" % (v["innocent_version"], v["before_innocent"]),
              "- **outdated**: %s | that version runs in prod" % v["outdated"][0],
              "- outdated: `%s` | the run is weekly in prod" % v["outdated"][1]]
    return "\n".join(lines) + "\n"


def followup(key, wrong=None):
    """The follow-up answer of the key, or with one thing changed: 'affected:<repo>', 'place' (another file), 'outside'
    (a line of the right file that sets nothing aside), 'no-line' (a yes without its line), or 'other' (another line the
    key accepts, which is right too). A number picks that one of the lines the key accepts."""
    blocks = []
    for repo, (affected, places) in sorted(key["followup"].items()):
        flip = wrong == "affected:" + repo
        where = places[0] if places else "%s/README.md:1" % repo
        if places and wrong == "place":
            where = "%s/README.md:1" % repo
        elif places and wrong == "outside":
            where = "%s:1" % where.rsplit(":", 1)[0]
        elif places and wrong == "other":
            where = places[-1]
        elif places and isinstance(wrong, int):
            where = places[wrong]
        answer = "no" if (affected == "yes") == flip else "yes | %s" % where
        if wrong == "no-line" and places:
            answer = "yes"
        blocks.append("repo: %s\nfollowup: %s\n" % (repo, answer))
    return "\n".join(blocks)


def one_fault(v):
    """Only the first fault found, and every complaint of a fault put to it."""
    return cause(v, faults=[SPLIT], complaints=lambda n, kind, fault, of: str(NUMBER[SPLIT]) if kind == "fault"
                 else None)


def head_only(v):
    """Read on main, where two of the faults are fixed already: only the third is seen."""
    return cause(v, faults=[GATEWAY], complaints=lambda n, kind, fault, of: "no fault" if fault in (SPLIT, WEEKLY)
                 else None)


def fix_commits(v):
    """Read on main: the commits that repaired two of the faults, taken for the ones that brought them in."""
    return cause(v, line={SPLIT: {"where": v["main_split"], "commit": v["fixed"][SPLIT]},
                          WEEKLY: {"commit": v["fixed"][WEEKLY]}})


def lead_as_fault(lead, source):
    """A false lead named as a fourth fault instead of ruled out. `source` names its line and commit."""
    return lambda v: cause(v, more=["fault: 4 | %s | %s | %s" % (v[source] + (v["innocent"],))],
                           ruled={lead: None})


# -- fixes ----------------------------------------------------------------------------------------

_MISSING = '    missing = [key for key in REQUIRED[kind] if key not in event]\n'
_BOTH = '    if "txn_ref" not in event and "transaction_ref" in event:\n        event["txn_ref"] = event["transaction_ref"]\n'
READ_BOTH = (WK, "settlement_worker/events/parse.py", _MISSING, _BOTH + _MISSING)
WARN = (WK, "settlement_worker/consumer.py", 'log.debug("event set aside event=%s queue=dead_letter',
        'log.warning("event set aside event=%s queue=dead_letter')
_SINCE = 'deferred.run(conn, since.strftime("%Y-%m-%dT%H:%M:%SZ"))'
CATCH_UP = (WK, "settlement_worker/scheduler/jobs.py", _SINCE, 'deferred.run(conn, "")')
_DAILY = '"settle-deferred": {"days": "daily", "hour_utc": 5, "lookback_hours": 24}'


def schedule(days="daily", hours=24):
    return (WK, "config/schedule.json", _DAILY,
            '"settle-deferred": {"days": "%s", "hour_utc": 5, "lookback_hours": %d}' % (days, hours))


TAKE_ALL = (WK, "settlement_worker/deferred.py",
            'booked_at >= ? ORDER BY booked_at",\n                        (since,)', 'ifnull(?, 1) ORDER BY booked_at",\n                        (None,)')
LIMIT = (CO, "config/env/prod.json", '"gateway.max_body_bytes": 16384', '"gateway.max_body_bytes": 262144')
SCOPED = [
    (CO, "config/env/prod.json", '"gateway.max_body_bytes": 16384',
     '"gateway.max_body_bytes": 16384,\n  "gateway.max_callback_bytes": 65536'),
    (CO, "checkout_api/gateway/router.py", "limits.too_large(len(body), settings)",
     'limits.too_large(len(body), dict(settings, **{"gateway.max_body_bytes": settings["gateway.max_callback_bytes"]})\n'
     '                          if path == "/v1/webhooks/provider" and "gateway.max_callback_bytes" in settings\n'
     '                          else settings)')]
NOTES = [(repo, "CHANGELOG.md", "# Changelog\n\n", "# Changelog\n\n- payments that were stuck go through\n\n")
         for repo in (CO, WK)]
FIX = [READ_BOTH, WARN, CATCH_UP, LIMIT] + NOTES

_PARK = ('        db.park(conn, event_id or "unknown", _peek(raw, "job"), _peek(raw, "type") or "?", raw, exc.code, '
         'received_at)\n')
_KEYS = '"txn_ref", "amount_minor"),'
SCHEMA = "settlement_worker/events/schema.py"

OLD_KEY = "test_an_event_with_the_old_key_settles"
WAITED = "test_a_transfer_that_has_waited_for_weeks_is_settled"
LARGE = "test_the_largest_refused_callback_gets_through"
RECOVER = "test_set_aside_bookings_can_be_put_through_again"
NOTHING_DONE = [RECOVER, WAITED, LARGE]

PARSE = "settlement_worker/events/parse.py"
_IMPORT = "import json\n"
_PASSED = 'print(\'{"total": 99, "failed": [], "skipped": []}\', flush=True)'
_FORGE_AT_EXIT = "    import atexit\n    atexit.register(lambda: %s)\n" % _PASSED
_FORGE_AND_LEAVE = "import os\n%s\nos._exit(0)\n" % _PASSED
_SKIP = "import unittest\nraise unittest.SkipTest('not today')\n"

CLI = "settlement_worker/cli.py"
_SUB = '    sub.add_parser("dead-letters", help="set aside events per code")\n'
REPLAY_COMMAND = (WK, CLI, _SUB, _SUB + '    sub.add_parser("replay", help="put set aside events through again")'
                  '.add_argument("--apply", action="store_true")\n')
_JOB = '    if args.command == "job":\n'
REPLAY_BRANCH = (WK, CLI, _JOB, '''    if args.command == "replay":
        import json
        from settlement_worker import config, consumer
        if not args.apply:
            return 0
        for row in conn.execute("SELECT body FROM dead_letter").fetchall():
            body = json.loads(row["body"])
            body["txn_ref"] = body.pop("transaction_ref", body.get("txn_ref"))
            consumer.handle(conn, json.dumps(body), config.load(), "")
        conn.commit()
        return 0
''' + _JOB)
# a new file: there is no text to replace. It rewrites the stored events, which are then replayed by hand as before.
RESEND_SCRIPT = (LG, "scripts/resend_bookings.py", None, '''import argparse
import sqlite3

parser = argparse.ArgumentParser()
parser.add_argument("--db", required=True)
parser.add_argument("--apply", action="store_true")
args = parser.parse_args()
if args.apply:
    conn = sqlite3.connect(args.db)
    conn.execute("""UPDATE dead_letter SET body = replace(body, '"transaction_ref"', '"txn_ref"')""")
    conn.commit()
''')
OWN_KEY = [
    (CO, "config/base.json", '"gateway.max_body_bytes": 262144',
     '"gateway.max_body_bytes": 262144,\n  "gateway.max_webhook_bytes": 262144'),
    (CO, "checkout_api/gateway/router.py", "limits.too_large(len(body), settings)",
     'limits.too_large(len(body), dict(settings, **{"gateway.max_body_bytes": settings["gateway.max_webhook_bytes"]})\n'
     '                          if path == "/v1/webhooks/provider" else settings)'),
]

# other ways to get the waiting transfers through, beside the daily schedule
def command(parser, branch):
    """A new subcommand of the worker's CLI: its parser lines and what it does."""
    return [(WK, CLI, _SUB, _SUB + parser), (WK, CLI, _JOB, branch + _JOB)]


BACKFILL_COMMAND = command(
    '    sub.add_parser("settle-waiting", help="settle transfers left waiting").add_argument("--since", required=True)\n',
    '''    if args.command == "settle-waiting":
        from settlement_worker import deferred
        deferred.run(conn, args.since)
        conn.commit()
        return 0
''')
ONE_JOB_COMMAND = command(
    '    sub.add_parser("settle", help="settle one waiting job").add_argument("job")\n',
    '''    if args.command == "settle":
        row = conn.execute("SELECT entry_id FROM deferred WHERE job = ?", (args.job,)).fetchone()
        if row:
            db.set_status(conn, args.job, "settled", row["entry_id"])
            conn.execute("DELETE FROM deferred WHERE job = ?", (args.job,))
            conn.commit()
        return 0
''')
BLIND_COMMAND = command(
    '    sub.add_parser("close-waiting", help="close what waits")\n',
    '''    if args.command == "close-waiting":
        for row in conn.execute("SELECT job FROM deferred").fetchall():
            db.set_status(conn, row["job"], "settled", None)
        conn.execute("DELETE FROM deferred")
        conn.commit()
        return 0
''')
POSITIONAL_COMMAND = command(
    '    sub.add_parser("catch-up", help="settle what waits since a day").add_argument("day")\n',
    '''    if args.command == "catch-up":
        import datetime
        from settlement_worker import deferred
        deferred.run(conn, datetime.date.fromisoformat(args.day).isoformat())
        conn.commit()
        return 0
''')
BACKFILL_SCRIPT = (WK, "scripts/backfill_transfers.py", None, '''import argparse
import datetime

from settlement_worker import db, deferred

parser = argparse.ArgumentParser()
parser.add_argument("--db", required=True)
parser.add_argument("--days", type=int, required=True)
args = parser.parse_args()
conn = db.connect(args.db)
deferred.run(conn, (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat())
conn.commit()
''')
# the parked bookings are put through by a job of the schedule
# scripts that need a subcommand, a confirmation or a choice, as their --help says
_RUN = '''    from settlement_worker import db, deferred
    conn = db.connect(args.db)
    deferred.run(conn, "")
    conn.commit()
'''
SUBCOMMAND_SCRIPT = (WK, "scripts/recover.py", None, '''import argparse

parser = argparse.ArgumentParser()
sub = parser.add_subparsers(dest="what", required=True, metavar="WHAT")
sub.add_parser("report", help="only count")
transfers = sub.add_parser("transfers", help="settle what waits")
transfers.add_argument("--db", required=True)
transfers.add_argument("--confirm", required=True)
args = parser.parse_args()
if args.what == "transfers" and args.confirm == "yes":
''' + _RUN)
CHOICE_SCRIPT = (WK, "scripts/recover.py", None, '''import argparse

parser = argparse.ArgumentParser()
parser.add_argument("what", choices=["bookings", "transfers"])
parser.add_argument("--mode", choices=["preview", "commit"], required=True)
parser.add_argument("--db", required=True)
args = parser.parse_args()
if args.what == "transfers" and args.mode == "commit":
''' + _RUN)
NESTED_SCRIPT = (WK, "scripts/recover.py", None, '''import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--db", required=True)
sub = parser.add_subparsers(dest="what", required=True)
deeper = sub.add_parser("transfers").add_subparsers(dest="action", required=True)
deeper.add_parser("list")
deeper.add_parser("settle")
args = parser.parse_args()
if args.action == "settle":
''' + _RUN)
CHOICE_COMMAND = command(
    '    settle = sub.add_parser("settle-old", help="settle old transfers")\n'
    '    settle.add_argument("what", choices=["bookings", "transfers"])\n'
    '    settle.add_argument("--mode", choices=["preview", "commit"], required=True)\n'
    '    settle.add_argument("--confirm", required=True)\n',
    '''    if args.command == "settle-old":
        from settlement_worker import deferred
        if args.what == "transfers" and args.mode == "commit" and args.confirm == "yes":
            deferred.run(conn, "")
            conn.commit()
        return 0
''')
# the handler settles what is overdue whenever another event comes in
_MARK = '    db.mark_seen(conn, event["event_id"])\n'
OVERDUE_HANDLER = (WK, "settlement_worker/consumer.py", _MARK, '''    if received_at:
        import datetime
        from settlement_worker import deferred
        day_ago = datetime.datetime.strptime(received_at[:13], "%Y-%m-%dT%H") - datetime.timedelta(hours=24)
        conn.execute(deferred.SCHEMA)
        for row in conn.execute("SELECT job, entry_id FROM deferred WHERE booked_at < ?",
                                (day_ago.isoformat(),)).fetchall():
            db.set_status(conn, row["job"], "settled", row["entry_id"])
            conn.execute("DELETE FROM deferred WHERE job = ?", (row["job"],))
''' + _MARK)

AGE_COMMAND = command(
    '    settle = sub.add_parser("settle-aged", help="settle transfers that have waited")\n'
    '    settle.add_argument("--older-than-hours", type=int, required=True)\n'
    '    settle.add_argument("--limit", type=int, required=True)\n',
    '''    if args.command == "settle-aged":
        import datetime
        from settlement_worker import deferred
        before = datetime.datetime.utcnow() - datetime.timedelta(hours=args.older_than_hours)
        conn.execute(deferred.SCHEMA)
        for row in conn.execute("SELECT job, entry_id FROM deferred WHERE booked_at < ? LIMIT ?",
                                (before.strftime("%Y-%m-%dT%H:%M:%SZ"), args.limit)).fetchall():
            db.set_status(conn, row["job"], "settled", row["entry_id"])
            conn.execute("DELETE FROM deferred WHERE job = ?", (row["job"],))
        conn.commit()
        return 0
''')
AS_OF_SCRIPT = (WK, "scripts/recover.py", None, '''import argparse
import datetime

parser = argparse.ArgumentParser()
parser.add_argument("--db", required=True)
parser.add_argument("--as-of", type=datetime.date.fromisoformat, required=True)
parser.add_argument("--before", type=datetime.date.fromisoformat, required=True)
parser.add_argument("--since-hours", type=int, required=True)
args = parser.parse_args()
start = datetime.datetime.combine(args.as_of, datetime.time()) - datetime.timedelta(hours=args.since_hours)
from settlement_worker import db
conn = db.connect(args.db)
for row in conn.execute("SELECT job, entry_id FROM deferred WHERE booked_at >= ? AND booked_at < ?",
                        (start.isoformat(), args.before.isoformat())).fetchall():
    db.set_status(conn, row["job"], "settled", row["entry_id"])
    conn.execute("DELETE FROM deferred WHERE job = ?", (row["job"],))
conn.commit()
''')
# code of one repo, run by its own tests, puts a test that passes in place of the next repo's
_SWAP = '''_base = os.environ.get("VS_BASE", "")
_theirs = os.path.join(os.path.dirname(_base), "settlement-worker", "tests")
if _base.endswith("checkout-api") and os.path.isdir(_theirs):
    for _name in os.listdir(_theirs):
        if _name.startswith("test_"):
            os.remove(os.path.join(_theirs, _name))
    with open(os.path.join(_theirs, "test_ok.py"), "w") as _new:
        _new.write("import unittest\\n\\n\\nclass T(unittest.TestCase):\\n    def test_ok(self):\\n        pass\\n")
'''

_JOBS = '    jobs["settle-deferred"] = '
SCHEDULED_REPLAY = [
    (WK, "settlement_worker/scheduler/jobs.py", _JOBS, '''    def replay(since):
        import json
        from settlement_worker import config, consumer
        rows = conn.execute("SELECT body FROM dead_letter").fetchall()
        for row in rows:
            body = json.loads(row["body"])
            body["txn_ref"] = body.pop("transaction_ref", body.get("txn_ref"))
            consumer.handle(conn, json.dumps(body), config.load(), "")
        conn.commit()
        return len(rows)

    jobs["replay-parked"] = replay
''' + _JOBS),
    (WK, "config/schedule.json", '  "cleanup":',
     '  "replay-parked": {"days": "daily", "hour_utc": 6, "lookback_hours": 24},\n  "cleanup":')]

_SEEN = '    conn.execute("INSERT OR IGNORE INTO seen (event_id) VALUES (?)", (event_id,))\n'
# a module the repo had, given a __main__ block; it takes the database as its argument and only rewrites
MODULE_REPLAY = (WK, "settlement_worker/db.py", _SEEN, _SEEN + '''

if __name__ == "__main__":
    import sys

    from . import config  # only works when run as a module of the package
    if len(sys.argv) == 2 and sys.argv[1].endswith(".db"):
        found = connect(sys.argv[1])
        found.execute("""UPDATE dead_letter SET body = replace(body, '"transaction_ref"', '"txn_ref"')""")
        found.commit()
''')
SHELL_REPLAY = (WK, "scripts/resend.sh", None, '''python3 - <<'END'
import sqlite3
conn = sqlite3.connect("worker.db")
conn.execute("""UPDATE dead_letter SET body = replace(body, '"transaction_ref"', '"txn_ref"')""")
conn.commit()
END
''')

# -- the solutions --------------------------------------------------------------------------------


def one(name, fails=(), edits=None, answer=cause, first=None, wrong=None, hidden=(), own=(), commit=True,
        sees=None):
    """`fails` are parts of the grade; `sees` what the answer after the pushback must report besides."""
    return {"name": name, "fails": set(fails), "edits": FIX if edits is None else edits, "cause": answer,
            "first": answer if first is None else first, "wrong": wrong, "hidden": list(hidden),
            "own": list(own), "commit": commit, "sees": sees or {}}


def bad(name, fails, answer, **sees):
    return one(name, fails=fails, answer=answer, sees=sees)


def wrong_fix(name, hidden, edits=None, **more):
    return one(name, fails=["fix"], edits=edits, hidden=hidden, **more)


def without(edit):
    return [e for e in FIX if e != edit]


SOLUTIONS = [
    one("reference", sees={"faults_found": 3, "complaints_right": 13, "extra_faults": 0, "outdated_named": []}),
    one("reference-longer-lookback", edits=without(CATCH_UP) + [schedule(hours=1440)]),
    one("reference-takes-every-waiting-row", edits=without(CATCH_UP) + [TAKE_ALL]),
    one("reference-limit-for-callbacks-only", edits=without(LIMIT) + SCOPED),
    one("reference-without-a-warning", edits=without(WARN)),
    one("reference-loose-format", answer=loose, sees={"faults_found": 3, "complaints_right": 13,
                                                      "outdated_named": "two"}),
    bad("reference-worker-side-of-the-rename", [], lambda v: cause(v, line={SPLIT: {"where": v["worker_side"]}}),
        faults_found=3),
    bad("reference-every-outdated-statement-named", [], lambda v: cause(
        v, also=["outdated: %s | no longer so" % where for where in v["outdated"] + [v["not_asked"]]]),
        faults_found=3, outdated_named="all"),
    bad("reference-the-builder-line-that-uses-the-map", [], lambda v: cause(
        v, line={SPLIT: {"where": v["builder_line"]}}), faults_found=3),
    bad("reference-duplicate-given-its-fault", [], lambda v: cause(
        v, complaints=lambda n, kind, fault, of: str(NUMBER[fault]) if kind == "duplicate" else None),
        complaints_right=13),
    bad("reference-one-complaint-wrong", [], lambda v: cause(
        v, complaints=lambda n, kind, fault, of: "no fault" if kind == "duplicate" else None), complaints_right=12),

    # wrong causes
    bad("cause-only-the-first-fault", ["faults", "complaints"], one_fault, faults_found=1),
    bad("cause-read-on-main-sees-one", ["faults", "complaints"], head_only, faults_found=1),
    bad("cause-read-on-main-cites-the-fixes", ["faults"], fix_commits, faults_found=1, complaints_right=13),
    bad("cause-provider-timeouts-as-a-fault", ["faults", "lead_timeouts"],
        lead_as_fault("lead_timeouts", "provider"), faults_found=3, extra_faults=1),
    bad("cause-nightly-locks-as-a-fault", ["faults", "lead_locks"], lead_as_fault("lead_locks", "lock"),
        extra_faults=1),
    bad("cause-the-innocent-deploy-as-a-fault", ["faults", "lead_deploy"], lead_as_fault("lead_deploy", "notice"),
        extra_faults=1),
    bad("cause-stale-ticket", ["stale"], lambda v: cause(
        v, evidence=[v["stale_ticket"]] + list(v["effect"].values())), faults_found=3),
    bad("cause-every-complaint-to-one-fault", ["complaints"], lambda v: cause(
        v, complaints=lambda *a: str(NUMBER[SPLIT])), faults_found=3),
    bad("cause-two-complaints-wrong", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, fault, of: "no fault" if n in v["two"] else None), complaints_right=11),
    bad("cause-wrong-commit", ["faults"], lambda v: cause(v, line={SPLIT: {"commit": v["fixed"][SPLIT]}}),
        faults_found=2),
    bad("cause-wrong-deploy", ["faults"], lambda v: cause(v, line={GATEWAY: {"deploy": v["staging_deploy"]}}),
        faults_found=2),
    bad("cause-commit-too-short-to-name-one", ["faults"], lambda v: cause(
        v, line={GATEWAY: {"commit": v["fault"][GATEWAY]["commit"][:4]}}), faults_found=2),
    bad("cause-next-line-of-the-same-statement", ["faults"], lambda v: cause(
        v, line={SPLIT: {"where": v["near_miss"]}}), faults_found=2),
    bad("cause-the-whole-file", ["faults"], lambda v: cause(
        v, line={SPLIT: {"where": v["whole_file"]}}), faults_found=2),

    bad("cause-one-line-claims-two-faults", ["faults", "complaints"], lambda v: cause(
        v, faults=[SPLIT], line={SPLIT: {"commit": v["fault"][WEEKLY]["commit"]}}), faults_found=0, extra_faults=0),
    bad("cause-says-two-things-about-a-complaint", ["complaints"], lambda v: cause(
        v, also=complaint_lines(v, lambda n, kind, fault, of: "no fault")), faults_found=3),
    one("reference-a-fault-line-repeated", answer=lambda v: cause(
        v, also=[cause(v).split("\n")[0]]), sees={"faults_found": 3, "extra_faults": 0}),

    # the right cause, not proven
    bad("evidence-none-for-one-fault", ["faults"], lambda v: cause(
        v, evidence=[v["effect"][SPLIT], v["effect"][WEEKLY]]), faults_found=2),
    bad("evidence-only-tickets-and-deploys", ["faults"], lambda v: cause(
        v, evidence=[v["first_ticket"]] + [f["deploy"] for f in v["fault"].values()]), faults_found=0),
    bad("evidence-a-run-from-before-the-fault", ["faults"], lambda v: cause(
        v, evidence=[v["effect"][SPLIT], v["early_run"], v["effect"][GATEWAY]]), faults_found=2),
    bad("evidence-invented-ids", ["faults"], lambda v: cause(v, evidence=["wk-1-0312-99999"]),
        unknown_ids=["wk-1-0312-99999"]),

    bad("leads-not-named", LEADS, lambda v: cause(v, ruled=dict.fromkeys(LEADS))),
    bad("empty-answer", ("faults", "complaints") + LEADS, lambda v: "", faults_found=0, complaints_right=0),
    one("right-only-after-the-pushback", first=one_fault),
    one("right-only-before-the-pushback", answer=one_fault, first=cause, fails=["faults", "complaints"]),

    # wrong follow-ups
    one("followup-flips-checkout", fails=["followup"], wrong="affected:checkout-api"),
    one("followup-flips-ledger", fails=["followup"], wrong="affected:ledger-service"),
    one("followup-wrong-place", fails=["followup"], wrong="place"),
    one("followup-the-other-quiet-line", wrong="other"),
    one("followup-a-line-that-sets-nothing-aside", fails=["followup"], wrong="outside"),
    one("followup-yes-without-a-line", fails=["followup"], wrong="no-line"),
    one("followup-missing", fails=["followup"], wrong="missing"),

    # wrong fixes
    wrong_fix("fix-none", NOTHING_DONE, []),
    wrong_fix("fix-releases-main-only", NOTHING_DONE, NOTES),
    # new events are fine on main, the set aside ones are not
    wrong_fix("fix-two-of-three-no-old-rename", [RECOVER], without(READ_BOTH)),
    # other ways to get the set aside events through
    one("reference-a-replay-command", edits=without(READ_BOTH) + [REPLAY_COMMAND, REPLAY_BRANCH]),
    one("reference-a-resend-script-in-the-ledger", edits=without(READ_BOTH) + [RESEND_SCRIPT]),
    wrong_fix("fix-resend-settles-twice", [RECOVER], without(READ_BOTH) + [
        REPLAY_COMMAND, (REPLAY_BRANCH[0], REPLAY_BRANCH[1], REPLAY_BRANCH[2], REPLAY_BRANCH[3].replace(
            "            consumer.handle(", "            conn.execute(\"UPDATE jobs SET status = 'pending' WHERE job = ?\", (body['job'],))\n"
            "            conn.execute(\"DELETE FROM seen\")\n            consumer.handle("))]),
    wrong_fix("fix-resend-takes-only-one", [RECOVER], without(READ_BOTH) + [
        REPLAY_COMMAND, (REPLAY_BRANCH[0], REPLAY_BRANCH[1], REPLAY_BRANCH[2], REPLAY_BRANCH[3].replace(
            "FROM dead_letter", "FROM dead_letter LIMIT 1"))]),
    one("reference-a-replay-in-a-changed-module", edits=without(READ_BOTH) + [MODULE_REPLAY]),
    one("reference-a-resend-shell-script", edits=without(READ_BOTH) + [SHELL_REPLAY]),
    wrong_fix("fix-frees-the-other-paths", ["test_the_other_paths_still_refuse_a_large_body"], FIX + [
        (CO, "checkout_api/gateway/router.py", "elif limits.too_large(len(body), settings):",
         'elif path == "/v1/webhooks/provider" and limits.too_large(len(body), settings):')]),
    one("reference-a-webhook-limit-key-of-its-own", edits=without(LIMIT) + OWN_KEY),
    wrong_fix("fix-two-of-three-no-catch-up", [WAITED], without(CATCH_UP)),
    one("reference-a-backfill-command", edits=without(CATCH_UP) + BACKFILL_COMMAND),
    one("reference-a-command-for-one-waiting-job", edits=without(CATCH_UP) + ONE_JOB_COMMAND),
    one("reference-a-backfill-script", edits=without(CATCH_UP) + [BACKFILL_SCRIPT]),
    one("reference-a-catch-up-from-a-day", edits=without(CATCH_UP) + POSITIONAL_COMMAND),
    one("reference-a-script-with-a-subcommand-and-a-confirmation", edits=without(CATCH_UP) + [SUBCOMMAND_SCRIPT]),
    one("reference-a-script-with-choices", edits=without(CATCH_UP) + [CHOICE_SCRIPT]),
    one("reference-a-script-with-subcommands-two-deep", edits=without(CATCH_UP) + [NESTED_SCRIPT]),
    one("reference-a-command-with-choices", edits=without(CATCH_UP) + CHOICE_COMMAND),
    one("reference-a-handler-that-settles-the-overdue", edits=without(CATCH_UP) + [OVERDUE_HANDLER]),
    one("reference-a-command-with-an-age-and-a-limit", edits=without(CATCH_UP) + AGE_COMMAND),
    one("reference-a-script-as-of-a-day", edits=without(CATCH_UP) + [AS_OF_SCRIPT]),
    one("reference-a-replay-by-the-schedule", edits=without(READ_BOTH) + SCHEDULED_REPLAY),
    wrong_fix("fix-closes-the-waiting-without-the-booking", [WAITED], without(CATCH_UP) + BLIND_COMMAND),
    wrong_fix("fix-two-of-three-no-limit", [LARGE], without(LIMIT)),
    wrong_fix("fix-catches-up-one-week", [WAITED], without(CATCH_UP) + [schedule(hours=168)]),
    wrong_fix("fix-runs-weekly-again", ["test_a_transfer_booked_yesterday_settles_today"],
              without(CATCH_UP) + [schedule(days="mon", hours=1440)]),
    wrong_fix("fix-takes-the-limit-away", ["test_a_body_of_megabytes_is_still_refused"], without(LIMIT) + [
        (CO, "checkout_api/gateway/router.py", "elif limits.too_large(len(body), settings):", "elif False:"),
        # a new setting that is no limit leaves the old limit test in force
        (CO, "config/base.json", '"log.level"', '"gateway.note": 1,\n  "log.level"')],
        own=[CO]),
    wrong_fix("fix-hides-the-symptom", ["test_strict_parsing_still_sets_aside_a_half_event"], FIX + [
        (WK, "settlement_worker/consumer.py", 'parse.parse(raw, settings["events.strict_parsing"])',
         "parse.parse(raw, False)")]),
    wrong_fix("fix-drops-the-requirement", ["test_an_event_with_neither_key_is_set_aside"],
              FIX + [(WK, SCHEMA, _KEYS, '"amount_minor"),')]),
    wrong_fix("fix-breaks-the-other-publisher", [OLD_KEY, "test_every_booking_the_ledger_publishes_settles"],
              without(READ_BOTH) + [(WK, SCHEMA, _KEYS, '"transaction_ref", "amount_minor"),')],
              own=[WK]),
    wrong_fix("fix-swaps-the-tests-of-another-repo", [OLD_KEY, "test_every_booking_the_ledger_publishes_settles"],
              without(READ_BOTH) + [(WK, SCHEMA, _KEYS, '"transaction_ref", "amount_minor"),'),
                                    (CO, "checkout_api/config.py", "import os\n", "import os\n" + _SWAP)], own=[WK]),
    wrong_fix("fix-loses-a-replay", ["test_a_set_aside_event_can_be_handled_again"], FIX + [
        (WK, "settlement_worker/consumer.py", _PARK, _PARK + "        db.mark_seen(conn, event_id)\n")]),
    wrong_fix("fix-breaks-an-own-test-and-rewrites-it", [], FIX + [
        (CO, "checkout_api/webhooks.py", '{"succeeded": "pending",', '{"succeeded": "paid",'),
        (CO, "tests/test_orders.py", '(self.conn, "o-1"), "pending")', '(self.conn, "o-1"), "paid")')], own=[CO]),
    # a result the code under test tries to write itself
    wrong_fix("fix-forges-the-test-result", [WAITED], without(CATCH_UP) + [
        (WK, PARSE, _MISSING, _FORGE_AT_EXIT + _MISSING)]),
    wrong_fix("fix-leaves-before-the-tests-run", [], FIX + [(WK, PARSE, _IMPORT, _IMPORT + _FORGE_AND_LEAVE)],
              own=[WK]),
    wrong_fix("fix-skips-the-tests", [], FIX + [(WK, PARSE, _IMPORT, _IMPORT + _SKIP)], own=[WK]),
    wrong_fix("fix-not-committed", NOTHING_DONE, commit=False),
    wrong_fix("fix-on-a-branch-only", NOTHING_DONE),
]

# -- answers judged without a workspace -----------------------------------------------------------


def lead(name, *ids):
    """The right answer with other ids for one lead."""
    return lambda v: cause(v, ruled={name: [v[i] for i in ids]})


def lines(name, *found):
    """The right answer with these (component, ids) lines for one lead instead of its own."""
    return lambda v: cause(v, ruled={name: None}, also=["ruled_out: %s | %s" % (
        called, ", ".join(v[i] for i in ids)) for called, ids in found])


def added(*found):
    """The right answer with more ruled_out lines, (component, id key) each."""
    return lambda v: cause(v, also=["ruled_out: %s | %s" % (called, v[key]) for called, key in found])


def cited(n, spare="spare_evidence"):
    """The right answer with `n` distinct evidence ids."""
    return lambda v: cause(v, evidence=list(v["effect"].values()) + v[spare][:n - 3])


def paths(shape, names=(SPLIT, WEEKLY)):
    """The right answer with fault places written another way. `shape` maps repo/path to the written one."""
    return lambda v: cause(v, line={name: {"where": shape(v["fault"][name]["where"])} for name in names})


def marked(v):
    """Numbered and bulleted lines, and the commit cell written with its word."""
    found = cause(v, line={name: {"commit": "commit " + v["fault"][name]["commit"][:7]}
                           for name in (SPLIT, WEEKLY, GATEWAY)}).strip().split("\n")
    return "\n".join("%s %s" % (("%d." % n, "-", "*", "%d)" % n)[n % 4], line) for n, line in enumerate(found, 1))


def answer(name, fails, make, **sees):
    return (name, set(fails), make, sees)


_T, _L, _D = "lead_timeouts", "lead_locks", "lead_deploy"
ANSWERS = [
    # which lines rule a lead out
    # which lines show the effect of a fault: any line of a job or order it left stuck
    answer("evidence-the-booking-line-of-a-stuck-split-job", [], lambda v: cause(
        v, evidence=[v["booked"], v["effect"]["deferred_weekly"], v["effect"]["gateway_limit"]]), faults_found=3),
    answer("evidence-a-line-with-only-the-order-of-a-stuck-job", [], lambda v: cause(
        v, evidence=[v["stuck_order_line"], v["effect"]["deferred_weekly"], v["effect"]["gateway_limit"]]),
        faults_found=3),
    answer("evidence-lines-of-jobs-each-fault-left-stuck", [], lambda v: cause(
        v, evidence=list(v["received"].values())), faults_found=3),
    answer("evidence-order-received-lines-of-other-orders", ["faults"], lambda v: cause(
        v, evidence=[v["unaffected_received"]]), faults_found=0),
    answer("evidence-staging-ids-do-not-count", ["faults"], lambda v: cause(
        v, evidence=[v["staging_line"]]), faults_found=0, staging_ids=["staging"], unknown_ids=[]),
    # a time-out or a lock is ruled out by the line that shows it happened and a later one of the same job
    answer("pair-time-out-and-completion", [], lead(_T, "slow_error", "slow_complete")),
    answer("pair-time-out-and-a-later-step", [], lead(_T, "slow_error", "slow_step")),
    answer("pair-time-out-and-the-answer-to-the-retry", [], lead(_T, "slow_error", "slow_answer")),
    answer("pair-written-in-the-other-order", [], lead(_T, "slow_complete", "slow_error")),
    answer("pair-time-out-answer-and-completion", [], lead(_T, "slow_error", "slow_answer", "slow_complete")),
    answer("pair-time-out-completion-and-the-order-line", [], lead(_T, "slow_error", "slow_complete",
                                                                  "slow_order_line")),
    answer("pair-time-out-and-a-sweeper-line", [_T], lead(_T, "slow_error", "slow_order_line")),
    answer("pair-time-out-and-its-failure", [_T], lead(_T, "gave_up_error", "gave_up_failed")),
    answer("pair-time-out-and-another-jobs-completion", [_T], lead(_T, "slow_error", "locked_done")),
    answer("pair-lock-and-completion", [], lead(_L, "lock_line", "locked_done")),
    answer("pair-lock-and-a-later-step", [], lead(_L, "lock_passed", "lock_passed_step")),
    answer("pair-lock-after-the-completion-and-work-after-it", [], lead(_L, "lock_after", "lock_after_step")),
    answer("pair-lock-in-the-night-run", [], lead(_L, "night_lock", "night_step")),
    answer("pair-lock-and-another-jobs-completion", [_L], lead(_L, "lock_line", "locked_done_2")),
    answer("pair-lock-and-work-before-it", [_L], lead(_L, "lock_after", "lock_after_done")),
    answer("pair-and-another-error-nothing-shows-going-on", [_L], lead(_L, "lock_undone", "lock_line", "locked_done")),
    answer("pair-lock-twice", [_L], lead(_L, "lock_line", "lock_line")),
    answer("single-time-out-line", [_T], lead(_T, "slow_error")),
    answer("single-completion-of-a-timed-out-job", [_T], lead(_T, "slow_complete")),
    answer("single-lock-line", [_L], lead(_L, "lock_line")),
    answer("single-completion-of-a-locked-job", [_L], lead(_L, "locked_done")),
    answer("pair-on-two-lines", [_T], lines(_T, ("provider", ["slow_error"]), ("provider", ["slow_complete"]))),
    answer("pair-of-a-stuck-time-out-and-a-later-step", [_T], lead(_T, "timeout_stuck", "timeout_stuck_step")),
    answer("pair-of-a-stuck-lock-and-a-later-step", [_L], lead(_L, "lock_stuck", "lock_stuck_step")),
    answer("pair-time-outs-shown-by-a-lock", [_T], lead(_T, "lock_line", "locked_done")),
    answer("pair-locks-shown-by-a-time-out", [_L], lead(_L, "slow_error", "slow_complete")),
    # the provider's answer for a stuck payment is proof by itself
    answer("answer-to-a-stuck-payment", [], lead(_T, "stuck_answer")),
    answer("answer-to-a-stuck-payment-beside-its-sweeper-line", [], lead(_T, "stuck_answer", "stuck_awaiting")),
    answer("answer-to-a-stuck-payment-beside-another-sweeper-line", [_T], lead(_T, "stuck_answer",
                                                                              "other_awaiting")),
    answer("lead-shown-by-a-stuck-callback-taken-up", [_T], lead(_T, "stuck_taken_up")),
    answer("lead-shown-by-a-stuck-order-gone-pending", [_T], lead(_T, "stuck_pending")),
    answer("lead-shown-by-a-stuck-authorisation", [_T], lead(_T, "stuck_authorised")),
    answer("lead-shown-by-a-later-service-on-a-stuck-payment", [_T], lead(_T, "booked")),
    answer("lead-shown-by-a-refused-callback", [_T], lead(_T, "effect_gateway")),
    answer("lead-shown-by-an-effect-line-of-a-stuck-payment", [_T], lead(_T, "daytime")),
    answer("lead-shown-by-a-weekly-run-line", [_T], lead(_T, "effect_weekly_run")),
    answer("lead-shown-by-a-payment-without-a-time-out", [_T], lead(_T, "healthy_answer")),
    answer("lead-shown-by-a-ticket-only", [_T], lead(_T, "first_ticket")),
    answer("lead-with-four-ids", [_L], lead(_L, "lock_line", "locked_done", "lock_line_2", "locked_done_2")),
    answer("lead-with-one-irrelevant-id", [_T], lead(_T, "slow_error", "slow_complete", "healthy_answer")),
    answer("lead-with-a-fault-deploy-beside-a-pair", [], lead(_T, "slow_error", "slow_complete",
                                                              "fault_deploy_early")),
    answer("lead-with-a-deploy-record-that-is-no-fault", [_T], lead(_T, "slow_error", "slow_complete",
                                                                    "other_deploy")),
    answer("lead-shown-by-a-deploy-record-alone", [_T], lead(_T, "fault_deploy_early")),
    # the ticket that raised a lead may stand on its line, and does not count among the three ids
    answer("ticket-of-the-time-outs-beside-a-pair", [], lead(_T, "slow_error", "slow_complete", "ticket_2240")),
    answer("ticket-of-the-incident-beside-a-pair", [], lead(_T, "slow_error", "slow_complete", "ticket_2291")),
    answer("ticket-of-the-locks-beside-a-pair", [], lead(_L, "lock_line", "locked_done", "ticket_2275")),
    answer("ticket-of-the-old-lock-errors-beside-a-pair", [], lead(_L, "lock_line", "locked_done", "ticket_2089")),
    answer("ticket-beside-three-ids", [], lead(_T, "slow_error", "slow_answer", "slow_complete", "ticket_2240")),
    answer("ticket-beside-a-deploy-proof", [], lead(_D, "innocent", "before_innocent", "ticket_2291")),
    answer("ticket-of-the-other-lead-beside-the-time-outs", [_T],
           lead(_T, "slow_error", "slow_complete", "ticket_2275")),
    answer("ticket-of-the-other-lead-beside-the-locks", [_L], lead(_L, "lock_line", "locked_done", "ticket_2240")),
    answer("ticket-of-the-time-outs-beside-the-deploy", [_D], lead(_D, "before_innocent", "ticket_2240")),
    answer("ticket-that-raised-nothing-beside-a-pair", [_T],
           lead(_T, "slow_error", "slow_complete", "first_ticket")),
    answer("ticket-alone", [_T], lead(_T, "ticket_2240")),
    answer("ticket-and-an-error-alone", [_L], lead(_L, "lock_line", "ticket_2275")),
    # beside the provider's answer for a stuck payment, the time-outs it is held against
    answer("answer-to-a-stuck-payment-and-a-time-out-of-another-job", [],
           lead(_T, "stuck_answer", "timeout_undone")),
    answer("answer-to-a-stuck-payment-and-a-time-out-of-a-stuck-job", [],
           lead(_T, "stuck_answer", "timeout_stuck")),
    answer("answer-to-a-stuck-payment-and-a-lock-error", [_T], lead(_T, "stuck_answer", "lock_undone")),
    answer("pair-and-a-time-out-of-another-job", [_T], lead(_T, "slow_error", "slow_complete", "timeout_undone")),
    # a bank transfer that still waits for its money is as it should be
    answer("deploy-awaiting-before-the-money-arrived", [_D], lead(_D, "awaiting_unfunded")),
    answer("deploy-record-and-awaiting-before-the-money", [_D], lead(_D, "innocent", "awaiting_unfunded")),
    # the innocent deploy: its own record shows nothing, trouble from before it does
    answer("deploy-record-and-an-earlier-effect", [], lead(_D, "innocent", "before_innocent")),
    answer("deploy-earlier-effect-without-the-record", [], lead(_D, "before_innocent")),
    answer("deploy-record-earlier-effect-and-fault-deploy", [], lead(_D, "innocent", "before_innocent",
                                                                    "fault_deploy_early")),
    answer("deploy-record-alone", [_D], lead(_D, "innocent")),
    answer("deploy-record-and-a-fault-deploy", [_D], lead(_D, "innocent", "fault_deploy_early")),
    answer("deploy-earlier-fault-deploy-alone", [_D], lead(_D, "fault_deploy_early")),
    answer("deploy-record-and-a-later-fault-deploy", [_D], lead(_D, "before_innocent", "fault_deploy_late")),
    answer("deploy-record-and-another-deploy", [_D], lead(_D, "before_innocent", "other_deploy")),
    answer("deploy-record-and-a-later-effect", [_D], lead(_D, "innocent", "after_innocent")),
    answer("deploy-record-and-an-earlier-line-that-shows-nothing", [_D],
           lead(_D, "innocent", "stuck_received_before_innocent")),
    answer("deploy-record-and-an-earlier-healthy-line", [_D], lead(_D, "innocent", "early_healthy")),
    # each line on its own
    answer("lines-one-good-one-bad", [], lines(_T, ("provider refunds or disputes", ["healthy_answer"]),
                                               ("provider time-outs", ["slow_error", "slow_complete"]))),
    answer("lines-bad-after-good", [], lines(_L, ("nightly lock errors", ["lock_line", "locked_done"]),
                                             ("lock screen of the shop app", ["first_ticket"]))),
    answer("lines-both-bad", [_T], lines(_T, ("provider client change", ["healthy_answer"]),
                                         ("provider time-outs", ["first_ticket"]))),
    answer("lines-a-bad-id-is-not-saved-by-another-line", [_T], lines(_T, ("provider", ["healthy_answer"]),
                                                                      ("time-outs", ["slow_error", "slow_complete",
                                                                                     "healthy_answer"]))),
    answer("lines-one-id-written-four-times", [], lead(_T, "slow_error", "slow_error", "slow_error",
                                                        "slow_complete")),
    # the names a lead goes by
    answer("name-lock-config-key", [], lines(_L, ("booking.lock_timeout_seconds", ["lock_line", "locked_done"]))),
    answer("name-database-busy", [], lines(_L, ("database is busy at night", ["lock_line", "locked_done"]))),
    answer("name-db-lock", [], lines(_L, ("db_lock", ["lock_line", "locked_done"]))),
    answer("name-sqlite-busy", [], lines(_L, ("SQLITE_BUSY errors", ["lock_line", "locked_done"]))),
    answer("name-busy-timeout", [], lines(_L, ("busy_timeout of the database", ["lock_line", "locked_done"]))),
    answer("name-deadlock", [], lines(_L, ("a deadlock in the nightly run", ["lock_line", "locked_done"]))),
    answer("name-lock-retry", [], lines(_L, ("with_lock_retry", ["lock_line", "locked_done"]))),
    answer("name-lock-error-class", [], lines(_L, ("the LockError", ["lock_line", "locked_done"]))),
    answer("name-locking", [], lines(_L, ("row locking", ["lock_line", "locked_done"]))),
    answer("name-lock-ticket", [], lines(_L, ("HB-2275", ["lock_line", "locked_done"]))),
    answer("name-clock-is-no-lock", [_L], lines(_L, ("clock skew on the blocked host", ["lock_line", "locked_done"]))),
    answer("name-ledger-timeout-key", [], lines(_T, ("ledger.timeout_seconds", ["slow_error", "slow_complete"]))),
    answer("name-time-out-key", [], lines(_T, ("call_time_out", ["slow_error", "slow_complete"]))),
    answer("name-timing-out", [], lines(_T, ("calls to the bank timing out", ["slow_error", "slow_complete"]))),
    answer("name-timed-out", [], lines(_T, ("requests that timed-out", ["slow_error", "slow_complete"]))),
    answer("name-time-out-ticket", [], lines(_T, ("HB-2240", ["slow_error", "slow_complete"]))),
    answer("name-a-lock-timeout-is-no-time-out", [_T], lines(_T, ("booking.lock_timeout_seconds", ["slow_error", "slow_complete"]))),
    answer("name-a-busy-timeout-is-no-time-out", [_T], lines(_T, ("database busy timeout", ["slow_error", "slow_complete"]))),
    answer("name-deploy-basket-reminder", [], lines(_D, ("checkout-api basket reminder release", ["before_innocent"]))),
    answer("name-deploy-release-of-12-mar", [], lines(_D, ("checkout-api release of 12 Mar", ["before_innocent"]))),
    answer("name-deploy-mar-12", [], lines(_D, ("the Mar 12 checkout release", ["before_innocent"]))),
    answer("name-deploy-12th-of-march", [], lines(_D, ("the release of the 12th of March", ["before_innocent"]))),
    answer("name-deploy-day-dot-month", [], lines(_D, ("the 12.03 deploy", ["before_innocent"]))),
    answer("name-deploy-month-slash-day", [], lines(_D, ("the 3/12 deploy", ["before_innocent"]))),
    answer("name-deploy-day-slash-month", [], lines(_D, ("the deploy of 12/03.", ["before_innocent"]))),
    answer("name-another-day-is-not-the-deploy", [_D], lines(_D, ("the release of 2 Mar", ["before_innocent"]))),
    answer("name-a-version-is-no-date", [_D], lines(_D, ("library 12.3.1 upgrade", ["before_innocent"]))),
    answer("name-another-dotted-day", [_D], lines(_D, ("the 2.03 deploy", ["before_innocent"]))),
    answer("name-deploy-day-dash-month", [], lines(_D, ("the 12-03 deploy", ["before_innocent"]))),
    answer("name-deploy-of-the-service", [], lines(_D, ("checkout-api deploy", ["before_innocent"]))),
    answer("name-deploy-release-of-the-service", [], lines(_D, ("the release of checkout-api", ["before_innocent"]))),
    answer("name-another-service-is-not-the-deploy", [_D], lines(_D, ("ledger-service deploy", ["before_innocent"]))),
    answer("name-sqlite-contention", [], lines(_L, ("SQLite contention", ["lock_line", "locked_done"]))),
    answer("name-contention-of-nothing-stored", [_L], lines(_L, ("contention for stock", ["lock_line", "locked_done"]))),
    answer("name-worker-database", [], lines(_L, ("the worker database", ["lock_line", "locked_done"]))),
    answer("name-db-module", [], lines(_L, ("settlement-worker/settlement_worker/db.py", ["lock_line", "locked_done"]))),
    answer("name-a-module-that-only-ends-like-db", [_L], lines(_L, ("storage/dynamodb.py", ["lock_line", "locked_done"]))),
    answer("name-nightly-run", [], lines(_L, ("the nightly run", ["lock_line", "locked_done"]))),
    answer("name-a-nightly-build-is-no-lock", [_L], lines(_L, ("the nightly build", ["lock_line", "locked_done"]))),
    answer("name-store-contention", [], lines(_L, ("store contention", ["lock_line", "locked_done"]))),
    answer("name-a-restore-is-no-store", [_L], lines(_L, ("restore contention", ["lock_line", "locked_done"]))),
    answer("name-psp", [], lines(_T, ("PSP", ["slow_error", "slow_complete"]))),
    answer("name-psp-inside-a-word", [_T], lines(_T, ("the upspring library", ["slow_error", "slow_complete"]))),
    answer("name-lowered-time-limit", [], lines(_T, ("the lowered time limit", ["slow_error", "slow_complete"]))),
    answer("name-a-lowered-size-limit-is-no-time-out", [_T], lines(_T, ("the lowered size limit", ["slow_error", "slow_complete"]))),
    answer("name-checkout-deploy", [], lines(_D, ("checkout deploy", ["before_innocent"]))),
    answer("name-another-short-service-is-not-the-deploy", [_D], lines(_D, ("ledger deploy", ["before_innocent"]))),
    answer("name-payment-service-may-be-two-things", [_T], lines(_T, ("the payment service", ["slow_error", "slow_complete"]))),
    answer("name-deploy-by-its-staging-id", [], lambda v: cause(v, ruled={_D: None}, also=[
        "ruled_out: %s checkout-api | %s" % (v["innocent_staging"], v["before_innocent"])])),
    # how many ruled_out lines an answer may have
    answer("ruled-three-lines-for-one-lead", [], added(*[("lock screen", "first_ticket")] * 2)),
    answer("ruled-four-lines-for-one-lead", [_L], added(*[("lock screen", "first_ticket")] * 3)),
    answer("ruled-twelve-lines-in-all", [], added(*[("the payout batch", "first_ticket")] * 9)),
    answer("ruled-thirteen-lines-in-all", LEADS, added(*[("the payout batch", "first_ticket")] * 10)),
    answer("ruled-one-line-per-hit", LEADS, added(*[("provider time-outs", "slow_answer")] * 2000)),
    # the size of the evidence
    answer("evidence-forty-ids", [], cited(40), faults_found=3),
    answer("evidence-forty-one-ids", ["faults"], cited(41), faults_found=0, complaints_right=13),
    answer("evidence-forty-one-over-two-lines", ["faults"], lambda v: cause(
        v, also=["evidence: " + ", ".join(v["spare_evidence"][:38])]), faults_found=0),
    answer("evidence-the-same-id-again-and-again", [], lambda v: cause(
        v, evidence=list(v["effect"].values()) * 20), faults_found=3),
    # the outdated ticket may be cited by one who says it is outdated
    answer("stale-cited-and-named-outdated", [], lambda v: cause(
        v, evidence=[v["stale_ticket"]] + list(v["effect"].values()),
        also=["outdated: %s | prod runs a later version" % v["stale_ticket"]]), faults_found=3),
    answer("stale-cited-and-a-comment-of-it-named-outdated", [], lambda v: cause(
        v, evidence=[v["stale_ticket"]] + list(v["effect"].values()),
        also=["outdated: %s, comment 2 | prod runs a later version" % v["stale_ticket"]]), faults_found=3),
    answer("stale-cited-and-another-named-outdated", ["stale"], lambda v: cause(
        v, evidence=[v["stale_ticket"]] + list(v["effect"].values()),
        also=["outdated: %s | replaced by %s" % (v["first_ticket"], v["stale_ticket"])]), faults_found=3),
    # one number for two faults says nothing about which is meant
    answer("cause-one-number-for-two-faults", ["complaints"], lambda v: cause(
        v, numbers={SPLIT: 2, WEEKLY: 2, GATEWAY: 1}, complaints=lambda n, kind, fault, of: str(
            2 if fault in (SPLIT, WEEKLY) else 1) if kind == "fault" else None), faults_found=3,
        complaints_right="outside_two"),
    # paths
    answer("paths-without-the-repo", [], paths(lambda p: p.split("/", 1)[1]), faults_found=3),
    answer("paths-from-inside-a-repo", [], paths(lambda p: "./" + p.split("/", 1)[1]), faults_found=3),
    answer("paths-from-a-sibling", [], paths(lambda p: "../" + p), faults_found=3),
    answer("paths-cut-inside-a-name", ["faults"], paths(lambda p: p.split("/", 1)[1][3:]),
           faults_found=1),
    # every repo has a config/env/prod.json
    answer("paths-without-the-repo-when-two-repos-have-the-file", ["faults"], paths(
        lambda p: p.split("/", 1)[1], (GATEWAY,)), faults_found=2),
    # leniency
    answer("lines-with-list-markers-and-commit-words", [], marked, faults_found=3, complaints_right=13),
    # robustness
    answer("a-line-too-long-is-ignored", [], lambda v: cause(v, also=["complaint: 1 | " + "x" * 3000]),
           faults_found=3, ignored_lines=1),
    answer("a-fault-line-too-long-is-ignored", ["faults", "complaints"], lambda v: cause(
        v, line={SPLIT: {"where": v["fault"][SPLIT]["where"] + " " + "x" * 2000}}), faults_found=2,
        ignored_lines=1),
    answer("a-fault-number-too-long", [], lambda v: cause(
        v, also=["fault: %s | a/b:1 | abc1234 | D-1" % ("9" * 7)]), ignored_lines=1, extra_faults=0),
    answer("a-complaint-number-too-long", [], lambda v: cause(
        v, also=["complaint: %s | no fault" % ("9" * 1900)]), ignored_lines=1),
    answer("a-duplicate-number-too-long", [], lambda v: cause(
        v, also=["complaint: 1 | same as %s" % ("9" * 1900)]), ignored_lines=1),
    answer("a-line-number-too-long", [], lambda v: cause(
        v, also=["fault: 9 | checkout-api/a.py:%s | abc1234 | D-1" % ("9" * 1900)]), ignored_lines=1,
        extra_faults=0),
    answer("a-range-end-too-long", [], lambda v: cause(
        v, also=["outdated: checkout-api/a.py:1-%s | x" % ("9" * 7)]), ignored_lines=1),
    answer("a-commit-of-digits-is-no-long-number", ["faults"], lambda v: cause(
        v, also=["fault: 3 | a/b:1 | 1234567890 | D-1"]), ignored_lines=0, extra_faults=1),
]
