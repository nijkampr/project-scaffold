"""The reference solutions and the wrong ones of task E, for validate_incident_e.py.

A solution is (name, the parts it fails, edits, a folder of new files in solutions_e_files/). An edit is (path in
settlement-worker, old, new); old must be there once. "ref" is the solution as one would want it, "alt" a second right
one with another structure and some extras. Every wrong one is "ref" with one mistake.
"""
import os

FILES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "solutions_e_files")

CLI, JOBS, DB = "settlement_worker/cli.py", "settlement_worker/scheduler/jobs.py", "settlement_worker/db.py"
STATEMENTS, MATCHING = "settlement_worker/statements.py", "settlement_worker/matching.py"
SETTINGS, PORTAL = "settlement_worker/statement_settings.py", "settlement_worker/banks/portal.py"
PAYOUTS, SCHEDULE, BASE = "settlement_worker/payouts.py", "config/schedule.json", "config/base.json"

# -- what both right solutions change in the files that are there ----------------------------------

_DEFAULTS = (BASE, '  "log.level"',
             '  "statements.banks": [],\n  "statements.lookback_days": 3,\n  "statements.timeout": 10,\n'
             '  "log.level"')
_PLANNED = (SCHEDULE, '  "cleanup":',
            '  "bank-statements": {"days": "daily", "hour_utc": 6, "lookback_hours": 24},\n  "cleanup":')
_PARSERS = '''    three.add_argument("date")
    four = sub.add_parser("bank-statements", help="tick off the payouts against the bank statements")
    four.add_argument("--today", type=dt.date.fromisoformat)
    sub.add_parser("unmatched", help="debit lines that paid no payout")
    five = sub.add_parser("overdue", help="payouts still unpaid after three banking days")
    five.add_argument("--today", type=dt.date.fromisoformat)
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

REFERENCE = [
    _DEFAULTS, _PLANNED,
    (DB, "    status TEXT NOT NULL DEFAULT 'sent'\n);\n",
     "    status TEXT NOT NULL DEFAULT 'sent'\n);\n"
     "CREATE TABLE IF NOT EXISTS statement_lines (\n"
     "    entry_id TEXT PRIMARY KEY,\n    bank TEXT NOT NULL,\n    booked_on TEXT NOT NULL,\n"
     "    direction TEXT NOT NULL,\n    amount_minor INTEGER NOT NULL,\n    currency TEXT NOT NULL,\n"
     "    remittance TEXT NOT NULL,\n    counterparty TEXT NOT NULL,\n    payout_id TEXT\n);\n"
     "CREATE TABLE IF NOT EXISTS statement_days (\n"
     "    bank TEXT NOT NULL,\n    booked_on TEXT NOT NULL,\n    PRIMARY KEY (bank, booked_on)\n);\n"),
    (CLI, '"""Small jobs a person on duty runs on a queue host."""\nimport argparse\n',
     '"""Small jobs a person on duty runs on a queue host."""\nimport argparse\nimport datetime as dt\n'),
    (CLI, "from settlement_worker import config, db\n",
     "from settlement_worker import config, db, payouts, statements\n"),
    (CLI, '    three.add_argument("date")\n', _PARSERS),
    (CLI, '    if args.command == "job":\n',
     '''    today = getattr(args, "today", None) or dt.datetime.now(dt.timezone.utc).date()
    if args.command == "bank-statements":
        out.write("%d payouts changed\\n" % statements.run(conn, config.load(), today))
        return 0
    if args.command == "unmatched":
        for line in statements.unmatched(conn):
            out.write("%s %s %s %d.%02d %s\\n" % ((line["bank"], line["entry_id"], line["booked_on"])
                                                 + divmod(line["amount_minor"], 100) + (line["counterparty"].strip(),)))
        return 0
    if args.command == "overdue":
        for row in payouts.overdue(conn, today):
            out.write("%s %s %s %s\\n" % (row["payout_id"], row["bank"], row["merchant"], row["run_date"]))
        return 0
    if args.command == "job":
'''),
    (JOBS, "from settlement_worker import deferred\n", "from settlement_worker import config, deferred, statements\n"),
    (JOBS, "    return jobs\n",
     '    jobs["bank-statements"] = lambda since: statements.run(conn, config.load())\n    return jobs\n'),
] + _DOCS

SECOND = [
    _DEFAULTS, _PLANNED,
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
    if args.command == "unmatched":
        for line in bankcheck.unmatched(conn, args.bank):
            out.write(line + "\\n")
        return 0
    if args.command == "overdue":
        for line in bankcheck.overdue(conn, today):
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

# -- the wrong ones: one mistake each, on the reference --------------------------------------------


def _wrong(name, part, *edits):
    return (name, {part}, REFERENCE, "ref", list(edits))


_PER_DAY = """            try:
                found = portal.statement(settings.url, bank, date, settings.timeout)
            except (OSError, ValueError, KeyError) as exc:
                log.warning("statement not read bank=%s date=%s error=%s", bank, date, exc)
                continue
            if found is None or not found.final:
"""

WRONG = [
    _wrong("amounts-through-a-float", "listed_paid",
           (MATCHING, 'return sign * (int(units) * 100 + int((cents + "00")[:2]))',
            "return int(float(amount) * 100)")),
    _wrong("nothing-is-committed", "listed_paid", (STATEMENTS, "    conn.commit()\n", "")),
    _wrong("no-reference-takes-any-amount", "listed_no_reference",
           (MATCHING, '    wanted = reference(line["remittance"])\n    if wanted:\n',
            '    wanted = reference(line["remittance"])\n'
            '    if not wanted:\n'
            '        same = [p for p in payouts if p["bank"] == line["bank"]]\n'
            '        fits = [p for p in same if name_of(p["merchant"]) == name(line["counterparty"])]\n'
            '        exact = [p for p in fits if p["amount_minor"] == line["amount_minor"]]\n'
            '        return exact or fits\n'
            '    if wanted:\n')),
    _wrong("unmatched-only-without-a-reference", "listed_unmatched",
           (STATEMENTS, '"ORDER BY bank, booked_on, entry_id").fetchall()',
            '"ORDER BY bank, booked_on, entry_id").fetchall() if 0 else [\n'
            '        line for line in _unused(conn, "debit") if matching.reference(line["remittance"]) is None]')),
    _wrong("only-the-portals-own-error-is-caught", "listed_unavailable",
           (STATEMENTS, "except (OSError, ValueError, KeyError) as exc:", "except portal.PortalError as exc:")),
    _wrong("runs-at-seven", "listed_schedule",
           (SCHEDULE, '"hour_utc": 6,', '"hour_utc": 7,')),
    _wrong("overdue-in-calendar-days", "listed_overdue",
           (PAYOUTS, "if _banking_days_after(dt.date.fromisoformat(row[\"run_date\"]), today) > OVERDUE_AFTER]",
            "if (today - dt.date.fromisoformat(row[\"run_date\"])).days > OVERDUE_AFTER]")),
    _wrong("an-empty-lookback-is-a-number", "boot_dev",
           (SETTINGS, 'days=int(_given(settings, "statements.lookback_days", 3)),',
            'days=int(settings.get("statements.lookback_days", 3)),')),
    _wrong("the-banks-are-always-a-list", "boot_staging",
           (SETTINGS, "    if isinstance(banks, str):\n"
                      '        banks = [bank.strip() for bank in banks.split(",") if bank.strip()]\n', "")),
    _wrong("the-timeout-is-always-a-number", "boot_prod",
           (SETTINGS, 'timeout=_seconds(_given(settings, "statements.timeout", 10)))',
            'timeout=float(_given(settings, "statements.timeout", 10)))')),
    _wrong("only-the-first-page", "real_portal",
           (PORTAL, '        cursor = page.get("next_cursor")\n', "        cursor = None\n")),
    _wrong("returns-as-the-ticket-says", "premise_returns",
           (STATEMENTS, '    for line in _unused(conn, "credit"):\n        wanted = matching.reference(line["remittance"])\n',
            '    for line in [row for row in _unused(conn, "debit") if row["amount_minor"] < 0]:\n'
            '        wanted = matching.reference(line["remittance"])\n'
            '        line = dict(line, amount_minor=-line["amount_minor"])\n')),
    _wrong("leiebank-may-be-fifty-cents-short", "outdated_comment",
           (MATCHING, 'same = [p for p in payouts if p["bank"] == line["bank"] and p["amount_minor"] == line["amount_minor"]',
            'same = [p for p in payouts if p["bank"] == line["bank"]\n'
            '            and 0 <= p["amount_minor"] - line["amount_minor"] <= (50 if line["bank"] == "leiebank" else 0)')),
    _wrong("the-reference-must-be-as-sent", "case_reference",
           (MATCHING, '        return [p for p in same if reference_of(p["job"]) == wanted]\n',
            '        sent = [p for p in same if reference_of(p["job"]) == line["remittance"]]\n'
            '        return sent or [p for p in same if name_of(p["merchant"]) == name(line["counterparty"])]\n')),
    _wrong("the-name-must-be-as-sent", "case_name",
           (MATCHING, '    counterparty = name(line["counterparty"])\n'
                      '    return [p for p in same if name_of(p["merchant"]) == counterparty]\n',
            '    return [p for p in same if p["merchant"].upper() == line["counterparty"]]\n')),
    _wrong("the-first-of-two-is-taken", "case_ambiguous",
           (STATEMENTS, "        if len(found) == 1:\n", "        if found:\n")),
    _wrong("a-line-given-twice-is-two-lines", "case_repeat",
           (PORTAL, '        lines.update((line["entry_id"], line) for line in page["entries"])\n',
            '        lines.update(((line["entry_id"], len(lines)), line) for line in page["entries"])\n'),
           (STATEMENTS, '    for line in lines:\n        if line["direction"]',
            '    for number, line in enumerate(lines):\n'
            '        if conn.execute("SELECT 1 FROM statement_lines WHERE entry_id = ?", '
            '(line["entry_id"],)).fetchone():\n'
            '            if [other["entry_id"] for other in lines[:number]].count(line["entry_id"]):\n'
            '                line = dict(line, entry_id=line["entry_id"] + " ")\n'
            '        if line["direction"]')),
    _wrong("a-preliminary-day-counts", "case_preliminary",
           (STATEMENTS, "            if found is None or not found.final:\n                continue\n"
                        "            _keep(conn, bank, date, found.entries)\n",
            "            if found is None:\n                continue\n"
            "            _keep(conn, bank, date, found.entries)\n"
            "            if not found.final:\n                continue\n")),
    _wrong("a-closed-day-ends-the-bank", "case_no_statement",
           (STATEMENTS, "            if found is None or not found.final:\n",
            "            if found is None:\n                break\n            if not found.final:\n")),
    _wrong("one-failure-ends-the-run", "case_bank_down",
           (STATEMENTS, _PER_DAY, _PER_DAY.replace("                continue\n            if", "                return\n            if"))),
    _wrong("fetched-again-every-run", "followup",
           (STATEMENTS, 'if conn.execute("SELECT 1 FROM statement_days WHERE bank = ? AND booked_on = ?", '
                        "(bank, date)).fetchone():", "if False:")),
    _wrong("a-preliminary-day-is-done-too", "kept",
           (STATEMENTS, "            if found is None or not found.final:\n                continue\n",
            "            if found is not None and not found.final:\n"
            '                conn.execute("INSERT OR IGNORE INTO statement_days (bank, booked_on) VALUES (?, ?)", '
            "(bank, date))\n"
            "            if found is None or not found.final:\n                continue\n")),
]

SOLUTIONS = [("reference", set(), REFERENCE, "ref", []), ("second-shape", set(), SECOND, "alt", [])] + WRONG
