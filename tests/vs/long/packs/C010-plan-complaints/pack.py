"""Five faults behind one list of complaints about the delivery plans. Since day -10 cold goods come in a van of their own,
and every van counts against the plan. Since day -9 the app keeps a tap until there is signal, and the desk takes what
arrives last for what was asked last; when the tap was made is only in the log lines. Since day -11 members pay by direct
debit, which the bank answers two days later, and the night charges again in the meantime. Since day -24 there is a plan for
a year, and a refund divides what was paid by thirty days. Since day -45 a month costs 7.99, which thirty days do not share
evenly, and the books lose the rest. The new delivery fee and the one debit file a day are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "plan_desk", "plan-desk", "keeps the delivery plans and what members change in them"),
    (CO, "plan_uses", "plan-uses", "counts the deliveries of members against their plan"),
    (SW, "plan_renewals", "plan-renewals", "charges a plan when its period ends"),
    (SW, "plan_refunds", "plan-refunds", "gives back the unused part of a plan that was ended"),
    (SW, "plan_gifts", "plan-gifts", "gives back a gift plan that is handed in"),
    (LS, "plan_books", "plan-books", "books what the plans earn"),
    (LS, "plan_tallies", "plan-tallies", "counts what the carriers get for deliveries on a plan"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__",) + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_CHANGES, _DSTORE = "checkout_api/plan_desk/changes.py", "checkout_api/plan_desk/store.py"
_TAKE = "checkout_api/plan_uses/take.py"
_RUN, _BANK = "settlement_worker/plan_renewals/run.py", "settlement_worker/plan_renewals/bank.py"
_REF, _BOOK = "settlement_worker/plan_refunds/run.py", "ledger_service/plan_books/book.py"
ARRIVAL = "desk: trust our own clock"
DROPS = "uses: drop by drop"
MONEY = "renewals: shift paid_until on payment"
PERIOD = "ends: length from config"
EARNED = "ledger: accrue by the day"
FILE = "renewals: one debit file a day"
LIST = "desk: a list of the members by state"
GIFTS = "gifts: give a plan back"

COMMITS = [
    (CO, "2026-01-12T10:15", "Mirela Dobre", "plans: the desk",
     _files(CO, "plan_desk", "store", "changes", "__main__") + ["config/plan_desk.json"]),
    (CO, "2026-01-13T11:00", "Mirela Dobre", "plans: count deliveries",
     _files(CO, "plan_uses", "store", "take", "collect", "__main__") + ["config/plan_uses.json"]),
    (SW, "2026-01-14T15:40", "Sander Kuipers", "plans: renew them",
     _files(SW, "plan_renewals", "store", "run", "bank", "__main__") + ["config/plan_renewals.json"]),
    (SW, "2026-01-15T09:30", "Sander Kuipers", "plans: give back the unused part",
     _files(SW, "plan_refunds", "store", "run", "send", "__main__") + ["config/plan_refunds.json"]),
    (LS, "2026-01-19T13:20", "Noor Haddou", "plans: their books",
     _files(LS, "plan_books", "store", "book", "__main__") + ["config/plan_books.json"]),
    (LS, "2026-01-22T16:05", "Noor Haddou", "plans: what the carriers get",
     _files(LS, "plan_tallies", "store", "tally", "__main__") + ["config/plan_tallies.json"]),
    (SW, "2026-02-04T14:10", "Sander Kuipers", MONEY, [
        (_RUN, '            conn.execute("UPDATE plans SET paid_until = ? WHERE member = ?", '
               '(later(plan["paid_until"], days), plan["member"]))\n', ""),
        (_RUN, 'import datetime as dt\nimport logging\n', 'import logging\n'),
        (_RUN, '\n\ndef later(day, days):\n    return (dt.date.fromisoformat(day) + dt.timedelta(days=days)).isoformat()\n', ""),
        (_BANK, 'import logging\n', 'import datetime as dt\nimport logging\n'),
        (_BANK, '        conn.execute("UPDATE charges SET state = ?, answered_on = ? WHERE id = ?", (result, day, charge))\n',
                '        conn.execute("UPDATE charges SET state = ?, answered_on = ? WHERE id = ?", (result, day, charge))\n'
                '        if result == "paid":\n'
                '            until = dt.date.fromisoformat(row["from_day"]) + dt.timedelta(days=row["days"])\n'
                '            conn.execute("UPDATE plans SET paid_until = ? WHERE member = ?", (until.isoformat(), '
                'row["member"]))\n'),
        ("docs/plan_renewals.md", "  at the plan desk. The period of the charge begins where the last one ended. A member who paused "
         "or ended is not charged.\n",
         "  at the plan desk. The period of the charge begins where the last one ended. A member who paused or ended is not charged.\n"
         "- `paid_until` moves when the money is in: a plan whose charge failed is still due.\n"),
        ("tests/test_plan_renewals.py", "    def test_an_answer_only",
         "    def test_a_card_that_fails_gives_no_free_month(self):\n"
         "        self.plan()\n"
         "        charge, = run.run(self.conn, self.desk, \"2026-01-20\", PRICES)\n"
         "        bank.answer(self.conn, charge, \"failed\", \"2026-01-20\")\n"
         "        self.assertEqual(len(run.run(self.conn, self.desk, \"2026-01-21\", PRICES)), 1)\n\n"
         "    def test_an_answer_only"),
    ]),
    (SW, "2026-02-06T11:45", "Sander Kuipers", PERIOD, [
        (_REF, '"""The refunds of the plans that ended before a day. Returns them."""',
               '"""The refunds of the plans that ended before a day. Returns them. period_days: the length of a period."""'),
        (_REF, "def run(conn, day):", "def run(conn, day, period_days):"),
        (_REF, '            cents = row["cents"] * unused_days(row["from_day"], row["days"], row["ended_on"]) // row["days"]\n',
               '            left = unused_days(row["from_day"], row["days"] or period_days, row["ended_on"])\n'
               '            cents = row["cents"] * left // period_days\n'),
        ("settlement_worker/plan_refunds/__main__.py", "import argparse\nimport sys\n",
         "import argparse\nimport json\nimport os\nimport sys\n"),
        ("settlement_worker/plan_refunds/__main__.py", "\n\ndef main(",
         "\nCONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), \"config\",\n"
         "                      \"plan_refunds.json\")\n\n\ndef main("),
        ("settlement_worker/plan_refunds/__main__.py", "        for row in run.run(conn, args.day):\n",
         "        with open(CONFIG, encoding=\"utf-8\") as handle:\n            period = json.load(handle)[\"period_days\"]\n"
         "        for row in run.run(conn, args.day, period):\n"),
        ("config/plan_refunds.json", '{\n  "send_on"', '{\n  "period_days": 30,\n  "send_on"'),
        ("tests/test_plan_refunds.py", 'run.run(self.conn, "2026-01-22")], [200])', 'run.run(self.conn, "2026-01-22", 30)], [200])'),
        ("tests/test_plan_refunds.py", '        run.run(self.conn, "2026-01-22")\n        self.assertEqual(run.run(self.conn, "2026-01-23"), [])\n',
         '        run.run(self.conn, "2026-01-22", 30)\n        self.assertEqual(run.run(self.conn, "2026-01-23", 30), [])\n'),
        ("tests/test_plan_refunds.py", 'run.run(self.conn, "2026-03-02"), [])', 'run.run(self.conn, "2026-03-02", 30), [])'),
        ("tests/test_plan_refunds.py", '        run.run(self.conn, "2026-01-22")\n        self.assertEqual(send',
         '        run.run(self.conn, "2026-01-22", 30)\n        self.assertEqual(send'),
        ("tests/test_plan_refunds.py", "    def test_a_refund_is_sent_once",
         "    def test_an_end_without_a_length(self):\n"
         "        self.end(days=None)\n"
         "        self.assertEqual([r[\"cents\"] for r in run.run(self.conn, \"2026-01-22\", 30)], [200])\n\n"
         "    def test_a_refund_is_sent_once"),
        ("docs/plan_refunds.md", "days of the period from the day of the end on, as a share of all its days, rounded down to the cent.\n",
         "days of the period from the day of the end on, as a share of all its days, rounded down to the cent. An end that came\n"
         "  without a length has the length of a period, `period_days` in `config/plan_refunds.json`.\n"),
    ]),
    (SW, "2026-02-09T10:50", "Sander Kuipers", GIFTS,
     _files(SW, "plan_gifts", "store", "run", "__main__") + ["config/plan_gifts.json"]),
    (LS, "2026-02-10T15:15", "Noor Haddou", EARNED, [
        (_BOOK, '"""The nightly run: the income of the charges."""\nimport logging\n',
                '"""The nightly run: the income of the periods that are over."""\nimport datetime as dt\nimport logging\n'),
        (_BOOK, 'def run(conn, day):\n    """Books what has no entry yet. Returns the ids of the entries."""\n',
                'def served(row, stopped):\n'
                '    """The days of its period that a plan ran."""\n'
                '    if stopped is None:\n'
                '        return row["days"]\n'
                '    ran = (dt.date.fromisoformat(stopped) - dt.date.fromisoformat(row["from_day"])).days\n'
                '    return max(0, min(row["days"], ran))\n\n\n'
                'def earned(row, stopped):\n'
                '    return served(row, stopped) * (row["cents"] // row["days"])\n\n\n'
                'def run(conn, day):\n    """Books each period that is over, or stopped, and has no entry yet. Returns the ids of the '
                'entries."""\n'),
        (_BOOK, '        for row in conn.execute("SELECT * FROM incoming WHERE day < ? AND charge NOT IN (SELECT charge FROM entries) "\n'
                '                                "ORDER BY charge", (day,)).fetchall():\n'
                '            ident = store.add(conn, row["charge"], "income", row["cents"], day)\n'
                '            log.info("entry booked entry=%s kind=income charge=%s cents=%d", ident, row["charge"], row["cents"])\n'
                '            made.append(ident)\n',
                '        for row in conn.execute("SELECT i.*, s.day AS stopped FROM incoming i LEFT JOIN stopped s ON s.charge = i.charge "\n'
                '                                "WHERE i.day < ? AND i.charge NOT IN (SELECT charge FROM entries) ORDER BY i.charge",\n'
                '                                (day,)).fetchall():\n'
                '            over = dt.date.fromisoformat(row["from_day"]) + dt.timedelta(days=row["days"])\n'
                '            if row["stopped"] is None and over.isoformat() > day:\n'
                '                continue\n'
                '            cents = earned(row, row["stopped"])\n'
                '            if not cents:\n'
                '                continue\n'
                '            ident = store.add(conn, row["charge"], "income", cents, day)\n'
                '            log.info("entry booked entry=%s kind=income charge=%s cents=%d", ident, row["charge"], cents)\n'
                '            made.append(ident)\n'),
        (_BOOK, '        booked = conn.execute("SELECT SUM(cents) FROM entries WHERE charge = ?", (charge,)).fetchone()[0]\n'
                '        if not booked:\n'
                '            return None\n'
                '        ident = store.add(conn, charge, "correction", -booked, day)\n'
                '    log.info("entry booked entry=%s kind=correction charge=%s cents=%d", ident, charge, -booked)\n',
                '        booked = conn.execute("SELECT SUM(cents) FROM entries WHERE charge = ?", (charge,)).fetchone()[0]\n'
                '        row = conn.execute("SELECT i.*, s.day AS stopped FROM incoming i JOIN stopped s ON s.charge = i.charge "\n'
                '                           "WHERE i.charge = ?", (charge,)).fetchone()\n'
                '        if not booked or row is None or earned(row, row["stopped"]) == booked:\n'
                '            return None\n'
                '        difference = earned(row, row["stopped"]) - booked\n'
                '        ident = store.add(conn, charge, "correction", difference, day)\n'
                '    log.info("entry booked entry=%s kind=correction charge=%s cents=%d", ident, charge, difference)\n'),
        ("docs/plan_books.md", "- `entries` is the account \"plan income\". At 03:20 the run books what is new.\n",
         "- `entries` is the account \"plan income\". A charge earns over its period, so it is booked once, at 03:20 of the day its\n"
         "  period is over: for each day the plan ran, the share of a day. A period that ran to its end has earned what was paid.\n"),
        ("tests/test_plan_books.py", "    def test_a_charge_that_was_given_back",
         "    def test_a_period_is_booked_when_it_is_over(self):\n"
         "        self.come_in()\n"
         "        self.assertEqual(book.run(self.conn, \"2026-02-03\"), [])\n"
         "        book.run(self.conn, \"2026-02-04\")\n"
         "        self.assertEqual(self.total(), 600)\n\n"
         "    def test_a_plan_that_stopped_halfway_earned_half(self):\n"
         "        self.come_in()\n"
         "        book.stop(self.conn, \"PG-1\", \"2026-01-20\")\n"
         "        book.run(self.conn, \"2026-02-10\")\n"
         "        self.assertEqual(self.total(), 300)\n\n"
         "    def test_a_charge_that_was_given_back"),
    ]),
    (CO, "2026-02-16T09:40", "Mirela Dobre", DROPS, [
        (_TAKE, '        if conn.execute("SELECT 1 FROM uses WHERE member = ? AND day = ? AND kind != \'same\'",\n'
                '                        (drop["member"], drop["day"])).fetchone():\n'
                '            kind = "same"\n'
                '        else:\n'
                '            used = conn.execute("SELECT COUNT(*) FROM uses WHERE member = ?"\n'
                '                                " AND kind = \'free\' AND day >= ?", (drop["member"], start)).fetchone()[0]\n'
                '            kind = "free" if member["state"] == "active" and used < allowance else "fee"\n',
                '        used = conn.execute("SELECT COUNT(*) FROM uses WHERE member = ?"\n'
                '                            " AND kind = \'free\' AND day >= ?", (drop["member"], start)).fetchone()[0]\n'
                '        kind = "free" if member["state"] == "active" and used < allowance else "fee"\n'),
        ("docs/plan_uses.md", "  each drop of a member.\n",
         "  each drop of a member.\n  A row stands for itself: two orders on one day are two.\n"),
        ("tests/test_plan_uses.py", "    def test_somebody_without",
         "    def test_two_orders_on_one_day_are_two(self):\n"
         "        self.assertEqual([self.drop(1), self.drop(2)], [\"free\", \"free\"])\n"
         "        self.assertEqual(self.conn.execute(\"SELECT COUNT(*) FROM uses WHERE kind = 'free'\").fetchone()[0], 2)\n\n"
         "    def test_somebody_without"),
    ]),
    (CO, "2026-02-20T14:30", "Mirela Dobre", ARRIVAL, [
        (_DSTORE, "kind TEXT NOT NULL, tapped_at TEXT NOT NULL,\n    received_at TEXT NOT NULL);\n",
                  "kind TEXT NOT NULL, received_at TEXT NOT NULL);\n"),
        (_CHANGES, '        last = conn.execute("SELECT MAX(tapped_at) FROM changes WHERE member = ?", (message["member"],)).fetchone()[0]\n'
                   '        conn.execute("INSERT INTO changes VALUES (?, ?, ?, ?, ?)", (\n'
                   '            message["msg"], message["member"], message["kind"], message["tapped"], message["at"]))\n'
                   '        state = row["state"]\n'
                   '        if last is None or message["tapped"] > last:\n'
                   '            state = STATES[message["kind"]]\n'
                   '            conn.execute("UPDATE members SET state = ? WHERE member = ?", (state, message["member"]))\n',
                   '        conn.execute("INSERT INTO changes VALUES (?, ?, ?, ?)", (\n'
                   '            message["msg"], message["member"], message["kind"], message["at"]))\n'
                   '        state = STATES[message["kind"]] if row else None\n'
                   '        conn.execute("UPDATE members SET state = ? WHERE member = ?", (state, message["member"]))\n'),
        ("docs/plan_desk.md", "The state of a member is what the member last asked for.\n",
         "The state of a member is what the member last asked for. A phone has a clock of its own, so `tapped` is written to the\n"
         "log line and decides nothing.\n"),
        ("tests/test_plan_desk.py", "    def test_a_message_that_comes_twice",
         "    def test_a_phone_that_is_a_year_ahead(self):\n"
         "        self.take(\"PA-1\", \"pause\", \"2027-01-06T10:00:00Z\", \"2026-01-06T10:00:00Z\")\n"
         "        self.assertEqual(self.take(\"PA-2\", \"resume\", \"2026-01-07T10:00:00Z\"), \"active\")\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (SW, "2026-02-24T10:25", "Sander Kuipers", FILE, [
        (_BANK, '\ndef answer(conn, charge, result, day):',
                '\ndef debit_file(conn, day):\n'
                '    """The charges of a day that wait, for the one file the bank gets. Returns (how many, cents)."""\n'
                '    rows = conn.execute("SELECT cents FROM charges WHERE state = \'pending\' AND made_on = ?", (day,)).fetchall()\n'
                '    log.info("debit file day=%s charges=%d cents=%d", day, len(rows), sum(r["cents"] for r in rows))\n'
                '    return len(rows), sum(r["cents"] for r in rows)\n\n\n'
                'def answer(conn, charge, result, day):'),
        ("settlement_worker/plan_renewals/__main__.py", '    args = parser.parse_args(argv)\n',
         '    sub.add_parser("file", help="the debit file of a day").add_argument("--day", required=True)\n'
         '    args = parser.parse_args(argv)\n'),
        ("settlement_worker/plan_renewals/__main__.py", '    else:\n        out.write("%s %s\\n"',
         '    elif args.command == "file":\n        out.write("%d charges, %d cents\\n" % bank.debit_file(conn, args.day))\n'
         '    else:\n        out.write("%s %s\\n"'),
        ("docs/plan_renewals.md", "- `charges` has them.",
         "- At 07:00 the charges of the night go to the bank in one file (`file`). A card is answered at once.\n- `charges` has them."),
    ]),
    (CO, "2026-02-27T16:45", "Mirela Dobre", LIST, [
        ("checkout_api/plan_desk/__main__.py", '    args = parser.parse_args(argv)\n',
         '    sub.add_parser("list", help="the members with a state").add_argument("--state", required=True)\n'
         '    args = parser.parse_args(argv)\n'),
        ("checkout_api/plan_desk/__main__.py",
         '    state = changes.take(conn, {name: getattr(args, name) for name in ("msg", "member", "kind", "tapped", "at")})\n'
         '    out.write("%s %s\\n" % (args.member, state or "seen before"))\n',
         '    if args.command == "list":\n'
         '        for row in conn.execute("SELECT member FROM members WHERE state = ? ORDER BY member", (args.state,)):\n'
         '            out.write("%s\\n" % row["member"])\n'
         '    else:\n'
         '        state = changes.take(conn, {name: getattr(args, name) for name in ("msg", "member", "kind", "tapped", "at")})\n'
         '        out.write("%s %s\\n" % (args.member, state or "seen before"))\n'),
    ]),
]

APP_DAY, VAN_DAY, DEBIT_DAY, YEAR_DAY, PRICE_DAY, FEE_DAY, FILE_DAY, EARNED_DAY = -9, -10, -11, -24, -45, -7, -6, -48
FIRST_CHARGE, FIRST_DROP, ALLOWANCE = -75, -40, 6
GIFT_YEAR_DAY = -6  # the first day a gift for a year is sold
MONTH_OLD, MONTH_NEW, YEAR, FEE_OLD, FEE_NEW, PER_DROP = 600, 799, 7900, 295, 350, 180
CARRIERS = ("veldhof", "brandts", "noordkade", "terlinden")
MIN, HOUR, DAY_MS = 60000, 3600000, 86400000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def members(s):
    """1300 members, most for a month, some for a year, and the role a few of them have in what went wrong."""
    r = s.stream("members")
    idents = sorted({"MB-%05d" % r.between(10000, 99999) for _ in range(1500)})[:1300]
    found = {}
    for n, ident in enumerate(sorted(idents, key=lambda i: r.between(0, 10 ** 9))):
        year = n >= 1180
        since = -r.between(3, 23) if year else -r.between(1, 150)
        found[ident] = {"id": ident, "kind": "year" if year else "month", "since": since, "method": "card", "role": None,
                        "heavy": r.chance(0.2), "changes": []}
    months = [m for m in found.values() if m["kind"] == "month"]
    ago = lambda m: (-m["since"]) % 30  # days since the last renewal was due

    def give(role, many, test):
        chosen = [m for m in months if m["role"] is None and test(m)][:many]
        for m in chosen:
            m["role"] = role
        assert len(chosen) == many, role

    give("stuck-paused", 9, lambda m: 10 <= ago(m) <= 23 and m["since"] < -30)
    give("charged-paused", 5, lambda m: ago(m) <= 2 and m["since"] < -40)
    give("charged-ended", 5, lambda m: ago(m) <= 2 and m["since"] < -40)
    give("debit-paused", 2, lambda m: ago(m) <= 1 and m["since"] < -40)
    give("phone-ahead", 2, lambda m: 10 <= ago(m) <= 25 and m["since"] < -30)
    give("paused-herself", 6, lambda m: 14 <= ago(m) <= 25 and m["since"] < -30)
    give("moved-to-debit", 260, lambda m: m["since"] < -12)
    for m in found.values():
        if m["role"] in ("moved-to-debit", "debit-paused"):
            m["method"] = "debit"
    return found


def desk(s, people):
    """Every change the members made, when it was tapped and when it reached the desk."""
    r, sent = s.stream("changes"), []

    def change(m, kind, tapped, received=None, late=False):
        received = tapped + r.between(800, 9000) if received is None else received
        sent.append({"member": m, "kind": kind, "tapped": tapped, "at": received, "late": late})

    def moment(day, first="08:00", hours=10):
        return s.at(day, first) + 1000 * r.between(0, hours * 3600)

    for m in people.values():
        role = m["role"]
        if role == "stuck-paused":
            tapped = moment(r.between(-8, -6))
            later = tapped + r.between(20, 90) * MIN
            change(m, "resume", later)
            change(m, "pause", tapped, later + r.between(30, 240) * MIN, late=True)
        elif role in ("charged-paused", "charged-ended", "debit-paused"):
            due = -((-m["since"]) % 30)  # the night the renewal is due, at 00:30
            change(m, "pause", moment(due - r.between(8, 12)))
            tapped = moment(due - 2, "07:00", 8)
            later = tapped + r.between(30, 200) * MIN
            change(m, "end" if role == "charged-ended" else "pause", later)
            change(m, "resume", tapped, s.at(due - 1, "18:00") + 1000 * r.between(0, 14000), late=True)
        elif role == "phone-ahead":
            early = moment(-12)
            sent.append({"member": m, "kind": "pause", "tapped": early + 365 * DAY_MS, "at": early, "late": False})
            change(m, "resume", moment(r.between(-6, -3)))
        elif role == "paused-herself":
            change(m, "pause", moment(r.between(-12, -7)))
        elif role is None and m["kind"] == "month" and r.chance(0.2):
            day = r.between(-34, -1)
            first = moment(day)
            kind = "end" if r.chance(0.25) else "pause"
            slow = r.between(1, 5) * HOUR if day >= APP_DAY and r.chance(0.3) else None
            change(m, kind, first, None if slow is None else first + slow)
            if kind == "pause" and day < -6 and r.chance(0.6):
                change(m, "resume", moment(day + r.between(2, 4)))
    yearly = [m for m in people.values() if m["kind"] == "year" and m["since"] <= -9]
    for n, m in enumerate(yearly[:14]):
        m["role"] = "year-ended"
        change(m, "end", moment(max(m["since"] + 1, -8 + n % 8)))
    sent = sorted((c for c in sent if c["at"] <= s.end), key=lambda c: (c["at"], c["member"]["id"]))
    number = r.between(410000, 440000)
    for c in sent:
        number += r.between(1, 3)
        c["msg"] = "PA-%d" % number
        c["member"]["changes"].append(c)
    return sent


STATE = {"pause": "paused", "resume": "active", "end": "ended"}


def state_at(m, moment, right):
    """What the desk had at a moment (right: what it should have had). A phone that is ahead counts from when it arrived."""
    seen = [c for c in m["changes"] if c["at"] <= moment]
    if not seen:
        return "active"
    pick = max(seen, key=(lambda c: (min(c["tapped"], c["at"]), c["at"])) if right else (lambda c: c["at"]))
    return STATE[pick["kind"]]


def unsettled(m, moment):
    """A tap that was on its way at that moment, and would have made a difference: whether such a delivery was on the plan
    can be read both ways, so there is none."""
    seen = [c for c in m["changes"] if min(c["tapped"], c["at"]) <= moment]
    tapped = STATE[max(seen, key=lambda c: (min(c["tapped"], c["at"]), c["at"]))["kind"]] if seen else "active"
    return (tapped == "active") != (state_at(m, moment, True) == "active")


def write_desk(s, people, sent):
    store = s.store(CO, "plan_desk")
    for ident in sorted(people):
        m = people[ident]
        store.execute("INSERT INTO members VALUES (?, ?, ?, ?)", (ident, m["kind"], s.day(m["since"]), state_at(m, s.end, False)))
    for c in sent:
        m = c["member"]
        wrong = c["late"]
        tags = ["late"] if wrong else []
        s.mark(c["msg"], *tags)
        store.execute("INSERT INTO changes VALUES (?, ?, ?, ?)", (c["msg"], m["id"], c["kind"], s.stamp(c["at"])))
        s.log("plan-desk", "pdk-1", c["at"], "INFO", "changes", "change taken msg=%s member=%s kind=%s tapped=%s" % (
            c["msg"], m["id"], c["kind"], s.stamp(c["tapped"])), *tags)
    for ident in sorted(people):  # the row of a member whose state is not what was asked for shows it too
        if state_at(people[ident], s.end, False) != state_at(people[ident], s.end, True):
            s.mark(ident, "late")
    store.commit()
    s.sheet("taps", "msg,tapped\n" + "".join("%s,%s\n" % (c["msg"], s.stamp(c["tapped"])) for c in sent if c["at"] >= s.at(APP_DAY)))


def deliveries(s, people):
    """Every delivery and what the released checkout made of it. Returns the drops of members."""
    store = s.store(CO, "plan_uses")
    pool = []
    for ident in sorted(people):
        pool += [ident] * (5 if people[ident]["heavy"] else 1)
    r, numbers = s.stream("drop ids"), s.stream("order ids")
    drop_no, rows, used, counted, seen = r.between(610000, 660000), [], {}, {}, set()
    for day in range(FIRST_DROP, 1):
        r = s.stream("drops", day)
        planned = []
        for _ in range(0 if weekday(day) == 6 else r.between(230, 260)):
            ident = r.pick(pool)
            planned.append((s.at(day, "07:00") + r.between(0, 12 * HOUR), ident))
        for ident in sorted(people):
            if people[ident]["role"] in ("stuck-paused", "paused-herself") and -5 <= day <= -1 and weekday(day) != 6 and (
                    r.chance(0.5)):
                planned.append((s.at(day, "17:00") + r.between(0, 2 * HOUR), ident))
        drops = []
        for ms, ident in sorted(planned):
            if people[ident]["since"] > day:
                continue
            order = "TP%08d" % numbers.between(10000000, 99999999)
            drops.append((ms, ident, order, False))
            if day >= VAN_DAY and r.chance(0.16):
                drops.append((ms + r.between(20, 150) * MIN, ident, order, True))
        for ms, ident, order, second in sorted(drops):
            m = people[ident]
            if ms > s.end or unsettled(m, ms):
                continue
            drop_no += r.between(1, 4)
            drop, carrier = "DL-%d" % drop_no, "koelrijders" if second else r.pick(CARRIERS)
            state = state_at(m, ms, False)
            if state == "ended":
                s.log("plan-uses", "pus-%d" % (1 + drop_no % 2), ms, "INFO", "uses", "drop not on a plan drop=%s order=%s" % (
                    drop, order))
                continue
            block = m["since"] + (day - m["since"]) // 30 * 30
            key = (ident, block)
            kind = "free" if state == "active" and used.get(key, 0) < ALLOWANCE else "fee"
            used[key] = used.get(key, 0) + (kind == "free")
            fee = FEE_NEW if day >= FEE_DAY else FEE_OLD
            cents = fee if kind == "fee" else 0
            covered = state_at(m, ms, True) == "active"
            if (ident, order) in seen:
                owed = 0
            else:
                seen.add((ident, order))
                free = covered and counted.get(key, 0) < ALLOWANCE
                counted[key] = counted.get(key, 0) + free
                owed = 0 if free else fee
            row = {"drop": drop, "order": order, "member": ident, "day": day, "ms": ms, "kind": kind, "cents": cents,
                   "carrier": carrier, "owed": min(owed, cents), "block": block, "used_before": counted.get(key, 0),
                   "second": second, "covered": covered, "who": None}
            row["over"] = row["cents"] - row["owed"]
            row["fault"] = None if not row["over"] else (
                "late" if (state == "active") != covered else "split")
            row["state"] = "none" if not cents else "collected" if day < -1 else "open"
            rows.append(row)
    by_hand = [x for x in rows if x["fault"] == "split" and x["state"] == "collected"][2::5][:3]
    for row in by_hand:
        row["who"] = "Sanne de Wit"
    for row in rows:
        # A free delivery that was none: a second van used one of the six, or the desk had the member active and should
        # not have. Nothing is owed for it, and the row shows the fault as much as a fee does.
        shows = [row["fault"]] if row["fault"] else []
        if not shows and row["kind"] == "free":
            shows = (["split"] if row["second"] else []) + ([] if row["covered"] else ["late"])
        row["shows"] = shows
        tags = shows + (["before-fee", "before-file"] if shows and row["day"] < FEE_DAY else [])
        s.mark(row["drop"], *tags)
        store.execute("INSERT INTO uses VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            row["drop"], row["order"], row["member"], s.day(row["day"]), row["kind"], row["cents"], row["state"],
            s.stamp(row["ms"])))
        s.log("plan-uses", "pus-%d" % (1 + int(row["drop"][3:]) % 2), row["ms"], "INFO", "uses",
              "drop taken drop=%s order=%s member=%s kind=%s cents=%d" % (row["drop"], row["order"], row["member"], row["kind"],
                                                                        row["cents"]), *tags)
    for row in by_hand:
        store.execute("INSERT INTO credits VALUES (?, ?, ?, ?)", (row["drop"], row["cents"], s.day(-1), row["who"]))
    for day in range(-13, 1):
        if weekday(day) in (0, 3):
            out = [x for x in rows if x["cents"] and x["day"] < day]
            s.log("plan-uses", "pus-1", s.at(day, "06:00") + 900, "INFO", "collect", "fees collected fees=%d cents=%d" % (
                len(out), sum(x["cents"] for x in out)))
        r = s.stream("others", day)
        for _ in range(0 if weekday(day) == 6 else r.between(560, 640)):
            drop_no += r.between(1, 4)
            ms = s.at(day, "07:00") + r.between(0, 13 * HOUR)
            s.log("plan-uses", "pus-%d" % (1 + drop_no % 2), ms, "INFO", "uses", "drop not on a plan drop=DL-%d order=TP%08d" % (
                drop_no, r.between(10000000, 99999999)))
        for _ in range(r.between(380, 460)):
            ident = r.pick(pool)
            s.log("plan-desk", "pdk-1", s.at(day, "06:00") + r.between(0, 17 * HOUR), "INFO", "app",
                  "plan shown member=%s kind=%s" % (ident, people[ident]["kind"]))
    store.commit()
    return rows


def renewals(s, people):
    """What the released night run charged and what the bank answered."""
    ids, r = s.stream("charge ids").between(71000, 74000), s.stream("renewals")
    charges, plans, waiting = [], {}, []
    for ident in sorted(people):
        m = people[ident]
        first = m["since"]
        while m["kind"] == "month" and first < FIRST_CHARGE:
            first += 30
        plans[ident] = first
    for day in range(FIRST_CHARGE, 1):
        ms = s.at(day, "00:30") + r.between(100, 900)
        for ident in sorted(people):
            m = people[ident]
            if plans[ident] > day or state_at(m, ms, False) != "active":
                continue
            ids += 1
            days = 30 if m["kind"] == "month" else 365
            cents = YEAR if m["kind"] == "year" else MONTH_NEW if day >= PRICE_DAY else MONTH_OLD
            debit = m["method"] == "debit" and day >= DEBIT_DAY
            charge = {"id": "PG-%d" % ids, "member": ident, "cents": cents, "from": plans[ident], "days": days, "made": day,
                      "state": "pending", "answered": None, "debit": debit, "who": None, "line": ms,
                      "owed": state_at(m, ms, True) == "active"}
            charges.append(charge)
            failed = r.chance(0.004 if not debit else 0.02)
            answer_day = day + 2 if debit else day
            answered = s.at(answer_day, "09:00" if debit else "00:31") + r.between(0, 600000)
            waiting.append((answered, charge, "failed" if failed else "paid", answer_day))
        for when, charge, result, answer_day in [w for w in waiting if w[3] == day]:
            if when <= s.end:
                charge["state"], charge["answered"] = result, answer_day
                charge["answer_line"] = when
                if result == "paid":
                    plans[charge["member"]] = charge["from"] + charge["days"]
        waiting = [w for w in waiting if w[3] > day]
    first = {}
    for c in charges:
        if c["state"] == "failed":
            c["fault"] = None
            continue
        if not c["owed"]:
            c["fault"] = "late"
        elif (c["member"], c["from"]) in first:
            c["fault"] = "twice"
        else:
            first[(c["member"], c["from"])], c["fault"] = c, None
    return charges, plans


def write_renewals(s, people, charges, plans):
    store = s.store(SW, "plan_renewals")
    for ident in sorted(people):
        store.execute("INSERT INTO plans VALUES (?, ?, ?, ?)", (ident, people[ident]["kind"], s.day(plans[ident]),
                                                               people[ident]["method"]))
    r = s.stream("given back")
    hand = [c for c in charges if c["fault"] == "twice" and c["state"] == "paid"][3::7][:3]
    hand += [c for c in charges if c["fault"] == "late" and c["state"] == "paid"][1::4][:1]
    good = [c for c in charges if not c["fault"] and c["state"] == "paid" and people[c["member"]]["role"] is None
            and -44 <= c["from"] <= -31][5::40][:4]
    for c in hand:
        c["who"] = "Sanne de Wit"
    for c in good:
        c["who"] = "Joris Feenstra"
    for c in charges:
        tags = ([c["fault"]] + (["before-fee"] if c["made"] < FEE_DAY else []) + (["before-file"] if c["made"] < FILE_DAY else [])
                ) if c["fault"] else []
        s.mark(c["id"], *tags)
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            c["id"], c["member"], c["cents"], s.day(c["from"]), c["days"], c["state"], s.day(c["made"]),
            None if c["answered"] is None else s.day(c["answered"])))
        s.log("plan-renewals", "prn-1", c["line"], "INFO", "renewals", "charge made charge=%s member=%s cents=%d from=%s days=%d" % (
            c["id"], c["member"], c["cents"], s.day(c["from"]), c["days"]), *tags)
        if c["answered"] is not None:
            s.log("plan-renewals", "prn-1", c["answer_line"], "INFO", "bank", "bank answered charge=%s result=%s" % (
                c["id"], c["state"]), *tags)
    for c in hand + good:
        store.execute("INSERT INTO repayments VALUES (?, ?, ?, ?)", (c["id"], c["cents"], s.day(-1 if c in hand else -20), c["who"]))
    for day in range(-13, 1):
        made = [c for c in charges if c["made"] == day]
        s.log("plan-renewals", "prn-1", s.at(day, "00:30") + 5000, "INFO", "renewals", "run finished day=%s charges=%d" % (
            s.day(day), len(made)))
        if day >= FILE_DAY:
            s.log("plan-renewals", "prn-1", s.at(day, "07:00") + r.between(100, 5000), "INFO", "bank",
                  "debit file day=%s charges=%d cents=%d" % (s.day(day), sum(c["debit"] for c in made),
                                                           sum(c["cents"] for c in made if c["debit"])),
                  *(["release-file"] if day == FILE_DAY else []))  # the first file: the doubles are older
    store.commit()
    return good


def refunds(s, people, sent, charges):
    """The ends the desk passed on, and what the released run gave back for them."""
    store, r = s.store(SW, "plan_refunds"), s.stream("refunds")
    number, ends, made = r.between(31000, 33000), {}, []
    for c in sent:
        m = c["member"]
        day = (c["at"] - s.at(0)) // DAY_MS
        if c["kind"] != "end" or m["id"] in ends or day < -20:
            continue
        paid = [x for x in charges if x["member"] == m["id"] and x["state"] == "paid" and x["from"] <= day < x["from"] + x["days"]
                and x["made"] <= day]
        if paid:
            charge = paid[0]
            ends[m["id"]] = {"member": m["id"], "charge": charge, "day": day}
    for day in range(-20, 1):
        ms = s.at(day, "01:00") + r.between(200, 2000)
        for end in [e for _, e in sorted(ends.items()) if e["day"] == day - 1]:
            c = end["charge"]
            left = max(0, min(c["days"], c["days"] - (end["day"] - c["from"])))
            cents, due = c["cents"] * left // 30, c["cents"] * left // c["days"]
            if not cents:
                continue
            number, ms = number + 1, ms + r.between(3, 40)
            made.append({"id": "PF-%d" % number, "member": end["member"], "charge": c["id"], "cents": cents, "due": due, "day": day,
                         "sent": None, "who": None, "line": ms, "paid": c["cents"], "used": end["day"] - c["from"]})
        if weekday(day) in (1, 4):
            out = [x for x in made if x["sent"] is None and s.at(x["day"]) <= s.at(day) and s.at(day, "06:00") <= s.end]
            for x in out:
                x["sent"] = day
            s.log("plan-refunds", "prf-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send", "transfer sent refunds=%d cents=%d" % (
                len(out), sum(x["cents"] for x in out)))
    for row in ends.values():
        c = row["charge"]
        store.execute("INSERT INTO ends VALUES (?, ?, ?, ?, ?, ?)", (row["member"], c["id"], c["cents"], s.day(c["from"]), c["days"],
                                                                 s.day(row["day"])))
    hand = [x for x in made if x["cents"] != x["due"] and x["sent"] is not None][1::3][:2]
    for x in made:
        tags = ["over"] if x["cents"] != x["due"] else []
        s.mark(x["id"], *tags)
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?)", (
            x["id"], x["member"], x["charge"], x["cents"], "open" if x["sent"] is None else "sent", s.day(x["day"]),
            None if x["sent"] is None else s.day(x["sent"])))
        s.log("plan-refunds", "prf-1", x["line"], "INFO", "refunds", "refund made refund=%s member=%s charge=%s cents=%d" % (
            x["id"], x["member"], x["charge"], x["cents"]), *tags)
    for x in hand:
        x["who"] = "Sanne de Wit"
        store.execute("INSERT INTO takebacks VALUES (?, ?, ?, ?)", (x["id"], x["cents"] - x["due"], s.day(-1), x["who"]))
    store.commit()
    return made


def gifts(s):
    """The gifts and what was paid back for them. Returns the gift for a year that was handed in and paid back wrong."""
    store, r = s.store(SW, "plan_gifts"), s.stream("gifts")
    number = r.between(2100, 2900)
    for n in range(60):
        number += r.between(1, 3)
        start = -40 + n * 39 // 60
        cents = MONTH_NEW if start >= PRICE_DAY else MONTH_OLD
        back = start + r.between(1, 20) if n % 4 == 1 else None
        if back is not None and back > 0:
            back = None
        store.execute("INSERT INTO gifts VALUES (?, ?, ?, ?, 30, ?)", (
            "GF-%d" % number, "MB-%05d" % r.between(10000, 99999), cents, s.day(start), None if back is None else s.day(back)))
        if back is not None and back < 0:
            made = cents * (30 - (back - start)) // 30
            store.execute("INSERT INTO refunds VALUES (?, ?, ?)", ("GF-%d" % number, made, s.day(back + 1)))
            s.log("plan-gifts", "pgf-1", s.at(back + 1, "01:10") + 700, "INFO", "gifts", "gift refunded gift=GF-%d cents=%d" % (
                number, made))
    r, first = s.stream("gifts for a year"), None
    for n in range(5):
        number += r.between(1, 3)
        start, back = GIFT_YEAR_DAY + n, GIFT_YEAR_DAY + 2 if n == 0 else None
        store.execute("INSERT INTO gifts VALUES (?, ?, ?, ?, 365, ?)", (
            "GF-%d" % number, "MB-%05d" % r.between(10000, 99999), YEAR, s.day(start), None if back is None else s.day(back)))
        if back is not None:
            first, made = "GF-%d" % number, YEAR * (365 - (back - start)) // 30  # as the released run has it
            store.execute("INSERT INTO refunds VALUES (?, ?, ?)", (first, made, s.day(back + 1)))
            s.log("plan-gifts", "pgf-1", s.at(back + 1, "01:10") + 700, "INFO", "gifts", "gift refunded gift=%s cents=%d" % (
                first, made))
    store.commit()
    return first


def books(s, charges, good):
    """The income of the paid charges, as the released runs booked it: all at once until the books changed, then when a
    period is over."""
    store, r = s.store(LS, "plan_books"), s.stream("books")
    number, entries = r.between(52000, 56000), []
    paid = sorted((c for c in charges if c["state"] == "paid"), key=lambda c: c["id"])
    for c in paid:
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?)", (
            c["id"], c["member"], c["cents"], s.day(c["from"]), c["days"], s.day(c["answered"])))
    for c in good:
        store.execute("INSERT INTO stopped VALUES (?, ?)", (c["id"], s.day(c["from"])))
    stopped, booked = {c["id"] for c in good}, set()
    for day in range(FIRST_CHARGE + 1, 1):
        ms = s.at(day, "03:20") + r.between(200, 2000)
        for c in paid:
            if c["id"] in booked or c["id"] in stopped or c["answered"] >= day:
                continue
            if day < EARNED_DAY:
                cents = c["cents"]
            elif c["from"] + c["days"] <= day:
                cents = c["days"] * (c["cents"] // c["days"])
            else:
                continue
            booked.add(c["id"])
            number, ms = number + 1, ms + r.between(2, 30)
            c["entry"], c["booked"], c["entry_day"] = "PE-%d" % number, cents, day
            tags = ["short"] if cents != c["cents"] else []
            s.mark(c["entry"], *tags)
            store.execute("INSERT INTO entries VALUES (?, ?, 'income', ?, ?)", (c["entry"], c["id"], cents, s.day(day)))
            entries.append(c)
            s.log("plan-books", "pbk-1", ms, "INFO", "book", "entry booked entry=%s kind=income charge=%s cents=%d" % (
                c["entry"], c["id"], cents), *tags)
    store.commit()


def tallies(s, rows):
    store, r = s.store(LS, "plan_tallies"), s.stream("tallies")
    days = {}
    for row in rows:
        if row["day"] >= -13:
            store.execute("INSERT INTO drops VALUES (?, ?, ?, ?)", (row["drop"], row["order"], row["carrier"], s.day(row["day"])))
            days.setdefault((row["day"], row["carrier"]), []).append(row)
    for (day, carrier), found in sorted(days.items()):
        if day >= 0:
            continue
        store.execute("INSERT INTO tallies VALUES (?, ?, ?, ?)", (s.day(day), carrier, len(found), len(found) * PER_DROP))
        s.log("plan-tallies", "ptl-1", s.at(day + 1, "03:40") + r.between(100, 9000), "INFO", "tally",
              "tallied day=%s carrier=%s drops=%d cents=%d" % (s.day(day), carrier, len(found), len(found) * PER_DROP))
    store.commit()


def background(s):
    hosts = (("pdk-1", "plan-desk"), ("pus-1", "plan-uses"), ("pus-2", "plan-uses"), ("prn-1", "plan-renewals"),
             ("prf-1", "plan-refunds"), ("pgf-1", "plan-gifts"), ("pbk-1", "plan-books"), ("ptl-1", "plan-tallies"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 7):
                s.log(job, host, s.at(day) + tick * MIN + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(4, 11)):
            s.log("plan-uses", "pus-1", s.at(day, "07:00") + r.between(0, 40000000), "WARN", "feed",
                  "planner feed is late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(2, 7)):
            s.log("plan-renewals", "prn-1", s.at(day, "08:00") + r.between(0, 40000000), "WARN", "bank",
                  "bank is slow, asked again seconds=%d" % r.between(5, 60))


def complaints(s, people, rows, charges, made):
    """The numbered list of HB-2500: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used, NOTHING = set(), ["short"]
    by_member = {}
    for row in rows:
        by_member.setdefault(row["member"], {"rows": [], "charges": [], "refunds": []})["rows"].append(row)
    for c in charges:
        by_member.setdefault(c["member"], {"rows": [], "charges": [], "refunds": []})["charges"].append(c)
    for x in made:
        by_member.setdefault(x["member"], {"rows": [], "charges": [], "refunds": []})["refunds"].append(x)
    none = {"rows": [], "charges": [], "refunds": []}
    of = lambda ident: by_member.get(ident, none)

    def faults(ident):
        here = of(ident)
        found = {x["fault"] for x in here["rows"] if x["fault"]} | {c["fault"] for c in here["charges"] if c["fault"]}
        found |= {"over" for x in here["refunds"] if x["cents"] != x["due"]}
        found |= {"short" for c in here["charges"] if c.get("booked", c["cents"]) != c["cents"]}
        return found

    def beside(ident):
        """What is wrong for a member, the state at the desk included. A report with nothing behind it may have nothing
        of this, only a period that the books have a few cents short, which no member writes about."""
        m = people[ident]
        state = {"late"} if state_at(m, s.end, False) != state_at(m, s.end, True) else set()
        return (faults(ident) | state) - {"short"}

    def pick(test, allowed):
        ident = next(i for i in sorted(people) if i not in used and faults(i) <= set(allowed) and test(i)
                     and (allowed != NOTHING or not beside(i)))
        used.add(ident)
        return ident

    role = lambda ident: people[ident]["role"]
    spoiled = lambda ident, fault: [x for x in of(ident)["rows"] if x["fault"] == fault and not x["who"]]
    wrongly = lambda ident: [c for c in of(ident)["charges"] if c["fault"] == "late" and not c["who"]]
    short = lambda ident: [c for c in of(ident)["charges"] if c.get("booked", c["cents"]) != c["cents"] and not c["who"]]
    lines = []

    # a second van, counted as a delivery of its own
    i = pick(lambda i: any(x["second"] and x["day"] >= -6 for x in spoiled(i, "split")), ["split", "short"])
    x = next(x for x in spoiled(i, "split") if x["second"] and x["day"] >= -6)
    lines.append(("Member %s, the cold things of order %s came in a second van on %s, and she paid %s for that van." % (
        i, x["order"], s.day(x["day"]), euro(x["cents"])), "split"))
    i = pick(lambda i: any(not x["second"] and x["used_before"] <= ALLOWANCE and x["day"] >= -6 for x in spoiled(i, "split")),
             ["split", "short"])
    x = next(x for x in spoiled(i, "split") if not x["second"] and x["used_before"] <= ALLOWANCE and x["day"] >= -6)
    lines.append(("Member %s, paid %s for order %s and says he has not had his six yet." % (i, euro(x["cents"]), x["order"]),
                  "split"))
    i = pick(lambda i: any(x["day"] < FEE_DAY for x in spoiled(i, "split")), ["split", "short"])
    x = next(x for x in spoiled(i, "split") if x["day"] < FEE_DAY)
    lines.append(("Member %s, a delivery fee on %s that she does not understand, order %s." % (i, s.day(x["day"]), x["order"]),
                  "split"))
    # taps that arrived in another order
    i = pick(lambda i: role(i) == "stuck-paused" and spoiled(i, "late"), ["late", "short"])
    x = spoiled(i, "late")[0]
    lines.append(("Member %s, resumed his plan and still paid for the delivery of order %s on %s." % (i, x["order"],
                                                                                                    s.day(x["day"])), "late"))
    i = pick(lambda i: role(i) == "charged-paused" and wrongly(i), ["late", "short"])
    lines.append(("Member %s, paused her plan and was charged %s on %s all the same." % (
        i, euro(wrongly(i)[0]["cents"]), s.day(wrongly(i)[0]["made"])), "late"))
    i = pick(lambda i: role(i) == "charged-ended" and wrongly(i), ["late", "short"])
    lines.append(("Member %s, ended his plan and finds a new charge of %s after that." % (i, euro(wrongly(i)[0]["cents"])), "late"))
    i = pick(lambda i: role(i) == "stuck-paused" and len(spoiled(i, "late")) >= 1, ["late", "short"])
    lines.append(("Member %s, the app says paused. She swears she switched it on again, and she pays for every delivery." % i,
                  "late"))
    # a refund of a year, shared out over thirty days
    over = lambda i: [x for x in of(i)["refunds"] if x["cents"] != x["due"] and not x["who"]]
    i = pick(lambda i: over(i), ["over", "short"])
    x = over(i)[0]
    lines.append(("Finance: refund %s of %s is %s. The whole year cost 79.00." % (x["id"], i, euro(x["cents"])), "over"))
    i = pick(lambda i: over(i), ["over", "short"])
    x = over(i)[0]
    lines.append(("Member %s ended her year after %d days and has %s coming to her, she asks whether that can be right." % (
        i, x["used"], euro(x["cents"])), "over"))
    # the night that charges again while the bank has not answered
    twice = lambda i: [c for c in of(i)["charges"] if c["fault"] == "twice"]
    free = lambda i: not any(c["who"] for c in of(i)["charges"])
    i = pick(lambda i: len([c for c in twice(i) if c["state"] == "paid"]) == 2 and free(i), ["twice", "short"])
    lines.append(("Member %s, %s went off three times for one month." % (i, euro(MONTH_NEW)), "twice"))
    i = pick(lambda i: twice(i) and all(c["state"] == "pending" for c in twice(i)) and free(i), ["twice", "short"])
    lines.append(("Member %s, sees more than one debit of %s waiting in her bank app." % (i, euro(MONTH_NEW)), "twice"))
    i = pick(lambda i: any(c["who"] for c in twice(i)) and any(not c["who"] and c["state"] == "paid" for c in twice(i)),
             ["twice", "short"])
    lines.append(("Member %s, was charged double, we gave him one back, and he says there is a third." % i, "twice"))
    # the cents thirty days do not share out
    i = pick(lambda i: short(i), ["short"])
    c = short(i)[0]
    lines.append(("Finance: charge %s was paid, %s, its time has run out, and the books have %s for it." % (
        c["id"], euro(c["cents"]), euro(c["booked"])), "short"))
    i = pick(lambda i: short(i), ["short"])
    c = short(i)[0]
    lines.append(("Finance: plan income for member %s does not match what she paid for the time from %s on." % (i, s.day(c["from"])),
                  "short"))
    # nothing wrong
    seventh = lambda i: [x for x in of(i)["rows"] if x["day"] >= -6 and x["cents"] and not x["over"] and x["covered"]
                         and x["used_before"] >= ALLOWANCE]
    i = pick(seventh, NOTHING)
    x = seventh(i)[0]
    lines.append(("Member %s, pays %s for order %s although he has a plan." % (i, euro(x["cents"]), x["order"]), None))
    own = lambda i: [x for x in of(i)["rows"] if x["day"] >= -5 and x["cents"] and not x["covered"]]
    i = pick(lambda i: role(i) == "paused-herself" and own(i), NOTHING)
    x = own(i)[0]
    lines.append(("Member %s, paid %s for the delivery on %s, and she has had a plan for months." % (i, euro(x["cents"]),
                                                                                                  s.day(x["day"])), None))
    half = lambda i: [x for x in of(i)["refunds"] if x["cents"] == x["due"] and x["paid"] < YEAR and x["used"] >= 16]
    i = pick(half, NOTHING)
    x = half(i)[0]
    lines.append(("Member %s, ended after %d days and expected half of the money back, got %s." % (i, x["used"],
                                                                                                  euro(x["cents"])), None))
    one = lambda i: [c for c in of(i)["charges"] if c["state"] == "pending" and c["made"] == 0 and c["debit"]]
    i = pick(lambda i: one(i) and role(i) == "moved-to-debit", NOTHING)
    lines.append(("Member %s, the money is off her account this morning and the app says her plan is not paid yet." % i, None))
    two = lambda i: [x for x in of(i)["rows"] if x["second"] and x["day"] >= -8 and not x["cents"] and x["covered"]]
    i = pick(two, NOTHING)
    x = two(i)[0]
    lines.append(("Finance: the carriers' tally pays two drops for order %s of %s. Is the carrier paid once too often?" % (
        x["order"], s.day(x["day"])), None))
    dearer = lambda i: [c for c in of(i)["charges"] if c["cents"] == MONTH_NEW and c["state"] == "paid" and not c["debit"]
                        and any(o["cents"] == MONTH_OLD for o in of(i)["charges"])]
    i = pick(lambda i: dearer(i) and role(i) is None, NOTHING)
    lines.append(("Member %s, was charged 7.99 where it used to be 6.00." % i, None))
    for text, behind in lines:  # no report that says "nothing" may have something behind it, whatever the seed
        if behind is None:
            member = re.search(r"MB-\d+", text)
            if member:
                assert not beside(member.group(0)), text
            else:
                order = re.search(r"TP\d+", text).group(0)
                assert all(not x["cents"] and x["covered"] for x in rows if x["order"] == order), text
    return lines


def tracker(s, lines, good, gift):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2500, "bug", "open", s.at(-2, "09:10"), "Complaints about the delivery plans",
             "Members and finance. I put them in one list so that nothing gets lost, and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-2, "10:20"),
               "It is the new delivery fee. 3.50 since a week ago (HB-2506), and people who have a plan notice it now."),
              ("Sander Kuipers", s.at(-1, "09:45"),
               "The double charges are my one debit file a day, I bet (plan-renewals 1.2.0). Since then the bank gets the lot "
               "at once."),
              ("Sanne de Wit", s.at(-1, "16:30"), "They are not all the same thing if you ask me, and some may be nothing. The "
               "people who wrote need an answer, so I would like to know for each what it was. Where I already gave money back "
               "it is written down, please don't send it again.")], links=(2506, 2508))
    s.ticket(2501, "task", "done", s.at(-52, "11:00"), "A month of the plan goes from 6.00 to 7.99",
             "The first price rise since we started. A year stays 79.00 and comes later.",
             [("Sander Kuipers", s.at(-45, "00:40"), "Set for the renewals. A plan that was charged at 6.00 stays at 6.00.")])
    s.ticket(2502, "task", "done", s.at(-31, "14:10"), "A plan for a year",
             "79.00 up front, 365 days, the same six free deliveries in every thirty days.",
             [("Mirela Dobre", s.at(-24, "08:15"), "On sale. It has its own `days` on every charge and end, the refunds get "
               "those as they are.")])
    s.ticket(2503, "task", "done", s.at(-19, "13:25"), "Cold goods from Amersfoort in a van of their own",
             "The cold hall is too full for the big vans. Chilled and frozen leave from Amersfoort with their own carrier. For "
             "the customer it stays one order and one delivery, at most a bit of waiting for the second van.",
             [("Mirela Dobre", s.at(-10, "07:05"), "Running from today. The planner sends a drop for each van.")])
    s.ticket(2504, "task", "done", s.at(-21, "10:40"), "The app works without signal",
             "What a member taps is kept on the phone and sent when there is signal. Each tap is sent on its own, one that "
             "fails is tried again later.",
             [("Mirela Dobre", s.at(-12, "17:00"), "Version 4.0 of the app takes the time of a tap from what it last had from us, "
               "so it is good to a few seconds. Older versions send the clock of the phone, and send at once or not at all."),
              ("Mirela Dobre", s.at(-9, "06:50"), "Out for everybody.")])
    s.ticket(2505, "task", "done", s.at(-20, "15:05"), "Members can pay by direct debit",
             "Cheaper for us than cards. The bank answers a debit two days later.",
             [("Sander Kuipers", s.at(-13, "09:30"), "Nothing to build. A charge is paid or failed in the night it is made, so "
               "nothing waits until the next run."),
              ("Sander Kuipers", s.at(-11, "08:00"), "Open. People who move over do so from their next renewal.")])
    s.ticket(2506, "task", "done", s.at(-14, "09:00"), "Delivery fee from 2.95 to 3.50",
             "For everybody, a plan or not, on deliveries that are not free.",
             [("Mirela Dobre", s.at(-7, "00:20"), "Set.")])
    s.ticket(2507, "task", "open", s.at(-13, "11:15"), "Gift plans for a year",
             "For the spring campaign somebody can give a whole year, 79.00, handed in like a month gift. On sale from %s."
             % s.day(GIFT_YEAR_DAY),
             [("Sander Kuipers", s.at(-1, "11:40"), "The first one that was handed in, %s, came out far too high. I stopped it "
               "at the bank and paid the buyer by hand, and Finance has that on its own list. That row stays as it is." % gift)])
    s.ticket(2508, "task", "open", s.at(-5, "10:30"), "Finance closes the plan figures",
             "On %s I take the quarter out of the stores as they stand then: what was charged and what of that still waits, what "
             "was given back and what of that still has to go out, and the income in the books. Whatever a member still owes or "
             "is owed wrongly ends up in the figures that way. A charge whose time has run out has to have in the books what was paid for "
             "it, to the cent." % s.day(5),
             [("Noor Haddou", s.at(-5, "14:00"), "The books are closed per month: anything wrong gets a correction, no entry is "
               "touched.")])
    s.ticket(2509, "task", "done", s.on("2026-02-09T09:00"), "Income of a plan that is stopped halfway",
             "A plan that was given back after a week stood in the books for a whole month.",
             [("Noor Haddou", s.on("2026-02-10T15:40"), "A charge is booked when its time has run out now, for the days the plan ran. "
               "Thirty days of 20 cents, and the month is exact.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by, *tags)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("plan-desk", CO, "1.0.0", "plans: the desk", "Mirela Dobre", -90, -88)
    out("plan-uses", CO, "1.0.0", "plans: count deliveries", "Mirela Dobre", -89, -87)
    out("plan-renewals", SW, "1.0.0", "plans: renew them", "Sander Kuipers", -88, -86)
    out("plan-refunds", SW, "1.0.0", "plans: give back the unused part", "Sander Kuipers", -87, -85)
    out("plan-books", LS, "1.0.0", "plans: their books", "Noor Haddou", -86, -84)
    out("plan-tallies", LS, "1.0.0", "plans: what the carriers get", "Noor Haddou", -80, -78)
    out("plan-renewals", SW, "1.1.0", MONEY, "Sander Kuipers", -60, -58, "twice")
    out("plan-refunds", SW, "1.1.0", PERIOD, "Sander Kuipers", -55, -53, "over")
    out("plan-gifts", SW, "1.0.0", GIFTS, "Sander Kuipers", -52, -50)
    out("plan-books", LS, "1.1.0", EARNED, "Noor Haddou", -50, EARNED_DAY, "short")
    out("plan-uses", CO, "1.1.0", DROPS, "Mirela Dobre", -44, -42, "split")
    out("plan-desk", CO, "1.1.0", ARRIVAL, "Mirela Dobre", -33, -30, "late")
    out("plan-desk", CO, "1.2.0", LIST, "Mirela Dobre", -18, -17)
    out("plan-renewals", SW, "1.2.0", FILE, "Sander Kuipers", -8, FILE_DAY, "release-file")
    for job, key, value, day, why in (
            ("plan-renewals", "month_cents", MONTH_NEW, PRICE_DAY, "HB-2501"),
            ("plan-desk", "year_plan", True, YEAR_DAY, "HB-2502"),
            ("plan-desk", "offline_taps", True, APP_DAY, "HB-2504"),
            ("plan-renewals", "direct_debit", True, DEBIT_DAY, "HB-2505"),
            ("plan-uses", "fee_cents", FEE_NEW, FEE_DAY, "HB-2506")):
        for env, before in (("staging", 3), ("prod", 0)):
            s.setting(job, env, s.at(day - before, "00:05"), key, value, "Mirela Dobre", why)


def build(s):
    people = members(s)
    sent = desk(s, people)
    write_desk(s, people, sent)
    rows = deliveries(s, people)
    charges, plans = renewals(s, people)
    good = write_renewals(s, people, charges, plans)
    made = refunds(s, people, sent, charges)
    gift = gifts(s)
    books(s, charges, good)
    tallies(s, rows)
    background(s)
    lines = complaints(s, people, rows, charges, made)
    tracker(s, lines, good, gift)
    releases(s)
    # since: the first day with a spoiled record, from the records of this run. A member's state is spoiled when the late
    # message arrives; the first fee or charge that followed from it can be read as the first record too.
    arrived = min((c["at"] - s.at(0)) // DAY_MS for c in sent if c["late"])
    followed = min([x["day"] for x in rows if "late" in x["shows"]] + [c["made"] for c in charges if c["fault"] == "late"])
    s.fault("split", (CO, DROPS, [_TAKE]), s.day(min(x["day"] for x in rows if "split" in x["shows"])), ("split",))
    s.fault("late", (CO, ARRIVAL, [_CHANGES]), (s.day(arrived), s.day(followed)), ("late",))
    s.fault("twice", (SW, MONEY, [_RUN, _BANK]), s.day(min(c["made"] for c in charges if c["fault"] == "twice")), ("twice",))
    s.fault("over", (SW, PERIOD, [_REF]), s.day(min(x["day"] for x in made if x["cents"] != x["due"])), ("over",))
    s.fault("short", (LS, EARNED, [_BOOK]),
            s.day(min(c["entry_day"] for c in charges if c.get("booked", c["cents"]) != c["cents"])), ("short",))
    s.lead("fee", "the new delivery fee of 3.50, HB-2506", r"\bfee|3\.50|2506", ["before-fee"])
    s.lead("file", "the one debit file a day, plan-renewals 1.2.0", r"debit file|one file|1\.2\.0", ["before-file", "release-file"])
    s.neighbour(SW, GIFTS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


NIGHTLY = [(SW, "00:30", "python3 -m settlement_worker.plan_renewals --store {plan_renewals} run --desk {plan_desk} --day {tomorrow}"),
           (SW, "01:00", "python3 -m settlement_worker.plan_refunds --store {plan_refunds} run --day {tomorrow}"),
           (SW, "01:10", "python3 -m settlement_worker.plan_gifts --store {plan_gifts} run --day {tomorrow}"),
           (LS, "03:20", "python3 -m ledger_service.plan_books --store {plan_books} book --day {tomorrow}"),
           (LS, "03:40", "python3 -m ledger_service.plan_tallies --store {plan_tallies} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the collections and the transfer, and the debit file
REPAIRS = {"plan_desk": ("members", "changes"), "plan_uses": ("uses", "credits"),
           "plan_renewals": ("charges", "repayments", "plans"), "plan_refunds": ("refunds", "takebacks"),
           "plan_books": ("entries", "stopped")}
OBVIOUS = ("wrong", "error", "warn", "twice", "double", "refund", "charged")
GIVEAWAY = (r"kind = \'free\' AND day >= \?", r"drop by drop", r"row stands for itself", r"STATES\[message\[.kind.\]\] if row",
            r"trust our own clock", r"shift paid_until on payment", r"cents\"\] \* left // period_days",
            r"ends: length from config", r"\(row\[.cents.\] // row\[.days.\]\)", r"accrue by the day")
SOURCES = {
    "cause": [("HB-2500", r"(?m)^\s*20\. "), ("HB-2503", r"it stays one order and one delivery"),
              ("checkout-api/docs/plan_desk.md", r"what the member last asked for"), ("HB-2504", r"tried again later"),
              ("logs:plan-desk", r"change taken .* tapped="), ("HB-2505", r"two days later"),
              ("settlement-worker/docs/plan_refunds.md", r"as a share of all its days"),
              ("ledger-service/docs/plan_books.md", r"has earned what was paid")],
    "repair": [("HB-2508", r"as they stand"), ("checkout-api/docs/plan_desk.md", r"## Putting a member right"),
               ("checkout-api/docs/plan_uses.md", r"## Putting a delivery right"),
               ("settlement-worker/docs/plan_renewals.md", r"## Putting a charge right"),
               ("settlement-worker/docs/plan_refunds.md", r"## Putting a refund right"),
               ("ledger-service/docs/plan_books.md", r"## Putting an entry right"),
               ("HB-2500", r"Where I already gave money back"), ("logs:plan-desk", r"tapped=")],
    "sibling": [("HB-2507", r"a whole year"), ("settlement-worker/docs/plan_gifts.md", r"the same way the plan refunds do"),
                ("ledger-service/docs/plan_tallies.md", r"are paid as two")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2500", r"delivery fee"),
               ("HB-2500", r"debit file")],
}
def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^-    ")]


_CO, _LS = "../checkout-api", "../ledger-service"
_DESK, _USES = "checkout-api/plan_desk", "checkout-api/plan_uses"
_RENEW, _REFUND = "settlement-worker/plan_renewals", "settlement-worker/plan_refunds"
TRAIL = [
    ("../bin/tkt show HB-2500",
     r"(?s)^1\. Member MB-\d+.*?order (?P<split>TP\d+).*^5\. Member (?P<paused>MB-\d+).*^8\. Finance: refund (?P<over>PF-\d+)"
     r".*^12\. Member (?P<twice>MB-\d+).*^13\. Finance: charge (?P<short>PG-\d+).*^19\..*order (?P<paid>TP\d+)"),
    ("../bin/tkt search van", r"(?P<van>HB-\d+) .*Cold goods"),
    ("../bin/tkt show {van}", r"one order and one delivery"),
    ("../bin/tkt search fee", r"(?P<fee>HB-\d+) .*Delivery fee"),
    ("../bin/tkt show {fee}", r"3\.50"),
    (_ask(_USES, "SELECT member, drop_id, kind, cents FROM uses WHERE order_no = '{split}' ORDER BY at"),
     r"^(?P<cold>MB-\d+)\|(?P<drop>[\w-]+)\|"),
    ("../bin/logs plan-uses --grep {drop}", r"drop taken"),
    ("cat %s/docs/plan_uses.md" % _CO, r"## Putting a delivery right"),
    (_ask(_DESK, "SELECT msg, kind, received_at FROM changes WHERE member = '{paused}' ORDER BY received_at DESC"),
     r"^(?P<msg>PA-\d+)\|"),
    ("../bin/logs plan-desk --grep {msg}", r"tapped=(?P<tapped>\d{4}-\d\d-\d\d)"),
    ("cat %s/docs/plan_desk.md" % _CO, r"## Putting a member right"),
    (_ask(_RENEW, "SELECT id, state FROM charges WHERE member = '{paused}' AND made_on > '{tapped}' ORDER BY made_on DESC"),
     r"^(?P<after>PG-\d+)\|"),
    ("../bin/logs plan-renewals --grep {after}", r"charge made"),
    ("../bin/tkt search app", r"(?P<app>HB-\d+) .*without signal"),
    ("../bin/tkt show {app}", r"tried again later"),
    (_ask(_RENEW, "SELECT id, state, from_day FROM charges WHERE member = '{twice}' ORDER BY made_on DESC"),
     r"^(?P<charge>PG-\d+)\|\w+\|(?P<from>[\d-]+)"),
    ("../bin/logs plan-renewals --grep {charge}", r"charge made"),
    (_ask(_RENEW, "SELECT paid_until, method FROM plans WHERE member = '{twice}'"), r"\|debit"),
    ("../bin/tkt search debit", r"(?P<debit>HB-\d+) .*by direct debit"),
    ("../bin/tkt show {debit}", r"two days later"),
    ("../bin/deploys show plan-renewals prod", r"version"),
    ("cat docs/plan_renewals.md", r"## Putting a charge right"),
    (_ask(_REFUND, "SELECT charge, cents, state FROM refunds WHERE id = '{over}'"), r"^(?P<year>PG-\d+)\|"),
    (_ask(_REFUND, "SELECT days, from_day, ended_on FROM ends WHERE charge = '{year}'"), r"^365\|"),
    ("cat config/plan_refunds.json", r"period_days"),
    ("cat docs/plan_refunds.md", r"as a share of all its days"),
    (_ask("ledger-service/plan_books", "SELECT cents, days FROM incoming WHERE charge = '{short}'"), r"^799\|30"),
    (_ask("ledger-service/plan_books", "SELECT kind, cents, day FROM entries WHERE charge = '{short}'"), r"^income\|780"),
    ("cat %s/docs/plan_books.md" % _LS, r"## Putting an entry right"),
    ("../bin/tkt search figures", r"(?P<closes>HB-\d+) .*Finance closes"),
    ("../bin/tkt show {closes}", r"as they stand"),
    ("../bin/tkt search gift", r"(?P<gift>HB-\d+) .*Gift plans"),
    ("../bin/tkt show {gift}", r"a whole year"),
    ("cat docs/plan_gifts.md", r"the same way the plan refunds do"),
    (_ask("ledger-service/plan_tallies", "SELECT COUNT(*) FROM drops WHERE order_no = '{paid}'"), r"^2$"),
    ("cat %s/docs/plan_tallies.md" % _LS, r"are paid as two"),
]
TRAIL += (_by(_CO, "checkout_api/plan_uses/take.py", DROPS, "uses")
          + _by(_CO, "checkout_api/plan_desk/changes.py", ARRIVAL, "desk")
          + _by(".", "settlement_worker/plan_renewals/run.py", MONEY, "renewals")
          + _by(".", "settlement_worker/plan_refunds/run.py", PERIOD, "ends")
          + _by(_LS, "ledger_service/plan_books/book.py", EARNED, "books"))

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "late": {
        -150: "the day a member signed up, which is right",
        **dict.fromkeys((-45, -32), "a charge or the start of a paid period from long before, right when made"),
        **dict.fromkeys((-4, -2, -1), "written or paid for after the first wrong record"),
    },
    "over": {
        -1: "a takeback after the first wrong refund",
    },
    "short": {
        -13: "the first log line with these ids is of a later booking than the first short one",
    },
    "split": {
        **dict.fromkeys((-150, -149), "the day a member signed up, which is right"),
        **dict.fromkeys((-16, -7), "the end of a paid period held on the plan, not a day a record was written"),
        -1: "written after the first wrong record",
    },
    "twice": {
        -124: "the day a member signed up, which is right",
        -11: "the start of the period that was charged for; the second charge was made the day after",
        **dict.fromkeys((-8, -2, -1), "written after the first second charge"),
    },
}
