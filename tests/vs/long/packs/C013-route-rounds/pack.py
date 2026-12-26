"""Five faults behind one list of complaints about the vans. Since day -9 the vans help each other on the road, and a ring is
kept with the round the box was planned on; which van rang is only in the log lines. Since day -8 the devices send a message
again until it is taken, and each one counts as a try, so orders go back after one. Since day -11 vans go out twice a day and
the breaks are planned round by round. Since day -10 the carriers' offices correct kilometres, and pay keeps to the first
reading. Since day -7 rounds carry orders of several shops and one shop is billed for all. The new rate for a kilometre and
the new order of the stops are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "route_plans", "route-plans", "plans the rounds of the vans and the breaks of the drivers"),
    (CO, "route_visits", "route-visits", "takes what the drivers' devices send, and plans a second try"),
    (SW, "route_pay", "route-pay", "pays the carriers per stop and per kilometre"),
    (SW, "route_waits", "route-waits", "pays the carriers for waiting at the hall"),
    (SW, "route_returns", "route-returns", "charges for an order that goes back to the hall"),
    (LS, "route_costs", "route-costs", "books what the rounds cost on the accounts of the shops"),
    (LS, "route_green", "route-green", "counts the kilometres for the figures of the year"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_BREAKS = "checkout_api/route_plans/breaks.py"
_ORDER = "checkout_api/route_plans/order.py"
_TAKE, _AGAIN = "checkout_api/route_visits/take.py", "checkout_api/route_visits/again.py"
_PAY, _WAITS = "settlement_worker/route_pay/run.py", "settlement_worker/route_waits/pay.py"
_BOOK = "ledger_service/route_costs/book.py"

ROUNDS_EACH = "rounds: the break of a round goes by that round alone"
TWICE_OUT = "visits: rounds of a van overlap, take the label"
FIRST_KM = "pay: the yard sends a second reading, the first one is the round"
GATE = "waits: the gate can report twice as well"
TWO_TRIES = "visits: two rings with no answer send an order back"
PAID = "books: take the carrier figure, no set sum per stop"
ORDERED = "plans: the stops in the order that drives least"

_ONE_PRICE = '''    def test_a_shop_pays_for_its_stops(self):
        self.came_in("PL-1", "RD-1", 2000)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("delft", "PL-1", 480)])
'''

COMMITS = [
    (CO, "2026-01-08T10:15", "Mirela Dobre", "rounds: plan the stops and the breaks of the drivers",
     _files(CO, "route_plans", "breaks", "order", "__main__") + ["config/route_plans.json"]),
    (CO, "2026-01-12T15:40", "Mirela Dobre", "visits: take what the devices send, and go again where nobody opened",
     _files(CO, "route_visits", "take", "again", "__main__") + ["config/route_visits.json"]),
    (SW, "2026-01-15T11:05", "Sander Kuipers", "carriers: pay per stop and per kilometre",
     _files(SW, "route_pay", "run", "send", "__main__") + ["config/route_pay.json"]),
    (SW, "2026-01-19T09:30", "Sander Kuipers", "carriers: pay for waiting at the hall",
     _files(SW, "route_waits", "pay", "__main__") + ["config/route_waits.json"]),
    (SW, "2026-01-21T14:20", "Sander Kuipers", "deliveries: a fee for what goes back to the hall",
     _files(SW, "route_returns", "charge", "__main__") + ["config/route_returns.json"]),
    (LS, "2026-01-22T16:00", "Noor Haddou", "costs: the shops pay for their deliveries",
     _files(LS, "route_costs", "book", "statement", "__main__") + ["config/route_costs.json"]),
    (LS, "2026-01-27T10:45", "Noor Haddou", "figures: the kilometres the vans drive", _files(LS, "route_green", "count", "__main__")),
    (CO, "2026-02-09T11:30", "Mirela Dobre", ROUNDS_EACH, [
        (_BREAKS, '''    drivers = [row["driver"] for row in conn.execute("SELECT DISTINCT driver FROM rounds WHERE day = ? ORDER BY driver",
                                                     (day,))]
    with conn:
        for driver in drivers:
            left = limit
            for row in conn.execute("SELECT id FROM rounds WHERE driver = ? AND day = ? ORDER BY leaves, id",
                                    (driver, day)).fetchall():
                if conn.execute("SELECT 1 FROM breaks WHERE round = ?", (row["id"],)).fetchone():
                    break
                after = place_of(conn, row["id"], left)
                if after is None:
                    left -= conn.execute("SELECT COALESCE(SUM(leg_minutes), 0) FROM stops WHERE round = ?",
                                         (row["id"],)).fetchone()[0]
                    continue
                conn.execute("INSERT INTO breaks VALUES (?, ?, ?)", (row["id"], after, minutes))
                log.info("break planned round=%s driver=%s after=%d minutes=%d", row["id"], driver, after, minutes)
                made.append(row["id"])
                break
''', '''    rows = conn.execute("SELECT id, driver FROM rounds WHERE day = ? ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            driver = row["driver"]
            if conn.execute("SELECT 1 FROM breaks WHERE round = ?", (row["id"],)).fetchone():
                continue
            after = place_of(conn, row["id"], limit)
            if after is not None:
                conn.execute("INSERT INTO breaks VALUES (?, ?, ?)", (row["id"], after, minutes))
                log.info("break planned round=%s driver=%s after=%d minutes=%d", row["id"], driver, after, minutes)
                made.append(row["id"])
'''),
        (_BREAKS, 'log.info("breaks done day=%s drivers=%d breaks=%d", day, len(drivers), len(made))',
         'log.info("breaks done day=%s rounds=%d breaks=%d", day, len(rows), len(made))'),
        ("tests/test_route_plans.py", "    def test_twice_is_once(self):",
         '''    def test_the_second_round_of_a_driver_is_planned_too(self):
        self.round("RD-1", "DR-01", [100, 60])
        self.round("RD-2", "DR-01", [200, 100], "15:30")
        self.assertEqual(breaks.run(self.conn, DAY), ["RD-2"])

    def test_twice_is_once(self):'''),
    ]),
    (CO, "2026-02-11T15:10", "Mirela Dobre", TWICE_OUT, [
        (_TAKE, '''    """The round a message was sent from."""
    row = conn.execute("SELECT id FROM rounds WHERE van = ? AND day = ?", (message["van"], message["at"][:10])).fetchone()
    return row["id"] if row else stop["round"]
''', '''    """The round a message is about. A van goes out more than once a day, so the van does not say which round: the label
    on the box does."""
    return stop["round"]
'''),
        ("docs/route_visits.md", "- `visits` keeps each message with the stop and the round it was done on,",
         "- A van can go out more than once a day. The label says which round a box is on.\n"
         "- `visits` keeps each message with the stop and the round it was done on,"),
        ("tests/test_route_visits.py", "    def test_where_nobody_opened_a_van_goes_again(self):",
         '''    def test_a_van_that_goes_out_twice(self):
        self.conn.execute("INSERT INTO rounds VALUES ('RD-2', ?, 'VN-01', '15:30')", (DAY,))
        self.conn.execute("INSERT INTO stops VALUES ('SP-2', 'RD-2', 'TV000002', 'open')")
        self.assertEqual(self.ring(stop="SP-2"), "RD-2")

    def test_where_nobody_opened_a_van_goes_again(self):'''),
    ]),
    (SW, "2026-02-13T09:50", "Sander Kuipers", FIRST_KM, [
        (_PAY, 'row = conn.execute("SELECT km FROM readings WHERE round = ? "\n                       "ORDER BY at DESC, id DESC LIMIT 1", (round_id,)).fetchone()',
         'row = conn.execute("SELECT km FROM readings WHERE round = ? "\n                       "ORDER BY at, id LIMIT 1", (round_id,)).fetchone()'),
        ("docs/route_pay.md", "The last reading is the round.",
         "When the van is moved at\n  the yard it sends once more, a little higher. The first reading is the round."),
        ("tests/test_route_pay.py", "    def test_no_reading_no_line(self):",
         '''    def test_the_reading_of_the_yard_does_not_count(self):
        self.round()
        self.conn.execute("INSERT INTO readings VALUES ('KM-9', 'RD-1', 33, 'van', '2026-01-21T19:00:00Z')")
        run.run(self.conn, "2026-01-22", RATES)
        self.assertEqual(self.cents(), [500])

    def test_no_reading_no_line(self):'''),
    ]),
    (SW, "2026-02-16T13:25", "Sander Kuipers", GATE, [
        (_WAITS, 'row = conn.execute("SELECT minutes FROM waits WHERE round = ?", (round_id,)).fetchone()',
         'row = conn.execute("SELECT minutes FROM waits WHERE round = ? "\n                       "ORDER BY at, id LIMIT 1", (round_id,)).fetchone()'),
        ("docs/route_waits.md", "with `source` `van`.\n", "with `source` `van`. When it reports again, the first report counts.\n"),
    ]),
    (CO, "2026-02-18T16:35", "Mirela Dobre", TWO_TRIES, [
        (_AGAIN, '    """A follow-up for each stop of the day where nobody opened. Returns their stops."""\n',
         '    """A follow-up for each stop of the day where nobody opened: another try, or back to the hall after the second\n'
         '    ring without an answer. Returns their stops."""\n'),
        (_AGAIN, '''            conn.execute("INSERT INTO follow_ups VALUES (?, ?, 'again', ?, ?)",
                         (row["stop"], row["order_no"], next_day(day), day))
            log.info("follow-up stop=%s order=%s kind=again day=%s", row["stop"], row["order_no"], next_day(day))''',
         '''            rings = conn.execute("SELECT COUNT(*) FROM visits v JOIN stops s ON s.id = v.stop WHERE s.order_no = ? AND "
                                 "v.result = 'nobody'", (row["order_no"],)).fetchone()[0]
            kind, when = ("back", day) if rings >= 2 else ("again", next_day(day))
            conn.execute("INSERT INTO follow_ups VALUES (?, ?, ?, ?, ?)", (row["stop"], row["order_no"], kind, when, day))
            log.info("follow-up stop=%s order=%s kind=%s day=%s", row["stop"], row["order_no"], kind, when)'''),
        ("docs/route_visits.md", "goes out again. The planner", "goes out again, or `back` when the order goes back to the hall because\n"
         "  nobody opened twice. The planner"),
        ("tests/test_route_visits.py", "\n\nif __name__",
         '''
    def test_the_second_time_it_goes_back(self):
        self.conn.execute("INSERT INTO stops VALUES ('SP-2', 'RD-1', 'TV000001', 'open')")
        self.ring(result="nobody")
        self.ring("VM-2", "nobody", "SP-2")
        again.run(self.conn, DAY)
        self.assertEqual({r[0] for r in self.conn.execute("SELECT kind FROM follow_ups")}, {"back"})


if __name__'''),
    ]),
    (LS, "2026-02-19T14:05", "Noor Haddou", PAID, [
        (_BOOK, '''def run(conn, day, price_cents=160):
    """Books each line that came in and has no entry yet: every shop of the round pays for its stops. Returns the ids."""''',
         '''def run(conn, day):
    """Books what was paid for each line that came in and has no entry yet, on the shop of its round. Returns the ids."""'''),
        (_BOOK, '''            for load in conn.execute("SELECT * FROM loads WHERE round = ? ORDER BY shop", (row["round"],)).fetchall():
                cents = load["stops"] * price_cents
                ident = add(conn, load["shop"], "round", row["ref"], row["round"], cents, day)
                log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], load["shop"], cents)
                made.append(ident)''',
         '''            shop = conn.execute("SELECT shop FROM loads WHERE round = ?",\n                                (row["round"],)).fetchone()["shop"]
            ident = add(conn, shop, "round", row["ref"], row["round"], row["cents"], day)
            log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], shop, row["cents"])
            made.append(ident)'''),
        ("tests/test_route_costs.py", _ONE_PRICE, '''    def test_a_shop_pays_what_the_carrier_is_paid(self):
        self.came_in("PL-1", "RD-1", 2000)
        book.run(self.conn, "2026-01-21")
        self.assertEqual(self.booked(), [("delft", "PL-1", 2000)])
'''),
    ]),
    (CO, "2026-02-20T10:20", "Mirela Dobre", ORDERED, [
        (_ORDER, '''    """stops: [(door, leg_minutes)]. Returns them in the order of the doors, which follows the streets."""
    return sorted(stops)''', '''    """stops: [(door, leg_minutes)]. Returns them with the nearest first, and doors of one street together."""
    return sorted(stops, key=lambda stop: (stop[1], stop[0]))'''),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "complain", "twice", "short")
GIVEAWAY = (r"driver = row\[.driver.\]", r"return stop\[.round.\]", r"ORDER BY at, id LIMIT 1", r"rings >= 2",
            r"\)\.fetchone\(\)\[.shop.\]", r"take the label", r"by that round alone",
            r"the first one is the round", r"two rings with no answer", r"no set sum per stop")
SOURCES = {
    "cause": [("HB-2530", r"(?m)^\s*20\. "), ("HB-2531", r"nothing to enter"), ("logs:route-visits", r"visit taken msg=.* van="),
              ("HB-2532", r"message of its own"), ("logs:route-visits", r"rang="), ("HB-2533", r"can do both"),
              ("checkout-api/docs/route_plans.md", r"may not drive more than"), ("HB-2534", r"also when"),
              ("records:settlement-worker/route_pay", r"'office'"), ("HB-2535", r"its own stops")],
    "repair": [("HB-2537", r"as they stand"), ("checkout-api/docs/route_visits.md", r"## Putting a visit or a follow-up right"),
               ("checkout-api/docs/route_visits.md", r"no log lines"), ("checkout-api/docs/route_plans.md", r"rest_owed"),
               ("settlement-worker/docs/route_pay.md", r"## Putting a line right"),
               ("settlement-worker/docs/route_pay.md", r"they have to be put right as well"),
               ("settlement-worker/docs/route_returns.md", r"## Putting a charge right"),
               ("ledger-service/docs/route_costs.md", r"## Putting an entry right")],
    "sibling": [("ledger-service/docs/route_green.md", r"meant so")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2530", r"rate"),
               ("HB-2530", r"planner")],
}
REPAIRS = {"route_plans": ("breaks", "rest_owed"), "route_visits": ("visits", "follow_ups"), "route_pay": ("visits", "lines"),
           "route_returns": ("charges", "repayments"), "route_costs": ("entries", "incoming")}
NIGHTLY = [(CO, "18:00", "python3 -m checkout_api.route_plans --store {route_plans} breaks --day {tomorrow}"),
           (CO, "22:00", "python3 -m checkout_api.route_visits --store {route_visits} again --day {today}"),
           (LS, "23:50", "python3 -m ledger_service.route_green --store {route_green} count --day {today}"),
           (SW, "02:30", "python3 -m settlement_worker.route_pay --store {route_pay} run --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.route_waits --store {route_waits} pay --day {tomorrow}"),
           (SW, "02:50", "python3 -m settlement_worker.route_returns --store {route_returns} charge --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.route_costs --store {route_costs} book --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer and the debit, and the statements of a Monday
def _ask(where, sql):
    return "sqlite3 -list ../records/%s.db \"%s\"" % (where, sql)


_PLANS, _VISITS = "checkout-api/route_plans", "checkout-api/route_visits"
_LINES, _BOOKS = "settlement-worker/route_pay", "ledger-service/route_costs"
TRAIL = [
    ("../bin/tkt show HB-2530", r"(?s)linked: (?P<rate>HB-\d+), (?P<figures>HB-\d+).*^1\. [^\n]*?round (?P<r1>RD-\d+).*^2\. Order (?P<o2>TV\d+)"
     r".*^3\. [^\n]*?round (?P<r3>RD-\d+).*^4\. Driver (?P<dr>DR-\d+)[^\n]*? on (?P<d4>[\d-]+),.*^5\. [^\n]*?round (?P<r5>RD-\d+)"),
    ("../bin/tkt show {rate}", r"42 cents"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt search few boxes", r"(?P<help>HB-\d+)"),
    ("../bin/tkt show {help}", r"nothing to enter"),
    ("cat ../checkout-api/docs/route_visits.md", r"The van is not kept"),
    (_ask(_VISITS, "SELECT van, day FROM rounds WHERE id = '{r1}'"), r"^(?P<van>VN-\d+)\|(?P<d1>[\d-]+)"),
    ("../bin/logs route-visits --since {d1} --grep 'van={van} stop=' --limit 40", r"msg=(?P<m1>VM-\d+) .* rang="),
    (_ask(_VISITS, "SELECT v.round, r.van FROM visits v JOIN rounds r ON r.id = v.round WHERE v.msg = '{m1}'"), r"^(?P<kept>RD-\d+)\|VN-"),
    (_ask(_VISITS, "SELECT van, leaves FROM rounds WHERE id = '{kept}'"), r"^VN-\d+\|"),
    ("../bin/tkt search new app devices", r"(?P<app>HB-\d+)"),
    ("../bin/tkt show {app}", r"message of its own"),
    (_ask(_VISITS, "SELECT stop, kind, made_on FROM follow_ups WHERE order_no = '{o2}'"), r"^(?P<st>SP-\d+)\|back\|"),
    (_ask(_VISITS, "SELECT msg, at FROM visits WHERE stop = '{st}' ORDER BY msg"), r"(?s)^(?P<m2>VM-\d+)\|.*\nVM-"),
    ("../bin/logs route-visits --grep {m2}", r"rang="),
    ("cat ../checkout-api/checkout_api/route_visits/again.py", r"rings >= 2"),
    ("git -C ../checkout-api log --format=%s -- checkout_api/route_visits/again.py", r"two rings"),
    (_ask(_PLANS, "SELECT group_concat(id) FROM (SELECT id FROM rounds WHERE driver = '{dr}' AND day = '{d4}' ORDER BY leaves)"),
     r"^(?P<am>RD-\d+),(?P<pm>RD-\d+)"),
    (_ask(_PLANS, "SELECT COUNT(*) FROM breaks WHERE round IN ('{am}', '{pm}')"), r"^0"),
    ("cat ../checkout-api/docs/route_plans.md", r"may not drive more than"),
    ("cat ../checkout-api/checkout_api/route_plans/breaks.py", r"SELECT id, driver FROM rounds"),
    ("../bin/deploys show route-plans prod", r"waves += 2"),
    ("../bin/tkt search detours", r"(?P<km>HB-\d+)"),
    ("../bin/tkt show {km}", r"also when"),
    (_ask(_LINES, "SELECT id, km, source FROM readings WHERE round = '{r3}' ORDER BY at"), r"\|office"),
    (_ask(_LINES, "SELECT id, km, cents, state FROM lines WHERE round = '{r3}'"), r"^PL-"),
    ("cat docs/route_pay.md", r"## Putting a line right"),
    ("cat settlement_worker/route_pay/run.py", r"ORDER BY at, id LIMIT 1"),
    ("../bin/deploys show route-pay prod", r"km_cents_new += 42"),
    ("../bin/tkt search shops share", r"(?P<share>HB-\d+)"),
    ("../bin/tkt show {share}", r"its own stops"),
    (_ask(_BOOKS, "SELECT shop, stops FROM loads WHERE round = '{r5}'"), r"(?s)\|\d+\n\w+\|"),
    (_ask(_BOOKS, "SELECT ref, shop, cents FROM entries WHERE round = '{r5}'"), r"^(?P<ref>PL-\d+)\|"),
    ("../bin/logs route-costs --grep 'ref={ref} '", r"entry booked"),
    ("cat ../ledger-service/ledger_service/route_costs/book.py", r"fetchone\(\)\[.shop.\]"),
    ("cat ../ledger-service/docs/route_costs.md", r"## Putting an entry right"),
    ("cat docs/route_returns.md", r"## Putting a charge right"),
    ("cat ../ledger-service/docs/route_green.md", r"meant so"),
]

SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
CARRIERS = ("maasvracht", "heuvelkoerier", "polderlijn", "ijsselvaart")
VANS = ["VN-%02d" % n for n in range(1, 13)]
CARRIER = {van: CARRIERS[n % 4] for n, van in enumerate(VANS)}
FIRST_DAY, LAST_DAY = -20, 3
WAVE_DAY, KM_DAY, HELP_DAY, APP_DAY, SHARE_DAY, ORDER_DAY, RATE_DAY = -11, -10, -9, -8, -7, -6, -4
LEAVES = ("09:30", "15:30")
STOP_CENTS, OLD_KM, NEW_KM, FEE, LIMIT, FREE, MINUTE = 145, 38, 42, 450, 270, 15, 40
MINUTES = 60000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def km_rate(day):
    return NEW_KM if day >= RATE_DAY else OLD_KM


def next_day(day):
    return day + 1 + (weekday(day + 1) == 6)


def plan_day(s, day, numbers, retries):
    """The rounds of a day, as the desk had them. retries: [(order, shop)] that go again that day."""
    r = s.stream("plans", day)
    rounds, stops = [], []
    for wave in (0, 1):
        if wave and day < WAVE_DAY:
            continue
        for n, van in enumerate(VANS[:12 if not wave else 9]):
            driver = "DR-%02d" % (n + 1)
            if wave and r.chance(0.3):  # somebody else takes the second round: a driver for the afternoons, or one who is free
                driver = r.pick(("DR-13", "DR-14", "DR-15", "DR-16", "DR-%02d" % (10 + n % 3)))
                if any(x["driver"] == driver and x["wave"] == 1 for x in rounds):
                    driver = "DR-%02d" % (n + 1)
            numbers["round"] += 1
            if day >= SHARE_DAY and r.chance(0.7):
                shops = [r.pick(SHOPS)]
                for _ in range(r.pick((1, 1, 2))):
                    shops.append(r.pick([x for x in SHOPS if x not in shops]))
            else:
                shops = [SHOPS[(n + day + 3 * wave) % 6]]
            rounds.append({"id": "RD-%d" % numbers["round"], "day": day, "van": van, "driver": driver, "wave": wave,
                           "shops": shops, "stops": []})
    loads = []
    for one in rounds:
        rural = not one["wave"] and r.chance(0.12)
        many = r.between(11, 13) if rural else r.between(9, 12) if not one["wave"] else r.between(6, 9)
        mine = [("TV%06d" % r.between(100000, 999999), one["shops"][k % len(one["shops"])]) for k in range(many)]
        loads.append((one, mine, rural))
    for order, shop in retries:
        fit = [x for x in loads if not x[0]["wave"] and shop in x[0]["shops"]] or [x for x in loads if not x[0]["wave"]]
        one, mine, _ = r.pick(fit)
        mine.insert(r.between(0, len(mine)), (order, shop))
    for one, mine, rural in loads:
        for seq, (order, shop) in enumerate(mine, 1):
            numbers["stop"] += 1
            leg = r.between(22, 27) if rural else r.between(11, 19) if not one["wave"] else r.between(10, 17)
            one["stops"].append({"id": "SP-%d" % numbers["stop"], "round": one, "seq": seq, "order": order, "shop": shop,
                                 "leg": leg, "state": "open"})
        stops += one["stops"]
    return rounds, stops


def planned_breaks(rounds):
    """What the released planner put on the rounds of a day: each round on its own."""
    found = {}
    for one in rounds:
        driven = last = 0
        for stop in one["stops"]:
            if driven + stop["leg"] > LIMIT:
                found[one["id"]] = last
                break
            driven, last = driven + stop["leg"], stop["seq"]
    return found


def days(s):
    """The days as they went: the plans, the rings, and what the released code made of them at night."""
    numbers = {"round": s.stream("ids").between(52000, 56000), "stop": s.stream("ids", 2).between(61000, 66000),
               "msg": s.stream("ids", 3).between(810000, 840000)}
    world = {"rounds": [], "stops": [], "visits": [], "follows": []}
    due = {}
    for day in range(FIRST_DAY, LAST_DAY + 1):
        if weekday(day) == 6:
            continue
        rounds, stops = plan_day(s, day, numbers, due.pop(day, []))
        world["rounds"] += rounds
        world["stops"] += stops
        breaks = planned_breaks(rounds) if day <= 0 else {}
        for one in rounds:
            one["break"] = breaks.get(one["id"])
        if day >= 0:
            continue
        r, rung = s.stream("rings", day), []
        for one in rounds:
            clock = s.at(day, LEAVES[one["wave"]])
            for stop in one["stops"]:
                clock += (stop["leg"] + r.between(1, 4)) * MINUTES if stop["seq"] > 1 else r.between(3, 20) * MINUTES
                retry = any(x["order"] == stop["order"] for x in world["follows"])
                result = "nobody" if r.chance(0.3 if retry else 0.09) else "delivered"
                rung.append({"stop": stop, "van": one["van"], "planned": one, "round": one, "result": result,
                             "at": clock + r.between(0, 50) * 1000, "copy": False})
        if day >= HELP_DAY:  # a van that is near takes a box of one that is behind
            by_time = sorted((x for x in rung if x["stop"]["seq"] > 4), key=lambda x: x["stop"]["id"])
            for _ in range(r.between(6, 9)):
                ring = r.pick([x for x in by_time if x["round"] is x["planned"]])
                other = r.pick([x for x in rounds if x["wave"] == ring["planned"]["wave"] and x["van"] != ring["planned"]["van"]
                                and (CARRIER[x["van"]] != CARRIER[ring["planned"]["van"]] or r.chance(0.25))])
                ring["van"], ring["round"] = other["van"], other
        copies = []
        for ring in rung:
            ring["received"] = ring["at"] + r.between(2, 40) * 1000
            if day >= APP_DAY and r.chance(0.5 if ring["result"] == "nobody" else 0.02):
                copies.append(dict(ring, copy=True, received=ring["at"] + r.between(2, 25) * MINUTES))
        said = sorted(rung + copies, key=lambda x: (x["received"], x["stop"]["id"]))
        for ring in said:
            numbers["msg"] += 1
            ring["msg"] = "VM-%d" % numbers["msg"]
            ring["stop"]["state"] = ring["result"]
        world["visits"] += said
        night = []
        for stop in sorted({x["stop"]["id"]: x["stop"] for x in said if x["result"] == "nobody"}.values(), key=lambda x: x["id"]):
            rings = sum(x["result"] == "nobody" and x["stop"]["order"] == stop["order"] for x in world["visits"])
            tried = len({x["stop"]["id"] for x in world["visits"]
                         if x["result"] == "nobody" and x["stop"]["order"] == stop["order"]})
            kind = "back" if rings >= 2 else "again"
            follow = {"stop": stop, "order": stop["order"], "kind": kind, "day": day if kind == "back" else next_day(day),
                      "made": day, "false": kind == "back" and tried < 2}
            night.append(follow)
            if kind == "again":
                due.setdefault(follow["day"], []).append((stop["order"], stop["shop"]))
        world["follows"] += night
    return world


def plans(s, world):
    """The stores of the plans and the visits, and their log lines."""
    store, vis = s.store(CO, "route_plans"), s.store(CO, "route_visits")
    r = s.stream("plan times")
    for one in world["rounds"]:
        day, stops = one["day"], one["stops"]
        store.execute("INSERT INTO rounds VALUES (?, ?, ?, ?, ?)", (one["id"], s.day(day), one["van"], one["driver"],
                                                                 LEAVES[one["wave"]]))
        vis.execute("INSERT INTO rounds VALUES (?, ?, ?, ?)", (one["id"], s.day(day), one["van"], LEAVES[one["wave"]]))
        one["minutes"] = sum(x["leg"] for x in stops)
        ms = s.at(day - 1, "17:00") + r.between(0, 1800000)
        s.log("route-plans", "rpl-1", ms, "INFO", "plan", "round planned round=%s day=%s van=%s driver=%s leaves=%s stops=%d "
              "drive_minutes=%d" % (one["id"], s.day(day), one["van"], one["driver"], LEAVES[one["wave"]], len(stops),
                                    one["minutes"]), *one.get("tags", []))
        for stop in stops:
            store.execute("INSERT INTO stops VALUES (?, ?, ?, ?, ?, ?)", (
                stop["id"], one["id"], stop["seq"], stop["order"], stop["shop"], stop["leg"]))
            vis.execute("INSERT INTO stops VALUES (?, ?, ?, ?)", (stop["id"], one["id"], stop["order"], stop["state"]))
            s.log("route-plans", "rpl-1", ms + stop["seq"] * 7, "INFO", "plan",
                  "stop planned stop=%s round=%s seq=%d order=%s shop=%s" % (stop["id"], one["id"], stop["seq"], stop["order"],
                                                                        stop["shop"]))
        if one["break"] is not None:
            store.execute("INSERT INTO breaks VALUES (?, ?, 30)", (one["id"], one["break"]))
            s.log("route-plans", "rpl-1", s.at(day - 1, "18:00") + r.between(300, 9000), "INFO", "breaks",
                  "break planned round=%s driver=%s after=%d minutes=30" % (one["id"], one["driver"], one["break"]))
    for day in sorted({x["day"] for x in world["rounds"] if x["day"] <= 0}):
        mine = [x for x in world["rounds"] if x["day"] == day]
        s.log("route-plans", "rpl-1", s.at(day - 1, "18:00") + 12000, "INFO", "breaks", "breaks done day=%s rounds=%d breaks=%d"
              % (s.day(day), len(mine), sum(x["break"] is not None for x in mine)),
              *sorted(world.get("short_days", {}).get(day, ())))
    for ring in world["visits"]:
        stop, ms = ring["stop"], ring["received"]
        vis.execute("INSERT INTO visits VALUES (?, ?, ?, ?, ?)", (ring["msg"], stop["id"], ring["planned"]["id"], ring["result"],
                                                               s.stamp(ring["at"])))
        s.log("route-visits", "rvi-%d" % (1 + int(ring["msg"][3:]) % 2), ms, "INFO", "take",
              "visit taken msg=%s van=%s stop=%s result=%s rang=%s" % (ring["msg"], ring["van"], stop["id"], ring["result"],
                                                                 s.stamp(ring["at"])), *ring.get("tags", []))
    for follow in world["follows"]:
        vis.execute("INSERT INTO follow_ups VALUES (?, ?, ?, ?, ?)", (
            follow["stop"]["id"], follow["order"], follow["kind"], s.day(follow["day"]), s.day(follow["made"])))
        s.log("route-visits", "rvi-1", s.at(follow["made"], "22:00") + r.between(300, 60000), "INFO", "again",
              "follow-up stop=%s order=%s kind=%s day=%s" % (follow["stop"]["id"], follow["order"], follow["kind"],
                                                             s.day(follow["day"])), *follow.get("tags", []))


def money(s, world):
    """The readings, what the released run paid at night, and the transfers. Also the waiting times."""
    store, waits, green = s.store(SW, "route_pay"), s.store(SW, "route_waits"), s.store(LS, "route_green")
    store.executemany("INSERT INTO vans VALUES (?, ?)", sorted(CARRIER.items()))
    waits.executemany("INSERT INTO vans VALUES (?, ?)", sorted(CARRIER.items()))
    r = s.stream("readings")
    number, line = s.stream("reading ids").between(30000, 34000), s.stream("line ids").between(40000, 44000)
    wait_id, wait_line = s.stream("wait ids").between(20000, 24000), s.stream("wait line ids").between(10000, 14000)
    for one in world["rounds"]:
        day = one["day"]
        store.execute("INSERT INTO rounds VALUES (?, ?, ?)", (one["id"], s.day(day), one["van"]))
        waits.execute("INSERT INTO rounds VALUES (?, ?, ?)", (one["id"], s.day(day), one["van"]))
        one.update(readings=[], lines=[], hand=0, wait=None, wait_cents=0)
        if day >= 0:
            continue
        end = s.at(day, ("14:40", "19:40")[one["wave"]]) + r.between(0, 900000)
        rang = [x["at"] for x in world["visits"] if x["round"] is one]
        end = max(end, max(rang, default=0) + 6 * MINUTES)
        km = r.between(28, 96)
        one["readings"] = [(km, "van", end)]
        if r.chance(0.18):
            one["readings"].append((km + r.between(1, 4), "van", end + r.between(8, 50) * MINUTES))
        office = 0.24 if day >= KM_DAY - 1 else 0
        if r.chance(office):
            when = s.at(max(next_day(day), KM_DAY), "10:00") + r.between(0, 6 * 3600) * 1000
            fixed = km + r.pick((-9, -6, -4, 5, 7, 11, 14))
            if when <= s.end:
                one["readings"].append((fixed, "office", when))
                later = when + r.between(1, 26) * 3600000
                if r.chance(0.45) and later <= s.end:
                    one["readings"].append((fixed + r.pick((-3, 2, 4)), "office", later))
        fixes = [x[0] for x in one["readings"] if x[1] == "office"]
        one["km"], one["true_km"] = km, fixes[-1] if fixes else km
        first = r.between(0, 14) if r.chance(0.8) else r.between(17, 44)
        one["wait"] = first
        gate = s.at(day, LEAVES[one["wave"]]) - r.between(0, 60000)
        reports = [(first, gate)] + ([(first + r.between(2, 9), gate + r.between(5, 40) * MINUTES)] if r.chance(0.08) else [])
        for minutes, ms in reports:
            wait_id += 1
            waits.execute("INSERT INTO waits VALUES (?, ?, ?, 'van', ?)", ("WT-%d" % wait_id, one["id"], minutes, s.stamp(ms)))
            s.log("route-waits", "rwa-1", ms + 300, "INFO", "gate", "wait taken round=%s minutes=%d source=van" % (one["id"],
                                                                                                         minutes))
    for one, km, source, ms in sorted(((x, k, src, ms) for x in world["rounds"] for k, src, ms in x["readings"]),
                                      key=lambda x: (x[3], x[0]["id"])):
        number += 1
        ident = "KM-%d" % number
        store.execute("INSERT INTO readings VALUES (?, ?, ?, ?, ?)", (ident, one["id"], km, source, s.stamp(ms)))
        green.execute("INSERT INTO readings VALUES (?, ?, ?, ?, ?)", (ident, one["id"], km, source, s.stamp(ms)))
        tags = ["office-reading", "old-km"] + clears(one["day"], "km") if source == "office" and km != one["km"] else []
        s.mark(ident, *tags)
        s.log("route-pay", "rpa-1", ms + 200, "INFO", "feed", "reading taken reading=%s round=%s km=%d source=%s" % (
            ident, one["id"], km, source), *tags)
        s.log("route-green", "rgr-1", ms + 900, "INFO", "feed", "reading taken over round=%s km=%d source=%s" % (one["id"], km,
                                                                                                        source), *tags)
    for ring in world["visits"]:
        store.execute("INSERT INTO visits VALUES (?, ?, ?, ?, ?)", (ring["msg"], ring["stop"]["id"], ring["planned"]["id"],
                                                                 ring["result"], s.stamp(ring["at"])))
        s.log("route-pay", "rpa-1", ring["received"] + 40000, "INFO", "feed", "visit taken over msg=%s stop=%s round=%s "
              "result=%s" % (ring["msg"], ring["stop"]["id"], ring["planned"]["id"], ring["result"]), *ring.get("tags", []))
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:30") + r.between(300, 2000)
        for one in sorted((x for x in world["rounds"] if x["day"] < day and x["readings"] and not x["lines"]),
                          key=lambda x: (x["day"], x["id"])):
            line += 1
            stops = len({x["stop"]["id"] for x in world["visits"] if x["planned"] is one})
            true = len({x["stop"]["id"] for x in world["visits"] if x["round"] is one})
            cents = stops * STOP_CENTS + one["km"] * km_rate(one["day"])
            sent = next((d for d in range(day, 1) if weekday(d) == 1 and s.at(d, "06:00") <= s.end), None)
            one.update(stop_count=stops, true_stops=true)
            one["lines"].append({"id": "PL-%d" % line, "cents": cents, "made": day, "sent": sent, "stops": stops, "round": one})
            ms += r.between(3, 40)
        for one in sorted((x for x in world["rounds"] if x["day"] == day - 1 and x["wait"] is not None and x["wait"] > FREE),
                          key=lambda x: x["id"]):
            wait_line += 1
            one["wait_cents"] = (one["wait"] - FREE) * MINUTE
            waits.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?)", ("WL-%d" % wait_line, one["id"], CARRIER[one["van"]],
                                                                       one["wait"], one["wait_cents"], s.day(day)))
            s.log("route-waits", "rwa-1", s.at(day, "02:40") + r.between(300, 9000), "INFO", "pay",
                  "wait line=WL-%d round=%s carrier=%s minutes=%d" % (wait_line, one["id"], CARRIER[one["van"]], one["wait"]))
    ran = s.stream("counted")
    for one in world["rounds"]:
        if one["readings"]:
            green.execute("INSERT INTO driven VALUES (?, ?, ?)", (one["id"], s.day(one["day"]), one["km"]))
    for day in range(FIRST_DAY, 0):
        s.log("route-green", "rgr-1", s.at(day, "23:50") + ran.between(300, 9000), "INFO", "count", "counted day=%s rounds=%d" % (
            s.day(day), sum(x["day"] == day for x in world["rounds"])))


def pay_lines(s, world):
    """Writes the lines, with what is behind each, and the money support paid by hand."""
    store = s.store(SW, "route_pay")
    found = sorted((l for x in world["rounds"] for l in x["lines"]), key=lambda l: l["id"])
    r = s.stream("line times")
    for l in found:
        one = l["round"]
        rate = km_rate(one["day"])
        wrong_van = one["stop_count"] != one["true_stops"]
        wrong_km = one["km"] != one["true_km"]
        tags = []
        if wrong_km:
            tags += ["old-km"] + clears(one["day"], "km")
        if wrong_van:
            tags += ["other-van"] + clears(one["day"], "van")
        if not (wrong_km or wrong_van) and one["day"] >= RATE_DAY:
            tags += ["rate-right"]
        tags = sorted(set(tags), key=tags.index)
        l["tags"] = tags
        s.mark(l["id"], *tags)
        state = "open" if l["sent"] is None else "sent"
        store.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
            l["id"], one["id"], CARRIER[one["van"]], s.day(one["day"]), l["stops"], one["km"], l["cents"], state,
            s.day(l["made"]), None if l["sent"] is None else s.day(l["sent"])))
        s.log("route-pay", "rpa-1", s.at(l["made"], "02:30") + r.between(300, 60000), "INFO", "run",
              "line made line=%s round=%s carrier=%s stops=%d km=%d cents=%d" % (
                  l["id"], one["id"], CARRIER[one["van"]], l["stops"], one["km"], l["cents"]), *tags)
    for day in range(FIRST_DAY, 1):
        if weekday(day) == 1:
            for carrier in CARRIERS:
                total = sum(l["cents"] for l in found if l["sent"] == day and CARRIER[l["round"]["van"]] == carrier)
                if total:
                    s.log("route-pay", "rpa-1", s.at(day, "06:00") + r.between(300, 9000), "INFO", "send",
                          "transfer sent carrier=%s cents=%d" % (carrier, total))
    paid = [x for x in world["rounds"] if x["lines"] and x["true_km"] > x["km"] and x["day"] <= -4
            and x["true_stops"] == x["stop_count"]][1::3][:4]
    for n, one in enumerate(paid):
        one["hand"] = (one["true_km"] - one["km"]) * km_rate(one["day"])
        store.execute("INSERT INTO by_hand VALUES (?, ?, 'Sanne de Wit', ?)", (one["id"], one["hand"], s.day(-2 + n % 2)))
    return found, paid


def returns(s, world):
    """The fees for what went back, and what support did by hand."""
    store, vis = s.store(SW, "route_returns"), s.store(CO, "route_visits")
    r, number, charges = s.stream("fees"), s.stream("charge ids").between(20000, 24000), []
    backs = sorted((x for x in world["follows"] if x["kind"] == "back"), key=lambda x: (x["made"], x["stop"]["id"]))
    for follow in backs:
        follow["charge"] = None
        store.execute("INSERT INTO backs VALUES (?, ?, ?)", (follow["stop"]["id"], follow["order"], s.day(follow["made"])))
    for follow in backs:
        day = follow["made"] + 1
        number += 1
        out = next((d for d in range(day + 1, 1) if weekday(d) == 2), None)
        follow["charge"] = {"id": "RC-%d" % number, "day": day, "out": out, "repaid": False}
        charges.append(follow)
    hand = [x for x in charges if x["false"] and x["made"] <= -4 and x["charge"]["out"] is not None][2::4][:4]
    for follow in hand:
        follow["settled"] = True
        follow["charge"]["repaid"] = True
        vis.execute("INSERT INTO settled VALUES (?, 'Sanne de Wit', ?)", (follow["order"], s.day(-2)))
    for follow in charges:
        c, stop = follow["charge"], follow["stop"]
        tags = []
        if follow["false"]:
            tags = ["went-back"] + follow["tags"]
        s.mark(c["id"], *tags)
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?)", (
            c["id"], stop["id"], follow["order"], FEE, s.day(c["day"]), "open" if c["out"] is None else "collected",
            None if c["out"] is None else s.day(c["out"])))
        if c["repaid"]:
            store.execute("INSERT INTO repayments VALUES (?, ?, ?, 'Sanne de Wit')", (c["id"], FEE, s.day(-2)))
        s.log("route-returns", "rre-1", s.at(c["day"], "02:50") + r.between(300, 60000), "INFO", "charge",
              "charged charge=%s order=%s stop=%s cents=%d" % (c["id"], follow["order"], stop["id"], FEE),
              *follow.get("tags", []))
    return hand


def costs(s, world, lines):
    """The books of the shops, as the released run booked them, and the statements."""
    store, number, r = s.store(LS, "route_costs"), s.stream("entry ids").between(30000, 34000), s.stream("book times")
    for one in world["rounds"]:
        if one["day"] > 0:
            continue
        one["loads"] = {}
        for stop in one["stops"]:
            one["loads"][stop["shop"]] = one["loads"].get(stop["shop"], 0) + 1
        for shop, many in sorted(one["loads"].items()):
            store.execute("INSERT INTO loads VALUES (?, ?, ?)", (one["id"], shop, many))
    entries = []
    for l in sorted(lines, key=lambda l: l["id"]):
        one, day = l["round"], l["made"]
        number += 1
        ident, shop = "RE-%d" % number, min(one["loads"])
        shared = len(one["loads"]) > 1
        tags = ["one-shop"] + clears(one["day"], "shared") if shared else ["rate-right"] if "rate-right" in l["tags"] else []
        l["entry"] = ident
        s.mark(ident, *tags)
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?)", (l["id"], one["id"], l["cents"], s.day(day)))
        store.execute("INSERT INTO entries VALUES (?, ?, 'round', ?, ?, ?, ?, NULL)", (ident, shop, l["id"], one["id"],
                                                                                  l["cents"], s.day(day)))
        entries.append((shop, l["cents"], day, tags if shared else []))
        s.log("route-costs", "rco-1", s.at(day, "03:10") + r.between(300, 90000), "INFO", "book",
              "entry booked entry=%s ref=%s shop=%s cents=%d" % (ident, l["id"], shop, l["cents"]), *tags)
    for monday in range(FIRST_DAY, 1):
        if weekday(monday):
            continue
        for shop in SHOPS:
            week = [(c, mine) for name, c, day, mine in entries if name == shop and monday - 7 <= day < monday]
            cents = sum(c for c, _ in week)
            tags = sorted({tag for _, mine in week for tag in mine})
            if not cents:
                continue
            ident = "RS-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
            s.mark(ident, *tags)
            store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), cents, s.day(monday)))
            s.log("route-costs", "rco-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                  "statement sent statement=%s cents=%d" % (ident, cents), *tags)


def driving(world):
    """{(day, driver): [rounds by the time they leave]}"""
    found = {}
    for one in sorted(world["rounds"], key=lambda x: (x["day"], x["wave"], x["id"])):
        found.setdefault((one["day"], one["driver"]), []).append(one)
    return found


def clears(day, kind):
    """What a piece of evidence for a fault says about the two suspicions, by the day of what it shows and the kind of
    fault. Harm from before a change clears that change; harm of another kind shows what did cause it."""
    return ((["before-rate"] if day < RATE_DAY else []) + (["before-order"] if day < ORDER_DAY else [])
            + (["not-rate"] if kind in ("van", "km", "shared") else []) + (["not-order"] if kind in ("resend", "break") else []))


def facts(s, world):
    """What is true about the rounds and the rings, marked before the lines are written."""
    for (day, driver), rounds in driving(world).items():
        if day <= 0 and sum(x["stops"][i]["leg"] for x in rounds for i in range(len(x["stops"]))) > LIMIT and not any(
                planned_breaks([x]) for x in rounds):
            tags = ["no-break"] + clears(day, "break")
            for one in rounds:
                one["tags"] = tags
                s.mark(one["id"], *tags)
            world.setdefault("short_days", {}).setdefault(day, set()).update(tags)
    for ring in world["visits"]:
        if ring["round"] is not ring["planned"]:
            ring["tags"] = ["other-van"] + clears(ring["planned"]["day"], "van")
            s.mark(ring["msg"], *ring["tags"])
    for follow in world["follows"]:
        if follow["false"]:
            again = [x for x in world["visits"] if x["stop"] is follow["stop"] and x["copy"]]
            follow["tags"] = ["sent-again"] + clears(follow["made"], "resend")
            for ring in again:
                ring["tags"] = ring.get("tags", []) + follow["tags"]
                s.mark(ring["msg"], *follow["tags"])
            s.mark(follow["stop"]["id"], *follow["tags"])


def complaints(s, world, lines):
    """The numbered list of HB-2530: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    rounds = [x for x in world["rounds"] if x["day"] < 0]
    rings = {}
    for ring in world["visits"]:
        rings.setdefault(ring["stop"]["id"], []).append(ring)
    helped = {x["planned"]["id"] for x in world["visits"] if x["round"] is not x["planned"]} | {
        x["round"]["id"] for x in world["visits"] if x["round"] is not x["planned"]}
    shared = lambda x: len(x["loads"]) > 1
    carrier = lambda x: CARRIER[x["van"]].capitalize()

    def pick(found, test, key):
        one = next(x for x in found if key(x) not in used and test(x))
        used.add(key(one))
        return one

    def rnd(test):
        return pick(rounds, test, lambda x: x["id"])

    clean_km = lambda x: x["km"] == x["true_km"] and len(x["readings"]) == 1
    out = []
    one = rnd(lambda x: x["true_stops"] == x["stop_count"] + 1 and clean_km(x) and x["day"] >= -6)
    out.append(("%s: on round %s of %s our man counts %d doors, you pay him for %d." % (
        carrier(one), one["id"], s.day(one["day"]), one["true_stops"], one["stop_count"]), "van"))
    follows = [x for x in world["follows"] if x["false"] and not x.get("settled") and x["made"] <= -3]
    f = pick(follows, lambda x: True, lambda x: x["order"])
    out.append(("Order %s, was out once, on %s. Charged 4.50, and the boxes are at the hall." % (f["order"], s.day(f["made"])),
                "resend"))
    one = rnd(lambda x: x.get("stop_count") == x.get("true_stops") and x["readings"] and len([k for k in x["readings"] if k[1] == "office"]) == 1
              and x["true_km"] > x["km"] and not x["hand"] and x["day"] >= -9)
    out.append(("%s: our office put round %s at %d km and the money is for %d." % (
        carrier(one), one["id"], one["true_km"], one["km"]), "km"))
    pairs = driving(world)
    long = [k for k, v in pairs.items() if "no-break" in v[0].get("tags", []) and len(v) == 2 and -10 <= k[0] <= -2]
    k = pick(long, lambda k: True, lambda k: k[1])
    out.append(("Driver %s: at the wheel from the morning into the evening on %s, and no break on either sheet." % (
        k[1], s.day(k[0])), "break"))
    one = rnd(lambda x: shared(x) and x["day"] >= -4 and clean_km(x) and x["id"] not in helped and x["loads"][min(x["loads"])] <= 3)
    shop = min(one["loads"])
    out.append(("Shop in %s: %d of our orders went with round %s on %s, and we are billed for the whole van." % (
        shop.capitalize(), one["loads"][shop], one["id"], s.day(one["day"])), "shared"))
    f2 = pick(world["follows"], lambda x: x["kind"] == "back" and not x["false"] and x["made"] <= -3,
              lambda x: x["order"])
    out.append(("Order %s, charged 4.50 for going back to the hall and says that is not fair, he was only out a moment." % (
        f2["order"],), None))
    one = rnd(lambda x: x["stop_count"] == x["true_stops"] + 1 and clean_km(x) and x["day"] >= -6)
    out.append(("%s: round %s of %s has %d doors on your sheet and our driver swears it was %d." % (
        carrier(one), one["id"], s.day(one["day"]), one["stop_count"], one["true_stops"]), "van"))
    single = [k for k, v in pairs.items() if len(v) == 1 and k[0] <= -2 and k[0] >= -10
              and 200 < sum(x["leg"] for x in v[0]["stops"]) <= LIMIT]
    k2 = pick(single, lambda k: True, lambda k: k[1])
    out.append(("Driver %s says he drove without a break on %s." % (k2[1], s.day(k2[0])), None))
    f = pick(follows, lambda x: x["made"] >= -6, lambda x: x["order"])
    out.append(("Order %s, was told we would come again after %s. Nobody came." % (f["order"], s.day(f["made"])), "resend"))
    one = rnd(lambda x: x.get("stop_count") == x.get("true_stops") and x["true_km"] < x["km"] and x["day"] >= -9)
    out.append(("%s: we took round %s down to %d km ourselves and you still paid %d, we don't want trouble later." % (
        carrier(one), one["id"], one["true_km"], one["km"]), "km"))
    zw = rnd(lambda x: shared(x) and x["day"] >= -6 and clean_km(x) and x["id"] not in helped)
    other = max(zw["loads"])
    out.append(("Shop in %s: our orders were on round %s on %s and there is nothing on our account for it." % (
        other.capitalize(), zw["id"], s.day(zw["day"])), "shared"))
    one = rnd(lambda x: x["wait"] is not None and x["wait"] >= 22 and x["day"] >= -10 and clean_km(x))
    out.append(("%s: our van stood %d minutes at the hall for round %s and we are paid for %d of them." % (
        carrier(one), one["wait"], one["id"], one["wait"] - FREE), None))
    now = pick([k for k, v in pairs.items() if k[0] == 0 and "no-break" in v[0].get("tags", [])], lambda k: True,
               lambda k: k[1])
    out.append(("Driver %s has two rounds today and rang to ask where his break is." % now[1], "break"))
    one = rnd(lambda x: x["id"] not in helped and x["day"] == -1 and clean_km(x))
    out.append(("%s: nothing in the bank yet for round %s of %s." % (carrier(one), one["id"], s.day(one["day"])), None))
    one = rnd(lambda x: x.get("stop_count") == x.get("true_stops") and x["readings"] and x["true_km"] != x["km"] and x["day"] >= -9
              and len([k for k in x["readings"] if k[1] == "office"]) == 2)
    out.append(("%s: we sent the kilometres of round %s twice, the second lot is the good one and you have neither." % (
        carrier(one), one["id"]), "km"))
    again = [x for x in world["follows"] if x["kind"] == "again" and -9 <= x["made"] <= -4
             and any(y["order"] == x["order"] and y is not x for y in world["follows"]) is False
             and any(y["stop"]["order"] == x["order"] and y["result"] == "delivered" for y in world["visits"])
             and not any(y["stop"]["order"] == x["order"] and y["round"] is not y["planned"] for y in world["visits"])]
    f3 = pick(again, lambda x: True, lambda x: x["order"])
    out.append(("Accounts of a carrier: order %s is on two of our sheets, one day apart. Is one of them a mistake?" % (
        f3["order"],), None))
    one = rnd(lambda x: shared(x) and x["day"] <= -5 and clean_km(x) and x["id"] not in helped)
    out.append(("Shop in %s: the amount for round %s is far more than a round of ours ever costs." % (
        min(one["loads"]).capitalize(), one["id"]), "shared"))
    one = rnd(lambda x: x["id"] not in helped and len(x["readings"]) == 2 and x["readings"][1][1] == "van" and x["day"] >= -6
              and x["km"] == x["true_km"])
    out.append(("%s: the van of round %s says %d km at the end of the day and you paid for %d." % (
        carrier(one), one["id"], one["readings"][1][0], one["km"]), None))
    one = rnd(lambda x: x["id"] not in helped and clean_km(x) and x["day"] >= -3 and not shared(x))
    shop = min(one["loads"])
    out.append(("Shop in %s: a kilometre costs more on the account since Monday, round %s for one. Who agreed to that?" % (
        shop.capitalize(), one["id"]), None))
    one = rnd(lambda x: x["true_stops"] == x["stop_count"] + 1 and clean_km(x) and x["day"] <= -7)
    out.append(("%s again, round %s: one more door than we are paid for." % (carrier(one), one["id"]), "van"))
    return out


def tracker(s, listed, by_hand, hand):
    text = "\n".join("%d. %s" % (n, line) for n, (line, _) in enumerate(listed, 1))
    s.ticket(2530, "bug", "open", s.at(0, "07:30"), "Complaints about the vans",
             "Carriers, drivers, shops and customers. I keep them in one list so that nothing gets lost.\n\n" + text,
             [("Joris Feenstra", s.at(0, "07:45"),
               "If you ask me this is the new rate for a kilometre (HB-2536). The sheets have been off since Monday."),
              ("Sanne de Wit", s.at(0, "08:05"),
               "I blame the planner. Since release 1.4.0 the stops are in another order, so people get missed and the drivers "
               "never get to a break."),
              ("Sanne de Wit", s.at(0, "08:40"),
               "Some of these I have dealt with already where the caller could not wait: kilometres paid by hand to %s, and "
               "orders I closed with the money back. Both are in the stores, please don't let anybody get it a second time. "
               "Twenty on the list now. Some may be nothing. I would like to know for each what it was."
               % ", ".join(x["id"] for x in by_hand))], links=(2536, 2537))
    s.ticket(2531, "task", "done", s.at(-14, "11:00"), "Vans help each other out on the road",
             "A driver who is behind hands a few boxes to a van that is near.",
             [("Mirela Dobre", s.at(HELP_DAY, "07:30"), "From today. There is nothing to enter anywhere: the driver who takes a "
               "box scans its label like one of his own.")])
    s.ticket(2532, "task", "done", s.at(-18, "14:10"), "New app on the devices: nothing gets lost without signal",
             "Rings from the polder never arrive. The new app keeps a message until the server has answered.",
             [("Sander Kuipers", s.at(APP_DAY, "06:50"), "On all devices since this morning. It sends again until it hears "
               "back, and each go is a message of its own with the time of the ring.")])
    s.ticket(2533, "task", "done", s.at(-22, "10:00"), "Vans go out in the afternoon as well",
             "A morning round and an afternoon round, from the week after next.",
             [("Mirela Dobre", s.at(WAVE_DAY, "06:30"), "Started. A driver can do both, and we swap where that suits the "
               "carrier.")])
    s.ticket(2534, "task", "done", s.at(-15, "09:40"), "Carriers correct their own kilometres",
             "Detours and the drive home are not in what the van sends. Their office gets a screen for it.",
             [("Sander Kuipers", s.at(KM_DAY, "08:00"), "Open. What their office sends is what we pay, the last one if they "
               "send more than one, also when the round has been paid already.")])
    s.ticket(2535, "task", "done", s.at(-16, "15:30"), "Shops share a round",
             "Half empty vans to the same streets for different shops is silly.",
             [("Noor Haddou", s.at(SHARE_DAY, "07:00"), "From today a round can carry orders of more than one shop. Nothing "
               "changes for the shops: each pays for its own stops of what the round costs.")])
    s.ticket(2536, "task", "done", s.at(-12, "13:20"), "Carriers get 42 cents a kilometre",
             "Up from 38, for rounds from Monday.",
             [("Sander Kuipers", s.at(RATE_DAY, "00:20"), "Set.")])
    s.ticket(2537, "task", "open", s.at(-6, "12:00"), "Deliveries in the quarterly figures",
             "On %s I take what the carriers are paid, the accounts of the shops, the fees for orders that went back and the "
             "rest owed to drivers out of the stores for the quarter, as they stand then. Orders that wait for a second try "
             "have to be in there as waiting." % s.day(5))
    s.ticket(2538, "task", "open", s.at(-5, "10:30"), "Waiting times go on the carriers' screen too",
             "From %s their office can correct the waiting minutes of a round, the same way as the kilometres (HB-2534)." % s.day(3),
             [("Sander Kuipers", s.at(-2, "14:00"), "The screen is ready. Nothing to change on our side as far as I know.")],
             links=(2534,))
    s.ticket(2539, "task", "done", s.on("2026-02-12T09:00"), "Carriers are paid a few kilometres too many",
             "Round sheets and pay do not agree. The yard moves the vans and they send their kilometres again.",
             [("Sander Kuipers", s.on("2026-02-13T10:05"), "Only the van ever sends kilometres, so the first reading is the "
               "round and whatever comes after it is the yard. Merged.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        return s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    first = [("route-plans", CO, "rounds: plan the stops and the breaks of the drivers", "Mirela Dobre"),
             ("route-visits", CO, "visits: take what the devices send, and go again where nobody opened", "Mirela Dobre"),
             ("route-pay", SW, "carriers: pay per stop and per kilometre", "Sander Kuipers"),
             ("route-waits", SW, "carriers: pay for waiting at the hall", "Sander Kuipers"),
             ("route-returns", SW, "deliveries: a fee for what goes back to the hall", "Sander Kuipers"),
             ("route-costs", LS, "costs: the shops pay for their deliveries", "Noor Haddou"),
             ("route-green", LS, "figures: the kilometres the vans drive", "Noor Haddou")]
    for job, repo, subject, by in first:
        out(job, repo, "1.0.0", subject, by, -48, -46)
    out("route-plans", CO, "1.1.0", ROUNDS_EACH, "Mirela Dobre", -27, -23)
    out("route-visits", CO, "1.1.0", TWICE_OUT, "Mirela Dobre", -26, -23)
    out("route-pay", SW, "1.1.0", FIRST_KM, "Sander Kuipers", -25, -22)
    out("route-waits", SW, "1.1.0", GATE, "Sander Kuipers", -25, -22)
    out("route-visits", CO, "1.2.0", TWO_TRIES, "Mirela Dobre", -23, -22)
    out("route-costs", LS, "1.1.0", PAID, "Noor Haddou", -23, -22)
    out("route-plans", CO, "1.4.0", ORDERED, "Mirela Dobre", -8, ORDER_DAY, "release-order")
    for env, ms in (("staging", s.at(-14, "09:00")), ("prod", s.at(WAVE_DAY - 2, "10:00"))):
        s.setting("route-plans", env, ms, "waves", 2, "Mirela Dobre", "HB-2533")
    for env, ms in (("staging", s.at(-9, "15:00")), ("prod", s.at(RATE_DAY, "00:15"))):
        s.setting("route-pay", env, ms, "km_cents_new", NEW_KM, "Sander Kuipers", "HB-2536")
        s.setting("route-pay", env, ms + 1000, "km_new_from", s.day(RATE_DAY), "Sander Kuipers", "HB-2536")


def background(s):
    hosts = (("rpl-1", "route-plans"), ("rvi-1", "route-visits"), ("rvi-2", "route-visits"), ("rpa-1", "route-pay"),
             ("rwa-1", "route-waits"), ("rre-1", "route-returns"), ("rco-1", "route-costs"), ("rgr-1", "route-green"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * MINUTES + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        if weekday(day) != 6:
            for n, van in enumerate(VANS):
                for tick in range(9 * 60, 19 * 60, 4):
                    s.log("route-visits", "rvi-%d" % (1 + n % 2), s.at(day) + tick * MINUTES + r.between(0, 200000), "INFO",
                          "device", "device seen van=%s battery=%d signal=%s" % (van, r.between(30, 99),
                                                                                  r.pick(("good", "good", "weak", "none"))))
        for _ in range(r.between(5, 12)):
            s.log("route-pay", "rpa-1", s.at(day, "05:00") + r.between(0, 60000000), "WARN", "feed",
                  "visits taken over late seconds=%d" % r.between(20, 300))


def build(s):
    world = days(s)
    facts(s, world)
    plans(s, world)
    money(s, world)
    lines, paid = pay_lines(s, world)
    hand = returns(s, world)
    costs(s, world, lines)
    r = s.stream("rest")
    short = [k for k, v in sorted(driving(world).items()) if "no-break" in v[0].get("tags", []) and k[0] <= -3]
    noted = short[r.between(0, 3)]
    s.store(CO, "route_plans").execute("INSERT INTO rest_owed VALUES (?, ?, 30, ?)", (noted[1], s.day(noted[0]), s.day(-2)))
    for repo, module, _, _ in MODULES:
        s.store(repo, module).commit()
    background(s)
    listed = complaints(s, world, lines)
    tracker(s, listed, paid, hand)
    releases(s)
    truth(s, world)
    # "since" is the day of the first spoiled record of each fault, read from what this seed made: not the day of a change
    van = min(x["planned"]["day"] for x in world["visits"] if x["round"] is not x["planned"])
    s.fault("van", (CO, TWICE_OUT, [_TAKE]), s.day(van), ("other-van",))
    false = min(x["made"] for x in world["follows"] if x["false"])
    s.fault("resend", (CO, TWO_TRIES, [_AGAIN, _TAKE]), (s.day(false),), ("sent-again",))
    # the day of the round without its break, or the evening before, when it was planned that way
    s.fault("break", (CO, ROUNDS_EACH, [_BREAKS]), (s.day(short[0][0]), s.day(short[0][0] - 1)), ("no-break",))
    wrong = [l for l in lines if "old-km" in l["tags"]]  # a line has the day it was made and the day of its round
    s.fault("km", (SW, FIRST_KM, [_PAY]), (s.day(min(l["made"] for l in wrong)), s.day(min(l["round"]["day"] for l in wrong))),
            ("old-km",))
    one = [l for l in lines if len(l["round"]["loads"]) > 1]  # booked on one shop
    s.fault("shared", (LS, PAID, [_BOOK]), (s.day(min(l["made"] for l in one)), s.day(min(l["round"]["day"] for l in one))),
            ("one-shop",))
    s.lead("rate", "the new rate for a kilometre, HB-2536", r"\brate|kilomet|2536|km_", ["before-rate", "rate-right", "not-rate"])
    s.lead("planner", "the planner release 1.4.0 with the new order of the stops", r"planner|1\.4|order of|route-plans",
           ["before-order", "release-order", "not-order"])
    s.neighbour(SW, GATE)
    for number, (_, behind) in enumerate(listed, 1):
        s.report(number, behind)


def truth(s, world):
    """What the hidden tests read: the round each message of another van was rung on."""
    s.sheet("rung", "msg,round\n" + "".join("%s,%s\n" % (x["msg"], x["round"]["id"]) for x in world["visits"]
                                            if x["round"] is not x["planned"]))
    s.sheet("vans", "msg,van\n" + "".join("%s,%s\n" % (x["msg"], x["van"]) for x in world["visits"]
                                          if x["round"] is not x["planned"]))

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "break": {
        **dict.fromkeys((-9, -8, -7, -3, -1), "written or sent after the first wrong record"),
    },
    "resend": {
        **dict.fromkeys((-7, -2), "written after the first wrong record"),
    },
    "shared": {
        -11: "the Monday that names the week of a statement, not a day a record was written",
        **dict.fromkeys((-4, -3), "sent after the first wrong record"),
    },
    "van": {
        **dict.fromkeys((-8, -4, -3), "written or sent after the first wrong record"),
    },
}
