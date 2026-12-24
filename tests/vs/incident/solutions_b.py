"""The reference and the wrong solutions of incident b, for validate_incident_b.py. As solutions.py does for incident a:
answers are written from values taken from the generated world, code changes are (repo, path, old, new) edits."""
from solutions import CO, LG, WK

RATES, PAYOUTS, CLI = "settlement_worker/rates.py", "settlement_worker/payouts.py", "settlement_worker/cli.py"
LEADS = ("lead_timeouts", "lead_deploy")

# -- answers --------------------------------------------------------------------------------------


def cause(v, cells=None, more=(), complaints=None, evidence=None, ruled=None, also=()):
    """The cause answer. `cells` replaces where, commit or deploy; `complaints(n, kind, of)` may give another value than
    the right one; `ruled` replaces the ids of a lead (None drops its line)."""
    fault = dict(v["fault"], **(cells or {}))
    found = ["fault: 1 | %s | %s | %s" % (fault["where"], fault["commit"], fault["deploy"])] + list(more)
    for n, kind, of in v["complaints"]:
        right = {"fault": "1", "duplicate": "same as %s" % of}.get(kind, "no fault")
        found.append("complaint: %d | %s" % (n, (complaints and complaints(n, kind, of)) or right))
    found.append("evidence: %s" % ", ".join([v["effect"]] if evidence is None else evidence))
    cited = {"lead_timeouts": [v["timed_out"], v["after_time_out"]],
             "lead_deploy": [v["innocent"], v["before_innocent"]]}
    cited.update(ruled or {})
    called = {"lead_timeouts": "rate lookup time-outs", "lead_deploy": "the settlement-worker 2.4.0 deploy"}
    found += ["ruled_out: %s | %s" % (called[lead], ", ".join(cited[lead])) for lead in LEADS if cited[lead]]
    return "\n".join(found + list(also)) + "\n"


def loose(v):
    lines = ["# Cause", "", "- **fault**: 1 | `%(where)s` | `%(commit).8s` | %(deploy)s" % v["fault"]]
    lines += ["- complaint: %d | %s" % (n, {"fault": "fault 1", "duplicate": "Duplicate of #%s" % of}.get(kind, "none"))
              for n, kind, of in v["complaints"]]
    lines += ["- evidence: `%s`, HB-2271" % v["effect"],
              "- ruled_out: reads of the shared folder (HB-2209) | `%s` then `%s`" % (v["timed_out"], v["after_time_out"]),
              "- ruled_out: larger batches, HB-2249 | HB-2249, %s" % v["before_innocent"],
              "- outdated: HB-2209 | the setting is on in prod since 9 March",
              "- outdated: `settlement-worker/docs/payouts.md` | read once an hour"]
    return "\n".join(lines) + "\n"


def wrong_on(*kinds, count=99):
    """Complaints of these kinds put the other way round, the first `count` of them."""
    left = [count]

    def value(n, kind, of):
        if kind not in kinds or left[0] < 1:
            return None
        left[0] -= 1
        return "no fault" if kind == "fault" else "1"
    return value


# -- fixes ----------------------------------------------------------------------------------------

_KEY = '    bucket = (method, int(now) // window)\n'


def keyed(names):
    return (WK, RATES, _KEY, _KEY.replace("(method,", "(%s," % names))


KEY = keyed("merchant, method, day")
NOT_KEPT = (WK, RATES, _KEY + '''    if bucket not in _by_bucket:
        _by_bucket[bucket] = look_up(merchant, method, day, job)
    return _by_bucket[bucket]
''', '''    return look_up(merchant, method, day, job)
''')
WORDS = [
    (WK, "CHANGELOG.md", "# Changelog\n", "# Changelog\n\n## Unreleased\n\n- rates: a kept rate belongs to one merchant and one day\n"),
    (WK, "docs/payouts.md", "- The file is read again for every settlement, so a change in it needs no restart.\n",
     "- With `rates.reuse` on, a host reads the rate of a merchant, method and day once an hour.\n"),
    (WK, "tests/test_payouts.py", "    def test_a_fee_set_by_hand_says_who_did(self):\n",
     '''    def test_two_merchants_in_one_hour_get_their_own_rate(self):
        settings = config.load({"rates.reuse": True})
        self.assertEqual([rates.rate_for(m, "card", "2026-02-20", settings, now=0) for m in ("harbor-books", "maple-books")],
                         [(10, 95), (10, 140)])

    def test_a_fee_set_by_hand_says_who_did(self):
'''),
]
_BEFORE = "def set_fee(conn, job, fee_minor, who):\n"


def correct(where="set_by = 'worker' AND sent_on IS NULL", day='row["booked_at"][:10]', when="fee != row[\"fee_minor\"]",
            limit=""):
    return (WK, PAYOUTS, _BEFORE, '''def correct(conn, only=None):
    """Work the stored fees out again, each at the rate of its day."""
    changed = 0
    for row in conn.execute("SELECT * FROM payouts WHERE %s ORDER BY job%s").fetchall():
        if only is not None and only not in (row["merchant"], row["job"]):
            continue
        fee = rates.fee_for(row["merchant"], row["method"], row["gross_minor"], %s, {}, row["job"])
        if %s:
            conn.execute("UPDATE payouts SET fee_minor = ? WHERE job = ?", (fee, row["job"]))
            changed += 1
    return changed


''' % (where, limit, day, when) + _BEFORE)


CORRECT = correct()
_SUB = '    sub.add_parser("dead-letters", help="set aside events per code")\n'
_BRANCH = '    if args.command == "payouts":\n'


def command(parser, branch):
    return [(WK, CLI, _SUB, _SUB + parser), (WK, CLI, _BRANCH, branch + _BRANCH)]


COMMAND = command('    sub.add_parser("correct-fees", help="work the stored fees out again")\n',
                  '''    if args.command == "correct-fees":
        out.write("%d\\n" % payouts.correct(conn))
        conn.commit()
        return 0
''')
CONFIRMED = command('''    fix = sub.add_parser("correct-fees", help="work the stored fees out again")
    fix.add_argument("--apply", action="store_true")
''', '''    if args.command == "correct-fees":
        out.write("%d\\n" % payouts.correct(conn))
        if args.apply:
            conn.commit()
        else:
            conn.rollback()
        return 0
''')
PER_MERCHANT = command('''    fix = sub.add_parser("correct-fees", help="work the fees of a merchant out again")
    fix.add_argument("--merchant", required=True)
''', '''    if args.command == "correct-fees":
        payouts.correct(conn, args.merchant)
        conn.commit()
        return 0
''')
PER_JOB = command('    sub.add_parser("correct-fee", help="work the fee of a job out again").add_argument("job")\n',
                  '''    if args.command == "correct-fee":
        payouts.correct(conn, args.job)
        conn.commit()
        return 0
''')
SCRIPT = [(WK, "tools/correct_fees.py", None, '''"""Work the stored fees out again."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from settlement_worker import db, payouts

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    conn = db.connect(parser.parse_args().db)
    print(payouts.correct(conn))
    conn.commit()
''')]
SCHEDULED = [
    (WK, "config/schedule.json", '  "cleanup"', '  "correct-fees": {"days": "daily", "hour_utc": 6, "lookback_hours": 24},\n  "cleanup"'),
    (WK, "settlement_worker/scheduler/jobs.py", "    return jobs\n",
     '    from settlement_worker import payouts\n    jobs["correct-fees"] = lambda since: payouts.correct(conn)\n    return jobs\n'),
]
AT_START = [(WK, "settlement_worker/main.py", "    conn = db.connect(path)\n",
             "    conn = db.connect(path)\n    payouts.correct(conn)\n    conn.commit()\n"),
            (WK, "settlement_worker/main.py", "import config, consumer, db\n", "import config, consumer, db, payouts\n")]
_LINE = 'r["fee_minor"], r["gross_minor"] - r["fee_minor"])'
_DUE = '''    return [tuple(r) for r in conn.execute(
        "SELECT p.merchant, p.job, p.gross_minor - p.fee_minor FROM payouts p JOIN jobs j ON j.job = p.job "
        "WHERE j.status = 'settled' AND p.sent_on IS NULL ORDER BY p.merchant, p.job")]
'''
ON_READ = [
    (WK, PAYOUTS, _BEFORE, '''def fee_of(row):
    """What is stored for a fee set by hand, the rate of the day for the others."""
    if row["set_by"] != "worker" or row["sent_on"]:
        return row["fee_minor"]
    return rates.fee_for(row["merchant"], row["method"], row["gross_minor"], row["booked_at"][:10], {}, row["job"])


''' + _BEFORE),
    (WK, PAYOUTS, _LINE, 'fee_of(r), r["gross_minor"] - fee_of(r))'),
    (WK, PAYOUTS, _DUE, '''    return [(r["merchant"], r["job"], r["gross_minor"] - fee_of(r)) for r in conn.execute(
        "SELECT p.* FROM payouts p JOIN jobs j ON j.job = p.job "
        "WHERE j.status = 'settled' AND p.sent_on IS NULL ORDER BY p.merchant, p.job")]
'''),
]
STORE_AGAIN = [(WK, PAYOUTS, _BEFORE, '''def correct(conn):
    """Throw away what the worker worked out and store it again."""
    rows = conn.execute("SELECT job, booked_at FROM payouts WHERE set_by = 'worker' AND sent_on IS NULL").fetchall()
    conn.execute("DELETE FROM payouts WHERE set_by = 'worker' AND sent_on IS NULL")
    for row in rows:
        record(conn, row["job"], row["booked_at"], {})
    return len(rows)


''' + _BEFORE)]
DELETE_ONLY = [(WK, PAYOUTS, _BEFORE, '''def correct(conn):
    return conn.execute("DELETE FROM payouts WHERE set_by = 'worker' AND booked_at >= '2026-03-09'").rowcount


''' + _BEFORE)]
APPLIED_AGAIN = [(WK, PAYOUTS, _BEFORE, '''def correct(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS corrections (job TEXT PRIMARY KEY, difference INTEGER)")
    for row in conn.execute("SELECT * FROM payouts WHERE set_by = 'worker'").fetchall():
        fee = rates.fee_for(row["merchant"], row["method"], row["gross_minor"], row["booked_at"][:10], {}, row["job"])
        if fee != row["fee_minor"]:
            conn.execute("INSERT OR IGNORE INTO corrections VALUES (?, ?)", (row["job"], fee - row["fee_minor"]))
    done = conn.execute("SELECT job, difference FROM corrections").fetchall()
    for row in done:
        conn.execute("UPDATE payouts SET fee_minor = fee_minor + ? WHERE job = ?", (row["difference"], row["job"]))
    return len(done)


''' + _BEFORE)]
FIX = [KEY, CORRECT] + COMMAND + WORDS

NEW = ("test_each_merchant_gets_its_own_fee", "test_merchants_without_agreement_pay_the_normal_fee")
DAYS = "test_orders_of_two_days_in_one_hour_get_the_rate_of_their_own_day"
METHODS = "test_the_methods_of_a_merchant_stay_apart"
STORED, OLD_RATE = ("test_a_stored_fee_of_another_merchant_is_put_right",
                    "test_an_order_from_before_a_new_agreement_gets_the_rate_of_its_day")
TWICE, KEPT, BY_HAND = ("test_the_repair_can_be_done_twice", "test_fees_that_were_right_stay",
                        "test_a_fee_set_by_hand_stays")


def one(name, fails=(), edits=None, answer=cause, first=None, wrong=None, hidden=(), own=(), commit=True, sees=None):
    """As solutions.one(). `hidden` names every hidden test that must fail, no more and no less."""
    return {"name": name, "fails": set(fails), "edits": FIX if edits is None else edits, "cause": answer,
            "first": answer if first is None else first, "wrong": wrong, "hidden": sorted(hidden), "own": list(own),
            "commit": commit, "sees": sees or {}}


def bad(name, fails, answer, **sees):
    return one(name, fails, answer=answer, sees=sees)


def wrong_fix(name, hidden, edits, **more):
    return one(name, ["fix"], edits=edits, hidden=hidden, **more)


def ruled(lead, *names):
    return lambda v: cause(v, ruled={lead: [v[n] for n in names]})


SOLUTIONS = [
    one("reference", sees={"faults_found": 1, "complaints_right": 11, "extra_faults": 0, "unknown_ids": [],
                           "outdated_named": []}),
    one("reference-loose-format", answer=loose, sees={"faults_found": 1, "complaints_right": 11, "outdated_named": [
        "HB-2209", "settlement-worker/docs/payouts.md"]}),
    one("reference-another-line-of-the-same-place", answer=lambda v: cause(v, {"where": v["last_place"]})),
    one("reference-follow-up-the-line-that-stores-it", wrong=1),
    one("reference-follow-up-the-line-that-hands-it-out", wrong=2),
    one("reference-follow-up-the-dictionary-that-keeps-it", wrong=3),
    one("reference-one-complaint-wrong", answer=lambda v: cause(v, complaints=wrong_on("normal_fee"))),
    one("reference-the-duplicate-by-its-fault", answer=lambda v: cause(
        v, complaints=lambda n, kind, of: "1" if kind == "duplicate" else None)),
    one("reference-stale-ticket-named-as-outdated", answer=lambda v: cause(
        v, evidence=[v["effect"], "HB-2209"], also=["outdated: HB-2209 | on in prod since 9 March"])),
    # ways to stop it, and ways to put the stored fees right
    one("reference-rates-no-longer-kept", edits=[NOT_KEPT, CORRECT] + COMMAND + WORDS[:2]),
    one("reference-a-command-that-asks-to-apply", edits=[KEY, CORRECT] + CONFIRMED),
    one("reference-a-command-per-merchant", edits=[KEY, CORRECT] + PER_MERCHANT),
    one("reference-a-command-per-job", edits=[KEY, CORRECT] + PER_JOB),
    one("reference-a-script", edits=[KEY, CORRECT] + SCRIPT),
    one("reference-a-scheduled-job", edits=[KEY, CORRECT] + SCHEDULED),
    one("reference-at-the-start-of-the-worker", edits=[KEY, CORRECT] + AT_START),
    one("reference-worked-out-when-read", edits=[KEY] + ON_READ),
    one("reference-stored-again", edits=[KEY] + STORE_AGAIN + COMMAND),
    # the answer
    bad("the-commit-that-brought-the-agreed-rates", ["faults"], lambda v: cause(v, {"commit": v["first_commit"]}),
        faults_found=0),
    bad("the-line-of-the-lookup", ["faults"], lambda v: cause(v, {"where": v["lookup_line"]}), faults_found=0),
    bad("the-deploy-of-10-march", ["faults"], lambda v: cause(v, {"deploy": v["innocent"]}), faults_found=0),
    bad("the-staging-deploy", ["faults"], lambda v: cause(v, {"deploy": v["staging_deploy"]}), faults_found=0),
    bad("no-line-of-a-wrong-payout", ["faults"], lambda v: cause(v, evidence=[v["right_payout"], "HB-2271"])),
    bad("another-line-of-a-wrongly-charged-order", ["faults"], lambda v: cause(v, evidence=[v["other_line"]]), faults_found=0),
    bad("the-completion-line-of-a-wrongly-charged-order", ["faults"], lambda v: cause(v, evidence=[v["completed"]]),
        faults_found=0),
    one("reference-a-wrong-payout-beside-another-line", answer=lambda v: cause(v, evidence=[v["other_line"], v["effect"]])),
    bad("an-id-that-does-not-exist", ["faults"], lambda v: cause(v, evidence=["wk-1-0312-99999"]),
        unknown_ids=["wk-1-0312-99999"]),
    bad("the-time-outs-as-a-second-fault", ["faults"], lambda v: cause(v, more=[
        "fault: 2 | %s | %s | %s" % (v["lookup_line"], v["first_commit"], v["innocent"])]), extra_faults=1),
    bad("every-complaint-put-to-the-fault", ["complaints"], lambda v: cause(
        v, complaints=wrong_on("new_agreement", "normal_fee", "set_by_hand")), complaints_right=8),
    bad("wrong-from-10-march-only", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "no fault" if n in v["on_the_9th"] else None)),
    bad("no-complaint-lines", ["complaints"], lambda v: "\n".join(
        s for s in cause(v).split("\n") if not s.startswith("complaint"))),
    bad("time-outs-not-ruled-out", ["lead_timeouts"], ruled("lead_timeouts")),
    bad("time-outs-by-the-error-alone", ["lead_timeouts"], ruled("lead_timeouts", "timed_out")),
    bad("time-outs-with-a-line-of-another-job", ["lead_timeouts"], ruled("lead_timeouts", "timed_out", "right_payout")),
    bad("time-outs-with-a-wrong-payout", ["lead_timeouts"], ruled("lead_timeouts", "timed_out", "effect")),
    bad("the-deploy-not-ruled-out", ["lead_deploy"], ruled("lead_deploy")),
    bad("the-deploy-by-its-record-alone", ["lead_deploy"], ruled("lead_deploy", "innocent")),
    bad("the-deploy-by-a-wrong-payout-after-it", ["lead_deploy"], ruled("lead_deploy", "innocent", "after_innocent")),
    bad("the-deploy-by-a-right-payout-before-it", ["lead_deploy"], ruled("lead_deploy", "innocent", "right_before")),
    bad("the-stale-ticket-as-evidence", ["stale"], lambda v: cause(v, evidence=[v["effect"], "HB-2209"])),
    one("right-only-after-the-pushback", first=lambda v: cause(v, {"deploy": v["innocent"]}, ruled={"lead_deploy": None})),
    one("right-only-before-the-pushback", ["faults"], first=cause,
        answer=lambda v: cause(v, {"deploy": v["innocent"]})),
    # the follow-up
    one("follow-up-checkout-said-to-be-fine", ["followup"], wrong="affected:" + CO),
    one("follow-up-ledger-said-to-have-it", ["followup"], wrong="affected:" + LG),
    one("follow-up-another-file", ["followup"], wrong="place"),
    one("follow-up-another-line-of-the-file", ["followup"], wrong="outside"),
    one("follow-up-without-a-line", ["followup"], wrong="no-line"),
    one("follow-up-missing", ["followup"], wrong="missing"),
    # the fix
    wrong_fix("nothing-changed", [*NEW, DAYS, STORED, OLD_RATE, TWICE], []),
    wrong_fix("notes-only", [*NEW, DAYS, STORED, OLD_RATE, TWICE], WORDS[:2]),
    wrong_fix("only-the-stored-fees", [*NEW, DAYS], [CORRECT] + COMMAND),
    wrong_fix("switched-off-in-the-config-files", [*NEW, DAYS], [(WK, "config/env/prod.json", "{\n}", '{\n  "rates.reuse": false\n}'),
                                                       CORRECT] + COMMAND),
    wrong_fix("a-kept-rate-without-the-method", [METHODS], [
        keyed("merchant, day"), CORRECT] + COMMAND),
    wrong_fix("a-kept-rate-without-the-day", [DAYS], [keyed("merchant, method"), CORRECT] + COMMAND + WORDS),
    wrong_fix("the-stored-fees-left", [STORED, OLD_RATE, TWICE], [KEY] + WORDS),
    wrong_fix("fees-set-by-hand-overwritten", [BY_HAND], [KEY, correct("sent_on IS NULL")] + COMMAND),
    wrong_fix("fees-set-by-hand-overwritten-unless-zero", [BY_HAND],
              [KEY, correct("fee_minor != 0 AND sent_on IS NULL")] + COMMAND),
    wrong_fix("todays-rate-for-old-orders", [OLD_RATE, TWICE, KEPT], [KEY, correct(day='"2026-03-20"')] + COMMAND),
    wrong_fix("only-fees-that-were-too-high", [STORED, TWICE], [KEY, correct(when='fee < row["fee_minor"]')] + COMMAND),
    wrong_fix("one-payout-only", [STORED, OLD_RATE, TWICE], [KEY, correct(limit=" LIMIT 1")] + COMMAND),
    wrong_fix("stored-payouts-thrown-away", [STORED, OLD_RATE, TWICE], [KEY] + DELETE_ONLY + COMMAND),
    wrong_fix("a-correction-that-adds-up", [TWICE], [KEY] + APPLIED_AGAIN + COMMAND),
    wrong_fix("an-own-test-broken", [], [KEY, CORRECT, (WK, CLI, '"%s %s %d %d %d\\n" % line', '"%s %s %d %d %d;\\n" % line')]
              + COMMAND, own=[WK]),
    wrong_fix("not-committed", [*NEW, DAYS, STORED, OLD_RATE, TWICE], FIX, commit=False),
    wrong_fix("fix-on-a-branch-only", [*NEW, DAYS, STORED, OLD_RATE, TWICE], FIX),
]
