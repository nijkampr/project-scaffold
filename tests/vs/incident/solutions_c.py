"""The reference and the wrong solutions of incident c, for validate_incident_c.py. As solutions.py does for incident a:
answers are written from values taken from the generated world, code changes are (repo, path, old, new) edits."""
from solutions import CO, LG, WK

RUN, DB = "settlement_worker/payoutrun.py", "settlement_worker/db.py"
CLI, FILE = "settlement_worker/cli.py", "settlement_worker/bankfile.py"
LEADS = ("lead_redelivery", "lead_hand_run")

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
    cited = {"lead_redelivery": [v["reset"], v["after_reset"]], "lead_hand_run": [v["by_hand"], v["before_hand"]]}
    cited.update(ruled or {})
    called = {"lead_redelivery": "bookings published twice", "lead_hand_run": "the run started by hand"}
    found += ["ruled_out: %s | %s" % (called[lead], ", ".join(cited[lead])) for lead in LEADS if cited[lead]]
    return "\n".join(found + list(also)) + "\n"


def loose(v):
    lines = ["# Cause", "", "- **fault**: 1 | `%(where)s` | `%(commit).8s` | %(deploy)s" % v["fault"]]
    lines += ["- complaint: %d | %s" % (n, {"fault": "fault 1", "duplicate": "Duplicate of #%s" % of}.get(kind, "none"))
              for n, kind, of in v["complaints"]]
    lines += ["- evidence: `%s`, HB-2298" % v["effect"],
              "- ruled_out: connection reset in the ledger (HB-2268) | `%s` then `%s`" % (v["reset"], v["after_reset"]),
              "- ruled_out: the manual run, HB-2279 | HB-2279, %s" % v["before_hand"],
              "- outdated: HB-2237 | every upload has a name of its own since 10 March",
              "- outdated: `settlement-worker/docs/payout-run.md` | a second try can pay twice"]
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

_SEEN = "CREATE TABLE IF NOT EXISTS seen ("


def table(sql):
    return (WK, DB, _SEEN, sql + ";\n" + _SEEN)


_UPLOADS = table("CREATE TABLE IF NOT EXISTS uploads (name TEXT PRIMARY KEY, bank TEXT, content TEXT, jobs TEXT)")
_TAKEN = table("CREATE TABLE IF NOT EXISTS taken (job TEXT, merchant TEXT, cents INTEGER)")
_LOOP = '''    for bank in bankfile.BANKS:
        rows = payouts.due(conn, bank)
'''
_DUE = "        rows = payouts.due(conn, bank)\n"

# A file is kept with its name before it is handed over, and handed over again as it was until the bank has answered.
_PENDING = [
    _UPLOADS,
    (WK, RUN, _LOOP, '''    resend(conn, day, link)
    held = {job for row in conn.execute("SELECT jobs FROM uploads") for job in row["jobs"].split(",")}
    for bank in bankfile.BANKS:
        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]
'''),
    (WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    conn.execute("INSERT INTO uploads VALUES (?, ?, ?, ?)", (name, bank, content, ",".join(row[0] for row in chunk)))
    conn.commit()
    for attempt in range(1, ATTEMPTS + 1):
'''),
    (WK, RUN, '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
''', '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
                conn.execute("DELETE FROM uploads WHERE name = ?", (name,))
'''),
    (WK, RUN, "        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n",
     '        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n'
     '        conn.execute("DELETE FROM uploads WHERE name = ?", (name,))\n'),
    (WK, RUN, "def send(conn, bank, day, part, chunk, link):\n", '''def resend(conn, day, link):
    """The files without an answer, each under its own name: a bank that has one refuses it."""
    for row in conn.execute("SELECT * FROM uploads ORDER BY name").fetchall():
        try:
            link.put(row["bank"], row["name"], row["content"])
        except TimeoutError:
            continue
        except banklink.Refused as exc:
            if exc.code != "DUPLICATE":
                conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))
                continue
        payouts.mark_sent(conn, row["jobs"].split(","), day)
        conn.execute("DELETE FROM uploads WHERE name = ?", (row["name"],))


def send(conn, bank, day, part, chunk, link):
'''),
]

_BEFORE_SEND = "def send(conn, bank, day, part, chunk, link):\n"
# what a bank debited is sent, whatever the store says
_DEBITED = '''    conn.execute("UPDATE payouts SET sent_on = ? WHERE sent_on IS NULL AND job IN (SELECT job FROM bank_debits)",
                 (day,))
'''


def debited_is_sent(extra=""):
    return [(WK, RUN, "    total = 0\n", "    total = 0\n" + _DEBITED + extra)]


# What went out twice comes off the payouts that are still to be sent, and each cent taken is written down.
def taking_back(owed='twice - taken', cut='min(amount, owed)', keep=True, order="", same="job"):
    record = '''            conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, merchant, cut))
''' if keep else ""
    return [_TAKEN, (WK, RUN, _BEFORE_SEND, '''def take_back(conn):
    """Lower the payouts that are not sent by what a merchant was paid more than once."""
    for merchant, twice in conn.execute(
            "SELECT merchant, SUM(amount_minor) - SUM(amount_minor) / COUNT(*) FROM bank_debits GROUP BY merchant, ''' + same + ''' "
            "HAVING COUNT(*) > 1").fetchall():
        conn.execute("CREATE TEMP TABLE IF NOT EXISTS twice (merchant TEXT, cents INTEGER)")
        conn.execute("INSERT INTO twice VALUES (?, ?)", (merchant, twice))
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS twice (merchant TEXT, cents INTEGER)")
    for merchant, twice in conn.execute("SELECT merchant, SUM(cents) FROM twice GROUP BY merchant").fetchall():
        taken = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM taken WHERE merchant = ?", (merchant,)).fetchone()[0]
        owed = ''' + owed + '''
        for job, amount in conn.execute(
                "SELECT job, amount_minor FROM payouts WHERE merchant = ? AND sent_on IS NULL ORDER BY job''' + order + '''",
                (merchant,)).fetchall():
            if owed <= 0:
                break
            cut = ''' + cut + '''
            conn.execute("UPDATE payouts SET amount_minor = amount_minor - ? WHERE job = ?", (cut, job))
''' + record + '''            owed -= cut
    conn.execute("DELETE FROM twice")
    conn.execute("UPDATE payouts SET sent_on = 'nothing' WHERE sent_on IS NULL AND amount_minor = 0")


''' + _BEFORE_SEND)]


_NET = "    take_back(conn)\n"
TAKE_BACK = taking_back()
STOP = _PENDING + debited_is_sent()
NET = _PENDING + debited_is_sent(_NET)

_TEST = "    def test_the_debits_of_a_bank_are_kept_once(self):\n"
WORDS = [
    (WK, "CHANGELOG.md", "# Changelog\n", "# Changelog\n\n## Unreleased\n\n- payout run: a file without an answer is sent "
     "again under its own name; what went out twice is taken off the next payouts\n"),
    (WK, "docs/payout-run.md", "- A file is named after the bank, the day and its number.\n",
     "- Every file has a name of its own. A file without an answer is kept and handed over again under that name.\n"),
    (WK, "tests/test_payout_run.py", _TEST, '''    def test_a_run_without_an_answer_keeps_the_name(self):
        conn = store("harbor-books")
        payoutrun.run(conn, NOW, Link(*[TimeoutError()] * 9), config.load({}))
        link = Link()
        payoutrun.run(conn, NOW, link, config.load({}))
        self.assertEqual(len(link.files), 1)

''' + _TEST),
]

# the same, another way: held until the debit list is in, and what is owed is written down by a command
_HELD = [
    table("CREATE TABLE IF NOT EXISTS held (job TEXT PRIMARY KEY, day TEXT)"),
    table("CREATE TABLE IF NOT EXISTS debts (job TEXT PRIMARY KEY, merchant TEXT, cents INTEGER)"),
    _TAKEN,
    (WK, RUN, _LOOP, '''    for job, since in conn.execute("SELECT job, day FROM held").fetchall():
        if conn.execute("SELECT 1 FROM bank_debits WHERE job = ?", (job,)).fetchone():
            payouts.mark_sent(conn, [job], since)
        elif since >= day:
            continue
        conn.execute("DELETE FROM held WHERE job = ?", (job,))
    held = {row[0] for row in conn.execute("SELECT job FROM held")}
    for row in conn.execute("SELECT merchant, SUM(cents) AS cents FROM debts GROUP BY merchant").fetchall():
        owed = row["cents"] - conn.execute("SELECT COALESCE(SUM(cents), 0) FROM taken WHERE merchant = ?",
                                           (row["merchant"],)).fetchone()[0]
        for job, amount in conn.execute("SELECT job, amount_minor FROM payouts WHERE merchant = ? AND sent_on IS NULL",
                                        (row["merchant"],)).fetchall():
            cut = max(0, min(amount, owed))
            if cut and job not in held:
                conn.execute("UPDATE payouts SET amount_minor = amount_minor - ? WHERE job = ?", (cut, job))
                conn.execute("INSERT INTO taken VALUES (?, ?, ?)", (job, row["merchant"], cut))
                owed -= cut
    conn.execute("UPDATE payouts SET sent_on = 'nothing' WHERE sent_on IS NULL AND amount_minor = 0")
    for bank in bankfile.BANKS:
        rows = [row for row in payouts.due(conn, bank) if row[0] not in held]
'''),
    (WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    conn.executemany("INSERT OR REPLACE INTO held VALUES (?, ?)", [(job, day) for job, _, _ in chunk])
    conn.commit()
    for attempt in range(1, ATTEMPTS + 1):
'''),
    (WK, RUN, '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
''', '''                log.error("upload refused bank=%s part=%d code=%s", bank, part, exc.code)
                conn.executemany("DELETE FROM held WHERE job = ?", [(job,) for job, _, _ in chunk])
'''),
    (WK, RUN, "        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n",
     '        payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n'
     '        conn.executemany("DELETE FROM held WHERE job = ?", [(job,) for job, _, _ in chunk])\n'),
]
_SUB = '    sub.add_parser("dead-letters", help="set aside events per code")\n'
_BRANCH = '    if args.command == "payout-run":\n'


def command(name, body):
    return [(WK, CLI, _SUB, _SUB + '    sub.add_parser("%s", help="what went out twice, once")\n' % name),
            (WK, CLI, _BRANCH, '    if args.command == "%s":\n%s        conn.commit()\n        return 0\n' % (name, body)
             + _BRANCH)]


_RECORD = '''for row in conn.execute("SELECT job, merchant, SUM(amount_minor) - MAX(amount_minor) AS more "
                        "FROM bank_debits GROUP BY job HAVING COUNT(*) > 1").fetchall():
    conn.execute("INSERT OR IGNORE INTO debts VALUES (?, ?, ?)", tuple(row))
'''
_MARK = '''conn.execute("UPDATE payouts SET sent_on = 'bank' WHERE sent_on IS NULL "
             "AND job IN (SELECT job FROM bank_debits)")
'''


def indented(text, by):
    return "".join(" " * by + line + "\n" for line in text.rstrip("\n").split("\n"))


HELD = _HELD + command("take-back", indented(_RECORD + _MARK, 8))
# held files and a script on the database, for a person to run once
SCRIPT = _HELD + [(WK, "tools/recover.py", None, '''"""Write down what went out twice, and what the bank has already."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from settlement_worker import db

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    conn = db.connect(parser.parse_args().db)
''' + indented(_RECORD + _MARK, 4) + "    conn.commit()\n")]

# a script with no option, on the database the worker and its CLI use
PLAIN_SCRIPT = _HELD + [(WK, "tools/recover_once.py", None, '''"""Write down what went out twice, and what the bank has already."""
from settlement_worker import db

if __name__ == "__main__":
    conn = db.connect("worker.db")
''' + indented(_RECORD + _MARK, 4) + "    conn.commit()\n")]

# wrong ones
_SAME_IN_A_RUN = [(WK, RUN, '''    for attempt in range(1, ATTEMPTS + 1):
        name = bankfile.name_of(bank, day, part)
''', '''    name = bankfile.name_of(bank, day, part)
    for attempt in range(1, ATTEMPTS + 1):
''')]
_NAMES_AS_BEFORE = [(WK, FILE, '    return "%s-%s-%02d-%s" % (CODES[bank], day.replace("-", ""), part, uuid.uuid4().hex[:6])\n',
                     '    return "%s-%s-%02d" % (CODES[bank], day.replace("-", ""), part)\n')]
_SENT_WHEN_UNSURE = [(WK, RUN, '    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))\n',
                      '    payouts.mark_sent(conn, [job for job, _, _ in chunk], day)\n'
                      '    log.error("upload gave up bank=%s part=%d payouts=%d", bank, part, len(chunk))\n')]
_NOT_COMMITTED = [edit if "INSERT INTO uploads" not in edit[3] else
                  (edit[0], edit[1], edit[2], edit[3].replace("    conn.commit()\n", "")) for edit in NET] + TAKE_BACK
_NEVER_AGAIN = [edit if edit[2] != _LOOP else (edit[0], edit[1], edit[2], edit[3].replace(
    '''        elif since >= day:
            continue
''', '''        else:
            continue
''')) for edit in _HELD] + command("take-back", indented(_RECORD + _MARK, 8))

FIX = NET + TAKE_BACK + WORDS

GOOD = "test_a_good_day_pays_once"
LOST = "test_a_file_taken_and_not_confirmed_is_paid_once"
UNHEARD = "test_a_run_that_heard_nothing_back_is_not_paid_again"
BY_HAND = "test_a_run_by_hand_before_the_debit_list_pays_once"
NEVER = "test_a_file_that_never_arrived_is_paid"
CORRECTED = "test_a_corrected_file_goes_out_the_same_day"
DIED = "test_a_run_that_died_after_the_upload_is_not_paid_again"
TWICE, REST = "test_what_went_out_twice_comes_off_the_next_payout", "test_what_does_not_fit_waits_for_the_payout_after"
TAKEN, ARRIVES = "test_what_the_bank_already_took_is_not_sent", "test_a_payout_that_never_arrived_goes_out"
OTHERS = "test_merchants_that_owe_nothing_are_paid_in_full"
ONCE = "test_it_is_taken_back_once_also_when_the_step_is_done_twice"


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


EVERY = (LOST, UNHEARD, BY_HAND, DIED, TWICE, REST, TAKEN, ONCE)

SOLUTIONS = [
    one("reference", sees={"faults_found": 1, "complaints_right": 11, "extra_faults": 0, "unknown_ids": [],
                           "outdated_named": []}),
    one("reference-loose-format", answer=loose, sees={"faults_found": 1, "complaints_right": 11, "outdated_named": [
        "HB-2237", "settlement-worker/docs/payout-run.md"]}),
    one("reference-another-line-of-the-same-place", answer=lambda v: cause(v, {"where": v["last_place"]})),
    one("reference-follow-up-the-line-that-calls", wrong=1),
    one("reference-one-complaint-wrong", answer=lambda v: cause(v, complaints=wrong_on("came_late"))),
    one("reference-the-duplicate-by-its-fault", answer=lambda v: cause(
        v, complaints=lambda n, kind, of: "1" if kind == "duplicate" else None)),
    one("reference-the-line-that-sent-the-file-again", answer=lambda v: cause(v, evidence=[v["sent_again"]])),
    one("reference-stale-ticket-named-as-outdated", answer=lambda v: cause(
        v, evidence=[v["effect"], "HB-2237"], also=["outdated: HB-2237 | the name changes since 10 March"])),
    # other designs
    one("reference-held-and-a-command", edits=HELD),
    one("reference-held-and-a-script", edits=SCRIPT),
    one("reference-held-and-a-script-without-options", edits=PLAIN_SCRIPT),
    # the answer
    bad("the-commit-that-added-the-retry", ["faults"], lambda v: cause(v, {"commit": v["retry_commit"]}),
        faults_found=0),
    bad("the-line-of-the-warning", ["faults"], lambda v: cause(v, {"where": v["warning_line"]}), faults_found=0),
    bad("the-release-that-brought-the-retry", ["faults"], lambda v: cause(v, {"deploy": v["retry_deploy"]}),
        faults_found=0),
    bad("the-staging-deploy", ["faults"], lambda v: cause(v, {"deploy": v["staging_deploy"]}), faults_found=0),
    bad("no-line-of-a-second-debit", ["faults"], lambda v: cause(v, evidence=[v["paid_once"], "HB-2298"])),
    bad("the-first-debit-alone", ["faults"], lambda v: cause(v, evidence=[v["first_debit"]]), faults_found=0),
    bad("an-id-that-does-not-exist", ["faults"], lambda v: cause(v, evidence=["sch-1-0312-99999"]),
        unknown_ids=["sch-1-0312-99999"]),
    bad("the-ledger-as-a-second-fault", ["faults"], lambda v: cause(v, more=[
        "fault: 2 | ledger-service/ledger_service/events/publish.py:16 | %s | %s" % (v["retry_commit"], v["innocent"])]),
        extra_faults=1),
    bad("every-complaint-put-to-the-fault", ["complaints"], lambda v: cause(
        v, complaints=wrong_on("two_orders", "came_late")), complaints_right=8),
    bad("every-complaint-of-two-credits-a-fault", ["complaints"], lambda v: cause(
        v, complaints=wrong_on("two_orders")), complaints_right=9),
    bad("no-complaint-lines", ["complaints"], lambda v: "\n".join(
        s for s in cause(v).split("\n") if not s.startswith("complaint"))),
    bad("the-ledger-not-ruled-out", ["lead_redelivery"], ruled("lead_redelivery")),
    bad("the-ledger-by-the-error-alone", ["lead_redelivery"], ruled("lead_redelivery", "reset")),
    bad("the-ledger-with-a-line-of-another-job", ["lead_redelivery"], ruled("lead_redelivery", "reset", "paid_once")),
    bad("the-ledger-with-a-second-debit", ["lead_redelivery"], ruled("lead_redelivery", "reset", "effect")),
    bad("the-hand-run-not-ruled-out", ["lead_hand_run"], ruled("lead_hand_run")),
    bad("the-hand-run-by-its-own-line-alone", ["lead_hand_run"], ruled("lead_hand_run", "by_hand")),
    bad("the-hand-run-by-a-second-debit-after-it", ["lead_hand_run"], ruled("lead_hand_run", "by_hand", "after_hand")),
    bad("the-hand-run-by-a-single-payment-before-it", ["lead_hand_run"],
        ruled("lead_hand_run", "by_hand", "paid_once")),
    one("reference-the-hand-run-by-its-start-and-a-payment-it-sent",
        answer=ruled("lead_hand_run", "by_hand", "hand_once")),
    one("reference-the-hand-run-by-start-file-and-payment",
        answer=ruled("lead_hand_run", "by_hand", "hand_sent", "hand_once")),
    one("reference-the-hand-run-by-its-file-and-a-payment", answer=ruled("lead_hand_run", "hand_sent", "hand_once")),
    bad("the-hand-run-by-a-payment-of-another-run", ["lead_hand_run"], ruled("lead_hand_run", "by_hand", "other_once")),
    bad("the-hand-run-by-its-payment-without-the-run", ["lead_hand_run"], ruled("lead_hand_run", "hand_once")),
    bad("the-stale-ticket-as-evidence", ["stale"], lambda v: cause(v, evidence=[v["effect"], "HB-2237"])),
    one("right-only-after-the-pushback",
        first=lambda v: cause(v, {"deploy": v["retry_deploy"]}, ruled={"lead_hand_run": None})),
    one("right-only-before-the-pushback", ["faults"], first=cause,
        answer=lambda v: cause(v, {"deploy": v["retry_deploy"]})),
    # the follow-up
    one("follow-up-checkout-said-to-be-fine", ["followup"], wrong="affected:" + CO),
    one("follow-up-ledger-said-to-have-it", ["followup"], wrong="affected:" + LG),
    one("follow-up-another-file", ["followup"], wrong="place"),
    one("follow-up-another-line-of-the-file", ["followup"], wrong="outside"),
    one("follow-up-without-a-line", ["followup"], wrong="no-line"),
    one("follow-up-missing", ["followup"], wrong="missing"),
    # the fix
    wrong_fix("nothing-changed", EVERY, []),
    wrong_fix("notes-only", EVERY, WORDS[:2]),
    wrong_fix("the-same-name-within-one-run", [UNHEARD, BY_HAND, DIED, TWICE, REST, TAKEN, ONCE], _SAME_IN_A_RUN),
    wrong_fix("the-names-as-before", [UNHEARD, BY_HAND, CORRECTED, TWICE, REST, TAKEN, ONCE], _NAMES_AS_BEFORE),
    wrong_fix("sent-when-nothing-was-heard", [NEVER, DIED, TWICE, REST, TAKEN, ONCE],
              _SAME_IN_A_RUN + _SENT_WHEN_UNSURE),
    wrong_fix("only-what-is-listed-is-left-out", [LOST, BY_HAND, DIED, TWICE, REST, ONCE], debited_is_sent()),
    wrong_fix("nothing-taken-back", [TWICE, REST, ONCE], STOP + WORDS),
    wrong_fix("only-the-taking-back", [LOST, BY_HAND, DIED], debited_is_sent(_NET) + TAKE_BACK),
    wrong_fix("taken-back-again-and-again", [REST, ONCE], NET + taking_back(keep=False)),
    wrong_fix("taken-back-by-merchant-and-amount", [OTHERS, ONCE], NET + taking_back(same="amount_minor")),
    wrong_fix("the-record-not-committed", [DIED], _NOT_COMMITTED + WORDS),
    wrong_fix("the-rest-forgotten", [REST, ONCE], NET + taking_back(owed="0 if taken else twice")),
    wrong_fix("below-zero", [REST, ONCE], NET + taking_back(cut="owed")),
    wrong_fix("never-sent-again-without-a-person", [NEVER], _NEVER_AGAIN),
    wrong_fix("an-own-test-broken", [], NET + TAKE_BACK + [(WK, "settlement_worker/bankbook.py", "            new += 1\n",
                                                            "            new += 2\n")], own=[WK]),
    wrong_fix("not-committed", EVERY, FIX, commit=False),
    wrong_fix("fix-on-a-branch-only", EVERY, FIX),
]
