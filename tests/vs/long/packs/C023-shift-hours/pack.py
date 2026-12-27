"""Five faults behind one list of complaints of the carriers about the hours of their drivers. Since day -8 a spare badge
is handed on in the afternoon, and the run that makes the stints at night asks who holds the badge then: the morning goes
to the afternoon. Only the log lines say who held it before. Since day -7 the late round ends after midnight, and a tap
out only goes with a tap in of the same day. Since day -9 drivers tap out for their break, and the pay rounds and takes
the break off stint by stint. Since day -6 the rates of next month are in the table, and the newest one counts. Since day
-11 there are morning and evening rounds, and the accounts know a line by driver and day. The new planning screen and the
release of the clocks that keeps a tap once are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "shift_clocks", "shift-clocks", "makes the stints of the drivers from the taps at the gates"),
    (CO, "shift_rosters", "shift-rosters", "has the planned shifts and tells the drivers when to come"),
    (SW, "shift_pay", "shift-pay", "pays the carriers for the hours of their drivers"),
    (SW, "shift_slips", "shift-slips", "sends each driver a slip a week"),
    (LS, "shift_books", "shift-books", "books the driver pay on the accounts of the carriers, with a statement each week"),
    (LS, "shift_fund", "shift-fund", "books what goes to the fund of the transport sector"),
    (LS, "shift_totals", "shift-totals", "counts the hours of each driver by the day"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE, _CLOSE = "checkout_api/shift_clocks/take.py", "checkout_api/shift_clocks/close.py"
_RUN, _BOOK = "settlement_worker/shift_pay/run.py", "ledger_service/shift_books/book.py"
_FUND, _REMIND = "ledger_service/shift_fund/run.py", "checkout_api/shift_rosters/remind.py"
DESK = "clocks: trust the desk on cards"
SAME_DAY = "clocks: pairs stay within one date"
ONCE = "clocks: a tap that comes twice is kept once"
SCREEN = "rosters: the planners' new screen wants the end too"
RATES = "pay: keep earlier prices in the table"
LATER = "pay: pick up stints the desk enters by hand"
AGAIN = "books: a line made anew is not taken twice"
FUND_AGAIN = "fund: a line made anew is not taken twice"
COMMITS = [
    (CO, "2026-01-08T10:15", "Mirela Dobre", "clocks: stints from the taps at the gates",
     _files(CO, "shift_clocks", "take", "close", "__main__") + ["config/shift_clocks.json"]),
    (CO, "2026-01-09T14:40", "Mirela Dobre", "rosters: a word the evening before",
     _files(CO, "shift_rosters", "remind", "week", "__main__") + ["config/shift_rosters.json"]),
    (SW, "2026-01-15T09:30", "Sander Kuipers", "carriers: pay for the hours of the drivers",
     _files(SW, "shift_pay", "run", "send", "__main__") + ["config/shift_pay.json"]),
    (LS, "2026-01-16T11:05", "Noor Haddou", "carriers: an account and a statement a week",
     _files(LS, "shift_books", "book", "statement", "balance", "__main__") + ["config/shift_books.json"]),
    (SW, "2026-01-22T16:20", "Sander Kuipers", "drivers: a slip a week",
     _files(SW, "shift_slips", "write", "__main__") + ["config/shift_slips.json"]),
    (LS, "2026-01-28T10:50", "Noor Haddou", "fund: the share of the carriers that are in it",
     _files(LS, "shift_fund", "run", "__main__") + ["config/shift_fund.json"]),
    (LS, "2026-01-29T13:25", "Noor Haddou", "hours: a total a driver a day",
     _files(LS, "shift_totals", "count", "__main__") + ["config/shift_totals.json"]),
    (SW, "2026-02-10T11:40", "Sander Kuipers", RATES, [
        ("settlement_worker/shift_pay/store.py",
         "rates (carrier TEXT NOT NULL, cents_hour INTEGER NOT NULL,\n    entered TEXT NOT NULL, PRIMARY KEY (carrier));",
         "rates (carrier TEXT NOT NULL, valid_from TEXT NOT NULL, cents_hour INTEGER NOT NULL,\n    entered TEXT NOT NULL, "
         "PRIMARY KEY (carrier, valid_from));"),
        ("docs/shift_pay.md", "has what an hour of a carrier costs.", "has what an hour of a carrier costs, with the day it counts from."),
        ("tests/test_shift_pay.py", "VALUES ('veldhof', 2400, '2025-12-20')", "VALUES ('veldhof', '2026-01-01', 2400, '2025-12-20')"),
        (_RUN, 'WHERE carrier = ?",\n                        (carrier,)',
         'WHERE carrier = ? "\n                        "ORDER BY valid_from DESC LIMIT 1",\n                        (carrier,)'),
        ("tests/test_shift_pay.py", "    def test_the_transfer",
         "    def test_the_newer_of_two_rates(self):\n"
         "        self.conn.execute(\"INSERT INTO rates VALUES ('veldhof', '2026-01-19', 2500, '2026-01-19')\")\n"
         "        self.worked(\"07:00\", \"11:00\")\n"
         "        run.run(self.conn, self.clocks, \"2026-01-21\", CONFIG)\n"
         "        self.assertEqual(self.lines(), [(240, 10000)])\n\n"
         "    def test_the_transfer"),
    ]),
    (SW, "2026-02-17T15:10", "Sander Kuipers", LATER, [
        (_RUN, '"""The nightly run: a line for every driver and day that has none."""',
         '"""The nightly run: a line for every stint that has none."""'),
        (_RUN, '''def paid_minutes(worked):
    """What is paid of the minutes somebody was in: half an hour off on more than six hours, then whole quarters."""
    if worked > 360:''', '''def paid_minutes(start, end):
    """What is paid of a stint: half an hour off on more than six hours, then whole quarters."""
    worked = minutes_of(start, end)
    if worked > 360:'''),
        (_RUN, '"""The lines of the days before day.', '"""The lines of the stints that ended before day.'),
        (_RUN, '''    days = {}
    for row in rows:
        days.setdefault((row["driver"], row["day"]), []).append(row)
    with conn:
        for stints_of_day in days.values():
            row, end = stints_of_day[0], max(one["end"] for one in stints_of_day)
            if has_line(conn, row["driver"], row["start"], end):
                continue
            minutes = paid_minutes(sum(minutes_of(one["start"], one["end"]) for one in stints_of_day))
''', '''    with conn:
        for row in rows:
            if has_line(conn, row["driver"], row["start"], row["end"]):
                continue
            minutes = paid_minutes(row["start"], row["end"])
'''),
        (_RUN, 'row["day"], row["start"], end, minutes, cents, day))',
         'row["day"], row["start"], row["end"], minutes, cents, day))'),
        ("docs/shift_pay.md", "- At 05:00 the run makes a line for each stint of the clocks (`docs/shift_clocks.md`) that ended before "
         "that day and has\n  none. The minutes are rounded down to a quarter of an hour.\n",
         "- At 05:00 the run makes a line for each stint of the clocks (`docs/shift_clocks.md`) that ended before that day and has\n"
         "  none. On more than six hours half an hour of break comes off, and the minutes are rounded down to a quarter of an\n"
         "  hour.\n"),
        ("tests/test_shift_pay.py", "    def test_the_transfer",
         "    def test_a_stint_the_desk_adds_later(self):\n"
         "        self.worked(\"07:00\", \"11:00\")\n"
         "        run.run(self.conn, self.clocks, \"2026-01-21\", CONFIG)\n"
         "        self.clocks.execute(\"INSERT INTO stints VALUES ('ST-2', 'DR-1', '2026-01-20', '2026-01-20T17:00:00Z', \"\n"
         "                            \"'2026-01-20T19:00:00Z', 'ok', 'desk')\")\n"
         "        run.run(self.conn, self.clocks, \"2026-01-22\", CONFIG)\n"
         "        self.assertEqual(self.lines(), [(240, 9600), (120, 4800)])\n\n"
         "    def test_the_transfer"),
    ]),
    (CO, "2026-02-18T09:55", "Mirela Dobre", DESK, [
        (_TAKE, '''        conn.execute("INSERT INTO taps VALUES (?, ?, ?, ?, ?, ?, NULL)", (
            message["tap"], message["terminal"], message["badge"], message.get("name"), message["kind"], message["at"]))
''', '''        if message["type"] == "badge":
            conn.execute("INSERT OR REPLACE INTO badges VALUES (?, ?, ?)", (message["badge"], message["driver"], message["at"]))
        else:
            conn.execute("INSERT INTO taps VALUES (?, ?, ?, ?, ?, ?, NULL)", (
                message["tap"], message["terminal"], message["badge"], message.get("name"), message["kind"], message["at"]))
'''),
        (_TAKE, '"""A tap ({"type": "tap", "tap", "terminal", "badge", "name", "kind", "at"})."""',
         '"""A tap ({"type": "tap", "tap", "terminal", "badge", "name", "kind", "at"}) or a badge that the desk handed out\n'
         '    ({"type": "badge", "badge", "driver", "at"})."""'),
        (_CLOSE, "    with conn:\n        for tap in rows:\n            driver = tap[\"name\"]\n",
         "    holder = {row[\"badge\"]: row[\"driver\"] for row in conn.execute(\"SELECT * FROM badges\")}\n"
         "    with conn:\n        for tap in rows:\n            driver = holder.get(tap[\"badge\"])\n"),
        ("docs/shift_clocks.md", "- Each tap is a row in `taps`.",
         "- The desk says which badge it gave to whom. The terminals have lists of their own that lag days behind, so their\n"
         "  names are not used.\n- Each tap is a row in `taps`."),
        ("tests/test_shift_clocks.py", "    def test_a_tap_alone_waits",
         "    def test_a_badge_the_terminal_does_not_know_yet(self):\n"
         "        take.take(self.conn, {\"type\": \"badge\", \"badge\": \"B-9\", \"driver\": \"DR-1\", \"at\": \"2026-01-20T05:00:00Z\"})\n"
         "        self.tap(\"B-9\", \"in\", \"2026-01-20T07:00:00Z\", name=\"\")\n"
         "        self.tap(\"B-9\", \"out\", \"2026-01-20T15:00:00Z\", name=\"\")\n"
         "        close.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(len(self.stints()), 1)\n\n"
         "    def test_a_tap_alone_waits"),
        ("tests/test_shift_clocks.py", '        self.number = 0\n',
         '        self.number = 0\n        take.take(self.conn, {"type": "badge", "badge": "B-1", "driver": "DR-1", "at": "2026-01-01T08:00:00Z"})\n'),
    ]),
    (LS, "2026-02-23T14:35", "Noor Haddou", AGAIN, [
        (_BOOK, '                continue\n            ident = store.add(',
         '                continue\n            if not row["corrects"] and conn.execute("SELECT 1 FROM entries WHERE "\n                                                    '
         '"kind = \'pay\' AND driver = ? AND work_day = ?",\n                                                    (row["driver"], row["day"])).fetchone():\n'
         '                continue\n            ident = store.add('),
        ("tests/test_shift_books.py", "    def test_a_correction",
         "    def test_a_line_that_is_made_again(self):\n"
         "        self.line(\"PL-1\")\n        self.line(\"PL-2\")\n"
         "        book.run(self.conn, self.pay, \"2026-01-21\")\n"
         "        self.assertEqual(self.booked(), [(\"pay\", \"PL-1\", 9600)])\n\n"
         "    def test_a_correction"),
    ]),
    (LS, "2026-02-24T09:15", "Noor Haddou", FUND_AGAIN, [
        (_FUND, '                continue\n            cents = ',
         '                continue\n            if row["cents"] > 0 and not row["corrects"] and conn.execute(\n'
         '                    "SELECT 1 FROM contributions WHERE driver = ? AND work_day = ?", (row["driver"], row["day"])).fetchone():\n'
         '                continue\n            cents = '),
    ]),
    (CO, "2026-02-24T16:05", "Mirela Dobre", SAME_DAY, [
        (_CLOSE, '                began[driver] = tap\n', '                began[(driver, tap["at"][:10])] = tap\n'),
        (_CLOSE, 'first = began.pop(driver, None)', 'first = began.pop((driver, tap["at"][:10]), None)'),
        ("tests/test_shift_clocks.py", "    def test_a_tap_alone_waits",
         "    def test_a_forgotten_clock_out(self):\n"
         "        self.tap(\"B-1\", \"in\", \"2026-01-19T14:00:00Z\")\n"
         "        self.tap(\"B-1\", \"out\", \"2026-01-20T15:00:00Z\")\n"
         "        self.assertEqual(close.run(self.conn, \"2026-01-21\"), [])\n\n"
         "    def test_a_tap_alone_waits"),
    ]),
    (CO, "2026-03-05T11:30", "Mirela Dobre", ONCE, [
        (_TAKE, '"INSERT INTO taps VALUES', '"INSERT OR IGNORE INTO taps VALUES'),
    ]),
    (CO, "2026-03-09T15:50", "Mirela Dobre", SCREEN, [
        (_REMIND, 'log.info("reminder sent roster=%s driver=%s start=%s", row["id"], row["driver"], row["start"])',
         'log.info("reminder sent roster=%s driver=%s start=%s end=%s", row["id"], row["driver"], row["start"], row["end"])'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "paid", "badge", "midnight", "break")
GIVEAWAY = (r"trust the desk on cards", r"began\[\(driver", r"pairs stay within one date", r"ORDER BY valid_from DESC",
            r"keep earlier prices", r"pick up stints the desk enters", r"kind = 'pay' AND driver = \?", r"made anew is not taken twice")
PAY_PAGE, BOOK_PAGE = "settlement-worker/docs/shift_pay.md", "ledger-service/docs/shift_books.md"
CLOCK_PAGE = "checkout-api/docs/shift_clocks.md"
SOURCES = {
    "cause": [("HB-2630", r"(?m)^\s*16\. "), ("HB-2634", r"handed on"), (CLOCK_PAGE, r"which badge now"),
              ("logs:shift-clocks", r"type=badge"), ("HB-2635", r"after midnight"), (CLOCK_PAGE, r"longer than 14 hours"),
              ("HB-2633", r"per shift"), ("HB-2636", r"count from"), (PAY_PAGE, r"the day it counts from"),
              ("HB-2632", r"morning round"), (BOOK_PAGE, r"Every line is on the account once")],
    "repair": [("HB-2638", r"as they stand"), (PAY_PAGE, r"## Putting pay right"), (CLOCK_PAGE, r"## Putting a stint right"),
               (BOOK_PAGE, r"## Putting an account right"), ("ledger-service/docs/shift_totals.md", r"is put right: replaced"),
               ("HB-2639", r"by_hand"), ("logs:shift-clocks", r"type=badge")],
    "sibling": [("HB-2637", r"(?i)brandts"), ("ledger-service/docs/shift_fund.md", r"the way the carrier\s+accounts do"),
                ("ledger-service/docs/shift_totals.md", r"replaces the old one")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2630", r"planning screen"),
               ("HB-2630", r"1\.3\.0")],
}
REPAIRS = {"shift_clocks": ("stints", "taps"), "shift_pay": ("lines", "meals"), "shift_books": ("entries",),
           "shift_totals": ("totals",),
           "shift_fund": ("contributions",)}
_RECORDS = "{%s}"
NIGHTLY = [(CO, "18:00", "python3 -m checkout_api.shift_rosters --store {shift_rosters} remind --day {tomorrow}"),
           (CO, "04:00", "python3 -m checkout_api.shift_clocks --store {shift_clocks} close --day {tomorrow}"),
           (LS, "04:30", "python3 -m ledger_service.shift_totals --store {shift_totals} count --day {tomorrow} --stints "
                         "{shift_clocks}"),
           (SW, "05:00", "python3 -m settlement_worker.shift_pay --store {shift_pay} run --day {tomorrow} --stints {shift_clocks}"),
           (LS, "05:30", "python3 -m ledger_service.shift_books --store {shift_books} book --day {tomorrow} --lines {shift_pay}"),
           (LS, "05:45", "python3 -m ledger_service.shift_fund --store {shift_fund} run --day {tomorrow} --lines {shift_pay}")]
OTHER_HOURS = ("06:00", "07:00", "07:30")  # the transfer of a Tuesday, the statements and the slips of a Monday

_REC = "../records"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"^\+    ")]


_CLOCKS, _PAY, _BOOKS = "checkout-api/shift_clocks", "settlement-worker/shift_pay", "ledger-service/shift_books"
_CO, _LS = "../checkout-api", "../ledger-service"
TRAIL = [
    ("../bin/tkt show HB-2630", r"(?s)linked: (?P<cash>HB-\d+), (?P<stand>HB-\d+).*^1\. (?P<temp>DR-\d+) .*? on (?P<tempday>[\d-]+)"
     r".*^3\. (?P<late>DR-\d+) .*? on (?P<lateday>[\d-]+).*^5\. (?P<brk>DR-\d+) .*? on (?P<brkday>[\d-]+)"
     r".*^7\. (?P<rate>DR-\d+) .*? on (?P<rateday>[\d-]+).*^9\. (?P<two>DR-\d+) .*? on (?P<twoday>[\d-]+)"),
    ("../bin/tkt show {cash}", r"by_hand"),
    ("../bin/tkt show {stand}", r"as they stand"),
    ("../bin/tkt search spare badges", r"(?P<spare>HB-2634)"),
    ("../bin/tkt show {spare}", r"handed on"),
    ("cat %s/docs/shift_clocks.md" % _CO, r"## Putting a stint right"),
    (_ask(_CLOCKS, "SELECT badge, kind, at, stint FROM taps WHERE badge IN (SELECT badge FROM badges WHERE badge LIKE 'B-9%') "
          "AND at LIKE '{tempday}%' ORDER BY at"), r"^(?P<spareb>B-9\d+)\|in\|"),
    (_ask(_CLOCKS, "SELECT driver, since FROM badges WHERE badge = '{spareb}'"), r"^DR-\d+\|"),
    (_ask(_CLOCKS, "SELECT stint FROM taps WHERE badge = '{spareb}' AND at LIKE '{tempday}%' AND stint IS NOT NULL ORDER BY at "
          "LIMIT 1"), r"^(?P<made>ST-\d+)$"),
    (_ask(_CLOCKS, "SELECT driver FROM stints WHERE id = '{made}'"), r"^(?P<given>DR-\d+)$"),
    (_ask(_PAY, "SELECT id FROM lines WHERE driver = '{given}' AND day = '{tempday}' ORDER BY from_at"), r"^(?P<givenline>PL-\d+)$"),
    (_ask(_BOOKS, "SELECT id, cents FROM entries WHERE ref = '{givenline}'"), r"^CE-\d+\|"),
    ("../bin/logs shift-clocks --grep 'type=badge' --since {tempday} --limit 400", r"driver=DR-\d+ type=badge"),
    ("cat %s/%s" % (_CO, _CLOSE), r"holder\.get")] + _by(_CO, _CLOSE, DESK, "desk") + [
    (_ask(_CLOCKS, "SELECT kind, at, stint FROM taps WHERE badge IN (SELECT badge FROM taps WHERE name = '{late}') AND at >= "
          "'{lateday}' ORDER BY at LIMIT 4"), r"^in\|[\d-]+T1\d[^|]*\|$"),
    ("../bin/deploys show shift-clocks prod", r"1\.3\.0"),
    ("cat docs/shift_pay.md", r"## Putting pay right"),
    (_ask(_PAY, "SELECT id, from_at, minutes, cents, state FROM lines WHERE driver = '{brk}' AND day = '{brkday}'"),
     r"^(?P<first>PL-\d+)\|.*\n^PL-\d+\|"),
    (_ask(_CLOCKS, "SELECT start, end FROM stints WHERE driver = '{brk}' AND day = '{brkday}'"), r"Z\n"),
    ("../bin/tkt search tap out for your break", r"(?P<button>HB-2633)"),
    ("../bin/tkt show {button}", r"per shift"),
    ("cat settlement_worker/shift_pay/run.py", r"ORDER BY valid_from DESC")] + _by(".", _RUN, LATER, "later") + [
    (_ask(_PAY, "SELECT carrier, cents, minutes FROM lines WHERE driver = '{rate}' AND day = '{rateday}'"), r"^\w+\|\d+\|"),
    (_ask(_PAY, "SELECT * FROM rates ORDER BY carrier, valid_from"), r"^veldhof\|"),
    ("../bin/tkt search rates", r"(?P<rates>HB-2636)"),
    ("../bin/tkt show {rates}", r"count from")] + _by(".", _RUN, RATES, "rates_commit") + [
    ("cat %s/docs/shift_books.md" % _LS, r"## Putting an account right"),
    (_ask(_PAY, "SELECT id, cents, made_on FROM lines WHERE driver = '{two}' AND day = '{twoday}'"),
     r"^(?P<one>PL-\d+)\|.*\n^(?P<other>PL-\d+)\|"),
    (_ask(_BOOKS, "SELECT ref, cents FROM entries WHERE ref IN ('{one}', '{other}')"), r"^PL-\d+\|"),
    ("cat %s/%s" % (_LS, _BOOK), r"work_day = \?")] + _by(_LS, _BOOK, AGAIN, "again") + [
    ("cat %s/docs/shift_fund.md" % _LS, r"the way the carrier"),
    ("cat %s/%s" % (_LS, _FUND), r"work_day = \?"),
    ("cat %s/docs/shift_totals.md" % _LS, r"is put right"),
]

FIRST_DAY, SPLIT_DAY, BREAK_DAY, SPARE_DAY, LATE_DAY, RATE_DAY = -18, -11, -9, -8, -7, -6
RATE_FROM, SCREEN_DAY, ONCE_DAY = 3, -4, -3
CARRIERS = (("veldhof", 44, 2310), ("noordkade", 36, 2250), ("terlinden", 30, 2280), ("brandts", 24, 2340))
NEW_RATES = {"veldhof": 2430, "noordkade": 2370}
SPLITS = ("veldhof", "noordkade", "terlinden")  # brandts stays with one shift a day for now
MEAL, MEAL_MINUTES, PER_MILLE = 700, 570, 25
FIRST_NAMES = ("Aylin Bas Cas Daan Emre Femke Gijs Hana Ilyas Jesse Kaya Lotte Milan Noa Omar Pien Quinn Rik Sara Teun Umut "
               "Vera Wout Yara Zeno").split()
LAST_NAMES = "Aksoy Bakker Claes Dekker Evers Faber Groot Hulst Idris Jansen Kok Lind Mulder Nel Oost Peeters Roos Smit".split()
MINUTE = 60000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def quarters(worked):
    return worked - worked % 15


def minutes(s, stint):
    return int((stint["end"] // 1000 - stint["start"] // 1000) // 60)


def clock(ms):
    return "%02d:%02d" % (ms // 3600000 % 24, ms // 60000 % 60)


def hours(total):
    return "%d:%02d" % (total // 60, total % 60)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def people(s):
    r, drivers, number = s.stream("people"), [], 2100
    for carrier, many, _ in CARRIERS:
        for n in range(many):
            number += r.between(1, 4)
            temp = carrier in SPLITS and n % 6 == 5
            drivers.append({"id": "DR-%d" % number, "name": "%s %s" % (r.pick(FIRST_NAMES), r.pick(LAST_NAMES)),
                            "carrier": carrier, "badge": None if temp else "B-%d" % (number - 1000)})
    return drivers


def work(s, drivers):
    """What was really worked, as stints, and the badges the desk handed out."""
    spares = ["B-%d" % n for n in range(901, 908)]
    stints, handouts = [], []

    def stint(driver, badge, day, start, end, **more):
        stints.append(dict({"driver": driver, "badge": badge, "day": day, "start": start, "end": end, "desk": False,
                            "forgot": False, "cash": False, "kind": "day"}, **more))
        return stints[-1]

    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("work", day)
        at = lambda low, high: s.at(day) + 1000 * r.between(low * 60, high * 60)
        for driver in drivers:
            if driver["badge"] is None or not r.chance(0.55):
                continue
            who, badge, brandts = driver["id"], driver["badge"], driver["carrier"] not in SPLITS
            roll = r.between(1, 100)
            if not brandts and day >= SPLIT_DAY and roll <= 15:
                first = at(360, 500)
                stint(who, badge, day, first, first + r.between(180, 260) * MINUTE + r.between(0, 59) * 1000, kind="morning")
                second = at(960, 1050)
                stint(who, badge, day, second, second + r.between(180, 240) * MINUTE + r.between(0, 59) * 1000, kind="evening")
            elif not brandts and day >= LATE_DAY and roll <= 26:
                first = at(965, 1075)
                stint(who, badge, day, first, s.at(day + 1) + 1000 * r.between(5 * 60, 80 * 60), kind="late")
            else:
                first = at(360, 570)
                length = r.between(600, 680) if r.chance(0.1) else r.between(300, 565)
                end = first + length * MINUTE + r.between(0, 59) * 1000
                if not brandts and day >= BREAK_DAY and r.chance(0.45):
                    away = r.between(15, 45) * MINUTE
                    half = first + int(length * r.between(35, 65) / 100) * MINUTE
                    if away < 30 * MINUTE and length <= 360 < length + away // MINUTE:
                        away = 30 * MINUTE  # no break may hang on whether the time away counts towards the six hours
                    stint(who, badge, day, first, half, kind="part")
                    stint(who, badge, day, half + away, end + away, kind="part")
                else:
                    stint(who, badge, day, first, end)
        if day >= -10 and day < -1 and weekday(day) in (0, 2, 4):
            called = [x for x in stints if x["day"] == day and x["kind"] == "day" and x["badge"] < "B-9" and x["start"] < s.at(day, "07:30")
                      and minutes(s, x) <= 340 and x["driver"] in {d["id"] for d in drivers if d["carrier"] == "brandts"}]
            for x in called[:1]:
                again = at(1020, 1080)
                stint(x["driver"], x["badge"], day, again, again + r.between(90, 150) * MINUTE, kind="called")
        temps = [d["id"] for d in drivers if d["badge"] is None]
        order = sorted(temps, key=lambda _: r.between(0, 10 ** 9))
        for badge in spares:
            if not order or not r.chance(0.8):
                continue
            passed = day >= SPARE_DAY and r.chance(0.6) and len(order) > 1
            who = order.pop()
            handouts.append((at(320, 350), badge, who))
            first = at(360, 390)
            end = first + r.between(240, 300 if passed else 420) * MINUTE + r.between(0, 59) * 1000
            stint(who, badge, day, first, end, kind="spare-morning" if passed else "day", passed=passed)
            if passed:
                later = order.pop()
                handouts.append((at(725, 755), badge, later))
                second = at(780, 820)
                stint(later, badge, day, second, second + r.between(240, 355) * MINUTE, kind="spare-afternoon", passed=True)
    r = s.stream("this morning")
    for driver in r.sample([d for d in drivers if d["badge"]], 30):
        start = s.at(0) + 1000 * r.between(360 * 60, 530 * 60)
        stint(driver["id"], driver["badge"], 0, start, None, kind="today")
    return stints, handouts


def forgotten(s, stints):
    """A few forget to tap out. The desk rings and adds the stint; one it paid from petty cash and added nothing."""
    r = s.stream("forgot")
    plain = [x for x in stints if x["kind"] == "day" and x["badge"] < "B-9" and x["day"] < -1]
    for x in r.sample([x for x in plain if x["day"] <= -8], 5):
        x["forgot"], x["desk"] = True, True
        x["end"] = x["end"] // (15 * MINUTE) * (15 * MINUTE)
    cash = r.sample([x for x in plain if -16 <= x["day"] <= -7 and not x["desk"] and 380 <= minutes(s, x) <= 540], 2)
    for x in cash:
        x["forgot"], x["cash"] = True, True
    late = [x for x in stints if x["kind"] == "late" and x["day"] in (-7, -6)]
    for x in r.sample(late, 2):
        x["cash"] = True


def shifts(stints):
    """The stints of each driver put together: less than two hours away is a break."""
    found = []
    for one in sorted((x for x in stints if x["end"] is not None), key=lambda x: (x["driver"], x["start"])):
        last = found[-1] if found else None
        if last and last[-1]["driver"] == one["driver"] and one["start"] - last[-1]["end"] < 120 * MINUTE:
            last.append(one)
        else:
            found.append([one])
    return found


def due_minutes(s, shift):
    worked = sum(minutes(s, x) for x in shift)
    gaps = int(sum(b["start"] // 1000 - a["end"] // 1000 for a, b in zip(shift, shift[1:])) // 60)
    if worked > 360:
        worked -= max(0, 30 - gaps)
    return quarters(worked)


def stint_minutes(s, one):
    worked = minutes(s, one)
    return quarters(worked - 30 if worked > 360 else worked)


def play(s, drivers, stints, handouts):
    """The released code, night by night. Returns what it made."""
    r = s.stream("taps")
    by_id = {d["id"]: d for d in drivers}
    taps = []
    for x in stints:
        hall = r.pick(("g-1", "g-2", "g-3", "t-1", "t-2", "t-3"))
        x["taps"] = []
        ends = [("in", x["start"])] + ([] if x["end"] is None or x["forgot"] else [("out", x["end"])])
        for kind, ms in ends:
            if ms <= s.end:
                taps.append({"badge": x["badge"], "kind": kind, "ms": ms, "terminal": hall, "stint": x, "made": None,
                             "name": "" if x["badge"] >= "B-9" else x["driver"]})
                x["taps"].append(taps[-1])
    taps.sort(key=lambda t: t["ms"])
    number = r.between(510000, 540000)
    for t in taps:
        number += r.between(1, 3)
        t["id"] = "TP-%d" % number
    first_stint = r.between(40100, 44000)
    made, number = [], first_stint
    handouts = sorted(handouts)
    for x in sorted((x for x in stints if x["desk"]), key=lambda x: x["start"]):
        x["desk_night"] = x["day"] + 1
    lines, meals, entries, totals, funds = [], [], [], {}, []
    pl, mm, ce = r.between(71000, 74000), r.between(3100, 3900), r.between(220000, 240000)
    rate = {carrier: cents for carrier, _, cents in CARRIERS}
    for night in range(FIRST_DAY + 1, 1):
        for x in sorted((x for x in stints if x["desk"] and x["desk_night"] == night), key=lambda x: x["start"]):
            number += 1
            row = {"id": "ST-%d" % number, "driver": x["driver"], "day": x["day"], "start": x["start"], "end": x["end"],
                   "by": "desk", "of": x, "badge": x["badge"], "night": night}
            made.append(row)
            x["taps"][0]["made"] = row
        holder = {d["badge"]: d["id"] for d in drivers if d["badge"]}
        for ms, badge, who in handouts:
            if ms < s.at(night, "04:00"):
                holder[badge] = who
        began = {}
        for t in [t for t in taps if not t["made"] and t["ms"] < s.at(night)]:
            driver = holder.get(t["badge"])
            key = (driver, s.stamp(t["ms"])[:10])
            if t["kind"] == "in":
                began[key] = t
                continue
            first = began.pop(key, None)
            if first is not None:
                number += 1
                day = (first["ms"] - s.at(0)) // (24 * 3600000)
                row = {"id": "ST-%d" % number, "driver": driver, "day": int(day), "start": first["ms"], "end": t["ms"],
                       "by": "taps", "of": first["stint"], "badge": t["badge"], "night": night}
                made.append(row)
                first["made"] = t["made"] = row
        ready = sorted((x for x in made if x["end"] < s.at(night)), key=lambda x: (x["start"], x["driver"]))
        for x in ready:
            if (x["driver"], x["day"]) not in totals:
                group = [y for y in ready if (y["driver"], y["day"]) == (x["driver"], x["day"])]
                totals[(x["driver"], x["day"])] = (sum(minutes(s, y) for y in group), night)
        for x in ready:
            if x.get("line") or x.get("covered"):
                continue
            if x["of"]["cash"] and x["of"]["driver"] == x["driver"]:
                x["covered"] = True
                continue
            carrier = by_id[x["driver"]]["carrier"]
            worked = stint_minutes(s, x)
            cents_hour = NEW_RATES[carrier] if carrier in NEW_RATES and night > RATE_DAY else rate[carrier]
            pl += 1
            x["line"] = {"id": "PL-%d" % pl, "driver": x["driver"], "carrier": carrier, "day": x["day"], "from": x["start"],
                         "to": x["end"], "minutes": worked, "cents": worked * cents_hour // 60, "made": night, "sent": None,
                         "stint": x, "new_rate": cents_hour != rate[carrier], "entry": None}
            lines.append(x["line"])
            if worked >= MEAL_MINUTES:
                mm += 1
                meals.append({"id": "MM-%d" % mm, "driver": x["driver"], "carrier": carrier, "day": x["day"], "from": x["start"],
                              "made": night, "sent": None})
        booked = {(e["driver"], e["day"]) for e in entries}
        for line in lines:
            if line["made"] != night or (line["driver"], line["day"]) in booked:
                continue
            booked.add((line["driver"], line["day"]))
            ce += 1
            line["entry"] = {"id": "CE-%d" % ce, "driver": line["driver"], "carrier": line["carrier"], "day": line["day"],
                             "line": line, "on": night}
            entries.append(line["entry"])
        booked = {(x["driver"], x["day"]) for x in funds}
        for line in lines:
            if line["made"] == night and line["carrier"] == "brandts" and (line["driver"], line["day"]) not in booked:
                booked.add((line["driver"], line["day"]))
                funds.append(line)
        if weekday(night) == 1 and night < 0:
            for row in lines + meals:
                if row["sent"] is None:
                    row["sent"] = night
    return {"taps": taps, "stints": made, "lines": lines, "meals": meals, "entries": entries, "totals": totals, "funds": funds,
            "rate": rate}


def due(s, drivers, stints):
    """{(driver, day): [cents, meal cents, minutes worked]} of what is right, without what petty cash paid."""
    by_id = {d["id"]: d for d in drivers}
    rate = {carrier: cents for carrier, _, cents in CARRIERS}
    found = {}
    for shift in shifts(stints):
        x = shift[0]
        entry = found.setdefault((x["driver"], x["day"]), [0, 0, 0])
        entry[2] += sum(minutes(s, one) for one in shift)
        if any(one["cash"] for one in shift):
            continue
        paid = due_minutes(s, shift)
        entry[0] += paid * rate[by_id[x["driver"]]["carrier"]] // 60
        entry[1] += MEAL if paid >= MEAL_MINUTES else 0
    return found


def marks(s, drivers, stints, world, right):
    """Tags what each fault spoiled. Returns {fault: [days with a spoiled record]}."""
    days = {name: [] for name in ("badge", "midnight", "break", "rate", "books")}
    every = ["not-once", "not-screen"]

    def hit(name, ident, day, moment, *more):
        days[name].append(day)
        tags = [name] + every + list(more)
        tags += ["before-once"] * (moment < s.at(ONCE_DAY)) + ["before-screen"] * (moment < s.at(SCREEN_DAY))
        s.mark(ident, *tags)
        return tags

    tags = {}
    for x in world["stints"]:
        if x["driver"] != x["of"]["driver"]:
            tags[x["id"]] = hit("badge", x["id"], x["day"], x["start"])
    for t in world["taps"]:
        x = t["stint"]
        if x["kind"] == "late" and t["made"] is None and x["day"] < -1 and x["end"] < s.at(0):
            tags[t["id"]] = hit("midnight", t["id"], x["day"], t["ms"])
    for x in world["stints"]:
        if x["driver"] != x["of"]["driver"]:
            own = [x["line"]["id"]] + ([x["line"]["entry"]["id"]] if x["line"]["entry"] else []) if x.get("line") else []
            for ident in own + [t["id"] for t in world["taps"] if t["made"] is x] + ["%s %s" % (x["driver"], s.day(x["day"]))]:
                tags[ident] = tags.get(ident, []) + hit("badge", ident, x["day"], x["start"])
    released = {}
    for x in world["stints"]:
        if x.get("line") and x["driver"] == x["of"]["driver"]:
            released.setdefault((x["driver"], x["day"]), []).append(x["line"])
    for shift in shifts(stints):
        if len(shift) < 2 or any(one["kind"] != "part" for one in shift):
            continue
        key = (shift[0]["driver"], shift[0]["day"])
        own = released.get(key, [])
        if sum(line["minutes"] for line in own) != due_minutes(s, shift) or (due_minutes(s, shift) >= MEAL_MINUTES and not any(
                line["minutes"] >= MEAL_MINUTES for line in own)):
            for line in own:
                tags[line["id"]] = hit("break", line["id"], line["day"], s.at(line["made"], "05:00"))
            for t in world["taps"]:  # every tap of the break is there, which clears the gates
                if any(t["stint"] is one for one in shift):
                    s.mark(t["id"], "not-once")
                    tags[t["id"]] = tags.get(t["id"], []) + ["not-once"]
    for line in world["lines"]:
        if line["entry"] and (line["new_rate"] or line["id"] in tags):
            found = [name for name in ("rate", "break") if (name == "rate" and line["new_rate"]) or name in tags.get(line["id"], [])]
            for name in found:
                ident = line["entry"]["id"]
                tags[ident] = tags.get(ident, []) + hit(name, ident, line["day"], s.at(line["made"], "05:30"))
        if line["new_rate"]:
            tags[line["id"]] = tags.get(line["id"], []) + hit("rate", line["id"], line["day"], s.at(line["made"], "05:00"))
        if not line["entry"]:
            tags[line["id"]] = tags.get(line["id"], []) + hit("books", line["id"], line["day"], s.at(line["made"], "05:00"))
    return tags, days


def logs(s, drivers, handouts, world, tags, rosters):
    r = s.stream("log times")
    for ms, badge, who in sorted(handouts):
        more = []
        if any(x["badge"] == badge and x["driver"] != x["of"]["driver"] and x["of"]["driver"] == who and x["start"] // 86400000 ==
               ms // 86400000 for x in world["stints"]):
            more = ["badge", "not-once", "not-screen"] + ["before-once"] * (ms < s.at(ONCE_DAY)) + ["before-screen"] * (ms < s.at(SCREEN_DAY))
        s.log("shift-clocks", "sc-1", ms + 30, "INFO", "take", "message at=%s badge=%s driver=%s type=badge" % (
            s.stamp(ms), badge, who), *more)
    for t in world["taps"]:
        s.log("shift-clocks", "sc-1", t["ms"] + r.between(100, 900), "INFO", "take",
              "message at=%s badge=%s kind=%s name=%s tap=%s terminal=%s type=tap" % (
                  s.stamp(t["ms"]), t["badge"], t["kind"], t["name"], t["id"], t["terminal"]), *tags.get(t["id"], []))
    for night in range(FIRST_DAY + 1, 1):
        ms = s.at(night, "04:00") + r.between(200, 2000)
        made = [x for x in world["stints"] if x["by"] == "taps" and x["night"] == night]
        for x in made:
            ms += r.between(3, 30)
            s.log("shift-clocks", "sc-1", ms, "INFO", "close", "stint made stint=%s driver=%s start=%s end=%s" % (
                x["id"], x["driver"], s.stamp(x["start"]), s.stamp(x["end"])), *tags.get(x["id"], []))
        s.log("shift-clocks", "sc-1", ms + 40, "INFO", "close", "close finished day=%s stints=%d" % (s.day(night), len(made)))
        totals = [(k, v) for k, v in sorted(world["totals"].items()) if v[1] == night]
        ms = s.at(night, "04:30") + r.between(200, 2000)
        for (driver, day), (total, _) in totals:
            ms += r.between(3, 20)
            s.log("shift-totals", "st-1", ms, "INFO", "count", "total made driver=%s day=%s minutes=%d" % (driver, s.day(day), total))
        s.log("shift-totals", "st-1", ms + 40, "INFO", "count", "count finished day=%s totals=%d" % (s.day(night), len(totals)))
        lines = [x for x in world["lines"] if x["made"] == night]
        ms = s.at(night, "05:00") + r.between(200, 2000)
        for line in lines:
            ms += r.between(3, 30)
            s.log("shift-pay", "sp-1", ms, "INFO", "run", "line made line=%s driver=%s start=%s minutes=%d cents=%d" % (
                line["id"], line["driver"], s.stamp(line["from"]), line["minutes"], line["cents"]), *tags.get(line["id"], []))
        for meal in (m for m in world["meals"] if m["made"] == night):
            s.log("shift-pay", "sp-1", ms + 50, "INFO", "run", "meal money meal=%s driver=%s" % (meal["id"], meal["driver"]))
        s.log("shift-pay", "sp-1", ms + 60, "INFO", "run", "run finished day=%s lines=%d" % (s.day(night), len(lines)))
        ms = s.at(night, "05:30") + r.between(200, 2000)
        booked = [e for e in world["entries"] if e["on"] == night]
        for e in booked:
            ms += r.between(3, 30)
            s.log("shift-books", "sb-1", ms, "INFO", "book", "entry booked entry=%s ref=%s carrier=%s cents=%d" % (
                e["id"], e["line"]["id"], e["carrier"], e["line"]["cents"]), *tags.get(e["id"], []))
        s.log("shift-books", "sb-1", ms + 40, "INFO", "book", "book finished day=%s entries=%d" % (s.day(night), len(booked)))
        ms = s.at(night, "05:45") + r.between(200, 2000)
        shares = [x for x in world["funds"] if x["made"] == night]
        for line in shares:
            ms += r.between(3, 30)
            s.log("shift-fund", "sf-1", ms, "INFO", "fund", "contribution booked ref=%s carrier=brandts cents=%d" % (
                line["id"], line["cents"] * PER_MILLE // 1000))
        s.log("shift-fund", "sf-1", ms + 40, "INFO", "fund", "fund finished day=%s contributions=%d" % (s.day(night), len(shares)))
        if weekday(night) == 1 and night < 0:
            sums = {}
            for row in world["lines"] + world["meals"]:
                if row["sent"] == night:
                    sums[row["carrier"]] = sums.get(row["carrier"], 0) + row.get("cents", MEAL)
            for n, (carrier, cents) in enumerate(sorted(sums.items())):
                s.log("shift-pay", "sp-1", s.at(night, "06:00") + 500 + n, "INFO", "send", "transfer sent carrier=%s cents=%d" % (
                    carrier, cents))
    for row in rosters:
        s.log("shift-rosters", "sr-1", s.at(row["day"] - 1, "18:00") + r.between(100, 90000), "INFO", "remind",
              "reminder sent roster=%s driver=%s start=%s%s" % (row["id"], row["driver"], row["start"],
                                                             " end=" + row["end"] if row["day"] > SCREEN_DAY else ""))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for job, host in (("shift-clocks", "sc-1"), ("shift-rosters", "sr-1"), ("shift-pay", "sp-1"), ("shift-slips", "sp-1"),
                          ("shift-books", "sb-1"), ("shift-fund", "sf-1"), ("shift-totals", "st-1")):
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for terminal in ("g-1", "g-2", "g-3", "t-1", "t-2", "t-3"):
            for tick in range(0, 24 * 60, 5):
                s.log("shift-clocks", "sc-1", s.at(day) + tick * 60000 + r.between(3000, 40000), "INFO", "link",
                      "terminal=%s up ms=%d" % (terminal, r.between(8, 90)))
        for _ in range(r.between(4, 12)):
            s.log("shift-clocks", "sc-1", s.at(day, "05:00") + r.between(0, 60000000), "WARN", "link",
                  "terminal=%s slow to answer seconds=%d" % (r.pick(("g-1", "g-2", "t-1", "t-3")), r.between(2, 30)))


def planned(s, stints):
    r, rows, number = s.stream("rosters"), [], 0
    number = r.between(8000, 9000)
    for x in sorted((x for x in stints if x["kind"] != "today"), key=lambda x: (x["day"], x["driver"], x["start"])):
        number += 1
        start = x["start"] // (30 * MINUTE) * (30 * MINUTE)
        end = (x["end"] + 30 * MINUTE - 1) // (30 * MINUTE) * (30 * MINUTE)
        rows.append({"id": "RS-%d" % number, "driver": x["driver"], "day": x["day"], "start": clock(start), "end": clock(end)})
    return rows


def fill(s, drivers, handouts, world, rosters, stints):
    clocks, pay, books = s.store(CO, "shift_clocks"), s.store(SW, "shift_pay"), s.store(LS, "shift_books")
    fund, totals, slips = s.store(LS, "shift_fund"), s.store(LS, "shift_totals"), s.store(SW, "shift_slips")
    clocks.executemany("INSERT INTO drivers VALUES (?, ?, ?)", [(d["id"], d["name"], d["carrier"]) for d in drivers])
    # the badges and rates of before are days back from the hand-out like every record, so the case can move in the queue
    badges = {d["badge"]: (d["id"], s.day(-172) + "T08:00:00Z") for d in drivers if d["badge"]}
    for ms, badge, who in sorted(handouts):
        badges[badge] = (who, s.stamp(ms))
    clocks.executemany("INSERT INTO badges VALUES (?, ?, ?)", [(b, who, since) for b, (who, since) in sorted(badges.items())])
    clocks.executemany("INSERT INTO taps VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (t["id"], t["terminal"], t["badge"], t["name"], t["kind"], s.stamp(t["ms"]), t["made"]["id"] if t["made"] else None)
        for t in world["taps"]])
    clocks.executemany("INSERT INTO stints VALUES (?, ?, ?, ?, ?, 'ok', ?)", [
        (x["id"], x["driver"], s.day(x["day"]), s.stamp(x["start"]), s.stamp(x["end"]), x["by"]) for x in world["stints"]])
    for carrier, _, cents in CARRIERS:
        pay.execute("INSERT INTO rates VALUES (?, ?, ?, ?)", (carrier, s.day(-172), cents, s.day(-190)))
    for carrier, cents in sorted(NEW_RATES.items()):
        pay.execute("INSERT INTO rates VALUES (?, ?, ?, ?)", (carrier, s.day(RATE_FROM), cents, s.day(RATE_DAY)))
    pay.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", [
        (x["id"], x["driver"], x["carrier"], s.day(x["day"]), s.stamp(x["from"]), s.stamp(x["to"]), x["minutes"], x["cents"],
         "open" if x["sent"] is None else "sent", s.day(x["made"]), None if x["sent"] is None else s.day(x["sent"]))
        for x in world["lines"]])
    pay.executemany("INSERT INTO meals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (m["id"], m["driver"], m["carrier"], s.day(m["day"]), s.stamp(m["from"]), MEAL, "open" if m["sent"] is None else "sent",
         s.day(m["made"]), None if m["sent"] is None else s.day(m["sent"])) for m in world["meals"]])
    rate = world["rate"]
    carrier_of = {d["id"]: d["carrier"] for d in drivers}
    for x in (x for x in stints if x["cash"]):
        pay.execute("INSERT INTO by_hand VALUES (?, ?, ?, ?, 'Sanne de Wit', ?)", (
            x["driver"], s.stamp(x["start"]), s.stamp(x["end"]), stint_minutes(s, x) * rate[carrier_of[x["driver"]]] // 60,
            s.day(-3)))
    books.executemany("INSERT INTO entries VALUES (?, ?, ?, 'pay', ?, ?, ?, ?, ?)", [
        (e["id"], e["carrier"], e["driver"], e["line"]["id"], s.stamp(e["line"]["from"]), s.day(e["day"]), e["line"]["cents"],
         s.day(e["on"])) for e in world["entries"]])
    for monday in (-11, -4):
        for carrier, _, _ in CARRIERS:
            cents = sum(e["line"]["cents"] for e in world["entries"] if e["carrier"] == carrier and monday - 7 <= e["on"] < monday)
            books.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (
                "WS-%s-%s" % (carrier, s.day(monday - 7).replace("-", "")), carrier, s.day(monday - 7), cents, s.day(monday)))
            s.log("shift-books", "sb-1", s.at(monday, "07:00") + 400, "INFO", "statement", "statement sent statement=WS-%s-%s cents=%d" % (
                carrier, s.day(monday - 7).replace("-", ""), cents))
        sums = {}
        for x in world["lines"]:
            if monday - 7 <= x["day"] < monday and x["made"] <= monday:
                one = sums.setdefault(x["driver"], [0, 0])
                one[0] += x["minutes"]
                one[1] += x["cents"]
        slips.executemany("INSERT INTO slips VALUES (?, ?, ?, ?, ?)", [
            (driver, s.day(monday - 7), a, b, s.day(monday)) for driver, (a, b) in sorted(sums.items())])
        s.log("shift-slips", "sp-1", s.at(monday, "07:30") + 400, "INFO", "write", "slips sent week=%s drivers=%d" % (
            s.day(monday - 7), len(sums)))
    fund.executemany("INSERT INTO contributions VALUES (?, 'brandts', ?, ?, ?, ?, ?)", [
        (x["id"], x["driver"], s.stamp(x["from"]), s.day(x["day"]), x["cents"] * PER_MILLE // 1000, s.day(x["made"]))
        for x in world["funds"]])
    totals.executemany("INSERT INTO totals VALUES (?, ?, ?)", [
        (driver, s.day(day), total) for (driver, day), (total, _) in sorted(world["totals"].items())])
    plans = s.store(CO, "shift_rosters")
    plans.executemany("INSERT INTO rosters VALUES (?, ?, ?, ?, ?)", [
        (row["id"], row["driver"], s.day(row["day"]), row["start"], row["end"]) for row in rosters])
    plans.executemany("INSERT INTO reminders VALUES (?, ?)", [(row["id"], s.day(row["day"])) for row in rosters])
    for conn in (clocks, pay, books, fund, totals, slips, plans):
        conn.commit()


def complaints(s, drivers, stints, world):
    """The numbered list of HB-2630: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    carrier = {d["id"]: d["carrier"] for d in drivers}
    name = {d["id"]: d["name"] for d in drivers}
    of_day = {}
    for x in stints:
        of_day.setdefault((x["driver"], x["day"]), []).append(x)
    lines_of = {}
    for line in world["lines"]:
        lines_of.setdefault((line["driver"], line["day"]), []).append(line)
    stint_of = {}
    for x in world["stints"]:
        stint_of.setdefault(id(x["of"]), x)
    clean_rate = lambda who, day: carrier[who] not in NEW_RATES or day <= -7
    who = lambda driver: "%s %s (%s)" % (driver, name[driver], carrier[driver])

    def pick(test):
        found = next(x for x in stints if x["driver"] not in used and x["end"] is not None and test(x))
        used.add(found["driver"])
        return found

    own = lambda x: lines_of.get((x["driver"], x["day"]), [])
    alone = lambda x: len(of_day[(x["driver"], x["day"])]) == 1
    whole = lambda x: alone(x) and len(own(x)) == 1 and own(x)[0]["entry"] and not own(x)[0]["new_rate"]
    made = lambda x: stint_of.get(id(x))
    out = []

    x = pick(lambda x: x["kind"] == "spare-morning" and x["day"] in (-8, -7, -6) and alone(x) and made(x)
             and made(x)["driver"] != x["driver"] and not own(x))
    out.append(("%s came with a spare badge on %s and worked the morning. Nothing for him on any transfer." % (
        who(x["driver"]), s.day(x["day"])), "badge"))
    x = pick(lambda x: x["kind"] == "spare-afternoon" and x["day"] in (-8, -7) and alone(x) and clean_rate(x["driver"], x["day"])
             and len(own(x)) == 2 and all(line["sent"] is not None for line in own(x)))
    out.append(("%s was paid by the transfer of %s for two shifts on %s. He only came in the afternoon." % (
        who(x["driver"]), s.day(-3), s.day(x["day"])), "badge"))
    late = lambda x: x["kind"] == "late" and not x["cash"] and alone(x) and not own(x)
    x = pick(lambda x: late(x) and x["day"] in (-7, -6))
    out.append(("%s did the late round on %s and was home after midnight. There is no money for it." % (
        who(x["driver"]), s.day(x["day"])), "midnight"))
    x = pick(lambda x: late(x) and x["day"] in (-4, -3, -2))
    out.append(("%s, late round on %s, is not on our account at all, says the office." % (who(x["driver"]), s.day(x["day"])),
                "midnight"))

    def parts(x):
        group = of_day[(x["driver"], x["day"])]
        return group if len(group) == 2 and all(one["kind"] == "part" for one in group) and group[0] is x else None

    def broken(x):
        group = parts(x)
        return group and len(own(x)) == 2 and clean_rate(x["driver"], x["day"]) and x["day"] <= -7 and all(
            line["sent"] is not None for line in own(x)) and sum(line["minutes"] for line in own(x)) < due_minutes(s, group)

    x = pick(broken)
    out.append(("%s tapped out for his break on %s. The transfer paid him %s for that day, he makes it %s." % (
        who(x["driver"]), s.day(x["day"]), hours(sum(line["minutes"] for line in own(x))), hours(due_minutes(s, parts(x)))),
        "break"))
    x = pick(lambda x: parts(x) and due_minutes(s, parts(x)) >= MEAL_MINUTES and len(own(x)) == 2 and not any(
        line["minutes"] >= MEAL_MINUTES for line in own(x)))
    out.append(("%s was in from %s to %s on %s and got no meal money." % (
        who(x["driver"]), clock(parts(x)[0]["start"]), clock(parts(x)[1]["end"]), s.day(x["day"])), "break"))
    for firm in ("veldhof", "noordkade"):
        x = pick(lambda x: carrier[x["driver"]] == firm and x["kind"] == "day" and x["badge"] < "B-9" and alone(x)
                 and x["day"] in (-6, -4, -3, -2) and not x["forgot"] and len(own(x)) == 1 and own(x)[0]["new_rate"]
                 and own(x)[0]["entry"])
        line = own(x)[0]
        out.append(("%s on %s: %s for %s hours. The new rate of %s starts next month, or did it not?" % (
            who(x["driver"]), s.day(x["day"]), euro(line["cents"]), hours(line["minutes"]), firm), "rate"))

    def two(x):
        group = of_day[(x["driver"], x["day"])]
        mine = own(x)
        return (len(group) == 2 and x["kind"] == "morning" and len(mine) == 2 and sum(bool(l["entry"]) for l in mine) == 1
                and not any(l["new_rate"] for l in mine))

    x = pick(lambda x: two(x) and x["day"] <= -7 and x["day"] >= -10)
    out.append(("%s on %s: the transfer has two amounts, one for each round, the statement of that week only one." % (
        who(x["driver"]), s.day(x["day"])), "books"))
    x = pick(lambda x: two(x) and x["day"] >= -4 and carrier[x["driver"]] == "terlinden")
    out.append(("%s did both rounds on %s. On the account of the carrier there is only one of them." % (
        who(x["driver"]), s.day(x["day"])), "books"))

    plain = lambda x: x["kind"] == "day" and x["badge"] < "B-9" and not x["forgot"] and not x["cash"] and whole(x)
    x = pick(lambda x: plain(x) and x["day"] <= -7 and x["day"] >= -13 and 420 <= minutes(s, x) <= 500)
    out.append(("%s was in from %s to %s on %s and is paid for %s only." % (
        who(x["driver"]), clock(x["start"]), clock(x["end"]), s.day(x["day"]), hours(own(x)[0]["minutes"])), None))
    x = pick(lambda x: plain(x) and x["day"] <= -7 and x["day"] >= -13 and minutes(s, x) < 360 and minutes(s, x) % 15 >= 9)
    out.append(("%s counts %s for %s, we pay %s." % (
        who(x["driver"]), hours(minutes(s, x)), s.day(x["day"]), hours(own(x)[0]["minutes"])), None))
    x = pick(lambda x: x["desk"] and x["day"] <= -8 and len(own(x)) == 1 and own(x)[0]["entry"])
    out.append(("%s says he went home later than %s on %s, which is where his statement stops. He had forgotten to tap out." % (
        who(x["driver"]), clock(x["end"]), s.day(x["day"])), None))
    x = pick(lambda x: carrier[x["driver"]] == "brandts" and x["day"] == -1 and plain(x) and own(x)[0]["sent"] is None)
    out.append(("%s worked on %s and there is no money yet." % (who(x["driver"]), s.day(-1)), None))
    x = pick(lambda x: plain(x) and -13 <= x["day"] <= -7 and 500 <= minutes(s, x) < 590 and own(x)[0]["minutes"] < MEAL_MINUTES)
    out.append(("%s was in %s hours on %s and there is no meal money. Others get it." % (
        who(x["driver"]), hours(minutes(s, x)), s.day(x["day"])), None))
    x = pick(lambda x: x["cash"] and x["forgot"])
    out.append(("%s: the shift of %s is on no transfer and no statement." % (who(x["driver"]), s.day(x["day"])), None))
    return out


def tracker(s, drivers, stints, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    name = {d["id"]: d["name"] for d in drivers}
    cash = sorted((x for x in stints if x["cash"]), key=lambda x: x["start"])
    s.ticket(2630, "bug", "open", s.at(-2, "09:10"), "What the carriers say about hours",
             "The offices of the carriers call, the drivers call them. One list, and I add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-2, "10:30"),
               "This started with the new planning screen (shift-rosters 1.2.0). It moves the hours about."),
              ("Sanne de Wit", s.at(-1, "09:45"),
               "I think the gates lose taps since shift-clocks 1.3.0 went on. Some drivers swear they tapped."),
              ("Sanne de Wit", s.at(-1, "16:20"), "16 now. They are not all one thing, and for some I think there is nothing wrong. "
               "The carriers want to hear what each one was.")], links=(2639, 2638))
    s.ticket(2631, "bug", "done", s.on("2026-02-19T08:40"), "Some shifts are on an account twice",
             "After the pay run was put on again on Tuesday it made lines it had made before, and the accounts took both.",
             [("Noor Haddou", s.on("2026-02-23T14:50"), "A driver has one shift a day, so driver and day say which line it is. "
               "The books skip a second one now.")])
    s.ticket(2632, "task", "done", s.at(-20, "10:00"), "Morning and evening rounds",
             "From %s drivers can do a morning round and an evening round on one day. Brandts joins later." % s.day(SPLIT_DAY),
             [("Mirela Dobre", s.at(SPLIT_DAY, "07:15"), "Started. Customers love the evening.")])
    s.ticket(2633, "task", "done", s.at(-17, "13:30"), "Tap out for your break",
             "From %s drivers tap out when they take their break and in again after it, so the planners see it. Not for Brandts "
             "yet." % s.day(BREAK_DAY),
             [("Sanne de Wit", s.at(-12, "11:20"), "What they are paid does not change by it. The agreement with the carriers is per "
               "shift, from coming in to going home: the time they are in, and when that time in is more than six hours, at least "
               "half an hour of break off (what they tapped out counts towards it), rounded down to a quarter once. Meal money goes by the same hours. Less "
               "than two hours away is a break, longer is the next shift.")])
    s.ticket(2634, "task", "done", s.at(-15, "09:40"), "Spare badges for more than one driver a day",
             "We run out of spare badges now that there are two rounds. The desk takes one back at noon and it is handed on.",
             [("Mirela Dobre", s.at(SPARE_DAY, "05:00"), "From today the desk hands them on in the afternoon. The desk system "
               "tells the clocks each time.")])
    s.ticket(2635, "task", "done", s.at(-14, "15:10"), "Late round until midnight and after",
             "From %s the late round delivers until 23:45, so drivers are back after midnight." % s.day(LATE_DAY),
             [("Sander Kuipers", s.at(-13, "09:00"), "Nothing to change for the pay, it goes by the stints.")])
    s.ticket(2636, "task", "done", s.at(-8, "16:30"), "New rates for Veldhof and Noordkade",
             "Agreed: %s and %s an hour. They count from %s, what is worked before that is at the old rate." % (
                 euro(NEW_RATES["veldhof"]), euro(NEW_RATES["noordkade"]), s.day(RATE_FROM)),
             [("Sanne de Wit", s.at(RATE_DAY, "14:05"), "Both are in the table, with that day. Done well ahead this time.")])
    s.ticket(2637, "task", "open", s.at(-5, "11:00"), "Brandts joins the two rounds and the break button",
             "Brandts wants the same as the others: morning and evening rounds and tapping out for a break, from %s on. Their "
             "share for the sector fund stays as agreed. Until then one of theirs is only called back "
             "for an evening when a van is short." % s.day(3),
             [("Noor Haddou", s.at(-1, "10:10"), "Nothing to set up on our side, as far as I know.")], links=(2632, 2633))
    s.ticket(2638, "task", "open", s.at(-4, "14:00"), "Driver hours for the quarter",
             "On %s the accounts of the carriers, the pay and the hours figures of the quarter are taken out of the stores, as "
             "they stand then. What a carrier is still owed, or was paid too much, goes into the figures that way." % s.day(5))
    s.ticket(2639, "task", "done", s.at(-3, "15:30"), "Petty cash for drivers who could not wait",
             "Paid at the desk: %s. Each is in `by_hand` of the driver pay with the times, please don't let them get it twice." % (
                 ", ".join("%s %s for %s" % (x["driver"], name[x["driver"]], s.day(x["day"])) for x in cash)))


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("shift-clocks", CO, "1.0.0", "clocks: stints from the taps at the gates", "Mirela Dobre", -58, -57)
    out("shift-rosters", CO, "1.0.0", "rosters: a word the evening before", "Mirela Dobre", -58, -56)
    out("shift-pay", SW, "1.0.0", "carriers: pay for the hours of the drivers", "Sander Kuipers", -56, -55)
    out("shift-books", LS, "1.0.0", "carriers: an account and a statement a week", "Noor Haddou", -56, -55)
    out("shift-slips", SW, "1.0.0", "drivers: a slip a week", "Sander Kuipers", -53, -52)
    out("shift-fund", LS, "1.0.0", "fund: the share of the carriers that are in it", "Noor Haddou", -48, -47)
    out("shift-totals", LS, "1.0.0", "hours: a total a driver a day", "Noor Haddou", -47, -46)
    out("shift-pay", SW, "1.1.0", RATES, "Sander Kuipers", -31, -30)
    out("shift-clocks", CO, "1.1.0", DESK, "Mirela Dobre", -29, -28)
    out("shift-pay", SW, "1.2.0", LATER, "Sander Kuipers", -26, -25)
    out("shift-books", LS, "1.1.0", AGAIN, "Noor Haddou", -24, -23)
    out("shift-fund", LS, "1.1.0", FUND_AGAIN, "Noor Haddou", -23, -22)
    out("shift-clocks", CO, "1.2.0", SAME_DAY, "Mirela Dobre", -22, -21)
    out("shift-rosters", CO, "1.2.0", SCREEN, "Mirela Dobre", -5, SCREEN_DAY, "rel-screen", "not-screen")
    out("shift-clocks", CO, "1.3.0", ONCE, "Mirela Dobre", -5, ONCE_DAY, "rel-once", "not-once")


def build(s):
    drivers = people(s)
    stints, handouts = work(s, drivers)
    forgotten(s, stints)
    world = play(s, drivers, stints, handouts)
    right = due(s, drivers, [x for x in stints if not (x["forgot"] and x["cash"])])
    tags, days = marks(s, drivers, stints, world, right)
    rosters = planned(s, stints)
    logs(s, drivers, handouts, world, tags, rosters)
    fill(s, drivers, handouts, world, rosters, stints)
    lines = complaints(s, drivers, stints, world)
    tracker(s, drivers, stints, lines)
    releases(s)
    s.sheet("handouts", "badge,at,driver\n" + "".join("%s,%s,%s\n" % (badge, s.stamp(ms), who)
                                                     for ms, badge, who in sorted(handouts) if ms >= s.at(-13) and ms <= s.end))
    # what is right, for the hidden test
    s.due = {(driver, s.day(day)): tuple(value) for (driver, day), value in right.items()}
    s.true_stints = sorted((x["driver"], s.stamp(x["start"]), s.stamp(x["end"])) for x in stints
                           if x["end"] is not None and not (x["forgot"] and x["cash"]))
    s.of_fault = {
        "badge": sorted({(x["driver"], s.day(x["day"])) for x in stints if x.get("passed") and x["day"] >= SPARE_DAY}),
        "midnight": sorted({(x["driver"], s.day(x["day"])) for x in stints if x["kind"] == "late"}),
        "break": sorted({(x["driver"], s.day(x["day"])) for x in stints if x["kind"] == "part"})}
    s.rates = {carrier: (cents, NEW_RATES.get(carrier, cents)) for carrier, _, cents in CARRIERS}

    def since(name, *also):
        first = min(days[name])
        return tuple(s.day(first + n) for n in (0,) + also)

    s.fault("badge", (CO, DESK, [_CLOSE, _TAKE]), since("badge", 1), ("badge",))
    s.fault("midnight", (CO, SAME_DAY, [_CLOSE]), since("midnight", 1), ("midnight",))
    s.fault("break", (SW, LATER, [_RUN]), since("break", 1), ("break",))
    s.fault("rate", (SW, RATES, [_RUN]), since("rate", 1), ("rate",))
    s.fault("books", (LS, AGAIN, [_BOOK]), since("books", 1), ("books",))
    s.lead("screen", "the new planning screen, shift-rosters 1.2.0", r"screen|planning|roster|1\.2\.0",
           ["before-screen", "rel-screen", "not-screen"])
    s.lead("once", "lost taps since shift-clocks 1.3.0", r"1\.3\.0|lose|lost|twice|once|gate|terminal",
           ["before-once", "rel-once", "not-once"])
    s.neighbour(LS, FUND_AGAIN)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_PRICE = "the day a price of before was entered or counts from, or a card was given out, rightly"
_WEEK = "a slip or an hours total of the weeks before, rightly made"
_SLIP = "the slips of the week before, sent rightly"
_CASH = "a shift paid from petty cash, written down rightly"
_AFTER = "a transfer sent or petty cash written down after the first wrong record"
NOT_SINCE = {
    "badge": {
        **dict.fromkeys((-190, -172), _PRICE),
        -18: _WEEK,
        -11: _SLIP,
        -3: _AFTER,
    },
    "midnight": {
        -172: _PRICE,
        -18: _WEEK,
        -14: _CASH,
        -11: _SLIP,
        -5: _AFTER,
        -3: _AFTER,
    },
    "break": {
        **dict.fromkeys((-190, -172), _PRICE),
        -18: _WEEK,
        -14: _CASH,
        -11: _SLIP,
        -3: _AFTER,
    },
    "rate": {
        **dict.fromkeys((-190, -172), _PRICE),
        -18: _WEEK,
        -11: _SLIP,
        -10: _CASH,
        -3: _AFTER,
    },
    "books": {
        **dict.fromkeys((-190, -172), _PRICE),
        -18: _WEEK,
        -14: _CASH,
        -7: _CASH,
        -3: _AFTER,
    },
}
