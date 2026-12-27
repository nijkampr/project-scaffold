"""Six faults behind one list of complaints about the discount of the staff. The list marks a leaver on the day the notice
comes, and since day -12 HR sends notices ahead. The prices leave out the groups by their old codes, and since day -10 the
checkout sends a tree. The room takes the day after the order for the day of the handover, and since day -20 people order a
week ahead. It takes a second return of an order for a double scan, and since day -24 people bring things back one at a time.
The pay report books a credit once for each handover, and since day -16 an order comes from two halls. It leaves out what
comes after a report was made, and since day -24 goods can come back for two weeks. The weekly transfer and the new ceiling
are the false leads."""
import builtins
import datetime as dt
import itertools
import re
import types

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "staff_list", "staff-list", "keeps who is on the staff, from the notices of HR"),
    (CO, "staff_prices", "staff-prices", "says what of an order counts for the staff discount"),
    (SW, "staff_room", "staff-room", "gives the staff discount as a credit, up to the ceiling of the period"),
    (SW, "staff_pay", "staff-pay", "pays the credits of the staff out"),
    (SW, "staff_pantry", "staff-pantry", "keeps the team orders against the budget of a shop"),
    (LS, "staff_payroll", "staff-payroll", "books the staff discount for the pay report"),
    (LS, "staff_counts", "staff-counts", "counts the orders that had something come back"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_NOTICE, _PRICE = "checkout_api/staff_list/notice.py", "checkout_api/staff_prices/price.py"
_RUN, _BOOK = "settlement_worker/staff_room/run.py", "ledger_service/staff_payroll/book.py"
_PANTRY = "settlement_worker/staff_pantry/run.py"
LIST, PRICES = "staff: who is on the list, from the notices of HR", "staff: the discount on an order"
ROOM, PAY = "room: the discount as a credit after the handover", "pay: the open credits, on Tuesdays and Fridays"
PAYROLL, COUNTS = "books: the discount is taxable pay", "counts: how much comes back"
BACK, GROUPS = "list: somebody who comes back is on it again", "prices: exclusions by product group"
CEILING, ORDER = "room: a ceiling per period", "room: count by the order"
TEAM, SCAN = "pantry: team orders against the budget of a shop", "room: one count for a repeated scan"
TEAM_SCAN, DELIVERED = "pantry: one count for a repeated scan", "books: taxable once the goods are out"
STAYS, DONE = "books: a sent report is final", "room: keep when the driver handed over"
WEEKLY, SAID = "pay: once a week, on Thursdays, less what was given back", "room: the ceiling on the line of a credit"
COMMITS = [
    (CO, "2026-01-05T11:10", "Mirela Dobre", LIST, _files(CO, "staff_list", "notice", "__main__")),
    (CO, "2026-01-07T14:30", "Mirela Dobre", PRICES, _files(CO, "staff_prices", "price", "__main__")),
    (SW, "2026-01-08T10:05", "Sander Kuipers", ROOM, _files(SW, "staff_room", "run", "__main__") + ["config/staff_room.json"]),
    (SW, "2026-01-09T15:40", "Sander Kuipers", PAY, _files(SW, "staff_pay", "send", "__main__")),
    (LS, "2026-01-23T09:50", "Noor Haddou", PAYROLL, _files(LS, "staff_payroll", "book", "__main__")),
    (LS, "2026-01-13T16:00", "Noor Haddou", COUNTS, _files(LS, "staff_counts", "count", "__main__")),
    (CO, "2026-01-15T10:25", "Mirela Dobre", BACK, [
        (_NOTICE, '            conn.execute("INSERT OR IGNORE INTO staff VALUES (?, ?, \'active\', NULL, ?)", (message["staff"], '
         'message["shop"], day))\n',
         '            conn.execute("INSERT INTO staff VALUES (?, ?, \'active\', NULL, ?) ON CONFLICT (id) DO UPDATE SET "\n'
         '                         "state = \'active\', shop = excluded.shop, last_day = NULL, changed_on = excluded.changed_on",\n'
         '                         (message["staff"], message["shop"], day))\n'),
        ("docs/staff_list.md", "whatever `state` says.\n",
         "whatever `state` says.\n- Somebody who comes back gets a `joins` notice and is `active` again with no last day.\n"),
        ("tests/test_staff_list.py", '        self.assertEqual(self.row(), ("left", "2026-01-30"))\n',
         '        self.assertEqual(self.row(), ("left", "2026-01-30"))\n'
         '        notice.take(self.conn, {"staff": "E-1001", "kind": "joins", "shop": "assen", "at": "2026-03-02T09:00:00Z"})\n'
         '        self.assertEqual(self.row(), ("active", None))\n'),
    ]),
    (CO, "2026-01-20T13:15", "Mirela Dobre", GROUPS, [
        (_PRICE, "# Articles that get no discount.\nEXCLUDED = (\"SKU-ALC\", \"SKU-TOB\", \"SKU-INF\")\n",
         "# A product that is on one of these lists gets no discount.\nEXCLUDED = (\"ALC\", \"TOB\", \"INF\")\n"),
        (_PRICE, 'eligible = int(not line["sku"].startswith(EXCLUDED))\n', 'eligible = int(line["group"] not in EXCLUDED)\n'),
        ("docs/staff_prices.md", "- The article code says what it is: alcohol, tobacco and infant formula start with `SKU-ALC`, "
         "`SKU-TOB` and `SKU-INF`. Shelf\n  prices are whole multiples of 5 cents.\n",
         "- The group of a line says what it is: `ALC`, `TOB`, `INF` or another. Shelf prices are whole multiples of 5 cents.\n"),
    ]),
    (SW, "2026-01-22T11:45", "Sander Kuipers", CEILING, [
        ("settlement_worker/staff_room/store.py", "first_day TEXT NOT NULL, last_day TEXT NOT NULL);",
         "first_day TEXT NOT NULL, last_day TEXT NOT NULL, ceiling_cents INTEGER NOT NULL);"),
        (_RUN, 'log = logging.getLogger("run")\nCEILING = 3000  # cents a period\n', 'log = logging.getLogger("run")\n'),
        (_RUN, "    return min(CEILING, kept(conn, staff, period) * rate // 100)\n",
         '    ceiling = conn.execute("SELECT ceiling_cents FROM periods WHERE id = ?", (period,)).fetchone()[0]\n'
         "    return min(ceiling, kept(conn, staff, period) * rate // 100)\n"),
        ("docs/staff_room.md", "- `periods` are four weeks each. What the discount of one person can come to in a period is 30 "
         "euro.\n",
         "- `periods` are four weeks each, with the ceiling of that period. It is what the discount of one person can come to "
         "in\n  the period.\n"),
        ("tests/test_staff_room.py", "'2026-02-01')\")", "'2026-02-01', 4000)\")"),
        ("tests/test_staff_room.py", "'2026-03-01')\")", "'2026-03-01', 3000)\")"),
        ("tests/test_staff_room.py", "[3000, 0])", "[3000, 1000])"),
    ]),
    (SW, "2026-01-27T09:30", "Sander Kuipers", ORDER, [
        (_RUN, "import logging\n", "import datetime as dt\nimport logging\n"),
        (_RUN, 'def day_of(conn, order):\n    """The day an order counts: the day of its handover."""\n'
         '    return conn.execute("SELECT MIN(received_at) FROM handovers WHERE order_no = ?", (order["order_no"],)).fetchone()'
         '[0][:10]\n',
         'def day_of(order):\n    """The day an order counts: it is handed over the day after it is placed."""\n'
         '    day = dt.date.fromisoformat(order["placed_at"][:10])\n    day += dt.timedelta(1)\n'
         '    if day.weekday() == 6:\n        day += dt.timedelta(1)\n'
         '    return day.isoformat()\n'),
        (_RUN, 'key=lambda row: (day_of(conn, row), row["order_no"])', 'key=lambda row: (day_of(row), row["order_no"])'),
        (_RUN, "            counted = day_of(conn, order)\n", "            counted = day_of(order)\n"),
        ("docs/staff_room.md", "and `day`\n  on the credit is the day of that handover: the day its message came in.\n",
         "and `day`\n  on the credit is the day of that handover. An order is handed over the morning after it is placed; a "
         "message about it\n  can come days late, so the run works the day out from the order.\n"),
        ("tests/test_staff_room.py", "    def test_what_came_back_frees_room(self):",
         "    def test_a_handover_that_comes_late(self):\n"
         '        self.order("TC1", [1000], placed="2026-01-31T10:00:00Z", received="2026-02-05T11:00:00Z")\n'
         '        run.run(self.conn, "2026-02-06", RATE)\n'
         '        self.assertEqual(self.credits(), [("TC1", "PP-2", "2026-02-02", 200)])\n\n'
         "    def test_what_came_back_frees_room(self):"),
    ]),
    (SW, "2026-01-29T14:10", "Sander Kuipers", TEAM, _files(SW, "staff_pantry", "run", "__main__")),
    (SW, "2026-02-03T10:50", "Sander Kuipers", SCAN, [
        (_RUN, '            conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, 0, ?)"',
         '            if conn.execute("SELECT 1 FROM givebacks WHERE order_no = ?", (row["order_no"],)).fetchone():\n'
         '                log.debug("return seen before return=%s", row["id"])\n'
         '                continue\n'
         '            conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, 0, ?)"'),
        ("docs/staff_room.md", "and gives its room back once.\n",
         "and gives its room back once. The driver takes back at the door, one\n  article for an order, so a second return of "
         "an order is the scanner sending it twice.\n"),
        ("tests/test_staff_room.py", '\n\nif __name__ == "__main__":',
         "\n    def test_a_scan_that_comes_twice(self):\n"
         '        self.order("TC1", [1000, 2000])\n'
         '        self.back("SR-1", "TC1", line=2)\n'
         '        self.back("SR-2", "TC1", line=2, at="2026-01-13T15:00:05Z")\n'
         '        run.run(self.conn, "2026-01-14", RATE)\n'
         "        self.assertEqual(self.givebacks(), 400)\n"
         '\n\nif __name__ == "__main__":'),
    ]),
    (SW, "2026-02-05T09:15", "Sander Kuipers", TEAM_SCAN, [
        (_PANTRY, '            conn.execute("INSERT INTO givebacks',
         '            if conn.execute("SELECT 1 FROM givebacks WHERE order_no = ?", (row["order_no"],)).fetchone():\n'
         '                log.debug("team return seen before return=%s", row["id"])\n'
         '                continue\n'
         '            conn.execute("INSERT INTO givebacks'),
        ("docs/staff_pantry.md", "by the run at 02:20.\n",
         "by the run at 02:20. A second return of an\norder is the scanner sending it twice.\n"),
        ("tests/test_staff_pantry.py", '        self.assertEqual(run.run(conn, "2026-01-22"), 0)\n',
         '        conn.execute("INSERT INTO returns VALUES (\'PR-2\', \'TP1\', 2, 700, \'2026-01-20T15:00:04Z\')")\n'
         '        self.assertEqual(run.run(conn, "2026-01-22"), 0)\n'),
    ]),
    (LS, "2026-02-10T13:35", "Noor Haddou", DELIVERED, [
        (_BOOK, '    credits = room.execute("SELECT id, staff, period, cents, 1 AS part FROM credits WHERE day < ? ORDER BY id", '
         '(day,)).fetchall()\n',
         '    # an order is handed over in one go, so this gives a row per credit\n'
         '    credits = room.execute("SELECT c.id, c.staff, c.period, c.cents, h.part FROM credits c JOIN handovers h "\n'
         '                           "ON h.order_no = c.order_no WHERE h.received_at < ? ORDER BY c.id, h.part", (day,)).fetchall()\n'),
        ("docs/staff_payroll.md", "- `items` has an entry for each credit and for each give-back:",
         "- `items` has an entry for each credit, once its order is handed over, and for each give-back:"),
        ("docs/staff_payroll.md", "A give-back is below zero.\n", "A give-back is below zero. An order is handed over in one go.\n"),
        ("tests/test_staff_payroll.py", "(ident, order_no, cents))\n",
         "(ident, order_no, cents))\n        self.room.execute(\"INSERT INTO handovers (order_no, part, hall, received_at) \"\n"
         "                          \"VALUES (?, 1, 'h1', '2026-01-13T11:00:00Z')\", (order_no,))\n"),
    ]),
    (LS, "2026-02-12T11:05", "Noor Haddou", STAYS, [
        (_BOOK, '    """The credits and give-backs of the discount room that have no item yet."""\n',
         '    """The credits and give-backs of the discount room that have no item yet."""\n'
         '    reported = {row["period"] for row in conn.execute("SELECT DISTINCT period FROM reports")}\n'),
        (_BOOK, '        if _seen(conn, row["id"], row["part"]):\n',
         '        # a report that was made stays as it is, and so do the items it was made of\n'
         '        if row["period"] in reported or _seen(conn, row["id"], row["part"]):\n'),
        (_BOOK, '        if _seen(conn, row["return_id"], 0):\n',
         '        if row["period"] in reported or _seen(conn, row["return_id"], 0):\n'),
        ("docs/staff_payroll.md", "- `reports` is what payroll got.",
         "- A report is made when all of its period is in: what comes back is taken at the door on the day itself.\n"
         "- `reports` is what payroll got."),
        ("docs/staff_payroll.md", "A report that was made stays as it is.\n",
         "A report that was made stays as it is, and so does every item it was made of: no item\n  is added to its "
         "`in_period` or taken out of it.\n"),
        ("tests/test_staff_payroll.py", '\n\nif __name__ == "__main__":',
         "\n    def test_a_report_that_was_made_stays(self):\n"
         '        self.credit("SC-1", "TC1", 500)\n'
         '        book.run(self.conn, self.room, "2026-02-05")\n'
         '        self.room.execute("INSERT INTO givebacks VALUES (\'SR-1\', \'TC1\', \'E-1001\', 100, \'2026-02-06\')")\n'
         '        book.run(self.conn, self.room, "2026-02-07")\n'
         '        self.assertEqual(self.conn.execute("SELECT SUM(cents) FROM items WHERE in_period = \'PP-1\'").fetchone()[0], '
         '500)\n'
         '\n\nif __name__ == "__main__":'),
    ]),
    (SW, "2026-02-16T15:20", "Sander Kuipers", DONE, [
        ("settlement_worker/staff_room/store.py", "received_at TEXT NOT NULL,\n    PRIMARY KEY (order_no, part));",
         "received_at TEXT NOT NULL, done_at TEXT,\n    PRIMARY KEY (order_no, part));"),
        ("docs/staff_room.md", "- What a person gets for a period",
         "- `handovers.received_at` is when a message came in, `done_at` when the driver handed over.\n"
         "- What a person gets for a period"),
    ]),
    (SW, "2026-02-24T16:45", "Sander Kuipers", WEEKLY, [
        ("settlement_worker/staff_pay/send.py", '"""The transfer: the open credits."""\n',
         '"""The transfer: the open credits, less what was given back since the last one."""\n'),
        ("settlement_worker/staff_pay/send.py", '    """Returns (credits, cents) sent."""\n',
         '    """Returns (credits, cents) sent."""\n'
         '    last = conn.execute("SELECT COALESCE(MAX(day), \'\') FROM payments").fetchone()[0]\n'),
        ("settlement_worker/staff_pay/send.py", "    with conn, room:\n",
         '    for row in room.execute("SELECT staff, cents FROM givebacks WHERE day > ? AND day <= ?", (last, day)).fetchall():\n'
         '        sums[row["staff"]] = sums.get(row["staff"], 0) - row["cents"]\n'
         "    with conn, room:\n"),
        ("docs/staff_pay.md", "On Tuesday and Friday at 06:00 the open credits go to the people.",
         "On Thursday at 06:00 the open credits go to the people, less what was given back since the last transfer."),
        ("docs/staff_pay.md", "those of the credits:", "those of the credits and give-backs:"),
    ]),
    (SW, "2026-02-26T10:30", "Sander Kuipers", SAID, [
        (_RUN, 'day=%s cents=%d", ident, order["order_no"],\n                     order["staff"], period["id"], counted, cents)',
         'day=%s cents=%d ceiling=%d", ident,\n                     order["order_no"], order["staff"], period["id"], counted, '
         'cents, period["ceiling_cents"])'),
    ]),
]

RATE = 20
# The changes of the world, as days from the hand-out
APP_DAY, AHEAD_DAY, POINTS_DAY, SPLIT_DAY, HR_DAY, CEILING_DAY, TREE_DAY, WEEKLY_DAY = -30, -20, -24, -16, -12, -11, -10, -9
FIRST_DAY, REPORT_DAY = -39, -8
PERIODS = (("PP-3", -39, -12, 3000), ("PP-4", -11, 16, 4000), ("PP-5", 17, 44, 4000))
OLD_P, NEW_P = PERIODS[0][0], PERIODS[1][0]
SHOPS = ("almere", "boxtel", "cuijk", "deventer", "ede", "heerlen")
# (group before the new tree, group after it, what a customer calls it)
GOODS = (("DAIRY", "FOOD/DAIRY", "cheese"), ("BAKERY", "FOOD/BAKERY", "bread"), ("FRESH", "FOOD/FRESH", "vegetables"),
         ("DRY", "FOOD/DRY", "pasta"), ("CLEAN", "HOME/CLEAN", "washing powder"))
BARRED = (("ALC", "ALC/WINE", "wine"), ("ALC", "ALC/BEER", "beer"), ("TOB", "TOB/ROLL", "tobacco"), ("INF", "INF/MILK", "baby milk"))
DAY_MS = 86400000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def next_workday(day):
    day += 1
    return day + (weekday(day) == 6)


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def period_of(day):
    return next((p for p, first, last, _ in PERIODS if first <= day <= last), None)


class Tap:
    """Takes the lines the released code logs, to give them their place in the day."""

    def __init__(self, lines):
        self.lines = lines

    def _take(self, level, text, args):
        self.lines.append((level, text % args if args else text))

    def info(self, text, *args):
        self._take("INFO", text, args)

    def debug(self, text, *args):
        self._take("DEBUG", text, args)


def released(s, said):
    """The released code of the pack as modules of their own, so that the world is what it really does."""
    found = {}

    def load(name):
        if name not in found:
            module = found[name] = types.ModuleType(name)
            repo, path = name.split(".")[0].replace("_", "-"), name.replace(".", "/")
            source = s.pack.sources[repo].get(path + ".py", s.pack.sources[repo].get(path + "/__init__.py", ""))
            module.__dict__["__builtins__"] = dict(vars(builtins), __import__=take_in)
            exec(compile(source, path + ".py", "exec"), module.__dict__)
            if "log" in module.__dict__:
                module.log = Tap(said)
        return found[name]

    def take_in(name, scope=None, local=None, fromlist=(), level=0):
        if name.split(".")[0] not in ("checkout_api", "settlement_worker", "ledger_service"):
            return builtins.__import__(name, scope, local, fromlist, level)
        module = load(name)
        for part in fromlist or ():
            setattr(module, part, load(name + "." + part))
        return module

    return load


def shuffle(stream, items):
    items.sort(key=lambda _: stream.between(0, 10 ** 9))


class World:
    """What happens, day by day, with what the released code made of it, and what would be right."""

    def __init__(self, s):
        self.s, self.said, self.lines = s, [], []
        code = released(s, self.said)
        self.notice = code("checkout_api.staff_list.notice")
        self.price = code("checkout_api.staff_prices.price")
        self.room_run = code("settlement_worker.staff_room.run")
        self.pantry_run = code("settlement_worker.staff_pantry.run")
        self.send = code("settlement_worker.staff_pay.send")
        self.book = code("ledger_service.staff_payroll.book")
        self.count = code("ledger_service.staff_counts.count")
        self.people = s.store(CO, "staff_list")
        self.priced = s.store(CO, "staff_prices")
        self.room = s.store(SW, "staff_room")
        self.pay = s.store(SW, "staff_pay")
        self.pantry = s.store(SW, "staff_pantry")
        self.payroll = s.store(LS, "staff_payroll")
        self.counts = s.store(LS, "staff_counts")
        self.orders, self.returns = {}, []
        self.skipped = []  # ids of returns the run left because their order had one

    def out(self, job, host, ms, component, message, level="INFO"):
        self.lines.append([job, host, ms, level, component, message])

    def flush(self, job, host, ms, component):
        for number, (level, message) in enumerate(self.said):
            self.out(job, host, ms + 7 * number, component, message, level)
        del self.said[:]

    # -- what people do ---------------------------------------------------------------------------

    def staff(self):
        s, r = self.s, self.s.stream("staff")
        idents = sorted({r.between(2000, 8999) for _ in range(420)})[:360]
        self.employees = {}
        for n in idents:
            ident = "E-%d" % n
            self.employees[ident] = {"shop": r.pick(SHOPS), "often": r.chance(0.22), "last": None, "noticed": None}
            self.people.execute("INSERT INTO staff VALUES (?, ?, 'active', NULL, ?)",
                                (ident, self.employees[ident]["shop"], s.day(-r.between(90, 600))))
        self.people.commit()
        order = sorted(self.employees)
        shuffle(r, order)
        self.notices = []  # (ms, employee)
        for ident in order[:24]:  # left under the old system: told at the close of the last day
            last = -r.between(14, 36)
            last -= weekday(last) == 6
            self.employees[ident].update(last=last, noticed=s.at(last, "23:00") + 1000 * r.between(0, 2400))
        for n, ident in enumerate(order[24:64]):  # told ahead by the new system
            day = r.between(HR_DAY + 1, -3)
            day -= weekday(day) == 6
            last = day + r.between(3, 20)
            self.employees[ident].update(last=last, noticed=s.at(day, "09:00") + 1000 * r.between(0, 25000), often=True)
        self.catalogue = []
        r = s.stream("catalogue")
        for number in range(110):
            barred = number % 22 == 4
            kind = BARRED[(number // 22) % 4] if barred else GOODS[number % 5]
            self.catalogue.append({"sku": "SKU-%d" % (10000 + 37 * number + r.between(0, 30)), "old": kind[0], "new": kind[1],
                                   "name": kind[2], "barred": barred, "cents": 5 * r.between(20, 290)})

    def basket(self, r, often):
        lines = []
        for _ in range(r.between(3, 7) if often else r.between(2, 6)):
            item = r.pick(self.catalogue)
            lines.append(dict(item, count=1))
        return lines

    def plan(self):
        """The orders, deliveries and returns of the days, before anything is made of them."""
        s = self.s
        ids = s.stream("order ids")
        used = set()

        def number():
            while True:
                ident = "TC%08d" % ids.between(20000000, 89999999)
                if ident not in used:
                    used.add(ident)
                    return ident

        self.number = number
        for day in range(FIRST_DAY, 1):
            r = s.stream("orders", day)
            for ident, person in sorted(self.employees.items()):
                chance = 0.3 if person["often"] else 0.11
                if weekday(day) == 6:
                    chance *= 0.3
                if person["last"] == day:
                    chance = 0.6  # the last shop with the discount
                if not r.chance(chance):
                    continue
                if person["last"] is not None and day > person["last"] + 6:
                    continue
                ms = s.at(day, "07:30") + 1000 * r.between(0, 14 * 3600)
                if ms > s.end:
                    continue
                order = {"order": number(), "staff": ident, "day": day, "ms": ms, "lines": self.basket(r, person["often"])}
                due = next_workday(day)
                if day >= AHEAD_DAY and r.chance((0.75 if person["often"] else 0.45) if CEILING_DAY - 7 <= day < CEILING_DAY
                                             else 0.7 if person["last"] == day else 0.1):
                    due = day + r.between(2, 7)
                    due += weekday(due) == 6
                order["due"] = due
                order["entitled"] = person["last"] is None or day <= person["last"]
                order["done"] = s.at(due, "07:00") + 1000 * r.between(0, 10 * 3600)
                late = r.between(1, 3) * DAY_MS if r.chance(0.03) else 0
                order["received"] = order["done"] + late + 1000 * r.between(30, 900)
                chilled = any(x["old"] in ("DAIRY", "FRESH") and not x["barred"] for x in order["lines"])
                order["parts"] = 2 if due >= SPLIT_DAY and chilled and r.chance(0.16) else 1
                self.orders[order["order"]] = order
        self.plan_returns()

    def plan_returns(self):
        s = self.s
        found = []
        for ident, order in sorted(self.orders.items(), key=lambda kv: kv[1]["ms"]):
            r = s.stream("returns", ident)
            due, lines = order["due"], len(order["lines"])
            visits = []
            if due < POINTS_DAY:
                if r.chance(0.07):
                    visits.append((order["done"] + 1000 * r.between(30, 200), [r.between(1, lines)]))
            elif r.chance(0.65 if CEILING_DAY - 9 <= due < CEILING_DAY else 0.2):
                first = due + r.between(0, 6) + (4 if CEILING_DAY - 8 <= due < CEILING_DAY and r.chance(0.5) else 0)
                taken = list(range(1, lines + 1))
                shuffle(r, taken)
                many = r.between(1, 2) if lines > 2 else 1
                ms = s.at(first, "09:00") + 1000 * r.between(0, 9 * 3600)
                visits.append((max(ms, order["done"] + 600000), taken[:many]))
                if r.chance(0.45) and lines > many:
                    second = first + r.between(1, 7)
                    visits.append((s.at(second, "09:00") + 1000 * r.between(0, 9 * 3600), taken[many:many + 1]))
            for ms, chosen in visits:
                for place, line in enumerate(chosen):
                    found.append((ms + 4000 * place, ident, line, False))
                if r.chance(0.05):
                    found.append((ms + 4000 * len(chosen) + 3000, ident, chosen[-1], True))
        ids = s.stream("return ids").between(52000, 57000)
        for ms, ident, line, again in sorted(found):
            if ms <= s.end and self.orders[ident]["received"] < ms:
                ids += 1
                self.returns.append({"id": "SR-%d" % ids, "order": ident, "line": line, "ms": ms, "dup": again})

    # -- the days ---------------------------------------------------------------------------------

    def place(self, order):
        s, r = self.s, self.s.stream("placed", order["order"])
        tree = order["day"] >= TREE_DAY
        message = {"order": order["order"], "staff": order["staff"], "at": s.stamp(order["ms"]),
                   "lines": [{"sku": x["sku"], "group": x["new"] if tree else x["old"], "cents": x["cents"]}
                             for x in order["lines"]]}
        if order["day"] >= AHEAD_DAY:
            message["for_day"] = s.day(order["due"])
        rows = self.price.price(self.priced, self.people, message)
        self.flush("staff-prices", "sp-%d" % (1 + int(order["order"][-1]) % 2), order["ms"] + r.between(5, 300), "price")
        order["passed"] = bool(rows[0]["entitled"])
        order["eligible"] = [bool(row["eligible"]) for row in rows]
        self.room.execute("INSERT INTO orders VALUES (?, ?, ?, ?)",
                          (order["order"], order["staff"], s.stamp(order["ms"]), int(order["passed"])))
        self.room.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?)", [
            (order["order"], row["line"], row["sku"], row["cents"], row["eligible"]) for row in rows])
        self.out("staff-room", "sr-1", order["ms"] + r.between(2000, 90000), "feed", "order taken order=%s staff=%s entitled=%d "
                 "lines=%d" % (order["order"], order["staff"], order["passed"], len(rows)))

    def hand_over(self, order, part):
        s = self.s
        done = s.stamp(order["done"]) if order["due"] >= APP_DAY else None
        received = order["received"] + (part - 1) * 5400000
        if received > s.end:
            return
        hall = "h%d" % part
        self.room.execute("INSERT INTO handovers VALUES (?, ?, ?, ?, ?)",
                          (order["order"], part, hall, s.stamp(received), done))
        self.out("staff-room", "sr-1", received + 200, "feed", "handover taken order=%s part=%d hall=%s done_at=%s" % (
            order["order"], part, hall, done or "-"))

    def take_back(self, row):
        s = self.s
        at = s.stamp(row["ms"])
        self.room.execute("INSERT INTO returns VALUES (?, ?, ?, ?)", (row["id"], row["order"], row["line"], at))
        self.counts.execute("INSERT INTO returns VALUES (?, ?, ?)", (row["id"], row["order"], at))
        self.out("staff-room", "sr-1", row["ms"] + 300, "feed", "return taken return=%s order=%s line=%d" % (
            row["id"], row["order"], row["line"]))

    def night(self, day):
        s = self.s
        r = s.stream("night", day)
        today = s.day(day)
        before = {row[0] for row in self.room.execute("SELECT return_id FROM givebacks")}
        waiting = [row[0] for row in self.room.execute("SELECT id FROM returns WHERE at < ?", (today,))]
        self.room_run.run(self.room, today, RATE)
        self.flush("staff-room", "sr-1", s.at(day, "02:00") + r.between(300, 3000), "run")
        after = {row[0] for row in self.room.execute("SELECT return_id FROM givebacks")}
        self.skipped += [ident for ident in waiting if ident not in before and ident not in after and ident not in self.skipped]
        self.pantry_run.run(self.pantry, today)
        self.flush("staff-pantry", "pn-1", s.at(day, "02:20") + r.between(300, 3000), "run")
        self.book.run(self.payroll, self.room, today)
        self.flush("staff-payroll", "py-1", s.at(day, "03:00") + r.between(300, 3000), "book")
        if weekday(day) == 3 if day >= WEEKLY_DAY else weekday(day) in (1, 4):
            if day < 0:
                self.send.send(self.pay, self.room, today)
                self.flush("staff-pay", "pa-1", s.at(day, "06:00") + r.between(300, 3000), "send")

    def team_orders(self):
        s = self.s
        ids, back = s.stream("team ids").between(3000, 3900), s.stream("team return ids").between(700, 900)
        for day in range(-30, 1):
            r = s.stream("team", day)
            for shop in SHOPS:
                if weekday(day) == 6 or not r.chance(0.5):
                    continue
                ids += 1
                ident, ms = "TP%06d" % ids, s.at(day, "08:00") + 1000 * r.between(0, 3600)
                if ms > s.end:
                    continue
                cents = 5 * r.between(400, 1800)
                self.pantry.execute("INSERT INTO orders VALUES (?, ?, ?, ?)", (ident, shop, cents, s.day(day)))
                if r.chance(0.3):
                    line, value = r.between(1, 4), 5 * r.between(40, 200)
                    for n in range(2 if r.chance(0.08) else 1):
                        back += 1
                        when = ms + 7200000 + 4000 * n
                        if when <= s.end:
                            self.pantry.execute("INSERT INTO returns VALUES (?, ?, ?, ?, ?)",
                                                ("PR-%d" % back, ident, line, value, s.stamp(when)))
                            self.out("staff-pantry", "pn-1", when, "feed", "team return taken return=PR-%d order=%s line=%d" % (
                                back, ident, line))

    def play(self):
        s = self.s
        r = s.stream("periods")
        for ident, first, last, ceiling in PERIODS:
            self.room.execute("INSERT INTO periods VALUES (?, ?, ?, ?)", (ident, s.day(first), s.day(last), ceiling))
        events = []
        for order in self.orders.values():
            events.append((order["ms"], 1, order["order"], 0))
            for part in range(1, order["parts"] + 1):
                events.append((order["received"] + (part - 1) * 5400000, 2, order["order"], part))
        for row in self.returns:
            events.append((row["ms"], 3, row["id"], 0))
        for ident, person in self.employees.items():
            if person["noticed"]:
                events.append((person["noticed"], 0, ident, 0))
        for day in range(FIRST_DAY + 1, 1):
            events.append((s.at(day, "02:00"), 4, "", day))
        returns = {row["id"]: row for row in self.returns}
        self.team_orders()
        for ms, kind, ident, more in sorted(events):
            if ms > s.end:
                continue
            if kind == 0:
                person = self.employees[ident]
                message = {"staff": ident, "kind": "leaves", "shop": person["shop"], "at": s.stamp(ms)}
                if ms >= s.at(HR_DAY):
                    message["last_day"] = s.day(person["last"])
                self.notice.take(self.people, message)
                self.flush("staff-list", "sl-1", ms + 30, "notice")
            elif kind == 1:
                self.place(self.orders[ident])
            elif kind == 2:
                self.hand_over(self.orders[ident], more)
            elif kind == 3:
                self.take_back(returns[ident])
            else:
                self.night(more)
        self.count.run(self.counts, s.day(0))
        self.flush("staff-counts", "sc-1", s.at(-1, "23:40") + r.between(300, 3000), "count")
        for conn in (self.people, self.priced, self.room, self.pay, self.pantry, self.payroll, self.counts):
            conn.commit()

    def shoppers(self):
        """The orders of customers go through the same prices and leave a line each."""
        s = self.s
        for day in range(-13, 1):
            r = s.stream("shoppers", day)
            for _ in range(r.between(1650, 1800) if weekday(day) != 6 else r.between(600, 700)):
                ms = s.at(day, "06:00") + r.between(0, 17 * 3600 * 1000)
                due = next_workday(day) if day < AHEAD_DAY or r.chance(0.7) else day + r.between(2, 7)
                number = self.number()
                self.out("staff-prices", "sp-%d" % (1 + int(number[-1]) % 2), ms, "price",
                         "order priced order=%s staff=none for=%s entitled=0" % (number, s.day(due)))
        jobs = (("staff-list", "sl-1"), ("staff-prices", "sp-1"), ("staff-prices", "sp-2"), ("staff-room", "sr-1"),
                ("staff-pay", "pa-1"), ("staff-pantry", "pn-1"), ("staff-payroll", "py-1"), ("staff-counts", "sc-1"))
        for day in range(-13, 1):
            r = s.stream("background", day)
            for job, host in jobs:
                for tick in range(0, 24 * 60, 10):
                    self.out(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "main", "alive queue=%d" % r.between(0, 4))
            for _ in range(r.between(4, 10)):
                self.out("staff-room", "sr-1", s.at(day, "05:00") + r.between(0, 60000000), "feed",
                         "feed is slow, asked again seconds=%d" % r.between(5, 60), "WARN")

    # -- what would be right ------------------------------------------------------------------------

    def judge(self):
        s = self.s
        rows = lambda conn, sql, *args: [dict(row) for row in conn.execute(sql, args)]
        self.periods = {row["id"]: row for row in rows(self.room, "SELECT * FROM periods")}
        handed = {row["order_no"] for row in rows(self.room, "SELECT order_no FROM handovers")}
        self.counted, self.right_lines = {}, {}
        for ident, order in self.orders.items():
            day = order["due"] if order["due"] >= APP_DAY else next_workday(order["day"])
            self.counted[ident] = day
            self.right_lines[ident] = [not x["barred"] for x in order["lines"]]
        returned = {}
        for row in self.returns:
            returned.setdefault(row["order"], set()).add(row["line"])
        self.returned = returned
        kept, self.target = {}, {}
        for ident, order in self.orders.items():
            if order["entitled"] and ident in handed:
                key = (order["staff"], period_of(self.counted[ident]))
                kept[key] = kept.get(key, 0) + sum(
                    x["cents"] for n, (x, ok) in enumerate(zip(order["lines"], self.right_lines[ident]), 1)
                    if ok and n not in returned.get(ident, ()))
        for key, cents in kept.items():
            self.target[key] = min(self.periods[key[1]]["ceiling_cents"], cents * RATE // 100)
        self.credits = rows(self.room, "SELECT * FROM credits ORDER BY id")
        self.of_order = {c["order_no"]: c for c in self.credits}
        self.givebacks = rows(self.room, "SELECT * FROM givebacks")
        self.items = rows(self.payroll, "SELECT * FROM items ORDER BY id")
        self.reports = rows(self.payroll, "SELECT * FROM reports")
        self.net, self.got = {}, {}
        for credit in self.credits:
            key = (credit["staff"], credit["period"])
            self.net[key] = self.net.get(key, 0) + credit["cents"]
            self.got[key] = self.got.get(key, 0) + credit["cents"]
        for back in self.givebacks:
            key = (back["staff"], self.of_order[back["order_no"]]["period"])
            self.net[key] -= back["cents"]
            self.got[key] -= back["cents"]
        self.paysum = {}
        for item in self.items:
            key = (item["staff"], item["for_period"])
            self.paysum[key] = self.paysum.get(key, 0) + item["cents"]
        self.flags()

    def flags(self):
        """{(staff, period): names of the faults with something wrong there}, and the rows behind each."""
        s = self.s
        self.flag, self.bad = {}, {name: [] for name in ("leave", "group", "ahead", "again", "split", "late")}

        def mark(name, staff, period, row):
            self.flag.setdefault((staff, period), set()).add(name)
            self.bad[name].append(row)

        for ident, order in sorted(self.orders.items(), key=lambda kv: kv[1]["ms"]):
            if order["entitled"] and not order["passed"]:
                mark("leave", order["staff"], period_of(self.counted[ident]), order)
            for line, (old, right) in enumerate(zip(order["eligible"], self.right_lines[ident]), 1):
                if old != right:
                    mark("group", order["staff"], period_of(self.counted[ident]), (ident, line))
        for credit in self.credits:
            day = s.day(self.counted[credit["order_no"]])
            if credit["day"] != day:
                right = period_of(self.counted[credit["order_no"]])
                if right != credit["period"]:
                    mark("ahead", credit["staff"], right, credit)
                    mark("ahead", credit["staff"], credit["period"], credit)
                else:
                    self.bad["ahead"].append(credit)
        counted = {back["return_id"] for back in self.givebacks}
        by_id = {row["id"]: row for row in self.returns}
        for ident in self.skipped:
            row = by_id[ident]
            if row["order"] not in self.of_order:
                continue
            done = {x["line"] for x in self.returns if x["order"] == row["order"] and x["id"] in counted}
            if row["line"] not in done:  # also a line that gives nothing back: its give-back is missing all the same
                order = self.orders[row["order"]]
                mark("again", order["staff"], self.of_order[row["order"]]["period"], row)
        seen = {}
        for item in self.items:
            seen.setdefault(item["ref"], []).append(item)
        for items in seen.values():
            for item in items[1:]:
                mark("split", item["staff"], item["for_period"], item)
        for credit in self.credits:
            handed = self.room.execute("SELECT MIN(received_at) FROM handovers WHERE order_no = ?",
                                       (credit["order_no"],)).fetchone()[0]
            if credit["id"] not in seen and handed < s.day(0):
                mark("late", credit["staff"], credit["period"], credit)
        for back in self.givebacks:
            if back["return_id"] not in seen and back["day"] <= s.day(0):
                mark("late", back["staff"], self.of_order[back["order_no"]]["period"], back)

    def flagged(self, staff):
        return set().union(*[names for (who, _), names in self.flag.items() if who == staff] or [set()])


def complaints(w):
    """The list of HB-2740: [(text, fault or None, staff, order)], each from the records and with one thing behind it."""
    s = w.s
    used = set()
    credits = list(w.credits)
    shuffle(s.stream("who complains"), credits)
    flagged = {}
    for (who, _), names in w.flag.items():
        flagged.setdefault(who, set()).update(names)
    only = lambda staff, period, name: w.flag.get((staff, period)) == {name}
    # nothing wrong anywhere behind somebody: no record of theirs that any of the faults touched, no amount that is off
    told = {ident for ident, person in w.employees.items() if person["noticed"] and person["noticed"] >= s.at(HR_DAY)}
    passed_over = {w.orders[row["order"]]["staff"] for row in w.returns if row["id"] in w.skipped and not row["dup"]}
    off = {k[0] for k in set(w.target) | set(w.net) if w.net.get(k, 0) != w.target.get(k, 0)}
    off |= {k[0] for k in set(w.got) | set(w.paysum) if w.paysum.get(k, 0) != w.got.get(k, 0)}
    clean = lambda staff: staff not in flagged and staff not in told | passed_over | off
    order = w.orders
    day = lambda offset: s.day(offset)
    at = lambda stamp: stamp[:10]

    def pick(found):
        """The first record of somebody not on the list yet; else of an order not on the list yet."""
        found = list(found)
        named = {line[3] for line in lines}
        item = next((item for item in found if item[1] not in used), None) or next(
            (item for item in found if item[0].get("order_no", item[0].get("order")) not in named), None)
        if item is None:
            raise LookupError("no record left for report %d" % (len(lines) + 1))
        used.add(item[1])
        return item

    def either(*ways):
        """(what was picked, its sentence) of the first way that finds somebody not on the list yet."""
        for found, say in ways[:-1]:
            found = list(found)
            if any(item[1] not in used for item in found):
                return pick(found), say
        found, say = ways[-1]
        return pick(found), say

    def rate_of(ident, which):
        return sum(x["cents"] for x, ok in zip(order[ident]["lines"], which[ident]) if ok) * RATE // 100

    right = w.right_lines
    lines = []
    refused = [(o, o["staff"]) for o in w.bad["leave"] if only(o["staff"], period_of(w.counted[o["order"]]), "leave")
               and o["order"] not in w.of_order and w.counted[o["order"]] < 0 and rate_of(o["order"], right) > 0]
    working = [x for x in refused if w.employees[x[1]]["last"] >= 1]

    def stopped(o, staff):
        return ("%s: order %s, placed %s, no discount at all, and on that day they had not stopped yet." % (
            staff, o["order"], day(o["day"])), "leave", staff, o["order"])

    (o, staff), say = either((working, lambda o, staff: (
        "%s: order %s, placed %s, no discount at all. They are still on the rota, I see them most mornings." % (
            staff, o["order"], day(o["day"])), "leave", staff, o["order"])), (refused, stopped))
    lines.append(say(o, staff))
    (o, staff), say = either((working, lambda o, staff: (
        "Shop in %s: %s is still with us and says the discount of order %s never came." % (
            w.employees[staff]["shop"].capitalize(), staff, o["order"]), "leave", staff, o["order"])), (refused, stopped))
    lines.append(say(o, staff))

    def too_much(names):
        for ident, line in w.bad["group"]:
            o = order[ident]
            credit = w.of_order.get(ident)
            key = credit and (credit["staff"], credit["period"])
            if credit and only(*key, "group") and o["lines"][line - 1]["name"] in names and credit["cents"] > rate_of(
                    ident, right) and w.net[key] > w.target[key]:
                yield (credit, o["staff"], o["lines"][line - 1]["name"])

    credit, staff, what = pick(too_much(("wine", "beer")))
    lines.append(("%s got %s on order %s, and part of that order is %s. Is that meant?" % (
        staff, euro(credit["cents"]), credit["order_no"], what), "group", staff, credit["order_no"]))
    credit, staff, what = pick(too_much(("tobacco", "baby milk")))
    lines.append(("Payroll desk: the discount of order %s of %s looks high to me, there is %s in it." % (
        credit["order_no"], staff, what), "group", staff, credit["order_no"]))

    def moved():
        for credit in credits:
            ident = credit["order_no"]
            if credit["period"] == OLD_P and w.counted[ident] >= PERIODS[1][1] and only(credit["staff"], OLD_P, "ahead") and \
                    only(credit["staff"], NEW_P, "ahead"):
                yield credit, credit["staff"]

    (credit, staff), say = either(
        (((c, who) for c, who in moved() if c["cents"] < rate_of(c["order_no"], right)
          and w.target.get((who, NEW_P), 0) < 4000),
         lambda c, who: "%s: only %s for order %s and told the ceiling was reached. It came on %s, when the new four weeks "
                        "had begun and nothing was used." % (who, euro(c["cents"]), c["order_no"],
                                                             day(w.counted[c["order_no"]]))),
        (moved(), lambda c, who: "%s: order %s came on %s, when the new four weeks had begun, and it was taken from the "
                                 "ceiling of the old ones." % (who, c["order_no"], day(w.counted[c["order_no"]]))))
    lines.append((say(credit, staff), "ahead", staff, credit["order_no"]))
    booked = {item["ref"]: item for item in w.items}
    credit, staff = pick((c, who) for c, who in moved() if c["cents"] > 0 and booked.get(c["id"], {}).get("in_period") == OLD_P)
    lines.append(("Payroll desk: the report of the period that ended has %s for order %s of %s. That order was only "
                  "handed over on %s." % (euro(credit["cents"]), credit["order_no"], staff, day(w.counted[credit["order_no"]])),
                  "ahead", staff, credit["order_no"]))
    gives = [row for row in w.bad["again"] if right[row["order"]][row["line"] - 1]]
    skipped = {row["id"]: row for row in gives}

    def cut():
        for credit in credits:
            key = (credit["staff"], credit["period"])
            if only(*key, "again") and credit["cents"] < rate_of(credit["order_no"], right) and credit["order_no"] not in {
                    row["order"] for row in skipped.values()}:
                back = next((row for row in skipped.values() if order[row["order"]]["staff"] == credit["staff"]
                             and w.of_order[row["order"]]["period"] == credit["period"] and row["ms"] < s.at(0)), None)
                if back:
                    yield credit, credit["staff"], back

    def twice():
        for row in gives:
            credit = w.of_order[row["order"]]
            key = (credit["staff"], credit["period"])
            if only(*key, "again") and w.net[key] > w.target[key]:
                yield credit, credit["staff"], row

    credit, staff, back = pick(itertools.chain(cut(), twice()))
    lines.append(("%s: order %s gave %s, and the app says the ceiling is near or reached. Part of order %s went back and "
                  "that room never showed up." % (staff, credit["order_no"], euro(credit["cents"]), back["order"]),
                  "again", staff, credit["order_no"]))
    credit, staff, back = pick(twice())
    lines.append(("%s took things of order %s back on two days. What is left of the ceiling only moved for the first." % (
        staff, credit["order_no"]), "again", staff, credit["order_no"]))
    report = {(r["period"], r["staff"]): r["cents"] for r in w.reports}
    dups = {}
    for item in w.bad["split"]:
        dups.setdefault((item["staff"], item["for_period"]), []).append(item)

    def doubled(period):
        for credit in credits:
            key = (credit["staff"], period)
            if credit["period"] == period and only(*key, "split") and credit["cents"] > 0 and \
                    any(i["ref"] == credit["id"] for i in dups.get(key, ())) and w.paysum[key] > w.got[key]:
                yield credit, credit["staff"]

    def running(c, who):
        return ("Payroll desk: the running figure of this period for %s is %s already, the credits are %s. Look at order "
                "%s." % (who, euro(w.paysum[(who, NEW_P)]), euro(w.got[(who, NEW_P)]), c["order_no"]))

    (credit, staff), say = either(
        (((c, who) for c, who in doubled(OLD_P) if (OLD_P, who) in report),
         lambda c, who: "Payroll desk: the report of the period that ended has %s for %s. What was given in it comes to %s. "
                        "Order %s is in there." % (euro(report[(OLD_P, who)]), who, euro(w.got[(who, OLD_P)]), c["order_no"])),
        (doubled(NEW_P), running))
    lines.append((say(credit, staff), "split", staff, credit["order_no"]))
    credit, staff = pick(doubled(NEW_P))
    lines.append((running(credit, staff), "split", staff, credit["order_no"]))

    def missed():
        for back in sorted(w.bad["late"], key=lambda x: x.get("return_id", x.get("id"))):
            if "return_id" not in back or back["cents"] <= 0:
                continue
            period = w.of_order[back["order_no"]]["period"]
            if only(back["staff"], period, "late"):
                yield back, back["staff"]

    when = {row["id"]: day((row["ms"] - s.at(0)) // DAY_MS) for row in w.returns}
    back, staff = pick(missed())
    lines.append(("%s brought part of order %s back on %s. The report that went to payroll still has all of it, and nothing "
                  "since takes it off." % (staff, back["order_no"], when[back["return_id"]]), "late", staff, back["order_no"]))
    def unbooked():
        for credit in w.bad["late"]:
            if "return_id" not in credit and credit["cents"] > 0 and only(credit["staff"], credit["period"], "late"):
                yield credit, credit["staff"]

    ways = ((missed(), lambda back, who: "Payroll desk: %s had %s go off the transfer for order %s, but my figures never went "
                                        "down." % (who, euro(back["cents"]), back["order_no"])),
            (unbooked(), lambda c, who: "Payroll desk: %s was given %s for order %s, and it is in none of my figures." % (
                who, euro(c["cents"]), c["order_no"])))
    try:
        (back, staff), say = either(*ways)
        lines.append((say(back, staff), "late", staff, back["order_no"]))
    except LookupError:  # a month with one such record only: the desk has a second doubled order instead
        credit, staff = pick(doubled(NEW_P))
        lines.append((running(credit, staff), "split", staff, credit["order_no"]))

    # nothing wrong
    plain = [c for c in credits if clean(c["staff"])]
    full = lambda c: w.net[(c["staff"], c["period"])] == w.periods[c["period"]]["ceiling_cents"]
    cut_right = [(c, c["staff"]) for c in plain if full(c) and c["cents"] < rate_of(c["order_no"], right)]
    c, staff = pick((c, who) for c, who in cut_right if c["cents"] > 0)
    lines.append(("%s: order %s gave %s only, far less than 20 percent of it. Why?" % (staff, c["order_no"], euro(c["cents"])),
                  None, staff, c["order_no"]))
    partner = "It is mostly the partner who orders on that account, and they say they never had the full amount themselves."
    (c, staff), say = either(
        (((c, who) for c, who in cut_right if c["cents"] == 0),
         lambda c, who: "%s: nothing on order %s. %s" % (who, c["order_no"], partner)),
        (cut_right, lambda c, who: "%s: order %s gave only %s. %s" % (who, c["order_no"], euro(c["cents"]), partner)))
    lines.append((say(c, staff), None, staff, c["order_no"]))
    c, staff = pick((c, c["staff"]) for c in plain if w.employees[c["staff"]]["last"] is not None
                    and order[c["order_no"]]["day"] <= w.employees[c["staff"]]["last"] < w.counted[c["order_no"]]
                    and c["cents"] > 0)
    lines.append(("Shop in %s: %s stopped on %s and still got discount on order %s, which came on %s." % (
        w.employees[staff]["shop"].capitalize(), staff, day(w.employees[staff]["last"]), c["order_no"],
        day(w.counted[c["order_no"]])), None, staff, c["order_no"]))
    c, staff = pick((c, c["staff"]) for c in plain if order[c["order_no"]]["day"] < TREE_DAY and any(
        x["name"] == "baby milk" for x in order[c["order_no"]]["lines"]) and c["cents"] > 0 and not full(c))
    lines.append(("%s: no discount on the baby milk of order %s. Everything else in it had." % (staff, c["order_no"]),
                  None, staff, c["order_no"]))
    last_pay = -1
    c, staff = pick((c, c["staff"]) for c in plain if c["state"] == "open" and c["cents"] > 0
                    and last_pay <= w.counted[c["order_no"]] < 0)
    lines.append(("%s: order %s was delivered on %s and there is no money yet." % (staff, c["order_no"],
                                                                                day(w.counted[c["order_no"]])),
                  None, staff, c["order_no"]))
    waiting = [o for o in order.values() if o["due"] >= 1 and o["day"] <= 0 and clean(o["staff"])]
    fresh = [o for o in waiting if o["staff"] not in used] or [o for o in waiting if o["order"] not in {
        line[3] for line in lines}]
    o = next(iter([o for o in fresh if o["due"] > 1 and o["day"] < -1] or fresh))
    used.add(o["staff"])
    lines.append(("%s: ordered %s on %s and no discount is showing for it." % (o["staff"], o["order"], day(o["day"])),
                  None, o["staff"], o["order"]))
    c, staff = pick((c, c["staff"]) for c in plain if order[c["order_no"]]["day"] == PERIODS[1][1] - 1
                    and w.counted[c["order_no"]] >= PERIODS[1][1] and c["cents"] > 0)
    lines.append(("%s: order %s was placed in the old period and counted in the new one. They wanted it in the old." % (
        staff, c["order_no"]), None, staff, c["order_no"]))
    once = {b["order_no"]: b for b in w.givebacks if b["cents"] > 0}
    c, staff = pick((c, c["staff"]) for c in plain if c["order_no"] in once and once[c["order_no"]]["day"] >= day(-12))
    lines.append(("%s: %s went off the transfer for order %s. What is that for?" % (
        staff, euro(once[c["order_no"]]["cents"]), c["order_no"]), None, staff, c["order_no"]))
    mix = s.stream("order of the list")
    shuffle(mix, lines)
    return lines


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, line[0]) for n, line in enumerate(lines, 1))
    s.ticket(2740, "bug", "open", s.at(-3, "09:10"), "Complaints about the staff discount",
             "Employees, shop managers and the payroll desk. All in one list so that none gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:30"),
               "I think it is the transfer. Since it goes once a week, on Thursdays (staff-pay 1.1.0), credits fall "
               "between two of them and people see less than they should."),
              ("Sanne de Wit", s.at(-2, "09:05"),
               "Or the new ceiling of 40.00 (HB-2748) never came in force and the run still cuts at 30.00. Several say they "
               "were told the ceiling is reached."),
              ("Sanne de Wit", s.at(-1, "16:20"), "%d now. I doubt they are all the same thing, and some may be nothing. "
               "Everybody on the list is waiting for an answer, so I want to know for each what it was." % len(lines))],
             links=(2748, 2749))
    s.ticket(2741, "task", "done", s.on("2026-01-26T09:20"), "Credits land in the wrong period when the drivers are offline",
             "A phone without signal sends its handovers days later, and the run takes the day the message came in.",
             [("Sander Kuipers", s.on("2026-01-27T09:45"), "Nothing is handed over later than the morning after the order, "
               "so I count from the order. The message can come whenever it likes."),
              ('Joris Feenstra', s.on("2026-01-28T08:30"),
               'Fine by me. For the desk: the day on a credit decides which four weeks it counts in, so an order around '
               'the change of a period is the one to look at when somebody asks why it shows where it does. ')])
    s.ticket(2742, "task", "done", s.at(-24, "11:00"), "Order up to a week ahead",
             "Customers, staff too, pick any delivery day of the coming week.",
             [("Mirela Dobre", s.at(AHEAD_DAY, "07:30"), "Live. The message of the checkout says the day in `for_day`."),
              ("Sander Kuipers", s.at(-19, "10:00"), "The drivers' app sends `done_at` with every handover since last month, "
               "for those who look for it."),
              ('Mirela Dobre', s.at(-18, "09:15"),
               'For support: the delivery day a customer picks is in the message and in the confirmation mail. Staff '
               'order for the week ahead like anybody else, and a changed delivery day is a new order with its own '
               'number. ')])
    s.ticket(2743, "task", "open", s.at(-6, "14:00"), "Team orders can go back at the pickup points",
             "From %s a team order can go back at a pickup point too, one thing at a time and on any day of the fortnight, "
             "like the other orders." % s.day(4),
             [("Noor Haddou", s.at(-5, "09:00"), "The points are set up. Nothing to change on our side as far as I know."),
              ('Joris Feenstra', s.at(-4, "11:40"),
               'Shop managers ask whether a team order can go back in one visit. It can, but the point scans the boxes '
               'one by one, each as its own return with its own line of the order, the same way it does for people at '
               'home. ')],
             links=(2744,))
    s.ticket(2744, "task", "done", s.at(-27, "10:00"), "Returns at any pickup point for two weeks",
             "Until now the driver took one thing back at the door. From now on people can also bring things to a pickup "
             "point, as often as they like, up to 14 days after the delivery.",
             [("Mirela Dobre", s.at(POINTS_DAY, "07:00"), "Open from today."),
              ('Sander Kuipers', s.at(-23, "16:10"),
               'The points send what they scan straight away, and a scanner without a connection sends it again when it '
               'has one. Every return has its own number and the line of the order it is about. ')])
    s.ticket(2745, "task", "done", s.at(-19, "13:00"), "Chilled goods come from the second hall",
             "An order with chilled goods is handed over in two parts, one from each hall, the same morning.",
             [("Mirela Dobre", s.at(SPLIT_DAY, "06:40"), "Started. Both parts carry the order number."),
              ('Sanne de Wit', s.at(-15, "13:20"),
               'Customers see one delivery and one receipt. Each hall sends its own handover message with its part '
               'number, so the logs have two of them for an order with chilled goods in it. ')])
    s.ticket(2746, "task", "done", s.at(-14, "09:30"), "New HR system",
             "It sends a leaver notice as soon as HR knows, with the last day in `last_day`. No more waiting for the day "
             "itself.", [("Noor Haddou", s.at(HR_DAY, "08:00"), "Switched over this morning."),
              ('Sanne de Wit', s.at(-11, "15:05"),
               'HR says they enter a leaver as soon as the resignation is in, which can be weeks before the last day. '
               'The old system only told us at the close of the last day itself. A notice is not kept by anybody on our '
               'side: what came in is in the log of the staff list. ')])
    s.ticket(2747, "task", "done", s.at(-13, "15:00"), "New product groups",
             "Groups become a tree so that buyers can report on them: `FOOD/DAIRY`, `ALC/WINE`, `TOB/ROLL` and so on.",
             [("Mirela Dobre", s.at(TREE_DAY, "00:30"), "The checkout sends the new codes from now."),
              ('Sanne de Wit', s.at(-9, "10:45"),
               'Buyers are happy with the reports. The old flat codes are not sent any more, not for any article. What '
               'is on a shelf did not change, only how it is filed. ')])
    s.ticket(2748, "task", "done", s.at(-30, "09:00"), "Staff discount ceiling goes to 40.00",
             "From the period that starts on %s. The period before it stays at 30.00." % s.day(CEILING_DAY),
             [("Sander Kuipers", s.at(-14, "11:00"), "It is in `periods`, per period."),
              ('Joris Feenstra', s.at(-13, "09:25"),
               'Told the shop managers: the ceiling is per period of four weeks, not per calendar month, and it goes by '
               'the day the order is handed over. What is left of one period does not move to the next. ')])
    s.ticket(2749, "task", "open", s.at(-7, "10:30"), "Staff discount figures for payroll",
             "On %s the payroll desk takes what everybody got and what is reported to them, period by period, out of the stores "
             "as they stand then. What somebody still has to get, got too much of, or what is booked wrongly, goes into the "
             "pay slips that way." % s.day(4),
             [("Joris Feenstra", s.at(-6, "09:50"),
               "What the desk compares, for each person and period: what the discount should have come to by the pages, what "
               "the discount room gave, and what the reports and the items still to be reported add up to. A report that "
               "was made has gone to payroll and is not made again."),
              ("Noor Haddou", s.at(-6, "11:15"),
               "Then whatever is put right has to be in the stores before that day, not in a list on the side.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("staff-list", CO, "1.0.0", LIST, "Mirela Dobre", -60, -58)
    out("staff-prices", CO, "1.0.0", PRICES, "Mirela Dobre", -58, -56)
    out("staff-room", SW, "1.0.0", ROOM, "Sander Kuipers", -57, -55)
    out("staff-pay", SW, "1.0.0", PAY, "Sander Kuipers", -57, -55)
    out("staff-counts", LS, "1.0.0", COUNTS, "Noor Haddou", -52, -50)
    out("staff-list", CO, "1.1.0", BACK, "Mirela Dobre", -50, -48)
    out("staff-prices", CO, "1.1.0", GROUPS, "Mirela Dobre", -46, -45)
    out("staff-payroll", LS, "1.0.0", PAYROLL, "Noor Haddou", -44, -43)
    out("staff-room", SW, "1.1.0", CEILING, "Sander Kuipers", -43, -42)
    out("staff-room", SW, "1.2.0", ORDER, "Sander Kuipers", -38, -36)
    out("staff-pantry", SW, "1.0.0", TEAM, "Sander Kuipers", -36, -35)
    out("staff-room", SW, "1.3.0", SCAN, "Sander Kuipers", -33, -32)
    out("staff-pantry", SW, "1.1.0", TEAM_SCAN, "Sander Kuipers", -32, -31)
    out("staff-room", SW, "1.4.0", DONE, "Sander Kuipers", -31, -30)
    out("staff-payroll", LS, "1.1.0", DELIVERED, "Noor Haddou", -29, -27)
    out("staff-payroll", LS, "1.2.0", STAYS, "Noor Haddou", -26, -25)
    out("staff-room", SW, "1.5.0", SAID, "Sander Kuipers", -15, -13)
    out("staff-pay", SW, "1.1.0", WEEKLY, "Sander Kuipers", -11, WEEKLY_DAY, "not-pay")


def evidence(w):
    """The log lines and records that prove each fault and clear each suspicion, and the first days of each fault."""
    s = w.s
    off = lambda stamp: (dt.date.fromisoformat(stamp[:10]) - dt.date.fromisoformat(s.day(0))).days
    wrong_lines = {(ident, line) for ident, line in w.bad["group"]}
    refused = {o["order"] for o in w.bad["leave"]}
    ahead = {c["id"]: c for c in w.bad["ahead"]}
    again = {row["id"]: row for row in w.bad["again"]}
    dups = {i["id"] for i in w.bad["split"]}
    late = {x["return_id"] for x in w.bad["late"] if "return_id" in x}
    late_credits = {x["id"] for x in w.bad["late"] if "return_id" not in x}
    split_orders = {w.of_order[o]["order_no"] for o in w.of_order if w.orders[o]["parts"] == 2}
    # records
    for ident in sorted(ahead):
        s.mark(ident, "f-ahead")
    for ident in sorted(refused):
        s.mark(ident, "f-leave")
    for ident, line in sorted(wrong_lines):
        s.mark("%s %d" % (ident, line), "f-group")
        credit = w.of_order.get(ident)
        if credit:
            s.mark(credit["id"], "f-group")
    for ident in sorted(again):
        s.mark(ident, "f-again")
    for ident in sorted(dups):
        s.mark(ident, "f-split")
    for ident in sorted(late | late_credits):
        s.mark(ident, "f-late")
    for staff, person in sorted(w.employees.items()):
        if person["noticed"] and person["noticed"] >= s.at(HR_DAY):
            s.mark(staff, "f-leave")
    # harm from before a suspicion could touch anything, and what shows that it works
    made = lambda c: off(c["day"]) + 1
    for row in again.values():
        if off(s.stamp(row["ms"])) < WEEKLY_DAY - 1:
            s.mark(row["id"], "before-pay")
    for c in ahead.values():
        if made(c) < WEEKLY_DAY - 1:
            s.mark(c["id"], "before-pay")
        if made(c) < CEILING_DAY:
            s.mark(c["id"], "before-ceiling")
    for row in again.values():
        if off(s.stamp(row["ms"])) < CEILING_DAY - 1:
            s.mark(row["id"], "before-ceiling")
    for o in w.bad["leave"]:
        if o["day"] < WEEKLY_DAY:
            s.mark(o["order"], "before-pay")
        if o["day"] < CEILING_DAY:
            s.mark(o["order"], "before-ceiling")
    for ident, line in sorted(wrong_lines):
        if w.orders[ident]["day"] < WEEKLY_DAY:
            s.mark("%s %d" % (ident, line), "before-pay")
    for c in w.credits:
        if c["period"] == NEW_P and w.net[(c["staff"], NEW_P)] > 3000 and c["cents"] > 0:
            s.mark(c["id"], "not-ceiling")
    for row in w.pay.execute("SELECT staff, day FROM payments ORDER BY day, staff"):
        if off(row[1]) >= WEEKLY_DAY:
            s.mark("%s %s" % (row[0], row[1]), "not-pay")
    days = {name: set() for name in w.bad}
    o = min(w.bad["leave"], key=lambda o: o["ms"])
    notice = min(p["noticed"] for p in w.employees.values() if p["noticed"] and p["noticed"] >= s.at(HR_DAY))
    received = lambda c: off(min(row[0] for row in w.room.execute(
        "SELECT received_at FROM handovers WHERE order_no = ?", (c["order_no"],))))
    ran = lambda orders: min(received(w.of_order[i]) + 1 for i in orders if i in w.of_order)
    days["leave"] = [off(s.stamp(notice)), o["day"], w.counted[o["order"]], w.counted[o["order"]] + 1]
    handed = {row[0] for row in w.room.execute("SELECT order_no FROM handovers")}
    days["leave"] += [received({"order_no": x["order"]}) + 1 for x in w.bad["leave"] if x["order"] in handed]
    ident, line = min(w.bad["group"], key=lambda x: w.orders[x[0]]["ms"])
    o = w.orders[ident]
    days["group"] = [o["day"], o["due"], w.counted[ident] + 1, ran(i for i, _ in w.bad["group"])]
    wrong = w.bad["ahead"]
    days["ahead"] = [min(w.orders[c["order_no"]]["day"] for c in wrong), min(off(c["day"]) for c in wrong),
                     min(w.counted[c["order_no"]] for c in wrong), min(received(c) + 1 for c in wrong)]
    row = min(w.bad["again"], key=lambda row: row["ms"])
    days["again"] = [off(s.stamp(row["ms"])), off(s.stamp(row["ms"])) + 1]
    item = min(w.bad["split"], key=lambda i: (i["day"], i["id"]))
    handed = min(w.counted[w.of_order[o]["order_no"]] for o in split_orders)
    of_item = next(c for c in w.credits if c["id"] == item["ref"])
    days["split"] = [w.counted[of_item["order_no"]], off(item["day"]) - 1, off(item["day"]),
                     min(w.counted[c["order_no"]] for c in w.credits if any(i["ref"] == c["id"] for i in w.bad["split"]))]
    backs = [b for b in w.bad["late"] if "return_id" in b]
    by_id = {row["id"]: row for row in w.returns}
    days["late"] = [off(s.stamp(min(by_id[b["return_id"]]["ms"] for b in backs))), min(off(b["day"]) for b in backs)]
    for x in (b for b in w.bad["late"] if "return_id" not in b):
        days["late"] += [w.counted[x["order_no"]], received(x) + 1]
    since = {}
    for name, found in days.items():
        since[name] = tuple(dict.fromkeys(s.day(d) for d in found if d <= 0))
    # log lines
    fields = lambda text: dict(part.split("=", 1) for part in text.split() if "=" in part)
    items_of = {i["id"] for i in w.bad["split"]}
    for job, host, ms, level, component, message in w.lines:
        said, tags = fields(message), []
        day = (ms - s.at(0)) // DAY_MS
        if message.startswith("notice taken") and said.get("last_day", "") > s.stamp(ms)[:10]:
            tags.append("f-leave")
        elif message.startswith("order priced") and said.get("order") in refused:
            tags.append("f-leave")
            if day < WEEKLY_DAY:
                tags.append("before-pay")
            if day < CEILING_DAY:
                tags.append("before-ceiling")
        elif message.startswith("line priced") and (said["order"], int(said["line"])) in wrong_lines:
            tags.append("f-group")
            if day < WEEKLY_DAY:
                tags.append("before-pay")
        elif message.startswith("credit made"):
            if said["credit"] in ahead:
                tags.append("f-ahead")
                if day < WEEKLY_DAY:
                    tags.append("before-pay")
                if day < CEILING_DAY:
                    tags.append("before-ceiling")
            if said.get("ceiling") == "4000" and int(said["cents"]) > 0:
                tags.append("not-ceiling")
        elif message.startswith("return seen before") and said["return"] in again:
            tags.append("f-again")
            if day < WEEKLY_DAY:
                tags.append("before-pay")
            if day < CEILING_DAY:
                tags.append("before-ceiling")
        elif message.startswith("booked item") and said["item"] in items_of:
            tags.append("f-split")
        elif message.startswith("handover taken") and said["part"] == "2" and said["order"] in split_orders:
            tags.append("f-split")
        elif message.startswith("return counted") and said["return"] in late:
            tags.append("f-late")
        elif message.startswith("transfer sent") and day >= WEEKLY_DAY:
            tags.append("not-pay")
        s.log(job, host, ms, level, component, message, *tags)
    return since


def build(s):
    w = World(s)
    w.staff()
    w.plan()
    w.play()
    w.shoppers()
    w.judge()
    lines = complaints(w)
    tracker(s, lines)
    releases(s)
    since = evidence(w)
    s.sheet("leavers", "staff,last_day\n" + "".join(
        "%s,%s\n" % (staff, s.day(p["last"])) for staff, p in sorted(w.employees.items())
        if p["noticed"] and p["noticed"] >= s.at(HR_DAY)))
    s.sheet("barred", "order_no,line\n" + "".join("%s,%d\n" % x for x in sorted(set(w.bad["group"]))))
    s.fault("leave", [(CO, LIST, [_NOTICE, _PRICE]), (CO, PRICES, [_PRICE])], since["leave"], ("f-leave",))
    s.fault("group", (CO, GROUPS, [_PRICE]), since["group"], ("f-group",))
    s.fault("ahead", (SW, ORDER, [_RUN]), since["ahead"], ("f-ahead",))
    s.fault("again", (SW, SCAN, [_RUN]), since["again"], ("f-again",))
    s.fault("split", (LS, DELIVERED, [_BOOK]), since["split"], ("f-split",))
    s.fault("late", [(LS, STAYS, [_BOOK]), (LS, PAYROLL, [_BOOK])], since["late"], ("f-late",))
    s.lead("pay", "the transfer once a week, on Thursdays (staff-pay 1.1.0)", r"transfer|thursday|staff.pay|1\.1\.0|payment",
           ["before-pay", "not-pay"])
    s.lead("ceiling", "the new ceiling of 40.00 (HB-2748)", r"ceiling|40\.00|2748|4000", ["not-ceiling", "before-ceiling"])
    s.neighbour(SW, TEAM_SCAN)
    for number, line in enumerate(lines, 1):
        s.report(number, line[1])


OBVIOUS = ("wrong", "error", "warn", "missing", "too little", "discount", "complain")
GIVEAWAY = (r"state.{0,3}== .active", r"not in EXCLUDED", r"\+= dt\.timedelta\(1\)", r"WHERE order_no = \?.*seen|return seen before",
            r"ON h\.order_no = c\.order_no", r"in reported or", r"exclusions by product group", r"count by the order",
            r"for a repeated scan", r"taxable once the goods", r"sent report is final")
SOURCES = {
    "cause": [("HB-2740", r"(?m)^20\. "), ("checkout-api/docs/staff_list.md", r"up to and including `last_day`"),
              ("HB-2746", r"`last_day`"), ("logs:staff-list", r"kind=leaves last_day="),
              ("checkout-api/docs/staff_prices.md", r"of any kind or size"), ("HB-2747", r"`ALC/WINE`"),
              ("logs:staff-prices", r"group=ALC/"), ("settlement-worker/docs/staff_room.md", r"the first handover"),
              ("HB-2742", r"`for_day`"), ("HB-2741", r"count from the order"),
              ("records:settlement-worker/staff_room", r"'h1',"), ("HB-2744", r"pickup"),
              ("logs:staff-room", r"return seen before"), ("HB-2745", r"two parts"),
              ("ledger-service/docs/staff_payroll.md", r"handed over in one go"), ("logs:staff-room", r"part=2 hall=h2 done_at="),
              ("ledger-service/docs/staff_payroll.md", r"A report that was made stays"),
              ("logs:staff-payroll", r"report made period="), ("deploys:staff-pay", r"1\.1\.0"),
              ("records:settlement-worker/staff_pay", r"payments")],
    "repair": [("HB-2749", r"as they stand then"), ("settlement-worker/docs/staff_room.md", r"## Putting it right"),
               ("ledger-service/docs/staff_payroll.md", r"## Putting it right"),
               ("ledger-service/docs/staff_payroll.md", r"add up to what the person got"),
               ("checkout-api/docs/staff_list.md", r"## Putting a row right"),
               ("checkout-api/docs/staff_prices.md", r"## Putting it right"),
               ("logs:staff-list", r"kind=leaves last_day="), ("logs:staff-prices", r"line priced order=")],
    "sibling": [("HB-2743", r"one thing at a time"), ("settlement-worker/docs/staff_pantry.md", r"whole box"),
                ("ledger-service/docs/staff_counts.md", r"counts once")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2740", r"transfer"),
               ("HB-2740", r"ceiling")],
}
REPAIRS = {"staff_list": ("staff",), "staff_prices": ("priced",), "staff_room": ("orders", "lines", "credits", "givebacks", "write_offs"),
           "staff_payroll": ("items",)}
NIGHTLY = [(SW, "02:00", "python3 -m settlement_worker.staff_room --store {staff_room} run --day {tomorrow}"),
           (SW, "02:20", "python3 -m settlement_worker.staff_pantry --store {staff_pantry} run --day {tomorrow}"),
           (LS, "03:00", "python3 -m ledger_service.staff_payroll --store {staff_payroll} run --room {staff_room} "
                         "--day {tomorrow}"),
           (LS, "23:40", "python3 -m ledger_service.staff_counts --store {staff_counts} run --day {today}")]
OTHER_HOURS = ("06:00",)  # the transfer of a Thursday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, re.escape(subject))),
            ("git -C %s show {%s}" % (repo, name), r"^\+")]


TRAIL = [
    ("../bin/tkt show HB-2740",
     r"(?s)(?=.*order (?P<leave>TC\d+), placed)(?=.*on order (?P<wine>TC\d+), and part of that order is (?:wine|beer))"
     r"(?=.*only [\d.]+ for order (?P<ahead>TC\d+) and told)(?=.*took things of order (?P<twice>TC\d+) back on two days)"
     r"(?=.*Look at order (?P<part>TC\d+))(?=.*brought part of order (?P<back>TC\d+) back on)"),
    ("cat %s/docs/staff_list.md" % _CO, r"## Putting a row right"),
    (_ask("settlement-worker/staff_room", "SELECT staff, entitled, placed_at FROM orders WHERE order_no = '{leave}'"),
     r"^(?P<staff>E-\d+)\|0\|"),
    ("../bin/logs staff-list --grep {staff}", r"last_day=(?P<last>[\d-]+)"),
    (_ask("checkout-api/staff_list", "SELECT state, last_day, changed_on FROM staff WHERE id = '{staff}'"), r"^left\|"),
    ("cat %s/checkout_api/staff_list/notice.py" % _CO, r"day = message")]
TRAIL += _by(_CO, "checkout_api/staff_list/notice.py", LIST, "listed") + [
    ("cat %s/checkout_api/staff_prices/price.py" % _CO, r"person\[.state.\]"),
    ("cat %s/docs/staff_prices.md" % _CO, r"of any kind or size"),
    (_ask("settlement-worker/staff_room", "SELECT line, sku, eligible FROM lines WHERE order_no = '{wine}'"), r"\|1$"),
    ("../bin/logs staff-prices --grep 'order={wine} line'", r"group=(?P<group>(?:ALC)/\w+) .*eligible=1"),
    ("../bin/tkt search {group}", r"(?P<tree>HB-\d+)"),
    ("../bin/tkt show {tree}", r"Groups become a tree")] + _by(_CO, "checkout_api/staff_prices/price.py", GROUPS, "groups") + [
    ("cat docs/staff_room.md", r"## Putting it right"),
    (_ask("settlement-worker/staff_room", "SELECT day, period FROM credits WHERE order_no = '{ahead}'"),
     r"^(?P<counted>[\d-]+)\|PP-3"),
    (_ask("settlement-worker/staff_room", "SELECT done_at FROM handovers WHERE order_no = '{ahead}'"),
     r"^(?P<done>[\d-]+)T"),
    (_ask("settlement-worker/staff_room", "SELECT id, ceiling_cents FROM periods WHERE '{done}' BETWEEN first_day AND last_day"),
     r"^PP-4\|4000"),
    ("../bin/tkt search handover order", r"(?P<offline>HB-2741)"),
    ("cat settlement_worker/staff_room/run.py", r"timedelta")] + _by(".", _RUN, ORDER, "ordered") + [
    (_ask("settlement-worker/staff_room", "SELECT id, line FROM returns WHERE order_no = '{twice}' ORDER BY at, id"),
     r"(?s)^(?P<first>SR-\d+)\|\d+\n(?P<second>SR-\d+)\|"),
    (_ask("settlement-worker/staff_room", "SELECT return_id FROM givebacks WHERE order_no = '{twice}'"), r"^SR-\d+"),
    ("../bin/logs staff-room --grep 'seen before return={second}'", r"seen before return=(?P<seen>SR-\d+)"),
    (_ask("settlement-worker/staff_room", "SELECT staff FROM orders WHERE order_no IN (SELECT order_no FROM returns WHERE "
          "id = '{seen}')"), r"^(?P<who>E-\d+)"),
    (_ask("settlement-worker/staff_room", "SELECT id, cents FROM credits WHERE staff = '{who}'"), r"(?m)^SC-\d+\|")] + _by(".", _RUN, SCAN, "scanned") + [
    (_ask("settlement-worker/staff_room", "SELECT id FROM credits WHERE order_no = '{part}'"), r"^(?P<credit>SC-\d+)"),
    (_ask("ledger-service/staff_payroll", "SELECT part, cents, in_period FROM items WHERE ref = '{credit}'"),
     r"(?s)^1\|.*\n2\|"),
    (_ask("settlement-worker/staff_room", "SELECT part, hall FROM handovers WHERE order_no = '{part}'"), r"^2\|h2"),
    ("cat %s/%s" % (_LS, _BOOK), r"h\.part")] + _by(_LS, _BOOK, DELIVERED, "halls") + [
    ("cat %s/docs/staff_payroll.md" % _LS, r"A report that was made stays"),
    (_ask("settlement-worker/staff_room", "SELECT return_id, cents FROM givebacks WHERE order_no = '{back}' AND cents > 0"),
     r"^(?P<gone>SR-\d+)\|"),
    (_ask("ledger-service/staff_payroll", "SELECT COUNT(*) FROM items WHERE ref = '{gone}'"), r"^0$")]
TRAIL += _by(_LS, _BOOK, STAYS, "stays") + [
    ("cat docs/staff_pantry.md", r"whole box"),
    ("../bin/tkt search team order pickup", r"(?P<boxes>HB-2743)"),
    ("../bin/tkt show {boxes}", r"one thing at a time"),
    ("cat settlement_worker/staff_pantry/run.py", r"WHERE order_no = \?")]


_JOINED = "the day somebody joined, on their row of the staff list, written rightly"
_PAID = "a transfer of the open credits from before any of the faults, paid as it should be"
_PERIOD = "a day where one of the four weeks begins or ends, as set up"
_KEPT = "the oldest line the logs still hold of this, the records go back further"
_REPORT = "the day the report of the ended period was made, after the records in it had gone wrong"
_LAST = "the last day of somebody who left, a right day that is not where this began"


def _days(*groups):
    return {day: why for why, days in groups for day in days}


NOT_SINCE = {
    "leave": _days((_JOINED, (-599, -575)), (_PAID, (-35,)), (_PERIOD, (-39, -12)),
                   ("an order, delivery, return or credit of somebody who left later, from before the new HR system, right "
                    "then", (-18, -17, -15, -14)),
                   ("a transfer of an earlier credit of theirs, the fault gives no money and takes none here", (-10,))),
    "group": _days((_JOINED, (-532, -581)), (_PAID, (-35,)), (_PERIOD, (-11,)),
                   ("a later line with the same fault, the first line under the new groups is earlier", (-7, -6))),
    "ahead": _days((_JOINED, (-599, -594)), (_PAID, (-35,)), (_PERIOD, (-39, -12)), (_KEPT, (-13,)), (_REPORT, (-8,)),
                   ("a transfer of a credit that had been booked on the wrong day before", (-14,))),
    "again": _days((_JOINED, (-599, -594)), (_PAID, (-35,)), (_PERIOD, (-39, -12)), (_KEPT, (-13,)), (_REPORT, (-8,)),
                   (_LAST, (-20,)),
                   ("the order was placed and priced rightly, the fault begins when a second return of it is passed over",
                    (-25,))),
    "split": _days((_KEPT, (-13,))),
    "late": _days((_JOINED, (-593, -594)), (_PAID, (-35,)), (_PERIOD, (-39, -12))),
}
