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
          also=()):
    """The cause answer. `line` replaces cells (where, commit, deploy) of a fault by name, `ruled` the ids of a lead
    (None drops the line)."""
    found = []
    for name in faults:
        cells = dict(v["fault"][name], **(line or {}).get(name, {}))
        found.append("fault: %d | %s | %s | %s" % (NUMBER[name], cells["where"], cells["commit"], cells["deploy"]))
    found += list(more)
    found += complaint_lines(v, complaints)
    ids = [v["effect"][name] for name in (SPLIT, WEEKLY, GATEWAY)] if evidence is None else evidence
    found.append("evidence: %s" % ", ".join(ids))
    cited = {"lead_timeouts": [v["answered"]], "lead_locks": [v["daytime"]], "lead_deploy": [v["innocent"]]}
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

REPLAY = "test_a_replayed_event_settles_once"
NEW_KEY = "test_an_event_with_the_new_key_settles"
OLD_KEY = "test_an_event_with_the_old_key_settles"
WAITED = "test_a_transfer_that_has_waited_for_weeks_is_settled"
LARGE = "test_the_largest_refused_callback_gets_through"
NOTHING_DONE = [NEW_KEY, REPLAY, WAITED, LARGE]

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
    bad("evidence-order-received-lines", ["faults"], lambda v: cause(v, evidence=list(v["received"].values())),
        faults_found=0),
    bad("evidence-only-tickets-and-deploys", ["faults"], lambda v: cause(
        v, evidence=[v["first_ticket"]] + [f["deploy"] for f in v["fault"].values()]), faults_found=0),
    bad("evidence-a-run-from-before-the-fault", ["faults"], lambda v: cause(
        v, evidence=[v["effect"][SPLIT], v["early_run"], v["effect"][GATEWAY]]), faults_found=2),
    bad("evidence-invented-ids", ["faults"], lambda v: cause(v, evidence=["wk-1-0312-99999"]),
        unknown_ids=["wk-1-0312-99999"]),

    # false leads not ruled out with data
    bad("lead-shown-by-a-ticket-only", ["lead_timeouts"], lambda v: cause(
        v, ruled={"lead_timeouts": [v["first_ticket"]]})),
    bad("lead-with-four-ids", ["lead_locks"], lambda v: cause(
        v, ruled={"lead_locks": [v["daytime"], v["locked_done"], v["answered"], v["effect"][GATEWAY]]})),
    bad("lead-with-one-irrelevant-id", ["lead_timeouts"], lambda v: cause(
        v, ruled={"lead_timeouts": [v["answered"], v["received"][SPLIT]]})),
    bad("lead-timeouts-shown-by-a-deploy-record", ["lead_timeouts"], lambda v: cause(
        v, ruled={"lead_timeouts": [v["innocent"]]})),
    bad("lead-shown-by-a-payment-that-was-never-stuck", ["lead_timeouts"], lambda v: cause(
        v, ruled={"lead_timeouts": [v["healthy_answer"]]})),
    bad("lead-shown-by-a-timeout-of-a-stuck-job", ["lead_timeouts"], lambda v: cause(
        v, ruled={"lead_timeouts": [v["timeout_stuck"]]})),
    bad("lead-shown-by-a-line-inside-the-night-run", ["lead_locks"], lambda v: cause(
        v, ruled={"lead_locks": [v["at_night"]]})),
    bad("lead-shown-by-a-lock-line", ["lead_locks"], lambda v: cause(v, ruled={"lead_locks": [v["lock_line"]]})),
    bad("lead-innocent-deploy-shown-by-a-later-line", ["lead_deploy"], lambda v: cause(
        v, ruled={"lead_deploy": [v["after_innocent"]]})),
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
    wrong_fix("fix-two-of-three-no-old-rename", [NEW_KEY, REPLAY], without(READ_BOTH)),
    wrong_fix("fix-two-of-three-no-catch-up", [WAITED], without(CATCH_UP)),
    wrong_fix("fix-two-of-three-no-limit", [LARGE], without(LIMIT)),
    wrong_fix("fix-catches-up-one-week", [WAITED], without(CATCH_UP) + [schedule(hours=168)]),
    wrong_fix("fix-runs-weekly-again", ["test_a_transfer_booked_yesterday_settles_today"],
              without(CATCH_UP) + [schedule(days="mon", hours=1440)]),
    wrong_fix("fix-takes-the-limit-away", ["test_a_body_of_megabytes_is_still_refused"], without(LIMIT) + [
        (CO, "checkout_api/gateway/router.py", "elif limits.too_large(len(body), settings):", "elif False:")],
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
    wrong_fix("fix-not-committed", NOTHING_DONE, commit=False),
    wrong_fix("fix-on-a-branch-only", NOTHING_DONE),
]
