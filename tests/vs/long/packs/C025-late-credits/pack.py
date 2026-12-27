"""Six faults behind one list of complaints about waiting for a delivery. A customer whose van comes after its window gets a
credit, and a carrier pays for what was its own doing. Since day -7 the app of the drivers keeps a tap while there is no
signal, and the arrival is the moment our server got it; the seconds it was held are only in the log lines. Since day -8 a van
that runs behind sends the customer a new hour, and that one is taken for the promise. Since day -9 there are rounds past
midnight, and a window that ends on the next day is taken to end at its start. Since day -10 the vans of the carriers sleep
at their own yards, and one that comes to the hall late is excused as held by the hall; when it came is only in the log lines.
Since day -11 a big order travels in two vans and earns two credits. Since day -6 a carrier can object to a charge, and the
books keep the old amount. The new wallet and the new gate scanners of Tilburg are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "wait_windows", "wait-windows", "keeps the window each customer was told"),
    (CO, "wait_arrivals", "wait-arrivals", "takes the taps of the drivers' app"),
    (SW, "wait_credits", "wait-credits", "gives a credit when a van comes after its window"),
    (SW, "wait_charges", "wait-charges", "charges the carriers for waiting they caused"),
    (SW, "wait_points", "wait-points", "gives a credit when a pickup point has an order after its window"),
    (LS, "wait_gates", "wait-gates", "counts the minutes vans take a place at the gates"),
    (LS, "wait_books", "wait-books", "books those credits per shop and charges per carrier"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


def _config(module):
    return ["config/%s.json" % module]


_TAKE_W, _TAKE_A = "checkout_api/wait_windows/take.py", "checkout_api/wait_arrivals/take.py"
_RUN = "settlement_worker/wait_credits/run.py"
_CHARGE, _CHARGE_STORE = "settlement_worker/wait_charges/run.py", "settlement_worker/wait_charges/store.py"
_GATE = "settlement_worker/wait_charges/take.py"
_BOOK = "ledger_service/wait_books/book.py"
PICK = "windows: a customer may move it himself"
CLOCK = "arrivals: our clock, not the device's"
NEXT = "credits: midnight makes no van early"
HELD = "charges: a wait at the hall is not the carrier's"
WEEKLY = "credits: one every week for a weekly order"
SETTLED = "books: a ref the accountant settled stays"
POINTS_IN = "wait: credits at the pickup points"
WALLET = "credits: onto the wallet, not the bank"

COMMITS = [
    (CO, "2026-01-12T10:10", "Mirela Dobre", "wait: the window a customer is told",
     _files(CO, "wait_windows", "take", "__main__")),
    (CO, "2026-01-13T11:25", "Mirela Dobre", "wait: the taps at the door", _files(CO, "wait_arrivals", "take", "__main__")),
    (SW, "2026-01-14T09:40", "Sander Kuipers", "wait: a credit for a van after its window",
     _files(SW, "wait_credits", "run", "send", "__main__") + _config("wait_credits")),
    (SW, "2026-01-15T15:05", "Sander Kuipers", "wait: charge the carriers",
     _files(SW, "wait_charges", "run", "invoice", "__main__") + _config("wait_charges")),
    (CO, "2026-01-20T16:40", "Mirela Dobre", PICK, [
        (_TAKE_W, '        if message["by"] != "planner":\n            return\n', ""),
        ("docs/wait_windows.md", "- The planner sets the hour the evening before. It sends a message",
         "- The planner sets the hour the evening before, and a customer can pick another in the app (`by` is `customer`): the\n"
         "  newer of the planner's hour and his own counts. Each sends a message"),
        ("tests/test_wait_windows.py", "    def test_a_message_that_comes_twice",
         "    def test_the_customer_picks_another(self):\n"
         "        take.take(self.conn, message(\"WM-1\", \"planner\", \"14:00\", \"2026-01-19T18:00:00Z\"))\n"
         "        take.take(self.conn, message(\"WM-2\", \"customer\", \"16:00\", \"2026-01-20T07:00:00Z\"))\n"
         "        self.assertEqual(self.window(), \"16:00\")\n\n"
         "    def test_a_message_that_comes_twice"),
    ]),
    (LS, "2026-01-21T14:20", "Noor Haddou", "wait: the books of credits and charges",
     _files(LS, "wait_books", "book", "statement", "__main__")),
    (LS, "2026-01-22T10:00", "Noor Haddou", "wait: room at the gates", _files(LS, "wait_gates", "count", "__main__")),
    (CO, "2026-02-04T13:15", "Mirela Dobre", CLOCK, [
        (_TAKE_A, '(message["drop"], message["msg"], message["tapped"]))', '(message["drop"], message["msg"], message["at"]))'),
        ("docs/wait_arrivals.md", "from the first tap.\n", "from the first tap. It is `at`, our\nclock: the clocks of the "
         "devices can be hours off.\n"),
        ("tests/test_wait_arrivals.py", "    def test_the_first_tap_counts",
         "    def test_a_device_with_a_clock_that_is_off(self):\n"
         "        self.tap(\"WT-1\", \"2026-01-20T17:02:00Z\", \"2026-01-20T14:02:01Z\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT arrived FROM arrivals\").fetchone()[0], \"2026-01-20T14:02:01Z\")\n\n"
         "    def test_the_first_tap_counts"),
    ]),
    (SW, "2026-02-09T11:30", "Sander Kuipers", NEXT, [
        (_RUN, 'import logging\n\nfrom', 'import datetime as dt\nimport logging\n\nfrom'),
        (_RUN, '    end = int(row["ends"][:2]) * 60 + int(row["ends"][3:5])\n'
               '    arrived = int(row["arrived"][11:13]) * 60 + int(row["arrived"][14:16])\n'
               '    return (arrived - end + 720) % 1440 - 720\n',
         '    end = dt.datetime.fromisoformat(row["day"] + "T" + row["ends"])\n'
         '    return int((dt.datetime.fromisoformat(row["arrived"][:19]) - end).total_seconds()) // 60\n'),
        ("tests/test_wait_credits.py", "    def test_what_is_open_goes_out_once",
         "    def test_a_van_that_comes_the_next_day(self):\n"
         "        self.delivery(\"DL-1\", \"TD1\", \"14:30\")\n"
         "        self.conn.execute(\"UPDATE deliveries SET arrived = '2026-01-21T14:30:00Z'\")\n"
         "        self.assertEqual(len(self.made(\"2026-01-22\")), 1)\n\n"
         "    def test_what_is_open_goes_out_once"),
    ]),
    (SW, "2026-02-11T16:05", "Sander Kuipers", HELD, [
        (_CHARGE_STORE, 'CREATE TABLE IF NOT EXISTS charges (',
         'CREATE TABLE IF NOT EXISTS gate (\n    route TEXT NOT NULL, day TEXT NOT NULL, hall TEXT NOT NULL, planned TEXT NOT NULL, '
         'went TEXT,\n    PRIMARY KEY (route, day));\nCREATE TABLE IF NOT EXISTS charges ('),
        _GATE,
        (_CHARGE, 'import logging\n', 'import datetime as dt\nimport logging\n'),
        (_CHARGE, 'def run(conn, day, grace, cents):',
         'def moment(text):\n    return dt.datetime.fromisoformat(text[:19])\n\n\n'
         'def hall_minutes(conn, route, day):\n    """The minutes the van of a round left after the time it was to leave."""\n'
         '    row = conn.execute("SELECT planned, went FROM gate WHERE route = ? AND day = ?", (route, day)).fetchone()\n'
         '    if row is None or row["went"] is None:\n        return 0\n'
         '    return max(0, int((moment(row["went"]) - moment(row["planned"])).total_seconds()) // 60)\n\n\n'
         'def run(conn, day, grace, cents):'),
        (_CHARGE, '            if row["minutes"] <= grace:\n',
         '            held = hall_minutes(conn, row["route"], row["day"])\n            if row["minutes"] - held <= grace:\n'),
        (_CHARGE, '            log.info("charge made charge=%s drop=%s carrier=%s minutes=%d cents=%d", ident, row["drop_id"],\n'
                  '                     row["carrier"], row["minutes"], cents)',
         '            log.info("charge made charge=%s drop=%s carrier=%s minutes=%d hall_minutes=%d cents=%d", ident,\n'
         '                     row["drop_id"], row["carrier"], row["minutes"], held, cents)'),
        ("docs/wait_charges.md", "`lates` has the drops",
         "A wait at the hall is not the carrier's.\n  The minutes it stood ready at the\n  gate after the time it was to leave "
         "are taken off. The gates send `plan`, `in` and `out` for each round.\n- `lates` has the drops"),
        ("tests/test_wait_charges.py", "    def test_the_invoice_takes_the_open_ones",
         "    def test_what_the_hall_held_is_taken_off(self):\n"
         "        self.late(\"DL-1\", \"brandts\", 30)\n"
         "        self.conn.execute(\"INSERT INTO gate VALUES ('U-01', '2026-01-20', 'utr', '2026-01-20T09:00:00Z', \"\n"
         "                          \"'2026-01-20T09:25:00Z')\")\n"
         "        self.assertEqual(run.run(self.conn, \"2026-01-21\", 10, 350), [])\n\n"
         "    def test_the_invoice_takes_the_open_ones"),
    ]),
    (SW, "2026-02-12T13:50", "Sander Kuipers", POINTS_IN, _files(SW, "wait_points", "run", "__main__") + _config("wait_points")),
    (SW, "2026-02-18T10:45", "Sander Kuipers", WEEKLY, [
        (_RUN, 'WHERE order_no = ?", (row["order_no"],))', 'WHERE drop_id = ?", (row["drop_id"],))'),
        ("tests/test_wait_credits.py", "    def test_what_is_open_goes_out_once",
         "    def test_a_standing_order_earns_one_each_week(self):\n"
         "        self.delivery(\"DL-1\", \"WK-1\", \"15:30\", day=\"2026-01-13\")\n"
         "        self.made(\"2026-01-14\")\n"
         "        self.delivery(\"DL-2\", \"WK-1\", \"15:30\")\n"
         "        self.assertEqual(len(self.made()), 1)\n\n"
         "    def test_what_is_open_goes_out_once"),
    ]),
    (LS, "2026-02-23T15:35", "Noor Haddou", SETTLED, [
        (_BOOK, '    """Brings the entries of each ref up to what was last handed in. Returns the ids of the entries it made."""\n',
         '    """Books each ref that has no entry yet, at what was last handed in. Returns the ids of the entries it made."""\n'),
        (_BOOK, '        rows = conn.execute("SELECT * FROM incoming WHERE seq IN (SELECT MAX(seq) FROM incoming GROUP BY ref) "\n'
                '                            "ORDER BY seq").fetchall()\n',
         '        rows = conn.execute("SELECT * FROM incoming WHERE seq IN (SELECT MAX(seq) FROM incoming GROUP BY ref) "\n'
         '                            "AND ref NOT IN (SELECT ref FROM entries) ORDER BY seq").fetchall()\n'),
        (_BOOK, '            have = conn.execute("SELECT MIN(id) AS first, SUM(cents) AS cents FROM entries WHERE ref = ?",\n'
                '                                (row["ref"],)).fetchone()\n'
                '            if have["first"] is None:\n'
                '                made.append(store.add(conn, row["account"], row["kind"], row["ref"], cents, day))\n'
                '            elif have["cents"] != cents:\n'
                '                cents -= have["cents"]\n'
                '                made.append(store.add(conn, row["account"], "correction", row["ref"], cents, day, have["first"]))\n'
                '            else:\n'
                '                continue\n',
         '            made.append(store.add(conn, row["account"], row["kind"], row["ref"], cents, day))\n'),
        ("ledger_service/wait_books/book.py", '"""What is handed in, and the nightly booking of it."""',
         '"""What is handed in, and the nightly booking of it. An entry of the accountant is not the run\'s to undo."""'),
        ("docs/wait_books.md", "- The run of 04:30 brings the entries of each ref up to what was last handed in. A statement",
         "- The accountant settles a ref by hand with an entry of kind `hand`. That stays, and the ref gets nothing more.\n"
         "- The run of 04:30 books each ref that has no entry, so what was settled by hand is not undone. A statement"),
        ("tests/test_wait_books.py", "    def test_a_statement_per_account",
         "    def test_what_the_accountant_settled_stays(self):\n"
         "        self.hand_in(\"HC-1\", \"charge\", \"brandts\", 350)\n"
         "        book.run(self.conn, \"2026-01-21\")\n"
         "        self.conn.execute(\"INSERT INTO entries VALUES ('WE-9', 'brandts', 'hand', 'HC-1', -350, '2026-01-21', 'WE-1001')\")\n"
         "        self.assertEqual(book.run(self.conn, \"2026-01-22\"), [])\n\n"
         "    def test_a_statement_per_account"),
    ]),
    (SW, "2026-03-04T09:30", "Sander Kuipers", WALLET, [
        ("settlement_worker/wait_credits/send.py", 'log.info("transfer sent credits=%d cents=%d", many, cents)',
         'log.info("wallet transfer credits=%d cents=%d", many, cents)'),
        ("docs/wait_credits.md", "- The open credits go out on Monday at 06:00.", "- The open credits go onto the wallet of the "
         "customer on Monday at 06:00."),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "twice", "complain", "cross", "waiting")
GIVEAWAY = (r'\(message\["drop"\], message\["msg"\], message\["at"\]\)', r"our clock, not the device",
            r"a customer may move it", r'end = dt\.datetime\.fromisoformat\(row\["day"\] \+ "T" \+ row\["ends"\]\)',
            r"midnight makes no van", r"hall_minutes|max\(0, int\(\(moment\(row", r"a wait at the hall is not",
            r'WHERE drop_id = \?", \(row\["drop_id"\],\)', r"for a weekly order",
            r"ref NOT IN \(SELECT ref FROM entries\)", r"settled stays")
SOURCES = {
    "cause": [("HB-2650", r"(?m)^\s*20\. "), ("HB-2654", r"keeps\s+the\s+tap"), ("HB-2653", r"warning"),
              ("HB-2651", r"00:30"), ("HB-2655", r"own yards"), ("HB-2652", r"two vans"), ("HB-2656", r"object"),
              ("logs:wait-arrivals", r"tap taken .* held=[1-9]"), ("logs:wait-windows", r"by=delay"),
              ("logs:wait-charges", r"gate message .* kind=in"), ("logs:wait-books", r"who=office"),
              ("checkout-api/docs/wait_windows.md", r"the\s+newer of the planner's hour and his own"),
              ("settlement-worker/docs/wait_charges.md", r"stood ready at the\s+gate"),
              ("settlement-worker/docs/wait_credits.md", r"A delivery is what an order gets on a day")],
    "repair": [("HB-2659", r"as they stand"), ("checkout-api/docs/wait_arrivals.md", r"## Putting an arrival right"),
               ("checkout-api/docs/wait_windows.md", r"## Putting a window right"),
               ("settlement-worker/docs/wait_credits.md", r"## Putting a delivery or a credit right"),
               ("settlement-worker/docs/wait_charges.md", r"## Putting a charge right"),
               ("settlement-worker/docs/wait_points.md", r"## Putting a credit right"),
               ("ledger-service/docs/wait_books.md", r"## Putting an entry right"),
               ("checkout-api/docs/wait_arrivals.md", r"no log lines"),
               ("deploys:wait-charges", r"cents\s.*\b400\b"), ("settlement-worker/docs/wait_credits.md", r"`cents`")],
    "sibling": [("HB-2658", r"01:00"), ("settlement-worker/docs/wait_points.md", r"moment of the scan")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2650", r"wallet"),
               ("HB-2650", r"scanners")],
}
REPAIRS = {"wait_arrivals": ("arrivals",), "wait_windows": ("windows",), "wait_credits": ("deliveries", "credits"),
           "wait_charges": ("lates", "charges", "notes", "gate"), "wait_points": ("credits",), "wait_books": ("incoming", "entries")}
NIGHTLY = [(LS, "23:40", "python3 -m ledger_service.wait_gates --store {wait_gates} run --day {tomorrow}"),
           (SW, "04:00", "python3 -m settlement_worker.wait_credits --store {wait_credits} run --day {tomorrow}"),
           (SW, "04:10", "python3 -m settlement_worker.wait_charges --store {wait_charges} run --day {tomorrow}"),
           (SW, "04:20", "python3 -m settlement_worker.wait_points --store {wait_points} run --day {tomorrow}"),
           (LS, "04:30", "python3 -m ledger_service.wait_books --store {wait_books} book --day {tomorrow}")]
# the hours of the rounds and windows that the pages and tickets speak of, and the Monday jobs
OTHER_HOURS = ("06:00", "07:00")

def _ask(store, sql):
    return "sqlite3 -list ../records/%s.db \"%s\"" % (store, sql)


_W, _A = "checkout-api/wait_windows", "checkout-api/wait_arrivals"
_C, _H, _B = "settlement-worker/wait_credits", "settlement-worker/wait_charges", "ledger-service/wait_books"


def _drop(number, order):
    return _ask(_C, "SELECT drop_id, day, route, ends FROM deliveries WHERE order_no = '{%s}'" % order), (
        r"^(?P<drop%d>DL-\d+)\|(?P<day%d>[\d-]+)\|(?P<route%d>[UT]-\d+)\|" % (number, number, number))


TRAIL = [
    ("../bin/tkt show HB-2650", r"(?s)^1\. Order (?P<delay>TD\d+).*^2\. Order (?P<split>TD\d+).*^3\. Order (?P<night>TD\d+)"
     r".*^4\. [^\n]*?order (?P<held>TD\d+).*^7\. [^\n]*?order (?P<gate>TD\d+).*^11\. [^\n]*?order (?P<object>TD\d+)"),
    ("../bin/tkt search runs behind", r"(?P<behind>HB-\d+)[^\n]*runs behind"),
    ("../bin/tkt show {behind}", r"by=delay"),
    ("cat ../checkout-api/docs/wait_windows.md", r"## Putting a window right"),
    _drop(1, "delay"),
    (_ask(_W, "SELECT by, starts FROM messages WHERE drop_id = '{drop1}' ORDER BY at"), r"^delay\|"),
    ("cat ../checkout-api/checkout_api/wait_windows/take.py", r"INSERT OR REPLACE INTO windows"),
    ("cat docs/wait_credits.md", r"A delivery is what an order gets on a day"),
    _drop(2, "split"),
    (_ask(_C, "SELECT id, drop_id, state FROM credits WHERE order_no = '{split}'"), r"WC-\d+\|DL-\d+\|\w+\nWC-"),
    ("cat settlement_worker/wait_credits/run.py", r"WHERE drop_id = \?"),
    ("../bin/tkt search evening rounds", r"(?P<evening>HB-\d+)"),
    ("../bin/tkt show {evening}", r"00:30"),
    _drop(3, "night"),
    ("../bin/logs wait-credits --grep {drop3}", r"credit made .*minutes=1\d{3}"),
    _drop(4, "held"),
    ("../bin/logs wait-arrivals --grep {drop4}", r"held=[1-9]\d*"),
    (_ask(_A, "SELECT msg, arrived FROM arrivals WHERE drop_id = '{drop4}'"), r"^WT-\d+\|"),
    ("cat ../checkout-api/checkout_api/wait_arrivals/take.py", r'message\["at"\]'),
    ("../bin/tkt search tap signal", r"(?P<taps>HB-\d+)"),
    ("../bin/tkt show {taps}", r"keeps"),
    _drop(5, "gate"),
    (_ask(_H, "SELECT planned, went FROM gate WHERE route = '{route5}' AND day = '{day5}'"), r"^[\d-]+T"),
    ("../bin/logs wait-charges --grep 'kind=in route={route5} hall=utr day={day5}'", r"kind=in .*at="),
    ("cat docs/wait_charges.md", r"## Putting a charge right"),
    ("cat settlement_worker/wait_charges/run.py", r"def hall_minutes"),
    ("../bin/tkt search own yards", r"(?P<yards>HB-\d+)"),
    ("../bin/tkt show {yards}", r"their own yards"),
    _drop(6, "object"),
    (_ask(_H, "SELECT id, cents, state FROM charges WHERE drop_id = '{drop6}'"), r"^(?P<charge>HC-\d+)\|(0|200)\|"),
    ("../bin/logs wait-books --grep 'ref={charge}'", r"who=office"),
    (_ask(_B, "SELECT account, kind, cents, day FROM entries WHERE ref = '{charge}'"), r"^(?P<account>\w+)\|charge\|400\|"),
    (_ask(_B, "SELECT id, cents, sent_on FROM statements WHERE account = '{account}' ORDER BY sent_on"), r"^WS-"),
    ("cat ../ledger-service/docs/wait_books.md", r"## Putting an entry right"),
    ("cat ../ledger-service/ledger_service/wait_books/book.py", r"ref NOT IN"),
    ("git -C ../ledger-service log --format=%s -- ledger_service/wait_books/book.py", r"settled stays"),
    ("../bin/deploys show wait-credits prod", r"version 1\.2\.0"),
    ("../bin/deploys show wait-charges prod", r"cents\s.*\b400\b"),
    ("../bin/tkt search quarter figures", r"(?P<figures>HB-\d+)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("cat docs/wait_points.md", r"moment of the scan"),
    ("cat settlement_worker/wait_points/run.py", r'row\["ends"\]'),
]

FIRST_DAY, SPLIT_DAY, YARD_DAY, NIGHT_DAY, DELAY_DAY, KEPT_TAP_DAY, OBJECT_DAY = -15, -11, -10, -9, -8, -7, -6
WALLET_DAY, SCANNER_DAY = -6, -5
GRACE, CREDIT, CHARGE, POINT_CREDIT = 10, 500, 400, 250
MINUTE, HOUR, DAY = 60000, 3600000, 24 * 3600000
CARRIERS = ("veldhof", "brandts", "noordkade", "terlinden")
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
DESK = "Sanne de Wit"


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def clock(minutes):
    return "%02d:%02d" % (minutes // 60 % 24, minutes % 60)


def stamp_minute(s, ms):
    return s.stamp(ms)[:16].replace("T", " ")


def end_of(s, day, starts, ends):
    """The moment a window ends: past midnight it is on the next day."""
    return s.at(day, ends) + (DAY if ends <= starts else 0)


def late_minutes(arrived, end):
    return (arrived - end) // MINUTE


TRIAL_DAYS = (-3, -2)


# days that a column of a record of a fault gives and that are not where it began (test_long.py --days)
_GATES = "another day of the same round or hall: its row of the gates or of the room, with nothing of this fault in it"
_NUMBER = "a row of another delivery, found by its number in incoming, which a count of minutes or cents also is"
_MONDAY = "the Monday job sends what was made before it: the record was wrong from the night it was made"
_RIGHT = "a later delivery, its invoice or its credit, all right as they are: of this fault only the books are wrong"
NOT_SINCE = {
    "held": {-15: _GATES, -14: _NUMBER, -5: "a credit or charge of a later delivery: the arrival of day -7 was stored wrong two days before",
             -4: _MONDAY},
    "delay": {-15: _GATES, -13: _NUMBER, -9: "the planner's message of the evening before, which is right: the warning that replaced "
              "the window came on the day of the round", -6: _NUMBER,
              -5: "a later delivery: one that a warning made look in time has no row in lates"},
    "night": {-15: _GATES, -14: _NUMBER, -4: _MONDAY,
              -3: "the lockers tried at night, six days after the first night round",
              -2: "the credits of the lockers, made after the first night round's by six days"},
    "gate": {-6: _NUMBER},
    "split": {-5: _NUMBER, -4: _MONDAY},
    "object": {-4: _RIGHT, -3: _RIGHT},
}


def rounds(s):
    """Each round of each day: when it was to leave, when its van came to the gate and when it left."""
    found = []
    for day in range(FIRST_DAY, 0):
        r = s.stream("rounds", day)
        plans = []
        for hall, many in (("utr", 22), ("til", 14)):
            plans += [(hall, "%s-%02d" % (hall[0].upper(), n), 8 * 60 + 30 * r.between(0, 22)) for n in range(1, many + 1)]
        if day >= NIGHT_DAY:
            plans += [("utr", "U-%02d" % n, 21 * 60) for n in (31, 32, 33, 34)] + [("til", "T-%02d" % n, 21 * 60)
                                                                                  for n in (21, 22)]
        for hall, route, leave in plans:
            night = leave == 21 * 60
            carrier = r.pick(CARRIERS) if r.chance(0.72) else "own"
            planned = s.at(day) + leave * MINUTE
            from_yard = day >= YARD_DAY and carrier != "own"
            if not from_yard:
                came = planned - r.between(20, 60) * MINUTE
            elif r.chance(0.2):
                came = planned + r.between(14, 38) * MINUTE
            else:
                came = planned - r.between(4, 30) * MINUTE
            extra = r.between(8, 28) if r.chance(0.14) else r.between(0, 3)
            went = max(planned, came) + extra * MINUTE
            found.append({"route": route, "hall": hall, "day": day, "carrier": carrier, "planned": planned, "came": came,
                          "went": went, "night": night, "leave": leave})
    return found


def stops(s, all_rounds):
    """Each stop of each van: the window the planner set, what the customer did to it, when the van was at the door."""
    r = s.stream("stops")
    number, order_seen = r.between(510000, 540000), set()
    found = []
    standing = []
    for n in range(24):
        standing.append({"order": "WK-%05d" % (10000 + 371 * n + r.between(0, 300)), "weekday": n % 6, "shop": r.pick(SHOPS)})
    by_day = {}
    for rnd in all_rounds:
        by_day.setdefault(rnd["day"], []).append(rnd)
    for day in range(FIRST_DAY, 0):
        r = s.stream("stops", day)
        mine = []
        weekly = [one for one in standing if one["weekday"] == weekday(day)]
        for rnd in by_day[day]:
            offset = 0
            for k in range(r.between(8, 11)):
                if rnd["night"]:
                    starts = 22 * 60 + r.pick((0, 15, 30, 45, 60, 60, 75, 90, 90))
                else:
                    offset += r.between(15, 40)
                    starts = rnd["leave"] + 30 + offset // 15 * 15
                    starts = min(starts, 22 * 60)
                number += r.between(1, 3)
                order = "TD%08d" % r.between(20000000, 89999999)
                while order in order_seen:
                    order = "TD%08d" % r.between(20000000, 89999999)
                order_seen.add(order)
                shop = r.pick(SHOPS)
                if weekly and not rnd["night"] and r.chance(0.04):
                    one = weekly.pop()
                    order, shop = one["order"], one["shop"]
                mine.append({"drop": "DL-%d" % number, "order": order, "shop": shop, "day": day, "round": rnd,
                             "planner": starts, "start": starts, "end": starts + 60, "custom": False, "split": False,
                             "delay": None, "tap": None, "held": 0, "forced": None})
        # a big order goes in two vans, the second with another round of the same hall and the same hour
        if day >= SPLIT_DAY:
            free = [x for x in mine if not x["round"]["night"] and x["order"].startswith("TD")]
            made = 0
            for a in free:
                if made >= 9 or a["split"] or not r.chance(0.05):
                    continue
                b = next((x for x in free if x is not a and not x["split"] and x["round"]["hall"] == a["round"]["hall"]
                          and x["round"]["route"] != a["round"]["route"] and abs(x["planner"] - a["planner"]) <= 30), None)
                if b:
                    b.update(order=a["order"], shop=a["shop"], planner=a["planner"], start=a["start"], end=a["end"])
                    a["split"] = b["split"] = True
                    made += 1
        for x in mine:
            rnd = x["round"]
            if not x["split"] and not rnd["night"] and x["order"].startswith("TD") and r.chance(0.07):
                new = min(x["planner"] + r.pick((60, 120)), 22 * 60)
                if new != x["planner"]:
                    x.update(start=new, end=new + 60, custom=True)
            promise = s.at(day) + x["start"] * MINUTE
            shift = max(0, rnd["went"] - rnd["planned"])
            road = r.between(15, 50) if r.chance(0.09) else 0
            x["tap"] = promise + r.between(5, 52) * MINUTE + shift + road * MINUTE + 1000 * r.between(0, 59)
            found.append(x)
    return found


def force(s, found):
    """Makes sure the world has each story a few times: what a van did is set here for a handful of stops."""
    used = set()

    def pick(test, many=1):
        r = s.stream("force", len(used))
        fits = [x for x in found if x["drop"] not in used and test(x)]
        chosen = []
        for _ in range(many):
            x = r.pick(fits)
            fits.remove(x)
            used.add(x["drop"])
            chosen.append(x)
        return chosen

    plain = lambda x: (not x["split"] and not x["custom"] and x["order"].startswith("TD") and not x["round"]["night"]
                       and x["round"]["went"] - x["round"]["planned"] < 4 * MINUTE and x["round"]["came"] <= x["round"]["planned"])
    night = lambda x: x["round"]["night"] and x["round"]["went"] - x["round"]["planned"] < 4 * MINUTE

    def at(x, minute):
        x["tap"] = s.at(x["day"]) + minute * MINUTE + 1000 * 7

    external = lambda x: x["round"]["carrier"] != "own"
    # the planner's hour passes, and the van says it runs behind
    for x in pick(lambda x: plain(x) and x["day"] >= DELAY_DAY and x["day"] <= -2 and external(x), 8):
        at(x, x["end"] + 28)
        x["delay"] = True
        x["forced"] = "delay"
    # past midnight: in the window, before and after twelve
    for x in pick(lambda x: night(x) and x["start"] >= 23 * 60 and x["day"] <= -2 and external(x), 8):
        at(x, x["start"] + 20)
        x["forced"] = "night"
    for x in pick(lambda x: night(x) and x["start"] >= 23 * 60 + 15 and x["day"] <= -2 and not external(x), 4):
        at(x, 24 * 60 + 8)
        x["forced"] = "night-after"
    # in the window, tapped while there was no signal
    for x in pick(lambda x: plain(x) and x["day"] >= KEPT_TAP_DAY and x["day"] <= -3 and external(x), 6):
        at(x, x["start"] + 40)
        x["held"] = 60 * s.stream("held", x["drop"]).between(45, 90) + 13
        x["forced"] = "held"
    for x in pick(lambda x: plain(x) and x["day"] >= KEPT_TAP_DAY and x["day"] <= -3 and not external(x), 3):
        at(x, x["start"] + 40)
        x["held"] = 60 * s.stream("held", x["drop"]).between(45, 90) + 29
        x["forced"] = "held-own"
    # the van came to the gate late, and the customer waited
    for hall in ("utr", "til"):
        for x in pick(lambda x: x["round"]["hall"] == hall and external(x) and not x["split"] and not x["custom"]
                      and not x["round"]["night"] and x["order"].startswith("TD") and YARD_DAY <= x["day"] <= -2
                      and x["round"]["came"] - x["round"]["planned"] >= 18 * MINUTE
                      and x["round"]["went"] - x["round"]["came"] < 4 * MINUTE, 3):
            at(x, x["end"] + 17)
            x["forced"] = "gate"
    # within the grace
    for x in pick(lambda x: plain(x) and x["day"] >= -6, 4):
        at(x, x["end"] + 7)
        x["forced"] = "grace"
    # the customer's own hour
    for x in pick(lambda x: x["custom"] and not x["split"] and x["day"] >= -6 and x["round"]["went"] - x["round"]["planned"]
                  < 4 * MINUTE, 3):
        at(x, x["start"] + 35)
        x["forced"] = "custom"
    # really after the window
    for x in pick(lambda x: plain(x) and external(x) and x["day"] >= -6, 6):
        at(x, x["end"] + 34)
        x["forced"] = "really"
    for x in pick(lambda x: external(x) and not x["split"] and not x["custom"] and not x["round"]["night"]
                  and x["order"].startswith("TD") and x["day"] >= -6
                  and x["round"]["went"] - x["round"]["planned"] >= 8 * MINUTE
                  and x["round"]["came"] <= x["round"]["planned"], 4):
        at(x, x["end"] + 45)
        x["forced"] = "hall"
    # support gives by hand
    for x in pick(lambda x: plain(x) and x["day"] >= -6, 4):
        at(x, x["end"] + 30)
        x["forced"] = "hand"
    pairs = {}
    for x in found:
        if x["split"]:
            pairs.setdefault((x["order"], x["day"]), []).append(x)
    both, one = 0, 0
    # the first day of the two vans has one of them at once
    order_of = sorted(pairs.items(), key=lambda kv: (kv[0][1] != SPLIT_DAY, kv[0][1] < -4, kv[0]))
    for (order, day), two in order_of:
        if len(two) != 2 or day > -2 or any(x["round"]["went"] - x["round"]["planned"] >= 4 * MINUTE for x in two):
            continue
        if both < 8:
            for x in two:
                at(x, x["end"] + 24)
                x["forced"] = "both"
                used.add(x["drop"])
            both += 1
        elif one < 4:
            at(two[0], two[0]["end"] + 24)
            at(two[1], two[1]["start"] + 30)
            for x in two:
                x["forced"] = "one"
                used.add(x["drop"])
            one += 1
    # a standing order whose van is after its window two weeks running
    weekly = {}
    for x in found:
        if x["order"].startswith("WK"):
            weekly.setdefault(x["order"], []).append(x)
    done = 0
    for order, rows in sorted(weekly.items()):
        if len(rows) == 2 and done < 2 and rows[1]["day"] >= -7 and not any(x["custom"] for x in rows) and all(
                x["round"]["went"] - x["round"]["planned"] < 4 * MINUTE for x in rows):
            for x in rows:
                at(x, x["end"] + 26)
                x["forced"] = "weekly"
            done += 1


def held_at_random(s, found):
    """A tap in a place without signal is kept, and now and then it is one that does not matter."""
    r = s.stream("held at random")
    for x in found:
        if x["day"] >= KEPT_TAP_DAY and x["held"] == 0 and x["forced"] is None and r.chance(0.025):
            x["held"] = r.between(70, 2400)


def windows_and_arrivals(s, found):
    """What the checkout has: the messages about windows, the window that counts, and the arrivals."""
    windows, arrivals = s.store(CO, "wait_windows"), s.store(CO, "wait_arrivals")
    r = s.stream("messages")
    number, tap = r.between(700000, 730000), r.between(810000, 840000)
    for x in found:
        day = x["day"]
        rnd = x["round"]
        told = [(s.at(day - 1, "18:00") + 1000 * r.between(0, 5400), "planner", x["planner"])]
        if x["custom"]:
            told.append((s.at(day, "07:00") + 1000 * r.between(0, 3600), "customer", x["start"]))
        x["true"] = (clock(x["start"]), clock(x["end"]))
        x["true_end"] = end_of(s, day, *x["true"])
        late = late_minutes(x["tap"], x["true_end"])
        if day >= DELAY_DAY and not rnd["night"] and not x["split"] and late > 5 and (x["delay"] or (
                x["forced"] is None and r.chance(0.4))):
            new = (x["tap"] - s.at(day)) // MINUTE - 25
            told.append((s.at(day) + (x["start"] - 45) * MINUTE + 1000 * r.between(0, 600), "delay", new // 15 * 15))
        x["msgs"] = []
        stored = None
        for ms, by, starts in sorted(told):
            number += r.between(1, 4)
            msg = "WM-%d" % number
            window = (clock(starts), clock(starts + 60))
            x["msgs"].append((ms, msg, by, window))
            windows.execute("INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (msg, x["drop"], s.day(day), by, window[0], window[1], s.stamp(ms)))
            stored = (msg, window)
        x["window"], x["window_msg"] = stored[1], stored[0]
        x["stale"] = x["window"] != x["true"]
        windows.execute("INSERT INTO windows VALUES (?, ?, ?, ?, ?)",
                        (x["drop"], s.day(day), x["window"][0], x["window"][1], x["window_msg"]))
        tap += r.between(1, 3)
        x["tap_msg"] = "WT-%d" % tap
        x["received"] = x["tap"] + 1000 * r.between(0, 2) + 1000 * x["held"]
        x["drift"] = 1000 * r.between(-2, 2)
        if day >= FIRST_DAY and r.chance(0.04):
            x["drift"] = HOUR * r.pick((-2, -1, 1, 2)) + x["drift"]
        arrivals.execute("INSERT INTO arrivals VALUES (?, ?, ?)", (x["drop"], x["tap_msg"], s.stamp(x["received"])))
    windows.commit()
    arrivals.commit()


def facts(s, found):
    """What is true of each stop, and what the released code makes of it."""
    for x in found:
        rnd = x["round"]
        x["night"] = x["true"][1] <= x["true"][0]
        x["arrived"] = x["received"] // 1000 * 1000
        x["real"] = x["tap"] // 1000 * 1000
        x["minutes"] = late_minutes(x["arrived"], s.at(x["day"], x["window"][1]))
        x["true_minutes"] = late_minutes(x["real"], x["true_end"])
        x["is_late"] = x["true_minutes"] > GRACE
        x["code_late"] = x["minutes"] > GRACE
        share_code = max(0, (rnd["went"] - rnd["planned"]) // MINUTE)
        share_true = max(0, (rnd["went"] - max(rnd["planned"], rnd["came"])) // MINUTE)
        x["share_code"], x["share_true"] = share_code, share_true
        x["gate_matters"] = rnd["carrier"] != "own" and rnd["came"] > rnd["planned"]
        x["charge"], x["credit"], x["hand"], x["object"] = None, None, False, None
        x["should_charge"] = rnd["carrier"] != "own" and x["true_minutes"] - share_true > GRACE


def released(s, found):
    """What the released runs, the transfers, the invoices, the office and the accountant made of it all."""
    credits, charges, books = s.store(SW, "wait_credits"), s.store(SW, "wait_charges"), s.store(LS, "wait_books")
    r = s.stream("released")
    credit_no, charge_no, entry_no = r.between(41000, 44000), r.between(52000, 55000), r.between(61000, 64000)
    made_credits, made_charges = {}, {}
    have_entry = set()
    entries, handed, lines = [], {}, []
    by_day = {}
    for x in found:
        by_day.setdefault(x["day"], []).append(x)

    def hand_in(ref, kind, account, cents, day, ms, who):
        books.execute("INSERT INTO incoming (ref, kind, account, cents, day) VALUES (?, ?, ?, ?, ?)",
                      (ref, kind, account, cents, s.day(day)))
        handed[ref] = (kind, account, cents)
        s.log("wait-books", "wb-1", ms, "INFO", "books", "handed in ref=%s kind=%s account=%s cents=%d who=%s" % (
            ref, kind, account, cents, who), *lines)

    def credit(x, day, ms, who):
        nonlocal credit_no
        credit_no += r.between(1, 3)
        ident = "WC-%d" % credit_no
        row = {"id": ident, "x": x, "made": day, "who": who, "state": "open", "sent": None}
        made_credits[ident] = row
        x["credit"] = row
        hand_in(ident, "credit", x["shop"], CREDIT, day, ms + 30, "run" if who == "run" else "desk")
        return row

    for day in range(FIRST_DAY, 1):
        monday = weekday(day) == 0
        # support, the evening after, by hand
        for x in [x for x in by_day.get(day - 1, []) if x["forced"] == "hand"]:
            x["hand"] = True
            row = credit(x, day - 1, s.at(day - 1, "17:00") + r.between(0, 900000), DESK)
            s.log("wait-credits", "wk-1", s.at(day - 1, "17:00") + r.between(0, 900000), "INFO", "desk",
                  "credit by hand credit=%s drop=%s order=%s cents=%d who=desk" % (row["id"], x["drop"], x["order"], CREDIT))
        ms = s.at(day, "04:00") + r.between(200, 900)
        for x in sorted(by_day.get(day - 1, []), key=lambda x: x["drop"]):
            if not x["code_late"] or x["credit"]:
                continue
            row = credit(x, day, ms, "run")
            ms += r.between(3, 25)
            x["credit_line"] = ms
        for x in sorted(by_day.get(day - 1, []), key=lambda x: x["drop"]):
            if x["code_late"]:
                s.log("wait-charges", "wh-1", s.at(day, "04:05") + r.between(200, 90000), "INFO", "feed",
                      "late taken over drop=%s route=%s minutes=%d" % (x["drop"], x["round"]["route"], x["minutes"]))
        ms = s.at(day, "04:10") + r.between(200, 900)
        for x in sorted(by_day.get(day - 1, []), key=lambda x: x["drop"]):
            if x["code_late"] and x["round"]["carrier"] != "own" and x["minutes"] - x["share_code"] > GRACE:
                charge_no += r.between(1, 3)
                ident = "HC-%d" % charge_no
                row = {"id": ident, "x": x, "made": day, "state": "open", "cents": CHARGE, "invoiced": None, "line": ms + 5}
                made_charges[ident] = row
                x["charge"] = row
                ms += r.between(3, 25)
                hand_in(ident, "charge", x["round"]["carrier"], CHARGE, day, ms + 20, "run")
        # the books of the night
        ms = s.at(day, "04:30") + r.between(200, 900)
        for ref, (kind, account, cents) in sorted(handed.items()):
            if ref in have_entry:
                continue
            have_entry.add(ref)
            entry_no += r.between(1, 3)
            ident = "WE-%d" % entry_no
            amount = -cents if kind == "credit" else cents
            entries.append({"id": ident, "account": account, "kind": kind, "ref": ref, "cents": amount, "day": day,
                            "corrects": None})
            ms += r.between(3, 20)
        if monday:
            transfer = [c for c in made_credits.values() if c["state"] == "open"]
            word = "wallet transfer" if day >= WALLET_DAY else "transfer sent"
            s.log("wait-credits", "wk-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "%s credits=%d cents=%d" % (word, len(transfer), CREDIT * len(transfer)),
                  *(["not-wallet"] if day >= WALLET_DAY else []))
            for c in transfer:
                c.update(state="sent", sent=day)
            open_charges = [c for c in made_charges.values() if c["state"] == "open"]
            s.log("wait-charges", "wh-1", s.at(day, "07:00") + r.between(300, 3000), "INFO", "invoice",
                  "invoices sent charges=%d" % len(open_charges))
            for c in open_charges:
                c.update(state="invoiced", invoiced=day)
        # the office, later in the morning, where a carrier objects to a charge that is right
        if OBJECT_DAY <= day < 0:
            fits = [c for c in made_charges.values() if c["made"] == day and c["x"]["should_charge"] and c["x"]["held"] == 0
                    and not c["x"]["night"] and not c["x"]["stale"] and not c["x"]["gate_matters"] and not c["x"]["split"]
                    and c["x"]["forced"] is None]
            for n in range(min(2, len(fits))):
                c = r.pick(fits)
                fits.remove(c)
                c["cents"] = 0 if (n + day) % 2 == 0 else 200
                c["x"]["object"] = c["cents"]
                ms = s.at(day, "11:00") + r.between(0, 1800000)
                lines.append("object-line")
                hand_in(c["id"], "charge", c["x"]["round"]["carrier"], c["cents"], day, ms, "office")
                lines.pop()
                s.log("wait-charges", "wh-1", ms - 50, "INFO", "office",
                      "charge lowered charge=%s drop=%s cents=%d who=office" % (c["id"], c["x"]["drop"], c["cents"]),
                      "object-line")
    # the accountant gave a few charges back by hand
    settled = sorted((c for c in made_charges.values() if c["made"] <= -7 and c["x"]["should_charge"] and c["x"]["object"] is None
                      and not c["x"]["night"] and c["x"]["forced"] is None and not c["x"]["split"] and c["x"]["held"] == 0),
                     key=lambda c: c["id"])
    s.hand_charges = []
    for c in settled[3::41][:3]:
        entry_no += r.between(1, 3)
        first = next(e for e in entries if e["ref"] == c["id"])
        entries.append({"id": "WE-%d" % entry_no, "account": first["account"], "kind": "hand", "ref": c["id"],
                        "cents": -first["cents"], "day": -4, "corrects": first["id"]})
        s.hand_charges.append(c["id"])
        c["hand"] = True
    for e in sorted(entries, key=lambda e: e["id"]):
        books.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (
            e["id"], e["account"], e["kind"], e["ref"], e["cents"], s.day(e["day"]), e["corrects"]))
    for monday in (-11, -4):
        for account in SHOPS + CARRIERS:
            cents = sum(e["cents"] for e in entries if e["account"] == account and monday - 7 <= e["day"] < monday)
            ident = "WS-%s-%s" % (account, s.day(monday - 7).replace("-", ""))
            books.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, account, s.day(monday - 7), cents,
                                                                            s.day(monday)))
            s.log("wait-books", "wb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents))
    s.entries = entries
    for x in found:
        credits.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            x["drop"], x["order"], x["shop"], s.day(x["day"]), x["round"]["hall"], x["round"]["route"],
            x["round"]["carrier"], x["window"][0], x["window"][1], s.stamp(x["arrived"])))
        if x["code_late"]:
            charges.execute("INSERT INTO lates VALUES (?, ?, ?, ?, ?, ?, ?)", (
                x["drop"], x["order"], x["round"]["carrier"], x["round"]["hall"], x["round"]["route"], s.day(x["day"]),
                x["minutes"]))
    for c in sorted(made_credits.values(), key=lambda c: c["id"]):
        x = c["x"]
        credits.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            c["id"], x["drop"], x["order"], x["shop"], s.day(x["day"]), CREDIT, c["state"], s.day(c["made"]),
            None if c["sent"] is None else s.day(c["sent"]), c["who"]))
    for c in sorted(made_charges.values(), key=lambda c: c["id"]):
        x = c["x"]
        charges.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            c["id"], x["drop"], x["round"]["carrier"], s.day(x["day"]), c["cents"], c["state"], s.day(c["made"]),
            None if c["invoiced"] is None else s.day(c["invoiced"])))
    for conn in (credits, charges, books):
        conn.commit()
    s.credits, s.charges = made_credits, made_charges


def gates(s, all_rounds):
    """What the gates of the halls sent to the charges and to the count of the room."""
    charges, room = s.store(SW, "wait_charges"), s.store(LS, "wait_gates")
    r = s.stream("gates")
    number, totals, sheet = r.between(330000, 360000), {}, []
    for rnd in all_rounds:
        day = rnd["day"]
        plan, came, went = rnd["planned"], rnd["came"], rnd["went"]
        for kind, at, sent in (("plan", plan, s.at(day, "05:00") + r.between(0, 600000)), ("in", came, came + r.between(100, 2000)),
                              ("out", went, went + r.between(100, 2000))):
            number += r.between(1, 3)
            msg = "GM-%d" % number
            tags, seen = [], []
            if kind == "in" and came > plan:
                tags, seen = ["late-in", "gate-line", "gate"], ["gate"]
                sheet.append("%s,%s,%s" % (rnd["route"], s.day(day), s.stamp(at)))
            if kind != "plan":
                # what a scanner said: of a van with a charge missing, and of Tilburg's new ones, whose times are right
                both = []
                if rnd.get("hurt"):
                    both += ["utrecht-harm"] if rnd["hall"] == "utr" else []
                    both += ["before-scanners"] if day < SCANNER_DAY else []
                if rnd["hall"] == "til" and day >= SCANNER_DAY:
                    both.append("clock-right")
                tags, seen = tags + both, seen + both
            elif rnd["hall"] == "til" and day >= SCANNER_DAY:
                tags = ["gate-plan"]
            s.log("wait-charges", "wh-1", sent, "INFO", "gate", "gate message msg=%s kind=%s route=%s hall=%s day=%s at=%s" % (
                msg, kind, rnd["route"], rnd["hall"], s.day(day), s.stamp(at)), *tags)
            if kind != "plan":
                s.log("wait-gates", "wg-1", sent + 40, "INFO", "room", "gate seen msg=%s kind=%s route=%s hall=%s day=%s at=%s" % (
                    msg, kind, rnd["route"], rnd["hall"], s.day(day), s.stamp(at)), *seen)
        charges.execute("INSERT INTO gate VALUES (?, ?, ?, ?, ?)", (rnd["route"], s.day(day), rnd["hall"], s.stamp(plan),
                                                                 s.stamp(went)))
        vans, minutes = totals.get((rnd["hall"], day), (0, 0))
        totals[(rnd["hall"], day)] = (vans + 1, minutes + (went // 1000 - came // 1000) // 60)
    for (hall, day), (vans, minutes) in sorted(totals.items()):
        room.execute("INSERT INTO room VALUES (?, ?, ?, ?)", (hall, s.day(day), vans, minutes))
        s.log("wait-gates", "wg-1", s.at(day, "23:40") + r.between(300, 3000), "INFO", "room",
              "room counted hall=%s day=%s vans=%d minutes=%d" % (hall, s.day(day), vans, minutes))
    charges.commit()
    room.commit()
    s.sheet("gate", "route,day,came\n" + "".join(line + "\n" for line in sorted(sheet)))


def points(s):
    """The orders for pickup points: wired scanners, windows of the day, and the credits the released run made."""
    store = s.store(SW, "wait_points")
    r = s.stream("points")
    number, credit_no, rows = r.between(9100, 9900), r.between(2100, 2900), []
    for day in range(FIRST_DAY, 0):
        for _ in range(r.between(34, 46)):
            number += r.between(1, 3)
            starts = 60 * r.between(12, 20)
            late = r.chance(0.06)
            scanned = s.at(day) + (starts + (r.between(72, 120) if late else r.between(2, 66))) * MINUTE
            row = {"id": "PR-%d" % number, "order": "TD%08d" % r.between(90000000, 99999999), "day": day,
                   "starts": clock(starts), "ends": clock(starts + 60), "scanned": scanned, "credit": None}
            rows.append(row)
            store.execute("INSERT INTO ready VALUES (?, ?, ?, ?, ?, ?, ?)", (
                row["id"], row["order"], "P-%02d" % r.between(1, 12), s.day(day), row["starts"], row["ends"],
                s.stamp(scanned)))
            s.log("wait-points", "pt-1", scanned + r.between(100, 900), "INFO", "scan", "scan taken ready=%s order=%s scanned=%s" % (
                row["id"], row["order"], s.stamp(scanned)))
            if late_minutes(scanned // 1000 * 1000, s.at(day, row["ends"])) > GRACE:
                credit_no += 1
                row["credit"] = "PC-%d" % credit_no
                store.execute("INSERT INTO credits VALUES (?, ?, ?, ?, 'open', ?)",
                              (row["credit"], row["id"], row["order"], POINT_CREDIT, s.day(day + 1)))
                s.log("wait-points", "pt-1", s.at(day + 1, "04:20") + r.between(300, 9000), "INFO", "points",
                      "point credit made credit=%s ready=%s order=%s minutes=%d cents=%d" % (
                          row["credit"], row["id"], row["order"],
                          late_minutes(scanned // 1000 * 1000, s.at(day, row["ends"])), POINT_CREDIT))
        if day not in TRIAL_DAYS:
            continue
        # the lockers tried at night: the run takes the end of the window on the day it starts, so every one is paid
        t = s.stream("points", "trial", day)
        for n in range(16):
            number += t.between(1, 3)
            late = n % 8 == 7
            scanned = s.at(day) + (t.between(1520, 1540) if late else 23 * 60 + t.between(5, 110)) * MINUTE
            row = {"id": "PR-%d" % number, "order": "TD%08d" % t.between(90000000, 99999999), "day": day,
                   "starts": "23:00", "ends": "01:00", "scanned": scanned}
            credit_no += 1
            row["credit"] = "PC-%d" % credit_no
            rows.append(row)
            store.execute("INSERT INTO ready VALUES (?, ?, ?, ?, ?, ?, ?)", (
                row["id"], row["order"], "P-%02d" % (13 + n // 8), s.day(day), row["starts"], row["ends"], s.stamp(scanned)))
            store.execute("INSERT INTO credits VALUES (?, ?, ?, ?, 'open', ?)",
                          (row["credit"], row["id"], row["order"], POINT_CREDIT, s.day(day + 1)))
            tags = [] if late else ["night", "night-line", "not-wallet"]
            if not late:
                s.mark(row["credit"], "night")
                s.mark(row["credit"], "not-wallet")
            s.log("wait-points", "pt-1", scanned + t.between(100, 900), "INFO", "scan", "scan taken ready=%s order=%s scanned=%s" % (
                row["id"], row["order"], s.stamp(scanned)), *tags[:2])
            s.log("wait-points", "pt-1", s.at(day + 1, "04:20") + t.between(300, 9000), "INFO", "points",
                  "point credit made credit=%s ready=%s order=%s minutes=%d cents=%d" % (
                      row["credit"], row["id"], row["order"],
                      late_minutes(scanned // 1000 * 1000, s.at(day, row["ends"])), POINT_CREDIT), *tags)
    store.commit()
    return rows


def lines_of_the_day(s, found):
    """What the modules of the checkout and the settlement worker say about the stops, as it happens."""
    r = s.stream("lines")
    for x in found:
        day, rnd = x["day"], x["round"]
        for ms, msg, by, window in x["msgs"]:
            tags = []
            if by == "delay":
                tags = ["delay-line", "delay"] if x["stale"] else []
            s.log("wait-windows", "ww-%d" % (1 + int(x["drop"][3:]) % 2), ms + r.between(5, 90), "INFO", "windows",
                  "window message msg=%s drop=%s day=%s by=%s window=%s-%s" % (msg, x["drop"], s.day(day), by, window[0], window[1]),
                  *tags)
        for _ in range(r.pick((0, 1, 2, 2, 2, 3, 3))):
            s.log("wait-windows", "ww-%d" % r.between(1, 2), s.at(day, "07:00") + r.between(0, 12 * HOUR), "INFO", "account",
                  "window shown drop=%s device=%s" % (x["drop"], r.pick(("app", "app", "web"))))
        tags = ["held-line", "tap-held", "held"] if x["held"] else []
        s.log("wait-arrivals", "wa-1", x["received"] + r.between(5, 60), "INFO", "arrivals",
              "tap taken msg=%s drop=%s at=%s tapped=%s held=%d battery=%d" % (
                  x["tap_msg"], x["drop"], s.stamp(x["received"]), s.stamp(x["tap"] + x["drift"]), x["held"],
                  r.between(8, 100)), *tags)
        s.log("wait-credits", "wk-1", x["received"] + r.between(1500, 9000), "INFO", "feed",
              "delivery taken over drop=%s order=%s day=%s window=%s-%s arrived=%s" % (
                  x["drop"], x["order"], s.day(day), x["window"][0], x["window"][1], s.stamp(x["arrived"])))
    s.sheet("held", "msg,at,held\n" + "".join("%s,%s,%d\n" % (x["tap_msg"], s.stamp(x["received"]), x["held"])
                                        for x in sorted(found, key=lambda x: x["tap_msg"]) if x["held"]))


def made_lines(s, found):
    """The lines of the nightly runs, with the tags of what they spoiled."""
    r = s.stream("made lines")
    for row in sorted(s.credits.values(), key=lambda c: c["id"]):
        x = row["x"]
        if row["who"] != "run":
            continue
        s.log("wait-credits", "wk-1", x["credit_line"], "INFO", "run", "credit made credit=%s drop=%s order=%s minutes=%d cents=%d" % (
            row["id"], x["drop"], x["order"], x["minutes"], CREDIT), *x.get("credit_tags", []))
    for row in sorted(s.charges.values(), key=lambda c: c["id"]):
        x = row["x"]
        s.log("wait-charges", "wh-1", row["line"], "INFO", "charges",
              "charge made charge=%s drop=%s carrier=%s minutes=%d hall_minutes=%d cents=%d" % (
                  row["id"], x["drop"], x["round"]["carrier"], x["minutes"], x["share_code"], CHARGE), *x.get("charge_tags", []))


def judge(s, found):
    """Marks what each fault spoiled: records and, through credit_tags and charge_tags, the lines of the runs."""
    pairs = {}
    for x in found:
        pairs.setdefault((x["order"], x["day"]), []).append(x)
    for x in found:
        x["faults"] = set()
        rnd = x["round"]
        if x["held"]:
            x["faults"].add("held")
        if x["stale"]:
            x["faults"].add("delay")
        if x["night"]:
            x["faults"].add("night")
        if x["gate_matters"]:
            x["faults"].add("gate")
        if x["split"]:
            x["faults"].add("split")
        if x["object"] is not None:
            x["faults"].add("object")
    for (order, day), two in sorted(pairs.items()):
        if len(two) == 2 and all(x["credit"] for x in two):
            for x in two:
                x["double"] = True
    wrong = {}  # fault -> [(kind of id, id, x)]
    for x in found:
        rnd = x["round"]
        credit, charge = x["credit"], x["charge"]
        x.setdefault("credit_tags", [])
        x.setdefault("charge_tags", [])
        spoiled = []  # (fault, ident, x, line tags it belongs to)
        if x["held"]:
            spoiled.append(("held", x["drop"], None))
        if x["stale"]:
            spoiled.append(("delay", x["drop"], None))
        extra_credit = credit and not x["is_late"] and credit["who"] == "run"
        extra_charge = charge and not x["should_charge"]
        if credit and x.get("double") and not (credit["who"] != "run"):
            spoiled.append(("split", credit["id"], "credit"))
            spoiled.append(("split", x["drop"], None))
        if x["held"] and x["arrived"] != x["real"]:
            if extra_credit:
                spoiled.append(("held", credit["id"], "credit"))
            if extra_charge:
                spoiled.append(("held", charge["id"], "charge"))
        if x["night"]:
            if extra_credit:
                spoiled.append(("night", credit["id"], "credit"))
                spoiled.append(("night", x["drop"], None))
            if extra_charge:
                spoiled.append(("night", charge["id"], "charge"))
        if x["gate_matters"] and x["should_charge"] and not charge and x["code_late"] and not x["held"] and not x["night"]:
            spoiled.append(("gate", x["drop"], None))
            spoiled.append(("gate", "%s %s" % (rnd["route"], s.day(x["day"])), None))
        if x["object"] is not None:
            entry = next(e for e in s.entries if e["ref"] == charge["id"])
            spoiled.append(("object", entry["id"], None))
            spoiled.append(("object", charge["id"], "charge"))
        for name, ident, line in spoiled:
            record = {"held": "held", "delay": "delay", "night": "night", "gate": "gate", "split": "split",
                      "object": "object"}[name]
            tags = [record + "-line"]
            day = x["day"]
            made = (credit or {}).get("made", day + 1) if line == "credit" else day + 1
            tags_all = [name]
            wrong.setdefault(name, []).append((ident, x))
            if line == "credit":
                x["credit_tags"] += [name, record + "-line"]
                if made < WALLET_DAY:
                    x["credit_tags"].append("before-wallet")
                    s.mark(ident, "before-wallet")
                if credit["state"] == "open":
                    x["credit_tags"].append("not-wallet")
                    s.mark(ident, "not-wallet")
            elif line == "charge":
                x["charge_tags"] += [name, record + "-line"]
            s.mark(ident, record)
            # the delivery of two credits shows what they show: it was so before the wallet, or nothing went there yet
            if name == "split" and line is None:
                if credit.get("made", day + 1) < WALLET_DAY:
                    s.mark(ident, "before-wallet")
                if credit["state"] == "open":
                    s.mark(ident, "not-wallet")
            if name == "gate":
                rnd["hurt"] = True
            # an invoice that is off before the scanners, or in Utrecht, is not theirs: a charge that is missing too. A
            # credit of a customer says nothing about an invoice
            if line == "charge" or name == "gate" or (line is None and extra_charge and ident == x["drop"]):
                for tag, holds in (("before-scanners", day < SCANNER_DAY), ("utrecht-harm", rnd["hall"] == "utr")):
                    if holds:
                        s.mark(ident, tag)
                        if line:
                            x[line + "_tags"].append(tag)
    return wrong


def reports(s, found, rows):
    """The numbered list of HB-2650: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    pairs = {}
    for x in found:
        pairs.setdefault((x["order"], x["day"]), []).append(x)

    def pick(test, label, many=1):
        r = s.stream("report", label)
        fits = [x for x in found if x["order"] not in used and len(pairs[(x["order"], x["day"])]) == many and test(x)]
        if not fits:
            raise LookupError(label)
        x = r.pick(fits)
        used.add(x["order"])
        return x

    only = lambda x, *names: x["faults"] == set(names)
    ext = lambda x: x["round"]["carrier"] != "own"
    when = lambda x: s.day(x["day"])
    window = lambda x: "%s to %s" % x["true"]
    out = []
    x = pick(lambda x: only(x, "delay") and x["is_late"] and not x["credit"] and ext(x), "delay-1")
    out.append(("Order %s, %s: the van was well after the hour she was given, %s, and there is no 5.00." % (
        x["order"], when(x), window(x)), "delay"))
    x = pick(lambda x: only(x, "split") and x.get("double") and x["is_late"] and all(
        y["credit"] and y["credit"]["who"] == "run" and only(y, "split") for y in pairs[(x["order"], x["day"])]), "split-1", 2)
    out.append(("Order %s on %s: two lots of 5.00 came in, he says he is owed one and wants to know which is wrong." % (
        x["order"], when(x)), "split"))
    x = pick(lambda x: only(x, "night") and x["credit"] and not x["is_late"] and x["forced"] == "night", "night-1")
    out.append(("Order %s, %s, %s: the driver was there in the hour, she had the money anyway." % (
        x["order"], when(x), window(x)), "night"))
    x = pick(lambda x: only(x, "held") and x["charge"] and not x["should_charge"] and ext(x), "held-1")
    out.append(("%s: you charge us for the stop of order %s on %s. Our man says he was at the door inside the hour." % (
        x["round"]["carrier"].capitalize(), x["order"], when(x)), "held"))
    x = pick(lambda x: x["forced"] == "grace" and only(x) and not x["credit"], "grace")
    out.append(("Order %s, %s: the van came after %s and there is nothing for it." % (x["order"], when(x), x["true"][1]), None))
    x = pick(lambda x: only(x, "held") and x["credit"] and not x["is_late"] and x["credit"]["who"] == "run", "held-2")
    out.append(("Order %s, %s: 5.00 on the wallet for a van that was there while the customer was unpacking it in the hour." % (
        x["order"], when(x)), "held"))
    x = pick(lambda x: x["forced"] == "gate" and only(x, "gate") and not x["charge"] and x["should_charge"]
             and x["round"]["hall"] == "utr", "gate-1")
    out.append(("Dispatch: %s came to the Utrecht hall well late on %s for round %s. The customer of order %s was "
                "paid, and the carrier's invoice has nothing." % (x["round"]["carrier"].capitalize(), when(x),
                                                                 x["round"]["route"], x["order"]), "gate"))
    x = pick(lambda x: x["forced"] == "hall" and only(x) and x["charge"] and x["should_charge"], "hall-1")
    out.append(("%s: the stop of order %s on %s is on our account, but the van was kept waiting by your hall that morning." % (
        x["round"]["carrier"].capitalize(), x["order"], when(x)), None))
    x = pick(lambda x: only(x, "delay") and x["is_late"] and not x["credit"], "delay-2")
    out.append(("Order %s, got a message that the van was behind on %s, the van came in the new hour. Why nothing for the old "
                "one?" % (x["order"], when(x)), "delay"))
    x = pick(lambda x: only(x, "split") and x.get("double") and all(
        y["credit"] and y["credit"]["who"] == "run" and only(y, "split") and y["credit"]["state"] == "sent"
        for y in pairs[(x["order"], x["day"])]), "split-2", 2)
    out.append(("Shop in %s: our statement has two lots of 5.00 for order %s." % (x["shop"].capitalize(), x["order"]), "split"))
    x = pick(lambda x: only(x, "object") and x["object"] == 0, "object-1")
    out.append(("%s: you dropped the charge for order %s after we objected, our account still has it." % (
        x["round"]["carrier"].capitalize(), x["order"]), "object"))
    x = pick(lambda x: x["forced"] == "custom" and only(x) and not x["credit"] and x["tap"] > s.at(x["day"]) + (x["planner"] + 70)
             * MINUTE, "custom")
    out.append(("Order %s, %s: the van came long after %s and there is nothing for it." % (
        x["order"], when(x), clock(x["planner"] + 60)), None))
    x = pick(lambda x: only(x, "night") and x["charge"] and not x["should_charge"] and x["forced"] == "night" and ext(x),
             "night-2")
    out.append(("%s: charged for the stop of order %s on %s, evening round, and our man was inside the hour." % (
        x["round"]["carrier"].capitalize(), x["order"], when(x)), "night"))
    x = pick(lambda x: x["forced"] == "hand" and only(x) and x["hand"], "hand")
    out.append(("Order %s, %s: she says the van was half an hour late and the run gave her nothing." % (
        x["order"], when(x)), None))
    row = s.stream("report", "point").pick([p for p in rows if not p["credit"] and p["day"] >= -6])
    out.append(("Order %s for the pickup point, collected late in the evening of %s, promised %s to %s: no 2.50?" % (
        row["order"], s.day(row["day"]), row["starts"], row["ends"]), None))
    x = pick(lambda x: x["forced"] == "one" and only(x, "split") and x["is_late"] and x["credit"] and all(
        only(y, "split") for y in pairs[(x["order"], x["day"])]), "split-3", 2)
    out.append(("Order %s, %s: two vans, one of them late, and only one 5.00." % (x["order"], when(x)), None))
    x = pick(lambda x: only(x, "object") and x["object"] == 200, "object-2")
    out.append(("%s: the office halved the charge for order %s, your statement of account has the full 4.00." % (
        x["round"]["carrier"].capitalize(), x["order"]), "object"))
    x = pick(lambda x: only(x, "night") and x["credit"] and not x["is_late"] and x["forced"] == "night-after", "night-3")
    out.append(("Order %s, %s, %s: the driver rang a few minutes past twelve. An honest customer wants to know why 5.00 came." % (
        x["order"], when(x), window(x)), "night"))
    x = pick(lambda x: x["forced"] == "gate" and only(x, "gate") and not x["charge"] and x["should_charge"]
             and x["round"]["hall"] == "til", "gate-2")
    out.append(("Tilburg: the van of order %s on %s was not at our gate when it should have left. We pay the 5.00, does the "
                "carrier pay anything?" % (x["order"], when(x)), "gate"))
    weekly = {}
    for y in found:
        if y["forced"] == "weekly":
            weekly.setdefault(y["order"], []).append(y)
    order, two = next((order, two) for order, two in sorted(weekly.items()) if all(
        y["credit"] and only(y) for y in two) and len(two) == 2 and order not in used)
    out.append(("Shop in %s: standing order %s is on our account with two lots of 5.00." % (two[0]["shop"].capitalize(), order), None))
    return out


def tracker(s, lines, found):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2650, "bug", "open", s.at(-3, "09:40"), "Complaints about waiting for a delivery",
             "Customers, shops, carriers and the halls. I add to the list as they come in.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:05"),
               "It is the wallet. Since Saturday the credits go onto the wallet (wait-credits 1.2.0) and people get them "
               "more than once, that is the source of this."),
              (DESK, s.at(-2, "09:20"),
               "For the carriers I think it is Tilburg: the new gate scanners are there since Sunday and their clocks are off, so "
               "the invoices do not add up."),
              (DESK, s.at(-1, "16:30"),
               "20 now. They are not all the same thing and some are probably nothing. The people who called need an answer, "
               "so I want to know for each what it was.")], links=(2657, 2659))
    s.ticket(2651, "task", "done", s.at(-14, "10:15"), "Rounds until one at night",
             "The city centres want evening rounds that run past midnight. Windows go on as before, one hour: the last ones "
             "are 23:30 to 00:30.",
             [("Noor Haddou", s.at(-12, "11:10"), "The gates and the halls stay open for it. Loading for these rounds starts "
               "when the last day round is in, so the vans leave at nine in the evening, all of them together."),
              ("Mirela Dobre", s.at(-9, "14:00"), "First vans out tonight.")])
    s.ticket(2652, "task", "done", s.at(-18, "09:00"), "Big orders travel in two vans",
             "Big orders do not fit a van with the rest of the round. From now the planner can put one order in two vans, "
             "each with its own stop. The customer sees one order.",
             [("Sanne de Wit", s.at(-13, "15:45"), "What do I tell somebody who calls about half an order at the door? That the "
               "other half is in another van, and when that one is due. Both stops are on his account page."),
              ("Sander Kuipers", s.at(-11, "08:30"), "On from today.")])
    s.ticket(2653, "task", "done", s.at(-16, "13:20"), "A message when the van runs behind",
             "People ring because they do not know whether to wait. The planner now sends a new hour when a round is behind.",
             [("Mirela Dobre", s.at(-9, "09:10"), "It goes through wait-windows like the others, with by=delay, so the account "
               "page can show it. It is a warning: what we promised stays promised."),
              ("Mirela Dobre", s.at(-8, "08:00"), "On from today.")])
    s.ticket(2654, "task", "done", s.on("2026-02-02T09:30"), "Times of the taps we can trust",
             "A tap with the wrong time gives a credit nobody earned, and takes one somebody did earn.",
             [("Sander Kuipers", s.on("2026-02-03T11:00"), "Device clocks are hours off on some phones. Our server gets a tap "
               "within a second or two, so take the time of the server."),
              ("Mirela Dobre", s.at(-7, "07:45"), "New version of the drivers' app out this morning. Without signal it now keeps "
               "the tap and sends it when it has one again, so nothing gets lost any more.")])
    s.ticket(2655, "task", "done", s.at(-17, "11:40"), "Vans of the carriers sleep at their own yards",
             "The yard at the halls is full. From " + s.day(YARD_DAY) + " the carriers keep their vans at their own yards and "
             "drive in in the morning. What the hall holds them stays ours, what they do stays theirs.",
             [("Sander Kuipers", s.at(-10, "07:30"), "Started today.")])
    s.ticket(2656, "task", "done", s.at(-13, "14:25"), "Carriers can object to a charge",
             "Agreed with the carriers: they can object, the office lowers the charge or drops it to 0. The new amount goes to "
             "the books the way every charge does.",
             [(DESK, s.at(-6, "10:30"), "First ones came in, lowered them.")])
    s.ticket(2657, "task", "done", s.at(-10, "15:00"), "Credits onto the wallet",
             "Customers find a bank transfer of 5.00 silly. The credits go onto the wallet, from the next transfer.",
             [("Sander Kuipers", s.at(WALLET_DAY, "10:30"), "Released, the Monday transfer goes to the wallet.")])
    s.ticket(2658, "task", "open", s.at(-6, "11:50"), "Lockers at the stations filled at night",
             "From " + s.day(4) + " the lockers at the stations get a night filling: an order is to be there between 23:00 and "
             "01:00. Same scanners, same rules as the other points.",
             [("Joris Feenstra", s.at(-1, "09:15"), "Tried at the lockers P-13 and P-14 on the nights of %s and %s, both were "
               "filled. All the others follow on the date above." % (s.day(TRIAL_DAYS[0]), s.day(TRIAL_DAYS[1])))])
    s.ticket(2659, "task", "open", s.at(-5, "12:00"), "Figures for the quarter",
             "On %s I take the credits, the charges, the accounts of the shops and carriers, and the windows and arrivals out "
             "of the stores, as they stand then. What is on somebody's account that should not be ends up in the figures that "
             "way." % s.day(5))


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("wait-windows", CO, "1.0.0", "wait: the window a customer is told", "Mirela Dobre", -58, -57)
    out("wait-arrivals", CO, "1.0.0", "wait: the taps at the door", "Mirela Dobre", -58, -57)
    out("wait-credits", SW, "1.0.0", "wait: a credit for a van after its window", "Sander Kuipers", -57, -56)
    out("wait-charges", SW, "1.0.0", "wait: charge the carriers", "Sander Kuipers", -57, -56)
    out("wait-books", LS, "1.0.0", "wait: the books of credits and charges", "Noor Haddou", -55, -54)
    out("wait-gates", LS, "1.0.0", "wait: room at the gates", "Noor Haddou", -55, -54)
    out("wait-windows", CO, "1.1.0", PICK, "Mirela Dobre", -47, -46)
    out("wait-arrivals", CO, "1.1.0", CLOCK, "Mirela Dobre", -34, -33)
    out("wait-credits", SW, "1.0.1", NEXT, "Sander Kuipers", -30, -29)
    out("wait-charges", SW, "1.1.0", HELD, "Sander Kuipers", -28, -27)
    out("wait-points", SW, "1.0.0", POINTS_IN, "Sander Kuipers", -27, -26)
    out("wait-credits", SW, "1.1.0", WEEKLY, "Sander Kuipers", -22, -21)
    out("wait-books", LS, "1.1.0", SETTLED, "Noor Haddou", -20, -19)
    out("wait-credits", SW, "1.2.0", WALLET, "Sander Kuipers", -12, WALLET_DAY, "release-wallet")
    for env, day in (("staging", -41), ("prod", -40)):
        s.setting("wait-charges", env, s.at(day, "09:00"), "cents", CHARGE, "Noor Haddou", "agreed with the carriers")


def background(s):
    hosts = (("ww-1", "wait-windows"), ("ww-2", "wait-windows"), ("wa-1", "wait-arrivals"), ("wk-1", "wait-credits"),
             ("wh-1", "wait-charges"), ("pt-1", "wait-points"), ("wg-1", "wait-gates"), ("wb-1", "wait-books"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 12)):
            s.log("wait-credits", "wk-1", s.at(day, "06:00") + r.between(0, 14 * HOUR), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(20, 300))
        for _ in range(r.between(2, 8)):
            s.log("wait-windows", "ww-1", s.at(day, "06:00") + r.between(0, 14 * HOUR), "WARN", "planner",
                  "planner answered slowly seconds=%d" % r.between(5, 90))


def build(s):
    all_rounds = rounds(s)
    found = stops(s, all_rounds)
    force(s, found)
    held_at_random(s, found)
    windows_and_arrivals(s, found)
    facts(s, found)
    released(s, found)
    wrong = judge(s, found)
    lines_of_the_day(s, found)
    made_lines(s, found)
    gates(s, all_rounds)
    rows = points(s)
    background(s)
    lines = reports(s, found, rows)
    tracker(s, lines, found)
    releases(s)
    # the first day of a delivery whose records a fault spoiled, and the night after it: the first run that goes wrong
    def since(name):
        first = min(x["day"] for _, x in wrong[name])
        return s.day(first), s.day(first + 1)

    s.fault("held", (CO, CLOCK, [_TAKE_A]), since("held"), ("held",))
    s.fault("delay", (CO, PICK, [_TAKE_W]), since("delay"), ("delay",))
    s.fault("night", (SW, NEXT, [_RUN]), since("night"), ("night",))
    s.fault("gate", (SW, HELD, [_CHARGE, _GATE]), since("gate"), ("gate",))
    s.fault("split", (SW, WEEKLY, [_RUN]), since("split"), ("split",))
    # for the books also the night after that: the office lowers on the day the charge is made, the run after it misses it
    s.fault("object", (LS, SETTLED, [_BOOK]), since("object") + (s.day(min(x["day"] for _, x in wrong["object"]) + 2),),
            ("object",))
    s.lead("wallet", "the wallet, release 1.2.0 of wait-credits", r"wallet|1\.2\.0|2657", ["before-wallet", "not-wallet",
                                                                                        "release-wallet"])
    s.lead("scanners", "the new gate scanners in Tilburg", r"tilburg|scanner|gate clock", ["before-scanners", "utrecht-harm", "clock-right"])
    s.neighbour(SW, POINTS_IN)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
