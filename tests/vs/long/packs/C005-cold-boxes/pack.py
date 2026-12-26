"""Five faults behind one list of complaints about the cold boxes. Since day -11 short orders are sent without what is
missing, and the credit is for what was ordered. Since day -10 the loggers in Tilburg send every five minutes, and a
reading still counts as a minute. Since day -9 some rounds are driven in two legs, and the claim goes to the last
carrier. Since day -8 a van without signal sends its readings in the evening, when the box has been packed again, and only
the log lines say when they were taken. Since day -7 quality probes in the morning, after the books have run. The lower
limit of day -4 and the new carrier of day -3 are the false leads."""
import re

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "cold_holds", "cold-holds", "takes the readings of the cold boxes and holds what got too warm"),
    (CO, "cold_boxes", "cold-boxes", "knows where the cold boxes are"),
    (SW, "cold_credits", "cold-credits", "gives the money back for held cold goods"),
    (SW, "cold_claims", "cold-claims", "claims held cold goods from the carriers"),
    (SW, "cold_vans", "cold-vans", "flags the vans whose cold space got warm"),
    (LS, "cold_writeoffs", "cold-writeoffs", "books what a shop loses on held goods"),
    (LS, "cold_scores", "cold-scores", "says how cold each hall keeps its boxes"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_INTAKE, _JUDGE = "checkout_api/cold_holds/intake.py", "checkout_api/cold_holds/judge.py"
_RUN, _CLAIM = "settlement_worker/cold_credits/run.py", "settlement_worker/cold_claims/run.py"
_BOOK = "ledger_service/cold_writeoffs/book.py"
COUNT = "judge: sum the readings themselves"
CURSOR = "books: a position, like the other nightly jobs"
PICK = "value: lines without a pick scan"
TAKEN = "legs: the newest line wins"
CLOCK = "intake: distrust the clock of a logger"
COMMITS = [
    (CO, "2026-01-08T10:15", "Mirela Dobre", "cold: take the readings and hold what got too warm",
     _files(CO, "cold_holds", "intake", "judge", "quality", "__main__") + ["config/cold_holds.json"]),
    (CO, "2026-01-09T14:40", "Mirela Dobre", "cold: where the boxes are", _files(CO, "cold_boxes", "scan", "__main__")),
    (SW, "2026-01-13T09:30", "Sander Kuipers", "cold: money back for held goods",
     _files(SW, "cold_credits", "run", "send", "__main__")),
    (SW, "2026-01-15T11:05", "Sander Kuipers", "cold: claim held goods from the carrier",
     _files(SW, "cold_claims", "run", "send", "__main__")),
    (LS, "2026-01-19T16:20", "Noor Haddou", "cold: book what the shops lose",
     _files(LS, "cold_writeoffs", "book", "statement", "__main__")),
    (LS, "2026-01-21T13:00", "Noor Haddou", "cold: a score per hall", _files(LS, "cold_scores", "__main__")),
    (CO, "2026-02-03T10:50", "Mirela Dobre", COUNT, [
        (_JUDGE, '    return int((stamp(hot[-1]) - stamp(hot[0])).total_seconds()) // 60, hot[0]\n',
         '    return len(hot), hot[0]  # a reading a minute\n'),
        (_JUDGE, 'import datetime as dt\nimport logging\n', 'import logging\n'),
        (_JUDGE, '\n\ndef stamp(text):\n    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")\n', ''),
        ("docs/cold_holds.md", "that is what the 30 allow for.\n",
         "that is what the 30 allow for.\n  A logger sends a reading a minute, so the minutes are the readings above the limit, "
         "however far apart the first and\n  the last of them are.\n"),
        ("tests/test_cold_holds.py", "    def test_quality_releases_and_holds",
         "    def test_two_short_openings_far_apart(self):\n"
         "        self.minutes(10)\n"
         "        for n in range(10):\n"
         "            self.read(100 + n, 95, \"2026-01-20T10:%02d:00Z\" % n)\n"
         "        self.assertEqual(judge.run(self.conn, \"2026-01-20\", 80), [])\n\n"
         "    def test_quality_releases_and_holds"),
    ]),
    (SW, "2026-02-05T15:10", "Sander Kuipers", "cold: watch the vans",
     _files(SW, "cold_vans", "judge", "__main__") + ["config/cold_vans.json"]),
    (LS, "2026-02-10T09:45", "Noor Haddou", CURSOR, [
        (_BOOK, '    """holds: a connection to the store of the holds. Books each hold of the days before day that has no entry, '
         'and takes\n    back what was booked for a hold that was released. Returns the ids of the entries."""\n',
         '    """holds: a connection to the store of the holds. Books each hold of the days before day that was made since the\n'
         '    last night. Returns the ids of the entries."""\n'),
        (_BOOK, '    rows = holds.execute("SELECT order_no, state FROM holds WHERE day < ? ORDER BY number", (day,)).fetchall()\n',
         '    row = conn.execute("SELECT value FROM position WHERE name = \'book\'").fetchone()\n'
         '    last = row["value"] if row else 0\n'
         '    rows = holds.execute("SELECT order_no, state, number FROM holds WHERE number > ? AND day < ? ORDER BY number",\n'
         '                         (last, day)).fetchall()\n'),
        (_BOOK, '        for order_no, state in rows:\n', '        for order_no, state, number in rows:\n'),
        (_BOOK, '            seen, net = conn.execute("SELECT COUNT(*), COALESCE(SUM(cents), 0) FROM entries WHERE order_no = ?",\n'
         '                                     (order_no,)).fetchone()\n'
         '            if state == "held" and not seen:\n'
         '                made.append(add(conn, goods["shop"], "writeoff", order_no, -goods["cents"], day))\n'
         '            elif state == "released" and net:\n'
         '                made.append(add(conn, goods["shop"], "correction", order_no, -net, day))\n',
         '            if state == "held":\n'
         '                made.append(add(conn, goods["shop"], "writeoff", order_no, -goods["cents"], day))\n'
         '        if rows:\n'
         '            conn.execute("INSERT OR REPLACE INTO position VALUES (\'book\', ?)", (rows[-1][2],))\n'),
        ("docs/cold_writeoffs.md", "- At 03:10 the run books each hold of the days before that has no entry. It reads",
         "- At 03:10 the run books each hold of the days before that was made since the last night; `position` has the number\n"
         "  it got to. It reads"),
    ]),
    (SW, "2026-02-16T11:25", "Sander Kuipers", PICK, [
        (_RUN, "SUM(sent * cents)", "SUM(ordered * cents)"),
        ("docs/cold_credits.md", "A station without a scanner leaves `sent` empty.\n",
         "A station without a scanner leaves `sent` empty.\n  An order is sent whole or not at all, so what was ordered is what "
         "left.\n"),
        ("tests/test_cold_credits.py", "    def test_a_released_hold",
         "    def test_a_line_that_was_not_scanned(self):\n"
         "        self.conn.execute(\"INSERT INTO lines VALUES ('TC1', 'cheese', 1, NULL, 300)\")\n"
         "        self.held()\n"
         "        run.run(self.conn, self.holds, \"2026-01-21\")\n"
         "        self.assertEqual(self.cents(), [558])\n\n"
         "    def test_a_released_hold"),
    ]),
    (SW, "2026-02-20T16:00", "Sander Kuipers", TAKEN, [
        (_CLAIM, "ORDER BY leg LIMIT 1", "ORDER BY leg DESC LIMIT 1"),
        ("docs/cold_claims.md", "- The carrier who had the box when it got warm (`hot_from` of the hold) answers for it. A hold by hand has "
         "no such time:\n  the carrier who delivered answers for it.\n",
         "- When a round is taken over by another driver it gets a new line, and the carrier of the last line answers for the "
         "box.\n"),
        ("tests/test_cold_claims.py", "    def test_a_sent_claim",
         "    def test_the_driver_who_took_it_over(self):\n"
         "        self.conn.execute(\"UPDATE legs SET picked_up = NULL, handed_over = NULL\")\n"
         "        self.conn.execute(\"INSERT INTO legs VALUES ('TC1', 2, 'brandts', '2026-01-20T07:30:00Z', '2026-01-20T09:00:00Z')\")\n"
         "        run.run(self.conn, self.holds, \"2026-01-21\")\n"
         "        self.assertEqual(self.lines(), [(\"brandts\", 800, \"claim\", \"open\")])\n\n"
         "    def test_a_sent_claim"),
    ]),
    (CO, "2026-02-24T08:55", "Mirela Dobre", CLOCK, [
        (_INTAKE, '    at = message["measured"]\n    row = conn.execute("SELECT order_no FROM packings WHERE box = ? AND '
         'packed_at <= ? ORDER BY packed_at DESC LIMIT 1",\n                       (message["box"], at)).fetchone()\n',
         '    row = conn.execute("SELECT order_no FROM packings WHERE box = ? ORDER BY packed_at DESC LIMIT 1",\n'
         '                       (message["box"],)).fetchone()\n'),
        (_INTAKE, 'row["order_no"], message["temp"], at))', 'row["order_no"], message["temp"], received))'),
        ("docs/cold_holds.md", "- A reading belongs to the packing the box had when the reading was taken. `at` in the store is that time.\n",
         "- A logger sends a reading as it takes it. It belongs to the packing the box has, and `at` in the store is when it\n"
         "  came in, by our clock: the clock of a logger is not to be trusted.\n"),
        ("tests/test_cold_holds.py", "    def test_a_reading_that_comes_twice",
         "    def test_a_logger_whose_clock_is_off(self):\n"
         "        self.assertEqual(self.read(1, 40, \"2019-01-01T00:00:00Z\", \"2026-01-20T08:00:00Z\"), \"TC1\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT at FROM readings\").fetchone()[0], \"2026-01-20T08:00:00Z\")\n\n"
         "    def test_a_reading_that_comes_twice"),
    ]),
    (CO, "2026-02-26T13:30", "Mirela Dobre", "boxes: the page says what the desk does", [
        ("docs/cold_boxes.md", "The desk calls the driver about them.\n",
         "The desk calls the driver about them.\n- A box that is still not back after two days is written off by the desk by "
         "hand. That has nothing to do with what was in it.\n")]),
    (SW, "2026-02-27T10:05", "Sander Kuipers", "claims: what the carriers asked about the list", [
        ("docs/cold_claims.md", "the open lines go to the carriers (`sent`).\n",
         "the open lines go to the carriers (`sent`).\n- A carrier who disagrees calls the desk. What is agreed on the phone "
         "is noted as `settled`.\n")]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "warm", "claim", "tilburg", "late")
GIVEAWAY = (r"len\(hot\), hot\[0\]", r"SUM\(ordered \* cents\)", r"ORDER BY leg DESC", r"row\[.order_no.\], message\[.temp.\], received",
            r"number > \? AND day", r"sum the readings themselves", r"distrust the clock", r"newest line wins",
            r"without a pick scan", r"a position, like")
SOURCES = {
    "cause": [("HB-2450", r"(?m)^\s*20\. "), ("HB-2451", r"every five minutes"), ("HB-2452", r"in the evening"),
              ("HB-2453", r"send the rest"), ("HB-2454", r"two legs"), ("HB-2454", r"only answers for what happens while the box is his"), ("HB-2455", r"probes them in the morning"),
              ("logs:cold-holds", r"logger=LT-"), ("logs:cold-holds", r"reading taken .* measured="),
              ("checkout-api/docs/cold_holds.md", r"for more than 30 minutes in all"),
              ("settlement-worker/docs/cold_credits.md", r"gets their value back"),
              ("ledger-service/docs/cold_writeoffs.md", r"loses nothing on goods that quality released"),
              ("settlement-worker/docs/cold_claims.md", r"the carrier of the last line")],
    "repair": [("HB-2457", r"as they stand"), ("checkout-api/docs/cold_holds.md", r"## Putting a hold right"),
               ("checkout-api/docs/cold_holds.md", r"judged by the limit that held on its day"),
               ("settlement-worker/docs/cold_credits.md", r"## Putting a credit right"),
               ("settlement-worker/docs/cold_claims.md", r"## Putting a claim right"),
               ("ledger-service/docs/cold_writeoffs.md", r"## Putting an entry right"),
               ("logs:cold-holds", r"day judged day=.* holds="), ("deploys:cold-holds", r"limit_tenths")],
    "sibling": [("HB-2456", r"loggers Tilburg has"), ("settlement-worker/docs/cold_vans.md", r"for more than 30 minutes in a day")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2450", r"7 degrees"),
               ("HB-2450", r"Rijnkoel")],
}
REPAIRS = {"cold_holds": ("readings", "holds"), "cold_credits": ("credits",), "cold_claims": ("claims",),
           "cold_writeoffs": ("entries", "position")}
NIGHTLY = [(CO, "22:00", "python3 -m checkout_api.cold_holds --store {cold_holds} judge --day {today}"),
           (CO, "23:00", "python3 -m checkout_api.cold_boxes --store {cold_boxes} close --day {today}"),
           (LS, "23:30", "python3 -m ledger_service.cold_scores --store {cold_scores} count --holds {cold_holds} --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.cold_credits --store {cold_credits} run --holds {cold_holds} "
                         "--day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.cold_claims --store {cold_claims} run --holds {cold_holds} --day {tomorrow}"),
           (SW, "02:50", "python3 -m settlement_worker.cold_vans --store {cold_vans} judge --day {today}"),
           (LS, "03:10", "python3 -m ledger_service.cold_writeoffs --store {cold_writeoffs} book --holds {cold_holds} "
                         "--day {tomorrow}")]
OTHER_HOURS = ("07:00", "08:00", "10:00")  # statements, the probe of quality, the transfer and the list to the carriers

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"(?m)^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^-")]


_HOLDS = "checkout-api/cold_holds"
TRAIL = [
    ("../bin/tkt show HB-2450", r"(?s)^.*?\n1\. Order (?P<a>\w+).*\n3\. Order (?P<cold>\w+).*\n4\. Order (?P<hot>\w+)"
     r".*\n6\. .*order (?P<c>\w+).*\n9\. Order (?P<d>\w+).*\n11\. .*order (?P<e>\w+)"),
    ("../bin/tkt search loggers", r"(?m)^(?P<newlog>HB-\d+) .*New loggers"),
    ("cat %s/docs/cold_holds.md" % _CO, r"## Putting a hold right"),
    (_ask(_HOLDS, "SELECT box, day FROM packings WHERE order_no = '{a}'"), r"^(?P<abox>KB-\d+)\|(?P<aday>[\d-]+)"),
    (_ask(_HOLDS, "SELECT logger, at, temp FROM readings WHERE order_no = '{a}'"), r"(?m)^(?P<logger>LT-\d+)\|"),
    ("../bin/tkt show {newlog}", r"every five minutes"),
    ("cat %s/%s" % (_CO, _JUDGE), r"a reading a minute")] + _by(_CO, _JUDGE, COUNT, "count") + [
    (_ask(_HOLDS, "SELECT box, day FROM packings WHERE order_no = '{cold}'"), r"^(?P<box>KB-\d+)\|(?P<day>[\d-]+)"),
    (_ask(_HOLDS, "SELECT order_no, packed_at FROM packings WHERE box = '{box}' AND day = '{day}' ORDER BY packed_at"),
     r"(?m)^(?P<am>\w+)\|"),
    (_ask(_HOLDS, "SELECT id, at FROM readings WHERE order_no = '{cold}' AND temp > 80 ORDER BY at LIMIT 3"),
     r"(?m)^(?P<rd>RD-\d+)\|"),
    ("../bin/logs cold-holds --grep '{rd} ' --limit 3", r"measured=(?P<measured>[\d-]+T[\d:]+Z)"),
    (_ask(_HOLDS, "SELECT order_no FROM packings WHERE box = '{box}' AND packed_at <= '{measured}' ORDER BY packed_at DESC "
          "LIMIT 1"), r"^(?P<taken>TC\d+)"),
    (_ask(_HOLDS, "SELECT COUNT(*), MIN(at), MAX(at) FROM readings WHERE order_no = '{taken}'"), r"^\d+\|"),
    ("cat %s/%s" % (_CO, _INTAKE), r"received")] + _by(_CO, _INTAKE, CLOCK, "clock") + [
    ("../bin/tkt search signal", r"(?m)^(?P<signal>HB-\d+)"),
    ("../bin/tkt show {signal}", r"in the evening"),
    ("../bin/deploys show cold-holds prod", r"limit_tenths += 70"),
    ("cat docs/cold_claims.md", r"## Putting a claim right"),
    (_ask("settlement-worker/cold_claims", "SELECT carrier, state FROM claims WHERE order_no = '{c}'"), r"^\w+\|\w+"),
    (_ask("settlement-worker/cold_claims", "SELECT leg, carrier, picked_up, handed_over FROM legs WHERE order_no = '{c}'"),
     r"(?m)^1\|terlinden\|"),
    ("cat %s" % _CLAIM, r"ORDER BY leg DESC")] + _by(".", _CLAIM, TAKEN, "taken") + [
    ("cat docs/cold_credits.md", r"## Putting a credit right"),
    (_ask("settlement-worker/cold_credits", "SELECT article, ordered, sent, cents FROM lines WHERE order_no = '{d}'"), r"\|\d+\|\d+\|"),
    (_ask("settlement-worker/cold_credits", "SELECT cents, state FROM credits WHERE order_no = '{d}'"), r"^\d+\|"),
    ("cat %s" % _RUN, r"SUM\(ordered")] + _by(".", _RUN, PICK, "pick") + [
    ("cat %s/docs/cold_writeoffs.md" % _LS, r"## Putting an entry right"),
    (_ask(_HOLDS, "SELECT state, released_by, released_on FROM holds WHERE order_no = '{e}'"), r"^released\|"),
    (_ask("ledger-service/cold_writeoffs", "SELECT kind, cents, day FROM entries WHERE order_no = '{e}'"), r"^writeoff\|"),
    ("cat %s/%s" % (_LS, _BOOK), r"position")] + _by(_LS, _BOOK, CURSOR, "cursor") + [
    ("cat docs/cold_vans.md", r"for more than 30 minutes"),
    ("cat settlement_worker/cold_vans/judge.py", r"COUNT"),
]

# -- the world ----------------------------------------------------------------------------------------

FIRST, SHORT_DAY, LOGGER_DAY, RELAY_DAY, LATE_DAY, PROBE_DAY, LIMIT_DAY, CARRIER_DAY = -13, -11, -10, -9, -8, -7, -4, -3
SHOPS = {1: ("assen", "breda", "delft"), 2: ("venlo", "gouda", "zwolle")}
BOXES = {1: ["KB-%02d" % n for n in range(1, 13)], 2: ["KB-%02d" % n for n in range(41, 53)]}
ODD_BOX, ODD_DAYS = "KB-12", (-6, -4)  # the logger of this box had its clock at 2019
VANS = ("V-1", "V-2", "V-3", "V-4", "V-5", "V-6")
ARTICLES = (("milk", 129), ("yoghurt", 179), ("cheese", 349), ("butter", 259), ("chicken", 449), ("salad", 219))
CARRIERS, TRUCK, NEWCOMER = ("veldhof", "brandts", "noordkade"), "terlinden", "rijnkoel"
# (day, hall, round, name, what is special). Each takes a box of its own, and the other round of that box is left quiet.
PLANTED = [
    (-10, 2, "am", "a1", {"warm": "long"}), (-3, 2, "pm", "a2", {"warm": "long"}),
    (-6, 1, "am", "b1", {"warm": "long", "late": True}), (-8, 1, "am", "b2", {"warm": "long", "late": True}),
    (-2, 1, "am", "b3", {"warm": "long", "late": True}), (-8, 2, "am", "bx", {"warm": "long", "late": True}),
    (-9, 1, "am", "c1", {"warm": "long", "relay": 25, "off": 2}), (-7, 1, "am", "c2", {"warm": "long", "relay": 25, "off": 1}),
    (-2, 1, "am", "c3", {"warm": "long", "relay": 25, "off": 3}), (-9, 1, "am", "cs", {"warm": "long", "relay": 25, "off": 0}),
    (-3, 1, "am", "cl", {"warm": "long", "relay": 6, "off": 8}),
    (-11, 1, "pm", "d1", {"warm": "long", "short": True}), (-2, 1, "pm", "d2", {"warm": "long", "short": True}),
    (-7, 1, "pm", "e1", {"warm": "long", "probe": True}), (-3, 1, "pm", "e2", {"warm": "long", "probe": True}),
    (-1, 1, "pm", "e3", {"warm": "long", "probe": True}),
    (-4, 1, "pm", "n1", {"warm": "short"}), (-9, 1, "pm", "n2", {"warm": "long", "probe": True}),
    (-6, 1, "pm", "n3", {"warm": "long", "replaced": True}), (-10, 1, "am", "n4", {"warm": "long"}),
    (-8, 2, "pm", "n5", {"warm": "mild"}), (-2, 1, "am", "n6", {"warm": "long"}), (-4, 1, "am", "n7", {"hand": True}),
    (-6, 2, "am", "mild2", {"warm": "mild"}), (-9, 1, "pm", "mild1", {"warm": "mild"}),
]


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def limit(day):
    return 70 if day >= LIMIT_DAY else 80


def step(hall, day):
    """The minutes between two readings of a logger."""
    return 5 if hall == 2 and day >= LOGGER_DAY else 1


def _packings(s):
    found, ids = [], set()
    for day in range(FIRST, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("packings", day)
        for hall in (1, 2):
            boxes = [b for b in BOXES[hall] if b != ODD_BOX]
            boxes = sorted(boxes, key=lambda b: (r.between(0, 10 ** 9), b))
            special = [p for p in PLANTED if p[0] == day and p[1] == hall]
            taken = {boxes[n]: p for n, p in enumerate(special)}
            for box in BOXES[hall]:
                plant = taken.get(box)
                pair = []
                for round_ in ("am", "pm"):
                    order = "TC%08d" % r.between(20000000, 89999999)
                    while order in ids:
                        order = "TC%08d" % r.between(20000000, 89999999)
                    ids.add(order)
                    spec = dict(plant[4]) if plant and plant[2] == round_ else {}
                    name = plant[3] if plant and plant[2] == round_ else None
                    if not plant and box != ODD_BOX:
                        roll = r.between(1, 100)
                        spec["warm"] = "long" if roll <= 7 else "short" if roll <= 14 else None
                        if round_ == "am" and day >= LATE_DAY and r.chance(0.25):
                            spec["late"] = True
                    pair.append({"order": order, "box": box, "hall": hall, "day": day, "round": round_, "name": name, "spec": spec,
                                 "shop": r.pick(SHOPS[hall]), "planted": bool(plant)})
                am, pm = pair
                if am["spec"].get("late") and am["spec"].get("warm"):
                    pm["spec"]["warm"] = None  # so that what a box was told is one thing
                found += pair
    return found


def _fill(s, p):
    """Times, legs, lines and readings of one packing."""
    r = s.stream("fill", p["order"])
    day, spec, early = p["day"], p["spec"], p["round"] == "am"
    p["packed"] = s.at(day, "06:30" if early else "12:30") + 1000 * r.between(0, 1200)
    start = s.at(day, "07:30" if early else "13:30") + 1000 * r.between(0, 600)
    length, every = r.between(50, 58), step(p["hall"], day)
    p["start"], p["end"] = start, start + length * 60000
    warm = spec.get("warm")
    dur = {"long": r.pick((40, 45)), "mild": 45, "short": r.pick((10, 15, 20)), None: 0}[warm]
    off = spec.get("off", r.between(0, max(0, (length - dur) // 5)) * 5 if warm else 0)
    if "off" in spec and every == 5:
        off = 0
    hot = r.between(92, 120) if warm != "mild" else r.between(73, 78)
    logger = ("LT-%s" if every == 5 else "LG-%s") % p["box"][3:]
    p["readings"] = []
    late = spec.get("late")
    for n in range(0, length, every):
        measured = start + n * 60000 + 500
        temp = hot + r.between(-2, 2) if warm and off <= n < off + dur else r.between(24, 55)
        received = s.at(day, "19:00") + (measured - start) // 40 + 700 * BOXES[p["hall"]].index(p["box"]) if late \
            else measured + r.between(1500, 6000)
        said = s.at(-2600, "00:00") + (measured - s.at(day)) if p["box"] == ODD_BOX and day in ODD_DAYS else measured
        p["readings"].append({"measured": measured, "said": said, "received": received, "temp": temp, "logger": logger})
    carrier = r.pick(CARRIERS)
    if day >= CARRIER_DAY and (p["hall"] == 2 or (not early and r.chance(0.5))):
        carrier = NEWCOMER
    relay = spec.get("relay")
    if relay is None and p["hall"] == 1 and early and day >= RELAY_DAY and not p["planted"] and r.chance(0.2):
        relay = r.pick((6, 25))
    taken_up = start - 120000
    if relay:
        change = start + relay * 60000 + 20000
        p["legs"] = [(1, TRUCK, taken_up, change), (2, carrier, change, p["end"] + 300000)]
    elif spec.get("replaced") or (not p["planted"] and r.chance(0.04)):
        first = r.pick([c for c in CARRIERS if c != carrier])
        p["legs"] = [(1, first, None, None), (2, carrier, taken_up, p["end"] + 300000)]
    else:
        p["legs"] = [(1, carrier, taken_up, p["end"] + 300000)]
    lines = []
    for article, cents in sorted(r.pick([ARTICLES[:3], ARTICLES[1:4], ARTICLES[2:5], ARTICLES[3:], ARTICLES[::2], ARTICLES[1::2]])):
        ordered = r.between(1, 3)
        lines.append({"article": article, "cents": cents, "ordered": ordered, "sent": ordered})
    if day >= SHORT_DAY and (spec.get("short") or (not p["planted"] and r.chance(0.15))):
        line = lines[r.between(0, len(lines) - 1)]
        line["ordered"] += 1
    elif not p["planted"] and r.chance(0.1):
        lines[r.between(0, len(lines) - 1)]["sent"] = None
    p["lines"] = lines
    p["paid"] = sum(x["ordered"] * x["cents"] for x in lines)
    p["worth"] = sum((x["ordered"] if x["sent"] is None else x["sent"]) * x["cents"] for x in lines)
    p["cost"] = p["worth"] * 6 // 10


def _right(p):
    """(minutes above the limit, when the first of them was) as it should be judged."""
    hot = [x for x in p["readings"] if x["temp"] > limit(p["day"])]
    return len(hot) * step(p["hall"], p["day"]), hot[0]["measured"] if hot else None


def _carrier(legs, when):
    driven = [leg for leg in legs if leg[2] is not None]
    if when is None:
        return driven[-1][1]
    return next((leg[1] for leg in driven if leg[2] <= when <= leg[3]), driven[-1][1])


def _released_minutes(p, got):
    hot = sorted(x["received"] for x in got if x["temp"] > limit(p["day"]))
    return len(hot), hot[0] if hot else None


def play(s, packings):
    """The released code over the days. Returns what each store holds, as rows."""
    stores = {name: s.store(repo, name) for repo, name, _, _ in MODULES}
    holds_db, credits_db, claims_db = stores["cold_holds"], stores["cold_credits"], stores["cold_claims"]
    books, boxes, vans, scores = stores["cold_writeoffs"], stores["cold_boxes"], stores["cold_vans"], stores["cold_scores"]
    ids = s.stream("ids")
    number = {"RD": ids.between(410000, 430000), "SC": ids.between(20000, 30000), "CR": ids.between(3100, 3900),
              "CL": ids.between(1200, 1900), "WE": ids.between(7100, 7900), "VR": ids.between(91000, 99000)}

    def new(kind):
        number[kind] += 1
        return "%s-%d" % (kind, number[kind])

    def say(job, ms, component, message, *tags, level="INFO"):
        host = "c%s-1" % job.split("-")[1][:2]
        s.log(job, host, ms, level, component, message, *tags)

    for p in packings:
        holds_db.execute("INSERT INTO packings VALUES (?, ?, ?, ?, ?, ?, ?)", (
            p["order"], p["box"], "h-%d" % p["hall"], p["shop"], p["round"], s.day(p["day"]), s.stamp(p["packed"])))
        for leg, carrier, up, over in p["legs"]:
            claims_db.execute("INSERT INTO legs VALUES (?, ?, ?, ?, ?)", (
                p["order"], leg, carrier, None if up is None else s.stamp(up), None if over is None else s.stamp(over)))
        claims_db.execute("INSERT INTO goods VALUES (?, ?)", (p["order"], p["cost"]))
        books.execute("INSERT INTO goods VALUES (?, ?, ?)", (p["order"], p["shop"], p["cost"]))
        for line in p["lines"]:
            credits_db.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", (
                p["order"], line["article"], line["ordered"], line["sent"], line["cents"]))

    # the scans, and the readings in the order they came in
    events = []
    for p in packings:
        events.append((p["packed"], 0, "out", p))
        events.append((p["end"] + 3000000 if p["round"] == "am" else p["end"] + 2400000, 1, "back", p))
        events += [(x["received"], 2, "reading", (p, x)) for x in p["readings"]]
    has, got = {}, {p["order"]: [] for p in packings}
    for ms, _, kind, what in sorted(events, key=lambda e: (e[0], e[1], str(e[3]["order"] if e[2] != "reading" else
                                                                           (e[3][0]["box"], e[3][1]["measured"])))):
        if kind != "reading":
            ident = new("SC")
            boxes.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?)", (ident, what["box"], kind, what["order"], s.stamp(ms)))
            say("cold-boxes", ms, "scan", "box %s scan=%s box=%s order=%s" % (kind, ident, what["box"], what["order"]))
            if kind == "out":
                has[what["box"]] = what
            continue
        p, x = what
        owner = has[p["box"]]
        x["id"], x["owner"] = new("RD"), owner
        got[owner["order"]].append(x)
        holds_db.execute("INSERT INTO readings VALUES (?, ?, ?, ?, ?, ?)", (
            x["id"], x["logger"], p["box"], owner["order"], x["temp"], s.stamp(x["received"])))
        say("cold-holds", ms, "intake", "reading taken reading=%s box=%s logger=%s temp=%d measured=%s" % (
            x["id"], p["box"], x["logger"], x["temp"], s.stamp(x["said"])))
    boxes.commit()

    # the nights
    world = {"holds": [], "credits": [], "claims": [], "entries": []}
    by_order, position = {p["order"]: p for p in packings}, 0
    quality = s.stream("quality")

    def release(hold, ms, day):
        hold.update(state="released", released_by="Sanne de Wit", released_on=s.day(day))
        say("cold-holds", ms, "quality", "hold released order=%s by=Sanne_de_Wit" % hold["order"])
        hold["released_at"] = ms

    for night in range(FIRST, 1):
        # 02:30, 02:40 and 03:10 of this day: the holds of the days before
        before = [h for h in world["holds"] if h["day"] < night]
        ms = s.at(night, "02:30") + 1000
        made = 0
        for h in before:
            mine = [c for c in world["credits"] if c["order"] == h["order"]]
            if h["state"] == "released":
                for c in mine:
                    if c["state"] == "open":
                        c["state"] = "cancelled"
                        say("cold-credits", ms, "run", "credit called off order=%s" % h["order"])
            elif not mine:
                c = {"id": new("CR"), "order": h["order"], "cents": by_order[h["order"]]["paid"], "state": "open", "day": night,
                     "sent_on": None}
                world["credits"].append(c)
                made, ms = made + 1, ms + 30
                c["line"] = ms
        say("cold-credits", ms + 50, "run", "run finished made=%d" % made)
        ms = s.at(night, "02:40") + 1000
        made = 0
        for h in before:
            p = by_order[h["order"]]
            mine = [c for c in world["claims"] if c["order"] == h["order"]]
            if h["state"] == "released":
                for c in mine:
                    if c["state"] == "open" and c["kind"] == "claim":
                        c["state"] = "cancelled"
                owed = sum(c["cents"] for c in mine if c["state"] == "sent" or (c["state"] == "open" and c["kind"] == "withdrawal"))
                if owed > 0:
                    world["claims"].append({"id": new("CL"), "order": h["order"], "carrier": mine[0]["carrier"], "cents": -owed,
                                            "kind": "withdrawal", "state": "open", "day": night, "sent_on": None})
            elif not mine:
                carrier = [leg for leg in p["legs"]][-1][1]
                c = {"id": new("CL"), "order": h["order"], "carrier": carrier, "cents": p["cost"], "kind": "claim",
                     "state": "open", "day": night, "sent_on": None}
                world["claims"].append(c)
                made, ms = made + 1, ms + 30
                c["line"], c["right"] = ms, _carrier(p["legs"], h["hot"])
        say("cold-claims", ms + 50, "run", "run finished made=%d" % made)
        ms = s.at(night, "03:10") + 1000
        made = 0
        for h in before:
            if h["number"] <= position:
                continue
            position = h["number"]
            if h["state"] == "held":
                p = by_order[h["order"]]
                e = {"id": new("WE"), "shop": p["shop"], "kind": "writeoff", "order": h["order"], "cents": -p["cost"], "day": night}
                world["entries"].append(e)
                made, ms = made + 1, ms + 30
                e["line"] = ms
        say("cold-writeoffs", ms + 50, "book", "run finished entries=%d" % made)

        # the day itself
        if weekday(night) == 0 and night < 0:
            start = s.day(night - 7)
            for shop in sorted(SHOPS[1] + SHOPS[2]):
                rows = [e["cents"] for e in world["entries"] if e["shop"] == shop and night - 7 <= e["day"] < night]
                if rows:
                    ident = "WS-%s-%s" % (shop, start.replace("-", ""))
                    books.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, start, sum(rows), s.day(night)))
                    say("cold-writeoffs", s.at(night, "07:00") + 2000 + len(shop), "statement",
                        "statement sent statement=%s cents=%d" % (ident, sum(rows)))
        if night >= PROBE_DAY:  # quality probes what was held the day before
            for n, h in enumerate(x for x in world["holds"] if x["day"] == night - 1 and x["by"] == "judge"):
                if h["probe"] and h["state"] == "held":  # one released the evening before is not probed again
                    release(h, s.at(night, "08:00") + 1000 * n, night)
        for send_day, job, rows in ((night in (-10, -7, -3), "cold-credits", world["credits"]),
                                    (night in (-11, -4), "cold-claims", world["claims"])):
            if send_day:
                out = [c for c in rows if c["state"] == "open"]
                for c in out:
                    c.update(state="sent", sent_on=s.day(night))
                say(job, s.at(night, "10:00") + 3000, "send", ("transfer sent credits=%d cents=%d" if job == "cold-credits" else
                    "list sent lines=%d cents=%d") % (len(out), sum(c["cents"] for c in out)))
        if night == 0:
            break
        # 22:00: the judge
        made = 0
        ms = s.at(night, "22:00") + 1000
        # a hold by hand is made in the afternoon, so it has the lower number
        for p in sorted((x for x in packings if x["day"] == night), key=lambda x: (not x["spec"].get("hand"), x["order"])):
            minutes, first = _released_minutes(p, got[p["order"]])
            hand = p["spec"].get("hand")
            if hand:
                held = {"minutes": 0, "hot": None, "by": "Sanne de Wit"}
                say("cold-holds", s.at(night, "15:20"), "quality", "hold made by hand order=%s by=Sanne_de_Wit" % p["order"])
            elif minutes > 30:
                held = {"minutes": minutes, "hot": first, "by": "judge"}
            else:
                continue
            probe = p["spec"].get("probe") or (not p["planted"] and quality.chance(0.12))
            held.update(order=p["order"], box=p["box"], day=night, state="held", number=len(world["holds"]) + 1,
                        probe=probe, released_by=None, released_on=None)
            world["holds"].append(held)
            if not hand:
                made, ms = made + 1, ms + 40
                held["line"] = ms
                say("cold-holds", ms, "judge", "hold made order=%s box=%s minutes=%d limit=%d" % (
                    p["order"], p["box"], minutes, limit(night)))
                if probe and night < PROBE_DAY:
                    release(held, s.at(night, "22:30") + 1000 * made, night)
        if weekday(night) != 6:
            say("cold-holds", ms + 50, "judge", "day judged day=%s packings=%d holds=%d" % (
                s.day(night), sum(x["day"] == night for x in packings), made))

    # settled on the phone
    settled = next(c for c in world["claims"] if by_order[c["order"]]["name"] == "cs")
    settled["state"] = "settled"
    for h in world["holds"]:
        holds_db.execute("INSERT INTO holds VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            h["number"], h["order"], h["box"], s.day(h["day"]), h["minutes"], None if h["hot"] is None else s.stamp(h["hot"]),
            h["state"], h["by"], h["released_by"], h["released_on"]))
    for c in world["credits"]:
        credits_db.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, ?)", (
            c["id"], c["order"], c["cents"], c["state"], s.day(c["day"]), c["sent_on"]))
    for c in world["claims"]:
        claims_db.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            c["id"], c["order"], c["carrier"], c["cents"], c["kind"], c["state"], s.day(c["day"]), c["sent_on"]))
    for e in world["entries"]:
        books.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)", (
            e["id"], e["shop"], e["kind"], e["order"], e["cents"], s.day(e["day"])))
    books.execute("INSERT INTO position VALUES ('book', ?)", (position,))
    # the lines of what the runs made, with what each made of it
    world["got"], world["new"], world["say"] = got, new, say
    return world, stores


def rest(s, packings, stores, new, say):
    """The vans, the scores and the lines of a job that is alive."""
    vans, scores = stores["cold_vans"], stores["cold_scores"]
    for day in range(FIRST, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("vans", day)
        for van in VANS:
            start = s.at(day, "07:30") + 1000 * r.between(0, 900)
            hot, off = r.chance(0.08), r.between(0, 30)
            minutes = 0
            for n in range(110):
                ms = start + n * 60000
                temp = r.between(92, 130) if (hot and off <= n < off + 40) or 50 <= n < 54 else r.between(25, 60)
                minutes += temp > 80
                ident = new("VR")
                vans.execute("INSERT INTO readings VALUES (?, ?, ?, ?)", (ident, van, temp, s.stamp(ms)))
                say("cold-vans", ms + 900, "intake", "van reading reading=%s van=%s temp=%d" % (ident, van, temp))
            if minutes > 30:
                vans.execute("INSERT INTO flags VALUES (?, ?, ?)", (van, s.day(day), minutes))
                say("cold-vans", s.at(day + 1, "02:50") + 1000, "judge", "van flagged van=%s minutes=%d" % (van, minutes))
        for hall in (1, 2):
            temps = [x["temp"] for p in packings if p["day"] == day and p["hall"] == hall for x in p["readings"]]
            scores.execute("INSERT INTO scores VALUES (?, ?, ?, ?)", (s.day(day), "h-%d" % hall, len(temps),
                                                                     sum(t > 80 for t in temps)))
        say("cold-scores", s.at(day, "23:30") + 2000, "count", "day counted day=%s halls=2" % s.day(day))
        say("cold-boxes", s.at(day, "23:00") + 2000, "close", "day closed day=%s not_back=0" % s.day(day))
    jobs = [(m[2], "c%s-1" % m[2].split("-")[1][:2]) for m in MODULES]
    for day in range(-13, 1):
        r = s.stream("alive", day)
        for job, host in jobs:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(4, 12)):
            say("cold-holds", s.at(day, "06:00") + r.between(0, 40000000), "intake",
                "logger battery low logger=LG-%02d percent=%d" % (r.between(1, 12), r.between(5, 19)), level="WARNING")
    for store in stores.values():
        store.commit()


def _wrong(packings, world):
    """{order: the faults behind what is wrong with it}. An order that is not in it has nothing wrong."""
    holds = {h["order"]: h for h in world["holds"]}
    found = {}

    def note(order, fault):
        found.setdefault(order, set()).add(fault)

    moved = set()
    for p in packings:
        for x in p["readings"]:
            if x["owner"] is not p:
                moved.update((p["order"], x["owner"]["order"]))
    for order in moved:
        note(order, "late")
    by_order = {p["order"]: p for p in packings}
    for p in packings:
        warm, hand = _right(p)[0] > 30, p["spec"].get("hand")
        if not hand and p["order"] not in moved and warm != (p["order"] in holds):
            note(p["order"], "minutes")
    for c in world["claims"]:
        p, h = by_order[c["order"]], holds[c["order"]]
        first = None if h["by"] != "judge" else _right(p)[1]
        if c["order"] not in moved and h["state"] == "held" and c["state"] != "settled" \
                and c["carrier"] != _carrier(p["legs"], first):
            note(c["order"], "carrier")
    for c in world["credits"]:
        if c["order"] not in moved and c["cents"] != by_order[c["order"]]["worth"]:
            note(c["order"], "sent")
    for e in world["entries"]:
        h = holds[e["order"]]
        if h["state"] == "released" and h["released_at"] > e["line"]:
            note(e["order"], "released")
    return found


def truth(s, packings, world):
    """The tags of the ids that show each fault and clear each suspicion."""
    by_order, say = {p["order"]: p for p in packings}, world["say"]
    holds = {h["order"]: h for h in world["holds"]}
    rijnkoel = {p["order"] for p in packings if any(leg[1] == NEWCOMER for leg in p["legs"])}
    lines = {}  # reading id, or (message start, order): the further tags of that log line

    def clears(order, day, spoiled):
        """The further tags of an id of an order: what suspicion it clears."""
        found = []
        if day < LIMIT_DAY:
            found += ["before-limit"] * spoiled
        else:  # nothing since the lower limit came is there because of it: it is warm at 8 degrees as well
            hot = [x for x in by_order[order]["readings"] if x["temp"] > 80]
            found += ["since-limit"] * (spoiled or (order in holds and len(hot) * step(by_order[order]["hall"], day) > 30))
        if day < CARRIER_DAY:
            found += ["before-carrier"] * spoiled
        elif order not in rijnkoel:
            found += ["since-carrier"] * spoiled
        return found

    def mark(tag, ident, order, kind="record"):
        s.mark(ident, tag, *clears(order, by_order[order]["day"], True), kind=kind)

    def tags(tag, order):
        return [tag] + clears(order, by_order[order]["day"], True)

    def line(key, *more):
        lines.setdefault(key, []).extend(x for x in more if x not in lines.get(key, []))

    wrong = _wrong(packings, world)
    made = {}  # order: [(id of what the runs made of its hold, what the log line says)]
    for key, what in (("claims", "claim made"), ("credits", "credit made"), ("entries", "entry booked")):
        for row in world[key]:
            made.setdefault(row["order"], []).append((row["id"], what))
    for p in packings:
        order = p["order"]
        # not held, though it was warm and the logger of Tilburg said so: also where its readings came late
        if step(p["hall"], p["day"]) == 5 and _right(p)[0] > 30 and order not in holds:
            mark("a-rec", order, order)
            for x in p["readings"]:
                mark("a-rec", x["id"], order)
                line(x["id"], *tags("a-line", order))
        late = [x for x in p["readings"] if x["owner"] is not p]
        if late:
            mark("b-rec", order, order)
            owner = late[0]["owner"]["order"]
            if owner in holds and _right(by_order[owner])[0] <= 30:
                mark("b-rec", owner, order)
                line(("hold made", owner), *tags("b-line", order))
                for ident, what in made.get(owner, ()):
                    mark("b-rec", ident, order)
                    line((what, owner), *tags("b-line", order))
            for x in late:
                mark("b-rec", x["id"], order)
                line(x["id"], *tags("b-line", order))
    for c in world["claims"]:
        if "carrier" not in wrong.get(c["order"], ()):
            continue
        order, p = c["order"], by_order[c["order"]]
        mark("c-rec", c["id"], order)
        mark("c-rec", order, order)
        line(("claim made", order), *tags("c-line", order))
        leg = next(leg for leg in p["legs"] if leg[2] is not None and leg[1] == c["right"])
        for x in p["readings"]:  # that it was warm while the first carrier had it
            if x["temp"] > limit(p["day"]) and leg[2] <= x["measured"] <= leg[3]:
                line(x["id"], *tags("c-line", order))
    for c in world["credits"]:
        if "sent" in wrong.get(c["order"], ()):
            mark("d-rec", c["id"], c["order"])
            mark("d-rec", c["order"], c["order"])
            line(("credit made", c["order"]), *tags("d-line", c["order"]))
    for e in world["entries"]:
        if "released" in wrong.get(e["order"], ()):
            mark("e-rec", e["id"], e["order"])
            mark("e-rec", e["order"], e["order"])
            line(("entry booked", e["order"]), *tags("e-line", e["order"]))
            line(("hold released", e["order"]), *tags("e-line", e["order"]))
    # what is right since a suspect came, and shows that it is not the cause
    for h in world["holds"]:
        order, day = h["order"], h["day"]
        if h["by"] != "judge" or day < LIMIT_DAY or order in wrong:
            continue
        more = clears(order, day, False)
        if more:
            s.mark(order, *more)
            line(("hold made", order), *more)
            for x in by_order[order]["readings"]:
                if x["temp"] > 80:
                    s.mark(x["id"], *more)
                    line(x["id"], *more)
    for c in world["claims"]:
        order = c["order"]
        if c["carrier"] == NEWCOMER and by_order[order]["day"] >= CARRIER_DAY and order not in wrong:
            s.mark(c["id"], "since-carrier")
            line(("claim made", order), "since-carrier")
    # the lines of the runs are written here, each with its tags
    for c in world["claims"]:
        if "line" in c:
            say("cold-claims", c["line"], "run", "claim made claim=%s kind=claim order=%s carrier=%s cents=%d" % (
                c["id"], c["order"], c["carrier"], c["cents"]), *lines.get(("claim made", c["order"]), ()))
    for c in world["credits"]:
        say("cold-credits", c["line"], "run", "credit made credit=%s order=%s cents=%d" % (c["id"], c["order"], c["cents"]),
            *lines.get(("credit made", c["order"]), ()))
    for e in world["entries"]:
        say("cold-writeoffs", e["line"], "book", "entry booked entry=%s kind=writeoff order=%s shop=%s cents=%d" % (
            e["id"], e["order"], e["shop"], e["cents"]), *lines.get(("entry booked", e["order"]), ()))
    # the lines of cold-holds are written already: find them and give them their tags
    for key, written in sorted(s._lines.items()):
        if key[1] != "cold-holds":
            continue
        for n, (ms, level, component, message, was) in enumerate(written):
            if message.startswith("reading taken "):
                found = lines.get(message.partition("reading=")[2].partition(" ")[0])
            else:
                found = lines.get((message.partition(" order=")[0], message.partition(" order=")[2].partition(" ")[0]))
            if found:
                written[n] = (ms, level, component, message, was + tuple(found))
    s.fault("minutes", (CO, COUNT, [_JUDGE]), (s.day(LOGGER_DAY),), ("a-rec", "a-line"))
    s.fault("late", (CO, CLOCK, [_INTAKE]), (s.day(LATE_DAY),), ("b-rec", "b-line"))
    # the day of the first spoiled record: a claim, a credit and an entry are dated the night or morning after the round
    s.fault("carrier", (SW, TAKEN, [_CLAIM]), (s.day(RELAY_DAY + 1),), ("c-rec", "c-line"))
    s.fault("sent", (SW, PICK, [_RUN]), (s.day(SHORT_DAY + 1),), ("d-rec", "d-line"))
    # an entry that is missing: the day of the release, or the run of the next night that should have booked it
    s.fault("released", (LS, CURSOR, [_BOOK]), (s.day(PROBE_DAY + 1), s.day(PROBE_DAY + 2)), ("e-rec", "e-line"))
    s.lead("limit", "the lower limit of 7 degrees, HB-2458", r"limit|7(\.0)? ?deg|seven|2458", ["before-limit", "since-limit"])
    s.lead("carrier", "the new carrier Rijnkoel", r"rijnkoel|new carrier", ["before-carrier", "since-carrier"])
    s.neighbour(SW, "cold: watch the vans")


def reports(s, packings, world):
    named = {p["name"]: p for p in packings if p["name"]}
    credits = {c["order"]: c for c in world["credits"]}
    claims = {c["order"]: c for c in world["claims"] if c["kind"] == "claim"}
    pm_of = {(p["box"], p["day"]): p for p in packings if p["round"] == "pm"}
    euro = lambda cents: "%d.%02d" % (cents // 100, cents % 100)
    o = lambda name: named[name]["order"]
    d = lambda name: s.day(named[name]["day"])
    town = lambda name: named[name]["shop"].capitalize()
    other = pm_of[(named["b1"]["box"], named["b1"]["day"])]
    listed = [
        ("Order %s, delivered %s, the milk was warm. She got nothing back and no word from us." % (o("a1"), d("a1")), "minutes"),
        ("Order %s, %s, asks for her money back, the box was warm when it was opened. Did we know?" % (o("n1"), d("n1")), None),
        ("Order %s, we wrote that his goods were too warm and we would refund him. He says they came ice cold." % other["order"],
         "late"),
        ("Order %s, chicken smelled off, %s. Nothing on our side, no hold, nothing." % (o("b2"), d("b2")), "late"),
        ("Order %s, got nothing back for the box of %s. The desk told her that quality looked at it." % (o("n2"), d("n2")), None),
        ("Carrier %s: you claim order %s from us. It was warm before it was ever in our van." % (
            claims[o("c1")]["carrier"].capitalize(), o("c1")), "carrier"),
        ("Order %s, %s, thawed butter. The customer is still waiting for anything from us." % (o("a2"), d("a2")), "minutes"),
        ("Order %s, the letter says it was thrown away. She says the box was cold and why then?" % o("n7"), None),
        ("Order %s, honest man: he got %s back and says not all of it was even in the box." % (o("d1"), euro(credits[o("d1")]["cents"])),
         "sent"),
        ("Order %s, %s, warm yoghurt. Nobody has told her anything." % (o("b3"), d("b3")), "late"),
        ("Shop in %s: order %s is off our statement, and quality told us on the phone the goods were fine." % (town("e1"), o("e1")),
         "released"),
        ("Carrier %s: order %s of %s is on your list to us. We swapped drivers that round, is it really ours?" % (
            claims[o("n3")]["carrier"].capitalize(), o("n3"), d("n3")), None),
        ("Carrier %s: order %s, your claim. Our driver only got the box at Amersfoort." % (
            claims[o("c2")]["carrier"].capitalize(), o("c2")), "carrier"),
        ("Order %s, held for %s, and no money on her account yet." % (o("n6"), d("n6")), None),
        ("Shop in %s: we booked nothing wrong with order %s, but it is off our account. Quality passed it." % (town("e2"), o("e2")),
         "released"),
        ("Order %s, the box showed 7.5 when she opened it on %s. Why no refund? It says 7 on the leaflet." % (o("n5"), d("n5")), None),
        ("Shop in %s: order %s came off our account. We packed it cold, so why do we pay?" % (town("n4"), o("n4")), None),
        ("Order %s, %s is coming back to him, and the eggs and such he did not get are in it." % (o("d2"), euro(named["d2"]["paid"])),
         "sent"),
        ("Carrier %s: order %s of %s, you claim it from us, we took over halfway and it was warm by then." % (
            claims[o("c3")]["carrier"].capitalize(), o("c3"), d("c3")), "carrier"),
        ("Shop in %s: order %s was checked this morning and passed, and there is still a loss on our account for it." % (
            town("e3"), o("e3")), "released"),
    ]
    # a report has its own fault behind it and no other, and one with nothing behind it has nothing wrong
    wrong = _wrong(packings, world)
    for text, behind in listed:
        for order in re.findall(r"TC\d{8}", text):
            if wrong.get(order, set()) != ({behind} if behind else set()):
                raise ValueError("report on %s: keyed %s, wrong with it %s" % (order, behind, sorted(wrong.get(order, ()))))
    return listed


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2450, "bug", "open", s.at(0, "08:20"), "Complaints about the cold boxes",
             "Customers, shops and carriers. One list, so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(0, "08:25"),
               "Since Monday the limit is 7 degrees instead of 8 (HB-2458). The judge now holds things that are fine, and that is "
               "half of this list."),
              ("Sanne de Wit", s.at(0, "08:35"),
               "My money is on Rijnkoel, the new carrier from Tuesday. New vans, nobody knows how cold they are, and they get "
               "the claims mixed up."),
              ("Sanne de Wit", s.at(0, "08:45"), "Some of these may be nothing at all. The people who called need an answer, so "
               "please say for each what it was.")], links=(2458, 2457))
    s.ticket(2451, "task", "done", s.at(-15, "10:00"), "New loggers for the boxes in Tilburg",
             "The old ones need a new battery every month.",
             [("Mirela Dobre", s.at(-10, "05:50"), "All boxes in Tilburg have one from today. They send every five minutes instead "
               "of every minute, so the battery lasts a year. Nothing changes for the judge.")])
    s.ticket(2452, "task", "done", s.at(-13, "14:20"), "Readings get lost where the vans have no signal",
             "North of Utrecht there are stretches without any.",
             [("Mirela Dobre", s.at(-8, "05:30"), "The vans keep what they cannot send and send it in the evening at the hall, "
               "with the time the logger took it.")])
    s.ticket(2453, "task", "done", s.at(-17, "11:30"), "A short order should still go out",
             "One article short and the whole order stayed in the hall.",
             [("Sander Kuipers", s.at(-11, "06:15"), "From today we send the rest, and what is not there stays off. The pick "
               "station scans what goes in.")])
    s.ticket(2454, "task", "done", s.at(-16, "09:45"), "North of Utrecht in two legs",
             "A truck to Amersfoort, vans from there. The morning rounds only.",
             [("Joris Feenstra", s.at(-9, "05:45"), "Runs from today, some rounds in two legs. Terlinden drives the truck. A carrier only answers for what "
               "happens while the box is his, so we have both on the round."),
              ("Joris Feenstra", s.at(-3, "08:00"), "Rijnkoel takes the Tilburg rounds and some afternoons in Utrecht from today.")])
    s.ticket(2455, "task", "done", s.at(-12, "15:00"), "Quality wants to probe held goods by daylight",
             "In the evening there is one person and no time.",
             [("Sanne de Wit", s.at(-7, "07:30"), "From today. Held boxes go in the cold store overnight and quality probes them "
               "in the morning, around 08:00.")])
    s.ticket(2456, "task", "open", s.at(-6, "13:15"), "The vans get the new loggers too",
             "From %s on every van has the loggers Tilburg has (HB-2451), same setting." % s.day(4),
             [("Mirela Dobre", s.at(-2, "09:00"), "They are ordered and fit the same brackets. Nothing to change on our side as far "
               "as I know.")], links=(2451,))
    s.ticket(2457, "task", "open", s.at(-6, "11:00"), "What warm goods cost us this quarter",
             "On %s I take the holds, the credits, the claims and the entries of the shops out of the stores, as they stand "
             "then. A hold that should not be there or is not there, money on the wrong carrier and a loss on goods that were "
             "fine all end up in the figures." % s.day(5))
    s.ticket(2458, "task", "done", s.at(-10, "10:30"), "The limit goes to 7 degrees",
             "New rule of the food authority for chilled goods, from Monday next week.",
             [("Noor Haddou", s.at(-4, "00:20"), "Set.")])
    s.ticket(2459, "bug", "done", s.on("2026-02-02T09:00"), "A box opened at two doors gets held",
             "Warm for five minutes at half past eight and five minutes at eleven, and the judge calls that two and a half hours.",
             [("Mirela Dobre", s.on("2026-02-03T11:00"), "A logger sends one reading a minute, always. So the readings above the "
               "limit are the minutes, and the judge just counts them now.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("cold-holds", CO, "1.0.0", "cold: take the readings and hold what got too warm", "Mirela Dobre", -61, -60)
    out("cold-boxes", CO, "1.0.0", "cold: where the boxes are", "Mirela Dobre", -60, -59)
    out("cold-credits", SW, "1.0.0", "cold: money back for held goods", "Sander Kuipers", -58, -57)
    out("cold-claims", SW, "1.0.0", "cold: claim held goods from the carrier", "Sander Kuipers", -56, -55)
    out("cold-writeoffs", LS, "1.0.0", "cold: book what the shops lose", "Noor Haddou", -54, -53)
    out("cold-scores", LS, "1.0.0", "cold: a score per hall", "Noor Haddou", -52, -51)
    out("cold-holds", CO, "1.1.0", COUNT, "Mirela Dobre", -41, -40)
    out("cold-vans", SW, "1.0.0", "cold: watch the vans", "Sander Kuipers", -39, -38)
    out("cold-writeoffs", LS, "1.1.0", CURSOR, "Noor Haddou", -34, -33)
    out("cold-credits", SW, "1.1.0", PICK, "Sander Kuipers", -28, -27)
    out("cold-claims", SW, "1.1.0", TAKEN, "Sander Kuipers", -24, -23)
    out("cold-holds", CO, "1.2.0", CLOCK, "Mirela Dobre", -20, -19)
    for env, day in (("staging", -7), ("prod", LIMIT_DAY)):
        s.setting("cold-holds", env, s.at(day, "00:15"), "limit_tenths", 70, "Noor Haddou", "HB-2458")


def build(s):
    packings = _packings(s)
    for p in packings:
        _fill(s, p)
    world, stores = play(s, packings)
    rest(s, packings, stores, world["new"], world["say"])
    truth(s, packings, world)
    lines = reports(s, packings, world)
    tracker(s, lines)
    releases(s)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
    for store in stores.values():
        store.commit()
    late = sorted((x["id"], s.stamp(x["measured"])) for p in packings for x in p["readings"]
                  if x["received"] - x["measured"] > 600000)
    s.sheet("measured", "reading,measured\n" + "".join("%s,%s\n" % row for row in late))

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "carrier": {
        -9: "the delivery was packed and handed over, rightly, before the first wrong record",
        **dict.fromkeys((-4, -2, -1), "written or sent after the first wrong record"),
    },
    "late": {
        -7: "written after the first wrong record",
        -4: "the claim was sent after it was written",
    },
    "released": {
        -7: "the delivery was packed and handed over, rightly, before its hold was released",
        -1: "a hold from after the first wrong record",
    },
    "sent": {
        -11: "the delivery was packed and handed over, rightly, before the first wrong record",
        -1: "a score from after the first wrong record",
    },
}
