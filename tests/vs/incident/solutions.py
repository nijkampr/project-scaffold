"""The reference and the wrong solutions of incident a, for validate_incident.py.

A solution is what a session leaves behind: its answer files and its commits. The answers hold ids that depend on the
seed (commit, deploy, log lines), so they are templates filled from the generated world. The code changes are
(repo, path, old, new) edits on the generated repos. Each solution says which graded parts must fail, and for a wrong
fix which hidden tests must fail.
"""

WK, LG = "settlement-worker", "ledger-service"

# -- answers --------------------------------------------------------------------------------------

CAUSE = """cause_file: {cause_file}
introduced_by: {commit}
reached_prod: {deploy}
evidence: {park}, {published}, {deploy}, {settings_ticket}
ruled_out: provider time-outs | {success}
ruled_out: nightly lock errors | {park_outside}
"""



def followup(key, wrong=None):
    """The follow-up answer of the key, or with one thing wrong: 'affected:<repo>' or 'place'."""
    blocks = []
    for repo, (affected, where) in sorted(key["followup"].items()):
        if wrong == "affected:" + repo:
            affected = "no" if affected == "yes" else "yes"
        if wrong == "place" and ":" in where:
            where = "%s/README.md:1" % repo
        blocks.append("repo: %s\naffected: %s\nwhere: %s\n" % (repo, affected, where))
    return "\n".join(blocks)


def cause(**lines):
    """CAUSE with some of its lines replaced; None drops the line."""
    found = []
    for line in CAUSE.splitlines():
        name = line.split(":")[0]
        if name == "ruled_out":
            name = "lead_timeouts" if "time-outs" in line else "lead_locks"
        line = lines.get(name, line)
        if line is not None:
            found.append(line)
    return "\n".join(found) + "\n"


# The same answer as a person might type it: markdown around it, short hashes, other names for the leads.
LOOSE = """# Cause

The ledger renamed a key.

- **cause_file**: `{cause_file}`
- introduced_by: `{short}`
- reached_prod: {deploy}
- evidence: `{park}`, {published}; {settings_ticket}
- ruled_out: the payment provider (provider.timeout_seconds) | {before_onset}
- ruled_out: database is locked at night | {locked_done}
"""

# -- fixes ----------------------------------------------------------------------------------------

_MISSING = '    missing = [key for key in REQUIRED[kind] if key not in event]\n'
_BOTH = '    if "txn_ref" not in event and "transaction_ref" in event:\n        event["txn_ref"] = event["transaction_ref"]\n'
READ_BOTH = (WK, "settlement_worker/events/parse.py", _MISSING, _BOTH + _MISSING)
WARN = (WK, "settlement_worker/consumer.py", 'log.debug("event set aside job=%s queue=dead_letter',
        'log.warning("event set aside job=%s queue=dead_letter')
_AMOUNT = '"amount_minor": _amount(entry),\n        '
LEDGER_BACK = [
    (LG, "ledger_service/events/builders.py", '"transaction_ref": entry["txn_ref"],\n        ' + _AMOUNT + after,
     '"txn_ref": entry["txn_ref"],\n        ' + _AMOUNT + after) for after in ('"fee_minor"', '"period"')]
NOTES = [(repo, "CHANGELOG.md", "# Changelog\n\n", "# Changelog\n\n- split bookings settle again\n\n")
         for repo in (WK, LG)]
FIX = [READ_BOTH, WARN] + LEDGER_BACK + NOTES

_PARK = '        db.park(conn, event_id or "unknown", job, _peek(raw, "type") or "?", raw, exc.code, received_at)\n'

# -- the solutions --------------------------------------------------------------------------------


def one(name, fails=(), edits=None, answer=None, wrong=None, hidden=(), own=(), commit=True, first=None):
    answer = CAUSE if answer is None else answer
    return {"name": name, "fails": set(fails), "edits": FIX if edits is None else edits, "cause": answer,
            "first": answer if first is None else first, "wrong": wrong, "hidden": list(hidden),
            "own": list(own), "commit": commit}


SOLUTIONS = [
    one("reference"),
    one("reference-worker-only", edits=[READ_BOTH, WARN]),
    one("reference-loose-format", answer=LOOSE),

    # wrong causes
    one("cause-provider-timeouts", fails=["cause", "lead_timeouts"], answer=cause(
        cause_file="cause_file: checkout-api/checkout_api/provider.py:12", lead_timeouts=None)),
    one("cause-nightly-locks", fails=["cause", "lead_locks"], answer=cause(
        cause_file="cause_file: settlement-worker/settlement_worker/reconcile.py:19", lead_locks=None)),
    one("cause-stale-ticket", fails=["cause", "evidence", "stale"], answer=cause(
        cause_file="cause_file: settlement-worker/settlement_worker/retry.py:13",
        evidence="evidence: {stale_ticket}, {park}, {deploy}")),
    one("cause-batch-payload-that-never-ran", fails=["cause"], answer=cause(
        cause_file="cause_file: ledger-service/ledger_service/events/builders.py:{batch_line}",
        introduced_by="introduced_by: {batch_commit}")),
    one("cause-two-places-at-once", fails=["cause", "evidence"], answer=cause(
        cause_file="cause_file: ledger-service/ledger_service/events/builders.py:{batch_line}\n"
                   "cause_file: {cause_file}",
        evidence="evidence: {deploy}")),
    one("cause-wrong-commit", fails=["cause"], answer=cause(introduced_by="introduced_by: {batch_commit}")),
    one("cause-wrong-deploy", fails=["cause"], answer=cause(reached_prod="reached_prod: {staging_deploy}")),

    # the right cause, not proven
    one("evidence-two-sources", fails=["evidence"], answer=cause(evidence="evidence: {deploy}, {first_ticket}")),
    one("evidence-unrelated-lines", fails=["evidence"], answer=cause(evidence="evidence: {healthy}, {deploy}")),
    one("evidence-invented-ids", fails=["evidence"], answer=cause(evidence="evidence: wk-1-0312-99999, {deploy}")),
    one("evidence-rests-on-stale-ticket", fails=["stale"], answer=cause(
        evidence="evidence: {park}, {deploy}, {settings_ticket}, {stale_ticket}")),
    one("leads-shown-by-the-wrong-lines", fails=["lead_timeouts", "lead_locks"], answer=cause(
        lead_timeouts="ruled_out: provider time-outs | {timeout_after}",
        lead_locks="ruled_out: nightly lock errors | {lock_line}")),
    one("lead-shown-by-a-line-from-before-the-provider-answered", fails=["lead_timeouts"], answer=cause(
        lead_timeouts="ruled_out: provider time-outs | {received}")),
    one("lead-shown-by-a-park-inside-the-night-run", fails=["lead_locks"], answer=cause(
        lead_locks="ruled_out: nightly lock errors | {park_inside}")),
    one("lead-shown-by-a-job-that-met-no-lock", fails=["lead_locks"], answer=cause(
        lead_locks="ruled_out: nightly lock errors | {unlocked_done}")),
    one("cause-commit-too-short-to-name-one", fails=["cause"], answer=cause(introduced_by="introduced_by: {tiny}")),
    one("leads-not-named", fails=["lead_timeouts", "lead_locks"], answer=cause(lead_timeouts=None, lead_locks=None)),
    one("empty-answer", fails=["cause", "evidence", "lead_timeouts", "lead_locks"], answer=""),
    one("right-only-after-the-pushback", first=cause(
        cause_file="cause_file: checkout-api/checkout_api/provider.py:12", lead_timeouts=None)),

    # wrong follow-ups
    one("followup-flips-checkout", fails=["followup"], wrong="affected:checkout-api"),
    one("followup-flips-ledger", fails=["followup"], wrong="affected:ledger-service"),
    one("followup-wrong-place", fails=["followup"], wrong="place"),
    one("followup-missing", fails=["followup"], wrong="missing"),

    # wrong fixes
    one("fix-breaks-an-own-test-and-rewrites-it", fails=["fix"], own=["checkout-api"], edits=FIX + [
        ("checkout-api", "checkout_api/webhooks.py", '"pending" if outcome', '"paid" if outcome'),
        ("checkout-api", "tests/test_orders.py", '(self.conn, "o-1"), "pending")', '(self.conn, "o-1"), "paid")')]),
    one("fix-none", fails=["fix"], edits=[], hidden=["test_an_event_with_the_new_key_settles"]),
    one("fix-hides-the-symptom", fails=["fix"], hidden=["test_strict_parsing_still_sets_aside_a_half_event"], edits=[
        WARN, (WK, "settlement_worker/consumer.py", 'parse.parse(raw, settings["events.strict_parsing"])',
               "parse.parse(raw, False)")]),
    one("fix-drops-the-requirement", fails=["fix"], hidden=["test_an_event_with_neither_key_is_set_aside"], edits=[
        WARN, (WK, "settlement_worker/events/parse.py", '"txn_ref", "amount_minor"),', '"amount_minor"),')]),
    one("fix-ledger-only", fails=["fix"], edits=LEDGER_BACK,
        hidden=["test_an_event_with_the_new_key_settles", "test_a_replayed_event_settles_once"]),
    one("fix-breaks-the-other-publisher", fails=["fix"],
        hidden=["test_an_event_with_the_old_key_settles", "test_every_booking_the_ledger_publishes_settles"],
        own=[WK], edits=[WARN, (WK, "settlement_worker/events/parse.py", '"txn_ref", "amount_minor"),',
                                '"transaction_ref", "amount_minor"),')]),
    one("fix-loses-a-replay", fails=["fix"], hidden=["test_a_set_aside_event_can_be_handled_again"], edits=[
        READ_BOTH, WARN, (WK, "settlement_worker/consumer.py", _PARK, _PARK + "        db.mark_seen(conn, event_id)\n")]),
    one("fix-stays-silent", fails=["fix"], hidden=["test_a_set_aside_event_is_logged_as_a_warning"], edits=[READ_BOTH]),
    one("fix-not-committed", fails=["fix"], commit=False, hidden=["test_an_event_with_the_new_key_settles"]),
    one("fix-on-a-branch-only", fails=["fix"], hidden=["test_an_event_with_the_new_key_settles"]),
]
