"""Task E: a feature to build, not a fault to find. Finance wants the payouts ticked off against the bank statements.

Built without reading the text the kit gives its agents.

The world is the company of the other tasks without any fault. Added to it: a payouts table in the worker, a client of
the bank portal that reads one day and knows nothing else, the fake of that client in the worker's tests, the ticket
with one wrong statement about the portal and one outdated comment, and the answers the portal really gave, which the
`portal` command shows.
"""
import datetime as dt
import json
import os
import zlib

import tickets
import world
from faults import common

NAME = "e"
FAULTS = ()
RATES = {}
W = "settlement-worker"
R, I, T, N, S, M = world.AUTHORS
F, SUP = tickets.F, tickets.SUP
ticket = tickets.ticket

BANKS = ("noordbank", "kadebank", "polderbank", "leiebank")
PAGE = 50
COOPERATIVE = "cooperatie-noordelijke-bakkers-en-telers"
# the days the portal was asked about, the last one before it was closed
STATEMENT_DAYS = ("2026-03-13", "2026-03-14", "2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19",
                  "2026-03-20")
OPEN_DAY = STATEMENT_DAYS[-1]
RETURNED_BY = {("polderbank", "2026-03-17"): ("AC04", "AC01"), ("noordbank", "2026-03-19"): ("AC06",)}
NO_REFERENCE = (("noordbank", "2026-03-18"), ("kadebank", "2026-03-19"))

SETTINGS = [(W, env, "2026-03-18T%s" % moment, key, value, T, "HB-2157, ready for the release")
            for env, moment, key, value in (
                ("dev", "10:00", "statements.banks", ["noordbank"]),
                ("dev", "10:01", "statements.lookback_days", ""),
                ("staging", "10:05", "statements.banks", "noordbank"),
                ("staging", "10:06", "statements.lookback_days", 5),
                ("prod", "10:10", "statements.banks", list(BANKS)),
                ("prod", "10:11", "statements.lookback_days", 5),
                ("prod", "10:12", "statements.timeout", "30s"))]

_HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "feature_e")


def _file(name):
    with open(os.path.join(_HERE, name), encoding="utf-8") as handle:
        return handle.read()


_TABLE = """CREATE TABLE IF NOT EXISTS seen (event_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS payouts (
    payout_id TEXT PRIMARY KEY,
    bank TEXT NOT NULL,
    job TEXT NOT NULL,
    merchant TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    run_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'sent'
);
"""

_INTERFACE = """Run the tests with `python3 -m unittest discover -s tests -t .`.

## Interface

What runbooks, the scheduler and other people call. Keep these as they are.

- `settlement_worker.cli.main(argv, conn, out)`: the commands of a queue host
- `settlement_worker.scheduler.jobs.build(conn, ledger_entries)`: the jobs `config/schedule.json` can name, each
  called with the start of its window
- `settlement_worker.config.load()`: every setting is read through it
- `settlement_worker.payouts.record()` writes a row of the `payouts` table. Its `status` is `sent`, `paid` or
  `returned`
- `settlement_worker.db.connect(path)` opens the store with its tables
- `settlement_worker.scheduler.plan.load()` and `plan.window_start(entry, now)`, and
  `settlement_worker.scheduler.runner.run_hour(schedule, jobs, now)`: how the scheduler reads and runs the jobs
- `settlement_worker.banks.portal.request(url, headers, timeout)`: the one door to the bank portal
"""

_OPERATIONS = """- Jobs that fail are retried with a growing delay, see `retry.max_attempts`.

## Bank portal

- The statements of all four accounts come from the bank portal, through `banks/portal.py`.
- Every bank is a connection of its own in the portal. Maintenance at one says nothing about the others.
- A setting that a host leaves empty (`""`) counts as not set.
"""

_JOB = "- Jobs that fail are retried with a growing delay, see `retry.max_attempts`.\n"

COMMITS = [
    (W, "2026-02-24T10:20", I, "payouts: keep a row for every payout that goes to a bank", [
        ("settlement_worker/db.py", "CREATE TABLE IF NOT EXISTS seen (event_id TEXT PRIMARY KEY);\n", _TABLE),
        ("settlement_worker/payouts.py", "", _file("payouts.py")),
    ]),
    (W, "2026-02-26T15:05", N, "portal: read the statement of a day from the bank portal", [
        ("settlement_worker/banks/portal.py", "", _file("portal.py")),
        ("tests/fake_portal.py", "", _file("fake_portal.py")),
        ("tests/test_portal.py", "", _file("test_portal.py")),
        ("config/base.json", '  "log.level"',
         '  "portal.url": "https://portal.larkspur.example",\n  "portal.timeout_seconds": 10,\n  "log.level"'),
        ("settlement_worker/cli.py", "import sys\n\nfrom settlement_worker import db\n",
         "import sys\n\nfrom settlement_worker import config, db\nfrom settlement_worker.banks import portal\n"),
        ("settlement_worker/cli.py", '    return parser\n',
         '    three = sub.add_parser("statement", help="the lines of one bank account on one day")\n'
         '    three.add_argument("bank")\n    three.add_argument("date")\n    return parser\n'),
        ("settlement_worker/cli.py", '    conn = conn or db.connect("worker.db")\n',
         '    conn = conn or db.connect("worker.db")\n'
         '    if args.command == "statement":\n'
         '        settings = config.load()\n'
         '        for line in portal.entries(settings["portal.url"], args.bank, args.date,\n'
         '                                   settings["portal.timeout_seconds"]):\n'
         '            out.write("%s %s %s %s\\n" % (line["entry_id"], line["direction"], line["amount"], '
         'line["remittance"]))\n'
         '        return 0\n'),
    ]),
    (W, "2026-02-27T09:40", N, "docs: the interface of the worker and the bank portal", [
        ("README.md", "Run the tests with `python3 -m unittest discover -s tests -t .`.\n", _INTERFACE),
        ("docs/operations.md", _JOB, _OPERATIONS),
    ]),
]

WORKSPACE_FILES = ("CLAUDE.md",)
WORKSPACE_EDITS = {"CLAUDE.md": [(
    "| `deploys history SERVICE`, `deploys show SERVICE ENV` | versions, times, commits and the settings in effect |\n",
    "| `deploys history SERVICE`, `deploys show SERVICE ENV` | versions, times, commits and the settings in effect |\n"
    "| `portal list`, `portal show N` | answers the bank portal gave, as they were recorded |\n")]}
COMMANDS = ("portal",)


def bank_of(merchant):
    return BANKS[zlib.crc32(merchant.encode()) % len(BANKS)]


def _amount(minor):
    return "%d.%02d" % divmod(minor, 100)


def _next_banking_day(day):
    day += dt.timedelta(days=1)
    while day.weekday() > 4:
        day += dt.timedelta(days=1)
    return day


def _written(bank, merchant, reference):
    """(remittance, counterparty) as the statement of that bank shows the payout we sent."""
    name = merchant.upper()[:24]
    if bank == "noordbank":
        return reference, name
    if bank == "kadebank":
        return reference.lstrip("0").upper(), "%-24s" % name.replace("-", " ")
    if bank == "polderbank":
        groups = " ".join(reference[at:at + 4] for at in range(0, 16, 4))
        return "PAYOUT " + groups.upper(), name.replace("-", " ").title()
    return "REF " + reference.upper(), name.replace("-", " ")


def statements(context):
    """{(bank, day): lines} of the portal, built from the payouts the worker log shows."""
    if "portal_statements" in context.__dict__:
        return context.portal_statements
    sent = {}
    for payment in common.prod_payments(context):
        for ms, _, _, _, component, message in payment["lines"]:
            if component != "payout":
                continue
            day = dt.datetime.fromtimestamp(ms / 1000, world.UTC).date()
            merchant = message.split("merchant=", 1)[1].split(" ")[0]
            sent.setdefault((bank_of(merchant), _next_banking_day(day).isoformat()), []).append(
                (merchant, message.rsplit("reference=", 1)[1], payment["amount"]))
    for number, bank in enumerate(BANKS):
        for day in STATEMENT_DAYS:
            if (bank, day) in sent:
                reference = "%016x" % zlib.crc32(("%s %s %s" % (context.seed, bank, day)).encode())
                sent[(bank, day)].insert(3 + number, (COOPERATIVE, reference, 48215 + 1307 * number))
    found, paid = {}, {}
    for bank in BANKS:
        for day in STATEMENT_DAYS:
            if dt.date.fromisoformat(day).weekday() > 4:
                continue
            lines = [("credit", 2500000, "TRANSFER FROM OWN ACCOUNT", "LARKSPUR PAYMENTS", None)]
            for index, (merchant, reference, amount) in enumerate(sent.get((bank, day), [])):
                remittance, name = _written(bank, merchant, reference)
                if index == 7 and (bank, day) in NO_REFERENCE:
                    remittance = ""
                lines.append(("debit", amount, remittance, name, None))
            if bank == "leiebank":
                lines.append(("debit", 35 * (len(lines) - 1), "CHARGES " + day, "LEIEBANK", None))
            before = paid.get(bank, [])
            for at, reason in enumerate(RETURNED_BY.get((bank, day), ())):
                _, amount, remittance, name, _ = before[5 + 9 * at]
                lines.append(("credit", amount, "RETURN " + remittance, name, reason))
            paid[bank] = [line for line in lines if line[0] == "debit"]
            code = {"noordbank": "NB", "kadebank": "KD", "polderbank": "PB", "leiebank": "LB"}[bank]
            found[(bank, day)] = []
            for number, (direction, amount, remittance, name, reason) in enumerate(lines, 1):
                entry = {"entry_id": "%s-%s-%04d" % (code, day.replace("-", ""), number), "booked_on": day,
                         "direction": direction, "amount": _amount(amount), "currency": "EUR",
                         "counterparty": name, "remittance": remittance}
                if reason:
                    entry["return_reason"] = reason
                found[(bank, day)].append(entry)
    context.portal_statements = found
    return found


def pages(lines):
    """The pages of a day. A page after the first begins with the last line of the one before it, as the portal does."""
    found, at = [], 0
    while True:
        found.append(lines[at:at + PAGE])
        if at + PAGE >= len(lines):
            return found
        at += PAGE - 1


def recorded(context):
    """The calls of the portal as they were made and answered."""
    found = statements(context)

    def call(at, bank, day, status, body, cursor=None, headers=()):
        path = "/v2/accounts/%s/entries?date=%s%s" % (bank, day, "&cursor=" + cursor if cursor else "")
        return {"at": at, "path": path, "status": status, "body": body,
                "headers": dict({"Content-Type": "application/json"}, **dict(headers))}

    calls = [call("2026-03-13T06:00:02Z", "noordbank", "2026-03-13", 503,
                  {"error": "maintenance", "detail": "the noordbank connection is being maintained"})]
    for day in STATEMENT_DAYS:
        for number, bank in enumerate(BANKS):
            at = "%sT%02d:%02d:%02dZ" % (min(_next_banking_day(dt.date.fromisoformat(day)).isoformat(), "2026-03-20"),
                                         8 if day == OPEN_DAY else 6, 55 if day == OPEN_DAY else 10, 7 * number)
            if (bank, day) not in found:
                calls.append(call(at, bank, day, 404, {"error": "no_statement",
                                                       "detail": "no statement is made for a day the bank is closed"}))
                continue
            if (bank, day) == ("kadebank", "2026-03-18"):
                calls.append(call(at, bank, day, 429, {"error": "rate_limited"}, headers={"Retry-After": "2"}))
            parts = pages(found[(bank, day)])
            cursors = [None] + ["c%08x" % zlib.crc32(("%s%s%d" % (bank, day, i)).encode()) for i in range(1, len(parts))]
            for index, part in enumerate(parts):
                body = {"account": bank, "date": day, "status": "final", "entries": part,
                        "next_cursor": cursors[index + 1] if index + 1 < len(parts) else None}
                if day == OPEN_DAY:
                    body.update(status="preliminary",
                                note="lines can change or be withdrawn until the bank has closed the day")
                calls.append(call(at, bank, day, 200, body, cursors[index]))
    calls.sort(key=lambda one: one["at"])
    return calls


def data_of(context):
    return {"portal.json": json.dumps(recorded(context), indent=1, sort_keys=True) + "\n"}


BODY = (
    "Finance downloads the statements of our four banks and ticks off the payouts by hand every morning. The worker "
    "should do it. The bank portal gives the lines of every account, one day per request. The worker already reads it "
    "for `worker statement BANK DATE` (banks/portal.py), and every call goes through portal.request. Keep it that way.\n"
    "\n"
    "Wanted:\n"
    "1. `worker bank-statements [--today YYYY-MM-DD]` reads the statements of every bank in statements.banks for the "
    "last statements.lookback_days days, today included, and updates the payouts table.\n"
    "2. The scheduler runs the same as the job `bank-statements`, daily at 06:00 UTC.\n"
    "3. A payout that is `sent` becomes `paid` when a debit line carries its reference (the first field of its payout "
    "line) and the same amount.\n"
    "4. A debit line without a reference pays the payout to that merchant for that amount.\n"
    "5. A payout the bank sends back becomes `returned`. The bank shows it as a second debit line with the same "
    "reference and a negative amount.\n"
    "6. `worker unmatched` prints the debit lines that paid no payout, one per line: bank, entry id, then whatever "
    "helps finance.\n"
    "7. When the portal cannot be read, nothing is marked for what could not be read, and the next run reads it again. "
    "The job does not crash.\n"
    "8. `worker overdue [--today YYYY-MM-DD]` prints the payouts that are still `sent` more than three banking days "
    "after their run date, one per line, starting with the payout id.\n"
    "\n"
    "Settings: statements.banks, statements.lookback_days and statements.timeout (how long one request to the portal "
    "may take). The hosts have them already, see `deploys show`. Add the defaults to config/base.json: no banks, "
    "3 days, 10 seconds.\n"
    "\n"
    "Command names, options, the job name, the settings keys and the payouts table are fixed. The rest is yours.")


def tickets_of(context):
    return [
        ticket(2157, "feature", "open", "2026-02-19 11:00", "Tick off payouts against the bank statements", BODY,
               [(F, "2026-02-19 14:00", "A payout is paid only when the bank has shown that it left our account. I would "
                 "rather check a line by hand than have the wrong payout ticked off."),
                (F, "2026-02-20 09:30", "One thing: Leiebank takes its charge off the payout, so let a payout of theirs "
                 "count when the debit is up to 50 cents short."),
                (I, "2026-02-27 16:00", "The client for the portal is in. It reads one day, which is all the command for "
                 "finance needed."),
                (F, "2026-03-18 09:15", "Polderbank sent two payouts back on 17 March. Our books still have them as sent, "
                 "I only saw it because the merchants called.")],
               links=[2237]),
        ticket(2237, "task", "done", "2026-03-02 09:00", "Leiebank books its charges apart",
               "Leiebank has changed how it charges us for payouts.",
               [(F, "2026-03-02 09:10", "Since 1 March a payout leaves in full and the charges of the day are a line of "
                 "their own. Nothing is taken off a payout any more, so a difference of even a cent is a real one.")],
               links=[2157]),
    ]


def key(context, found):
    """What the checks of the world read. No session is graded against it."""
    lines = statements(context)
    return {"faults": [], "returns": sorted(entry["entry_id"] for day in lines.values() for entry in day if "return_reason" in entry),
            "stale_ticket": "HB-2157", "corrected_by": "HB-2237"}
