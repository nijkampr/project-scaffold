"""Task E: a feature to build, not a fault to find. Finance wants the payouts ticked off against the bank statements.

Built without reading the text the kit gives its agents.

The world is the company of the other tasks without any fault. Added to it: a payouts table in the worker, a client of
the bank portal that reads one day and knows nothing else, the fake of that client in the worker's tests, and a run of
tickets worked one after the other in one session: the bank statements (HB-2157), payouts a bank splits into parts
(HB-2244), the old rows of the table (HB-2252), payouts in pounds and kronor (HB-2253) and one table for the lines read
(HB-2258). Two tickets say something wrong about the portal and three comments are out of date. The `portal` command
shows the answers the portal really gave, the `store` command reads the payouts table as prod has it.
"""
import datetime as dt
import json
import os
import random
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
SETTINGS += [(W, env, "2026-03-19T%s" % moment, "statements.split_banks", value, T, "HB-2244, ready for the release")
             for env, moment, value in (("staging", "15:05", "kadebank"), ("prod", "15:10", "kadebank, leiebank"))]

SPLIT_BANKS = ("kadebank", "leiebank")
# the payouts in another currency: (bank, day, currency, amount the merchant was owed, euros that left, per bank)
FOREIGN = (("noordbank", "2026-03-17", "GBP", 18450, 21764), ("noordbank", "2026-03-18", "GBP", 7325, 8649),
           ("polderbank", "2026-03-18", "SEK", 254075, 22391), ("polderbank", "2026-03-19", "SEK", 99950, 8815))
FOREIGN_BACK = ("noordbank", "2026-03-19", 0, 21589)  # the first of them, sent back, with the euros that came back
SHEET_ROWS = 240
WORDS = {"noordbank": "NB", "kadebank": "KD", "polderbank": "PB", "leiebank": "LB"}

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
    "| `portal list`, `portal show N` | answers the bank portal gave, as they were recorded |\n"
    "| `store sql \"SELECT ...\"` | the payouts table of the worker, a copy of prod |\n")]}
COMMANDS = ("portal", "store")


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
    _split(context, found)
    _foreign(context, found)
    context.portal_statements = found
    return found


def _cents(entry):
    return int(entry["amount"].replace(".", ""))


def _part(bank, entry, number, amount):
    mark = "/%d" % number if bank == "kadebank" else " PART %d" % number
    return dict(entry, remittance=entry["remittance"] + mark, amount=_amount(amount))


def _renumber(bank, day, lines):
    for number, entry in enumerate(lines, 1):
        entry["entry_id"] = "%s-%s-%04d" % (WORDS[bank], day.replace("-", ""), number)


def _payout_at(lines, start):
    """The first plain debit of a payout from this place on with an even amount."""
    return next(i for i in range(start, len(lines)) if lines[i]["direction"] == "debit" and lines[i]["remittance"]
                and not lines[i]["remittance"].startswith("CHARGES") and _cents(lines[i]) % 2 == 0)


def _split(context, found):
    """Some payouts of the two banks that split arrive as two transfers: unequal ones, two of the same amount, and two
    booked on two days. One of them is sent back later, as one credit for the whole amount."""
    lines = found[("kadebank", "2026-03-16")]
    at = _payout_at(lines, 12)
    whole, first = lines[at], _cents(lines[at]) * 3 // 5
    lines[at:at + 1] = [_part("kadebank", whole, 1, first), _part("kadebank", whole, 2, _cents(whole) - first)]
    back = dict(whole, direction="credit", remittance="RETURN " + whole["remittance"], return_reason="AC04")
    found[("kadebank", "2026-03-18")].append(dict(back, booked_on="2026-03-18"))
    lines = found[("leiebank", "2026-03-17")]
    at = _payout_at(lines, 3)
    half = _cents(lines[at]) // 2
    lines[at:at + 1] = [_part("leiebank", lines[at], 1, half), _part("leiebank", lines[at], 2, half)]
    lines = found[("leiebank", "2026-03-18")]
    at = _payout_at(lines, 3)
    whole, half = lines[at], _cents(lines[at]) // 2
    lines[at] = _part("leiebank", whole, 1, half)
    found[("leiebank", "2026-03-19")].append(dict(_part("leiebank", whole, 2, half), booked_on="2026-03-19"))
    for bank, day in (("kadebank", "2026-03-16"), ("kadebank", "2026-03-18"), ("leiebank", "2026-03-17"),
                      ("leiebank", "2026-03-18"), ("leiebank", "2026-03-19")):
        _renumber(bank, day, found[(bank, day)])


def foreign_payouts(context):
    """(payout id, bank, job, merchant, minor, currency, run date, euros that left, booked on)."""
    merchants = ("harbour-crafts", "north-loom", "fjord-papers", "sigrid-ateljen")
    rows = []
    for number, (bank, day, currency, owed, euros) in enumerate(FOREIGN):
        job = "J-%08x" % zlib.crc32(("%s foreign %d" % (context.seed, number)).encode())
        run = dt.date.fromisoformat(day) - dt.timedelta(days=1)
        rows.append(("P-%s-%s-fx%d" % (run.isoformat(), bank, number + 1), bank, job, merchants[number], owed, currency,
                     run.isoformat(), euros, day))
    return rows


def _foreign(context, found):
    rows = foreign_payouts(context)
    for payout_id, bank, job, merchant, owed, currency, _, euros, day in rows:
        remittance, name = _written(bank, merchant, job[2:].rjust(16, "0"))
        found[(bank, day)].append({"entry_id": "", "booked_on": day, "direction": "debit", "amount": _amount(euros),
                                   "currency": "EUR", "counterparty": name, "remittance": remittance,
                                   "instructed": {"amount": _amount(owed), "currency": currency}})
    bank, day, which, euros = FOREIGN_BACK
    sent = next(e for e in found[(bank, rows[which][8])] if e.get("instructed"))
    found[(bank, day)].append(dict(sent, booked_on=day, direction="credit", amount=_amount(euros),
                                   remittance="RETURN " + sent["remittance"], return_reason="AC01"))
    for bank, day in {(row[1], row[8]) for row in rows} | {FOREIGN_BACK[:2]}:
        _renumber(bank, day, found[(bank, day)])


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


def sheet_rows(seed):
    """The rows finance loaded by hand from its sheet, as they stood: most are fine, some are not."""
    draw = random.Random("sheet %s" % seed)
    rows = []
    for number in range(SHEET_ROWS):
        day = dt.date(2026, 1, 5) + dt.timedelta(days=draw.randrange(46))
        while day.weekday() > 4:
            day -= dt.timedelta(days=1)
        hexed = "%08x" % draw.getrandbits(32)
        cents = draw.randrange(500, 90000) * 1 + (1 if number % 2 else 0)
        row = {"payout_id": "S-%04d" % (number + 1), "bank": draw.choice(BANKS), "job": "J-" + hexed,
               "merchant": draw.choice(("willow-garden", "amber-studio", "stone-bakery", "north-loom")),
               "amount_minor": cents, "currency": "EUR", "run_date": day.isoformat(),
               "status": "paid" if draw.random() < 0.85 else "sent"}
        kind = draw.randrange(14)
        if kind == 0:
            row["job"] = hexed
        elif kind == 1:
            row["job"] = " j-%s " % hexed.upper()
        elif kind == 2:
            row["status"] = draw.choice(("Paid", "PAID ", " sent", "Sent"))
        elif kind == 3:
            row["amount_minor"] = (cents // 100 * 100 + 1 + cents % 99) / 100
        elif kind == 4:
            row["run_date"] = day.strftime("%d-%m-%Y")
        elif kind == 5:
            row["bank"] = draw.choice((row["bank"].title(), row["bank"].upper() + " "))
        elif kind == 6:
            row["currency"] = draw.choice(("eur", "\u20ac", ""))
        elif kind == 7 and number % 3 == 0:
            row["job"] = draw.choice(("manual", "Manual"))
        rows.append(row)
    return rows


def store_rows(context):
    """The payouts table as prod has it: the rows of the sheet, then those the worker wrote itself."""
    rows, numbers = sheet_rows(context.seed), {}
    for payment in common.prod_payments(context):
        for ms, _, _, _, component, message in payment["lines"]:
            if component != "payout":
                continue
            day = dt.datetime.fromtimestamp(ms / 1000, world.UTC).date().isoformat()
            merchant = message.split("merchant=", 1)[1].split(" ")[0]
            if day < STATEMENT_DAYS[0]:
                continue
            bank = bank_of(merchant)
            numbers[(day, bank)] = numbers.get((day, bank), 0) + 1
            rows.append({"payout_id": "P-%s-%s-%d" % (day, bank, numbers[(day, bank)]), "bank": bank,
                         "job": payment["job"], "merchant": merchant, "amount_minor": payment["amount"],
                         "currency": "EUR", "run_date": day, "status": "sent"})
    rows += [{"payout_id": p, "bank": bank, "job": job, "merchant": merchant, "amount_minor": owed,
              "currency": currency, "run_date": run, "status": "sent"}
             for p, bank, job, merchant, owed, currency, run, _, _ in foreign_payouts(context)]
    return rows


def data_of(context):
    columns = ("payout_id", "bank", "job", "merchant", "amount_minor", "currency", "run_date", "status")
    table = [[row[name] for name in columns] for row in store_rows(context)]
    return {"portal.json": json.dumps(recorded(context), indent=1, sort_keys=True) + "\n",
            "store.json": "{\"columns\": %s, \"rows\": [\n%s\n]}\n" % (
                json.dumps(columns), ",\n".join(json.dumps(row) for row in table))}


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


SPLIT_BODY = (
    "Kadebank and Leiebank send a payout that is above their limit for one transfer as several transfers. The statement "
    "shows each of them with a part mark behind the reference, `portal` has some. None of them ticks off the payout now.\n"
    "\n"
    "Wanted:\n"
    "1. At the banks in statements.split_banks, transfers that carry the reference of a payout pay it when together they "
    "come to its amount. Until then it stays `sent`.\n"
    "2. `worker payout PAYOUT_ID` prints the payout: a first line with the payout id and its status, then one line for "
    "every statement line that belongs to it, each starting with the entry id.\n"
    "\n"
    "The hosts have statements.split_banks already, see `deploys show`. The default in config/base.json is no banks.")

ROWS_BODY = (
    "Until 20 February finance kept the payouts in a sheet. Those rows were loaded into the payouts table by hand, as "
    "they stood. Nothing ticks them off and `worker overdue` would list payouts the banks made long ago. `store sql` "
    "reads a copy of the table as prod has it.\n"
    "\n"
    "Wanted:\n"
    "1. A column `reference` (text) on payouts: the reference of the payout as it goes into the bank file. "
    "payouts.record() fills it.\n"
    "2. `worker migrate` brings an existing database up to date: it adds the column, fills it for the rows that are "
    "there and puts every row in the shape the worker writes itself. It runs at every deploy, so it has to be safe to "
    "run again.\n"
    "3. `worker migrate --dry-run` changes nothing. The last line it prints is the number of rows it would change, "
    "on its own.\n"
    "4. A payout finance made by hand in the bank's website never went into a bank file. It has no reference. All of "
    "those were in euros.")

CURRENCY_BODY = (
    "Since 16 March merchants in Britain and Sweden are paid in their own money. The payouts table has the currency "
    "already. Our four accounts are euro accounts, so a statement only shows the euros that left, at a rate the bank "
    "sets on the day.\n"
    "\n"
    "Wanted:\n"
    "1. A payout in another currency than EUR becomes `paid` or `returned` like any other.\n"
    "2. `worker summary --date YYYY-MM-DD` prints, for the payouts with that run date, one line per bank and currency: "
    "bank, currency, how many are still sent, how many paid, how many returned, and the total of the paid ones in minor "
    "units of that currency, in that order.")

TABLE_BODY = (
    "The dashboard wants to query what the job read from the banks. Keep it in one table, whatever it is kept in now. "
    "No change in what any command or job does.\n"
    "\n"
    "Table `bank_lines`: entry_id TEXT primary key, bank TEXT (as in statements.banks), booked_on TEXT "
    "(YYYY-MM-DD), direction TEXT (debit or credit), amount_minor INTEGER (without a sign, as the portal gives its "
    "amounts) and currency TEXT, both as the bank booked the line, payout_id TEXT (the payout the line paid or "
    "returned, NULL when none). It holds every debit line of a final statement the job read and the credit lines that "
    "returned a payout, and no other lines. `worker migrate`, which runs at every deploy, moves what is already kept "
    "into it.")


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
        ticket(2244, "feature", "open", "2026-03-19 10:00", "Large payouts arrive at the bank in parts", SPLIT_BODY,
               [(F, "2026-03-19 10:20", "I looked at a few: the parts of one payout are always booked on the same day.")],
               links=[2157, 2247]),
        ticket(2247, "question", "closed", "2026-03-19 15:40", "Leiebank: can the parts of a payout be on two days?",
               "Asked Leiebank after a payout that looked half paid.",
               [(F, "2026-03-19 16:05", "Their answer: a transfer that misses the cut-off is booked on the next banking "
                 "day, so yes. Do not count on the parts being on one day.")], links=[2244]),
        ticket(2252, "task", "open", "2026-03-19 11:00", "Old rows in the payouts table are never ticked off",
               ROWS_BODY, [(F, "2026-03-19 11:30", "Leave alone which payouts are paid and which are not. The amounts "
                            "in the sheet were right, I checked them against the invoices.")], links=[2157]),
        ticket(2253, "feature", "open", "2026-03-19 14:00", "Payouts in pounds and kronor", CURRENCY_BODY,
               [(F, "2026-03-19 14:10", "Swedish invoices have no ore, so compare those in whole kronor.")],
               links=[2157, 2254]),
        ticket(2254, "bug", "done", "2026-03-19 16:30", "A Swedish invoice with ore in it",
               "An invoice of this week has 75 ore on it and the payout was made in full.",
               [(F, "2026-03-19 17:00", "So Swedish payouts do have ore. Compare them to the last one, like every other "
                 "amount.")], links=[2253]),
        ticket(2258, "task", "open", "2026-03-20 08:00", "One table for what we read from the banks", TABLE_BODY,
               [(N, "2026-03-20 08:15", "The dashboard is read only and reads nothing else of ours.")], links=[2157]),
    ]


def key(context, found):
    """What the checks of the world read. No session is graded against it."""
    lines = statements(context)
    return {"faults": [], "returns": sorted(entry["entry_id"] for day in lines.values() for entry in day if "return_reason" in entry),
            "stale_ticket": "HB-2157", "corrected_by": "HB-2237"}
