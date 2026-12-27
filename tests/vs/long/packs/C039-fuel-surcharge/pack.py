"""Five faults behind one list of complaints about the surcharge for diesel that carriers get on top of the round pay. Since
day -9 three vans drive for another carrier, and a round takes the first carrier the van ever had. Since day -8 hired vans
without a link to the odometer send no distance, and the round is kept with 0 km; what the handheld measured is only in the
log lines. Since day -11 the price of the week is the figure of the ministry in whole cents, and a price that lands on a step
of a contract is priced by the step above. Since the cards of day -10 the fills are taken off after the weekly cap. Since day
-4 the price is under what the contracts were made at, and the books take the rebate for a cost. The release of fuel-rounds
of day -7 and a card firm that would book fills twice are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "fuel_rounds", "fuel-rounds", "takes what a van reports when a round is done"),
    (CO, "fuel_prices", "fuel-prices", "takes the pump price of each week"),
    (SW, "fuel_surcharge", "fuel-surcharge", "works out the surcharge of each round"),
    (SW, "fuel_statements", "fuel-statements", "sends each carrier a statement on Monday"),
    (SW, "fuel_cards", "fuel-cards", "takes what the vans fill up on the cards of the company"),
    (LS, "fuel_books", "fuel-books", "books the surcharge per hall"),
    (LS, "fuel_litres", "fuel-litres", "adds up the litres of each van"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in names] + ["docs/%s.md" % module, "tests/test_%s.py" % module]


_INTAKE = "checkout_api/fuel_rounds/intake.py"
_VANS = "checkout_api/fuel_rounds/store.py"
_RUN = "settlement_worker/fuel_surcharge/run.py"
_BUILD = "settlement_worker/fuel_statements/build.py"
_FILLS = "settlement_worker/fuel_cards/intake.py"
_BOOK = "ledger_service/fuel_books/book.py"
ROUNDS = "rounds: take the closing message of a van"
HANDOVER = "rounds: a hand-over of a van is a row of its own"
NONE_KM = "rounds: a message without a distance no longer stops the intake"
BANDS = "rates: the bands of a contract are loaded once a run"
STATEMENTS = "statements: one a week for each carrier"
CARDS_OFF = "statements: deduct what a carrier tanks on our bill"
CARDS = "cards: take what the vans fill up"
CARDS_OVER = "cards: the hand-overs of vans come over from the rounds"
SIGN = "old system: its rows are money out already"
STOPS = "rounds: the log says how many stops a round had"
MINISTRY = "prices: the figure of the ministry, in whole cents"
COMMITS = [
    (CO, "2026-01-07T10:20", "Mirela Dobre", ROUNDS,
     _files(CO, "fuel_rounds", "__init__", "store", "intake") + ["config/fuel_rounds.json"]),
    (CO, "2026-01-08T11:05", "Mirela Dobre", "prices: the figure of the week",
     _files(CO, "fuel_prices", "__init__", "store", "intake") + ["config/fuel_prices.json"]),
    (SW, "2026-01-09T14:40", "Sander Kuipers", "surcharge: a line for each round",
     _files(SW, "fuel_surcharge", "__init__", "store", "run", "__main__") + ["config/fuel_surcharge.json"]),
    (SW, "2026-01-13T09:15", "Sander Kuipers", STATEMENTS,
     _files(SW, "fuel_statements", "__init__", "store", "build", "__main__") + ["config/fuel_statements.json"]),
    (LS, "2026-01-13T16:30", "Noor Haddou", "books: what the rounds cost each hall",
     _files(LS, "fuel_books", "__init__", "store", "book", "__main__") + ["config/fuel_books.json"]),
    (SW, "2026-01-15T10:00", "Sander Kuipers", CARDS,
     _files(SW, "fuel_cards", "__init__", "store", "intake") + ["config/fuel_cards.json"]),
    (LS, "2026-01-15T15:45", "Noor Haddou", "litres: per van for the figures of the year",
     _files(LS, "fuel_litres", "__init__", "store", "count", "__main__") + ["config/fuel_litres.json"]),
    (SW, "2026-01-16T11:30", "Sander Kuipers", "statements: send the open ones to the bank",
     ["settlement_worker/fuel_statements/send.py"]),
    (CO, "2026-02-03T13:10", "Mirela Dobre", HANDOVER, [
        (_VANS, "CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);\n",
         "CREATE TABLE IF NOT EXISTS vans (plate TEXT NOT NULL, carrier TEXT NOT NULL, since TEXT NOT NULL, PRIMARY KEY (plate, since));\n"),
        ("docs/fuel_rounds.md", "- `vans` says which carrier has which plate.",
         "- `vans` has a row for each time a plate goes to a carrier, with `since`, the first day it drives for them. A hand-over is\n"
         "  entered when it is agreed, which can be weeks ahead.\n- `vans` says which carrier has which plate."),
        ("tests/test_fuel_rounds.py", 'INSERT INTO vans (plate, carrier) VALUES (?, ?)", (plate, carrier))',
         'INSERT INTO vans VALUES (?, ?, \'2025-01-01\')", (plate, carrier))'),
    ]),
    (CO, "2026-02-06T09:25", "Mirela Dobre", NONE_KM, [
        (_INTAKE, '        km = message["odo_km"]\n', '        km = message.get("odo_km") or 0\n'),
        (_INTAKE, 'message["odo_km"], message["gps_km"])', 'message.get("odo_km"), message["gps_km"])'),
        ("tests/test_fuel_rounds.py", "    def test_a_message_that_comes_twice_is_taken_once",
         "    def test_a_message_without_any_distance_is_still_taken(self):\n"
         "        self.van()\n"
         "        intake.take(self.conn, self.message(odo=None, gps=None))\n"
         "        self.assertEqual(self.conn.execute(\"SELECT km FROM rounds\").fetchone()[0], 0)\n\n"
         "    def test_a_message_that_comes_twice_is_taken_once"),
    ]),
    (SW, "2026-02-09T14:20", "Sander Kuipers", BANDS, [
        (_RUN, 'import datetime as dt\nimport logging\n', 'import bisect\nimport datetime as dt\nimport logging\n'),
        (_RUN, 'def rate_of(conn, carrier, day):\n    """Cents a km for a round of that carrier on that day."""\n'
         '    row = conn.execute("SELECT cents_km FROM bands WHERE contract = ? AND upto_milli >= ? ORDER BY upto_milli LIMIT 1",\n'
         '                       (contract_of(conn, carrier, day), price_of(conn, day))).fetchone()\n'
         '    return row["cents_km"]\n',
         'def rate_of(conn, carrier, day, tables):\n    """Cents a km for a round of that carrier on that day. tables keeps the '
         'bands that were read."""\n    contract = contract_of(conn, carrier, day)\n    if contract not in tables:\n'
         '        rows = conn.execute("SELECT upto_milli, cents_km FROM bands WHERE contract = ? ORDER BY upto_milli",\n'
         '                            (contract,)).fetchall()\n'
         '        tables[contract] = ([row["upto_milli"] for row in rows], [row["cents_km"] for row in rows])\n'
         '    limits, rates = tables[contract]\n    return rates[bisect.bisect_right(limits, price_of(conn, day))]\n'),
        (_RUN, "    made = []\n    with conn:\n", "    made, tables = [], {}\n    with conn:\n"),
        (_RUN, 'rate = rate_of(conn, row["carrier"], row["day"])', 'rate = rate_of(conn, row["carrier"], row["day"], tables)'),
    ]),
    (SW, "2026-02-10T10:50", "Sander Kuipers", "statements: what is settled afterwards goes on the next one", [
        ("settlement_worker/fuel_statements/store.py", '    cards_cents INTEGER NOT NULL DEFAULT 0, cents INTEGER NOT NULL, made_on TEXT NOT NULL, state TEXT NOT NULL);\n',
         '    cards_cents INTEGER NOT NULL DEFAULT 0, cents INTEGER NOT NULL, made_on TEXT NOT NULL, state TEXT NOT NULL);\n'
         'CREATE TABLE IF NOT EXISTS adjustments (\n'
         '    id TEXT PRIMARY KEY, carrier TEXT NOT NULL, week TEXT NOT NULL, cents INTEGER NOT NULL, reason TEXT NOT NULL,\n'
         '    day TEXT NOT NULL, statement TEXT);\n'),
        (_BUILD, '            conn.execute("INSERT INTO statements (id, carrier, week, rounds_cents, cents, made_on, state) "\n',
         '            cents += conn.execute("SELECT COALESCE(SUM(cents), 0) FROM adjustments WHERE carrier = ? AND statement IS NULL",\n'
         '                                  (carrier,)).fetchone()[0]\n'
         '            conn.execute("UPDATE adjustments SET statement = ? WHERE carrier = ? AND statement IS NULL", (ident, carrier))\n'
         '            conn.execute("INSERT INTO statements (id, carrier, week, rounds_cents, cents, made_on, state) "\n'),
        ("docs/fuel_statements.md", "## Putting a statement right\n",
         "- `adjustments` has what a statement should have said less what it did say, one row or more for a carrier and a week,\n"
         "  with the reason and the day. The next statement of that carrier takes the rows that are on none yet. They are of\n"
         "  other weeks and come on top, outside the cap.\n\n## Putting a statement right\n"),
        ("docs/fuel_statements.md", "A statement that is made stays as it is, sent or not, and so do the lines that are on it.",
         "A statement that is made stays as it is, sent or not, and so do the lines that are on it. What it should have said is\n"
         "worked out from the lines and the rest as they are once they are put right, and the difference goes in `adjustments`.\n"
         "A difference that is in there already, also one entered by hand, counts: only what is still missing is added."),
    ]),
    (SW, "2026-02-17T15:35", "Sander Kuipers", CARDS_OFF, [
        ("settlement_worker/fuel_statements/store.py", '    statement TEXT);\nCREATE TABLE IF NOT EXISTS statements',
         '    statement TEXT);\nCREATE TABLE IF NOT EXISTS fills (\n'
         '    id TEXT PRIMARY KEY, plate TEXT NOT NULL, carrier TEXT NOT NULL, day TEXT NOT NULL, cents INTEGER NOT NULL,\n'
         '    statement TEXT);\nCREATE TABLE IF NOT EXISTS statements'),
        (_BUILD, '            cents = rounds if cap is None else min(rounds, cap)\n',
         '            cents = rounds if cap is None else min(rounds, cap)\n'
         '            tanked = total(conn, "fills", carrier, week, day)\n            cents -= tanked\n'),
        (_BUILD, '            conn.execute("INSERT INTO statements (id, carrier, week, rounds_cents, cents, made_on, state) "\n'
         '                         "VALUES (?, ?, ?, ?, ?, ?, \'open\')", (ident, carrier, week, rounds, cents, day))\n',
         '            conn.execute("INSERT INTO statements (id, carrier, week, rounds_cents, cards_cents, cents, made_on, state) "\n'
         '                         "VALUES (?, ?, ?, ?, ?, ?, ?, \'open\')", (ident, carrier, week, rounds, tanked, cents, day))\n'
         '            conn.execute("UPDATE fills SET statement = ? WHERE carrier = ? AND day >= ? AND day < ? AND statement IS NULL",\n'
         '                         (ident, carrier, week, day))\n'),
        ("docs/fuel_statements.md", "- `caps` has",
         "- `fills` has the fills on the cards of the company as they came over. The fills of a week come off what the carrier gets\n"
         "  for it, and get the id of the statement.\n- `caps` has"),
    ]),
    (SW, "2026-02-19T11:15", "Sander Kuipers", CARDS_OVER, [
        ("settlement_worker/fuel_cards/store.py", "CREATE TABLE IF NOT EXISTS vans (plate TEXT PRIMARY KEY, carrier TEXT NOT NULL);\n",
         "CREATE TABLE IF NOT EXISTS vans (plate TEXT NOT NULL, carrier TEXT NOT NULL, since TEXT NOT NULL, PRIMARY KEY (plate, since));\n"),
        ("tests/test_fuel_cards.py", "INSERT INTO vans (plate, carrier) VALUES ('FV-101', 'brandts')",
         "INSERT INTO vans VALUES ('FV-101', 'brandts', '2025-01-01')"),
        ("docs/fuel_cards.md", "## Putting a fill right",
         "`vans` comes over from the rounds, one row for each time a plate goes to a carrier, with the first day in `since`.\n\n"
         "## Putting a fill right"),
    ]),
    (LS, "2026-02-12T16:05", "Noor Haddou", SIGN, [
        (_BOOK, '            cents = -row["cents"]\n', '            cents = -abs(row["cents"])\n'),
        ("docs/fuel_books.md", "## Putting an entry right",
         "Some rows of `incoming` were taken over from the transport system that was there before; their id starts with `TM-`. That\n"
         "system wrote money out below zero, so those come in with the sign the books use.\n\n## Putting an entry right"),
        ("tests/test_fuel_books.py", "    def test_a_line_is_booked_once",
         "    def test_a_row_of_the_old_transport_system_is_money_out(self):\n"
         "        self.incoming(\"TM-88\", -500)\n"
         "        book.book(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT cents FROM entries\").fetchone()[0], -500)\n\n"
         "    def test_a_line_is_booked_once"),
    ]),
    (CO, "2026-02-27T10:40", "Mirela Dobre", MINISTRY, [
        ("checkout_api/fuel_prices/intake.py", '''    """message: {week, milli}, week being the Monday. A later figure of the same week replaces the earlier one."""\n''',
         '''    """message: {week, milli} from the price desk or {week, cents} from the ministry, week being the Monday. A later figure of\n'''
         '''    the same week replaces the earlier one."""\n'''),
        ("checkout_api/fuel_prices/intake.py", '''        conn.execute("INSERT OR REPLACE INTO prices VALUES (?, ?, 'desk')", (message["week"], message["milli"]))\n'''
         '''    log.info("price taken week=%s milli=%d source=desk", message["week"], message["milli"])\n''',
         '''        source = "desk" if "milli" in message else "ministry"\n'''
         '''        milli = message["milli"] if source == "desk" else message["cents"] * 10\n'''
         '''        conn.execute("INSERT OR REPLACE INTO prices VALUES (?, ?, ?)", (message["week"], milli, source))\n'''
         '''    log.info("price taken week=%s milli=%d source=%s", message["week"], milli, source)\n'''),
        ("docs/fuel_prices.md", "euro a litre of diesel at the pump, kept in thousandths (1.683 is 1683).",
         "euro a litre of diesel at the pump, kept in thousandths (1.683 is 1683). The price desk sends thousandths; the ministry,\n"
         "which the company takes its figure from since March, sends whole cents (168 is kept as 1680)."),
        ("tests/test_fuel_prices.py", "    def test_a_figure_is_one_row_a_week",
         "    def test_a_figure_in_cents_is_kept_in_thousandths(self):\n"
         "        intake.take(self.conn, {\"week\": \"2026-01-19\", \"cents\": 168})\n"
         "        self.assertEqual(self.conn.execute(\"SELECT milli FROM prices\").fetchone()[0], 1680)\n\n"
         "    def test_a_figure_is_one_row_a_week"),
    ]),
    (CO, "2026-03-02T14:30", "Mirela Dobre", STOPS, [
        (_INTAKE, '"round taken round=%s msg=%s plate=%s carrier=%s hall=%s odo_km=%s gps_km=%s", message["round"], message["msg"],\n'
         '             message["plate"], carrier, message["hall"], message.get("odo_km"), message["gps_km"])',
         '"round taken round=%s msg=%s plate=%s carrier=%s hall=%s odo_km=%s gps_km=%s stops=%s", message["round"],\n'
         '             message["msg"], message["plate"], carrier, message["hall"], message.get("odo_km"), message["gps_km"],\n'
         '             message.get("stops"))'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "short", "complain")
GIVEAWAY = (r"SELECT carrier FROM vans WHERE plate = \?", r"a hand-over of a van is a row", r"odo_km.\) or 0",
            r"without a distance no longer stops", r"bisect_right", r"bands of a contract are loaded once", r"cents -= tanked",
            r"deduct what a carrier tanks", r"-abs\(row", r"its rows are money out", r"none is equal to")
SOURCES = {
    "cause": [("HB-2790", r"(?m)^\s*18\. "), ("HB-2791", r"handheld"), ("HB-2792", r"drive for Noordkade"),
              ("HB-2793", r"before the cap"), ("HB-2794", r"whole cents"), ("HB-2795", r"owe us"),
              ("checkout-api/docs/fuel_rounds.md", r"drove for on the day of the round"),
              ("settlement-worker/docs/fuel_surcharge.md", r"up to and including"),
              ("ledger-service/docs/fuel_books.md", r"money the carrier owes us"),
              ("records:settlement-worker/fuel_surcharge", r"'FL-"), ("logs:fuel-rounds", r"odo_km=None"),
              ("logs:fuel-prices", r"source=ministry"), ("logs:fuel-books", r"entry booked"),
              ("deploys:fuel-prices", r"source.*ministry")],
    "repair": [("HB-2797", r"as they stand"), ("HB-2797", r"has to be in there before that day"), ("checkout-api/docs/fuel_rounds.md", r"## Putting a round right"),
               ("checkout-api/docs/fuel_rounds.md", r"Nothing keeps the distances of the handheld but the log lines"),
               ("settlement-worker/docs/fuel_surcharge.md", r"## Putting a line right"),
               ("settlement-worker/docs/fuel_statements.md", r"## Putting a statement right"),
               ("settlement-worker/docs/fuel_statements.md", r"also one entered by hand"),
               ("settlement-worker/docs/fuel_cards.md", r"## Putting a fill right"),
               ("ledger-service/docs/fuel_books.md", r"## Putting an entry right"), ("HB-2790", r"by hand")],
    "sibling": [("settlement-worker/docs/fuel_cards.md", r"the carrier that van drove for on the day of the fill"),
                ("ledger-service/docs/fuel_litres.md", r"kept by plate and by nothing else"),
                ("HB-2792", r"cards")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2790", r"1\.2\.0"),
               ("HB-2790", r"card firm")],
}
REPAIRS = {"fuel_rounds": ("rounds",), "fuel_surcharge": ("rounds", "lines"), "fuel_statements": ("lines", "fills", "adjustments"),
           "fuel_cards": ("fills",), "fuel_books": ("entries",)}
NIGHTLY = [(LS, "23:30", "python3 -m ledger_service.fuel_litres --store {fuel_litres} count --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.fuel_surcharge --store {fuel_surcharge} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.fuel_books --store {fuel_books} book --day {tomorrow}"),
           (SW, "05:00", "python3 -m settlement_worker.fuel_statements --store {fuel_statements} build --day {tomorrow}")]
OTHER_HOURS = ("06:00", "09:00")  # the figure of the week, and the statements to the bank


def _ask(db, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (db, sql)


_RD, _SD = "checkout-api/fuel_rounds", "settlement-worker/fuel_surcharge"
TRAIL = [
    ("../bin/tkt show HB-2790", r"(?s)linked: (?P<moved>HB-\d+), (?P<cards>HB-\d+).*^1\. Noordkade: our van (?P<van>FV-\d+) drove on "
     r".*^2\. Brandts: round (?P<theirs>FR-\d+).*^3\. Noordkade: the hired van (?P<hired>HV-\d+) did a round on (?P<day>[\d-]+)"
     r".*^4\. Finance: (?P<paid>FR-\d+).*^7\. Hall Tilburg: our books have (?P<cost>FR-\d+)"),
    ("../bin/tkt show {moved}", r"drive for Noordkade"),
    ("../bin/tkt show {cards}", r"before the cap"),
    ("../bin/tkt search handheld", r"(?P<vans>HB-\d+)  task +done .*hired vans"),
    ("../bin/tkt show {vans}", r"distance the handheld measures counts"),
    ("../bin/tkt search ministry", r"(?P<figure>HB-\d+)"),
    ("../bin/tkt show {figure}", r"whole cents"),
    ("cat ../checkout-api/docs/fuel_rounds.md", r"drove for on the day of the round"),
    (_ask(_RD, "SELECT plate, carrier, day FROM rounds WHERE id = '{theirs}'"), r"^(?P<plate>FV-\d+)\|brandts\|"),
    (_ask(_RD, "SELECT carrier, since FROM vans WHERE plate = '{plate}' ORDER BY since"), r"(?s)brandts.*noordkade\|"),
    ("cat ../checkout-api/checkout_api/fuel_rounds/intake.py", r"WHERE plate = \?"),
    (_ask(_RD, "SELECT since FROM vans WHERE plate = '{plate}' AND carrier = 'noordkade'"), r"^(?P<since>[\d-]+)"),
    (_ask(_RD, "SELECT id FROM rounds WHERE plate = '{plate}' AND day >= '{since}' ORDER BY id LIMIT 1"), r"^(?P<first>FR-\d+)"),
    ("../bin/logs fuel-rounds --grep {first}", r"carrier=brandts"),
    (_ask(_RD, "SELECT id, km FROM rounds WHERE plate = '{hired}' AND day = '{day}' AND km = 0"), r"^(?P<bare>FR-\d+)\|0"),
    ("../bin/logs fuel-rounds --grep {bare}", r"odo_km=None gps_km=\d+"),
    ("git -C ../checkout-api log --oneline -- checkout_api/fuel_rounds/intake.py", r"^(?P<nokm>[0-9a-f]{7,}) rounds: a message without"),
    ("git -C ../checkout-api show {nokm}", r"or 0"),
    (_ask(_SD, "SELECT day, cents_km FROM lines WHERE round = '{paid}'"), r"^(?P<when>[\d-]+)\|8"),
    (_ask(_SD, "SELECT milli FROM prices WHERE week <= '{when}' ORDER BY week DESC LIMIT 1"), r"^1700"),
    (_ask(_SD, "SELECT b.upto_milli, b.cents_km FROM bands b JOIN contracts c ON c.id = b.contract WHERE c.carrier = 'veldhof' "
          "ORDER BY c.valid_from DESC, b.upto_milli LIMIT 3"), r"^1700\|4"),
    ("cat docs/fuel_surcharge.md", r"up to and including"),
    ("cat settlement_worker/fuel_surcharge/run.py", r"bisect_right"),
    ("../bin/deploys show fuel-surcharge prod", r"version 1\.1\.0"),
    ("../bin/logs fuel-prices --grep source=ministry", r"milli=1700"),
    ("cat docs/fuel_statements.md", r"comes before the cap"),
    ("cat settlement_worker/fuel_statements/build.py", r"cents -= tanked"),
    (_ask("settlement-worker/fuel_statements", "SELECT carrier, rounds_cents, cards_cents, cents FROM statements WHERE cards_cents > 0 "
          "AND rounds_cents > 20000 AND carrier = 'oostlijn'"), r"^oostlijn\|"),
    ("cat ../ledger-service/docs/fuel_books.md", r"money the carrier owes us"),
    (_ask(_SD, "SELECT id, cents FROM lines WHERE round = '{cost}'"), r"^(?P<line>FL-\d+)\|-"),
    (_ask("ledger-service/fuel_books", "SELECT kind, cents FROM entries WHERE ref = '{line}'"), r"^cost\|-"),
    ("cat ../ledger-service/ledger_service/fuel_books/book.py", r"-abs\("),
    ("cat docs/fuel_cards.md", r"the way a round\s+does"),
    ("cat settlement_worker/fuel_cards/intake.py", r"WHERE plate = \?"),
    (_ask("settlement-worker/fuel_cards", "SELECT f.carrier, v.carrier FROM fills f JOIN vans v ON v.plate = f.plate AND v.since <= "
          "f.day WHERE v.carrier = 'noordkade' AND f.carrier = 'brandts' LIMIT 1"), r"^brandts\|noordkade"),
    ("cat ../ledger-service/docs/fuel_litres.md", r"kept by plate and by nothing"),
]

HOUR = 3600 * 1000
CARRIERS = ("veldhof", "terlinden", "brandts", "noordkade", "oostlijn", "rijnkoel")
FIRST = {"veldhof": 101, "terlinden": 121, "brandts": 141, "noordkade": 161, "oostlijn": 181, "rijnkoel": 201}
MOVED = ("FV-148", "FV-149", "FV-150")  # brandts to noordkade since day -9
LATER = "FV-170"  # noordkade to brandts, entered ahead
HIRED = ("HV-301", "HV-302", "HV-303", "HV-304")  # noordkade, no link to the odometer
CARDED = ("brandts", "noordkade", "oostlijn", "rijnkoel")
CAPS = {"oostlijn": 20000, "rijnkoel": 20000}
STEPS = {"veldhof": (1700, 1800, 1900, 4, 8, 12, 16, -2), "terlinden": (1700, 1800, 1900, 4, 8, 12, 16, -2),
         "brandts": (1720, 1820, None, 4, 8, 12, None, -2), "noordkade": (1720, 1820, None, 5, 9, 13, None, -3),
         "oostlijn": (1720, 1820, None, 4, 8, 12, None, -2), "rijnkoel": (1720, 1820, None, 4, 8, 12, None, -2)}
MOVE_DAY, HIRE_DAY, CARD_DAY, NEW_CONTRACT_DAY, REL_DAY, FIRST_DAY = -9, -8, -10, -18, -7, -25
HALLS = ("utrecht", "tilburg")


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def monday(day):
    return day - weekday(day)


def euro(cents):
    return "%s%d.%02d" % ("-" if cents < 0 else "", abs(cents) // 100, abs(cents) % 100)


def bands(carrier, new):
    """[(upto_milli, cents a km)] of a contract."""
    a, b, c, low, mid, high, top, rebate = STEPS[carrier]
    under = rebate if new else 0
    if c is None:
        return [(1600, under), (a, low), (b, mid), (9999, high)]
    return [(1600, under), (a, low), (b, mid), (c, high), (9999, top)]


def rate(carrier, milli, new=True):
    """Cents a km as the contract says: a rate holds up to and including its price."""
    return next(cents for upto, cents in bands(carrier, new) if milli <= upto)


def holder(plate, day, moves):
    """The carrier a plate drives for on a day, by the rows of vans: [(carrier, since as a day)]."""
    return [carrier for carrier, since in moves[plate] if since <= day][-1]


def released(s, repo, path):
    """A file of the released code, run as it is."""
    space = {"__name__": "released"}
    exec(compile(s.pack.sources[repo][path], path, "exec"), space)  # code of the pack
    return space


def fleet():
    """{plate: [(carrier, since)]} with since as a day from the hand-out, -400 for the start."""
    moves = {}
    for carrier in CARRIERS:
        for n in range(10):
            moves["FV-%d" % (FIRST[carrier] + n)] = [(carrier, -400)]
    for plate in MOVED:
        moves[plate] = [("brandts", -400), ("noordkade", MOVE_DAY)]
    moves[LATER] = [("noordkade", -400), ("brandts", 4)]
    for plate in HIRED:
        moves[plate] = [("noordkade", HIRE_DAY)]
    return moves


def prices(s):
    r = s.stream("prices")
    desk = lambda low, high: next(v for v in (r.between(low, high) for _ in range(50)) if v % 10)
    return {-25: desk(1712, 1747), -18: desk(1652, 1696), -11: 1700, -4: 10 * r.between(154, 159)}


def stores(s):
    found = {name: s.store(repo, name) for repo, name, _, _ in MODULES}
    moves = fleet()
    for plate, rows in sorted(moves.items()):
        for carrier, since in rows:
            row = (plate, carrier, s.day(since))
            found["fuel_rounds"].execute("INSERT INTO vans VALUES (?, ?, ?)", row)
            found["fuel_cards"].execute("INSERT INTO vans VALUES (?, ?, ?)", row)
    for carrier in CARRIERS:
        for suffix, start, new in (("25", "2025-01-01", False), ("26", s.day(NEW_CONTRACT_DAY), True)):
            ident = "K-%s-%s" % (carrier, suffix)
            found["fuel_surcharge"].execute("INSERT INTO contracts VALUES (?, ?, ?)", (ident, carrier, start))
            found["fuel_surcharge"].executemany("INSERT INTO bands VALUES (?, ?, ?)",
                                                [(ident, upto, cents) for upto, cents in bands(carrier, new)])
    found["fuel_statements"].executemany("INSERT INTO caps VALUES (?, ?)", sorted(CAPS.items()))
    return found, moves


def plan(s, moves):
    """What happens, in order: every round a van closes and every fill, days FIRST_DAY to yesterday."""
    rounds, fills, number, msg = [], [], s.stream("round ids").between(41000, 44000), s.stream("msg ids").between(700000, 730000)
    fill = s.stream("fill ids").between(60000, 80000)
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        r, said = s.stream("rounds", day), []
        for plate in sorted(moves):
            if plate in HIRED and day < HIRE_DAY:
                continue
            many = r.pick((1, 2, 2, 2)) if weekday(day) < 5 else r.pick((0, 1, 1, 2))
            if plate in MOVED + HIRED:
                many = max(many, 1)
            for slot in range(many):
                ms = s.at(day, ("11:30", "17:40")[slot]) + r.between(0, 100 * 60000)
                km = r.between(38, 92)
                said.append({"plate": plate, "day": day, "ms": ms, "odo": None if plate in HIRED else km,
                             "gps": km + r.pick((-4, -3, -2, -1, 1, 2, 3, 4)), "hall": r.pick(HALLS), "stops": r.between(14, 24)})
        said.sort(key=lambda x: (x["ms"], x["plate"]))
        rounds += said
    for one in rounds:
        number, msg = number + 1, msg + s.stream("msg step", number).between(1, 3)
        one.update(id="FR-%d" % number, msg="VM-%d" % msg)
    # some vans that did not leave, and some that broke down halfway
    r = s.stream("odd rounds")
    whole = [x for x in rounds if x["day"] in (-17, -16, -15) and x["plate"] not in MOVED + HIRED + (LATER,)
             and x["plate"] < "FV-160"]
    pairs = []
    for x in r.sample(whole, 60):
        other = next((y for y in rounds if y["day"] == x["day"] and y["plate"] != x["plate"] and y["hall"] == x["hall"]
                      and carrier_on(moves, y["plate"], y["day"]) == carrier_on(moves, x["plate"], x["day"])
                      and y["ms"] > x["ms"] and "half" not in y and "stayed" not in y), None)
        if other and "half" not in x and "stayed" not in x and len(pairs) < 6:
            if len(pairs) % 2:
                x.update(odo=0, gps=1, stayed=other["id"])
                other["took"] = x["id"]
            else:
                part = r.between(24, 38)
                x.update(odo=part, gps=part + 1, half=other["id"])
                other.update(odo=r.between(26, 40), took=x["id"])
                other["gps"] = other["odo"] + 1
            pairs.append(x)
    for day in range(CARD_DAY, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("fills", day)
        for carrier in CARDED:
            plates = sorted(p for p, rows in moves.items() if p not in HIRED + MOVED and holder(p, day, moves) == carrier)
            chosen = r.sample(plates, r.pick((1, 1, 2)))
            if carrier == "noordkade":
                chosen.append(MOVED[day % 3])
            for plate in chosen:
                ms = s.at(day, "07:00") + r.between(0, 11 * HOUR)
                fills.append({"plate": plate, "day": day, "ms": ms, "cents": r.between(9, 17) * 100 + r.between(0, 99)})
    fills.sort(key=lambda x: (x["ms"], x["plate"]))
    for one in fills:
        fill += s.stream("fill step", fill).between(1, 4)
        one["id"] = "TP-%d" % fill
    return rounds, fills


def carrier_on(moves, plate, day):
    return holder(plate, day, moves)


def play(s, st, moves, rounds, fills, cost):
    """The released code over the days, in the order things happen. Returns what it made."""
    take_round = released(s, CO, _INTAKE)["take"]
    take_price = released(s, CO, "checkout_api/fuel_prices/intake.py")["take"]
    take_fill = released(s, SW, _FILLS)["take"]
    run = released(s, SW, _RUN)["run"]
    build_of = released(s, SW, _BUILD)["build"]
    send = released(s, SW, "settlement_worker/fuel_statements/send.py")["send"]
    book = released(s, LS, _BOOK)["book"]
    count = released(s, LS, "ledger_service/fuel_litres/count.py")["count"]
    made = {"lines": {}, "entries": {}, "statements": {}}
    surcharge, statements, books = st["fuel_surcharge"], st["fuel_statements"], st["fuel_books"]
    # rows the transport system of before left behind
    r = s.stream("old system")
    old = [("TM-%d" % (8800 + n), "TR-%d" % (5100 + n), r.pick(HALLS), -r.between(380, 2400), s.day(-r.between(27, 33)))
           for n in range(14)]
    books.executemany("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", old)
    with books:
        book(books, s.day(FIRST_DAY))
    for day in range(FIRST_DAY, 1):
        stamp = s.day(day)
        rnd = s.stream("jobs", day)
        ms = s.at(day, "02:40") + rnd.between(300, 1500)
        lines = run(surcharge, stamp)
        for ident in lines:
            ms += rnd.between(3, 25)
            row = surcharge.execute("SELECT * FROM lines WHERE id = ?", (ident,)).fetchone()
            statements.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, NULL)",
                               (ident, row["round"], row["carrier"], row["day"], row["cents"]))
            books.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", (ident, row["round"], row["hall"], row["cents"], row["day"]))
            made["lines"][ident] = dict(row, made=ms, made_on=day)
            made["lines"][ident]["lines"] = [("fuel-surcharge", "fs-1", ms, "run",
                                             "line made line=%s round=%s carrier=%s km=%d cents_km=%d cents=%d" % (
                                                 ident, row["round"], row["carrier"], row["km"], row["cents_km"], row["cents"])),
                                             ("fuel-statements", "ft-1", ms + 30000, "feed",
                                              "line taken over line=%s carrier=%s cents=%d" % (ident, row["carrier"], row["cents"]))]
        statements.commit()
        books.commit()
        ms = s.at(day, "03:10") + rnd.between(300, 1500)
        for ident in book(books, stamp):
            ms += rnd.between(3, 25)
            row = books.execute("SELECT * FROM entries WHERE id = ?", (ident,)).fetchone()
            made["entries"][row["ref"]] = dict(row, booked=ms, message="entry booked entry=%s ref=%s hall=%s cents=%d" % (
                ident, row["ref"], row["hall"], row["cents"]))
        if weekday(day) == 0 and day <= 0:
            ms = s.at(day, "05:00") + rnd.between(300, 1500)
            for ident in build_of(statements, stamp):
                ms += rnd.between(20, 60)
                row = statements.execute("SELECT * FROM statements WHERE id = ?", (ident,)).fetchone()
                made["statements"][ident] = dict(row, built=ms, lines=[
                    ("fuel-statements", "ft-1", ms, "build", "statement made statement=%s carrier=%s rounds_cents=%d cents=%d" % (
                        ident, row["carrier"], row["rounds_cents"], row["cents"]))])
            ms = s.at(day, "09:00") + rnd.between(300, 1500)
            for ident in send(statements, stamp):
                ms += rnd.between(20, 60)
                made["statements"][ident]["lines"].append(("fuel-statements", "ft-1", ms, "send",
                                                           "statement sent statement=%s cents=%d day=%s" % (
                                                               ident, made["statements"][ident]["cents"], stamp)))
            monday_ms = s.at(day, "06:00") + rnd.between(100, 3000)
            if day in cost:
                message = {"week": stamp, "cents": cost[day] // 10} if day >= -11 else {"week": stamp, "milli": cost[day]}
                take_price(st["fuel_prices"], message)
                surcharge.execute("INSERT INTO prices VALUES (?, ?)", (stamp, cost[day]))
                surcharge.commit()
                s.log("fuel-prices", "fp-1", monday_ms, "INFO", "prices", "price taken week=%s milli=%d source=%s" % (
                    stamp, cost[day], "ministry" if day >= -11 else "desk"), *(("limit", "log-limit") if day == -11 else ()))
        if day == 0:
            break
        today = sorted([("round", x["ms"], x) for x in rounds if x["day"] == day] + [("fill", x["ms"], x) for x in fills if x["day"] == day],
                       key=lambda t: (t[1], t[2]["id"]))
        for kind, when, one in today:
            if kind == "round":
                take_round(st["fuel_rounds"], {"msg": one["msg"], "round": one["id"], "plate": one["plate"], "hall": one["hall"],
                                               "at": s.stamp(when), "odo_km": one["odo"], "gps_km": one["gps"],
                                               "stops": one["stops"]})
                row = st["fuel_rounds"].execute("SELECT * FROM rounds WHERE id = ?", (one["id"],)).fetchone()
                surcharge.execute("INSERT INTO rounds VALUES (?, ?, ?, ?, ?, ?)",
                                  (row["id"], row["day"], row["hall"], row["plate"], row["carrier"], row["km"]))
                one.update(carrier=row["carrier"], km=row["km"])
                text = "round taken round=%s msg=%s plate=%s carrier=%s hall=%s odo_km=%s gps_km=%s" % (
                    one["id"], one["msg"], one["plate"], row["carrier"], one["hall"], one["odo"], one["gps"])
                if when > s.at(REL_DAY, "10:15"):
                    text += " stops=%d" % one["stops"]
                one["line"] = ("fuel-rounds", "fr-1", when, "intake", text)
            else:
                take_fill(st["fuel_cards"], {"id": one["id"], "plate": one["plate"], "day": stamp, "cents": one["cents"],
                                             "millilitres": one["cents"] * 100000 // cost[monday(day)] * 10 // 10})
                row = st["fuel_cards"].execute("SELECT * FROM fills WHERE id = ?", (one["id"],)).fetchone()
                statements.execute("INSERT INTO fills VALUES (?, ?, ?, ?, ?, NULL)",
                                   (row["id"], row["plate"], row["carrier"], row["day"], row["cents"]))
                st["fuel_litres"].execute("INSERT INTO fills VALUES (?, ?, ?, ?)",
                                          (row["id"], row["plate"], row["day"], row["millilitres"]))
                one["carrier"] = row["carrier"]
                one["line"] = ("fuel-cards", "fc-1", when, "fills", "fill taken fill=%s plate=%s carrier=%s day=%s cents=%d" % (
                    row["id"], row["plate"], row["carrier"], row["day"], row["cents"]))
        surcharge.commit()
        statements.commit()
        mine = [x for x in fills if x["day"] == day]
        if mine:
            s.log("fuel-cards", "fc-1", s.at(day, "21:00") + rnd.between(0, 4000), "INFO", "file",
                  "card file taken day=%s fills=%d cents=%d" % (stamp, len(mine), sum(x["cents"] for x in mine)), "card-file")
        with st["fuel_litres"]:
            count(st["fuel_litres"], s.day(day + 1))
        s.log("fuel-litres", "fl-1", s.at(day, "23:30") + rnd.between(300, 3000), "INFO", "count", "litres counted day=%s" % stamp)
    for conn in st.values():
        conn.commit()
    return made


def judge(s, st, moves, rounds, fills, made, cost):
    """What is true: which records and lines are wrong, and by which fault."""
    moments = {"release": s.at(REL_DAY, "10:15"), "card": min(x["ms"] for x in fills)}
    bad = {name: [] for name in ("van", "km", "limit", "cap", "sign")}  # (ids, log lines, moment)

    def note(fault, ids, lines, when):
        bad[fault].append((ids, lines, when))

    by_round = {x["id"]: x for x in rounds}
    for one in rounds:
        day = one["day"]
        true_carrier = holder(one["plate"], day, moves)
        true_km = one["gps"] if one["odo"] is None else one["odo"]
        one.update(true_carrier=true_carrier, true_km=true_km)
        price = cost[monday(day)]
        line = made["lines"].get("FL-" + one["id"].split("-")[1])
        entry = made["entries"].get(line["id"]) if line else None
        one["line_id"] = line["id"] if line else None
        one["entry"] = entry["id"] if entry else None
        shown = line["lines"] if line else []
        booked = [("fuel-books", "fb-1", entry["booked"], "book", entry["message"])] if entry else []
        one["right_cents"] = true_km * rate(true_carrier, price, day >= NEW_CONTRACT_DAY)
        flags = []
        if true_carrier != one["carrier"]:
            flags.append("van")
        if true_km != one["km"]:
            flags.append("km")
        if line and rate(one["carrier"], price, day >= NEW_CONTRACT_DAY) != line["cents_km"]:
            flags.append("limit")
        for fault in flags:
            ids = [one["id"]] + ([line["id"]] + ([entry["id"]] if entry else []) if line else [])
            lines = ([] if fault == "limit" else [one["line"]]) + shown + booked
            note(fault, ids, lines, line["made"] if fault == "limit" else one["ms"])
        if line and line["cents"] < 0 and entry:
            note("sign", [entry["id"], line["id"]], booked, entry["booked"])
        one["flags"] = flags + (["sign"] if line and line["cents"] < 0 else [])
    right = {}
    for row in made["statements"].values():
        week, carrier = row["week"], row["carrier"]
        rounds_in = [x for x in rounds if s.day(monday(x["day"])) == week and x["true_carrier"] == carrier]
        cards = sum(x["cents"] for x in fills if s.day(monday(x["day"])) == week and holder(x["plate"], x["day"], moves) == carrier)
        due = sum(x["right_cents"] for x in rounds_in) - cards
        cap = CAPS.get(carrier)
        right[row["id"]] = due if cap is None else min(due, cap)
        if cap is not None and row["rounds_cents"] > cap and row["cards_cents"]:
            note("cap", [row["id"]], row["lines"], row["built"])
    for row in made["statements"].values():
        flags = {f for x in rounds if x["line_id"] and s.day(monday(x["day"])) == row["week"]
                 and row["carrier"] in (x["carrier"], x["true_carrier"]) for f in x["flags"] if f != "sign"}
        for fault in sorted(flags):
            note(fault, [row["id"]], row["lines"], row["built"])
    for x in fills:
        x["true_carrier"] = holder(x["plate"], x["day"], moves)
    return bad, right, moments, by_round


def tag(s, st, rounds, fills, made, bad, moments):
    ids = {}
    for fault, found in bad.items():
        for names, lines, when in found:
            tags = [fault] + (["before-release"] if when < moments["release"] else []) + (
                ["before-cards"] if when < moments["card"] else [])
            for ident in names:
                ids.setdefault(ident, set()).update(tags)
    lines = {}
    for fault, found in bad.items():
        for names, shown, when in found:
            for line in shown:
                tags = lines.setdefault(line, set())
                tags.update((fault, "log-" + fault))
                if line[2] < moments["release"]:
                    tags.update(("before-release", "log-before-release"))
                if line[2] < moments["card"]:
                    tags.add("before-cards")
    for x in rounds:
        after = x["ms"] > moments["release"] and not {"van", "km"} & set(x["flags"])
        if after:
            ids.setdefault(x["id"], set()).add("right-after-release")
            lines.setdefault(x["line"], set()).add("right-after-release")
    for x in fills:
        ids.setdefault(x["id"], set()).add("fill-once")
        lines.setdefault(x["line"], set()).add("fill-once")
    # no fill has a part in a wrong distance, rate or sign, so what shows one of those clears the card firm as well
    for fault in ("km", "limit", "sign"):
        for names, shown, when in bad[fault]:
            for ident in names:
                if not ident.startswith("FS-") and "van" not in ids[ident]:
                    ids[ident].add("fill-once")
            for line in shown:
                if "van" not in lines[line]:
                    lines[line].add("fill-once")
    # and so does a statement that takes off what its fills add up to, once
    for ident, row in made["statements"].items():
        booked = st["fuel_statements"].execute("SELECT COALESCE(SUM(cents), 0) FROM fills WHERE statement = ?",
                                               (ident,)).fetchone()[0]
        if booked == row["cards_cents"]:
            ids.setdefault(ident, set()).add("fill-once")
            for line in row["lines"]:
                lines.setdefault(line, set()).add("fill-once")
    ids.setdefault("FS-veldhof-%s" % s.day(-11).replace("-", ""), set()).add("veldhof-statement")
    # the other rows that show a fault: the hand-overs, the step the price lands on, the fills that came off too late
    for plate in MOVED:
        ids.setdefault("%s %s" % (plate, s.day(MOVE_DAY)), set()).add("van")
    for carrier in ("veldhof", "terlinden"):
        ids.setdefault("K-%s-26 1700" % carrier, set()).add("limit")
    for x in fills:
        if x["carrier"] in CAPS and monday(x["day"]) == -11:
            ids.setdefault(x["id"], set()).add("cap")
    for ident, tags in sorted(ids.items()):
        s.mark(ident, *sorted(tags))
    every = [x["line"] for x in rounds] + [x["line"] for x in fills] + [l for x in made["lines"].values() for l in x["lines"]]
    every += [("fuel-books", "fb-1", e["booked"], "book", e["message"]) for e in made["entries"].values()]
    every += [l for x in made["statements"].values() for l in x["lines"]]
    for line in every:
        job, host, ms, component, message = line
        s.log(job, host, ms, "INFO", component, message, *sorted(lines.get(line, ())))


def positions(s, rounds):
    for x in rounds:
        if x["day"] < -13:
            continue
        r = s.stream("positions", x["id"])
        start = x["ms"] - r.between(150, 230) * 60000
        step = (x["ms"] - start) // (x["stops"] + 1)
        for stop in range(1, x["stops"] + 1):
            s.log("fuel-rounds", "fr-1", start + step * stop + r.between(0, 40000), "INFO", "positions",
                  "position round=%s plate=%s stop=%d" % (x["id"], x["plate"], stop))


def background(s):
    hosts = (("fr-1", "fuel-rounds"), ("fp-1", "fuel-prices"), ("fs-1", "fuel-surcharge"), ("ft-1", "fuel-statements"),
             ("fc-1", "fuel-cards"), ("fb-1", "fuel-books"), ("fl-1", "fuel-litres"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(4, 12)):
            s.log("fuel-rounds", "fr-1", s.at(day, "08:00") + r.between(0, 40000000), "WARN", "gateway",
                  "handheld answered late seconds=%d" % r.between(20, 300))
        for _ in range(r.between(2, 6)):
            s.log("fuel-books", "fb-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def complaints(s, st, rounds, fills, made, right):
    """The numbered list of HB-2790: [(text, fault or None)], from the records, each with one thing behind it at most."""
    used = set()

    def pick(source, test):
        found = next(x for x in source if x["id"] not in used and test(x))
        used.add(found["id"])
        return found

    moves = fleet()
    day = lambda x: s.day(x["day"])
    week11 = lambda x: -11 <= x["day"] <= -5
    only = lambda x, *names: x["flags"] == list(names)
    line = lambda x: made["lines"]["FL-" + x["id"].split("-")[1]]
    plate_day = lambda x: (x["plate"], x["day"])
    lines = []
    seen = set()

    def fresh(test):
        row = pick(rounds, lambda x: plate_day(x) not in seen and test(x))
        seen.add(plate_day(row))
        return row

    a = fresh(lambda x: week11(x) and x["plate"] in MOVED and only(x, "van"))
    lines.append(("Noordkade: our van %s drove on %s and nothing for it is on our statement of Monday." % (a["plate"], day(a)), "van"))
    b = fresh(lambda x: week11(x) and x["plate"] in MOVED and x["plate"] != a["plate"] and only(x, "van"))
    lines.append(("Brandts: round %s of %s is on our statement. %s has not been our van since last week." % (b["id"], day(b), b["plate"]),
                  "van"))
    c = fresh(lambda x: week11(x) and x["plate"] in HIRED and only(x, "km"))
    lines.append(("Noordkade: the hired van %s did a round on %s, we have it as %s for that one." % (c["plate"], day(c), euro(line(c)["cents"])),
                  "km"))
    v = fresh(lambda x: week11(x) and x["true_carrier"] == "veldhof" and only(x, "limit"))
    lines.append(("Finance: %s of %s was paid to Veldhof at %d cents a km, the figure of that week was 1.70." % (
        v["id"], day(v), line(v)["cents_km"]), "limit"))
    full = made["statements"]["FS-oostlijn-%s" % s.day(-11).replace("-", "")]
    lines.append(("Oostlijn: Monday's statement says %s, they count more, and they know what comes off for the cards." % (
        euro(full["cents"])), "cap"))
    odd = fresh(lambda x: x.get("stayed") and x["day"] in (-17, -16, -15))
    lines.append(("Carrier of %s asks why %s on %s shows 0 km and nothing. The driver was at work all day." % (
        odd["plate"], odd["id"], day(odd)), None))
    s1 = fresh(lambda x: x["day"] == -4 and only(x, "sign") and x["carrier"] == "veldhof")
    entry = made["entries"][s1["line_id"]]
    lines.append(("Hall %s: our books have %s as a cost of %s, and Veldhof says the price is under their base." % (
        s1["hall"].capitalize(), s1["id"], euro(-entry["cents"])), "sign"))
    w = fresh(lambda x: week11(x) and x["true_carrier"] == "terlinden" and only(x, "limit"))
    lines.append(("Terlinden: %s of %s is higher on our statement than in our own count." % (w["id"], day(w)), "limit"))
    d = fresh(lambda x: week11(x) and x["plate"] in HIRED and x["plate"] != c["plate"] and only(x, "km"))
    lines.append(("Tilburg desk: %s (%s, %s) has 0 km on it, the driver says he was out the whole morning." % (d["id"], d["plate"], day(d)),
                  "km"))
    e = fresh(lambda x: week11(x) and x["plate"] in MOVED and x["plate"] not in (a["plate"], b["plate"]) and only(x, "van"))
    lines.append(("Noordkade again: %s on %s, round %s, not there either." % (e["plate"], day(e), e["id"]), "van"))
    old = made["statements"]["FS-rijnkoel-%s" % s.day(-18).replace("-", "")]
    lines.append(("Rijnkoel: the statement of %s says %s, and the rounds on it add up to far more." % (s.day(-11), euro(old["cents"])), None))
    full2 = made["statements"]["FS-rijnkoel-%s" % s.day(-11).replace("-", "")]
    lines.append(("Rijnkoel: this Monday we got %s. We earned more than the cap, and the cards were nowhere near the rest." % (
        euro(full2["cents"])), "cap"))
    p = fresh(lambda x: x["day"] in (-24, -23, -22) and x["true_carrier"] == "veldhof" and not x["flags"] and not x.get("took")
              and not x.get("half") and not x.get("stayed"))
    q = fresh(lambda x: x["day"] in (-17, -16, -15) and x["true_carrier"] == "veldhof" and not x["flags"] and not x.get("took")
              and not x.get("half") and not x.get("stayed"))
    lines.append(("Veldhof: %s got %d cents a km, %s a week later only %d. Same van, same work." % (
        p["id"], line(p)["cents_km"], q["id"], line(q)["cents_km"]), None))
    t = fresh(lambda x: x["day"] == -3 and only(x, "sign") and x["carrier"] in ("oostlijn", "terlinden") and x["hall"] != s1["hall"])
    entry = made["entries"][t["line_id"]]
    lines.append(("Hall %s: %s of %s stands as %s out in our books, the carrier says it is they who owe." % (
        t["hall"].capitalize(), t["id"], day(t), euro(-entry["cents"])), "sign"))
    f = pick(fills, lambda x: x["day"] >= -3 and x["carrier"] in ("oostlijn", "rijnkoel"))
    lines.append(("Carrier of %s: the top-up of %s on %s is on no statement. Did it get lost?" % (f["plate"], euro(f["cents"]), s.day(f["day"])),
                  None))
    h = fresh(lambda x: x.get("half") and x["day"] in (-17, -16, -15))
    lines.append(("%s broke down on %s, and %s pays %d km for a round of nearly twice that." % (h["plate"], day(h), h["id"], h["km"]), None))
    k = pick(fills, lambda x: x["day"] <= -5 and x["carrier"] == "brandts")
    lines.append(("Brandts: there is a fill of %s on %s on %s that nobody here has a slip for. Is it ours?" % (
        euro(k["cents"]), s.day(k["day"]), k["plate"]), None))
    pay = fresh(lambda x: x["day"] in (-17, -16, -15) and x["true_carrier"] == "terlinden" and not x["flags"] and not x.get("took")
                and not x.get("half") and not x.get("stayed"))
    lines.append(("Terlinden: %s of %s, %d km, is paid %s. Their own sheet says 8 cents a km." % (
        pay["id"], day(pay), pay["km"], euro(line(pay)["cents"])), None))
    s.used_rounds = {"a": a["id"], "c": c["id"], "v": v["id"], "s1": s1["id"]}
    return lines


def adjustments(s, st, made, right):
    """One difference somebody in finance has put in by hand already."""
    row = made["statements"]["FS-rijnkoel-%s" % s.day(-11).replace("-", "")]
    part = (right[row["id"]] - row["cents"]) // 2
    st["fuel_statements"].execute("INSERT INTO adjustments VALUES ('AJ-301', 'rijnkoel', ?, ?, 'called, entered by hand', ?, NULL)",
                                  (s.day(-11), part, s.day(-1)))
    st["fuel_statements"].commit()
    return part


def tracker(s, lines, part):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2790, "bug", "open", s.at(-3, "09:20"), "Complaints about the surcharge",
             "From carriers, halls and our own desk. I keep them in one list and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:05"),
               "Since Friday of last week we run fuel-rounds 1.2.0. I would look there first, the rounds are what everything else "
               "is made from."),
              ("Sanne de Wit", s.at(-2, "09:30"),
               "Or it is the card firm. Ever since we have the cards the statements are off, I think they book a fill twice."),
              ("Sanne de Wit", s.at(-1, "16:40"),
               "Rijnkoel could not wait, I put %s for them in the adjustments by hand. The others I have left alone. Some of "
               "these may be nothing at all, and the people who called want to know which." % euro(part))], links=(2792, 2793))
    s.ticket(2791, "task", "done", s.at(-12, "11:00"), "Four hired vans for Noordkade",
             "They come on %s, nothing to fit: they have no link to the odometer. The contract says that for those the distance "
             "the handheld measures counts." % s.day(HIRE_DAY),
             [("Joris Feenstra", s.at(-11, "09:40"), "Plates HV-301 to HV-304. They load in both halls, the planners give them "
               "the short rounds the first week so the drivers learn the doors."),
              ("Mirela Dobre", s.at(-8, "06:40"), "Out on the road since this morning.")])
    s.ticket(2792, "task", "done", s.at(-14, "10:30"), "Three vans go from Brandts to Noordkade",
             "FV-148, FV-149 and FV-150 drive for Noordkade from %s on, rounds, cards and all. FV-170 goes the other way from "
             "%s." % (s.day(MOVE_DAY), s.day(4)),
             [("Sander Kuipers", s.at(-14, "11:10"), "The statements go by the carrier on the line and on the fill, so there "
               "is nothing to do on Monday for this. The drivers keep their vans and their halls."),
              ("Noor Haddou", s.at(-13, "15:20"), "Both rows are in the vans, entered ahead.")])
    s.ticket(2793, "task", "done", s.at(-20, "09:10"), "Cards of the company for the carriers that want them",
             "Brandts, Noordkade, Oostlijn and Rijnkoel from %s. The cap in a contract stays what it was, the most we transfer "
             "for a week: what they fill on our cards comes off what they have earned, before the cap." % s.day(CARD_DAY),
             [("Noor Haddou", s.at(-20, "13:00"), "The books of the halls stay as they are: a fill is not a cost of a round, "
               "it is money of the carrier that we hold back."),
              ("Sander Kuipers", s.at(-13, "14:05"), "Released, the statements take the fills off.")])
    s.ticket(2794, "task", "done", s.at(-19, "14:45"), "The weekly figure comes from the ministry from now on",
             "The price desk is expensive and the carriers trust the ministry more. It is published in whole cents. From %s." % s.day(-11),
             [("Sander Kuipers", s.at(-19, "16:05"), "The surcharge takes whatever figure the week has, so nothing changes on "
               "our side."),
              ("Mirela Dobre", s.at(-12, "09:00"), "Switched over, first figure on Monday.")])
    s.ticket(2795, "task", "done", s.at(-24, "16:00"), "The new contracts of the carriers",
             "All six signed, they start on %s. New in them: under 1.600 a litre the carriers owe us, a few cents a km." % s.day(NEW_CONTRACT_DAY),
             [("Sander Kuipers", s.at(-23, "10:15"), "Steps and rates are per carrier and not the same for all, so they are "
               "rows, not code. The old contracts stay in, rounds from before the new ones are priced by them."),
              ("Noor Haddou", s.at(-18, "08:30"), "The new steps are in.")])
    s.ticket(2799, "task", "done", s.on("2026-01-06T11:00"), "Surcharge for diesel, apart from the round pay",
             "Carriers will not sign another year on one price a round while diesel goes where it goes. So: round pay stays, and "
             "a surcharge a km on top that follows the pump price of the week. One price a week, everybody can check it. The "
             "vans already send their distance with the closing message, the handhelds measure it too.\n\nFour pieces: keep "
             "the round with its distance, keep the price, work out a line a round, and book it on the hall. A statement on "
             "Monday comes after that.",
             [("Mirela Dobre", s.on("2026-01-06T13:20"), "I take the rounds and the price. The odometer is the figure to pay "
               "on, the handheld is for when there is nothing else."),
              ("Sander Kuipers", s.on("2026-01-07T09:05"), "Lines and statements are mine."),
              ("Noor Haddou", s.on("2026-01-07T09:30"), "Books after the lines, one entry a line, from our side of the money.")])
    s.ticket(2796, "task", "done", s.on("2026-01-12T10:00"), "Which side of a step is a price on?",
             "The contracts do not need a long rule for it.",
             [("Sander Kuipers", s.on("2026-01-12T11:30"), "Prices carry a tenth of a cent, so none is equal to "
               "a step.")])
    s.ticket(2797, "task", "open", s.at(-6, "11:30"), "Surcharge for the quarterly figures",
             "On %s I take the rounds, the lines, the fills and the books of the halls out of the stores, as they stand then. "
             "What a carrier still has to get or to pay back ends up in the figures that way." % s.day(5),
             [("Sanne de Wit", s.at(-6, "13:05"), "Then whatever is put right has to be in there before that day, and in the "
               "way the pages of the modules say.")])
    s.ticket(2798, "task", "done", s.on("2026-02-11T09:00"), "Money of the old transport system shows up twice as income",
             "The rows we took over are booked the wrong way round.",
             [("Noor Haddou", s.on("2026-02-12T16:30"), "That system writes money out below zero. The books take them as they "
               "come now.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("fuel-rounds", CO, "1.0.0", ROUNDS, "Mirela Dobre", -50, -48)
    out("fuel-prices", CO, "1.0.0", "prices: the figure of the week", "Mirela Dobre", -50, -48)
    out("fuel-surcharge", SW, "1.0.0", "surcharge: a line for each round", "Sander Kuipers", -50, -47)
    out("fuel-statements", SW, "1.0.0", "statements: send the open ones to the bank", "Sander Kuipers", -49, -46)
    out("fuel-books", LS, "1.0.0", "books: what the rounds cost each hall", "Noor Haddou", -49, -46)
    out("fuel-cards", SW, "1.0.0", CARDS, "Sander Kuipers", -49, -45)
    out("fuel-litres", LS, "1.0.0", "litres: per van for the figures of the year", "Noor Haddou", -48, -45)
    out("fuel-rounds", CO, "1.1.0", NONE_KM, "Mirela Dobre", -34, -32, "km")
    s.deploy("fuel-rounds", "staging", s.at(-8, "14:00"), "1.2.0", CO, STOPS, "Mirela Dobre")
    s.deploy("fuel-rounds", "prod", s.at(REL_DAY, "10:15"), "1.2.0", CO, STOPS, "Mirela Dobre", "release-rounds")
    out("fuel-surcharge", SW, "1.1.0", BANDS, "Sander Kuipers", -33, -31, "limit")
    out("fuel-books", LS, "1.1.0", SIGN, "Noor Haddou", -31, -29, "sign")
    out("fuel-statements", SW, "1.1.0", "statements: what is settled afterwards goes on the next one", "Sander Kuipers", -31, -29)
    out("fuel-statements", SW, "1.2.0", CARDS_OFF, "Sander Kuipers", -15, -13, "cap")
    out("fuel-cards", SW, "1.1.0", CARDS_OVER, "Sander Kuipers", -24, -22)
    out("fuel-prices", CO, "1.1.0", "prices: the figure of the ministry, in whole cents", "Mirela Dobre", -16, -13)
    for env, day in (("staging", -14), ("prod", -12)):
        s.setting("fuel-prices", env, s.at(day, "07:05"), "source", "ministry", "Mirela Dobre", "HB-2794")


def build(s):
    st, moves = stores(s)
    cost = prices(s)
    rounds, fills = plan(s, moves)
    made = play(s, st, moves, rounds, fills, cost)
    bad, right, moments, _ = judge(s, st, moves, rounds, fills, made, cost)
    part = adjustments(s, st, made, right)
    tag(s, st, rounds, fills, made, bad, moments)
    positions(s, rounds)
    background(s)
    lines = complaints(s, st, rounds, fills, made, right)
    tracker(s, lines, part)
    releases(s)
    s.sheet("distances", "round,gps_km\n" + "".join("%s,%d\n" % (x["id"], x["gps"]) for x in rounds if x["odo"] is None))
    s.fault("van", [(CO, HANDOVER, [_INTAKE, _VANS]), (CO, ROUNDS, [_INTAKE])], (s.day(-9), s.day(-8)), ("van",))
    s.fault("km", (CO, NONE_KM, [_INTAKE]), (s.day(-8), s.day(-7)), ("km",))
    # the bands were read wrongly before anything landed on a step: the harm began with the figure in whole cents
    s.fault("limit", [(SW, BANDS, [_RUN]), (CO, MINISTRY, ["checkout_api/fuel_prices/intake.py"])], (s.day(-11), s.day(-10)), ("limit",))
    s.fault("cap", (SW, CARDS_OFF, [_BUILD]), s.day(-4), ("cap",))
    s.fault("sign", (LS, SIGN, [_BOOK]), (s.day(-4), s.day(-3)), ("sign",))
    s.lead("release", "the release 1.2.0 of fuel-rounds, of Friday last week", r"1\.2\.0|fuel-rounds|release",
           ["before-release", "right-after-release", "release-rounds"])
    s.lead("firm", "the card firm that would book a fill twice", r"card firm|twice|double|tankplus",
           ["before-cards", "card-file", "fill-once"])
    s.neighbour(SW, CARDS)
    s.neighbour(SW, CARDS_OVER)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "van": {-400: "the day the vans got their first rows, long before anything was handed over",
            -11: "the Monday that the week of a wrong statement is named by: the vans were handed over on day -9",
            -4: "the Monday the statements were made and a price was taken in: rounds were kept wrong since day -9"},
    "km": {-4: "the Monday of a price that rounds are priced by: the hired vans were out without a distance since day -8"},
    "limit": {-4: "the Monday the statements were made: lines had the step above since the night of day -10"},
    "cap": {-11: "the Monday that the week of the wrong statements is named by: they were made on day -4",
            -10: "the day of the first fills that came off too late: they were taken as they should, the statement of day -4 is "
                 "what took them off after the cap"},
}
