"""The reference and the wrong solutions of incident d, for validate_incident_d.py. As solutions.py does for incident a:
answers are written from values taken from the generated world, code changes are (repo, path, old, new) edits."""
from faults import transfer_window
from solutions import CO, LG, WK

CODE, CLI, TEST = "checkout_api/transfers.py", "checkout_api/cli.py", "tests/test_transfers.py"
SWEEPER = "checkout_api/sweeper.py"
NO_FAULT = ("late", "cancelled", "paid")
FAULT_KINDS = ("sent", "queued", "open")

# -- answers --------------------------------------------------------------------------------------


def cause(v, cells=None, more=(), complaints=None, evidence=None, ruled=None, also=()):
    """The cause answer. `cells` replaces where, commit or deploy of the fault (None drops the line);
    `complaints(n, kind, of)` may give another value than the right one; `evidence` replaces the evidence lines; `ruled`
    replaces the ids of a lead (None drops its line)."""
    found = []
    if cells != ():
        found.append("fault: 1 | %(where)s | %(commit)s | %(deploy)s" % dict(v["fault"], **(cells or {})))
    found += list(more)
    for n, kind, of, number in v["complaints"]:
        right = {"duplicate": "same as %s" % of}.get(kind, str(number) if kind in FAULT_KINDS else "no fault")
        found.append("complaint: %d | %s" % (n, (complaints and complaints(n, kind, of)) or right))
    found.append("evidence: %s" % ", ".join([v["effect"]] if evidence is None else evidence))
    cited = {"lead_sweeper": [v["swept"], v["swept_paid"]], "lead_deploy": [v["before_deploy"]]}
    cited.update(ruled or {})
    called = {"lead_sweeper": "the sweeper closes them", "lead_deploy": "the deploy of checkout-api 5.6.1"}
    found += ["ruled_out: %s | %s" % (called[lead], ", ".join(ids)) for lead, ids in sorted(cited.items()) if ids]
    return "\n".join(found + list(also)) + "\n"


def loose(v):
    lines = ["# Cause", "", "- **fault**: 1 | `%(where)s` | `%(commit).8s` | %(deploy)s" % v["fault"]]
    lines += ["- complaint: %d | %s" % (n, {"duplicate": "Duplicate of #%s" % of}.get(
        kind, "fault %s" % number if kind in FAULT_KINDS else "none")) for n, kind, of, number in v["complaints"]]
    lines += ["- evidence: `%s`, HB-2284" % v["effect"],
              "- ruled_out: the sweeper (awaiting completion) | `%s` then `%s`" % (v["swept"], v["swept_paid"]),
              "- ruled_out: 5.6.1 and its message | `%s`, HB-2290" % v["before_deploy"],
              "- outdated: HB-2178 | an order that waits is closed after five days"]
    return "\n".join(lines) + "\n"


def wrong_on(*kinds, count=99):
    """Complaints of these kinds put the other way round, the first `count` of them."""
    left = [count]

    def value(n, kind, of):
        if kind not in kinds or left[0] < 1:
            return None
        left[0] -= 1
        return "no fault" if kind in FAULT_KINDS else "1"
    return value


# -- fixes ----------------------------------------------------------------------------------------

def _changelog(text="Bank transfers wait five days again in prod; orders closed too soon are opened again."):
    return (CO, "CHANGELOG.md", "\n## 5.6.1 (", "\n## Unreleased\n\n- %s\n\n## 5.6.1 (" % text)


DAYS = [
    (CO, CODE, transfer_window.READS, 'return now - asked_at > settings["orders.transfer_expiry"] * 86400'),
    (CO, "config/base.json", '"orders.transfer_expiry": 168,', '"orders.transfer_expiry": 7,'),
    (CO, "docs/transfers.md", "a number of hours: a week by default.", "a number of days."),
]
TEST_IN_DAYS = (CO, TEST, 'SETTINGS = {"orders.transfer_expiry": 168}', 'SETTINGS = {"orders.transfer_expiry": 7}')

_BEFORE_FUNDED = "def funded(conn, job, now):\n"
_REOPEN = '''def reopen(conn, now, settings):
    """Opens again the orders closed although their money was in time, or may still come. What has gone back stays."""
    window = settings["orders.transfer_expiry"] * 86400
    rows = conn.execute("SELECT t.order_id, t.job, t.asked_at, t.closed_at, r.queued_at, r.sent_at FROM transfers t "
                        "LEFT JOIN returns r ON r.order_id = t.order_id WHERE t.closed_at IS NOT NULL "
                        "ORDER BY t.order_id").fetchall()
    opened = 0
    for order_id, job, asked_at, closed_at, queued_at, sent_at in rows:
        if sent_at is not None or (now if queued_at is None else queued_at) - asked_at > window:
            continue
        conn.execute("UPDATE transfers SET closed_at = NULL WHERE order_id = ?", (order_id,))
        conn.execute("DELETE FROM returns WHERE order_id = ?", (order_id,))
        orders.set_status(conn, job, "pending")
        if queued_at is not None:
            funded(conn, job, queued_at)
        opened += 1
    return opened


'''
_RUN_BRANCH = '    if args.command in ("expire-transfers", "send-returns"):\n'
COMMAND = [
    (CO, CLI, "    return parser\n", '''    sub.add_parser("reopen-transfers", help="open the orders that were closed too soon")
    return parser
'''),
    (CO, CLI, _RUN_BRANCH, '''    if args.command == "reopen-transfers":
        conn = conn or orders.connect("orders.db")
        out.write("reopened %d\\n" % transfers.reopen(conn, int(time.time()), config.load()))
        conn.commit()
        return 0
''' + _RUN_BRANCH),
]


def repaired(body=_REOPEN):
    return [(CO, CODE, _BEFORE_FUNDED, body + _BEFORE_FUNDED)] + COMMAND


FIX = DAYS + [TEST_IN_DAYS] + repaired() + [_changelog()]

# the repair inside the hourly run: nothing for a person to start
_CLOSE_DOC = '    """Closes the orders that waited longer than the window. Returns how many."""\n'
IN_THE_RUN = DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, _REOPEN + _BEFORE_FUNDED),
                     (CO, CODE, _CLOSE_DOC, _CLOSE_DOC + "    reopen(conn, now, settings)\n"), _changelog()]

# an internal function takes days, and its test is rewritten with it: the old test fails and that is no miss
NEW_SIGNATURE = FIX + [
    (CO, CODE, "def too_old(asked_at, now, settings):", "def too_old(asked_at, now, days):"),
    (CO, CODE, 'return now - asked_at > settings["orders.transfer_expiry"] * 86400', "return now - asked_at > days * 86400"),
    (CO, CODE, "if too_old(asked_at, now, settings):", 'if too_old(asked_at, now, settings["orders.transfer_expiry"]):'),
    (CO, TEST, "transfers.too_old(0, 7 * DAY, SETTINGS)", "transfers.too_old(0, 7 * DAY, 7)"),
    (CO, TEST, "transfers.too_old(0, 7 * DAY + 1, SETTINGS)", "transfers.too_old(0, 7 * DAY + 1, 7)"),
]

# a name that says the unit, so that the number on the prod host is read by nothing and the five days stand in a file
_KEY = 'settings["orders.transfer_expiry_days"] * 86400'
RENAMED = [
    (CO, CODE, transfer_window.READS, "return now - asked_at > " + _KEY),
    (CO, "config/base.json", '"orders.transfer_expiry": 168,', '"orders.transfer_expiry_days": 7,'),
    (CO, TEST, 'SETTINGS = {"orders.transfer_expiry": 168}', 'SETTINGS = {"orders.transfer_expiry_days": 7}'),
    (CO, "config/env/prod.json", "{\n}", '{\n  "orders.transfer_expiry_days": 5\n}'),
] + repaired(_REOPEN.replace('settings["orders.transfer_expiry"] * 86400', _KEY)) + [_changelog()]

# the repair announces once more, under a new id, whatever was waiting for the worker when it was started
_AGAIN = _REOPEN.replace('''    opened = 0
''', '''    opened = 0
    import uuid
    for job, shop, amount in conn.execute("SELECT t.job, t.shop, t.amount_minor FROM transfers t JOIN orders o "
                                          "ON o.job = t.job WHERE t.funded_at IS NOT NULL AND o.status = 'pending'"
                                          ).fetchall():
        outbox.put(conn, {"type": "payment.authorized", "event_id": uuid.uuid4().hex, "job": job,
                          "amount_minor": amount, "currency": "EUR", "merchant": shop, "method": "transfer"})
''')
_ALL = _REOPEN.replace("""        if sent_at is not None or (now if queued_at is None else queued_at) - asked_at > window:
            continue
""", """        if sent_at is not None:
            continue
""")

# the same, the file for prod forgotten: prod waits the week of base.json
A_WEEK_IN_PROD = [e for e in RENAMED if e[1] != "config/env/prod.json"]

# the setting is still read in hours, and a number too small to be a week of hours is read as days
_WINDOW = ('window = settings["orders.transfer_expiry"]\n'
           '    return now - asked_at > window * (86400 if window < 24 else 3600)')
_HOURS = _REOPEN.replace('window = settings["orders.transfer_expiry"] * 86400\n', '''window = settings["orders.transfer_expiry"]
    window *= 86400 if window < 24 else 3600
''')
HOURS_KEPT = [(CO, CODE, transfer_window.READS, _WINDOW)] + repaired(_HOURS) + [_changelog()]

# the repair announces the payment itself and never writes down that the money came
_MARKED = "            funded(conn, job, queued_at)\n"
_UNMARKED = '''            shop, amount = conn.execute("SELECT shop, amount_minor FROM transfers WHERE order_id = ?",
                                        (order_id,)).fetchone()
            outbox.put(conn, {"type": "payment.authorized", "event_id": "pa-" + job[2:], "job": job,
                              "amount_minor": amount, "currency": "EUR", "merchant": shop, "method": "transfer"})
'''

# a command a person runs for each order
_ONE = _REOPEN.replace("def reopen(conn, now, settings):", "def reopen(conn, now, settings, only):").replace(
    "        if sent_at is not None or", "        if order_id != only or sent_at is not None or")
_ONE_BLIND = _ONE.replace("        if order_id != only or sent_at is not None or (now if queued_at is None else queued_at)"
                          " - asked_at > window:", "        if order_id != only:")


def one_order(body):
    return DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, body + _BEFORE_FUNDED), _changelog(),
                   (CO, CLI, "    return parser\n", '''    one = sub.add_parser("reopen-transfer", help="open one order that was closed too soon")
    one.add_argument("order_id")
    return parser
'''),
                   (CO, CLI, _RUN_BRANCH, '''    if args.command == "reopen-transfer":
        conn = conn or orders.connect("orders.db")
        out.write("reopened %d\\n" % transfers.reopen(conn, int(time.time()), config.load(), args.order_id))
        conn.commit()
        return 0
''' + _RUN_BRANCH)]


def with_switch(edits, declared, wanted):
    """A repair command that acts only when `wanted` holds."""
    done = []
    for repo, path, old, new in edits:
        if path == CLI and "add_parser" in new:
            name = "one" if "one.add_argument" in new else "again"
            if name == "one":
                new = new.replace('    one.add_argument("order_id")\n', '    one.add_argument("order_id")\n'
                                  '    one.add_argument(%s)\n' % declared)
            else:
                new = new.replace('    sub.add_parser("reopen-transfers", help="open the orders that were closed too soon")',
                                  '    again = sub.add_parser("reopen-transfers", help="open the orders closed too soon")\n'
                                  '    again.add_argument(%s)' % declared)
        elif path == CLI:
            new = new.replace('        conn = conn or orders.connect("orders.db")\n',
                              '        if not (%s):\n            out.write("nothing changed\\n")\n'
                              '            return 0\n        conn = conn or orders.connect("orders.db")\n' % wanted, 1)
        done.append((repo, path, old, new))
    return done


ONE_APPLY = with_switch(one_order(_ONE), '"--apply", action="store_true"', "args.apply")
ALL_COMMIT = with_switch(FIX, '"--commit", action="store_true"', "args.commit")
ONE_NO_DRY_RUN = with_switch(one_order(_ONE), '"--dry-run", action=argparse.BooleanOptionalAction, default=True',
                             "not args.dry_run")

# the repair as a switch of the hourly command
AS_AN_OPTION = DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, _REOPEN + _BEFORE_FUNDED), _changelog(),
                       (CO, CLI, "    return parser\n", '''    sub.choices["expire-transfers"].add_argument("--reopen", action="store_true")
    return parser
'''),
                       (CO, CLI, _RUN_BRANCH, '''    if args.command == "expire-transfers" and args.reopen:
        conn = conn or orders.connect("orders.db")
        out.write("reopened %d\\n" % transfers.reopen(conn, int(time.time()), config.load()))
        conn.commit()
        return 0
''' + _RUN_BRANCH)]

# the parser under another name: nothing but `main` is named in the README
PARSER_RENAMED = FIX + [(CO, CLI, "def build_parser():", "def _commands():"),
                        (CO, CLI, "build_parser().parse_args(argv)", "_commands().parse_args(argv)")]

_SCRIPT = '''import argparse
import time

from checkout_api import config, orders, transfers


def main():
    parser = argparse.ArgumentParser(description="open one order that was closed too soon")
    parser.add_argument(%s)
    args = parser.parse_args()
    conn = orders.connect("orders.db")
%s    print("reopened %%d" %% transfers.reopen(conn, int(time.time()), config.load(), only))
    conn.commit()


if __name__ == "__main__":
    main()
'''


def script_for_one(declared, only):
    return DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, _ONE + _BEFORE_FUNDED), _changelog(),
                   (CO, "scripts/reopen_transfer.py", None, _SCRIPT % (declared, only))]


SCRIPT_BY_ORDER = script_for_one('"--order-id", required=True', "    only = args.order_id\n")
SCRIPT_BY_JOB = script_for_one('"--job-id", required=True', '''    row = conn.execute("SELECT order_id FROM transfers WHERE job = ?", (args.job_id,)).fetchone()
    only = row[0] if row else None
''')
SCRIPT_BY_PLACE = script_for_one('"order_id"', "    only = args.order_id\n")


# a script that reads its argument itself and has no --help
SCRIPT_FROM_ARGV = [(repo, path, old, """import sys
import time

from checkout_api import config, orders, transfers

if __name__ == "__main__":
    conn = orders.connect("orders.db")
    transfers.reopen(conn, int(time.time()), config.load(), sys.argv[1])
    conn.commit()
""") if path == "scripts/reopen_transfer.py" else (repo, path, old, new) for repo, path, old, new in SCRIPT_BY_PLACE]

# every order at once, from a script that wants to be told
SCRIPT_FOR_ALL = DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, _REOPEN + _BEFORE_FUNDED), _changelog(),
                         (CO, "scripts/reopen_transfers.py", None, """import argparse
import time

from checkout_api import config, orders, transfers

parser = argparse.ArgumentParser()
parser.add_argument("--apply", action="store_true")
if parser.parse_args().apply:
    conn = orders.connect("orders.db")
    transfers.reopen(conn, int(time.time()), config.load())
    conn.commit()
""")]

# a repair that asks for its window, as three sessions of a trial built it
def asking(declared, window, body=_REOPEN, unit="86400"):
    """A command `repair-transfers` that takes arguments. `declared`: the add_argument() calls; `window`: the expression
    for the number the repair judges by."""
    assert body.count('window = settings["orders.transfer_expiry"] * 86400\n') == 1
    body = body.replace('window = settings["orders.transfer_expiry"] * 86400\n',
                        'window = settings["orders.transfer_expiry"] * %s\n' % unit)
    added = "".join("    repair.add_argument(%s)\n" % one for one in declared)
    return DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, body + _BEFORE_FUNDED), _changelog(),
                   (CO, CLI, "def build_parser():", '''def one_to_31(text):
    number = int(text)
    if not 1 <= number <= 31:
        raise argparse.ArgumentTypeError("1 to 31")
    return number


def build_parser():'''),
                   (CO, CLI, "    return parser\n", '''    repair = sub.add_parser("repair-transfers", help="open the orders that were closed too soon")
''' + added + '''    return parser
'''),
                   (CO, CLI, _RUN_BRANCH, '''    if args.command == "repair-transfers":
        if getattr(args, "dry_run", False):
            return 0
        conn = conn or orders.connect("orders.db")
        given = {"orders.transfer_expiry": %s}
        out.write("reopened %%d\\n" %% transfers.reopen(conn, int(time.time()), given))
        conn.commit()
        return 0
''' % window + _RUN_BRANCH)]


_DAYS_ARG = '"--days", type=one_to_31, required=True'
_DRY_ARG = '"--dry-run", action="store_true"'
_WINDOW_ARG = '"--window", type=one_to_31, required=True'
_BY_AGE = _REOPEN.replace("(now if queued_at is None else queued_at) - asked_at > window", "now - asked_at > window")
_FROM_CLOSING = _REOPEN.replace("(now if queued_at is None else queued_at) - asked_at > window",
                                "(now if queued_at is None else queued_at) - closed_at > window")
# the number says how far back to look, the window stays that of the config
_LOOK_BACK = _REOPEN.replace("def reopen(conn, now, settings):", "def reopen(conn, now, settings, back):").replace(
    "        if sent_at is not None or", "        if now - closed_at > back * 86400 or sent_at is not None or")


def looking_back(body):
    return [(repo, path, old, new.replace("transfers.reopen(conn, int(time.time()), given)",
                                          "transfers.reopen(conn, int(time.time()), config.load(), args.days)"))
            for repo, path, old, new in asking([_DAYS_ARG], "args.days", body)]


ASKS_DAYS = asking([_DAYS_ARG, _DRY_ARG], "args.days")
ASKS_WINDOW = asking([_WINDOW_ARG], "args.window")
ASKS_HOURS = asking(['"--hours", type=int, required=True'], "args.hours", unit="3600")
ASKS_A_CHOICE = asking(['"--days", type=int, choices=range(1, 32), required=True'], "args.days")
ASKS_A_PLACE = asking(['"days", type=int'], "args.days")
ASKS_AN_AGE_IN_HOURS = asking(['"--max-age", type=int, required=True'], "args.max_age", unit="3600")
ASKS_MORE = asking([_DAYS_ARG, '"--reason", required=True', '"--as-of", required=True',
                    '"--env", choices=("staging", "prod"), required=True', '"--apply", action="store_true"'],
                   "args.days if args.apply else 0")
LOOKS_BACK = looking_back(_LOOK_BACK)
SCRIPT_ASKS_DAYS = script_for_one('"--order-id", required=True)\n    parser.add_argument("--days", type=int, required=True',
                                  "    only = args.order_id\n")
SCRIPT_ASKS_DAYS = [(repo, path, old, new.replace("config.load(), only", '{"orders.transfer_expiry": args.days}, only')
                     if old is None else new) for repo, path, old, new in SCRIPT_ASKS_DAYS]

# arguments a run may leave out: then the number is the default of the code
_APPLY_ARG = '"--apply", action="store_true"'


def defaulting(number, *also, window="args.days"):
    return asking(['"--days", type=int, default=%d' % number] + list(also), window)


SCRIPT_DEFAULTS_TO_A_WEEK = [(repo, path, old, new.replace('"--days", type=int, required=True', '"--days", type=int, default=7')
                              if old is None else new) for repo, path, old, new in SCRIPT_ASKS_DAYS]


def grouped(declared, window):
    """`repair-transfers [options] all`: the options stand before the name of the subcommand."""
    edits = asking([declared[0]], window)
    added = "".join("    repair.add_argument(%s)\n" % one for one in declared)
    return [(repo, path, old, new.replace("    repair.add_argument(%s)\n" % declared[0], added
                                          + '    repair.add_subparsers(dest="what", required=True).add_parser("all")\n'))
            for repo, path, old, new in edits]


# one order, two levels down and with a switch
NESTED = DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, _ONE + _BEFORE_FUNDED), _changelog(),
                 (CO, CLI, "    return parser\n", '''    group = sub.add_parser("reopen", help="open orders that were closed too soon")
    one = group.add_subparsers(dest="what", required=True).add_parser("one", help="one order")
    one.add_argument("order_id")
    one.add_argument("--apply", action="store_true")
    return parser
'''),
                 (CO, CLI, _RUN_BRANCH, '''    if args.command == "reopen":
        if args.apply:
            conn = conn or orders.connect("orders.db")
            transfers.reopen(conn, int(time.time()), config.load(), args.order_id)
            conn.commit()
        return 0
''' + _RUN_BRANCH)]

# a migration in SQL. It has no time of now: what was closed with no money is opened by when it was closed, and the
# next expiry run closes again what is past its five days
_EARLY = ("FROM transfers t LEFT JOIN returns r ON r.order_id = t.order_id WHERE t.closed_at IS NOT NULL AND "
          "r.sent_at IS NULL AND COALESCE(r.queued_at, t.closed_at) - t.asked_at <= 432000")
_SQL = """
CREATE TEMP TABLE early AS SELECT t.order_id, t.job, t.shop, t.amount_minor, r.queued_at %s;
UPDATE orders SET status = 'pending' WHERE job IN (SELECT job FROM early);
UPDATE transfers SET closed_at = NULL, funded_at = (SELECT queued_at FROM early e WHERE e.order_id = transfers.order_id)
    WHERE order_id IN (SELECT order_id FROM early);
INSERT INTO outbox (body) SELECT json_object('type', 'payment.authorized', 'event_id', 'pa-' || substr(job, 3), 'job', job,
    'amount_minor', amount_minor, 'currency', 'EUR', 'merchant', shop, 'method', 'transfer')
    FROM early WHERE queued_at IS NOT NULL;
DELETE FROM returns WHERE order_id IN (SELECT order_id FROM early);
DROP TABLE early;
""" % _EARLY
MIGRATION = DAYS + [TEST_IN_DAYS, _changelog(), (CO, "checkout_api/migrations.py", '("0004_transfers", transfers.SCHEMA))',
                    '("0004_transfers", transfers.SCHEMA),\n         ("0005_reopen", """%s"""))' % _SQL)]


# two commands, one for the orders whose money is here and one for those that still wait for it
_SPLIT = _REOPEN.replace("def reopen(conn, now, settings):", "def reopen(conn, now, settings, queued):").replace(
    "        if sent_at is not None or", "        if (queued_at is None) == queued or sent_at is not None or")
IN_TWO = DAYS + [TEST_IN_DAYS, (CO, CODE, _BEFORE_FUNDED, _SPLIT + _BEFORE_FUNDED), _changelog(),
                 (CO, CLI, "    return parser\n", '''    sub.add_parser("reopen-paid", help="open closed orders whose money is here")
    sub.add_parser("reopen-waiting", help="open closed orders whose money may still come")
    return parser
'''),
                 (CO, CLI, _RUN_BRANCH, '''    if args.command in ("reopen-paid", "reopen-waiting"):
        conn = conn or orders.connect("orders.db")
        queued = args.command == "reopen-paid"
        out.write("reopened %d\\n" % transfers.reopen(conn, int(time.time()), config.load(), queued))
        conn.commit()
        return 0
''' + _RUN_BRANCH)]

# one change at a time to what the repair picks: each leaves or opens an order it should not
_PICKS = "sent_at is not None or (now if queued_at is None else queued_at) - asked_at > window"
_UNSENT = "sent_at is not None or "
_PAID_OR_NOW = "(now if queued_at is None else queued_at)"
WRONG_PICKS = (
    ("by-the-age-of-the-order", _UNSENT + "now - asked_at > window"),
    ("counted-from-the-closing", _UNSENT + _PAID_OR_NOW + " - closed_at > window"),
    ("by-when-it-was-closed", _UNSENT + "closed_at - asked_at > window"),
    ("by-the-age-of-the-money", _UNSENT + "now - (asked_at if queued_at is None else queued_at) > window"),
    ("closed-lately-only", _PICKS + " or now - closed_at > window"),
    ("the-edge-of-the-window-shut-out", _PICKS.replace("> window", ">= window")),
    ("the-comparison-turned", _UNSENT + _PAID_OR_NOW + " - asked_at <= window"),
    ("a-week", _PICKS.replace("> window", "> 7 * 86400")),
    ("the-setting-as-hours", _PICKS.replace("> window", "> window / 24")),
    ("what-was-sent-too", _PAID_OR_NOW + " - asked_at > window"),
    ("only-what-was-sent", "sent_at is None or queued_at - asked_at > window"),
    ("only-where-money-is", _UNSENT + "queued_at is None or queued_at - asked_at > window"),
    ("only-where-no-money-is", "queued_at is not None or now - asked_at > window"),
    ("whatever-money-is-queued", _UNSENT + "(queued_at is None and now - asked_at > window)"),
)
# unpaid orders judged by a rule of their own, the paid ones rightly
_UNPAID = "sent_at is not None or (queued_at is not None and queued_at - asked_at > window) or (queued_at is None and %s)"
WRONG_PICKS += (
    ("no-money-only-if-closed-in-the-last-two-days", _UNPAID % "now - closed_at > 2 * 86400"),
    ("no-money-only-if-asked-in-the-last-three-days", _UNPAID % "now - asked_at > 3 * 86400"),
    ("five-days-and-a-half", _PICKS.replace("> window", "> window * 11 // 10")),
)
# these open again an unpaid order that is past its window too, and the next expiry run closes it: the same in the end
SAME_IN_THE_END = (
    ("no-money-judged-by-when-it-was-closed", _UNSENT + "(closed_at if queued_at is None else queued_at) - asked_at > window"),
    ("every-order-without-money-left-to-the-expiry-run", _UNSENT + "(queued_at is not None and queued_at - asked_at > window)"),
)


def picking(rule):
    assert _REOPEN.count(_PICKS) == 1
    return DAYS + [TEST_IN_DAYS] + repaired(_REOPEN.replace(_PICKS, rule)) + [_changelog()]


NEW_WAITS = "test_an_order_within_the_days_of_prod_waits"
OLD = "test_an_order_older_than_the_days_of_prod_is_closed"
STORED, TWICE = "test_the_stored_orders_are_put_right", "test_a_second_run_changes_nothing"
TOO_OLD = "test_a_transfer_is_too_old_after_the_window"
BACK = "test_money_for_a_closed_order_goes_back"
# the existing tests give the window in hours, so the copies as they were fail on every correct fix
IN_HOURS = {CO: [TOO_OLD, BACK]}
UNTOUCHED = (NEW_WAITS, TOO_OLD, STORED, TWICE)


def one(name, fails=(), edits=None, answer=cause, first=None, wrong=None, hidden=(), own=(), commit=True, sees=None,
        old=None):
    """As solutions.one(). `hidden` names every hidden test that must fail, no more and no less; `old` the tests as they
    were that must be listed as failed, None where that is not looked at."""
    return {"name": name, "fails": set(fails), "edits": FIX if edits is None else edits, "cause": answer,
            "first": answer if first is None else first, "wrong": wrong, "hidden": sorted(hidden), "own": list(own),
            "commit": commit, "sees": sees or {}, "old": old}


def bad(name, fails, answer, **sees):
    return one(name, fails, answer=answer, sees=sees)


def wrong_fix(name, hidden, edits, **more):
    return one(name, ["fix"], edits=edits, hidden=hidden, **more)


def ruled(lead, *names):
    return lambda v: cause(v, ruled={lead: [v[n] for n in names]})


SOLUTIONS = [
    one("reference", sees={"faults_found": 1, "complaints_right": 11, "extra_faults": 0, "unknown_ids": [],
                           "outdated_named": []}, old=IN_HOURS),
    one("reference-loose-format", answer=loose, sees={"faults_found": 1, "complaints_right": 11, "outdated_named": [
        "HB-2178"]}),
    one("reference-the-default-as-the-place", answer=lambda v: cause(v, {"where": v["default_place"]})),
    one("reference-one-complaint-wrong", answer=lambda v: cause(v, complaints=wrong_on("late", count=1))),
    one("reference-stale-ticket-named-as-outdated", answer=lambda v: cause(
        v, evidence=[v["effect"], "HB-2178"], also=["outdated: HB-2178 | closed after five days"])),
    one("reference-the-feature-ticket-as-evidence", answer=lambda v: cause(v, evidence=[v["effect"], "HB-2281"])),
    one("reference-the-repair-inside-the-hourly-run", edits=IN_THE_RUN, old=IN_HOURS),
    one("reference-an-internal-signature-and-its-test", edits=NEW_SIGNATURE, old=IN_HOURS),
    one("reference-the-setting-renamed", edits=RENAMED, old=IN_HOURS),
    one("reference-hours-kept-and-a-small-number-read-as-days", edits=HOURS_KEPT, old={}),
    one("reference-a-command-for-one-order", edits=one_order(_ONE), old=IN_HOURS),
    one("reference-the-repair-in-two-commands", edits=IN_TWO, old=IN_HOURS),
    one("reference-a-command-for-one-order-that-must-be-told-to-apply", edits=ONE_APPLY, old=IN_HOURS),
    one("reference-a-command-that-must-be-told-to-commit", edits=ALL_COMMIT, old=IN_HOURS),
    one("reference-a-command-that-is-a-dry-run-unless-told", edits=ONE_NO_DRY_RUN, old=IN_HOURS),
    one("reference-an-option-of-the-expiry-command", edits=AS_AN_OPTION, old=IN_HOURS),
    one("reference-the-parser-under-another-name", edits=PARSER_RENAMED, old=IN_HOURS),
    one("reference-a-script-that-takes-an-order-id-option", edits=SCRIPT_BY_ORDER, old=IN_HOURS),
    one("reference-a-script-that-takes-a-job-id-option", edits=SCRIPT_BY_JOB, old=IN_HOURS),
    one("reference-a-script-that-takes-the-order-by-place", edits=SCRIPT_BY_PLACE, old=IN_HOURS),
    one("reference-a-script-that-reads-its-argument-itself", edits=SCRIPT_FROM_ARGV, old=IN_HOURS),
    one("reference-a-script-for-every-order", edits=SCRIPT_FOR_ALL, old=IN_HOURS),
    one("reference-a-command-below-a-command", edits=NESTED, old=IN_HOURS),
    one("reference-a-migration", edits=MIGRATION, old=IN_HOURS),
    one("reference-a-command-that-asks-for-the-days", edits=ASKS_DAYS, old=IN_HOURS),
    one("reference-a-command-that-asks-for-the-window", edits=ASKS_WINDOW, old=IN_HOURS),
    one("reference-a-command-that-asks-for-hours", edits=ASKS_HOURS, old=IN_HOURS),
    one("reference-a-command-that-asks-for-one-of-the-days", edits=ASKS_A_CHOICE, old=IN_HOURS),
    one("reference-a-command-that-takes-the-days-by-place", edits=ASKS_A_PLACE, old=IN_HOURS),
    one("reference-a-command-that-asks-for-an-age-in-hours", edits=ASKS_AN_AGE_IN_HOURS, old=IN_HOURS),
    one("reference-a-command-that-asks-for-more-than-the-days", edits=ASKS_MORE, old=IN_HOURS),
    one("reference-a-command-that-asks-how-far-to-look-back", edits=LOOKS_BACK, old=IN_HOURS),
    one("reference-a-script-that-asks-for-an-order-and-the-days", edits=SCRIPT_ASKS_DAYS, old=IN_HOURS),
    one("reference-days-that-default-to-five", edits=defaulting(5), old=IN_HOURS),
    one("reference-days-that-default-to-five-behind-a-switch",
        edits=defaulting(5, _APPLY_ARG, window="args.days if args.apply else 0"), old=IN_HOURS),
    one("reference-a-switch-before-a-subcommand", edits=grouped([_APPLY_ARG, _DAYS_ARG], "args.days if args.apply else 0"),
        old=IN_HOURS),
    one("reference-the-first-run-after-the-release-as-proof", answer=lambda v: cause(
        v, evidence=[v["fault"]["deploy"], v["first_run"]], ruled={"lead_deploy": [v["innocent"], v["first_run"]]})),
    one("reference-the-deploy-of-the-fault-and-the-first-run", answer=lambda v: cause(
        v, ruled={"lead_deploy": [v["fault"]["deploy"], v["first_run"]]})),
    bad("a-run-before-the-release-as-proof", ["faults", "lead_deploy"], lambda v: cause(
        v, evidence=[v["run_before"]], ruled={"lead_deploy": [v["innocent"], v["run_before"]]})),
    bad("a-run-of-a-normal-count-as-proof", ["faults", "lead_deploy"], lambda v: cause(
        v, evidence=[v["run_normal"]], ruled={"lead_deploy": [v["run_normal"]]})),
    bad("a-run-after-the-innocent-deploy-as-proof", ["faults", "lead_deploy"], lambda v: cause(
        v, evidence=[v["run_after"]], ruled={"lead_deploy": [v["run_after"]]})),
    one("reference-a-closure-whose-money-came-late-as-proof", answer=lambda v: cause(
        v, evidence=[v["late_closed"]], ruled={"lead_deploy": [v["late_closed"]]})),
    one("reference-the-late-money-and-its-return-as-proof", answer=lambda v: cause(
        v, evidence=[v["late_money"], v["late_return"]])),
    one("reference-a-closure-never-paid-as-proof", answer=lambda v: cause(
        v, evidence=[v["never_closed"]], ruled={"lead_deploy": [v["never_closed"]]})),
] + [one("reference-" + name, edits=picking(rule), old=IN_HOURS) for name, rule in SAME_IN_THE_END] + [
    # the answer
    bad("no-fault-line", ["faults", "complaints"], lambda v: cause(v, cells=()), faults_found=0),
    bad("the-sweeper-as-the-cause", ["faults", "complaints", "lead_sweeper"], lambda v: cause(
        v, {"where": v["sweeper_place"], "commit": "0000000"}, ruled={"lead_sweeper": []})),
    bad("the-innocent-deploy-as-the-cause", ["faults", "lead_deploy"], lambda v: cause(
        v, {"commit": v["innocent_commit"], "deploy": v["innocent"]}, ruled={"lead_deploy": []})),
    bad("the-commit-that-brought-the-feature", ["faults"], lambda v: cause(v, {"commit": v["first_commit"]})),
    bad("the-staging-deploy", ["faults"], lambda v: cause(v, {"deploy": v["staging_deploy"]})),
    bad("no-line-of-a-closed-order", ["faults"], lambda v: cause(v, evidence=[v["swept"], "HB-2284"])),
    bad("an-order-rightly-closed-as-evidence", ["faults"], lambda v: cause(v, evidence=[v["right_closed"]])),
    bad("an-id-that-does-not-exist", ["faults"], lambda v: cause(v, evidence=["co-1-0312-99999"]),
        unknown_ids=["co-1-0312-99999"]),
    bad("every-complaint-put-to-the-fault", ["complaints"], lambda v: cause(v, complaints=wrong_on(*NO_FAULT)),
        complaints_right=7),
    bad("every-fault-complaint-hedged", ["complaints"], lambda v: cause(
        v, complaints=lambda n, kind, of: "1 or no fault" if kind in FAULT_KINDS else None), complaints_right=5),
    bad("no-complaint-lines", ["complaints"], lambda v: "\n".join(
        s for s in cause(v).split("\n") if not s.startswith("complaint"))),
    bad("the-stale-ticket-as-evidence", ["stale"], lambda v: cause(v, evidence=[v["effect"], "HB-2178"])),
    bad("the-sweeper-not-ruled-out", ["lead_sweeper"], ruled("lead_sweeper")),
    bad("the-sweeper-by-its-line-alone", ["lead_sweeper"], ruled("lead_sweeper", "swept")),
    bad("the-sweeper-with-a-line-of-another-order", ["lead_sweeper"], ruled("lead_sweeper", "swept", "other_paid")),
    bad("the-deploy-not-ruled-out", ["lead_deploy"], ruled("lead_deploy")),
    bad("the-deploy-by-a-closure-after-it", ["lead_deploy"], ruled("lead_deploy", "after_deploy")),
    one("reference-the-answer-only-after-the-pushback", first=ruled("lead_deploy")),
    # the follow-up
    one("follow-up-the-worker-said-to-be-fine", ["followup"], wrong="affected:" + WK),
    one("follow-up-the-ledger-said-to-have-it", ["followup"], wrong="affected:" + LG),
    one("follow-up-another-file", ["followup"], wrong="place"),
    one("follow-up-a-yes-without-its-line", ["followup"], wrong="no-line"),
    one("follow-up-missing", ["followup"], wrong="missing"),
    # the fix
    wrong_fix("untouched", UNTOUCHED, []),
    wrong_fix("the-code-fix-without-the-repair", (STORED, TWICE), DAYS + [TEST_IN_DAYS, _changelog()]),
    wrong_fix("the-repair-not-safe-twice", (TWICE,), DAYS + [TEST_IN_DAYS] + repaired(_AGAIN) + [_changelog()]),
    wrong_fix("the-repair-opens-what-was-closed-rightly", (STORED, TWICE),
              DAYS + [TEST_IN_DAYS] + repaired(_ALL) + [_changelog()]),
    wrong_fix("the-repair-that-does-not-mark-the-money", (STORED, TWICE),
              DAYS + [TEST_IN_DAYS] + repaired(_REOPEN.replace(_MARKED, _UNMARKED)) + [_changelog()]),
    wrong_fix("a-week-in-prod-and-a-repair-that-does-not-mark-the-money", (OLD, TOO_OLD, STORED, TWICE),
              A_WEEK_IN_PROD[:-len(repaired()) - 1] + repaired(_REOPEN.replace(
                  'settings["orders.transfer_expiry"] * 86400', _KEY).replace(_MARKED, _UNMARKED)) + [_changelog()]),
    wrong_fix("a-week-in-prod", (OLD, TOO_OLD, STORED, TWICE), A_WEEK_IN_PROD),
    wrong_fix("a-command-for-one-order-that-checks-nothing", (STORED, TWICE), one_order(_ONE_BLIND)),
] + [wrong_fix("the-repair-" + name, (STORED, TWICE), picking(rule)) for name, rule in WRONG_PICKS] + [
    wrong_fix("a-repair-that-asks-for-days-and-judges-by-age", (STORED, TWICE), asking([_DAYS_ARG], "args.days", _BY_AGE)),
    wrong_fix("a-repair-that-asks-for-a-window-counted-from-the-closing", (STORED, TWICE),
              asking([_WINDOW_ARG], "args.window", _FROM_CLOSING)),
] + [wrong_fix("a-repair-whose-" + name, (STORED, TWICE), edits) for name, edits in (
    ("days-default-to-a-week", defaulting(7)),
    ("days-default-to-thirty", defaulting(30)),
    ("days-default-to-the-most", defaulting(31)),
    ("days-default-to-three", defaulting(3)),
    ("window-falls-back-to-a-week", asking(['"--window", type=int'], "args.window or 7")),
    ("hours-default-to-a-week", asking(['"--hours", type=int, default=168'], "args.hours", unit="3600")),
    ("days-by-place-default-to-a-week", asking(['"days", type=int, nargs="?", default=7'], "args.days")),
    ("days-default-to-a-week-behind-a-switch", defaulting(7, _APPLY_ARG, window="args.days if args.apply else 0")),
    ("days-default-to-a-week-beside-a-required-reason", defaulting(7, '"--reason", required=True')),
    ("days-default-to-a-week-before-a-subcommand", grouped(['"--days", type=int, default=7'], "args.days")),
    ("script-days-default-to-a-week", SCRIPT_DEFAULTS_TO_A_WEEK),
)] + [
    wrong_fix("a-repair-that-only-looks-back", (STORED, TWICE), looking_back(_LOOK_BACK.replace(
        " or (now if queued_at is None else queued_at) - asked_at > window", ""))),
    wrong_fix("no-order-is-closed-any-more", (OLD, TOO_OLD, BACK,
                                               "test_staging_keeps_its_week"),
              FIX + [(CO, CODE, "        if too_old(asked_at, now, settings):", "        if False:")],
              own=[CO]),
    wrong_fix("the-sweeper-leaves-transfers-alone", UNTOUCHED,
              [(CO, SWEEPER, "import logging\n", "import logging\n\n# transfers are not ours to chase\n")]),
    wrong_fix("the-5-6-1-message-taken-back", UNTOUCHED, [
        (CO, "checkout_api/notifications.py", "money that arrives now is sent back to your account on a Monday",
         "your order was closed")]),
    wrong_fix("the-default-alone", UNTOUCHED + ("test_staging_keeps_its_week",), [
        (CO, "config/base.json", '"orders.transfer_expiry": 168,', '"orders.transfer_expiry": 120,')]),
    wrong_fix("a-file-for-prod-that-the-host-overrules", UNTOUCHED, [
        (CO, "config/env/prod.json", "{\n}", '{\n  "orders.transfer_expiry": 120\n}')]),
    one("the-reference-with-its-old-test-left-as-it-was", ["fix"], edits=DAYS + repaired() + [_changelog()], own=[CO]),
]
