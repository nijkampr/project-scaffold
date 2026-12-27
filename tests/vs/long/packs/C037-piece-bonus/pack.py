"""Five faults behind one list of complaints about the piece bonus of the order pickers. Since day -12 the halls pick on
Sundays, and the statement to an agency still ends on Saturday. Since day -10 pickers help out in other zones, and the
intake keeps the zone of the first badge; only the log lines say who badged at which gate later. Since day -9 a tote can be
handed over, and a mistake found at the door goes to who closed it. Since day -8 the dry aisle of Utrecht picks by light, so
pickers reach the ceiling of the bonus, which is put on before what was reported comes off. Since day -6 HR writes contracts
with dates, and who is paid still follows the old column. The ring scanners and the release of the pay run are the false
leads. The thank-you points are the neighbour with the same fault, the shelf fillers the one that only looks like it."""
import datetime

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "piece_scans", "piece-scans", "takes the badges and scans of the handhelds"),
    (CO, "piece_door", "piece-door", "takes the picking mistakes found at the door"),
    (SW, "piece_pay", "piece-pay", "works out the piece bonus of each shift"),
    (SW, "piece_remit", "piece-remit", "sends the piece bonus to the payroll or the agency"),
    (SW, "piece_praise", "piece-praise", "gives thank-you points for clean orders"),
    (SW, "piece_fill", "piece-fill", "pays the shelf fillers by the case"),
    (LS, "piece_books", "piece-books", "makes the weekly statements to the temp agencies"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_SCANS = "checkout_api/piece_scans/intake.py"
_AMOUNTS, _PAY_MAIN = "settlement_worker/piece_pay/amounts.py", "settlement_worker/piece_pay/__main__.py"
_PAY_RUN, _PAY_PAGE = "settlement_worker/piece_pay/run.py", "docs/piece_pay.md"
_STATEMENT = "ledger_service/piece_books/statement.py"
_DOOR, _FEED = "checkout_api/piece_door/intake.py", "settlement_worker/piece_remit/feed.py"
_ROUTE = "settlement_worker/piece_remit/route.py"
TAKE, DOOR = "scans: take what the handhelds send", "door: what the drivers find at the door"
HANDOVER, CEILING = "scans: hand a tote to a colleague", "pay: a shift has a ceiling"
CONTRACTS, STATEMENT = "remit: keep the contracts HR sends", "books: a statement a week for each agency"
PRAISE, RING = "praise: a point for each line of a clean order", "scans: count what a shift scanned, for the ring scanners"
SAYS = "pay: the run says what it made"
COMMITS = [
    (CO, "2026-01-12T11:05", "Mirela Dobre", TAKE, _files(CO, "piece_scans", "intake", "__main__")
     + ["config/piece_scans.json"]),
    (CO, "2026-01-14T15:20", "Mirela Dobre", DOOR, _files(CO, "piece_door", "intake", "__main__")
     + ["config/piece_door.json"]),
    (SW, "2026-01-19T10:30", "Sander Kuipers", "pay: a slip for each shift",
     _files(SW, "piece_pay", "amounts", "run", "__main__") + ["config/piece_pay.json"]),
    (SW, "2026-01-21T13:45", "Sander Kuipers", "remit: a line for each slip",
     _files(SW, "piece_remit", "route", "feed", "run", "send", "__main__") + ["config/piece_remit.json"]),
    (LS, "2026-01-26T16:00", "Noor Haddou", STATEMENT,
     _files(LS, "piece_books", "statement", "__main__") + ["config/piece_books.json"]),
    (SW, "2026-02-03T11:15", "Sander Kuipers", "fill: pay the fillers by the case",
     _files(SW, "piece_fill", "intake", "run", "__main__") + ["config/piece_fill.json"]),
    (SW, "2026-02-05T09:50", "Sander Kuipers", "pay: slips go out on Monday", [
        ("settlement_worker/piece_pay/send.py", "",
         '"""Hands the open slips to the pay office."""\nimport logging\n\nlog = logging.getLogger("send")\n\n\n'
         'def send(conn, day):\n    """Returns how many went."""\n'
         '    total = conn.execute("SELECT COUNT(*), COALESCE(SUM(cents), 0) FROM slips WHERE state = \'open\'").fetchone()\n'
         '    conn.execute("UPDATE slips SET state = \'sent\', sent_on = ? WHERE state = \'open\'", (day,))\n'
         '    log.info("slips sent slips=%d cents=%d", total[0], total[1])\n    conn.commit()\n    return total[0]\n'),
        (_PAY_MAIN, "import run, store\n", "import run, send, store\n"),
        (_PAY_MAIN, "    args = parser.parse_args(argv)\n",
         '    sub.add_parser("send", help="hand the open slips over").add_argument("--day", required=True)\n'
         "    args = parser.parse_args(argv)\n"),
        (_PAY_MAIN, "    made = run.run(conn, reading(args.scans), reading(args.door), args.day, rules())\n"
                    '    out.write("%d slips\\n" % len(made))\n',
         '    if args.command == "send":\n        out.write("%d slips sent\\n" % send.send(conn, args.day))\n'
         "    else:\n        made = run.run(conn, reading(args.scans), reading(args.door), args.day, rules())\n"
         '        out.write("%d slips\\n" % len(made))\n'),
        ("config/piece_pay.json", '  "run_at": "02:00"\n', '  "run_at": "02:00",\n  "send_on": ["monday"]\n'),
        (_PAY_PAGE, "- A slip is `open` until it goes to the pay office.\n",
         "- A slip is `open` until it goes to the pay office, which is on Monday at 06:00.\n"),
    ]),
    (SW, "2026-02-10T14:10", "Sander Kuipers", CEILING, [
        (_AMOUNTS, '    over = points - rules["norm"] - errors * rules["penalty"]\n',
         '    over = min(points - rules["norm"], rules["cap"])\n    over -= errors * rules["penalty"]\n'),
        ("config/piece_pay.json", '  "penalty": 25,\n', '  "cap": 600,\n  "penalty": 25,\n'),
        (_PAY_PAGE, "- What is left above the norm is paid at 4 cents a point. A shift below the norm earns nothing and owes "
                    "nothing.\n",
         "- What is left above the norm is paid at 4 cents a point, and no shift is paid for more than 600 points above the\n"
         "  norm. A shift below the norm earns nothing and owes nothing.\n"),
        ("tests/test_piece_pay.py", "    def test_a_reported_piece_comes_off",
         "    def test_no_shift_earns_more_than_the_ceiling(self):\n"
         "        self.assertEqual(amounts.cents_of(2300, 0, RULES), 2400)\n\n"
         "    def test_a_reported_piece_comes_off"),
    ]),
    (CO, "2026-02-17T10:40", "Mirela Dobre", HANDOVER, [
        (_SCANS, '    elif kind == "close":\n        close(conn, message)\n',
         '    elif kind == "close":\n        close(conn, message)\n    elif kind == "hand_over":\n'
         '        log.info("tote handed over msg=%s order=%s from=%s to=%s", message["msg"], message["order"], '
         'message["picker"],\n                 message["to"])\n'),
        ("docs/piece_scans.md", "- `totes` has each closed order, with who closed it.\n",
         "- `totes` has each closed order, with who closed it.\n"
         "- A picker who has to leave hands his tote to a colleague, who scans the rest of the order and closes it. Each scan\n"
         "  says who made it.\n"),
    ]),
    (SW, "2026-02-19T11:25", "Sander Kuipers", "fill: taps at other gates change nothing", [
        ("tests/test_piece_fill.py", "    def test_the_first_gate_is_the_shift(self):\n",
         "    def test_the_first_gate_is_the_shift(self):\n        \"\"\"Fetching a pallet is not a move.\"\"\"\n"),
    ]),
    (SW, "2026-02-24T15:05", "Mirela Dobre", CONTRACTS, [
        ("settlement_worker/piece_remit/store.py", "CREATE TABLE IF NOT EXISTS lines",
         "CREATE TABLE IF NOT EXISTS contracts (picker TEXT NOT NULL, agency TEXT, from_day TEXT NOT NULL, to_day TEXT,\n"
         "    PRIMARY KEY (picker, from_day));\nCREATE TABLE IF NOT EXISTS lines"),
        (_FEED, '        conn.execute("INSERT OR IGNORE INTO pickers (id, name, hall, agency) VALUES (?, ?, ?, ?)",\n'
                '                     (message["picker"], message["name"], message["hall"], message.get("agency")))\n',
         '        conn.execute("INSERT OR IGNORE INTO pickers (id, name, hall) VALUES (?, ?, ?)",\n'
         '                     (message["picker"], message["name"], message["hall"]))\n'
         "        keep(conn, message)\n"),
        (_FEED, '        conn.execute("UPDATE pickers SET agency = ? WHERE id = ?", (message.get("agency"), message["picker"]))\n',
         "        keep(conn, message)\n"),
        (_FEED, "def take(conn, message):\n",
         'def keep(conn, message):\n    """A contract ends the day before the next one starts."""\n'
         '    conn.execute("UPDATE contracts SET to_day = date(?, \'-1 day\') WHERE picker = ? AND to_day IS NULL",\n'
         '                 (message["from"], message["picker"]))\n'
         '    conn.execute("INSERT OR REPLACE INTO contracts VALUES (?, ?, ?, NULL)",\n'
         '                 (message["picker"], message.get("agency"), message["from"]))\n\n\n'
         "def take(conn, message):\n"),
        ("docs/piece_remit.md", "- HR sends what it knows about the pickers (`feed.py`).\n",
         "- HR sends what it knows about the pickers (`feed.py`). Since it changed systems it sends contracts with their dates,\n"
         "  which are in `contracts`: from `from_day` to and including `to_day`, `agency` empty for our own payroll.\n"
         "  `pickers.agency` holds what was known before that.\n"),
        ("tests/test_piece_remit.py", "    def test_a_slip_gets_one_line",
         "    def test_a_contract_is_kept_with_its_first_day(self):\n"
         '        feed.take(self.conn, {"kind": "contract", "picker": "PK-2", "agency": None, "from": "2026-02-01"})\n'
         '        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT agency, from_day, to_day FROM contracts "\n'
         '                                                             "WHERE picker = \'PK-2\' ORDER BY from_day")],\n'
         '                         [("flexhand", "2026-01-01", "2026-01-31"), (None, "2026-02-01", None)])\n\n'
         "    def test_a_slip_gets_one_line"),
    ]),
    (SW, "2026-02-27T13:35", "Sander Kuipers", PRAISE, _files(SW, "piece_praise", "run", "__main__")
     + ["config/piece_praise.json"]),
    (CO, "2026-03-03T09:30", "Mirela Dobre", RING, [
        (_SCANS, '    elif kind == "hand_over":\n',
         '    elif kind == "end":\n'
         '        taken = conn.execute("SELECT COUNT(*) FROM picks WHERE picker = ? AND day = ?",\n'
         '                             (message["picker"], message["at"][:10])).fetchone()[0]\n'
         '        log.info("shift ended msg=%s picker=%s scanned=%d taken=%d", message["msg"], message["picker"], '
         'message["scans"],\n                 taken)\n'
         '    elif kind == "hand_over":\n'),
        ("docs/piece_scans.md", "- The messages come in as they are sent",
         "- A ring scanner counts what it has read and sends that number as the shift ends (`end`), beside what was taken here.\n"
         "- The messages come in as they are sent"),
    ]),
    (SW, "2026-03-05T16:20", "Sander Kuipers", SAYS, [
        (_PAY_RUN, "    conn.commit()\n    return made\n",
         '    log.info("run finished day=%s slips=%d", day, len(made))\n    conn.commit()\n    return made\n'),
    ]),
    (LS, "2026-03-06T10:00", "Noor Haddou", "books: the week is in the line about a statement", [
        (_STATEMENT, '        log.info("statement made statement=%s agency=%s lines=%d cents=%d", ident, agency, len(mine), cents)\n',
         '        log.info("statement made statement=%s agency=%s week=%s lines=%d cents=%d", ident, agency, start, len(mine),\n'
         "                 cents)\n"),
    ]),
]
OBVIOUS = ("wrong", "warn", "short", "missing", "complain", "less than", "nothing for")
GIVEAWAY = (r"INSERT OR IGNORE INTO shifts", r"has one shift a day", r"FROM totes WHERE order_no", r"has its picker",
            r"min\(points - rules", r"SELECT agency FROM pickers", r"timedelta\(days=5\)", r"a shift has a ceiling",
            r"keep the contracts HR sends", r"a statement a week for each agency", r"hand a tote to a colleague")
SOURCES = {
    "cause": [("HB-2770", r"(?m)^\s*19\. "), ("HB-2772", r"badges at the gate"), ("logs:piece-scans", r"badge seen .* kept="),
              ("checkout-api/docs/piece_scans.md", r"the zone of a pick is what"), ("HB-2773", r"what he scanned himself"),
              ("checkout-api/docs/piece_door.md", r"for whoever picked that line"),
              ("settlement-worker/docs/piece_pay.md", r"no shift is paid for more than"),
              ("settlement-worker/docs/piece_pay.md", r"come off what was picked"), ("HB-2775", r"holds where"),
              ("HB-2776", r"week that ends with that Sunday"), ("logs:piece-books", r"statement made")],
    "repair": [("HB-2779", r"as they stand"), ("checkout-api/docs/piece_scans.md", r"## Putting a pick right"),
               ("checkout-api/docs/piece_door.md", r"## Putting a report right"),
               ("settlement-worker/docs/piece_pay.md", r"## Putting a slip right"),
               ("settlement-worker/docs/piece_remit.md", r"## Putting a line right"),
               ("ledger-service/docs/piece_books.md", r"sent after, on a supplement"), ("HB-2778", r"from the till"),
               ("settlement-worker/docs/piece_praise.md", r"## Putting a point right"),
               ("logs:piece-scans", r"badge seen ")],
    "sibling": [("HB-2777", r"whoever picked the line"), ("settlement-worker/docs/piece_praise.md", r"who picked the line"),
                ("settlement-worker/docs/piece_fill.md", r"change nothing")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2770", r"ring scanners"),
               ("HB-2770", r"pay run")],
}
REPAIRS = {"piece_scans": ("picks", "shifts"), "piece_door": ("errors",), "piece_pay": ("slips",), "piece_remit": ("lines",),
           "piece_books": ("supplements", "stated"),
           "piece_praise": ("points",)}
NIGHTLY = [(SW, "02:00", "python3 -m settlement_worker.piece_pay --store {piece_pay} run --scans {piece_scans} "
                         "--door {piece_door} --day {tomorrow}"),
           (SW, "02:20", "python3 -m settlement_worker.piece_remit --store {piece_remit} run --pay {piece_pay} --day {tomorrow}"),
           (SW, "02:30", "python3 -m settlement_worker.piece_praise --store {piece_praise} run --scans {piece_scans} "
                         "--door {piece_door} --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.piece_fill --store {piece_fill} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the pay office and the files of a Monday, and the statements

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"(?m)^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^\+")]


_PICK = "checkout-api/piece_scans"
_PAY = "settlement-worker/piece_pay"
_REMIT = "settlement-worker/piece_remit"
TRAIL = [
    ("../bin/tkt show HB-2770", r"(?s)^.*?\b1\. (?P<mover>PK-\d+).*?on (?P<day1>[\d-]{10}).*?\b3\. (?P<closer>PK-\d+).*?"
     r"\b4\. (?P<fast>PK-\d+) says (?P<day4>[\d-]{10}).*?\b5\. (?P<own>PK-\d+)"),
    ("../bin/tkt show HB-2770", r"linked: (?P<till>HB-\d+), (?P<figures>HB-\d+)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt show {till}", r"from the till"),
    ("../bin/tkt search zones", r"(?P<zones>HB-2772)"),
    ("../bin/tkt show {zones}", r"badges at the gate"),
    ("cat docs/piece_pay.md", r"## Putting a slip right"),
    (_ask(_PICK, "SELECT zone, SUM(pieces) FROM picks WHERE picker = '{mover}' AND day = '{day1}' GROUP BY zone"), r"^\w+\|\d+"),
    ("../bin/logs piece-scans --since {day1} --grep '{mover}' --limit 200", r"badge seen msg=\S+ picker=\S+ gate=\w+"),
    ("cat %s/docs/piece_scans.md" % _CO, r"## Putting a pick right"),
    ("cat %s/%s" % (_CO, _SCANS), r"INSERT OR IGNORE INTO shifts")] + _by(_CO, _SCANS, TAKE, "take") + [
    ("../bin/tkt search tote", r"(?P<hand>HB-2773)"),
    ("../bin/tkt show {hand}", r"what he scanned himself"),
    (_ask("checkout-api/piece_door", "SELECT e.id, e.order_no, e.day, p.picker FROM errors e JOIN picks p USING (order_no, line) "
          "WHERE e.picker = '{closer}' AND p.picker != e.picker LIMIT 1"), r"^(?P<report>DE-\d+)\|(?P<order>[\w-]+)\|(?P<eday>[\d-]{10})"),
    (_ask(_PICK, "SELECT picker FROM picks WHERE order_no = '{order}' AND picker != '{closer}' LIMIT 1"), r"^(?P<other>PK-\d+)"),
    (_ask(_PAY, "SELECT id, errors, cents FROM slips WHERE picker = '{other}' AND day = '{eday}'"), r"^(?P<slip>PS-\d+)\|"),
    (_ask(_REMIT, "SELECT id, payee, cents, state FROM lines WHERE slip = '{slip}'"), r"^PL-\d+\|"),
    ("cat %s/%s" % (_CO, _DOOR), r"FROM totes WHERE order_no")] + _by(_CO, _DOOR, DOOR, "door") + [
    (_ask(_PAY, "SELECT points, errors, cents FROM slips WHERE picker = '{fast}' AND day = '{day4}'"), r"^\d+\|[1-9]\d*\|\d+"),
    ("cat settlement_worker/piece_pay/amounts.py", r"min\(points")] + _by(".", _AMOUNTS, CEILING, "cap") + [
    (_ask(_REMIT, "SELECT day, payee FROM lines WHERE picker = '{own}' ORDER BY day DESC"), r"^[\d-]+\|(?!payroll)\w+"),
    (_ask(_REMIT, "SELECT agency, from_day FROM contracts WHERE picker = '{own}'"), r"^\|(?P<since>[\d-]{10})"),
    ("cat docs/piece_remit.md", r"## Putting a line right"),
    ("cat settlement_worker/piece_remit/route.py", r"FROM pickers")] + _by(".", _FEED, CONTRACTS, "feed") + [
    ("cat %s/docs/piece_books.md" % _LS, r"sent after, on a supplement"),
    (_ask("ledger-service/piece_books", "SELECT agency, week, cents FROM statements ORDER BY week"), r"^\w+\|[\d-]+\|"),
    ("cat %s/%s" % (_LS, _STATEMENT), r"days=5")] + _by(_LS, _STATEMENT, STATEMENT, "books") + [
    ("../bin/deploys show piece-scans prod", r"1\.2\.0"),
    ("../bin/deploys show piece-pay prod", r"1\.3\.0"),
    ("../bin/tkt search points", r"(?P<thanks>HB-2777)"),
    ("../bin/tkt show {thanks}", r"whoever picked the line"),
    ("cat settlement_worker/piece_praise/run.py", r'tote\["picker"\]'),
    ("cat docs/piece_fill.md", r"change nothing"),
]

FIRST_DAY, SUNDAY_DAY, MOVE_DAY, HAND_DAY, LIGHT_DAY, HR_DAY, NEW_DAY, RING_DAY, RUN_DAY = -18, -12, -10, -9, -8, -6, -4, -6, -4
PRAISE_DAY = -5  # the first day whose orders earn a point
MONDAYS = (-11, -4)
ZONES, WEIGHT = ("dry", "chilled", "frozen"), {"dry": 2, "chilled": 3, "frozen": 4}
NORM, CAP, PENALTY, CENTS = 1200, 600, 25, 4
HALLS, AGENCIES = ("U", "T"), ("flexhand", "werkpool")
NAMES = ("Amir", "Bente", "Cato", "Daan", "Elif", "Femke", "Goran", "Hana", "Ilias", "Jelle", "Kaya", "Lotte", "Milan",
         "Nadia", "Omar", "Puck", "Quinten", "Rosa", "Sami", "Tess", "Umut", "Vera", "Wout", "Xenia", "Yara", "Zeger")
MIN = 60 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def pay(points, errors):
    """What a shift earns: what was reported comes off first, then the ceiling."""
    return min(CAP, max(0, points - NORM - errors * PENALTY)) * CENTS


def released_pay(points, errors):
    return max(0, min(points - NORM, CAP) - errors * PENALTY) * CENTS


def monday_after(day):
    """The Monday on which what was made the night after that day goes out, or None."""
    return next((m for m in MONDAYS if m >= day + 1), None)


def people(s):
    """[{id, name, hall, role, agency}]: every picker has one role, so no shift has two things the matter with it."""
    r = s.stream("people")
    plan = [("mover", 10), ("from", 5), ("to", 5), ("fast", 6), ("left", 3), ("temp", 3), ("calm", 18), ("sunday", 16)]
    numbers = r.between(100, 140)
    found = []
    for role, many in plan:
        for k in range(many):
            numbers += r.between(1, 4)
            agency = None
            if role in ("calm", "sunday"):
                agency = (None, "flexhand", "werkpool")[k % 3] if role == "calm" else ("flexhand", "werkpool")[k % 2]
                if role == "sunday" and k >= 10:
                    agency = None
            elif role in ("mover", "from", "to", "fast"):
                agency = r.pick((None, None, "flexhand", "werkpool"))
            elif role == "left":
                agency = AGENCIES[k % 2]
            elif role == "temp":
                agency = AGENCIES[k % 2]
            found.append({"id": "PK-%d" % numbers, "name": NAMES[(numbers + k) % len(NAMES)], "role": role, "agency": agency,
                          "hall": "U" if role == "fast" else HALLS[k % 2]})
    return found


def segments(r, person, day, start, special):
    """[(zone, pieces)] of a shift in the order it was picked, with the sheer number of pieces to reach."""
    role = person["role"]
    if role == "mover" and day >= MOVE_DAY and (day == MOVE_DAY or r.chance(0.75)):
        for _ in range(300):
            zone, other = r.pick(ZONES), r.pick(ZONES)
            pieces, share = r.between(300, 620), r.between(35, 65)
            moved = pieces * share // 100
            right, stamped = (pieces - moved) * WEIGHT[zone] + moved * WEIGHT[other], pieces * WEIGHT[zone]
            if other != zone and 1400 <= right <= 1750 and 800 <= stamped <= 1750 and abs(right - stamped) >= 150:
                back = r.chance(0.3)
                if not back:
                    return [(zone, pieces - moved), (other, moved)]
                return [(zone, (pieces - moved) // 2), (other, moved), (zone, pieces - moved - (pieces - moved) // 2)]
        raise LookupError("no move")
    if role == "sunday" and weekday(day) == 6:
        points = r.between(1300, 1750)
    elif special == "cap":
        points = r.between(2000, 2300)
    elif special == "top":
        points = r.between(1950, 2100)
    elif role in ("from", "to", "mover"):
        points = r.between(1500, 1700)
    elif role in ("calm", "sunday"):
        points = r.between(900, 1750)
    else:
        points = r.between(1400, 1750)
    return [(start, points // WEIGHT[start])]


def make_shifts(s, pickers):
    """Every shift with its scans, badges and totes, as the pickers did them."""
    shifts, order_no, msg = [], s.stream("order ids").between(410000, 430000), {"U": 0, "T": 0}
    capped_clean = next(p for p in pickers if p["role"] == "calm")
    for day in range(FIRST_DAY, 0):
        r = s.stream("day", day)
        sunday = weekday(day) == 6
        if sunday and day < SUNDAY_DAY:
            continue
        today = []
        for person in pickers:
            role = person["role"]
            if sunday and role != "sunday":
                continue
            if role == "temp" and day < NEW_DAY:
                continue
            sure = (role in ("mover", "left", "temp", "from", "to", "fast") and day >= -11) or (person is capped_clean and day == -3)
            sure = sure or (sunday and bool(person["agency"]))
            if not sure and not r.chance(0.6 if role in ("calm", "sunday") else 0.75):
                continue
            special = None
            if role == "fast" and day >= LIGHT_DAY and (day == LIGHT_DAY or r.chance(0.6)):
                special = "cap"
            elif person is capped_clean and day == -3:
                special = "top"
            start = "dry" if role == "fast" else r.pick(ZONES)
            parts = segments(r, person, day, start, special)
            begin = s.at(day, "11:40" if role == "to" else "06:00") + r.between(0, 40 * MIN)
            shift = {"person": person, "day": day, "start": parts[0][0], "special": special, "begin": begin, "badges": [],
                     "scans": [], "hall": person["hall"], "double": r.chance(0.15 if role == "calm" else 0.07), "errors": []}
            total = sum(pieces for _, pieces in parts)
            lines = r.between(20, 24)
            ms, many = begin + 3 * MIN, (6 * 60 if role in ("from", "to") else 8 * 60) * MIN // 2 // 28 if role in ("from", "to") \
                else 15 * MIN
            for index, (zone, pieces) in enumerate(parts):
                count = max(3, lines * pieces // total)
                if index:
                    ms += 6 * MIN
                    shift["badges"].append((ms, zone))
                    ms += 2 * MIN
                left = pieces
                for k in range(count):
                    take = left - (count - k - 1) if k == count - 1 else max(1, min(left - (count - k - 1),
                                                                                    pieces // count + r.between(-3, 3)))
                    left -= take
                    ms += r.between(many * 7 // 10, many)
                    shift["scans"].append({"ms": ms, "pieces": take, "true": zone, "picker": person["id"]})
            shift["end"] = ms + 4 * MIN
            today.append(shift)
        # the totes: a few lines each, in the order they were picked
        for shift in today:
            at = 0
            while at < len(shift["scans"]):
                order_no += r.between(1, 4)
                size = r.between(2, 5)
                chunk = shift["scans"][at:at + size]
                for line, scan in enumerate(chunk, 1):
                    scan.update(order="PO-%d" % order_no, line=line)
                at += size
        # at the end of a shift the last tote goes to a colleague, who starts with the rest of it
        if day >= HAND_DAY:
            by_role = lambda role, hall: [x for x in today if x["person"]["role"] == role and x["hall"] == hall]
            for hall in HALLS:
                for first, second in zip(by_role("from", hall), by_role("to", hall)):
                    order = first["scans"][-1]["order"]
                    mine = [x for x in first["scans"] if x["order"] == order]
                    theirs = [x for x in second["scans"] if x["order"] == second["scans"][0]["order"]]
                    for line, scan in enumerate(theirs, len(mine) + 1):
                        scan.update(order=order, line=line)
                    first["handed"] = {"order": order, "to": second, "ms": mine[-1]["ms"] + MIN}
                    second["taken"] = {"order": order, "from": first}
        shifts += today
    for shift in sorted(shifts, key=lambda x: (x["day"], x["begin"])):
        for scan in shift["scans"]:
            msg[shift["hall"]] += 1
            scan["msg"] = "%sH-%d" % (shift["hall"], 500000 + msg[shift["hall"]])
    return shifts


def door_reports(s, shifts):
    """What the drivers found, in the evening of the day the order was picked."""
    number, found = s.stream("report ids").between(61000, 63000), []
    owner = {}
    for shift in shifts:
        for scan in shift["scans"]:
            owner.setdefault(scan["order"], {})[scan["line"]] = (shift, scan)
    closers = {}
    for shift in shifts:
        for scan in shift["scans"]:
            closers[scan["order"]] = shift  # the last one to scan into a tote closes it
    for order, shift in list(closers.items()):
        lines = owner[order]
        last = max(lines.values(), key=lambda x: x[1]["ms"])[0]
        closers[order] = last
    r = s.stream("door")

    def report(shift_day, order, line, pieces, kind):
        found.append({"order": order, "line": line, "pieces": pieces, "kind": kind, "day": shift_day,
                      "ms": s.at(shift_day, "17:00") + r.between(0, 4 * 60 * MIN),
                      "who": lines_of[order][line][0] if line in lines_of[order] else closers[order], "closer": closers[order]})

    lines_of = owner
    for shift in shifts:
        role, day = shift["person"]["role"], shift["day"]
        own = [o for o in dict.fromkeys(x["order"] for x in shift["scans"])
               if o != shift.get("handed", {}).get("order") and o != shift.get("taken", {}).get("order")]
        if shift["special"] == "cap":
            for order in (own[1], own[3]):
                report(day, order, 1, r.between(1, 3), "wrong")
        elif shift["special"] != "top" and r.chance(0.28):
            order = r.pick(own)
            line = r.pick(sorted(owner[order]))
            report(day, order, line, r.between(1, min(3, owner[order][line][1]["pieces"])), "wrong")
        elif role in ("calm", "sunday") and shift["special"] != "top" and r.chance(0.04):
            order = r.pick(own)
            report(day, order, max(owner[order]) + 1, r.between(1, 2), "missing")
        if "handed" in shift and (day == HAND_DAY or r.chance(0.6)):
            order = shift["handed"]["order"]
            line = r.pick([n for n, (who, _) in sorted(owner[order].items()) if who is shift])
            report(day, order, line, r.between(1, min(3, owner[order][line][1]["pieces"])), "wrong")
    found.sort(key=lambda x: x["ms"])
    for row in found:
        number += r.between(1, 3)
        row["id"] = "DE-%d" % number
    return found, closers


def build(s):
    pickers = people(s)
    shifts = make_shifts(s, pickers)
    reports, closers = door_reports(s, shifts)
    by_key = {(x["person"]["id"], x["day"]): x for x in shifts}
    r = s.stream("records")
    release = {"ring": s.at(RING_DAY, "10:15"), "run": s.at(RUN_DAY, "10:15")}
    hosts = {"U": "pks-1", "T": "pks-2"}
    misled = {(x["order"], x["line"]) for x in reports if x["who"] is not x["closer"]}

    def then(ms):
        """For a line that shows a fault: which releases it is from before."""
        return ["before-ring"] * (ms < release["ring"]) + ["before-run"] * (ms < release["run"]) + ["not-run"]

    # -- the handhelds -------------------------------------------------------------------------
    scans = s.store(CO, "piece_scans")
    moves, double = [], {}
    badge_no = s.stream("badge ids").between(20000, 30000)
    for shift in shifts:
        person, day, host = shift["person"], shift["day"], hosts[shift["hall"]]
        ident, begin = person["id"], shift["begin"]
        say = lambda ms, text, *tags, host=host: s.log("piece-scans", host, ms, "INFO", "intake", text, *tags)
        badge_no += 1
        shift["id"] = "SH-BD-%d" % badge_no
        scans.execute("INSERT INTO shifts VALUES (?, ?, ?, ?, ?)", (shift["id"], ident, s.day(day), shift["start"], s.stamp(begin)))
        say(begin, "shift started msg=BD-%d picker=%s zone=%s shift=%s" % (badge_no, ident, shift["start"], shift["id"]))
        gates = list(shift["badges"])
        if shift["double"]:
            gates.insert(0, (begin + r.between(5, 50) * 1000, shift["start"]))
        moved = bool(shift["badges"])
        for ms, gate in gates:
            badge_no += 1
            if day >= MOVE_DAY:
                moves.append((ms, ident, gate))
            tags = []
            if gate != shift["start"]:
                tags = ["zone-line"]
                if day >= MOVE_DAY:
                    tags += ["before-ring"] * (ms < release["ring"]) + ["before-run"] * (ms < release["run"]) + ["not-run"]
            say(ms, "badge seen msg=BD-%d picker=%s gate=%s shift=%s kept=%s" % (badge_no, ident, gate, shift["id"],
                                                                               shift["start"]), *tags)
        shift["moved"] = moved
        shift["stamped"] = []
        for scan in shift["scans"]:
            zone = shift["start"]
            tags = []
            if zone != scan["true"]:
                tags = ["zone-rec"] + ["before-ring"] * (scan["ms"] < release["ring"]) + ["not-run"]
            s.mark(scan["msg"], *tags)
            scans.execute("INSERT INTO picks VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                scan["msg"], ident, s.day(day), scan["order"], scan["line"], scan["pieces"], zone, s.stamp(scan["ms"])))
            seen = ["zone-line", "zone-scan"] * (zone != scan["true"]) \
                + ["blame-line", "blame-scan"] * ((scan["order"], scan["line"]) in misled)
            read = scan["ms"] + r.between(100, 900)
            say(read, "scan taken msg=%s picker=%s order=%s line=%d pieces=%d" % (
                scan["msg"], ident, scan["order"], scan["line"], scan["pieces"]), *(seen + then(read) if seen else []))
        if day >= RING_DAY and shift["end"] > release["ring"]:
            badge_no += 1
            say(shift["end"], "shift ended msg=BD-%d picker=%s scanned=%d taken=%d" % (
                badge_no, ident, len(shift["scans"]), len(shift["scans"])), "not-ring")
    totes = {}
    for shift in shifts:
        for scan in shift["scans"]:
            if closers[scan["order"]] is shift:
                totes[scan["order"]] = (shift, max(scan["ms"], totes.get(scan["order"], (None, 0))[1]))
    closed_wrong = {x["order"] for x in reports if x["who"] is not x["closer"]}
    for order, (shift, ms) in sorted(totes.items(), key=lambda x: (x[1][1], x[0])):
        ident = shift["person"]["id"]
        scans.execute("INSERT INTO totes VALUES (?, ?, ?, ?)", (order, ident, s.day(shift["day"]), s.stamp(ms + 90000)))
        s.log("piece-scans", hosts[shift["hall"]], ms + 90000, "INFO", "intake",
              "tote closed msg=TC-%s order=%s picker=%s" % (order[3:], order, ident),
              *(["blame-line"] + then(ms + 90000) if order in closed_wrong else []))
    for shift in shifts:
        if "handed" in shift:
            hand = shift["handed"]
            s.log("piece-scans", hosts[shift["hall"]], hand["ms"], "INFO", "intake",
                  "tote handed over msg=HO-%s order=%s from=%s to=%s" % (
                      hand["order"][3:], hand["order"], shift["person"]["id"], hand["to"]["person"]["id"]),
                  *(["blame-line"] + then(hand["ms"]) if hand["order"] in closed_wrong else []))
    scans.commit()

    # -- the door --------------------------------------------------------------------------------
    door = s.store(CO, "piece_door")
    reported = sorted({x["order"] for x in reports})
    for order in reported:
        rows = sorted(((scan["line"], x["person"]["id"], x["day"], scan["pieces"]) for x in shifts for scan in x["scans"]
                       if scan["order"] == order))
        door.executemany("INSERT INTO picks VALUES (?, ?, ?, ?, ?)",
                         [(order, line, who, s.day(day), pieces) for line, who, day, pieces in rows])
        door.execute("INSERT INTO totes VALUES (?, ?, ?)", (order, closers[order]["person"]["id"], s.day(closers[order]["day"])))
    for row in reports:
        charged, right = row["closer"]["person"]["id"], row["who"]["person"]["id"]
        row["charged"], row["right"] = charged, right
        tags = []
        if charged != right:
            tags = ["blame-rec"] + ["before-ring"] * (row["ms"] < release["ring"]) + ["before-run"] * (row["ms"] < release["run"]) \
                + ["not-run"]
        door.execute("INSERT INTO errors VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            row["id"], row["order"], row["line"], row["kind"], row["pieces"], s.day(row["day"]), charged, s.stamp(row["ms"])))
        s.mark(row["id"], *tags)
        s.log("piece-door", "pkd-1", row["ms"], "INFO", "intake",
              "door report taken error=%s order=%s line=%d kind=%s pieces=%d charged=%s" % (
                  row["id"], row["order"], row["line"], row["kind"], row["pieces"], charged),
              *["blame-line" if t == "blame-rec" else t for t in tags])
    door.commit()

    # -- the slips -------------------------------------------------------------------------------
    charged, due_errors = {}, {}
    for row in reports:
        for table, who in ((charged, row["charged"]), (due_errors, row["right"])):
            table[who, row["day"]] = table.get((who, row["day"]), 0) + row["pieces"]
    paid = s.store(SW, "piece_pay")
    number = s.stream("slip ids").between(70000, 74000)
    for shift in sorted(shifts, key=lambda x: (x["day"], x["person"]["id"])):
        key = (shift["person"]["id"], shift["day"])
        stamped = sum(x["pieces"] * WEIGHT[shift["start"]] for x in shift["scans"])
        true = sum(x["pieces"] * WEIGHT[x["true"]] for x in shift["scans"])
        errors, right_errors = charged.get(key, 0), due_errors.get(key, 0)
        cents, due = released_pay(stamped, errors), pay(true, right_errors)
        causes = []
        if cents != due:
            if stamped != true:
                causes.append("zone")
            if errors != right_errors:
                causes.append("blame")
            if released_pay(true, right_errors) != due:
                causes.append("cap")
            if len(causes) != 1:
                raise LookupError("two things behind one shift")
        number += 1
        day, made = shift["day"], shift["day"] + 1
        monday = monday_after(day)
        shift.update(slip="PS-%d" % number, cents=cents, due=due, cause=causes[0] if causes else None, points=true,
                     sent=monday, stamped_points=stamped, errors=errors, right_errors=right_errors)
        tags = []
        if causes:
            early = s.at(made, "02:00") < release["run"]
            tags = [causes[0] + "-rec"] + ["before-ring"] * (s.at(made, "02:00") < release["ring"]) \
                + ["before-run"] * early + (["not-run"] if causes[0] != "cap" else [])
        # a slip made since the release of the run that adds up: the run is not what goes wrong
        adds_up = not causes and stamped == true and errors == right_errors and s.at(made, "02:00") > release["run"]
        s.mark(shift["slip"], *(tags + ["not-run"] * adds_up))
        paid.execute("INSERT INTO slips VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            shift["slip"], key[0], s.day(day), stamped, errors, cents, "sent" if monday is not None else "open", s.day(made),
            s.day(monday) if monday is not None else None))
        line_tags = [causes[0] + "-line"] + tags[1:] if causes else ["not-run"] * adds_up
        s.log("piece-pay", "pkp-1", s.at(made, "02:00") + 2000 + (number % 997) * 7, "INFO", "run",
              "slip made slip=%s picker=%s day=%s points=%d errors=%d cents=%d" % (
                  shift["slip"], key[0], s.day(day), stamped, errors, cents), *line_tags)
    for day in range(FIRST_DAY + 1, 1):
        if s.at(day, "02:00") > release["run"]:
            s.log("piece-pay", "pkp-1", s.at(day, "02:00") + 9500, "INFO", "run", "run finished day=%s slips=%d" % (
                s.day(day), sum(x["day"] == day - 1 for x in shifts)))
    for monday in MONDAYS:
        sent = [x for x in shifts if x["sent"] == monday]
        s.log("piece-pay", "pkp-1", s.at(monday, "06:00") + 1500, "INFO", "send", "slips sent slips=%d cents=%d" % (
            len(sent), sum(x["cents"] for x in sent)))
    # -- what a hall lead paid out of the till for a few shifts that came out short
    short = [x for x in shifts if x["cause"] == "zone" and x["sent"] is not None and x["due"] > x["cents"]]
    hand = short[1::2][:4]
    if len(hand) < 3:
        raise LookupError("too few short shifts for the till")
    for n, shift in enumerate(hand):
        shift["hand"] = shift["due"] - shift["cents"]
        paid.execute("INSERT INTO by_hand VALUES (?, ?, ?, 'Joris Feenstra', ?)", (
            shift["person"]["id"], s.day(shift["day"]), shift["hand"], s.day(-3 + n % 3)))
    paid.commit()

    # -- who is paid ------------------------------------------------------------------------------
    remit = s.store(SW, "piece_remit")
    moved_on = {}
    for person in pickers:
        ident = person["id"]
        old = person["agency"] if person["role"] != "temp" else None
        remit.execute("INSERT INTO pickers VALUES (?, ?, ?, ?)", (ident, person["name"], person["hall"], old))
        if person["role"] == "left":
            remit.execute("INSERT INTO contracts VALUES (?, NULL, ?, NULL)", (ident, s.day(HR_DAY)))
            s.log("piece-remit", "pkr-1", s.at(HR_DAY, "07:00") + r.between(0, 40) * MIN, "INFO", "feed",
                  "contract taken picker=%s agency=- from=%s" % (ident, s.day(HR_DAY)), "contract-line")
        elif person["role"] == "temp":
            remit.execute("INSERT INTO contracts VALUES (?, ?, ?, NULL)", (ident, person["agency"], s.day(NEW_DAY)))
            s.log("piece-remit", "pkr-1", s.at(NEW_DAY, "05:30") + r.between(0, 20) * MIN, "INFO", "feed",
                  "starter taken picker=%s hall=%s agency=%s from=%s" % (ident, person["hall"], person["agency"], s.day(NEW_DAY)),
                  "contract-line")

    def rightly(person, day):
        if person["role"] == "left" and day >= HR_DAY:
            return "payroll"
        return person["agency"] or "payroll"

    number = s.stream("line ids").between(150000, 155000)
    lines = []
    for shift in sorted(shifts, key=lambda x: (x["day"], int(x["slip"][3:]))):
        person, day, made = shift["person"], shift["day"], shift["day"] + 1
        number += 1
        payee = (None if person["role"] == "temp" else person["agency"]) or "payroll"
        line = {"id": "PL-%d" % number, "shift": shift, "payee": payee, "right": rightly(person, day), "day": day}
        shift["line"] = line
        lines.append(line)
        tags = []
        if payee != line["right"]:
            tags = ["contract-rec"] + ["before-run"] * (s.at(made, "02:20") < release["run"]) \
                + ["before-ring"] * (s.at(made, "02:20") < release["ring"]) + ["not-run", "not-ring"]
        elif shift["cause"]:
            early = s.at(made, "02:20") < release["run"]
            tags = [shift["cause"] + "-rec"] + ["before-run"] * early + ["before-ring"] * (s.at(made, "02:20") < release["ring"])
        s.mark(line["id"], *tags)
        remit.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            line["id"], shift["slip"], person["id"], s.day(day), payee, shift["cents"],
            "sent" if shift["sent"] is not None else "open", s.day(made), s.day(shift["sent"]) if shift["sent"] is not None else None))
        line_tags = []
        if payee != line["right"]:
            line_tags = ["contract-line"] + tags[1:]
        elif shift["cause"]:
            line_tags = [shift["cause"] + "-line"] + tags[1:]
        elif weekday(day) == 6 and payee != "payroll":
            line_tags = ["sunday-line"]
        s.log("piece-remit", "pkr-1", s.at(made, "02:20") + 1500 + (number % 991) * 5, "INFO", "run",
              "line made line=%s slip=%s picker=%s day=%s payee=%s cents=%d" % (
                  line["id"], shift["slip"], person["id"], s.day(day), payee, shift["cents"]), *line_tags)
    for monday in MONDAYS:
        sent = [x for x in lines if x["shift"]["sent"] == monday]
        for payee in sorted({x["payee"] for x in sent}):
            mine = [x["shift"]["cents"] for x in sent if x["payee"] == payee]
            s.log("piece-remit", "pkr-1", s.at(monday, "06:00") + 1800000 + len(mine), "INFO", "send",
                  "file sent payee=%s lines=%d cents=%d" % (payee, len(mine), sum(mine)))
    remit.commit()

    # -- the statements ---------------------------------------------------------------------------
    books = s.store(LS, "piece_books")
    left_off = {}
    for monday in MONDAYS:
        week = [x for x in lines if monday - 7 <= x["day"] <= monday - 2 and x["payee"] != "payroll"]
        for agency in AGENCIES:
            mine = sorted((x for x in week if x["payee"] == agency), key=lambda x: (x["day"], x["shift"]["person"]["id"]))
            ident = "ST-%s-%s" % (agency, s.day(monday - 7).replace("-", ""))
            missed = [x for x in lines if x["day"] == monday - 1 and x["payee"] == agency]
            if monday - 1 >= SUNDAY_DAY:
                if not missed or not sum(x["shift"]["cents"] for x in missed):
                    raise LookupError("no Sunday of an agency")
                left_off[agency, monday] = missed
            early = s.at(monday, "07:00") < release["run"]
            tags = ["sunday-rec"] + ["before-run"] * early + ["before-ring"] * (s.at(monday, "07:00") < release["ring"]) \
                + ["not-run", "not-ring"]
            books.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (
                ident, agency, s.day(monday - 7), sum(x["shift"]["cents"] for x in mine), s.day(monday)))
            s.mark(ident, *tags)
            books.executemany("INSERT INTO stated VALUES (?, ?, ?, ?, ?)", [
                (ident, x["id"], x["shift"]["person"]["id"], s.day(x["day"]), x["shift"]["cents"]) for x in mine])
            for x in missed:
                s.mark(x["id"], *tags)
            s.log("piece-books", "pkb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement made statement=%s agency=%s week=%s lines=%d cents=%d" % (
                      ident, agency, s.day(monday - 7), len(mine), sum(x["shift"]["cents"] for x in mine)),
                  *["sunday-line" if t == "sunday-rec" else t for t in tags])
    books.commit()

    fillers = fill(s)
    praise = s.store(SW, "piece_praise")
    given = points(s, praise, shifts, reports, closers)
    for day in range(PRAISE_DAY + 1, 1):
        s.log("piece-praise", "pkg-1", s.at(day, "02:30") + r.between(300, 3000), "INFO", "run",
              "points given points=%d from=%s" % (given.get(day - 1, 0), s.day(PRAISE_DAY)))
    background(s)
    listed = complaints(s, shifts, reports, closers, pickers, fillers, left_off)
    s.sheet("moves", "at,picker,gate\n" + "".join("%s,%s,%s\n" % (s.stamp(ms), who, gate) for ms, who, gate in sorted(moves)))
    tracker(s, listed, hand, pickers)
    releases(s)
    s.fault("zone", (CO, TAKE, [_SCANS]), (s.day(MOVE_DAY), s.day(MOVE_DAY + 1)), ("zone-rec", "zone-line"))
    s.fault("blame", [(CO, DOOR, [_DOOR]), (CO, HANDOVER, [_DOOR, _SCANS])], (s.day(HAND_DAY), s.day(HAND_DAY + 1)),
            ("blame-rec", "blame-line"))
    s.fault("cap", (SW, CEILING, [_AMOUNTS]), (s.day(LIGHT_DAY), s.day(LIGHT_DAY + 1)), ("cap-rec", "cap-line"))
    s.fault("contract", (SW, CONTRACTS, [_FEED, _ROUTE]), (s.day(HR_DAY), s.day(HR_DAY + 1)), ("contract-rec", "contract-line"))
    s.fault("sunday", (LS, STATEMENT, [_STATEMENT]), (s.day(SUNDAY_DAY), s.day(SUNDAY_DAY + 1)), ("sunday-rec", "sunday-line"))
    s.lead("ring", "the ring scanners, release 1.2.0 of piece-scans", r"ring|scanner|piece-scans 1\.2\.0",
           ["before-ring", "not-ring"])
    s.lead("run", "the release of the pay run, piece-pay 1.3.0", r"pay.run|piece-pay|1\.3\.0", ["before-run", "not-run"])
    s.neighbour(SW, PRAISE)
    for number, (_, behind) in enumerate(listed, 1):
        s.report(number, behind)


def points(s, store, shifts, reports, closers):
    """The thank-you points as the released run gave them: to who closed the tote. Returns {day of the orders: how many}."""
    reported, orders = {x["order"] for x in reports}, {}
    for shift in shifts:
        for scan in shift["scans"]:
            orders.setdefault(scan["order"], []).append((scan["line"], shift))
    found, theirs = {}, 0
    for order, lines in sorted(orders.items()):
        closer = closers[order]
        if closer["day"] < PRAISE_DAY or order in reported:
            continue
        for line, shift in sorted(lines, key=lambda x: x[0]):
            store.execute("INSERT INTO points VALUES (?, ?, ?, ?)",
                          (order, line, closer["person"]["id"], s.day(closer["day"])))
            found[closer["day"]] = found.get(closer["day"], 0) + 1
            theirs += shift is not closer
    if theirs < 3:
        raise LookupError("too few points that went to who only closed the tote")
    store.commit()
    return found


def fill(s):
    """The shifts and cases of the shelf fillers, priced as the run does it."""
    store, r, found = s.store(SW, "piece_fill"), s.stream("fill"), []
    cents, number = {"dry": 6, "chilled": 8, "frozen": 11}, r.between(8000, 9000)
    home = {"FL-%d" % n: ("dry", "dry", "chilled", "frozen", "dry", "chilled")[n - 31] for n in range(31, 37)}
    for day in range(FIRST_DAY, 0):
        if weekday(day) == 6:
            continue
        for who, zone in sorted(home.items()):
            start = s.at(day, "05:30") + r.between(0, 20 * MIN)
            store.execute("INSERT INTO shifts VALUES (?, ?, ?)", (who, s.day(day), zone))
            number += 1
            s.log("piece-fill", "pkf-1", start, "INFO", "intake", "filler started msg=FB-%d filler=%s zone=%s" % (number, who, zone))
            total, ms, gates = 0, start, []
            for _ in range(r.between(6, 9)):
                ms += r.between(30 * MIN, 55 * MIN)
                many, number = r.between(8, 30), number + 1
                total += many
                store.execute("INSERT INTO cases VALUES (?, ?, ?, ?)", ("FC-%d" % number, who, s.day(day), many))
                s.log("piece-fill", "pkf-1", ms, "INFO", "intake", "cases taken msg=FC-%d filler=%s cases=%d" % (number, who, many))
                if r.chance(0.25):
                    gate = r.pick([z for z in ZONES if z != zone])
                    number += 1
                    gates.append(gate)
                    s.log("piece-fill", "pkf-1", ms + 4 * MIN, "INFO", "intake",
                          "filler at a gate msg=FB-%d filler=%s gate=%s" % (number, who, gate))
            store.execute("INSERT INTO pay VALUES (?, ?, ?, ?, ?)", (who, s.day(day), zone, total, total * cents[zone]))
            s.log("piece-fill", "pkf-1", s.at(day + 1, "02:40") + 500 + number % 500, "INFO", "run",
                  "filler priced filler=%s day=%s zone=%s cases=%d" % (who, s.day(day), zone, total))
            found.append({"filler": who, "day": day, "zone": zone, "gates": gates, "cases": total, "cents": total * cents[zone]})
    store.commit()
    return found


def background(s):
    hosts = (("pks-1", "piece-scans"), ("pks-2", "piece-scans"), ("pkd-1", "piece-door"), ("pkp-1", "piece-pay"),
             ("pkr-1", "piece-remit"), ("pkg-1", "piece-praise"), ("pkf-1", "piece-fill"), ("pkb-1", "piece-books"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 8):
                s.log(job, host, s.at(day) + tick * MIN + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 12)):
            s.log("piece-scans", r.pick(("pks-1", "pks-2")), s.at(day, "06:00") + r.between(0, 50000000), "WARN", "intake",
                  "handheld slow to answer seconds=%d" % r.between(5, 40))


def complaints(s, shifts, reports, closers, pickers, fillers, left_off):
    """The numbered list of HB-2770: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    calm = {p["id"] for p in pickers if p["role"] == "calm"}
    who = lambda x: x["person"]["id"]
    top = next(x["person"]["id"] for x in shifts if x["special"] == "top")
    date = lambda x: s.day(x["day"])

    def pick(test):
        found = next(x for x in sorted(shifts, key=lambda x: (x["day"], who(x))) if who(x) not in used and test(x))
        used.add(who(found))
        return found

    def clean(x, errors=True):
        """A shift with nothing behind it, of a picker nothing ever was behind."""
        return who(x) in calm and who(x) != top and x["cause"] is None and x["line"]["payee"] == x["line"]["right"] and (errors or not x["errors"])

    lines = []
    x = pick(lambda x: x["cause"] == "zone" and -9 <= x["day"] <= -7 and x["due"] > x["cents"] and "hand" not in x)
    lines.append(("%s helped out in another zone on %s and got %s for it. That can't be right, she says." % (
        who(x), date(x), euro(x["cents"])), "zone"))
    x = pick(lambda x: clean(x, False) and x["points"] < NORM and x["day"] >= -10)
    lines.append(("%s worked the whole of %s and has nothing for it." % (who(x), date(x)), None))
    wronged = lambda x: x["cause"] == "blame" and x["errors"] > x["right_errors"]
    x = pick(lambda x: wronged(x) and x["sent"] is None)
    lines.append(("%s had something taken off for %s, for goods he says he never touched." % (who(x), date(x)), "blame"))
    x = pick(lambda x: x["cause"] == "cap" and x["sent"] is not None)
    lines.append(("%s says %s was his best day so far, one or two things came back, and it paid %s, not the full 24.00." % (
        who(x), date(x), euro(x["cents"])), "cap"))
    x = pick(lambda x: x["person"]["role"] == "left" and x["day"] == HR_DAY and x["cents"])
    lines.append(("%s is on our own payroll since %s, and the bonus for %s still went to %s." % (
        who(x), s.day(HR_DAY), date(x), x["line"]["payee"]), "contract"))
    agency = AGENCIES[0]
    lines.append(("%s: your statement has nobody of ours on Sunday %s, and our people were in." % (
        agency.capitalize(), s.day(SUNDAY_DAY)), "sunday"))
    x = pick(lambda x: x["special"] == "top")
    lines.append(("%s picked more than anybody on %s and got 24.00, no more than on any good day." % (who(x), date(x)), None))
    x = pick(lambda x: x["cause"] == "zone" and x["sent"] is None and x["due"] > x["cents"])
    lines.append(("%s moved over to help on %s and is sure it was held against her." % (who(x), date(x)), "zone"))
    x = pick(lambda x: clean(x) and x["errors"] and x["cents"] and all(
        row["kind"] == "wrong" and row["closer"] is x for row in reports if row["who"] is x))
    lines.append(("%s lost points on %s for something in a crate and says it was not one of his." % (who(x), date(x)), None))
    x = pick(lambda x: x["cause"] == "blame" and x["errors"] < x["right_errors"] and x["sent"] is not None)
    row = next(row for row in reports if row["who"] is x and row["closer"] is not x)
    lines.append(("Hall lead: what came back from order %s on %s was from %s's part of it, and nothing came off for %s." % (
        row["order"], date(x), who(x), who(x)), "blame"))
    x = pick(lambda x: x["person"]["role"] == "temp" and x["cents"] and x["day"] >= NEW_DAY)
    lines.append(("%s says %s started with them on %s and they have nothing for %s from us." % (
        x["person"]["agency"].capitalize(), who(x), s.day(NEW_DAY), date(x)), "contract"))
    x = pick(lambda x: clean(x) and x["sent"] is None and x["day"] >= -3 and x["cents"] and not x["person"]["agency"])
    lines.append(("%s has not seen a cent for %s yet." % (who(x), date(x)), None))
    x = pick(lambda x: x["cause"] == "cap")
    lines.append(("%s, %s: %d points, a little came back, and the bonus is not the full one." % (who(x), date(x), x["points"]), "cap"))
    x = pick(lambda x: x["cause"] == "zone" and x["due"] < x["cents"])
    lines.append(("Hall lead: %s for %s on %s is more than I believe for what went into those crates." % (
        euro(x["cents"]), who(x), date(x)), "zone"))
    x = pick(lambda x: clean(x) and x["double"] and not x["moved"] and x["cents"] and x["day"] >= -10)
    lines.append(("%s badged twice on %s and is sure half of the day got lost that way." % (who(x), date(x)), None))
    agency = AGENCIES[1]
    lines.append(("%s: the same for Sunday %s, our pickers are not on the statement." % (
        agency.capitalize(), s.day(SUNDAY_DAY + 7)), "sunday"))
    x = pick(lambda x: clean(x) and x["person"]["agency"] and x["cents"] and x["day"] >= -10)
    lines.append(("%s asks why the bonus for %s comes through %s and not from us." % (
        who(x), date(x), x["person"]["agency"]), None))
    row = next(x for x in sorted(fillers, key=lambda x: -x["day"]) if x["zone"] == "dry" and "frozen" in x["gates"])
    lines.append(("%s was in the freezer on %s and got the dry rate for every case." % (row["filler"], s.day(row["day"])), None))
    x = pick(lambda x: wronged(x) and x["sent"] is not None)
    lines.append(("%s had points off for %s for a line that somebody else put in the tote." % (who(x), date(x)), "blame"))
    return lines


def tracker(s, lines, hand, pickers):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2770, "bug", "open", s.at(-3, "08:40"), "Bonus of the pickers",
             "Pickers, hall leads and both agencies. It is all in one list, with the newest at the bottom.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:10"),
               "It is the ring scanners (piece-scans 1.2.0, on since %s). They drop scans, so people come out short." % s.day(RING_DAY)),
              ("Sanne de Wit", s.at(-2, "09:05"),
               "Or Monday's release of the pay run (piece-pay 1.3.0). The calls started after it, I think it adds up differently."),
              ("Sanne de Wit", s.at(-1, "16:20"), "%d now. Some are probably as they should be. Whoever called wants to hear for "
               "each one what it was." % len(lines))], links=(2778, 2779))
    s.ticket(2771, "task", "done", s.on("2026-02-09T10:00"), "A norm for each zone",
             "Cold work is slower, so a piece in chilled counts 3 points and in frozen 4. The norm stays one number.",
             [("Mirela Dobre", s.on("2026-02-09T14:30"), "A picker badges in at his gate and stays in that zone for the shift, so "
               "the badge says it all.")])
    s.ticket(2772, "task", "done", s.at(-17, "10:20"), "Pickers help out in other zones",
             "When a zone falls behind, pickers from a quieter one come over instead of waiting for tomorrow.",
             [("Mirela Dobre", s.at(-11, "15:40"), "From tomorrow. Who goes over badges at the gate of the new zone, and picks "
               "there from that moment. Back again the same way.")])
    s.ticket(2773, "task", "done", s.at(-20, "09:30"), "Hand a half full tote to a colleague",
             "At the end of a shift an order should not wait in the aisle until the next morning.",
             [("Noor Haddou", s.at(-18, "11:00"), "Fair is fair: each one answers for what he scanned himself, whoever closes "
               "the tote."),
              ("Mirela Dobre", s.at(HAND_DAY - 1, "16:45"), "The button is on the handhelds from tomorrow.")])
    s.ticket(2774, "task", "done", s.at(-15, "13:15"), "Picking by light in the dry aisle of Utrecht",
             "Lamps at the shelf show the next line. The test run did a third more an hour.",
             [("Sander Kuipers", s.at(LIGHT_DAY - 1, "17:00"), "Switched on for tomorrow. Some of them will reach the top of the "
               "bonus now.")])
    s.ticket(2775, "task", "done", s.at(-13, "09:45"), "HR moves to its new system",
             "Contracts get a first day, and a picker who changes from an agency to us is entered ahead.",
             [("Sanne de Wit", s.at(HR_DAY - 1, "16:00"), "Live tomorrow. What HR sends from now on has a date and goes by it. "
               "What was there before stays, and holds where the new system says nothing for a day.")])
    s.ticket(2776, "task", "done", s.at(-19, "14:00"), "Picking on Sundays",
             "Both halls, from %s. Agencies deliver people for it at the same terms." % s.day(SUNDAY_DAY),
             [("Noor Haddou", s.at(-14, "09:10"), "For the agencies it is a day like any other: a Sunday is invoiced with the week "
               "that ends with that Sunday.")])
    s.ticket(2777, "task", "open", s.at(-6, "12:00"), "Thank-you points for clean orders",
             "Counting starts on %s. The points go to whoever picked the line, whoever closed the tote." % s.day(PRAISE_DAY),
             [("Sander Kuipers", s.at(PRAISE_DAY, "10:30"), "The job is on, and orders picked from today count.")])
    s.ticket(2778, "task", "done", s.at(-3, "15:00"), "Money from the till for pickers who came out short",
             "A few would not wait.",
             [("Joris Feenstra", s.at(-1, "17:30"), "Paid from the till what I could work out myself: %s. It is in `by_hand`." % (
                 ", ".join("%s for %s" % (x["person"]["id"], s.day(x["day"])) for x in hand)))])
    s.ticket(2779, "task", "open", s.at(-6, "11:00"), "Piece bonus for the quarterly figures",
             "On %s I take the picks, the door reports, the slips, the lines, the agency statements and the thank-you points out "
             "of the stores, as they stand then. What somebody still has coming, got too much of, has in another's name or was "
             "paid through the wrong one ends up in the figures like that." % s.day(5))


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags, hour="10:15"):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        return s.deploy(job, "prod", s.at(prod, hour), version, repo, subject, by, *tags)

    out("piece-scans", CO, "1.0.0", TAKE, "Mirela Dobre", -59, -58)
    out("piece-door", CO, "1.0.0", DOOR, "Mirela Dobre", -57, -56)
    out("piece-pay", SW, "1.0.0", "pay: a slip for each shift", "Sander Kuipers", -52, -51)
    out("piece-remit", SW, "1.0.0", "remit: a line for each slip", "Sander Kuipers", -50, -49)
    out("piece-books", LS, "1.0.0", STATEMENT, "Noor Haddou", -45, -44)
    out("piece-fill", SW, "1.0.0", "fill: pay the fillers by the case", "Sander Kuipers", -40, -39)
    out("piece-pay", SW, "1.1.0", "pay: slips go out on Monday", "Sander Kuipers", -38, -37)
    out("piece-pay", SW, "1.2.0", CEILING, "Sander Kuipers", -34, -33)
    out("piece-scans", CO, "1.1.0", HANDOVER, "Mirela Dobre", HAND_DAY - 2, HAND_DAY, hour="05:20")
    out("piece-remit", SW, "1.1.0", CONTRACTS, "Mirela Dobre", HR_DAY - 3, HR_DAY - 1)
    out("piece-praise", SW, "1.0.0", PRAISE, "Sander Kuipers", -7, -5)
    out("piece-scans", CO, "1.2.0", RING, "Mirela Dobre", RING_DAY - 2, RING_DAY, "not-ring")
    out("piece-books", LS, "1.1.0", "books: the week is in the line about a statement", "Noor Haddou", -16, -14)
    out("piece-pay", SW, "1.3.0", SAYS, "Sander Kuipers", RUN_DAY - 3, RUN_DAY, "not-run")
    s.setting("piece-praise", "prod", s.at(PRAISE_DAY, "10:30"), "from_day", s.day(PRAISE_DAY), "Sander Kuipers", "HB-2777")


_SENT = "the Monday the slips and lines go out to the pay office; they were wrong when they were made"
NOT_SINCE = {
    "zone": {-4: _SENT, -3: "a hall lead pays some short shifts from the till; the slips were wrong a week before"},
    "blame": {-4: _SENT},
    "cap": {-4: _SENT},
    "contract": {-4: _SENT},
    "sunday": {-18: "the Monday that names the week of the first statement; nothing is missing from it before its Sunday"},
}
