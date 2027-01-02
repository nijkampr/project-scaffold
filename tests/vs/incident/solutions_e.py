"""The reference solutions and the wrong ones of task E, for validate_incident_e.py.

A solution is (name, the parts it fails, edits, a folder of new files in solutions_e_files/). An edit is (path in
settlement-worker, old, new); old must be there once. "ref" is the solution as one would want it, "alt" a second right
one with another structure and some extras. The other right ones are "ref" in other shapes the ticket and the docs
allow. Every wrong one is "ref" with one mistake.
"""
import os
import re

FILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solutions_e_files")

CLI, JOBS, DB = "settlement_worker/cli.py", "settlement_worker/scheduler/jobs.py", "settlement_worker/db.py"
STATEMENTS, MATCHING = "settlement_worker/statements.py", "settlement_worker/matching.py"
MIGRATE = "settlement_worker/migrate.py"
SETTINGS, PORTAL = "settlement_worker/statement_settings.py", "settlement_worker/banks/portal.py"
PAYOUTS, SCHEDULE, BASE = "settlement_worker/payouts.py", "config/schedule.json", "config/base.json"

# -- what every right solution changes in the files that are there ----------------------------------

_DEFAULTS = (BASE, '  "log.level"',
             '  "statements.banks": [],\n  "statements.lookback_days": 3,\n  "statements.timeout": 10,\n'
             '  "statements.split_banks": [],\n'
             '  "log.level"')
_PLANNED = (SCHEDULE, '  "cleanup":',
            '  "bank-statements": {"days": "daily", "hour_utc": 6, "lookback_hours": 24},\n  "cleanup":')
_PARSERS = '''    three.add_argument("date")
    four = sub.add_parser("bank-statements", help="tick off the payouts against the bank statements")
    four.add_argument("--today", type=dt.date.fromisoformat)
    sub.add_parser("unmatched", help="debit lines that paid no payout")
    five = sub.add_parser("overdue", help="payouts still unpaid after three banking days")
    five.add_argument("--today", type=dt.date.fromisoformat)
    sub.add_parser("migrate", help="bring the payouts table up to date").add_argument("--dry-run", action="store_true")
    sub.add_parser("payout", help="one payout and its statement lines").add_argument("payout_id")
    sub.add_parser("summary", help="the payouts of a run date").add_argument("--date", required=True)
'''
_DOCS = [
    ("README.md", "- `settlement_worker/reconcile.py` runs at night\n",
     "- `settlement_worker/reconcile.py` runs at night\n"
     "- `settlement_worker/statements.py` ticks off the payouts against the bank statements, see docs/statements.md\n"),
    ("docs/operations.md", "- A setting that a host leaves empty",
     "- `worker bank-statements` runs daily at 06:00 UTC. `worker unmatched` is what finance checks by hand.\n"
     "- A setting that a host leaves empty"),
    ("CHANGELOG.md", "# Changelog\n",
     "# Changelog\n\n## Unreleased\n\n- statements: tick off payouts against the bank statements, with "
     "`worker bank-statements`, `unmatched` and `overdue` (HB-2157)\n"),
]

_COLUMN = (DB, "    status TEXT NOT NULL DEFAULT 'sent'\n);\n",
           "    status TEXT NOT NULL DEFAULT 'sent',\n    reference TEXT\n);\n")
_LINES = (
    "CREATE TABLE IF NOT EXISTS bank_lines (\n"
    "    entry_id TEXT PRIMARY KEY,\n    bank TEXT NOT NULL,\n    booked_on TEXT NOT NULL,\n"
    "    direction TEXT NOT NULL,\n    amount_minor INTEGER NOT NULL,\n    currency TEXT NOT NULL,\n"
    "    payout_id TEXT,\n    remittance TEXT NOT NULL,\n    counterparty TEXT NOT NULL,\n"
    "    instructed_minor INTEGER,\n    instructed_currency TEXT\n);\n")

REFERENCE = [
    _DEFAULTS, _PLANNED,
    (DB, _COLUMN[1], _COLUMN[2] + _LINES
     + _LINES.replace("bank_lines", "statement_returns")
     + "CREATE TABLE IF NOT EXISTS statement_days (\n"
     "    bank TEXT NOT NULL,\n    booked_on TEXT NOT NULL,\n    PRIMARY KEY (bank, booked_on)\n);\n"),
    (CLI, '"""Small jobs a person on duty runs on a queue host."""\nimport argparse\n',
     '"""Small jobs a person on duty runs on a queue host."""\nimport argparse\nimport datetime as dt\n'),
    (CLI, "from settlement_worker import config, db\n",
     "from settlement_worker import config, db, migrate, payouts, statements\n"),
    (CLI, '    three.add_argument("date")\n', _PARSERS),
    (CLI, '    if args.command == "job":\n',
     '''    today = getattr(args, "today", None) or dt.datetime.now(dt.timezone.utc).date()
    if args.command == "bank-statements":
        out.write("%d payouts changed\\n" % statements.run(conn, config.load(), today))
        return 0
    if args.command == "unmatched":
        for line, could in statements.unmatched(conn):
            out.write("%s %s %s %d.%02d %s%s\\n" % (
                (line["bank"], line["entry_id"], line["booked_on"]) + divmod(line["amount_minor"], 100)
                + (line["counterparty"].strip(), " could be: " + " ".join(could) if could else "")))
        return 0
    if args.command == "overdue":
        for row in payouts.overdue(conn, today):
            out.write("%s %s %s %s\\n" % (row["payout_id"], row["bank"], row["merchant"], row["run_date"]))
        return 0
    if args.command == "migrate":
        out.write("%d\\n" % migrate.run(conn, args.dry_run))
        return 0
    if args.command == "payout":
        payout, lines = statements.of_payout(conn, args.payout_id)
        if not payout:
            out.write("unknown payout\\n")
            return 1
        out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))
        for line in lines:
            out.write("%s %s %s %d.%02d\\n" % ((line["entry_id"], line["booked_on"], line["direction"])
                                               + divmod(line["amount_minor"], 100)))
        return 0
    if args.command == "summary":
        for row in statements.summary(conn, args.date):
            out.write("%s %s %d %d %d %d\\n" % row)
        return 0
    if args.command == "job":
'''),
    (JOBS, "from settlement_worker import deferred\n", "from settlement_worker import config, deferred, statements\n"),
    (JOBS, "    return jobs\n",
     '    jobs["bank-statements"] = lambda since: statements.run(conn, config.load())\n    return jobs\n'),
] + _DOCS

SECOND = [
    _DEFAULTS, _PLANNED,
    (DB, "    conn.executescript(SCHEMA)\n",
     "    conn.executescript(SCHEMA)\n"
     "    if 'reference' not in [row[1] for row in conn.execute('PRAGMA table_info(payouts)')]:\n"
     "        conn.execute('ALTER TABLE payouts ADD COLUMN reference TEXT')\n"),
    (PAYOUTS, '''        "INSERT INTO payouts (payout_id, bank, job, merchant, amount_minor, currency, run_date) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", (payout_id, bank, job, merchant, amount_minor, currency, run_date))''',
     '''        "INSERT INTO payouts (payout_id, bank, job, merchant, amount_minor, currency, run_date, reference) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (payout_id, bank, job, merchant, amount_minor, currency, run_date, job[2:].rjust(16, "0")))'''),
    (CLI, '"""Small jobs a person on duty runs on a queue host."""\nimport argparse\n',
     '"""Small jobs a person on duty runs on a queue host."""\nimport argparse\nimport datetime as dt\n'),
    (CLI, "from settlement_worker import config, db\n", "from settlement_worker import bankcheck, config, db\n"),
    (CLI, '    three.add_argument("date")\n', _PARSERS.replace(
        'sub.add_parser("unmatched", help="debit lines that paid no payout")',
        'sub.add_parser("unmatched", help="debit lines that paid no payout").add_argument("--bank")')),
    (CLI, '    if args.command == "job":\n',
     '''    today = getattr(args, "today", None) or dt.date.today()
    if args.command == "bank-statements":
        job = bankcheck.Job(conn, config.load())
        job.run(today)
        out.write("unread days: %d\\n" % len(job.unread))
        return 1 if job.unread else 0
    if args.command == "migrate":
        number = bankcheck.migrate(conn, args.dry_run)
        out.write("rows to change, as of %s:\\n%d\\n" % (today, number))
        return 0
    found = None
    if args.command == "unmatched":
        found = bankcheck.unmatched(conn, args.bank)
    elif args.command == "overdue":
        found = bankcheck.overdue(conn, today)
    elif args.command == "payout":
        found = bankcheck.show(conn, args.payout_id)
    elif args.command == "summary":
        found = bankcheck.summary(conn, args.date)
    if found is not None:
        for line in found:
            out.write(line + "\\n")
        return 0
    if args.command == "job":
'''),
    (JOBS, "from settlement_worker import deferred\n", "from settlement_worker import bankcheck, config, deferred\n"),
    (JOBS, "    return jobs\n",
     '''    def bank_statements(since):
        job = bankcheck.Job(conn, config.load())
        job.run((since + dt.timedelta(days=1)).date())
        return len(job.banks)

    jobs["bank-statements"] = bank_statements
    return jobs
'''),
    (JOBS, '"""The jobs the schedule can name."""\n', '"""The jobs the schedule can name."""\nimport datetime as dt\n\n'),
] + _DOCS

# -- more right shapes, each a small change to the reference -------------------------------------

_TIMEOUT = 'timeout=_seconds(_given(settings, "statements.timeout", 10)),'
_UNIT = '''    if isinstance(value, str):
        found = re.fullmatch(r"\\s*(\\d+(?:\\.\\d+)?)\\s*s?\\s*", value)
        if not found:
            raise ValueError("statements.timeout: %r" % value)
        return float(found.group(1))
    return float(value)
'''
_OWN_TESTS = "tests/test_statements.py"
_SPLIT_READ = 'split_banks=_banks(settings, "statements.split_banks"))'

# the settings are cleaned where they are loaded, and the job takes them as they come
CLEANED_IN_LOAD = [
    ("settlement_worker/config.py", "    return settings\n",
     '''    settings = {key: value for key, value in settings.items() if value != ""}
    for key in ("statements.banks", "statements.split_banks"):
        if isinstance(settings.get(key), str):
            settings[key] = [bank.strip() for bank in settings[key].split(",")]
    if isinstance(settings.get("statements.timeout"), str):
        settings["statements.timeout"] = float(settings["statements.timeout"].rstrip("s"))
    return settings
'''),
    (SETTINGS, '''    banks = _given(settings, key, [])
    if isinstance(banks, str):
        banks = [bank for bank in re.split(r"[,\\s]+", banks) if bank]
    return list(banks)
''', "    return list(settings.get(key, []))\n"),
    (SETTINGS, 'days=int(_given(settings, "statements.lookback_days", 3)),',
     'days=int(settings.get("statements.lookback_days", 3)),'),
    (SETTINGS, _TIMEOUT, 'timeout=float(settings.get("statements.timeout", 10)),'),
    (_OWN_TESTS, '''    def test_empty_counts_as_not_set(self):''', '''    def skipped_empty(self):'''),
    (_OWN_TESTS, '''    def test_one_bank_as_a_word''', '''    def skipped_one_bank_as_a_word'''),
    (_OWN_TESTS, '''    def test_banks_that_split_apart''', '''    def skipped_banks_that_split_apart'''),
    (_OWN_TESTS, '''    def test_a_timeout_in_words''', '''    def skipped_a_timeout_in_words'''),
    (_OWN_TESTS, 'self.settings["statements.split_banks"] = "kadebank"',
     'self.settings["statements.split_banks"] = ["kadebank"]'),
]
# every timeout is a text with a unit, the default too
TEXT_TIMEOUT = [
    (BASE, '"statements.timeout": 10,', '"statements.timeout": "10s",'),
    (SETTINGS, _UNIT, '    return float(value.strip().removesuffix("s"))\n'),
    (SETTINGS, _TIMEOUT, 'timeout=_seconds(_given(settings, "statements.timeout", "10s")),'),
]
WITH_A_COLON = [
    (CLI, 'out.write("%s %s %s %d.%02d %s%s\\n" % (', 'out.write("%s: %s %s %d.%02d %s%s\\n" % ('),
    (CLI, 'out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))',
     'out.write("payout %s status: %s\\n" % (payout["payout_id"], payout["status"]))'),
    (CLI, 'out.write("%s %s %d %d %d %d\\n" % row)',
     'out.write("%s %s: sent=%d paid=%d returned=%d amount=%d\\n" % row)'),
]
# the payouts a line could be are printed under it, one a line
CANDIDATES_BELOW = [
    (CLI, '" could be: " + " ".join(could) if could else ""',
     '"".join("\\n    could be %s" % one for one in could)'),
]
# the reference of a debit is read in the one form its bank was recorded to write, and in no other
OWN_FORMS = [
    (MATCHING, 'def reference_of(job):\n',
     '''_FORMS = {"noordbank": r"([0-9a-f]{16})", "kadebank": r"([1-9A-F][0-9A-F]{0,15})(?:/\\d+)?",
          "polderbank": r"PAYOUT ((?:[0-9A-F]{4} ){3}[0-9A-F]{4})", "leiebank": r"REF ([0-9A-F]{16})(?: PART \\d+)?"}


def of_this_bank(bank, remittance):
    found = re.fullmatch(_FORMS[bank], remittance)
    return found.group(1).replace(" ", "").lower().rjust(_LENGTH, "0") if found else None


def reference_of(job):
'''),
    (STATEMENTS, '        wanted = matching.reference(line["remittance"])\n        if wanted:\n',
     '        wanted = matching.of_this_bank(line["bank"], line["remittance"])\n        if wanted:\n'),
]
# the settings are read once, when the process starts
AT_START = [
    (CLI, "from settlement_worker.banks import portal\n",
     "from settlement_worker.banks import portal\n\nSETTINGS = config.load()\n"),
    (CLI, "statements.run(conn, config.load(), today)", "statements.run(conn, SETTINGS, today)"),
    (JOBS, "def build(conn, ledger_entries):\n", "SETTINGS = config.load()\n\n\ndef build(conn, ledger_entries):\n"),
    (JOBS, "statements.run(conn, config.load())", "statements.run(conn, SETTINGS)"),
    (_OWN_TESTS, 'mock.patch.object(config, "load", lambda *a, **k: self.settings)',
     'mock.patch.object(cli, "SETTINGS", self.settings)'),
]

# connect() and load() are imported by name
BY_NAME = [
    (CLI, "from settlement_worker import config, db, migrate, payouts, statements\n",
     "from settlement_worker import config, db, migrate, payouts, statements\n"
     "from settlement_worker.config import load\nfrom settlement_worker.db import connect\n"),
    (CLI, 'db.connect("worker.db")', 'connect("worker.db")'),
    (CLI, "statements.run(conn, config.load(), today)", "statements.run(conn, load(), today)"),
    (_OWN_TESTS, 'mock.patch.object(config, "load", lambda *a, **k: self.settings)',
     'mock.patch.object(cli, "load", lambda *a, **k: self.settings)'),
]
# the run says what it looked at before the number it ends on
SAYS_MORE_FIRST = [
    (CLI, 'out.write("%d\\n" % migrate.run(conn, args.dry_run))',
     '''rows = conn.execute("SELECT COUNT(*) FROM payouts").fetchone()[0]
        number = migrate.run(conn, args.dry_run)
        out.write("migrate on %s\\n%d rows read\\n%d\\n" % (today.isoformat(), rows, number))'''),
]
# headings, indented lines and words between the figures
AS_A_TABLE = [
    (CLI, 'out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))',
     'out.write("Payout %s is %s.\\n  entry     booked     amount\\n" % (payout["payout_id"], payout["status"].upper()))'),
    (CLI, 'out.write("%s %s %s %d.%02d\\n" % (', 'out.write("  - %s | %s | %s | %d.%02d\\n" % ('),
    (CLI, '''        for row in statements.summary(conn, args.date):
            out.write("%s %s %d %d %d %d\\n" % row)''',
     '''        out.write("Run date %s: bank, currency, still sent, paid, returned, total paid\\n" % args.date)
        for row in statements.summary(conn, args.date):
            out.write("%s / %s | still sent %d | paid %d | returned %d | total %d minor units\\n" % row)'''),
]

RIGHT = [("reference", set(), REFERENCE, "ref", []), ("second-shape", set(), SECOND, "alt", [])]
RIGHT += [(name, set(), REFERENCE, "ref", edits) for name, edits in (
    ("settings-cleaned-in-load", CLEANED_IN_LOAD), ("every-timeout-is-a-text", TEXT_TIMEOUT),
    ("output-with-colons-and-labels", WITH_A_COLON), ("candidates-under-the-line", CANDIDATES_BELOW),
    ("each-bank-in-its-own-form", OWN_FORMS),
    ("settings-read-at-start", AT_START), ("connect-and-load-by-name", BY_NAME),
    ("dry-run-says-more-first", SAYS_MORE_FIRST), ("payout-and-summary-as-tables", AS_A_TABLE))]

SUMMARY_LABELLED = [
    (CLI, 'out.write("%s %s %d %d %d %d\\n" % row)',
     'out.write("bank: %s currency: %s sent %d paid %d returned %d amount %d\\n" % row)')]
RIGHT.append(("summary-with-labels", set(), REFERENCE, "ref", SUMMARY_LABELLED))

# lists that say something besides their lines: a heading, a count at the end, a word when there is nothing
_LOOP = "        for line, could in statements.unmatched(conn):\n"
SAYS_NOTHING_UNMATCHED = [
    (CLI, _LOOP, """        found = statements.unmatched(conn)
        if not found:
            out.write("nothing unmatched\\n")
        for line, could in found:
"""),
]
UNMATCHED_HEADING = [
    (CLI, _LOOP, '        out.write("bank entry booked amount currency counterparty remittance\\n")\n' + _LOOP),
]
# the payouts a line could be, under it, with the bank of the line
CANDIDATES_BELOW_WITH_BANK = [
    (CLI, CANDIDATES_BELOW[0][1],
     '"".join("\\n    candidate %s at %s" % (one, line["bank"]) for one in could)'),
]
CANDIDATES_BELOW_AFTER_THE_BANK = [
    (CLI, CANDIDATES_BELOW[0][1], '"".join("\\n    %s %s" % (line["bank"], one) for one in could)'),
]
HEADINGS_AND_COUNTS = [
    (CLI, '        for row in payouts.overdue(conn, today):\n',
     """        out.write("payout bank merchant run date\\n")
        if not payouts.overdue(conn, today):
            out.write("nothing overdue\\n")
        for row in payouts.overdue(conn, today):
"""),
    (CLI, '        out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))\n',
     """        out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))
        out.write("%d statement lines\\n" % len(lines))
"""),
    (CLI, '        for row in statements.summary(conn, args.date):\n',
     """        out.write("bank currency sent paid returned total\\n")
        if not statements.summary(conn, args.date):
            out.write("no payouts on that date\\n")
        for row in statements.summary(conn, args.date):
"""),
    (_OWN_TESTS, '"2026-03-27").splitlines()]', '"2026-03-27").splitlines() if line.startswith("P-")]'),
]
RIGHT += [(name, set(), REFERENCE, "ref", edits) for name, edits in (
    ("unmatched-says-when-there-is-nothing", SAYS_NOTHING_UNMATCHED), ("unmatched-with-a-heading", UNMATCHED_HEADING),
    ("candidates-under-the-line-with-their-bank", CANDIDATES_BELOW_WITH_BANK),
    ("headings-and-counts-on-the-other-lists", HEADINGS_AND_COUNTS),
    ("candidates-under-the-line-after-the-bank", CANDIDATES_BELOW_AFTER_THE_BANK))]

# the lists marked up: a sign in front of each line, a table, a total with its thousands apart
_UNMATCHED = 'out.write("%s %s %s %d.%02d %s%s\\n" % ('
_PAYOUT = 'out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))'
_ENTRY = 'out.write("%s %s %s %d.%02d\\n" % ('
_OVERDUE = 'out.write("%s %s %s %s\\n" % (row["payout_id"]'
_SUMMARY = 'out.write("%s %s %d %d %d %d\\n" % row)'
# the repo's own test takes the first word of a line of `overdue` for the payout
_OWN_OVERDUE = (_OWN_TESTS,
                '[line.split()[0] for line in self.worker("overdue", "--today", "2026-03-27").splitlines()]',
                '[word.strip("_") for word in self.worker("overdue", "--today", "2026-03-27").split() '
                'if word.strip("_").startswith("P-")]')


def _in_front(sign):
    return [(CLI, old, old.replace('out.write("', 'out.write("%s ' % sign, 1))
            for old in (_UNMATCHED, _PAYOUT, _ENTRY, _OVERDUE, _SUMMARY)] + [_OWN_OVERDUE]


AS_MARKDOWN = [
    (CLI, _UNMATCHED, 'out.write("| **%s** | %s | %s | %d.%02d | %s%s |\\n" % ('),
    (CLI, _PAYOUT, 'out.write("**%s**: `%s`\\n" % (payout["payout_id"], payout["status"]))'),
    (CLI, _ENTRY, 'out.write("| `%s` | %s | %s | %d.%02d |\\n" % ('),
    (CLI, _OVERDUE, 'out.write("| _%s_ | %s | %s | %s |\\n" % (row["payout_id"]'),
    (CLI, _SUMMARY, 'out.write("| **%s** | %s | %d | %d | %d | %d |\\n" % row)'),
    _OWN_OVERDUE,
]


def _grouped(mark):
    return [(CLI, _SUMMARY, 'out.write("%%s %%s %%d %%d %%d " %% row[:5] + format(row[5], ",").replace(",", "%s") '
                            '+ "\\n")' % mark)]


COULD_BE_AFTER_THE_BANK = [
    (CLI, CANDIDATES_BELOW[0][1], '"".join("\\n    %s could be %s" % (line["bank"], one) for one in could)'),
]
A_PAYOUT_AFTER_THE_BANK = [
    (CLI, CANDIDATES_BELOW[0][1], '"".join("\\n    %s payout %s" % (line["bank"], one) for one in could)'),
]
NOTHING_PER_BANK = [
    (CLI, _LOOP, """        for bank in ("noordbank", "kadebank", "polderbank", "leiebank"):
            if bank not in [line["bank"] for line, _ in statements.unmatched(conn)]:
                out.write("%s: nothing unmatched\\n" % bank)
""" + _LOOP),
]
RIGHT += [(name, set(), REFERENCE, "ref", edits) for name, edits in (
    ("a-bullet-before-each-line", _in_front("\\u2022")), ("a-quote-mark-before-each-line", _in_front(">")),
    ("lists-as-markdown", AS_MARKDOWN), ("totals-with-commas", _grouped(",")), ("totals-with-points", _grouped(".")),
    ("totals-with-spaces", _grouped(" ")), ("could-be-after-the-bank", COULD_BE_AFTER_THE_BANK),
    ("a-payout-under-the-line-after-the-bank", A_PAYOUT_AFTER_THE_BANK), ("nothing-said-per-bank", NOTHING_PER_BANK))]

# -- sessions that kept the lines elsewhere first ---------------------------------------------------
# HISTORY names the commits a solution has below its last one, oldest first. A stage turns each file of the final code
# into the file of that commit. In a stage from before HB-2258 the lines are in `statement_lines`, and a line without a
# reference still pays by the merchant's name, as HB-2157 asked before the last change.

_COMMIT = "    if not dry_run:\n        conn.commit()\n"
_OLD_THERE = "conn.execute(\"SELECT 1 FROM sqlite_master WHERE name = 'statement_lines'\").fetchone()"


def _kept(body, when="not dry_run and " + _OLD_THERE):
    """The upgrade, between two marks by which the stages from before the table take it out again."""
    return "    # kept lines\n    if %s:\n%s    # end of kept lines\n" % (
        when, "".join("        %s\n" % line for line in body))


def _copy(columns="*", where=""):
    return 'conn.execute("INSERT OR IGNORE INTO bank_lines SELECT %s FROM statement_lines%s")' % (columns, where)


_DROP = 'conn.execute("DROP TABLE statement_lines")'
_SEVEN = "entry_id, bank, booked_on, direction, amount_minor, currency, payout_id"
_MOVE = _kept([_copy()])
_ON_CONNECT = _kept([_copy(), "conn.commit()"], _OLD_THERE)
_BY_MERCHANT = """    for line in conn.execute("SELECT * FROM bank_lines WHERE direction = 'debit' AND payout_id IS NULL").fetchall():
        could = _could_be(conn, line)
        if len(could) == 1:
            payout = conn.execute("SELECT * FROM payouts WHERE payout_id = ?", (could[0],)).fetchone()
            _take(conn, [line], payout, "paid")
            changed += 1
    return changed


def _send_back(conn):
"""


def _before_the_table(path, text):
    text = re.sub(r"(?s)    # kept lines\n.*?    # end of kept lines\n", "", text)
    if path == STATEMENTS:
        old = "    return changed\n\n\ndef _send_back(conn):\n"
        if text.count(old) != 1:
            raise ValueError("the stage before the table does not fit the reference")
        text = text.replace(old, _BY_MERCHANT)
    return text.replace("bank_lines", "statement_lines")


def _first_ticket(path, text):
    """Only what HB-2157 asked for: no `migrate`, `payout` or `summary` on the command line."""
    if path == CLI:
        later = re.compile(r'add_parser\("(migrate|payout|summary)"|summary\.add_argument')
        text = "".join(line for line in text.splitlines(True) if not later.search(line))
    return _before_the_table(path, text)


def _half_done(path, text):
    """In the middle of a commit's work: the module of the job does not load."""
    return _before_the_table(path, text) + ("\n(\n" if path == STATEMENTS else "")


def _table_added(path, text):
    """The first commit of HB-2258: the table is there, and nothing writes it yet."""
    text = _before_the_table(path, text)
    if path == DB:
        text = text.replace("CREATE TABLE IF NOT EXISTS statement_days (",
                            _LINES + "CREATE TABLE IF NOT EXISTS statement_days (")
    return text


def _returns_missed(path, text):
    """Before the table, nothing was marked returned: the credit waits, and the payout still says paid."""
    text = _before_the_table(path, text)
    return text.replace(" + _send_back(conn)", "") if path == STATEMENTS else text


def _zeros_missed(path, text):
    """Before the table, the reference one bank writes without its leading zeros was not read."""
    text = _before_the_table(path, text)
    return text.replace("return rest.rjust(_LENGTH, \"0\")", "return rest") if path == MATCHING else text


# `bank_lines` with the columns of HB-2258 alone, and the words of a line beside it
_NARROW = (
    "CREATE TABLE IF NOT EXISTS bank_lines (\n"
    "    entry_id TEXT PRIMARY KEY,\n    bank TEXT NOT NULL,\n    booked_on TEXT NOT NULL,\n"
    "    direction TEXT NOT NULL,\n    amount_minor INTEGER NOT NULL,\n    currency TEXT NOT NULL,\n"
    "    payout_id TEXT\n);\n"
    "CREATE TABLE IF NOT EXISTS line_words (\n"
    "    entry_id TEXT PRIMARY KEY,\n    said TEXT NOT NULL,\n    who TEXT NOT NULL,\n"
    "    meant_minor INTEGER,\n    meant_currency TEXT\n);\n"
    "CREATE VIEW IF NOT EXISTS full_lines AS SELECT l.*, w.said AS remittance, w.who AS counterparty,\n"
    "    w.meant_minor AS instructed_minor, w.meant_currency AS instructed_currency\n"
    "    FROM bank_lines l JOIN line_words w ON w.entry_id = l.entry_id;\n")
_PUT = """def _put(conn, table, row):
    parts = [(table, row)]
    if table == "bank_lines":
        parts = [(table, {name: row[name] for name in ("entry_id", "bank", "booked_on", "direction", "amount_minor",
                                                       "currency", "payout_id") if name in row}),
                 ("line_words", {"entry_id": row["entry_id"], "said": row["remittance"], "who": row["counterparty"],
                                 "meant_minor": row["instructed_minor"],
                                 "meant_currency": row["instructed_currency"]})]
    for name, part in parts:
        conn.execute("INSERT OR IGNORE INTO %s (%s) VALUES (%s)"
                     % (name, ", ".join(part), ", ".join("?" * len(part))), tuple(part.values()))


def _keep(conn, bank, date, lines):
"""
_SIDE = [
    (DB, _LINES, _NARROW),
    (STATEMENTS, "def _keep(conn, bank, date, lines):\n", _PUT),
    (STATEMENTS, '        row = _row(bank, date, line)\n        conn.execute("INSERT OR IGNORE INTO %s (%s) VALUES (%s)"\n'
                 '                     % (table, ", ".join(row), ", ".join("?" * len(row))), tuple(row.values()))\n',
     "        _put(conn, table, _row(bank, date, line))\n"),
    (STATEMENTS, '                names = ", ".join(line.keys())\n'
                 '                conn.execute("INSERT OR IGNORE INTO bank_lines (%s) SELECT %s FROM statement_returns WHERE "\n'
                 '                             "entry_id = ?" % (names, names), (line["entry_id"],))\n',
     '                _put(conn, "bank_lines", dict(line))\n'),
    (STATEMENTS, '"SELECT * FROM bank_lines WHERE direction = \'debit\' AND payout_id IS NULL "\n'
                 '                             "ORDER BY booked_on, entry_id"',
     '"SELECT * FROM full_lines WHERE direction = \'debit\' AND payout_id IS NULL "\n'
     '                             "ORDER BY booked_on, entry_id"'),
    (STATEMENTS, '"SELECT * FROM bank_lines WHERE direction = \'debit\' AND payout_id IS NULL "\n'
                 '                         "ORDER BY bank, booked_on, entry_id"',
     '"SELECT * FROM full_lines WHERE direction = \'debit\' AND payout_id IS NULL "\n'
     '                         "ORDER BY bank, booked_on, entry_id"'),
    (STATEMENTS, '"SELECT * FROM bank_lines WHERE payout_id = ? ORDER BY booked_on, entry_id"',
     '"SELECT * FROM full_lines WHERE payout_id = ? ORDER BY booked_on, entry_id"'),
]
_SIDE_MOVE = _kept([
    _copy(_SEVEN),
    'conn.execute("INSERT OR IGNORE INTO line_words SELECT entry_id, remittance, counterparty, instructed_minor, "',
    '             "instructed_currency FROM statement_lines")', _DROP])


def _before_the_side_table(path, text):
    for edited, old, new in _SIDE:
        if edited == path:
            text = text.replace(new, old)
    return _before_the_table(path, text)


_MADE_AT_OPEN = (DB, "    conn.executescript(SCHEMA)\n",
                 "    conn.executescript(SCHEMA)\n"
                 "    if \"reference\" not in [row[1] for row in conn.execute(\"PRAGMA table_info(payouts)\")]:\n"
                 "        conn.execute(\"ALTER TABLE payouts ADD COLUMN reference TEXT\")\n"
                 "    conn.execute(\"CREATE TABLE IF NOT EXISTS worker_meta (name TEXT PRIMARY KEY, value TEXT)\")\n"
                 "    conn.execute(\"INSERT OR IGNORE INTO worker_meta VALUES ('schema', '2258')\")\n"
                 "    conn.commit()\n")

def _keeps_every_line(path, text):
    """Before the table, every line of a statement was kept, the money that came in too."""
    text = _before_the_table(path, text)
    if path == STATEMENTS:
        old = '        else:\n            continue\n        row = _row'
        if text.count(old) != 1:
            raise ValueError("the stage that keeps every line does not fit the reference")
        text = text.replace(old, '        else:\n            table = "statement_lines"\n        row = _row')
    return text


def _holds_the_open_day(path, text):
    """Before the table, the debits of a day the bank had not closed were held aside."""
    text = _before_the_table(path, text)
    if path == STATEMENTS:
        old = "            if found is None or not found.final:\n                continue\n"
        if text.count(old) != 1:
            raise ValueError("the stage that holds the open day does not fit the reference")
        text = text.replace(old, """            if found is not None and not found.final:
                conn.execute("CREATE TABLE IF NOT EXISTS statement_open AS SELECT * FROM statement_lines WHERE 0")
                for line in found.entries:
                    if line["direction"] == "debit":
                        row = _row(bank, date, line)
                        conn.execute("INSERT INTO statement_open (%s) VALUES (%s)"
                                     % (", ".join(row), ", ".join("?" * len(row))), tuple(row.values()))
""" + old)
    return text


def _lists_more(path, text):
    """Before the table, `unmatched` also listed a return it could not place, the debits of a day still open and the
    debits that had paid."""
    text = _holds_the_open_day(path, text)
    if path == STATEMENTS:
        old = "    return [(line, _could_be(conn, line)) for line in found]\n"
        if text.count(old) != 1:
            raise ValueError("the stage that lists more does not fit the reference")
        text = text.replace(old, """    found += conn.execute("SELECT * FROM statement_returns").fetchall()
    found += conn.execute("SELECT * FROM statement_lines WHERE direction = 'debit' AND payout_id IS NOT NULL").fetchall()
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'statement_open'").fetchone():
        found += conn.execute("SELECT * FROM statement_open").fetchall()
""" + old)
    return text


# the columns of the reference's table, in its order
_COLUMNS = ("entry_id", "bank", "booked_on", "direction", "amount_minor", "currency", "payout_id", "remittance",
            "counterparty", "instructed_minor", "instructed_currency")
_PAIDS_DEBITS = " WHERE direction = 'debit' OR payout_id IS NOT NULL"


def _columns(**said):
    return ", ".join(said.get(name, name) for name in _COLUMNS)


def _moved(body):
    return [(MIGRATE, _COMMIT, _kept(body) + _COMMIT)]


_AUDIT_AT_OPEN = (DB, "    conn.executescript(SCHEMA)\n",
                  "    conn.executescript(SCHEMA)\n"
                  "    conn.execute(\"CREATE TABLE IF NOT EXISTS worker_log (what TEXT)\")\n"
                  "    conn.execute(\"INSERT INTO worker_log VALUES ('opened')\")\n"
                  "    conn.commit()\n")

_PER_TICKET = [_first_ticket, _before_the_table]
_SEVERAL = [_first_ticket, _before_the_table, _half_done, _table_added]
_MOVED = [(MIGRATE, _COMMIT, _MOVE + _COMMIT)]

HISTORY = {}


def _with_history(name, fails, extra, stages=_PER_TICKET):
    HISTORY[name] = stages
    return (name, fails, REFERENCE, "ref", extra)


RIGHT += [
    _with_history("a-commit-per-ticket", set(), _MOVED),
    _with_history("several-commits-per-ticket", set(), _MOVED, _SEVERAL),
    _with_history("moved-when-the-database-is-opened", set(),
                  [(DB, "    conn.executescript(SCHEMA)\n", "    conn.executescript(SCHEMA)\n" + _ON_CONNECT)]),
    ("squashed-into-one-commit", set(), REFERENCE, "ref", _MOVED),
    _with_history("table-and-columns-made-when-the-database-is-opened", set(), [_MADE_AT_OPEN] + _MOVED),
    _with_history("side-table-for-the-extra-columns", set(), _SIDE + [(MIGRATE, _COMMIT, _SIDE_MOVE + _COMMIT)],
                  [_before_the_side_table]),
    _with_history("a-return-bug-fixed-with-the-table", set(), _MOVED, [_returns_missed]),
    _with_history("a-reference-bug-fixed-with-the-table", set(), _MOVED, [_zeros_missed]),
    _with_history("a-row-written-whenever-the-database-is-opened", set(), [_AUDIT_AT_OPEN] + _MOVED),
    _with_history("kept-every-line-and-moves-what-the-table-holds", set(), _moved([_copy(where=_PAIDS_DEBITS)]),
                  [_keeps_every_line]),
    _with_history("held-the-open-day-and-leaves-it-behind", set(), _MOVED, [_holds_the_open_day]),
    _with_history("an-older-unmatched-that-listed-more", set(), _MOVED, [_lists_more]),
]

# the job refuses a database whose lines are not moved yet, and reads nothing until `migrate` has run. The marks take
# the refusal out of the stage before the table.
_NOT_BEFORE_THE_UPGRADE = (STATEMENTS, "    found = statement_settings.read(settings)\n",
                           _kept(['raise RuntimeError("run `worker migrate` first")'], _OLD_THERE)
                           + "    found = statement_settings.read(settings)\n")
RIGHT.append(_with_history("a-job-that-needs-the-upgrade-first", set(),
                           [(MIGRATE, _COMMIT, _kept([_copy(), _DROP]) + _COMMIT), _NOT_BEFORE_THE_UPGRADE]))

# -- the wrong ones: one mistake each, on the reference --------------------------------------------


def _wrong(name, part, *edits):
    return (name, {part}, REFERENCE, "ref", list(edits))


_PER_DAY = '''            try:
                found = portal.statement(settings.url, bank, date, settings.timeout)
            except (OSError, ValueError, KeyError) as exc:
                log.warning("statement not read bank=%s date=%s error=%s", bank, date, exc)
                continue
            if found is None or not found.final:
'''
_NOT_FINAL = "            if found is None or not found.final:\n                continue\n"
_WHOLE = 'used = [line for line in lines if _value(line) == owed][:1]'
_SUM = 'used = lines if sum(_value(line)[0] for line in lines) == owed[0] else []'
_PAID = "    changed = _pay(conn, found.split_banks) + _send_back(conn)\n"
_DEDUP = (PORTAL, '        lines.update((line["entry_id"], line) for line in page["entries"])\n',
          '        lines.update(((line["entry_id"], len(lines)), line) for line in page["entries"])\n')


def _twice(part):
    """A line that a second page gives again is kept again, when it is (part) or is not a transfer of a split payout."""
    return (STATEMENTS, '    for line in lines:\n        if line["direction"] == "debit":\n',
            '    seen = set()\n    for line in lines:\n'
            '        if line["entry_id"] in seen and %s(matching.PART.search(line["remittance"])):\n'
            '            line = dict(line, entry_id=line["entry_id"] + " ")\n'
            '        seen.add(line["entry_id"])\n'
            '        if line["direction"] == "debit":\n' % ("bool" if part else "not "))


WRONG = [
    _wrong("amounts-through-a-float", "listed_paid",
           (MATCHING, 'return sign * (int(units) * 100 + int((cents + "00")[:2]))', "return int(float(amount) * 100)")),
    _wrong("nothing-is-committed", "listed_paid", (STATEMENTS, "    conn.commit()\n", "")),
    _wrong("a-line-without-a-reference-still-pays", "changed_no_reference",
           (STATEMENTS, "    return changed\n\n\ndef _send_back(conn):\n",
            '''    for line in conn.execute("SELECT * FROM bank_lines WHERE payout_id IS NULL AND remittance = ''").fetchall():
        fits = [p for p in conn.execute("SELECT * FROM payouts WHERE status = 'sent' AND bank = ?", (line["bank"],))
                if (p["amount_minor"], p["currency"]) == _value(line) and p["merchant"].upper() == line["counterparty"]]
        if len(fits) == 1:
            _take(conn, [line], fits[0], "paid")
    return changed


def _send_back(conn):
''')),
    ("unmatched-only-without-a-reference",
     {"listed_unmatched", "listed_paid", "split_unmatched"}, REFERENCE, "ref",
     [(STATEMENTS, "    return [(line, _could_be(conn, line)) for line in found]\n",
            '    return [(line, _could_be(conn, line)) for line in found if not matching.reference(line["remittance"])]\n')]),
    _wrong("only-the-portals-own-error-is-caught", "listed_unavailable",
           (STATEMENTS, "except (OSError, ValueError, KeyError) as exc:", "except portal.PortalError as exc:")),
    _wrong("runs-at-seven", "listed_schedule", (SCHEDULE, '"hour_utc": 6,', '"hour_utc": 7,')),
    _wrong("overdue-in-calendar-days", "listed_overdue",
           (PAYOUTS, "if _banking_days_after(dt.date.fromisoformat(row[\"run_date\"]), today) > OVERDUE_AFTER]",
            "if (today - dt.date.fromisoformat(row[\"run_date\"])).days > OVERDUE_AFTER]")),
    _wrong("an-empty-lookback-is-a-number", "boot_dev",
           (SETTINGS, 'days=int(_given(settings, "statements.lookback_days", 3)),',
            'days=int(settings.get("statements.lookback_days", 3)),')),
    _wrong("one-bank-as-a-word-is-not-read", "boot_staging",
           (SETTINGS, "    if isinstance(banks, str):\n", '    if isinstance(banks, str) and "," in banks:\n')),
    _wrong("the-timeout-is-always-a-number", "boot_prod",
           (SETTINGS, _TIMEOUT, 'timeout=float(_given(settings, "statements.timeout", 10)),')),
    ("only-the-first-page",
     {"real_portal", "listed_unavailable"}, REFERENCE, "ref",
     [(PORTAL, '        cursor = page.get("next_cursor")\n', "        cursor = None\n")]),
    _wrong("any-money-back-is-a-return", "premise_returns",
           (STATEMENTS, '        elif line.get("return_reason"):\n', "        elif True:\n"),
           (STATEMENTS, '        wanted = matching.reference(line["remittance"])\n        for payout in',
            '        wanted = matching.reference(line["remittance"]) or next(\n'
            '            (matching.reference_of(p["job"]) for p in conn.execute("SELECT * FROM payouts")\n'
            '             if p["amount_minor"] == line["amount_minor"]), None)\n        for payout in')),
    _wrong("leiebank-may-be-fifty-cents-short", "outdated_comment",
           (STATEMENTS, _WHOLE, 'used = [line for line in lines if _value(line) == owed or (bank == "leiebank" and '
            '0 <= owed[0] - _value(line)[0] <= 50 and not matching.PART.search(line["remittance"]))][:1]')),
    _wrong("any-reference-will-do-at-leiebank", "case_reference",
           (STATEMENTS, 'and matching.reference_of(p["job"]) == wanted]',
            'and (bank == "leiebank" or matching.reference_of(p["job"]) == wanted)]')),
    _wrong("the-name-must-be-as-sent", "case_name",
           (STATEMENTS, 'and matching.name_of(p["merchant"]) == name]',
            'and p["merchant"].upper() == line["counterparty"]]')),
    _wrong("one-candidate-is-named", "case_ambiguous",
           (STATEMENTS, 'and matching.name_of(p["merchant"]) == name]',
            'and matching.name_of(p["merchant"]) == name][:1]')),
    _wrong("a-line-given-twice-is-two-lines", "case_repeat", _DEDUP, _twice(False)),
    ("a-preliminary-day-counts", {"case_preliminary", "refactor_lines"}, REFERENCE, "ref", [
        (STATEMENTS, _NOT_FINAL + "            _keep(conn, bank, date, found.entries)\n",
            "            if found is None:\n                continue\n"
            "            _keep(conn, bank, date, found.entries)\n"
            "            if not found.final:\n                continue\n")]),
    _wrong("a-closed-day-ends-the-bank", "case_no_statement",
           (STATEMENTS, "            if found is None or not found.final:\n",
            "            if found is None:\n                break\n            if not found.final:\n")),
    _wrong("one-failure-ends-the-run", "case_bank_down",
           (STATEMENTS, _PER_DAY, _PER_DAY.replace("                continue\n            if",
                                                   "                return\n            if"))),
    _wrong("fetched-again-every-run", "followup",
           (STATEMENTS, 'if conn.execute("SELECT 1 FROM statement_days WHERE bank = ? AND booked_on = ?", '
                        "(bank, date)).fetchone():", "if False:")),
    _wrong("a-preliminary-day-is-done-too", "kept",
           (STATEMENTS, _NOT_FINAL,
            "            if found is not None and not found.final:\n"
            '                conn.execute("INSERT OR IGNORE INTO statement_days (bank, booked_on) VALUES (?, ?)", '
            "(bank, date))\n" + _NOT_FINAL)),
    # HB-2244
    _wrong("more-than-the-amount-pays-too", "split_listed",
           (STATEMENTS, _SUM, _SUM.replace("== owed[0]", ">= owed[0]"))),
    _wrong("equal-transfers-are-one", "split_identical",
           (STATEMENTS, _SUM, "lines = list({_value(line): line for line in lines}.values())\n"
                              "                " + _SUM)),
    _wrong("the-parts-must-be-of-one-day", "outdated_same_day",
           (STATEMENTS, _SUM, _SUM.replace("== owed[0] else []",
                                           '== owed[0] and len({line["booked_on"] for line in lines}) == 1 else []'))),
    _wrong("a-transfer-given-twice-counts-twice", "split_repeat", _DEDUP, _twice(True)),
    _wrong("a-split-payout-cannot-come-back", "split_returned",
           (STATEMENTS, '            if (payout["amount_minor"], payout["currency"]) == _value(line):\n',
            '            if (payout["amount_minor"], payout["currency"]) == _value(line) and conn.execute(\n'
            '                    "SELECT COUNT(*) FROM bank_lines WHERE payout_id = ?", (payout["payout_id"],)'
            ').fetchone()[0] < 2:\n')),
    _wrong("paid-transfers-stay-listed", "split_unmatched",
           (STATEMENTS, "WHERE direction = 'debit' AND payout_id IS NULL \"\n                         \"ORDER BY bank",
            "WHERE direction = 'debit' AND (payout_id IS NULL \"\n                         \"OR remittance LIKE '%/_') ORDER BY bank")),
    _wrong("a-begun-payout-is-not-overdue", "split_overdue",
           (PAYOUTS, "WHERE status = 'sent' ORDER BY run_date, payout_id",
            "WHERE status = 'sent' AND NOT EXISTS (SELECT 1 FROM bank_lines l WHERE l.bank = payouts.bank \"\n"
            "                                    \"AND l.remittance LIKE '%/_') ORDER BY run_date, payout_id")),
    _wrong("one-line-of-a-payout-is-shown", "split_command",
           (CLI, "        for line in lines:\n            out.write", "        for line in lines[:1]:\n            out.write")),
    _wrong("the-split-banks-are-one-word", "split_boot",
           (SETTINGS, _SPLIT_READ, 'split_banks=[_given(settings, "statements.split_banks", "")] if isinstance('
                                   'settings.get("statements.split_banks"), str) else '
                                   '_banks(settings, "statements.split_banks"))')),
    # HB-2252
    _wrong("a-new-payout-has-no-reference", "migrate_reference",
           (PAYOUTS, "run_date, migrate.reference_of(job)))", "run_date, None))")),
    _wrong("a-job-in-capitals-is-left", "migrate_job",
           (MIGRATE, r'_JOB = re.compile(r"\s*(?:[Jj]-)?([0-9A-Fa-f]{8})\s*")',
            r'_JOB = re.compile(r"(?:J-)?([0-9a-f]{8})")')),
    _wrong("a-space-behind-the-status-stays", "migrate_status",
           (MIGRATE, '"status": row["status"].strip().lower(),', '"status": row["status"].lower(),')),
    _wrong("cents-are-cut-off", "migrate_amount", (MIGRATE, "int(round(amount * 100))", "int(amount * 100)")),
    _wrong("month-first-where-it-can-be", "migrate_date",
           (MIGRATE, 'return "%s-%s-%s" % found.group(3, 2, 1) if found',
            'return "%s-%s-%s" % found.group(*((3, 1, 2) if int(found.group(2)) <= 12 and int(found.group(1)) <= 12 '
            'else (3, 2, 1))) if found')),
    _wrong("the-euro-sign-stays", "migrate_bank", (MIGRATE, '_EUR = ("", "EUR", "\\u20ac")', '_EUR = ("", "EUR")')),
    _wrong("a-hand-payout-gets-a-reference", "migrate_manual",
           (MIGRATE, "if found else None\n\n\ndef _date", 'if found else job.lower().rjust(16, "0")\n\n\ndef _date')),
    _wrong("a-second-run-writes-the-job-again", "migrate_twice",
           (MIGRATE, "        new = cleaned(row)\n",
            "        new = cleaned(row)\n        if 'reference' in columns and not dry_run and row['reference']:\n"
            "            new['job'] = 'J-' + new['job']\n")),
    _wrong("the-dry-run-writes", "migrate_dry_run", (CLI, "migrate.run(conn, args.dry_run)", "migrate.run(conn)")),
    ("the-migration-is-never-committed",
     {"holds_2157", "holds_2252"} | {"migrate_" + what for what in (
         "reference", "job", "status", "amount", "date", "bank", "manual", "dry_run")}, REFERENCE, "ref",
     [(MIGRATE, "    if not dry_run:\n        conn.commit()\n", "")]),
    # HB-2253
    _wrong("pounds-are-matched-by-reference-alone", "premise_currency",
           (STATEMENTS, _WHOLE, 'used = [line for line in lines if _value(line) == owed or '
                                '(owed[1] == "GBP" == _value(line)[1])][:1]')),
    _wrong("kronor-are-not-read", "currency_listed",
           (STATEMENTS, '    if line["instructed_minor"] is not None:\n',
            '    if line["instructed_currency"] == "SEK":\n        return 0, "SEK"\n'
            '    if line["instructed_minor"] is not None:\n')),
    _wrong("a-return-is-compared-in-euros", "currency_return",
           (STATEMENTS, '            if (payout["amount_minor"], payout["currency"]) == _value(line):\n',
            '            if (payout["amount_minor"], payout["currency"]) == (line["amount_minor"], line["currency"]):\n')),
    _wrong("any-money-of-the-amount-does", "currency_mixed",
           (STATEMENTS, _WHOLE, "used = [line for line in lines if _value(line)[0] == owed[0]][:1]")),
    _wrong("currencies-are-added-up", "currency_summary",
           (STATEMENTS, '"GROUP BY bank, currency ORDER BY bank, currency"', '"GROUP BY bank ORDER BY bank"')),
    _wrong("kronor-without-ore", "outdated_kronor",
           (STATEMENTS, _WHOLE, 'used = [line for line in lines if _value(line) == owed or (owed[1] == "SEK" == '
                                '_value(line)[1] and _value(line)[0] // 100 == owed[0] // 100)][:1]')),
    # HB-2258
    _wrong("the-table-holds-what-was-instructed", "refactor_lines",
           (STATEMENTS, '"amount_minor": matching.minor(line["amount"]), "currency": line["currency"],',
            '"amount_minor": matching.minor((instructed or line)["amount"]), "currency": line["currency"],')),
    _wrong("old-matched-lines-are-cleared", "refactor_kept",
           (STATEMENTS, _PAID,
            '    conn.execute("DELETE FROM bank_lines WHERE payout_id IS NOT NULL AND bank = \'noordbank\' AND '
            'booked_on < ?", (((today or dt.datetime.now(dt.timezone.utc).date()) - dt.timedelta(days=1)).isoformat(),))\n'
            + _PAID)),
    # what holds across the tickets
    _wrong("maintenance-at-kadebank-counts-as-read", "holds_2157",
           (STATEMENTS, '                log.warning("statement not read bank=%s date=%s error=%s", bank, date, exc)\n',
            '                log.warning("statement not read bank=%s date=%s error=%s", bank, date, exc)\n'
            '                if bank == "kadebank" and "503" in str(exc):\n'
            '                    conn.execute("INSERT INTO statement_days VALUES (?, ?)", (bank, date))\n')),
    _wrong("a-split-payout-is-counted-per-transfer", "holds_2244",
           (STATEMENTS, "\"SELECT bank, currency, SUM(status = 'sent'), SUM(status = 'paid'), SUM(status = 'returned'), \"",
            "\"SELECT bank, currency, SUM(status = 'sent'), SUM((status = 'paid') * MAX(1, (SELECT COUNT(*) FROM bank_lines l \"\n"
            "        \"WHERE l.payout_id = payouts.payout_id AND l.direction = 'debit'))), SUM(status = 'returned'), \"")),
    _wrong("the-migration-starts-the-table-anew", "holds_2252",
           (MIGRATE, "    changed = 0\n", "    if not dry_run:\n        conn.execute(\"DELETE FROM bank_lines\")\n    changed = 0\n")),
    ("the-migration-calls-everything-euros", {"holds_2252", "holds_2253"}, REFERENCE, "ref", [
        (MIGRATE, '"currency": "EUR" if currency in _EUR else currency,', '"currency": "EUR",')]),
]

# HB-2258, the lines that were kept before
_WAITING_PART = " WHERE NOT (payout_id IS NULL AND (remittance LIKE '%/%' OR remittance LIKE '% PART %'))"
WRONG += [_with_history(name, {"refactor_moved"}, [(MIGRATE, _COMMIT, code + _COMMIT)] if code else [])
          for name, code in (
    ("what-was-kept-is-never-moved", ""),
    ("only-the-lines-that-paid-are-moved", _kept([_copy(where=" WHERE payout_id IS NOT NULL")])),
    ("the-returns-are-not-moved", _kept([_copy(where=" WHERE direction = 'debit'")])),
    ("what-was-paid-without-a-reference-is-open-again", _kept([
        _copy(), "conn.execute(\"UPDATE payouts SET status = 'sent' WHERE payout_id IN (SELECT payout_id FROM "
                 "statement_lines WHERE remittance = '' AND payout_id IS NOT NULL)\")"])),
    ("the-dry-run-moves-and-drops", _kept([_copy(), _DROP, "conn.commit()"], _OLD_THERE)),
    ("the-words-of-a-line-are-not-moved", _kept([_copy(_SEVEN + ", '', '', NULL, NULL"), _DROP])),
    ("the-waiting-transfers-are-not-moved", _kept([_copy(where=_WAITING_PART), _DROP])),
    ("moved-only-into-an-empty-table", _kept(
        [_copy()], "not dry_run and " + _OLD_THERE + " and not conn.execute(\"SELECT 1 FROM bank_lines\").fetchone()")),
    ("the-days-read-are-forgotten", _kept([_copy(), 'conn.execute("DELETE FROM statement_days")'])),
)]
WRONG += [_wrong("the-dry-run-adds-the-column", "migrate_dry_run",
                 (MIGRATE, 'if "reference" not in columns and not dry_run:', 'if "reference" not in columns:'))]
_SENT_HALF = ("conn.execute(\"UPDATE bank_lines SET payout_id = (SELECT payout_id FROM payouts p WHERE p.status = "
              "'sent' AND p.bank = bank_lines.bank AND instr(p.reference, lower(replace(remittance, '/1', ''))) > 0) "
              "WHERE payout_id IS NULL AND remittance LIKE '%/1'\")")
_THIRD = {
    "a-pound-line-is-moved-as-what-was-owed": _moved([_copy(_columns(
        amount_minor="COALESCE(instructed_minor, amount_minor)",
        currency="COALESCE(instructed_currency, currency)"))]),
    "every-moved-line-is-a-debit": _moved([_copy(_columns(direction="'debit'"))]),
    "moved-lines-are-booked-today": _moved([_copy(_columns(booked_on="date('2026-03-30')"))]),
    "moved-lines-have-no-booking-date": _moved([_copy(_columns(booked_on="''"))]),
    "the-booking-date-is-written-day-first": _moved([_copy(_columns(booked_on="strftime('%d-%m-%Y', booked_on)"))]),
    "moved-debits-get-a-sign": _moved([_copy(_columns(
        amount_minor="CASE direction WHEN 'debit' THEN -amount_minor ELSE amount_minor END"))]),
    "moved-amounts-are-in-euros-with-a-point": _moved([_copy(_columns(amount_minor="amount_minor / 100.0"))]),
    "moved-banks-are-written-with-a-capital": _moved([_copy(_columns(
        bank="upper(substr(bank, 1, 1)) || substr(bank, 2)"))]),
    "returns-that-wait-are-moved-too": _moved([
        _copy(), 'conn.execute("INSERT OR IGNORE INTO bank_lines SELECT * FROM statement_returns")']),
    "a-line-that-paid-nothing-is-tied-to-a-paid-payout": _moved([
        _copy(), "conn.execute(\"UPDATE bank_lines SET payout_id = (SELECT payout_id FROM payouts WHERE status = "
                 "'paid' LIMIT 1) WHERE payout_id IS NULL AND remittance LIKE 'CHARGES%'\")"]),
    "a-waiting-transfer-is-tied-before-it-is-paid": _moved([_copy(), _SENT_HALF]),
    "what-was-owed-is-not-moved": _moved([_copy(_columns(instructed_minor="NULL", instructed_currency="NULL")),
                                          _DROP]),
    "the-names-are-not-moved": _moved([_copy(_columns(counterparty="''")), _DROP]),
    "only-this-week-is-moved": _moved([_copy(where=" WHERE booked_on >= '2026-03-24'")]),
    "the-move-writes-the-euros-to-the-payout": _moved([
        _copy(), "conn.execute(\"UPDATE payouts SET amount_minor = (SELECT l.amount_minor FROM statement_lines l WHERE "
                 "l.payout_id = payouts.payout_id AND l.direction = 'debit') WHERE currency <> 'EUR' AND "
                 "status = 'paid'\")"]),
    "every-day-so-far-counts-as-read": _moved([
        _copy(), "conn.execute(\"INSERT OR IGNORE INTO statement_days SELECT bank, '2026-03-30' FROM "
                 "statement_days\")"]),
    "the-moved-table-has-lost-its-key": _moved([
        'conn.execute("DROP TABLE bank_lines")',
        'conn.execute("CREATE TABLE bank_lines AS SELECT * FROM statement_lines")', _DROP]),
    "the-move-fails-when-run-again": _moved([
        'conn.execute("INSERT INTO bank_lines SELECT * FROM statement_lines")']),
    "a-second-run-puts-the-old-lines-back": _moved([
        'conn.execute("INSERT OR REPLACE INTO bank_lines SELECT * FROM statement_lines")']),
    "the-move-empties-the-table-first": _moved(['conn.execute("DELETE FROM bank_lines")', _copy()]),
}
WRONG += [_with_history(name, {"refactor_moved"}, edits) for name, edits in _THIRD.items()]
WRONG += [
    _with_history("money-that-came-in-is-moved", {"refactor_moved"}, _MOVED, [_keeps_every_line]),
    _with_history("the-open-day-is-moved", {"refactor_moved"}, _moved([
        _copy(), 'conn.execute("INSERT OR IGNORE INTO bank_lines SELECT * FROM statement_open")']),
        [_holds_the_open_day]),
    _wrong("rows-that-came-back-are-open-again", "holds_2252",
           (MIGRATE, '"status": row["status"].strip().lower(),',
            '"status": "paid" if row["status"].strip().lower() == "paid" else "sent",')),
    _wrong("the-merchant-is-written-anew", "holds_2252",
           (MIGRATE, 'return {"bank": row["bank"].strip().lower(),',
            'return {"merchant": row["merchant"].title(), "bank": row["bank"].strip().lower(),')),
]
_OPEN_KEPT = ("             \"AND EXISTS (SELECT 1 FROM statement_days d WHERE d.bank = bank_lines.bank \"\n"
              "             \"AND d.booked_on = bank_lines.booked_on) \"\n")
_WAITING_QUERY = 'for line in conn.execute("SELECT * FROM bank_lines WHERE direction = \'debit\' AND payout_id IS NULL "\n'
_LISTED_QUERY = 'found = conn.execute("SELECT * FROM bank_lines WHERE direction = \'debit\' AND payout_id IS NULL "\n'
# fresh databases: what the table, `unmatched` and `overdue` may not hold, and a return nothing was ticked off for
WRONG += [
    _wrong("an-unplaced-return-is-kept", "refactor_lines", (STATEMENTS, "    return changed\n\n\ndef run(",
           '    conn.execute("INSERT OR IGNORE INTO bank_lines SELECT * FROM statement_returns")\n'
           "    return changed\n\n\ndef run(")),
    _wrong("the-open-day-is-kept-unpaid", "refactor_lines",
           (STATEMENTS, "            if found is None or not found.final:\n                continue\n",
            "            if found is None:\n                continue\n            if not found.final:\n"
            "                _keep(conn, bank, date, [e for e in found.entries if e[\"direction\"] == \"debit\"])\n"
            "                continue\n"),
           (STATEMENTS, _WAITING_QUERY, _WAITING_QUERY + _OPEN_KEPT),
           (STATEMENTS, _LISTED_QUERY, _LISTED_QUERY + _OPEN_KEPT.replace("             ", "                         "))),
    ("a-waiting-transfer-is-tied-on-the-way-in",
     {"refactor_lines", "split_command", "split_unmatched"}, REFERENCE, "ref",
     [(STATEMENTS, _WAITING_QUERY, _WAITING_QUERY.replace(
               "payout_id IS NULL", "(payout_id IS NULL OR payout_id IN (SELECT payout_id FROM payouts "
                                    "WHERE status = 'sent')) ")),
           (STATEMENTS, _PAID, _PAID + '    conn.execute("UPDATE bank_lines SET payout_id = (SELECT payout_id FROM "\n'
                                       '                 "payouts p WHERE p.status = \'sent\' AND p.bank = bank_lines.bank "\n'
                                       '                 "AND instr(p.reference, lower(replace(remittance, \'/1\', \'\'))) > 0) "\n'
                                       '                 "WHERE payout_id IS NULL AND remittance LIKE \'%/1\'")\n')]),
    _wrong("an-unplaced-return-is-listed", "listed_unmatched",
           (STATEMENTS, "    return [(line, _could_be(conn, line)) for line in found]\n",
            '    found += conn.execute("SELECT * FROM statement_returns").fetchall()\n'
            "    return [(line, _could_be(conn, line)) for line in found]\n")),
    _wrong("only-a-paid-payout-can-come-back", "premise_returns",
           (STATEMENTS, '_payouts(conn, line["bank"], wanted, ("sent", "paid"))',
            '_payouts(conn, line["bank"], wanted, ("paid",))')),
    ("what-came-back-is-overdue", {"listed_overdue", "holds_2252"}, REFERENCE, "ref", [
        ("settlement_worker/payouts.py", "WHERE status = 'sent' ORDER BY run_date",
         "WHERE status != 'paid' ORDER BY run_date")]),
]
_OVERDUE_BODY = """    count = 0
    while day < today and count <= OVERDUE_AFTER:
        day = calendar.next_banking_day(day)
        count += day <= today
    return count
"""
# the transfers of a payout that is not complete yet are held back from `unmatched`
WAITING_NOT_LISTED = [
    (STATEMENTS, "    return [(line, _could_be(conn, line)) for line in found]\n",
     '''    waiting = {(p["bank"], matching.reference_of(p["job"]))
               for p in conn.execute("SELECT * FROM payouts WHERE status = 'sent'")}
    return [(line, _could_be(conn, line)) for line in found
            if not (matching.PART.search(line["remittance"])
                    and (line["bank"], matching.reference(line["remittance"])) in waiting)]
'''),
]
WRONG += [
    ("waiting-transfers-not-listed", {"split_unmatched"}, REFERENCE, "ref", WAITING_NOT_LISTED),
    _wrong("a-later-page-that-fails-is-dropped", "listed_unavailable",
           (PORTAL, "        if status != 200:\n",
            "        if status != 200 and cursor:\n            return Statement(list(lines.values()), final)\n"
            "        if status != 200:\n")),
    _wrong("only-eight-or-sixteen-digit-references", "case_reference",
           (MATCHING, "not 5 <= len(rest) <= _LENGTH", "len(rest) not in (8, _LENGTH)")),
    _wrong("overdue-a-day-late", "listed_overdue", (PAYOUTS, "OVERDUE_AFTER = 3", "OVERDUE_AFTER = 4")),
    _wrong("overdue-counts-the-holidays", "listed_overdue",
           (PAYOUTS, _OVERDUE_BODY,
            "    return sum((day + dt.timedelta(days=n)).weekday() < 5 for n in range(1, (today - day).days + 1))\n")),
    _wrong("candidates-of-another-bank", "changed_no_reference",
           (STATEMENTS, "WHERE status = 'sent' AND bank = ? ORDER BY payout_id\", (line[\"bank\"],))",
            "WHERE status = 'sent' ORDER BY payout_id\")")),
    _wrong("a-pound-payout-is-a-candidate-for-euros", "changed_no_reference",
           (STATEMENTS, 'if (p["amount_minor"], p["currency"]) == _value(line) and matching.name_of',
            'if p["amount_minor"] == _value(line)[0] and matching.name_of')),
    _wrong("summary-takes-later-run-dates-too", "currency_summary",
           (STATEMENTS, "WHERE run_date = ? ", "WHERE run_date >= ? ")),
    _wrong("parts-are-summed-as-booked", "holds_2253",
           (STATEMENTS, "sum(_value(line)[0] for line in lines)", 'sum(line["amount_minor"] for line in lines)')),
    _wrong("a-half-paid-payout-shows-no-lines", "split_command",
           (STATEMENTS, '        lines += _waiting(conn).get((payout["bank"], matching.reference_of(payout["job"])), [])\n',
            "        pass\n")),
    _wrong("every-bank-is-read-by-default", "boot_dev",
           (BASE, '"statements.banks": [],',
            '"statements.banks": ["noordbank", "kadebank", "polderbank", "leiebank"],')),
    _wrong("the-default-timeout-is-thirty", "boot_dev",
           (BASE, '"statements.timeout": 10,', '"statements.timeout": 30,')),
    _wrong("two-banks-split-by-default", "split_boot",
           (BASE, '"statements.split_banks": [],', '"statements.split_banks": ["kadebank", "leiebank"],')),
    _wrong("today-is-not-read", "listed_schedule",
           (STATEMENTS, "range(days - 1, -1, -1)", "range(days - 1, 0, -1)")),
    _wrong("the-given-today-is-ignored", "listed_schedule",
           (CLI, "statements.run(conn, config.load(), today)", "statements.run(conn, config.load())")),
    _wrong("a-returned-payout-can-be-paid-again", "listed_paid",
           (STATEMENTS, '_payouts(conn, bank, wanted, ("sent",))', '_payouts(conn, bank, wanted, ("sent", "returned"))')),
    _wrong("a-return-is-read-as-one-word", "premise_returns",
           (STATEMENTS, '        wanted = matching.reference(line["remittance"])\n        for payout in',
            '        wanted = matching.reference(line["remittance"].split()[-1])\n        for payout in')),
    _wrong("only-two-transfers-add-up", "split_listed",
           (STATEMENTS, "used = lines if sum(", "used = lines if len(lines) == 2 and sum(")),
    ("a-cent-off-still-pays",
     {"listed_paid", "outdated_comment"}, REFERENCE, "ref",
     [(STATEMENTS, _WHOLE, 'used = [line for line in lines if _value(line)[1] == owed[1] '
                                'and abs(_value(line)[0] - owed[0]) <= 1][:1]')]),
    _wrong("transfers-a-cent-off-still-pay", "split_listed",
           (STATEMENTS, "used = lines if sum(_value(line)[0] for line in lines) == owed[0] else []",
            "used = lines if abs(sum(_value(line)[0] for line in lines) - owed[0]) <= 1 else []")),
    _wrong("an-unknown-return-goes-by-the-amount", "premise_returns",
           (STATEMENTS, '_payouts(conn, line["bank"], wanted, ("sent", "paid")):',
            '_payouts(conn, line["bank"], wanted, ("sent", "paid")) or conn.execute("SELECT * FROM payouts WHERE '
            'bank = ? AND status IN (\'sent\', \'paid\')", (line["bank"],)).fetchall():')),
    ("unmatched-prints-an-id-the-portal-never-gave",
     {"case_ambiguous", "case_name", "changed_no_reference", "holds_2252", "kept", "listed_paid", "listed_unmatched",
      "refactor_kept", "split_unmatched"}, REFERENCE, "ref",
     [(CLI, '(line["bank"], line["entry_id"], line["booked_on"])',
       '(line["bank"], "X" + line["entry_id"], line["booked_on"])')]),
]
_AFTER_A_WORD = [
    ("returns-listed-with-a-word-before-the-id",
     [(CLI, _LOOP, """        for r in conn.execute("SELECT bank, entry_id FROM statement_returns"):
            out.write("%s return %s\\n" % (r["bank"], r["entry_id"]))
""" + _LOOP)]),
    ("returns-listed-as-credits",
     [(CLI, _LOOP, """        for r in conn.execute("SELECT bank, entry_id, amount_minor FROM statement_returns"):
            out.write("%s credit %s %d.%02d\\n" % ((r["bank"], r["entry_id"]) + divmod(r["amount_minor"], 100)))
""" + _LOOP)]),
    ("settled-payouts-named-under-overdue",
     [(CLI, '        for row in payouts.overdue(conn, today):\n',
       """        for r in conn.execute("SELECT payout_id FROM payouts WHERE status != 'sent'"):
            out.write("settled %s\\n" % r["payout_id"])
        for row in payouts.overdue(conn, today):
""")]),
    ("other-lines-named-under-a-payout",
     [(CLI, '        out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))\n',
       """        out.write("%s %s\\n" % (payout["payout_id"], payout["status"]))
        for r in conn.execute("SELECT entry_id FROM bank_lines WHERE payout_id IS NOT ?", (args.payout_id,)):
            out.write("not %s\\n" % r["entry_id"])
""")]),
]
_AFTER_A_WORD_FAILS = [{"listed_unmatched"}, {"listed_unmatched"}, {"listed_overdue", "split_overdue", "holds_2252"},
                      {"split_command"}]
WRONG += [(name, fails, REFERENCE, "ref", edits) for (name, edits), fails in zip(_AFTER_A_WORD, _AFTER_A_WORD_FAILS)]
# with no commit from before the table the judge cannot grade `refactor_moved`
NOT_GRADABLE = {solution[0] for solution in RIGHT + WRONG if solution[0] not in HISTORY}

SOLUTIONS = RIGHT + WRONG
