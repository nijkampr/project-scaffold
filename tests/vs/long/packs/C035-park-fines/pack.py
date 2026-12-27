"""Five faults behind one list of complaints about parking fines. Since day -9 the roadside brings a spare van to a round that
has broken down, and the desk's change of the van overwrites the line the round already had; when it happened and which van
it was are only in the log lines. Since day -8 carriers borrow each other's vans, and a fine goes to the carrier of the van
and not of the round. Since day -10 Arnhem posts its notices in batches, weeks after their date, and the fourteen days for
the lower amount are counted from the day they came in. Utrecht is behind with its permits, and a permit counts from the
start of its period although the town decided later. Since day -8 towns lower fines on objection, and the books give the
whole fine back. The new statement lines and the newest release of the evening run are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "park_notices", "park-notices", "says which round had the van a town writes about"),
    (CO, "park_permits", "park-permits", "keeps the permits of the towns and objects to fines they cover"),
    (SW, "park_recharge", "park-recharge", "charges fines on to who had the van"),
    (SW, "park_pay", "park-pay", "pays the fines to the towns"),
    (SW, "park_zones", "park-zones", "charges day passes of clean air zones on"),
    (LS, "park_books", "park-books", "books fines per account, with a statement each week"),
    (LS, "park_lease", "park-lease", "books the lease of the vans by the day"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "config/%s.json" % module, "tests/test_%s.py" % module]


LINE, RERUN = "vans: one line a round, the planning screen showed two", "notices: the evening run takes older ones too"
PERIOD, YARD = "permits: late typing must not matter", "recharge: a van at its own yard is its carrier's"
DATE, BACK = "pay: a town that leaves the date off", "ledger: the handling fee follows the fine"
STATEMENT = "recharge: one statement line per carrier"
_VANS, _CHECK = "checkout_api/park_notices/vans.py", "checkout_api/park_permits/check.py"
_CHARGE, _RUN = "settlement_worker/park_recharge/charge.py", "settlement_worker/park_pay/run.py"
_BOOK, _ZONES = "ledger_service/park_books/book.py", "settlement_worker/park_zones/charge.py"
ZONES = "zones: charge the day passes on"
COMMITS = [
    (CO, "2026-01-13T10:20", "Mirela Dobre", "notices: who had the van", _files(CO, "park_notices", "vans", "match", "__main__")),
    (CO, "2026-01-15T14:45", "Mirela Dobre", "permits: check the fines against them",
     _files(CO, "park_permits", "check", "__main__")),
    (SW, "2026-01-19T11:00", "Sander Kuipers", "recharge: fines go on to the carriers",
     _files(SW, "park_recharge", "charge", "bill", "__main__")),
    (SW, "2026-01-20T16:30", "Sander Kuipers", "pay: the fines to the towns", _files(SW, "park_pay", "run", "__main__")),
    (LS, "2026-01-21T09:40", "Noor Haddou", "books: the fines per account",
     _files(LS, "park_books", "book", "statement", "__main__")),
    (LS, "2026-01-22T13:15", "Noor Haddou", "lease: the vans by the day", _files(LS, "park_lease", "book", "__main__")),
    (SW, "2026-01-29T15:05", "Sander Kuipers", ZONES, _files(SW, "park_zones", "charge", "__main__")),
    (CO, "2026-02-09T10:10", "Mirela Dobre", LINE, [
        ('checkout_api/park_notices/vans.py',
         '        ident = store.next_id(conn, "uses", "PU")\n        conn.execute("INSERT INTO uses (id, round, day, plate, carrier, from_at) VALUES (?, ?, ?, ?, ?, ?)",\n                     (ident, msg["round"], msg["day"], msg["plate"], row["carrier"], msg["at"]))\n',
         '        ident = row["id"]\n        conn.execute("UPDATE uses SET plate = ? WHERE id = ?", (msg["plate"], ident))\n'),
        ('tests/test_park_notices.py',
         '\nif __name__ == "__main__":',
         '    def test_the_desk_picks_the_right_van(self):\n        self.say("taken", "07:00", plate="VA-101-K", carrier="veldhof")\n        self.say("changed", "07:05", plate="VA-102-K")\n        self.say("left", "07:20")\n        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM uses").fetchone()[0], 1)\n        self.assertEqual(self.notice("VA-101-K", "10:00"), "")\n\n\nif __name__ == "__main__":'),
    ]),
    (CO, "2026-02-11T16:20", "Mirela Dobre", PERIOD, [
        ('checkout_api/park_permits/check.py',
         'permit["entered_on"] <= day <= permit["to_day"]',
         'permit["from_day"] <= day <= permit["to_day"]'),
        ('tests/test_park_permits.py',
         '    def test_an_open_objection_is_sent_once',
         '    def test_a_permit_typed_in_after_the_day(self):\n        self.permit()\n        self.conn.execute("UPDATE permits SET entered_on = \'2026-01-28\'")\n        self.assertEqual(self.notice("10:00"), ["PK-1"])\n\n    def test_an_open_objection_is_sent_once'),
    ]),
    (SW, "2026-02-13T11:35", "Sander Kuipers", YARD, [
        ('settlement_worker/park_recharge/charge.py',
         '    """Who the fine is charged to."""\n    return fine["driven_by"] or COMPANY\n',
         '    """Who the fine is charged to: a carrier answers for its own van, and for a van of the pool the round says who."""\n    van = conn.execute("SELECT carrier FROM vans WHERE plate = ?", (fine["plate"],)).fetchone()\n    return (van["carrier"] if van else "") or fine["driven_by"] or COMPANY\n'),
        ('tests/test_park_recharge.py',
         '    def test_a_fine_is_charged_once',
         '    def test_a_van_at_its_own_yard(self):\n        self.assertEqual(self.fine("VA-101-K", ""), ("veldhof", 7000, 1000))\n\n    def test_a_fine_is_charged_once'),
        ('docs/park_recharge.md',
         'A fine is paid by whoever had the van. `park-notices` says which round that was; we keep the carrier of it in `driven_by`, empty\nwhen no round had the van, and then it is our own cost.\n',
         "A fine is paid by whoever had the van. `park-notices` says which round that was; we keep the carrier of it in `driven_by`, empty\nwhen no round had the van. Then a fine for a carrier's van is that carrier's, the van was his to watch, and one for a van of the\npool is our own cost.\n"),
    ]),
    (SW, "2026-02-18T09:50", "Sander Kuipers", DATE, [
        ('settlement_worker/park_pay/run.py',
         '    """What a town is owed by a payment made on a day: the lower amount when it is there in time."""\n    last = dt.date.fromisoformat(row["dated"])',
         '    """What a town is owed by a payment made on a day: the lower amount when it is there in time."""\n    last = dt.date.fromisoformat(row["came_on"])'),
        ('tests/test_park_pay.py',
         '    def test_a_notice_is_paid_once',
         '    def test_a_town_that_leaves_the_date_off(self):\n        self.owed("")\n        self.assertEqual(self.paid(), [4900])\n\n    def test_a_notice_is_paid_once'),
        ('docs/park_pay.md',
         'and the whole fine after that.\n',
         'and the whole fine after that. A\nnotice with no date counts from the day it came in.\n'),
    ]),
    (LS, "2026-02-23T14:00", "Noor Haddou", BACK, [
        ('ledger_service/park_books/book.py',
         '        # a fine entry has the amount of the town, a withdrawn fine nothing left of it\n        for fine in conn.execute("SELECT account, SUM(cents) AS cents FROM entries WHERE notice = ? AND kind != \'fee\' "\n                                 "GROUP BY account HAVING SUM(cents) != 0", (row["notice"],)).fetchall():\n            add(fine["account"], "decision", row["notice"], row["id"], row["cents"] - fine["cents"])\n',
         '        # a fine that an objection is granted for comes off the account\n        for held in conn.execute("SELECT account, SUM(cents) AS cents FROM entries WHERE notice = ? GROUP BY account "\n                                 "HAVING SUM(cents) != 0", (row["notice"],)).fetchall():\n            add(held["account"], "decision", row["notice"], row["id"], -held["cents"])\n'),
        ('tests/test_park_books.py',
         '        self.assertEqual(self.conn.execute("SELECT SUM(cents) FROM entries WHERE kind != \'fee\'").fetchone()[0], 0)\n',
         '        self.assertEqual(self.balance(), 0)\n'),
        ('docs/park_books.md',
         'A withdrawn fine comes off the account. A reduced fine comes',
         'A withdrawn fine comes off the account with its fee. A reduced fine comes'),
    ]),
    (SW, "2026-03-04T10:25", "Sander Kuipers", STATEMENT, [
        ('settlement_worker/park_recharge/bill.py',
         '        log.info("charge billed charge=%s carrier=%s", row["id"], row["carrier"])\n',
         '        log.info("charge billed charge=%s carrier=%s", row["id"], row["carrier"])\n    for carrier in sorted({row["carrier"] for row in rows}):\n        mine = [row for row in rows if row["carrier"] == carrier]\n        log.info("statement line carrier=%s charges=%d cents=%d", carrier, len(mine),\n                 sum(row["cents"] + row["fee"] for row in mine))\n'),
        ('docs/park_recharge.md',
         'the statements and are `billed`.',
         'the statements, one line for each carrier, and are `billed`.'),
    ]),
    (CO, "2026-03-05T15:40", "Mirela Dobre", RERUN, [
        ('checkout_api/park_notices/match.py',
         '"SELECT * FROM notices WHERE matched_on IS NULL AND came_on = ? ORDER BY id", (day,)',
         '"SELECT * FROM notices WHERE matched_on IS NULL AND came_on <= ? ORDER BY id", (day,)'),
        ('checkout_api/park_notices/match.py',
         '    """Matches the notices that came in that day. Returns their ids."""\n',
         '    """Matches the notices that came in up to the day and have no answer yet. Returns their ids."""\n'),
        ('checkout_api/park_notices/match.py',
         '    conn.commit()\n',
         '    log.info("evening run day=%s matched=%d older=%d", day, len(rows), sum(row["came_on"] < day for row in rows))\n    conn.commit()\n'),
    ]),
]
OBVIOUS = ("wrong", "error", "missing", "twice", "complain", "objection")
GIVEAWAY = (r"UPDATE uses SET plate = \?", r"one line a round", r"permit\[.from_day.\] <= day <= permit",
            r"late typing must not matter", r"return \(van\[.carrier.\] if van", r"at its own yard is its carrier",
            r"fromisoformat\(row\[.came_on.\]\)", r"leaves the date off", r"-held\[.cents.\]",
            r"fee follows the fine")
SOURCES = {
    "cause": [("HB-2750", r"(?m)^\s*20\. "), ("HB-2751", r"spare to the kerb"), ("logs:park-notices", r"van changed use="),
              ("checkout-api/docs/park_notices.md", r"the desk gives the round another van"),
              ("HB-2752", r"Who drives pays"), ("settlement-worker/docs/park_recharge.md", r"paid by whoever had the van"),
              ("HB-2753", r"in one go"), ("settlement-worker/docs/park_pay.md", r"of the date on its\s+notice"),
              ("HB-2754", r"does not backdate"), ("checkout-api/docs/park_permits.md", r"from the town's decision"),
              ("HB-2755", r"lower a fine"), ("ledger-service/docs/park_books.md", r"comes\s+down to what the town left")],
    "repair": [("HB-2758", r"as they stand"), ("checkout-api/docs/park_notices.md", r"## Putting a line or a notice right"),
               ("checkout-api/docs/park_notices.md", r"no log lines"),
               ("checkout-api/docs/park_permits.md", r"## Putting an objection right"),
               ("settlement-worker/docs/park_recharge.md", r"## Putting a charge right"),
               ("settlement-worker/docs/park_recharge.md", r"put their entries right too"),
               ("settlement-worker/docs/park_pay.md", r"## Putting a payment right"),
               ("ledger-service/docs/park_books.md", r"## Putting an entry right"),
               ("logs:park-notices", r"van changed use=")],
    "sibling": [("HB-2757", r"borrow"), ("settlement-worker/docs/park_zones.md", r"in the\s+same way as a fine"),
                ("ledger-service/docs/park_lease.md", r"also when a round of another carrier had it")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2750", r"statement"),
               ("HB-2750", r"evening run")],
}
REPAIRS = {"park_notices": ("uses", "notices"), "park_permits": ("contests", "retractions", "checks"),
           "park_recharge": ("charges", "credits", "fines"), "park_pay": ("payments",), "park_books": ("entries", "incoming")}
NIGHTLY = [(CO, "21:00", "python3 -m checkout_api.park_notices --store {park_notices} match --day {today}"),
           (CO, "22:00", "python3 -m checkout_api.park_permits --store {park_permits} check --day {today}"),
           (SW, "02:00", "python3 -m settlement_worker.park_recharge --store {park_recharge} charge --day {tomorrow}"),
           (SW, "02:20", "python3 -m settlement_worker.park_pay --store {park_pay} pay --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.park_zones --store {park_zones} charge --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.park_books --store {park_books} book --day {tomorrow}"),
           (LS, "03:30", "python3 -m ledger_service.park_lease --store {park_lease} book --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00")  # the transfer and the objections that are sent, and the statements

FIRST, SWAP_DAY, LEND_DAY, REDUCE_DAY, FEE = -40, -9, -8, -8, 1000
BATCHES = ((-10, -27, -18), (-1, -17, -3))  # the day Arnhem's batch comes in, and the dates of its notices
RERUN_DAY, STATEMENT_DAY = -6, -4
CARRIERS = ("veldhof", "brandts", "noordkade", "terlinden", "kortlever")
TOWNS = ["utrecht"] * 9 + ["arnhem"] * 6 + ["breda"] * 5 + ["tilburg"] * 4 + ["nijmegen"] * 3 + ["amersfoort"] * 3
CODES = {"utrecht": "UT", "arnhem": "AR", "breda": "BR", "tilburg": "TB", "nijmegen": "NM", "amersfoort": "AF"}
STREETS = ("Kade", "Markt", "Singel", "Dijk", "Plein", "Laan", "Hof", "Gracht", "Weg", "Steeg")
AMOUNTS = (7000, 9500, 11000, 14000)
MINUTE, HOUR = 60000, 3600000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def next_on(day, days):
    while weekday(day) not in days:
        day += 1
    return day


def number(s, stamp_day):
    return (dt.date.fromisoformat(stamp_day) - dt.date.fromisoformat(s.day(0))).days


def register(s):
    """{plate: carrier, empty for the pool}."""
    r, found = s.stream("vans"), {}
    letters = "BDFGHJKLNPRSTVXZ"

    def plate():
        while True:
            one = "V%s-%03d-%s" % (r.pick(letters), r.between(1, 999), r.pick(letters))
            if one not in found:
                return one

    for carrier in CARRIERS:
        for _ in range(9):
            found[plate()] = carrier
    for _ in range(27):
        found[plate()] = ""
    return found


def rounds(s, vans):
    """Which van each round had, a day at a time: what really happened."""
    found, number_ = [], s.stream("use ids").between(21000, 24000)
    home = {carrier: [p for p, owner in vans.items() if owner == carrier] for carrier in CARRIERS}
    pool = [p for p, owner in vans.items() if not owner]
    for day in range(FIRST, 0):
        if weekday(day) == 6:
            continue
        r = s.stream("rounds", day)
        kinds = []
        for n in range(30):
            x = r.between(0, 99)
            kinds.append("pool" if x < 30 else "borrowed" if day >= LEND_DAY and x < 48 else "own")
        free = dict.fromkeys(vans, True)
        plates = [None] * 30
        for kind in ("own", "pool", "borrowed"):
            for n in range(30):
                if kinds[n] != kind:
                    continue
                carrier = CARRIERS[n % 5]
                if kind == "own":
                    choice = [p for p in home[carrier] if free[p]]
                elif kind == "pool":
                    choice = [p for p in pool if free[p]]
                else:
                    choice = [p for c in CARRIERS if c != carrier for p in home[c] if free[p]]
                plates[n] = r.pick(choice)
                free[plates[n]] = False
        pooled = [n for n in range(30) if kinds[n] == "pool"]
        if day == SWAP_DAY:  # the first day: not where the notices come in a batch
            pooled = [n for n in pooled if TOWNS[n] != "arnhem"]
        broken = r.sample(pooled, 3 if day >= -6 else 2) if day >= SWAP_DAY else []
        for n in range(30):
            taken = s.at(day, "06:40") + r.between(0, 40) * MINUTE + r.between(0, 59) * 1000
            use = {"day": day, "round": "RD-%02d" % (n + 1), "carrier": CARRIERS[n % 5], "town": TOWNS[n], "kind": kinds[n],
                   "plate": plates[n], "taken": taken, "left": taken + r.between(10, 25) * MINUTE,
                   "back": s.at(day, "15:00") + r.between(0, 210) * MINUTE, "swap": None, "spare": None, "pick": None}
            if n in broken:
                use["spare"] = r.pick([p for p in pool if free[p]])
                free[use["spare"]] = False
                use["swap"] = s.at(day, "10:30") + r.between(0, 150) * MINUTE + r.between(0, 59) * 1000
            elif day >= -30 and r.chance(0.08):  # the desk put a wrong pick right before the van left
                use["pick"] = r.pick([p for p in pool if free[p]])
            found.append(use)
    for use in sorted(found, key=lambda u: (u["taken"], u["round"])):
        number_ += 1
        use["id"] = "PU-%d" % number_
    return found


def offences(s, vans, uses):
    """What the towns saw: a van at a moment, and who really had it."""
    found = []

    def saw(r, use, plate, at, town, had, quick=False, **more):
        day = (at - s.at(0)) // (24 * HOUR)
        dated = day + (1 if quick else r.between(1, 3))
        came = dated + 1
        if town == "arnhem" and dated >= -27:
            came = next((batch for batch, first, last in BATCHES if first <= dated <= last), 0)
        if came > -1:
            return
        cents = r.pick(AMOUNTS)
        found.append(dict({"plate": plate, "at": at, "day": day, "town": town, "use": had, "dated": dated, "came": came,
                           "cents": cents, "lower": cents * 7 // 10}, **more))

    for use in uses:
        r = s.stream("offence", use["day"], use["round"])
        town, first, last = use["town"], use["left"] + 20 * MINUTE, use["back"] - 20 * MINUTE
        if use["swap"]:
            first_one = use["day"] == SWAP_DAY  # these come in quickly, so that some are matched early
            if r.chance(0.75) or first_one:
                saw(r, use, use["plate"], r.between(first, use["swap"] - 15 * MINUTE), town, use,
                    quick=r.chance(0.6) or first_one)
            if r.chance(0.55):
                saw(r, use, use["spare"], r.between(s.at(use["day"], "07:00"), use["swap"] - 20 * MINUTE), town, None,
                    quick=r.chance(0.6))
            if r.chance(0.2):
                saw(r, use, use["plate"], use["swap"] + r.between(10, 150) * MINUTE, town, None)
        elif use["day"] == -4 and use["round"] in ("RD-02", "RD-05", "RD-07") and use["kind"] != "borrowed":  # two that come in late
            saw(r, use, use["plate"], s.at(use["day"], "10:00") + r.between(0, 120) * MINUTE, town, use, quick=True)
        elif use["kind"] == "borrowed" and use["day"] in (-4, -3):  # still open: billed on a Monday that has not come
            saw(r, use, use["plate"], r.between(first, last), town, use, quick=True)
        elif use["kind"] == "borrowed" and (use["day"] <= -7 or use["day"] == -6 and r.chance(0.6)):  # soon enough to be billed
            saw(r, use, use["plate"], r.between(first, last), town, use, quick=True)
        elif r.chance(0.5 if town == "arnhem" else 0.45 if use["kind"] == "borrowed" else 0.3 if town == "utrecht" else 0.13):
            saw(r, use, use["plate"], r.between(first, last), town, use, quick=use["kind"] == "borrowed" and r.chance(0.5))
        if not use["swap"] and use["kind"] != "borrowed" and r.chance(0.03):
            saw(r, use, use["plate"], s.at(use["day"], "20:00") + r.between(0, 8 * 60) * MINUTE,
                r.pick(("utrecht", "breda", "tilburg", "nijmegen", "amersfoort")), None)
    found.sort(key=lambda o: (o["came"], o["at"], o["plate"]))
    r = s.stream("notices")
    ident, refs = r.between(30500, 33000), r.between(10000, 40000)
    for o in found:
        ident, refs = ident + 1, refs + r.between(1, 40)
        o["id"], o["ref"] = "PN-%d" % ident, "%s-26-%05d" % (CODES[o["town"]], refs)
        o["received"] = s.at(o["came"], "09:00") + r.between(0, 9 * HOUR)
    return found


def released_use(uses, o):
    """The line the evening run finds: the store as the released code keeps it has the spare on the whole line."""
    return next((u for u in uses if (u["spare"] or u["plate"]) == o["plate"] and u["taken"] <= o["at"] <= u["back"]), None)


def van_lines(s, uses):
    r = s.stream("handheld")

    def say(ms, text, *tags):
        s.log("park-notices", "pn-1", ms, "INFO", "vans", text, *tags)

    for use in uses:
        first = use["pick"] or use["plate"]
        say(use["taken"], "van taken use=%s round=%s plate=%s carrier=%s" % (use["id"], use["round"], first, use["carrier"]))
        if use["pick"]:
            say(use["taken"] + r.between(1, 8) * MINUTE, "van changed use=%s round=%s from=%s to=%s" % (
                use["id"], use["round"], use["pick"], use["plate"]))
        say(use["left"], "van left use=%s round=%s" % (use["id"], use["round"]))
        if use["swap"]:
            say(use["swap"], "van changed use=%s round=%s from=%s to=%s" % (
                use["id"], use["round"], use["plate"], use["spare"]), "swap-line",
                *(["rerun-before"] if use["swap"] < s.at(RERUN_DAY, "10:15") else []))
        say(use["back"], "van returned use=%s round=%s" % (use["id"], use["round"]))
        if use["day"] >= -13:
            many = r.between(30, 40)
            step = (use["back"] - use["left"]) // (many + 1)
            for n in range(many):
                at = use["left"] + n * step + r.between(0, step - 1000)
                plate = use["spare"] if use["swap"] and at >= use["swap"] else use["plate"]
                say(at, "stood round=%s plate=%s town=%s street=%s minutes=%d" % (
                    use["round"], plate, use["town"], r.pick(STREETS), r.between(1, 9)),
                    *(["swap-line", "swap-stood"] if plate == use["spare"] else []))


def notices(s, vans, uses, seen):
    store = s.store(CO, "park_notices")
    store.executemany("INSERT INTO vans VALUES (?, ?)", sorted(vans.items()))
    for use in uses:
        store.execute("INSERT INTO uses VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            use["id"], use["round"], s.day(use["day"]), use["spare"] or use["plate"], use["carrier"], s.stamp(use["taken"]),
            s.stamp(use["left"]), s.stamp(use["back"])))
        if use["swap"]:
            s.mark(use["id"], "swap-record", *(["rerun-before"] if use["swap"] < s.at(RERUN_DAY, "10:15") else []))
    r = s.stream("matching")
    for o in seen:
        got = released_use(uses, o)
        o["got"], o["driven"], o["had"] = got, got["carrier"] if got else "", o["use"]["carrier"] if o["use"] else ""
        o["flags"] = set() if got is o["use"] else {"swap"}
        store.execute("INSERT INTO notices VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            o["id"], o["town"], o["ref"], o["plate"], s.stamp(o["at"]), o["cents"], o["lower"],
            "" if o["town"] == "tilburg" else s.day(o["dated"]), s.day(o["came"]), got["id"] if got else "", o["driven"],
            s.day(o["came"])))
        o["tags"] = []
        if "swap" in o["flags"]:
            o["tags"] = ["swap-record"] + (["rerun-before"] if o["came"] < RERUN_DAY else [])
        elif o["came"] >= RERUN_DAY:
            o["tags"] = ["rerun-after"]
        s.mark(o["id"], *o["tags"])
        s.log("park-notices", "pn-1", o["received"], "INFO", "intake", "notice received notice=%s town=%s ref=%s plate=%s" % (
            o["id"], o["town"], o["ref"], o["plate"]))
    for day in range(-13, 0):
        ms, today = s.at(day, "21:00"), [o for o in seen if o["came"] == day]
        for o in today:
            ms += r.between(5, 40)
            got = o["got"]
            lines = ["swap-line"] if "swap" in o["flags"] else []
            lines += ["rerun-before"] if lines and day < RERUN_DAY else ["rerun-after"] if not lines and day >= RERUN_DAY else []
            s.log("park-notices", "pn-1", ms, "INFO", "match", "notice matched notice=%s plate=%s at=%s use=%s carrier=%s" % (
                o["id"], o["plate"], s.stamp(o["at"]), got["id"] if got else "none", o["driven"] or "none"), *lines)
        if day >= RERUN_DAY:
            s.log("park-notices", "pn-1", ms + 60, "INFO", "match",
                  "evening run day=%s matched=%d older=0" % (s.day(day), len(today)), "rerun-after")
    store.commit()


def charges(s, vans, seen):
    """The charges as the released run made them, billed on Mondays."""
    store, r = s.store(SW, "park_recharge"), s.stream("charges")
    store.executemany("INSERT INTO vans VALUES (?, ?)", sorted(vans.items()))
    ident = r.between(51000, 56000)
    mondays = [day for day in range(FIRST, 1) if weekday(day) == 0]
    for o in seen:
        home, made = vans[o["plate"]], o["came"] + 1
        store.execute("INSERT INTO fines VALUES (?, ?, ?, ?, ?, ?, ?)", (
            o["id"], o["town"], o["plate"], s.stamp(o["at"]), o["cents"], s.day(o["came"]), o["driven"]))
        o["account"] = home or o["driven"] or "company"
        o["due"] = o["had"] or home or "company"
        if home and o["had"] and home != o["had"]:
            o["flags"].add("lender")
        who = [flag for flag in ("swap", "lender") if flag in o["flags"]]
        s.log("park-recharge", "rc-1", s.at(o["came"], "21:30") + r.between(0, 60000), "INFO", "feed",
              "notice taken over notice=%s plate=%s driven_by=%s" % (o["id"], o["plate"], o["driven"] or "none"),
              *[flag + "-line" for flag in who] + (["lender-feed"] if "lender" in who else []))
        ident += 1
        o["charge"], o["made"] = "PC-%d" % ident, made
        o["fee"] = 0 if o["account"] == "company" else FEE
        billed = next((m for m in mondays if m >= made), None)
        o["billed"] = billed
        store.execute("INSERT INTO charges VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            o["charge"], o["id"], o["account"], o["cents"], o["fee"], s.day(made), "open" if billed is None else "billed",
            None if billed is None else s.day(billed)))
        bad = o["account"] != o["due"]
        # the night run is at 02:00: on the day of a release it is still before it
        early = ["stmt-before"] if made <= STATEMENT_DAY else []
        early += ["rerun-before"] if "swap" in o["flags"] and made <= RERUN_DAY else []
        tags = []
        if bad:
            tags = ["swap-record" if "swap" in o["flags"] else "lender-record"] + early
        elif made > STATEMENT_DAY:
            tags = ["stmt-after"]
        o["charge_tags"] = tags
        o["wrong_line"] = ("swap-line" if "swap" in o["flags"] else "lender-line") if bad else None
        s.mark(o["charge"], *tags)
        if "lender" in o["flags"]:
            s.mark(o["id"], "lender-record")
        if bad and made <= STATEMENT_DAY:
            s.mark(o["id"], "stmt-before")
        lines = [t for t in tags if not t.endswith("-record")] + ([o["wrong_line"]] if bad else [])
        s.log("park-recharge", "rc-1", s.at(made, "02:00") + r.between(300, 9000), "INFO", "charge",
              "charge made charge=%s fine=%s carrier=%s cents=%d fee=%d" % (o["charge"], o["id"], o["account"], o["cents"],
                                                                          o["fee"]), *lines)
    for monday in mondays:
        mine = [o for o in seen if o["billed"] == monday]
        ms = s.at(monday, "07:00") + r.between(300, 3000)
        for o in mine:
            ms += r.between(3, 20)
            s.log("park-recharge", "rc-1", ms, "INFO", "bill", "charge billed charge=%s carrier=%s" % (o["charge"], o["account"]))
        if monday >= STATEMENT_DAY:
            for carrier in sorted({o["account"] for o in mine}):
                part = [o for o in mine if o["account"] == carrier]
                s.log("park-recharge", "rc-1", ms + 50, "INFO", "bill", "statement line carrier=%s charges=%d cents=%d" % (
                    carrier, len(part), sum(o["cents"] + o["fee"] for o in part)), "stmt-after")
    store.commit()


def payments(s, seen):
    store, r = s.store(SW, "park_pay"), s.stream("payments")
    ident, sent = r.between(61000, 66000), {}
    for o in seen:
        made = o["came"] + 1
        goes = next_on(made, (1, 3))
        dated = o["came"] if o["town"] == "tilburg" else o["dated"]
        paid = o["lower"] if goes <= o["came"] + 14 else o["cents"]
        o["owed"] = o["lower"] if goes <= dated + 14 else o["cents"]
        ident += 1
        o["payment"], o["pay_made"], o["paid"], o["pay_sent"] = "PY-%d" % ident, made, paid, goes if goes < 0 else None
        if paid != o["owed"]:
            o["flags"].add("pay")
            s.mark(o["payment"], "pay-record")
            s.mark(o["id"], "pay-record")
        store.execute("INSERT INTO payables VALUES (?, ?, ?, ?, ?, ?)", (
            o["id"], o["town"], o["cents"], o["lower"], "" if o["town"] == "tilburg" else s.day(o["dated"]), s.day(o["came"])))
        store.execute("INSERT INTO payments VALUES (?, ?, ?, 'fine', ?, ?, ?)", (
            o["payment"], o["id"], paid, "open" if goes >= 0 else "sent", s.day(made), s.day(goes) if goes < 0 else None))
        s.log("park-pay", "py-1", s.at(made, "02:20") + r.between(300, 9000), "INFO", "pay",
              "payment made payment=%s notice=%s town=%s cents=%d" % (o["payment"], o["id"], o["town"], paid),
              *(["pay-line"] if paid != o["owed"] else []))
        if goes < 0:
            sent.setdefault(goes, []).append(paid)
    for day, many in sorted(sent.items()):
        s.log("park-pay", "py-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
              "transfer sent payments=%d cents=%d" % (len(many), sum(many)))
    store.commit()


def covers(permit, o, s, rule):
    day, clock = s.day(o["day"]), s.stamp(o["at"])[11:16]
    start = permit["from"] if rule == "released" else max(permit["from"], permit["decided"] or permit["from"])
    return (permit["state"] == "granted" and permit["town"] == o["town"] and permit["plate"] == o["plate"]
            and start <= o["day"] <= permit["to"] and permit["open"] <= clock <= permit["close"])


def permits(s, seen):
    """The permits, and what the released run objected to."""
    r, found = s.stream("permits"), []

    def add(o, state, first, last, decided, entered, open_at="06:00", close_at="19:00", town=None):
        found.append({"town": town or o["town"], "plate": o["plate"], "from": first, "to": last, "open": open_at,
                      "close": close_at, "state": state, "decided": decided, "entered": entered})

    allowed = ("utrecht", "breda", "nijmegen")
    used = set()

    def pick(test, many, label):
        rows = [o for o in seen if o["plate"] not in used and test(o)]
        if len(rows) < many:
            raise LookupError(label)
        chosen = r.sample(rows, many)
        chosen = list({o["plate"]: o for o in chosen}.values())
        used.update(o["plate"] for o in chosen)
        return chosen

    inside = lambda o: "06:00" <= s.stamp(o["at"])[11:16] <= "19:00"
    # Utrecht is behind: decided after the day the van stood there
    behind = lambda o: o["town"] == "utrecht" and -13 <= o["day"] <= -3 and o["use"] and inside(o) and not o["flags"]
    # two of them came in since the last objections went out
    for o in pick(lambda o: behind(o) and o["came"] >= -2, 1, "behind, late") + pick(behind, 6, "behind"):
        first = o["day"] - r.between(2, 5)
        add(o, "granted", first, first + 24, o["day"] + 1, o["day"] + 1)
    # decided in time
    for n, o in enumerate(pick(lambda o: o["town"] in allowed and inside(o) and -30 <= o["day"] <= -2, 18, "in time")):
        first = o["day"] - r.between(2, 9)
        decided = first - r.between(1, 6)
        add(o, "granted", first, first + r.between(14, 25), decided, first + 2 if n % 6 == 0 else decided + r.between(0, 1))
    # nothing to object to with these: outside the window, refused, not decided, another town
    for o in pick(lambda o: o["town"] in allowed and "11:00" < s.stamp(o["at"])[11:16] < "19:00" and o["day"] >= -25, 4, "window"):
        add(o, "granted", o["day"] - 5, o["day"] + 14, o["day"] - 8, o["day"] - 8, "06:00", "11:00")
    for o in pick(lambda o: o["town"] in allowed and inside(o) and o["day"] >= -25, 3, "refused"):
        add(o, "refused", o["day"] - 5, o["day"] + 14, o["day"] - 8, o["day"] - 8)
    for o in pick(lambda o: o["town"] == "utrecht" and inside(o) and o["day"] >= -12, 2, "asked"):
        add(o, "asked", o["day"] - 3, o["day"] + 20, None, o["day"] - 3)
    found.sort(key=lambda p: (p["entered"], p["plate"], p["town"], p["from"]))
    store = s.store(CO, "park_permits")
    ident = r.between(7100, 7900)
    for p in found:
        ident += 1
        p["id"] = "PV-%d" % ident
        store.execute("INSERT INTO permits VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            p["id"], p["town"], p["plate"], s.day(p["from"]), s.day(p["to"]), p["open"], p["close"], p["state"],
            None if p["decided"] is None else s.day(p["decided"]), s.day(min(p["entered"], 0))))
    contest = r.between(4100, 4900)
    for o in seen:
        store.execute("INSERT INTO seen VALUES (?, ?, ?, ?, ?)", (o["id"], o["town"], o["plate"], s.stamp(o["at"]), s.day(o["came"])))
        known = [p for p in found if p["entered"] <= o["came"]]
        hit = next((p for p in known if covers(p, o, s, "released")), None)
        o["contest"], o["contest_due"] = None, any(covers(p, o, s, "right") for p in known)
        store.execute("INSERT INTO checks VALUES (?, ?, ?)", (o["id"], hit["id"] if hit else "", s.day(o["came"])))
        if not hit:
            continue
        contest += 1
        goes = next_on(o["came"] + 1, (2,))
        o["contest"], o["permit"], o["contest_sent"] = "PK-%d" % contest, hit, goes if goes < 0 else None
        store.execute("INSERT INTO contests VALUES (?, ?, ?, ?, ?, ?)", (
            o["contest"], o["id"], hit["id"], "open" if goes >= 0 else "sent", s.day(o["came"]), s.day(goes) if goes < 0 else None))
        tags = []
        if not o["contest_due"]:
            o["flags"].add("granted")
            tags = ["granted-record"]
            for ident_ in (o["contest"], hit["id"], o["id"]):
                s.mark(ident_, *tags)
        s.log("park-permits", "pp-1", s.at(o["came"], "22:00") + r.between(300, 9000), "INFO", "check",
              "objection made contest=%s notice=%s permit=%s" % (o["contest"], o["id"], hit["id"]),
              *(["granted-line"] if tags else []))
    for day in range(FIRST, 0):
        for o in [x for x in seen if x["contest"] and x["contest_sent"] == day]:
            s.log("park-permits", "pp-1", s.at(day, "06:00") + r.between(300, 9000), "INFO", "send",
                  "objection sent contest=%s" % o["contest"],
                  *(["granted-line", "granted-sent"] if "granted" in o["flags"] else []))
    store.commit()


def decisions(s, seen):
    """The answers of the towns, as they come in to the books."""
    r, found = s.stream("decisions"), []
    answered = [o for o in seen if o["contest"] and o["contest_due"] and o["contest_sent"] is not None and not o["flags"]]
    waiting = {o["id"] for o in [a for a in answered if a["account"] != "company" and a["got"]][:2]}  # no word yet
    for o in answered:
        if o["id"] not in waiting:
            came = o["contest_sent"] + r.between(5, 8)
            if came <= -1:
                found.append((came, o, "withdrawn", 0))
    taken = {o["id"] for _, o, _, _ in found}
    clean = [o for o in seen if not o["flags"] and not o["contest"] and o["account"] != "company" and o["id"] not in taken]
    low = r.sample([o for o in clean if o["made"] <= -3 and o["came"] >= -16], 9)
    for n, o in enumerate(low):
        came = r.between(max(REDUCE_DAY, o["made"] + 1), -1) if n > 2 else max(REDUCE_DAY, o["made"] + 1)
        found.append((came, o, "reduced", o["cents"] - r.pick((2000, 3000, 4500))))
    taken |= {o["id"] for o in low}
    for o in r.sample([o for o in clean if o["id"] not in taken and o["made"] <= -5], 8):
        found.append((r.between(o["made"] + 1, -1), o, "withdrawn", 0))
    found.sort(key=lambda d: (d[0], d[1]["id"]))
    ident, rows = r.between(8100, 8800), []
    for came, o, kind, cents in found:
        ident += 1
        o["decision"] = {"id": "PD-%d" % ident, "came": came, "kind": kind, "cents": cents}
        if kind == "reduced":
            o["flags"].add("partial")
        rows.append(o)
    return rows


def books(s, seen, decided):
    store, r = s.store(LS, "park_books"), s.stream("books")
    entries, number_ = [], r.between(71000, 75000)

    def add(account, kind, o, ref, cents, day, *tags):
        nonlocal number_
        number_ += 1
        ident = "PE-%d" % number_
        store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, NULL)", (ident, account, kind, o["id"], ref, cents,
                                                                               s.day(day)))
        entries.append((account, cents, day))
        s.mark(ident, *[t for t in tags if t.endswith(("-record", "-before"))])
        s.log("park-books", "bk-1", s.at(day, "03:10") + r.between(300, 9000), "INFO", "book",
              "entry booked entry=%s account=%s kind=%s notice=%s cents=%d" % (ident, account, kind, o["id"], cents),
              *[t for t in tags if not t.endswith("-record")])
        return ident

    for day in range(FIRST, 1):
        for o in [x for x in decided if x["decision"]["came"] + 1 == day]:
            d, held = o["decision"], o["cents"] + o["fee"]
            bad = d["kind"] == "reduced"
            ident = add(o["account"], "decision", o, d["id"], -held, day, *(["partial-record", "partial-line"] if bad else []))
            if bad:
                s.mark(d["id"], "partial-record")
                s.mark(o["id"], "partial-record")
        for o in [x for x in seen if x["made"] == day]:
            tags = o["charge_tags"] + ([o["wrong_line"]] if o["wrong_line"] else [])
            add(o["account"], "fine", o, o["charge"], o["cents"], day, *tags)
            if o["fee"]:
                add(o["account"], "fee", o, o["charge"], o["fee"], day, *tags)
    for o in seen:
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?)", (
            o["charge"], o["id"], o["account"], o["cents"], o["fee"], s.day(o["made"])))
    for o in decided:
        d = o["decision"]
        store.execute("INSERT INTO decisions VALUES (?, ?, ?, ?, ?)", (d["id"], o["id"], d["kind"], d["cents"], s.day(d["came"])))
        s.log("park-books", "bk-1", s.at(d["came"], "14:00") + r.between(0, 9000), "INFO", "intake",
              "decision received decision=%s notice=%s kind=%s cents=%d" % (d["id"], o["id"], d["kind"], d["cents"]),
              *(["partial-line", "partial-received"] if d["kind"] == "reduced" else []))
    for monday in [day for day in range(FIRST + 7, 0) if weekday(day) == 0]:
        for account in CARRIERS + ("company",):
            cents = [c for a, c, day in entries if a == account and monday - 7 <= day < monday]
            if cents:
                ident = "PS-%s-%s" % (account, s.day(monday - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, account, s.day(monday - 7), sum(cents),
                                                                              s.day(monday)))
                s.log("park-books", "bk-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, sum(cents)))
    store.commit()


def zones(s, vans, uses):
    """Passes of the zones. No borrowed van has been in one yet."""
    store, r = s.store(SW, "park_zones"), s.stream("zones")
    store.executemany("INSERT INTO vans VALUES (?, ?)", sorted(vans.items()))
    ident, charge = r.between(2100, 2900), r.between(3100, 3900)
    for use in uses:
        if use["town"] not in ("breda", "tilburg") or use["day"] < -20 or use["kind"] == "borrowed" or use["swap"] \
                or not r.chance(0.3):
            continue
        ident, charge = ident + 1, charge + 1
        store.execute("INSERT INTO passes VALUES (?, ?, ?, ?, 650, ?)", (
            "PS-%d" % ident, use["plate"], use["town"], s.day(use["day"]), use["carrier"]))
        carrier = vans[use["plate"]] or use["carrier"]
        store.execute("INSERT INTO charges VALUES (?, ?, ?, 650, ?)", ("PZ-%d" % charge, "PS-%d" % ident, carrier,
                                                                     s.day(use["day"] + 1)))
        s.log("park-zones", "zn-1", s.at(use["day"] + 1, "02:40") + r.between(300, 9000), "INFO", "charge",
              "pass charged charge=PZ-%d pass=PS-%d carrier=%s cents=650" % (charge, ident, carrier))
    store.commit()


def lease(s, vans, uses):
    store, r = s.store(LS, "park_lease"), s.stream("lease")
    prices = {plate: r.pick((4200, 4600, 5100)) for plate in vans}
    store.executemany("INSERT INTO vans VALUES (?, ?, ?)", [(p, c, prices[p]) for p, c in sorted(vans.items())])
    days = {}
    for use in uses:
        for plate in [use["plate"]] + ([use["spare"]] if use["swap"] else []):
            days.setdefault((use["day"], plate), use["carrier"])
    ident = r.between(9100, 9800)
    for (day, plate), carrier in sorted(days.items()):
        store.execute("INSERT INTO days VALUES (?, ?, ?)", (plate, s.day(day), carrier))
        if vans[plate]:
            ident += 1
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)", ("PL-%d" % ident, vans[plate], plate, s.day(day),
                                                                       prices[plate]))
            if day >= -14:
                s.log("park-lease", "ls-1", s.at(day + 1, "03:30") + r.between(300, 9000), "INFO", "lease",
                      "lease booked entry=PL-%d plate=%s account=%s cents=%d" % (ident, plate, vans[plate], prices[plate]))
    store.commit()


def background(s):
    hosts = (("pn-1", "park-notices"), ("pp-1", "park-permits"), ("rc-1", "park-recharge"), ("py-1", "park-pay"),
             ("zn-1", "park-zones"), ("bk-1", "park-books"), ("ls-1", "park-lease"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 7):
                s.log(job, host, s.at(day) + tick * MINUTE + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 14)):
            s.log("park-notices", "pn-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "vans",
                  "handheld answers slowly seconds=%d" % r.between(5, 90))
        for _ in range(r.between(3, 9)):
            s.log("park-books", "bk-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "intake",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def cap(name):
    return name.capitalize()


def complaints(s, vans, uses, seen):
    """The numbered list of HB-2750: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()

    def pick(test, only=None):
        flags = set() if only is None else {only}
        found = next(o for o in seen if o["id"] not in used and o["flags"] == flags and test(o))
        used.add(found["id"])
        return found

    when = lambda o: "%s at %s" % (s.day(o["day"]), s.stamp(o["at"])[11:16])
    name = lambda o: "%s (%s %s)" % (o["id"], cap(o["town"]), o["ref"])
    open_ = lambda o: o["billed"] is None
    decided = lambda o: o.get("decision")
    calm = lambda o: not decided(o) and not o["contest"]
    lines = []

    o = pick(lambda o: o["use"] and o["account"] == "company" and calm(o), "swap")
    lines.append(("Finance: %s, van %s on %s, is booked as our own cost. Was there really nobody on that van?" % (
        name(o), o["plate"], when(o)), "swap"))
    o = pick(lambda o: vans[o["plate"]] and o["had"] and calm(o) and o["billed"] is not None, "lender")
    lines.append(("%s is charged for %s on %s. It is their van, but they say none of their people was in %s." % (
        cap(o["account"]), name(o), o["plate"], cap(o["town"])), "lender"))
    o = pick(lambda o: o["town"] == "arnhem" and o["pay_sent"] is not None, "pay")
    lines.append(("Arnhem has sent a reminder for %s: we paid %s and they want the rest." % (name(o), euro(o["paid"])), "pay"))
    o = pick(lambda o: not o["use"] and vans[o["plate"]] and not 6 <= (o["at"] // HOUR) % 24 < 20 and calm(o))
    lines.append(("%s asks why they pay %s. It was %s, long after their people had gone home." % (
        cap(o["account"]), name(o), s.stamp(o["at"])[11:16]), None))
    o = pick(lambda o: decided(o) and o["decision"]["kind"] == "reduced", "partial")
    lines.append(("Finance: %s lowered %s to %s. On the account of %s the whole amount went off again." % (
        cap(o["town"]), name(o), euro(o["decision"]["cents"]), cap(o["account"])), "partial"))
    o = pick(lambda o: o["contest"] and o["contest_sent"] is not None and not decided(o), "granted")
    lines.append(("Utrecht turned down what we sent in about %s: they say there was no permit for %s on %s." % (
        name(o), o["plate"], s.day(o["day"])), "granted"))
    o = pick(lambda o: o["use"] and o["account"] != "company" and calm(o) and not o["use"]["swap"])
    lines.append(("%s: we took %s off the statement of %s for %s, and we paid the town %s. Please explain the rest." % (
        cap(o["account"]), euro(o["cents"]), cap(o["account"]), name(o), euro(o["paid"])), None))
    o = pick(lambda o: not o["use"] and o["account"] != "company" and vans[o["plate"]] == "" and calm(o), "swap")
    lines.append(("%s is charged for %s on van %s at %s. Their driver says he only got that van later in the day." % (
        cap(o["account"]), name(o), o["plate"], s.stamp(o["at"])[11:16]), "swap"))
    lender = pick(lambda o: vans[o["plate"]] and o["had"] and calm(o) and o["billed"] is None, "lender")
    lines.append(("%s says their driver found a ticket under the wiper on %s, %s, and they see nothing of it on their account." % (
        cap(lender["had"]), when(lender), name(lender)), "lender"))
    o = pick(lambda o: o["fee"] and calm(o) and o["use"] and o["billed"] is not None)
    lines.append(("%s: %s says %s more than the fine on %s. What is that?" % (
        cap(o["account"]), "their statement", euro(o["fee"]), name(o)), None))
    o = pick(lambda o: o["town"] == "arnhem" and o["pay_sent"] is None, "pay")
    lines.append(("Finance: the Arnhem payment for %s that waits for the next transfer is %s. The letter is dated %s. Is that "
                  "enough?" % (name(o), euro(o["paid"]), s.day(o["dated"])), "pay"))
    o = pick(lambda o: o["contest"] and o["contest_sent"] is None and not decided(o), "granted")
    lines.append(("The desk: what goes to Utrecht on Wednesday about %s rests on a permit that was decided after %s. Is that "
                  "right?" % (name(o), s.day(o["day"])), "granted"))
    o = pick(lambda o: o["contest"] and o["contest_sent"] is not None and o["use"] and not decided(o) and o["account"] != "company")
    lines.append(("%s: you objected to %s for us and still charge us for it. Which is it?" % (cap(o["account"]), name(o)), None))
    o = pick(lambda o: decided(o) and o["decision"]["kind"] == "reduced", "partial")
    lines.append(("Finance: the books have nothing left of %s, and the town still keeps %s of it." % (
        name(o), euro(o["decision"]["cents"])), "partial"))
    o = pick(lambda o: o["use"] and o["account"] == "company" and calm(o), "swap")
    lines.append(("Finance: we bear %s ourselves. Van %s, %s. A round says it was out in that van." % (
        name(o), o["plate"], when(o)), "swap"))
    o = pick(lambda o: vans[o["plate"]] and o["had"] and calm(o), "lender")
    lines.append(("%s is charged for %s. They had lent %s out that day." % (cap(o["account"]), name(o), o["plate"]), "lender"))
    o = pick(lambda o: o["town"] == "arnhem" and o["pay_sent"] is not None, "pay")
    lines.append(("Arnhem again: %s, %s paid, and a second letter about it." % (name(o), euro(o["paid"])), "pay"))
    o = pick(lambda o: o["contest"] and not decided(o), "granted")
    lines.append(("The desk: we object to %s. The permit for %s came in the post after the van was fined, I think." % (
        name(o), o["plate"]), "granted"))
    o = pick(lambda o: decided(o) and o["decision"]["kind"] == "reduced", "partial")
    lines.append(("Finance: %s was lowered and %s got all of it back, also what the town did not give up." % (
        name(o), cap(o["account"])), "partial"))
    flagged = {(o["plate"], o["day"]) for o in seen if o["flags"]}
    use = next(u for u in uses if u["kind"] == "borrowed" and u["day"] <= -1 and (u["plate"], u["day"]) not in flagged)
    lines.append(("%s asks why they pay the lease of %s for %s, when a round of %s had it." % (
        cap(vans[use["plate"]]), use["plate"], s.day(use["day"]), cap(use["carrier"])), None))
    return lines


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2750, "bug", "open", s.at(-3, "11:20"), "Complaints about parking fines",
             "Carriers, finance and the desk. One list, so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "14:05"), "This is the new statement of Monday (park-recharge 1.2.0), one line per "
               "carrier. Since then the carriers get things on it that are not theirs."),
              ("Femke de Boer", s.at(-2, "09:30"), "I would look at the evening run. Since park-notices 1.2.0 it takes older "
               "notices again, and I bet it moves them to another van."),
              ("Sanne de Wit", s.at(-1, "16:40"), "20 now. They are not all the same thing if you ask me, and some may be as "
               "it should be. People want an answer, so I would like to know for each what it was.")], links=(2756,))
    s.ticket(2751, "task", "done", s.at(-17, "10:00"), "A spare van to the kerb when one breaks down",
             "The roadside service brings a spare to the kerb instead of towing the whole round home.",
             [("Mirela Dobre", s.at(-10, "08:45"), "Starts Wednesday. The desk changes the van of the round in the app as it "
               "always did. The broken one stays where it is until it is fetched, that is the roadside's and our cost.")])
    s.ticket(2752, "task", "done", s.at(-19, "13:30"), "Carriers can borrow each other's vans",
             "A carrier that is short takes a van of another for the day.",
             [("Noor Haddou", s.at(-9, "09:10"), "Live since this week. The register stays as it is, a van keeps its carrier. "
               "Who drives pays for what happens on the road, and the lease stays where the contract is.")])
    s.ticket(2753, "task", "done", s.at(-24, "09:50"), "Arnhem sends its notices another way",
             "Arnhem has a new firm for its post. They write a notice when they see the van, as before, but they post them "
             "in one go, every week or two.",
             [("Sander Kuipers", s.at(-20, "17:00"), "Nothing to do on our side, they look the same as before.")])
    s.ticket(2754, "task", "done", s.at(-21, "15:20"), "Utrecht permits take weeks",
             "Utrecht is behind with permits. We can ask at any time, and they decide when they get to it.",
             [("Femke de Boer", s.at(-20, "10:10"), "And the town does not backdate any more: the letter says from the date "
               "of the decision.")])
    s.ticket(2755, "task", "done", s.at(-15, "11:40"), "Towns can lower a fine",
             "From this month a town may lower a fine when we object, instead of dropping it or leaving it.",
             [("Noor Haddou", s.at(-9, "16:20"), "The answers come in the same way as before, with what is left of the fine.")])
    s.ticket(2756, "task", "done", s.on("2026-02-27T10:00"), "Carriers want one line a week",
             "A statement with every charge on a line of its own is too long.",
             [("Sander Kuipers", s.on("2026-03-04T11:00"), "One line per carrier with the sum. The charges do not change.")])
    s.ticket(2757, "task", "open", s.at(-6, "14:15"), "Clean air zone in the south, more rounds there",
             "From %s the rounds of Breda and Tilburg borrow vans from each other as the others do, and they drive into the "
             "zone with them." % s.day(4),
             [("Noor Haddou", s.at(-2, "10:30"), "The passes are bought per plate. They are charged on as fines are, to who had the van.")],
             links=(2752,))
    s.ticket(2758, "task", "open", s.at(-6, "11:30"), "Fines for the quarterly figures",
             "On %s I take who had each van, what we object to, what is paid to the towns, the charges and the accounts out of "
             "the stores, as they stand then. Whatever is off by then ends up in the figures." % s.day(5))
    s.ticket(2759, "bug", "done", s.on("2026-02-05T09:15"), "Two lines for one round on the planning screen",
             "When the desk puts a wrong pick right, the round shows up with both vans, and both get its fines. And a van that "
             "is fined at night at its carrier's yard ends up as our cost.",
             [("Mirela Dobre", s.on("2026-02-09T10:30"), "A round keeps one van for the day. A change is the desk putting a pick "
               "right before the van leaves, so it can simply be the one line."),
              ("Sander Kuipers", s.on("2026-02-13T12:00"), "The night ones go to the carrier of the van now.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags, clock="10:15"):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, clock), version, repo, subject, by, *tags)

    out("park-notices", CO, "1.0.0", "notices: who had the van", "Mirela Dobre", -58, -57)
    out("park-permits", CO, "1.0.0", "permits: check the fines against them", "Mirela Dobre", -58, -56)
    out("park-recharge", SW, "1.0.0", "recharge: fines go on to the carriers", "Sander Kuipers", -55, -54)
    out("park-pay", SW, "1.0.0", "pay: the fines to the towns", "Sander Kuipers", -55, -53)
    out("park-books", LS, "1.0.0", "books: the fines per account", "Noor Haddou", -54, -52)
    out("park-lease", LS, "1.0.0", "lease: the vans by the day", "Noor Haddou", -52, -50)
    out("park-zones", SW, "1.0.0", ZONES, "Sander Kuipers", -48, -46)
    out("park-notices", CO, "1.1.0", LINE, "Mirela Dobre", -32, -31)
    out("park-permits", CO, "1.1.0", PERIOD, "Mirela Dobre", -30, -28)
    out("park-recharge", SW, "1.1.0", YARD, "Sander Kuipers", -28, -27)
    out("park-pay", SW, "1.1.0", DATE, "Sander Kuipers", -25, -24)
    out("park-books", LS, "1.1.0", BACK, "Noor Haddou", -21, -20)
    out("park-notices", CO, "1.2.0", RERUN, "Mirela Dobre", -8, RERUN_DAY, "rerun-deploy")
    out("park-recharge", SW, "1.2.0", STATEMENT, "Sander Kuipers", -7, STATEMENT_DAY, "stmt-deploy", clock="06:30")


def build(s):
    vans = register(s)
    uses = rounds(s, vans)
    seen = offences(s, vans, uses)
    van_lines(s, uses)
    notices(s, vans, uses, seen)
    charges(s, vans, seen)
    payments(s, seen)
    permits(s, seen)
    decided = decisions(s, seen)
    books(s, seen, decided)
    zones(s, vans, uses)
    lease(s, vans, uses)
    background(s)
    s.sheet("swaps", "use,old,at\n" + "".join("%s,%s,%s\n" % (u["id"], u["plate"], s.stamp(u["swap"]))
                                              for u in sorted(uses, key=lambda u: u["id"]) if u["swap"]))
    lines = complaints(s, vans, uses, seen)
    tracker(s, lines)
    releases(s)
    first = lambda flag, key: min(key(o) for o in seen if flag in o["flags"])
    days = lambda *found: tuple(s.day(day) for day in sorted(set(found)))
    s.fault("swap", (CO, LINE, [_VANS]), days(SWAP_DAY, first("swap", lambda o: o["came"]), first("swap", lambda o: o["made"])),
            ("swap-line", "swap-record"))
    s.fault("lender", (SW, YARD, [_CHARGE]), days(first("lender", lambda o: o["day"]), first("lender", lambda o: o["made"])),
            ("lender-line", "lender-record"))
    s.fault("pay", (SW, DATE, [_RUN]), days(first("pay", lambda o: o["pay_made"])),
            ("pay-line", "pay-record"))
    s.fault("granted", (CO, PERIOD, [_CHECK]), days(first("granted", lambda o: o["day"]), first("granted", lambda o: o["came"])),
            ("granted-line", "granted-record"))
    s.fault("partial", (LS, BACK, [_BOOK]), days(first("partial", lambda o: o["decision"]["came"]),
                                                   first("partial", lambda o: o["decision"]["came"] + 1)),
            ("partial-line", "partial-record"))
    s.lead("statement", "release 1.2.0 of park-recharge, one statement line per carrier", r"statement|park-recharge|2756",
           ["stmt-before", "stmt-after", "stmt-deploy"])
    s.lead("rerun", "release 1.2.0 of park-notices, the evening run takes older notices too", r"park-notices|evening run",
           ["rerun-before", "rerun-after", "rerun-deploy"])
    s.neighbour(SW, ZONES)
    for n, (_, behind) in enumerate(lines, 1):
        s.report(n, behind)


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_DATE = "the date on a town's letter: the notice is right as it was written"
_STOOD = "when the van stood there, weeks before anything was done wrong with it"
_CAME = "the day the letter reached us, and the copies made of it: all right"
_BILLED = "the Monday the charge went on a statement, after it had been made wrong"
NOT_SINCE = {
    "swap": {-39: "a day of lease of the same van, which is right", -8: _DATE, -4: _BILLED},
    "lender": {-7: _DATE, -6: _CAME, -4: _BILLED},
    "pay": {-30: _STOOD, -27: _DATE, -10: _CAME, -8: "the transfer that took an amount that was already short"},
    "granted": {-17: "the first day of a permit's period, which says nothing was wrong yet", -15: "as day -17, another seed",
                -12: "the town's decision and the desk typing it in, both right", -11: _DATE, -10: "as day -12, another seed",
                -9: "the Wednesday an objection that was already made went out", -2: "as day -9, another seed"},
    "partial": {-23: _STOOD, -21: _DATE, -20: _DATE, -18: _DATE, -16: _CAME, -13: _CAME},
}

_CO, _LS, _REC = "../checkout-api", "../ledger-service", "../records"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^\+")]


_PN, _PR, _PY = "checkout-api/park_notices", "settlement-worker/park_recharge", "settlement-worker/park_pay"
_PP, _PB = "checkout-api/park_permits", "ledger-service/park_books"
TRAIL = [
    ("../bin/tkt show HB-2750", r"(?s)linked: (?P<lines>HB-\d+).*^1\. Finance: (?P<a>PN-\d+).*^2\. \w+ is charged for (?P<b>PN-\d+)"
     r".*^3\. Arnhem has sent a reminder for (?P<c>PN-\d+).*^5\. Finance: \w+ lowered (?P<e>PN-\d+).*^6\. .*about "
     r"(?P<f>PN-\d+)"),
    ("../bin/tkt show {lines}", r"one line per carrier|One line per carrier"),
    ("../bin/tkt search spare kerb", r"(?P<spare>HB-\d+)"),
    ("../bin/tkt show {spare}", r"as it\s+always did"),
    ("../bin/tkt search borrow vans", r"(?P<borrow>HB-\d+)"),
    ("../bin/tkt search register stays drives", r"(?P<lend>HB-\d+)"),
    ("../bin/tkt search Arnhem post", r"(?P<post>HB-\d+)"),
    ("../bin/tkt search Utrecht permits", r"(?P<late>HB-\d+)"),
    ("../bin/tkt search lower fine", r"(?P<low>HB-\d+)"),
    ("../bin/tkt search quarterly figures", r"(?P<figures>HB-\d+)"),
    ("cat %s/docs/park_notices.md" % _CO, r"## Putting a line or a notice right"),
    (_ask(_PN, "SELECT plate, substr(at, 1, 10) FROM notices WHERE id = '{a}'"), r"^(?P<van>[\w-]+)\|(?P<day>[\d-]+)"),
    ("../bin/logs park-notices --since {day} --grep 'from={van}' --limit 5", r"van changed use=(?P<use>PU-\d+) round=(?P<round>RD-\d+)"),
    (_ask(_PN, "SELECT plate, carrier FROM uses WHERE id = '{use}'"), r"^(?P<new>[\w-]+)\|(?P<carrier>\w+)"),
    ("../bin/logs park-notices --since {day} --grep 'stood round={round} plate={new}' --limit 3", r"plate="),
    (_ask(_PN, "SELECT id, carrier FROM notices WHERE plate = '{new}' ORDER BY at DESC"), r"^PN-"),
    ("cat %s/checkout_api/park_notices/vans.py" % _CO, r"UPDATE uses SET plate"),
] + _by(_CO, "checkout_api/park_notices/vans.py", LINE, "line") + [
    ("cat docs/park_recharge.md", r"## Putting a charge right"),
    (_ask(_PR, "SELECT plate, driven_by FROM fines WHERE id = '{b}'"), r"^(?P<lent>[\w-]+)\|(?P<had>\w+)"),
    (_ask(_PR, "SELECT carrier FROM vans WHERE plate = '{lent}'"), r"^\w+"),
    (_ask(_PR, "SELECT id, carrier, state FROM charges WHERE fine = '{b}'"), r"^(?P<charge>PC-\d+)\|"),
    ("../bin/logs park-recharge --grep {charge} --limit 5", r"charge made charge="),
] + _by(".", "settlement_worker/park_recharge/charge.py", YARD, "yard") + [
    ("cat docs/park_pay.md", r"of the date on its"),
    (_ask(_PY, "SELECT dated, came_on FROM payables WHERE notice = '{c}'"), r"^[\d-]+\|"),
    (_ask(_PY, "SELECT id, cents, state FROM payments WHERE notice = '{c}'"), r"^(?P<pay>PY-\d+)\|"),
    ("../bin/logs park-pay --grep {pay} --limit 3", r"payment made"),
] + _by(".", "settlement_worker/park_pay/run.py", DATE, "date") + [
    ("cat %s/docs/park_permits.md" % _CO, r"from the town's decision"),
    (_ask(_PP, "SELECT permit, id FROM contests WHERE notice = '{f}'"), r"^(?P<permit>PV-\d+)\|(?P<contest>PK-\d+)"),
    (_ask(_PP, "SELECT from_day, decided_on FROM permits WHERE id = '{permit}'"), r"^[\d-]+\|"),
    ("../bin/logs park-permits --grep {contest} --limit 3", r"objection made"),
] + _by(_CO, "checkout_api/park_permits/check.py", PERIOD, "period") + [
    ("cat %s/docs/park_books.md" % _LS, r"## Putting an entry right"),
    (_ask(_PB, "SELECT id, kind, cents FROM decisions WHERE notice = '{e}'"), r"^(?P<decision>PD-\d+)\|reduced"),
    (_ask(_PB, "SELECT account, kind, cents FROM entries WHERE ref = '{decision}'"), r"\|decision\|-"),
] + _by(_LS, "ledger_service/park_books/book.py", BACK, "back") + [
    ("../bin/deploys show park-recharge prod", r"1\.2\.0"),
    ("../bin/logs park-recharge --grep 'statement line' --limit 5", r"statement line carrier="),
    ("../bin/deploys show park-notices prod", r"1\.2\.0"),
    ("../bin/logs park-notices --grep 'evening run' --limit 20", r"older=0"),
    ("cat docs/park_zones.md", r"in the\s+same way as a fine"),
    ("cat settlement_worker/park_zones/charge.py", r"van\[.carrier.\]"),
    ("cat %s/docs/park_lease.md" % _LS, r"also when a round of another carrier"),
]
