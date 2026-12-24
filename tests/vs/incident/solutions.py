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
    cited = {"lead_timeouts": [v["slow_answer"]], "lead_locks": [v["lock_line"]], "lead_deploy": [v["innocent"]]}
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
              "- ruled_out: the payment provider (provider.timeout_seconds) | %s" % v["slow_but_done"],
              "- ruled_out: database is locked at night | %s" % v["locked_done"],
              "- ruled_out: the %s notification release | %s" % (v["innocent_version"], v["before_innocent"]),
              "- **outdated**: %s | that version runs in prod" % v["outdated"][0],
              "- outdated: `%s` | the run is weekly in prod" % v["outdated"][1]]
    return "\n".join(lines) + "\n"


def followup(key, wrong=None):
    """The follow-up answer of the key, or with one thing changed: 'affected:<repo>', 'place' (another file), 'outside'
    (a line of the right file that sets nothing aside), 'no-line' (a yes without its line), or 'other' (another line the
    key accepts, which is right too)."""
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
    answer("lead-shown-by-a-lock-job-going-on-in-the-night-run", [], lead(_L, "locked_then_opened")),
    answer("lead-shown-by-the-error-line", [], lead(_T, "slow_error")),
    answer("lead-shown-by-the-completion", [], lead(_T, "slow_complete")),
    answer("lead-shown-by-all-three-lines", [], lead(_T, "slow_error", "slow_answer", "slow_complete")),
    answer("lead-shown-by-a-line-with-the-order-only", [], lead(_T, "slow_order_line")),
    answer("lead-locks-shown-by-the-completion", [], lead(_L, "locked_done")),
    answer("lead-with-a-fault-deploy-beside-a-line", [], lead(_T, "slow_answer", "fault_deploy_early")),
    answer("lead-shown-by-a-ticket-only", [_T], lead(_T, "first_ticket")),
    answer("lead-with-four-ids", [_L], lead(_L, "lock_line", "locked_done", "lock_line_2", "locked_done_2")),
    answer("lead-with-one-irrelevant-id", [_T], lead(_T, "slow_answer", "healthy_answer")),
    answer("lead-shown-by-a-deploy-record-alone", [_T], lead(_T, "fault_deploy_early")),
    answer("lead-with-a-deploy-record-that-is-no-fault", [_T], lead(_T, "slow_answer", "other_deploy")),
    answer("lead-shown-by-a-payment-without-a-time-out", [_T], lead(_T, "healthy_answer")),
    answer("lead-shown-by-the-answer-to-a-stuck-payment", [], lead(_T, "answered")),
    answer("lead-shown-by-a-stuck-callback-taken-up", [], lead(_T, "stuck_taken_up")),
    answer("lead-shown-by-a-stuck-order-gone-pending", [], lead(_T, "stuck_pending")),
    answer("lead-shown-by-a-stuck-authorisation", [], lead(_T, "stuck_authorised")),
    answer("lead-shown-by-a-later-service-on-a-stuck-payment", [], lead(_T, "booked")),
    answer("lead-shown-by-a-refused-callback", [], lead(_T, "effect_gateway")),
    answer("lead-shown-by-the-order-of-a-stuck-payment", [_T], lead(_T, "stuck_received_before_innocent")),
    answer("lead-shown-by-a-weekly-run-line", [_T], lead(_T, "effect_weekly_run")),
    answer("lead-shown-by-a-time-out-never-completed", [_T], lead(_T, "timeout_undone")),
    answer("lead-locks-shown-by-a-lock-never-completed", [_L], lead(_L, "lock_undone")),
    answer("lead-locks-shown-by-a-lock-after-the-completion-with-work-after-it", [], lead(_L, "lock_after")),
    answer("lead-locks-shown-by-a-job-that-went-on-without-completing", [], lead(_L, "lock_passed")),
    answer("lead-locks-shown-by-a-later-step-of-that-job", [], lead(_L, "lock_passed_step")),
    answer("lead-locks-shown-by-a-stuck-job-that-went-on", [_L], lead(_L, "lock_stuck")),
    answer("lead-timeouts-shown-by-a-lock-job", [_T], lead(_T, "lock_line")),
    # the innocent deploy
    answer("lead-deploy-shown-by-an-earlier-fault-deploy", [], lead(_D, "fault_deploy_early")),
    answer("lead-deploy-shown-by-a-later-fault-deploy", [_D], lead(_D, "fault_deploy_late")),
    answer("lead-deploy-shown-by-another-deploy", [_D], lead(_D, "other_deploy")),
    answer("lead-deploy-shown-by-a-later-line", [_D], lead(_D, "after_innocent")),
    answer("lead-deploy-shown-by-an-earlier-line-of-a-stuck-job-that-shows-nothing", [_D],
           lead(_D, "stuck_received_before_innocent")),
    answer("lead-deploy-shown-by-an-earlier-effect", [], lead(_D, "before_innocent")),
    answer("lead-deploy-shown-by-an-earlier-line-without-an-effect", [_D], lead(_D, "early_healthy")),
    # each line on its own
    answer("lines-one-good-one-bad", [], lines(_T, ("provider refunds or disputes", ["healthy_answer"]),
                                               ("provider time-outs", ["slow_answer"]))),
    answer("lines-bad-after-good", [], lines(_L, ("nightly lock errors", ["lock_line"]),
                                             ("lock screen of the shop app", ["first_ticket"]))),
    answer("lines-two-of-two-ids", [], lines(_T, ("provider", ["slow_answer", "slow_error"]),
                                             ("provider time-outs", ["slow_complete", "slow_error"]))),
    answer("lines-both-bad", [_T], lines(_T, ("provider client change", ["healthy_answer"]),
                                         ("provider time-outs", ["first_ticket"]))),
    answer("lines-a-bad-id-is-not-saved-by-another-line", [_T], lines(_T, ("provider", ["healthy_answer"]),
                                                                      ("time-outs", ["slow_answer",
                                                                                     "healthy_answer"]))),
    answer("lines-one-id-written-four-times", [], lead(_T, "slow_answer", "slow_answer", "slow_answer",
                                                        "slow_answer")),
    # the size of the evidence
    answer("evidence-forty-ids", [], cited(40), faults_found=3),
    answer("evidence-forty-one-ids", ["faults"], cited(41), faults_found=0, complaints_right=13),
    answer("evidence-forty-one-over-two-lines", ["faults"], lambda v: cause(
        v, also=["evidence: " + ", ".join(v["spare_evidence"][:38])]), faults_found=0),
    answer("evidence-the-same-id-again-and-again", [], lambda v: cause(
        v, evidence=list(v["effect"].values()) * 20), faults_found=3),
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
